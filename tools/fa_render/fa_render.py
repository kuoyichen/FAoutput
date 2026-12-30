#!/usr/bin/env python3
"""fa_render: draw an FA .SH with FA.EXE's OWN renderer code, run in a CPU emulator (Unicorn).

Nothing of the 3D pipeline is re-implemented here: FA.EXE (repo root) is mapped at 0x400000 and its scene
renderer 0x4D5BCC is called exactly as the game calls it. Its object pass 0x4A7A40 is replaced by a thunk
that calls FA's own object-list insert 0x4D057C for each object we pass (same 10 arguments the game uses), so
depth sorting and drawing (0x4D0798) are FA's. FA's SH bytecode interpreter, BSP order,
C4 parts, F0 x86 blocks, LOD switches, clipping, polygon fillers, Gouraud and texture mappers all run as FA's
machine code and write into an 8-bit screen surface; we only read that surface back and colour it with
PALETTE.PAL. So what this shows is what FA.EXE draws (same pixels), not an approximation.

The SH is mapped at its own image base (0, CODE at 0x1000) inside FA's address space, like the other SH tools
here (sh_flow.js, f6f/emu.py): import thunks hold the control variables (_PLgearDown ...), the
do_start_interp thunk jumps to a stub that is byte-for-byte FA's `pop esi ; dispatch`.

See skill/FA_render.MD for the reverse-engineering notes (globals, call arguments, what is still guessed).
"""
import os, struct, sys, math
import numpy as np
from unicorn import (Uc, UcError, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE, UC_HOOK_MEM_INVALID,
                     UC_HOOK_MEM_READ_UNMAPPED, UC_HOOK_MEM_WRITE_UNMAPPED, UC_HOOK_MEM_FETCH_UNMAPPED)
from unicorn.x86_const import *

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
FA_EXE = os.path.join(REPO, 'FA.EXE')
PAL = os.path.join(REPO, 'PIC', 'PALETTE.PAL')

# ---- memory map ----
STUBS = 0x0F000000       # one 16-byte stub per FA import + helper stubs
HEAP = 0x20000000        # PIC textures, fake objects
SCREEN = 0x30000000      # screen surface (PIC-like header + row table + pixels)
SCENE = 0x31000000       # scene buffer + call args
STACK_TOP = 0x3F000000
OBJ = 0x21000000         # the fake game object the SH's F0 blocks look at
IDX = 5

# ---- FA globals (FA.EXE, base 0x400000) ----
G = dict(
    SURF=0x501504,                      # -> current screen surface (PIC header: +2 w, +6 h, +0x22 row pointer table)
    CLIP_X0=0x55be20, CLIP_X1=0x55bedc, CLIP_Y0=0x556d60, CLIP_Y1=0x55c024,   # clip rectangle (dwords)
    SCR_W=0x55c06a, SCR_H=0x55c06c,     # screen size (words)
    DISPATCH=0x5183A0,                  # SH op table
    EYE=0x51cdaa, HANDLE=0x51ce26, IDX=0x580bec, NOBJ=0x553838, OBJS=0x553848, PLAYER=0x520a1c,
    CLOCK=0x552928, TGT=0x593758,
)
DRAW = 0x4D5BCC                          # stdcall draw_scene(scene, &cam_pos, &cam_ang, Z, &outmat, w6, d7, w8, d9)
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])


def _pe_sections(d):
    p = struct.unpack_from('<I', d, 0x3C)[0]
    ns = struct.unpack_from('<H', d, p + 6)[0]; opt = struct.unpack_from('<H', d, p + 20)[0]
    base = struct.unpack_from('<I', d, p + 24 + 28)[0]
    secs = []
    for i in range(ns):
        s = p + 24 + opt + 40 * i
        nm = d[s:s + 8].split(b'\0')[0].decode('latin1')
        vs, va, rs, ro = struct.unpack_from('<IIII', d, s + 8)
        secs.append(dict(name=nm, vs=vs, va=va, rs=rs, ro=ro))
    dd = p + 24 + 96
    imp_rva = struct.unpack_from('<I', d, dd + 8)[0]
    return base, secs, imp_rva


class FACrash(RuntimeError):
    """FA's own code faulted (bad memory access, divide error, stack leak) while drawing: the game would crash"""


class Files:
    """find FA files by name: extra folders first (e.g. the SH's own folder), then repo PIC/, then the factory LIBs
    in Lib_factory/ (FA_1 / FA_2 / ...: stock textures such as BLANK.PIC, weather .LAY files)"""
    def __init__(s, extra=()):
        s.dirs = list(extra) + [os.path.join(REPO, 'PIC')]
        s.libs = None; s.cache = {}

    def _index(s):
        if s.libs is not None: return
        s.libs = {}
        sys.path.insert(0, os.path.join(REPO, 'tools'))
        import falib
        s.falib = falib
        d = os.path.join(REPO, 'Lib_factory')
        for f_ in sorted(os.listdir(d)) if os.path.isdir(d) else []:
            if f_.upper().endswith('.LIB'):
                try: blob, ents = falib.read_lib(os.path.join(d, f_))
                except Exception: continue
                for name, flag, st, en in ents: s.libs.setdefault(name.lower(), (blob, flag, st, en))

    def get(s, name):
        key = name.strip().lower()
        if key in s.cache: return s.cache[key]
        data = None
        for dd in s.dirs:
            if not os.path.isdir(dd): continue
            for f_ in os.listdir(dd):
                if f_.lower() == key: data = open(os.path.join(dd, f_), 'rb').read(); break
            if data is not None: break
        if data is None:
            s._index()
            e = s.libs.get(key)
            if e: data = s.falib.entry_data(*e)
        s.cache[key] = data
        return data


def ea_cfg_detail(path=os.path.join(REPO, 'EA.CFG')):
    """the detail settings of the main 3D view as saved in EA.CFG (0x4B2980 writes the 0xC0-byte view record
    0x4EB630 at file offset 0x1C): (w6 object detail, d7 object flags, w8 world detail, d9 world flags)"""
    try:
        d = open(path, 'rb').read()
        if struct.unpack_from('<I', d, 0)[0] == 0x24 and len(d) >= 0x1C + 0xC0:
            v = d[0x1C:0x1C + 0xC0]
            return (struct.unpack_from('<h', v, 0x82)[0], struct.unpack_from('<I', v, 0x84)[0],
                    struct.unpack_from('<h', v, 0x8C)[0], struct.unpack_from('<I', v, 0x8E)[0])
    except OSError: pass
    return (2, 0x1F, 3, 0xDF3A)          # FA's default for a fast PC (0x4B2866)


DETAIL = ea_cfg_detail()


def load_palette(path=PAL):
    raw = open(path, 'rb').read()[:768]
    pal = np.frombuffer(raw, np.uint8).reshape(256, 3).astype(np.uint16)
    if pal.max() < 64: pal = (pal * 255 // 63)
    return pal.astype(np.uint8)


class FARender:
    def __init__(s, exe=FA_EXE, width=640, height=480, verbose=False, dirs=()):
        s.verbose = verbose
        s.files = Files(dirs)
        d = open(exe, 'rb').read()
        base, secs, imp_rva = _pe_sections(d)
        assert base == 0x400000
        mu = Uc(UC_ARCH_X86, UC_MODE_32); s.mu = mu
        top = max(x['va'] + max(x['vs'], x['rs']) for x in secs)
        mu.mem_map(base, (top + 0xFFFF) & ~0xFFFF)
        for x in secs: mu.mem_write(base + x['va'], d[x['ro']:x['ro'] + min(x['rs'], x['vs'] or x['rs'])])
        s.exe_img = bytes(mu.mem_read(base, top))
        mu.mem_map(STUBS, 0x10000)
        mu.mem_map(HEAP, 0x02000000)
        mu.mem_map(SCREEN, 0x01000000)
        mu.mem_map(SCENE, 0x00100000)
        mu.mem_map(STACK_TOP - 0x100000, 0x100000)
        mu.mem_map(0, 0x100000)                       # SH image (base 0) + low page
        s.sh_top = 0; s.sh_area = 0x100000
        # imports -> stubs (hlt so we notice any call into the OS)
        s.imports = {}
        k = 0
        rva2off = lambda r: next(x['ro'] + r - x['va'] for x in secs if x['va'] <= r < x['va'] + max(x['vs'], x['rs']))
        o = rva2off(imp_rva)
        while struct.unpack_from('<I', d, o + 12)[0]:
            oft, _, _, nm_rva, ft = struct.unpack_from('<IIIII', d, o)
            dll = d[rva2off(nm_rva):].split(b'\0')[0].decode()
            t = rva2off(oft or ft); j = 0
            while True:
                e = struct.unpack_from('<I', d, t + 4 * j)[0]
                if not e: break
                name = '#%d' % (e & 0xFFFF) if e & 0x80000000 else d[rva2off(e) + 2:].split(b'\0')[0].decode()
                stub = STUBS + 16 * k; k += 1
                s.imports[stub] = (dll, name)
                mu.mem_write(stub, b'\xf4')            # hlt
                mu.mem_write(base + ft + 4 * j, struct.pack('<I', stub))
                j += 1
            o += 20
        # helper stubs
        s.RET_STUB = STUBS + 0x8000                    # return address of the draw call
        mu.mem_write(s.RET_STUB, b'\xf4')
        s.DSI_STUB = STUBS + 0x8010                    # do_start_interp: pop esi ; FA dispatch
        mu.mem_write(s.DSI_STUB, bytes.fromhex('5e668b068d76020fb6d8ff245da0835100'))
        s.TEX_STUB = STUBS + 0x8040                    # resource lookup replacement (texture by name)
        mu.mem_write(s.TEX_STUB, b'\xf4')
        s.TIME_STUB = STUBS + 0x8060
        mu.mem_write(s.TIME_STUB, b'\xf4')
        # FA's resource lookup by name (texture PICs for op E2) -> our loader
        s.w(0x4A6CC0, '<Bi', 0xE9, s.TEX_STUB - (0x4A6CC0 + 5))
        # weather visibility test 0x4B31F0(dist, 0) (cloud/fog layers of the .LAY): always visible
        s.w(0x4B31F0, '<5B', 0xB0, 0x01, 0xC2, 0x08, 0x00)      # mov al,1 ; ret 8
        # colour remap tables (0x4CC44C builds the per-face table 0x55BF20 from them, cached by 0x4B47B0):
        # 0x583DAC depth haze (set per object by 0x4CC4B4 from 0x580DC8[] / 0x580DF4[]), 0x5843C4 / 0x5843C8
        # light tables (flag 0x10), 0x583DA8 final table, + 0x583DB4 palette offset. In the game they come from the
        # weather .LAY / time of day; here all point at an identity table = clear daylight, no haze.
        s.IDENT = HEAP + 0x1000
        s.mu.mem_write(s.IDENT, bytes(range(256)))
        for a in (0x583DAC, 0x5843C4, 0x5843C8, 0x583DA8, 0x580DC8, 0x580DF4): s.w(a, '<I', s.IDENT)
        s.w(0x583DB4, '<I', 0); s.w(0x580DC4, '<I', 0); s.w(0x580DF0, '<I', 0)
        s.mu.mem_write(0x55BF20, bytes(range(256)))
        # FA's per-frame object pass -> our object thunk (see draw)
        s.OBJ_THUNK = STUBS + 0x9000
        s.w(0x4A7A40, '<Bi', 0xE9, s.OBJ_THUNK - (0x4A7A40 + 5))
        # FA's module loader by name 0x4A6AE0(name, flags) (used for the weather .LAY) -> our loader
        s.RES_STUB = STUBS + 0x8080
        s.mu.mem_write(s.RES_STUB, b'\xf4')
        s.w(0x4A6AE0, '<Bi', 0xE9, s.RES_STUB - (0x4A6AE0 + 5))
        s.modules = {}
        s.mod_heap = 0x22000000
        mu.mem_map(s.mod_heap, 0x01000000)
        # FA's graphics-ready flag (0x497680 sets the fill colour only when it is 1)
        s.w(0x501500, '<B', 1)
        s.pal = load_palette()
        s.set_screen(width, height)
        s.snapshot()
        s.pics = {}
        s.heap = HEAP + 0x100000
        s.unknown_calls = []
        mu.hook_add(UC_HOOK_MEM_READ_UNMAPPED | UC_HOOK_MEM_WRITE_UNMAPPED | UC_HOOK_MEM_FETCH_UNMAPPED, s._bad)
        s.trace = []
        s.tex_log = []

    # ---- helpers ----
    def w(s, a, fmt, *v): s.mu.mem_write(a, struct.pack(fmt, *v))
    def r(s, a, fmt): return struct.unpack(fmt, bytes(s.mu.mem_read(a, struct.calcsize(fmt))))
    def alloc(s, n, align=16):
        a = (s.heap + align - 1) & ~(align - 1); s.heap = a + n; return a

    def _bad(s, mu, access, addr, size, value, ud):
        eip = mu.reg_read(UC_X86_REG_EIP)
        print('!! unmapped access %d at %08x size %d eip %08x' % (access, addr, size, eip), file=sys.stderr)
        return False

    # ---- screen ----
    def set_screen(s, w, h):
        """8-bit surface in FA's in-memory PIC layout; clip rect = whole screen"""
        s.W, s.H = w, h
        hdr = SCREEN; rows = SCREEN + 0x100; pix = SCREEN + 0x10000
        s.pix = pix
        s.mu.mem_write(hdr, bytes(0x100))
        s.w(hdr, '<HIII', 0, w, h, pix)       # +0xa = pixel base (0x497770 span filler, 0x497750 getpixel use it)
        s.w(hdr + 0x22, '<I', rows)
        for y in range(h): s.w(rows + 4 * y, '<I', pix + y * w)
        s.w(G['SURF'], '<I', hdr)
        s.w(G['SCR_W'], '<h', w); s.w(G['SCR_H'], '<h', h)
        # video mode globals as FA's mode switch 0x45DCE0 sets them (320x200 is the only non-square-pixel mode)
        modes = {(320, 200): (1, 0xD4, 0x6A3D, 0x4F6C90), (640, 480): (2, 0x100, 0x7FFF, 0x4F6C94), (800, 600): (4, 0x100, 0x7FFF, 0x4F6C98),
                 (1024, 768): (8, 0x100, 0x7FFF, 0x4F6C9C), (1600, 1200): (0x10, 0x100, 0x7FFF, 0x4F6CA0)}
        mid, asp, a2, src = modes.get((w, h), (8, 0x100, 0x7FFF, 0x4F6C9C))
        s.w(0x55C064, '<hhh', mid, asp, a2); s.w(0x55C06E, '<h', -1)
        s.w(0x515F30, '<h', a2)      # projection aspect: FA's view setup does 0x4D5BA8([0x55C068]) (0x4038CE); stale 0x6A3D squashed y by 0.83
        s.w(0x55C060, '<I', s.r(src, '<I')[0])
        if hasattr(s, 'RET_STUB'): s.call(0x4975F0)     # FA: viewport = whole surface (0x4974F0 sets clip + 16.16 + float copies)

    def clear(s, colour=0):
        s.mu.mem_write(s.pix, bytes([colour]) * (s.W * s.H))

    def frame(s):
        return np.frombuffer(bytes(s.mu.mem_read(s.pix, s.W * s.H)), np.uint8).reshape(s.H, s.W)

    def rgb(s):
        return s.pal[s.frame()]

    # ---- SH ----
    def snapshot(s):
        """remember FA's .data/.bss (call after set_weather); load_sh restores it so every shape starts from the same state"""
        s._snap = bytes(s.mu.mem_read(0x4EB000, 0x593000 - 0x4EB000))

    def load_sh(s, path, vars=None):
        if getattr(s, '_snap', None): s.mu.mem_write(0x4EB000, s._snap)
        d = open(path, 'rb').read()
        s.mu.ctl_flush_tb()          # the SH area holds x86 (F0 blocks): drop code translated for the previous shape
        s.pics = {}; s.heap = HEAP + 0x100000    # textures are reloaded per shape (FA's state was reset too)
        base, secs, imp_rva = _pe_sections(d)
        assert base == 0, 'SH image base %x' % base
        top = max(x['va'] + max(x['vs'], x['rs']) for x in secs)
        if top > s.sh_area:          # big terrain shapes: grow the SH area
            s.mu.mem_map(s.sh_area, (top - s.sh_area + 0xFFFF) & ~0xFFFF); s.sh_area = (top + 0xFFFF) & ~0xFFFF
        s.mu.mem_write(0, bytes(s.sh_area))
        for x in secs: s.mu.mem_write(x['va'], d[x['ro']:x['ro'] + x['rs']])
        code = next(x for x in secs if x['name'] == 'CODE')
        s.code_va = code['va']; s.code_size = max(code['vs'], code['rs'])
        c = bytes(s.mu.mem_read(code['va'], code['vs']))
        # import thunks after the signature: name them from the import table
        rva2off = lambda r: next((x['ro'] + r - x['va'] for x in secs if x['va'] <= r < x['va'] + max(x['vs'], x['rs'])), None)
        iat_name = {}
        if imp_rva:
          try:
            o = rva2off(imp_rva)
            while o is not None and struct.unpack_from('<I', d, o + 12)[0]:
                oft, _, _, nm_rva, ft = struct.unpack_from('<IIIII', d, o)
                t = rva2off(oft or ft); j = 0
                while t is not None:
                    e = struct.unpack_from('<I', d, t + 4 * j)[0]
                    if not e: break
                    nm = d[rva2off(e) + 2:].split(b'\0')[0].decode() if not e & 0x80000000 else '#%d' % (e & 0xFFFF)
                    iat_name[ft + 4 * j] = nm; j += 1
                o += 20
          except (struct.error, TypeError): pass
        sig = c.rfind(SIG)
        s.thunks = {}
        p = sig + 9 if sig >= 0 else 0
        while 0 <= p and p + 6 <= len(c):
            if c[p:p + 2] == b'\xff\x25':
                iat = struct.unpack_from('<I', c, p + 2)[0]
                s.thunks[iat_name.get(iat, '?%x' % (code['va'] + p))] = code['va'] + p; p += 6
            else: p += 1
        vals = {'_PLgearDown': 1, '_PLgearPos': 0}
        vals.update(vars or {})
        for nm, a in s.thunks.items():
            if nm == 'do_start_interp' or (nm.startswith('?') and not s.thunks.get('do_start_interp')):
                # jmp rel32 to FA's `pop esi ; dispatch`
                s.w(a, '<Bi', 0xE9, s.DSI_STUB - (a + 5)); s.mu.mem_write(a + 5, b'\x90')
            elif nm.startswith('@'):
                s.mu.mem_write(a, bytes.fromhex('31c0c3') + b'\x90' * 3)   # fastcall FA function: return 0
            else:
                s.mu.mem_write(a, bytes(6)); s.w(a, '<h', vals.get(nm, 0))
        return code['va']

    def auto_dist(s):
        """a camera distance that fits the shape: 3x its largest first-LOD vertex extent, in ft"""
        c = bytes(s.mu.mem_read(s.code_va, s.code_size))
        shift = struct.unpack_from('<h', c, 6)[0]
        p = c.find(b'\x82\x00', 0x40); m = 50     # skip the CE header block (pivot/wingtip dwords)
        while p >= 0:
            n, t = struct.unpack_from('<HH', c, p + 2)
            if t == 0 and 3 <= n < 900 and p + 6 + 6 * n <= len(c):
                v = np.abs(np.frombuffer(c[p + 6:p + 6 + 6 * n], '<i2').reshape(n, 3))
                if v.max() <= 4 * max(np.percentile(v, 90), 1):   # skip stray '82 00' bytes that aren't a real buffer
                    m = int(v.max()); break
            p = c.find(b'\x82\x00', p + 1)
        return 3.0 * m * 2.0 ** (shift - 8)

    # ---- textures: FA resource lookup 0x4A6CC0(name, kind) returns a resource whose +8 is the data ----
    def find_pic(s, name):
        name = name.strip().lower()
        if name in s.pics: return s.pics[name]
        raw = s.files.get(name)
        if raw is None:
            s.pics[name] = 0; return 0
        d = bytearray(raw)
        rt, rts = struct.unpack_from('<II', d, 0x22)
        if rt and rts and rt + rts > len(d): d += bytes(rt + rts - len(d))   # some PICs are cut a few bytes short
        a = s.alloc(len(d) + 64)
        # in memory FA keeps the PIC header with absolute pointers: +10 pixels, +0x22 row table (entries too)
        fmt, w_, h_, poff, psz = struct.unpack_from('<HIIII', d, 0)
        rt, rts = struct.unpack_from('<II', d, 0x22)
        if poff: struct.pack_into('<I', d, 10, a + poff)
        if rt and rts:
            for k in range(rts // 4):
                e = struct.unpack_from('<I', d, rt + 4 * k)[0]; struct.pack_into('<I', d, rt + 4 * k, a + e)
            struct.pack_into('<I', d, 0x22, a + rt)
        s.mu.mem_write(a, bytes(d))
        res = s.alloc(32)
        s.w(res + 8, '<I', a)
        s.pics[name] = res
        return res


    def load_module(s, name):
        """map a PE data module (.LAY) at a free address, relocate it, return its CODE pointer (what FA's loader returns)"""
        key = name.strip().lower()
        if key in s.modules: return s.modules[key]
        d = s.files.get(key)
        if d is None: s.modules[key] = 0; return 0
        base, secs, imp_rva = _pe_sections(d)
        top = max(x['va'] + max(x['vs'], x['rs']) for x in secs)
        B = s.mod_heap; s.mod_heap += (top + 0xFFFF) & ~0xFFFF
        for x in secs: s.mu.mem_write(B + x['va'], d[x['ro']:x['ro'] + x['rs']])
        delta = B - base
        p = struct.unpack_from('<I', d, 0x3C)[0]; dd_ = p + 24 + 96
        rel_rva, rel_sz = struct.unpack_from('<II', d, dd_ + 8 * 5)
        o = 0
        while o < rel_sz:
            va, sz = struct.unpack_from('<II', bytes(s.mu.mem_read(B + rel_rva + o, 8)), 0)
            if not sz: break
            ents = struct.unpack('<%dH' % ((sz - 8) // 2), bytes(s.mu.mem_read(B + rel_rva + o + 8, sz - 8)))
            for e in ents:
                if e >> 12 == 3:
                    a = B + va + (e & 0xFFF); v = s.r(a, '<I')[0]; s.w(a, '<I', (v + delta) & 0xFFFFFFFF)
            o += sz
        # imports: main.dll exports of FA (T_HorizonProc, WRFogLayerUpdate)
        EXP = {'_T_HorizonProc': 0x4AACE0, 'T_HorizonProc': 0x4AACE0, '_WRFogLayerUpdate': 0x4B4320, 'WRFogLayerUpdate': 0x4B4320}
        if imp_rva:
            o = B + imp_rva
            while True:
                oft, _, _, nm, ft = s.r(o, '<IIIII')
                if not nm: break
                j = 0
                while True:
                    e = s.r(B + (oft or ft) + 4 * j, '<I')[0]
                    if not e: break
                    n_ = bytes(s.mu.mem_read(B + e + 2, 40)).split(b'\0')[0].decode()
                    s.w(B + ft + 4 * j, '<I', EXP.get(n_, 0)); j += 1
                o += 20
        code = next(x for x in secs if x['name'] == 'CODE')
        s.modules[key] = B + code['va']
        return s.modules[key]

    def set_weather(s, lay='DAY1.LAY'):
        """load a weather .LAY the way the mission loader does (0x4B4370): header to 0x580DB0, colour tables..."""
        a = SCENE + 0x2000
        s.mu.mem_write(a, lay.encode() + b'\0')
        s.call(0x4B4370, stack_args=[a])
        s.weather = True
        s.time_s = 12 * 3600
        s.snapshot()

    def weather_frame(s, cam_alt_ft, time_s=12 * 3600):
        """FA's per-frame weather update 0x4B3480(ecx = camera altitude << 8): picks the layers for the time of day
        ([0x552934], seconds) and altitude, blends them into 0x583940, sets the sun vector and haze tables"""
        s.w(0x552934, '<I', int(time_s))
        s.w(0x583934, '<H', 0)
        s.call(0x4B3480, regs=dict(ecx=int(cam_alt_ft * 256)))

    # ---- the game object the SH looks at ----
    def set_object(s, speed=0, thrust=0, alt=17, agl=0, g=256, bank=0, hp=100, player=False, clock=1000, stations=None, gear=0, state=0, flaps=0):
        """stations: {station index: (type file name, count)}, e.g. {4: ('AIM7.JT', 4), 5: ('F250.GAS', 2)}
        (station = PT hardpoint index; record at obj + [obj+0x114] + i*0x11: dword typedef, u16 count)"""
        w = s.w
        w(G['HANDLE'], '<I', 0x30000 | IDX); w(G['IDX'], '<H', IDX); w(G['NOBJ'], '<H', 50)
        w(G['OBJS'] + IDX * 4, '<I', OBJ); w(G['PLAYER'], '<H', IDX if player else 9)
        w(G['CLOCK'], '<I', clock)
        s.mu.mem_write(OBJ, bytes(0x800))
        w(OBJ, '<B', 4); w(OBJ + 0x0E, '<h', hp); w(OBJ + 0x15, '<i', alt << 8); w(OBJ + 0x2F, '<i', (alt - agl) << 8)
        w(OBJ + 0x34, '<i', speed << 8); w(OBJ + 0x1EE, '<i', thrust << 8); w(OBJ + 0x19B, '<i', g)
        w(OBJ + 0x21, '<h', bank); w(OBJ + 0x114, '<I', 0x400)
        if gear: w(OBJ + 0x16F, '<B', 0x40)          # gear-down bit (parked wing folds test it)
        if flaps: w(OBJ + 0x170, '<B', 1)             # flaps-down bit (word +0x16F bit 0x100)
        if state: w(OBJ + 0xE3, '<B', state)          # carrier take-off/landing state (8 = on the catapult, 9 = stroke)
        for i, (nm, n) in (stations or {}).items():
            a = OBJ + 0x1000 + 0x80 * int(i)          # fake typedef: byte 0 class (7 JT, 8 GAS), name pointer at +1 and +5
            short = b'\0'.join(x.encode() for x in _names(nm))   # ot_names strings back to back, like FA's loaded JT
            s.mu.mem_write(a, bytes(0x80)); s.mu.mem_write(a + 0x40, short[:0x3e] + b'\0')
            w(a, '<B', 8 if nm.upper().endswith('.GAS') else 7); w(a + 1, '<I', a + 0x40); w(a + 5, '<I', a + 0x40)
            w(OBJ + 0x400 + int(i) * 0x11, '<I', a); w(OBJ + 0x404 + int(i) * 0x11, '<H', n)

    # ---- draw ----
    def draw(s, objects, cam_pos=(0, 0, -200), cam_ang=(0, 0, 0), zoom=0x2EB0,
             w6=None, d7=None, w8=None, d9=None, sky=False, max_ins=200_000_000, scene=None):
        """Draw a frame the way FA's 3D view does.
        objects: list of dicts {code: CODE VA, pos: (x, y, z) ft, ang: (hdg, pitch, roll) FA units, idx, flags, cls}
        world axes as FA: x east, y up, z north; angles 65536 = 360 deg.
        FA's object pass 0x4A7A40 (called from the renderer 0x4CDCB8) is replaced by a thunk that calls the
        object-list insert 0x4D057C for our objects with the same 10 arguments FA passes:
            (shape CODE, x, y, z, hdg, pitch, roll, object index, flags << 24, class != 6)
        so depth sorting between objects, culling, LOD distance and the per-object globals are FA's own."""
        w6 = DETAIL[0] if w6 is None else w6; d7 = DETAIL[1] if d7 is None else d7
        w8 = DETAIL[2] if w8 is None else w8; d9 = DETAIL[3] if d9 is None else d9
        if getattr(s, 'weather', False): s.weather_frame(cam_pos[1], s.time_s)
        th = bytearray()
        for o in objects:
            x, y, z = [int(round(v * 256)) for v in o.get('pos', (0, 0, 0))]
            h, p_, r_ = [int(a) & 0xFFFF for a in o.get('ang', (0, 0, 0))]
            args = [o['code'], x, y, z, h, p_, r_, o.get('idx', IDX), (o.get('flags', 0) & 0xFF) << 24, 0 if o.get('cls', 4) == 6 else 1]
            for a in reversed(args): th += b'\x68' + struct.pack('<I', a & 0xFFFFFFFF)
            at = s.OBJ_THUNK + len(th)
            th += b'\xe8' + struct.pack('<i', 0x4D057C - (at + 5))
        th += b'\xc3'
        s.mu.mem_write(s.OBJ_THUNK, bytes(th))
        sc = SCENE
        # world bytecode: the scene builder 0x4A9660 starts it with `1A 00 dd T_HorizonProc` (sky + horizon band)
        wb = (struct.pack('<HI', 0x1A, 0x4AACF0) if sky else b'') + (scene or b'') + struct.pack('<H', 0)
        s.mu.mem_write(sc, wb + bytes(30))
        # the view record FA copies to 0x573308 (0x4A7E50); T_HorizonProc and friends read it there
        V = 0x573308
        s.mu.mem_write(V, bytes(0xC0))
        s.w(V + 0x20, '<3i', *[int(round(v * 256)) for v in cam_pos])
        s.w(V + 0x2C, '<3H', *[int(a) & 0xFFFF for a in cam_ang])
        s.w(V + 0x32, '<H', zoom)
        s.w(V + 0x54, '<III', sc, sc + len(wb), sc + 0x8000)
        s.w(V + 0x82, '<HI', w6, d7); s.w(V + 0x8C, '<HI', w8, d9)
        pos = V + 0x20; ang = V + 0x2C; outm = V + 0x6C
        esp = STACK_TOP - 0x1000
        args = [sc, pos, ang, zoom, outm, w6, d7, w8, d9]
        frame = struct.pack('<I', s.RET_STUB) + struct.pack('<9I', *[a & 0xFFFFFFFF for a in args])
        esp -= len(frame); s.mu.mem_write(esp, frame)
        s.mu.reg_write(UC_X86_REG_ESP, esp)
        for r_ in (UC_X86_REG_EAX, UC_X86_REG_EBX, UC_X86_REG_ECX, UC_X86_REG_EDX, UC_X86_REG_ESI, UC_X86_REG_EDI, UC_X86_REG_EBP):
            s.mu.reg_write(r_, 0)
        start = DRAW
        while True:
            try:
                s.mu.emu_start(start, s.RET_STUB, count=max_ins)
            except UcError as e:
                eip = s.mu.reg_read(UC_X86_REG_EIP)
                if s._intercept(eip):
                    start = s.mu.reg_read(UC_X86_REG_EIP); continue
                raise FACrash('FA would crash: %s at %08x (%s)' % (e, eip, 'in the SH x86' if eip < s.sh_area else 'in FA.EXE'))
            eip = s.mu.reg_read(UC_X86_REG_EIP)
            if eip == s.RET_STUB:
                left = s.mu.reg_read(UC_X86_REG_ESP) - (esp + 4 + 36)
                if left: raise FACrash('the frame returned with the stack off by %d bytes (an F0 block or op leaked the stack: FA would crash)' % left)
                return True
            if s._intercept(eip):
                start = s.mu.reg_read(UC_X86_REG_EIP); continue
            raise RuntimeError('stopped at %08x' % eip)

    def call(s, va, regs=None, stack_args=(), max_ins=5_000_000):
        """run an FA function until it returns to RET_STUB"""
        esp = STACK_TOP - 0x2000
        frame = struct.pack('<I', s.RET_STUB) + b''.join(struct.pack('<I', a & 0xFFFFFFFF) for a in stack_args)
        esp -= len(frame); s.mu.mem_write(esp, frame)
        s.mu.reg_write(UC_X86_REG_ESP, esp)
        R = dict(eax=UC_X86_REG_EAX, ebx=UC_X86_REG_EBX, ecx=UC_X86_REG_ECX, edx=UC_X86_REG_EDX,
                 esi=UC_X86_REG_ESI, edi=UC_X86_REG_EDI, ebp=UC_X86_REG_EBP)
        for k, r_ in R.items(): s.mu.reg_write(r_, (regs or {}).get(k, 0) & 0xFFFFFFFF)
        start = va
        while True:
            s.mu.emu_start(start, s.RET_STUB, count=max_ins)
            eip = s.mu.reg_read(UC_X86_REG_EIP)
            if eip == s.RET_STUB: return s.mu.reg_read(UC_X86_REG_EAX)
            if s._intercept(eip): start = s.mu.reg_read(UC_X86_REG_EIP); continue
            raise RuntimeError('call %08x stopped at %08x' % (va, eip))

    def _ret(s, eax, popargs=0):
        esp = s.mu.reg_read(UC_X86_REG_ESP)
        ret = s.r(esp, '<I')[0]
        s.mu.reg_write(UC_X86_REG_EAX, eax & 0xFFFFFFFF)
        s.mu.reg_write(UC_X86_REG_ESP, esp + 4 + popargs)
        s.mu.reg_write(UC_X86_REG_EIP, ret)

    def _intercept(s, eip):
        """hlt stubs: imports and replaced FA functions (Unicorn stops after the hlt)"""
        if STUBS <= eip - 1 < STUBS + 0x10000 and s.mu.mem_read(eip - 1, 1) == b'\xf4': eip -= 1
        if eip in s.imports:
            dll, name = s.imports[eip]
            s.unknown_calls.append(name)
            if name == 'timeGetTime': s._ret(s.r(G['CLOCK'], '<I')[0] * 4); return True
            raise RuntimeError('FA called import %s!%s' % (dll, name))
        if eip == s.RES_STUB:
            esp = s.mu.reg_read(UC_X86_REG_ESP)
            np_ = s.r(esp + 4, '<I')[0]
            name = bytes(s.mu.mem_read(np_, 32)).split(b'\0')[0].decode('latin1')
            s.tex_log.append(('module', name))
            s._ret(s.load_module(name), 8); return True
        if eip == s.TEX_STUB:
            esp = s.mu.reg_read(UC_X86_REG_ESP)
            np_ = s.r(esp + 4, '<I')[0]
            name = bytes(s.mu.mem_read(np_, 14)).split(b'\0')[0].decode('latin1')
            res = s.find_pic(name)
            s.tex_log.append((name, res))
            s._ret(res, 8); return True
        return False


def _short_name(nm):
    """the in-game short name (first ot_names / si_names string) of a .JT/.GAS in the repo, else the name itself"""
    import re
    for d in ('JT', 'GAS'):
        p = os.path.join(REPO, d, nm.upper())
        if os.path.exists(p):
            m = re.search(r':(?:ot|si)_names\s+string "([^"]*)"', open(p, errors='replace').read())
            if m: return m.group(1)
    return nm.split('.')[0]


def _names(nm):
    """all ot_names / si_names strings (short name, long name, file name) of a repo .JT/.GAS"""
    import re
    for d in ('JT', 'GAS'):
        p = os.path.join(REPO, d, nm.upper())
        if os.path.exists(p):
            m = re.search(r':(?:ot|si)_names((?:\s+string "[^"]*")+)', open(p, errors='replace').read())
            if m: return re.findall(r'string "([^"]*)"', m.group(1))
    return [nm.split('.')[0]]


def pt_stations(pt):
    """default loadout of a .PT: {hardpoint index: (type file, count)}, JT/GAS only (no gun/sensor/ECM)"""
    import re
    t = open(pt, errors='replace').read()
    names = dict(re.findall(r':defaultTypeName(\d+)\s+string "([^"]*)"', t))
    out = {}
    for k, cnt in re.findall(r'ptr defaultTypeName(\d+)\s+byte \S+\s+word (\d+)', t):
        nm = names.get(k, '')
        if nm.upper().endswith(('.JT', '.GAS')) and int(cnt) and not re.search(r'M61|GUN|GSH|\bM39|ADEN|DEFA', nm, re.I):
            out[int(k)] = (nm, int(cnt))
    return out


def look_at(cam, target=(0, 0, 0)):
    """FA camera angles (hdg, pitch, roll) for a camera at `cam` looking at `target` (world ft: x east, y up, z north).
    FA heading turns clockwise from north, pitch is positive up; 65536 = 360 deg"""
    dx, dy, dz = (target[i] - cam[i] for i in range(3))
    hdg = math.degrees(math.atan2(dx, dz)); pit = math.degrees(math.atan2(dy, math.hypot(dx, dz)))
    return (int(round(hdg * 65536 / 360)) & 0xFFFF, int(round(pit * 65536 / 360)) & 0xFFFF, 0)


def orbit(az, el, dist, target=(0, 0, 0)):
    """camera position on a sphere around target: az 0 = behind (south of) a north-facing object, +az = to its right"""
    a, e = math.radians(az), math.radians(el)
    return (target[0] + dist * math.sin(a) * math.cos(e), target[1] + dist * math.sin(e), target[2] - dist * math.cos(a) * math.cos(e))


SHEET = [(0, 15), (45, 20), (90, 10), (135, 20), (180, 15), (225, 20), (270, 10), (315, 20), (30, 70), (210, -45), (0, 89), (0, -89)]


def render_views(path, views, size=(640, 480), dist=0, zoom=0x2EB0, ang=(0, 0, 0), vars=None, obj=None, lay='DAY1.LAY',
                 time_h=12.0, bg=0x5F, detail=None, target=(0, 0, 0)):
    """[(az, el)] -> list of (rgb array or None, error text)"""
    f = FARender(width=size[0], height=size[1], dirs=[os.path.dirname(os.path.abspath(path))])
    if lay and lay.lower() != 'none': f.set_weather(lay); f.time_s = int(time_h * 3600)
    cv = f.load_sh(path, vars=vars)
    f.set_object(**(obj or {}))
    d = dist or f.auto_dist()
    kw = {}
    if detail: kw.update(w6=detail[0], d7=detail[1])
    out = []
    for az, el in views:
        cam = orbit(az, el, d, target)
        f.clear(bg)
        try:
            f.draw([dict(code=cv, ang=ang)], cam_pos=cam, cam_ang=look_at(cam, target), zoom=zoom, **kw)
            out.append((f.rgb().copy(), ''))
        except Exception as e:
            out.append((None, str(e)))
            cv = f.load_sh(path, vars=vars); f.set_object(**(obj or {}))
    return out, f


def _label(img, text):
    from PIL import ImageDraw
    d = ImageDraw.Draw(img); d.rectangle((0, 0, 8 * len(text) + 6, 14), fill=(0, 0, 0)); d.text((3, 1), text, fill=(255, 255, 0))
    return img


def main(argv=None):
    import argparse
    from PIL import Image
    ap = argparse.ArgumentParser(description='Draw an SH with FA.EXE\'s own renderer (emulated). Output PNG.')
    ap.add_argument('sh'); ap.add_argument('out')
    ap.add_argument('--size', default='640x480', help='screen mode WxH (FA modes: 320x200 640x480 800x600 1024x768 1600x1200)')
    ap.add_argument('--az', type=float, default=35, help='camera azimuth around the object, deg (0 = from behind, 90 = from its right)')
    ap.add_argument('--el', type=float, default=20, help='camera elevation, deg')
    ap.add_argument('--views', default='', help='several views "az:el,az:el,..." -> grid')
    ap.add_argument('--sheet', action='store_true', help='12-view contact sheet (8 around, high, low, top, bottom)')
    ap.add_argument('--diff', default='', help='second SH: draw both with the same cameras, mark differing pixels')
    ap.add_argument('--dist', type=float, default=0, help='camera distance in ft (0 = auto from the shape size)')
    ap.add_argument('--target', default='0,0,0', help='point the camera looks at, ft in object space (x right, y up, z fwd)')
    ap.add_argument('--zoom', type=lambda v: int(v, 0), default=0x2EB0, help='FA view Z (0x6B0 wide .. 0x8EB0 narrow; 0x2EB0 = zoom 0)')
    ap.add_argument('--ang', default='0,0,0', help='object heading,pitch,roll in degrees')
    ap.add_argument('--var', action='append', default=[], help='SH control variable, e.g. _PLgearDown=0 (repeatable)')
    ap.add_argument('--obj', action='append', default=[], help='object field speed=300 thrust=100 g=256 alt=17 agl=0 hp=100 bank=0 clock=1000 gear=1 state=8 flaps=1')
    ap.add_argument('--pt', default='', help='load the default loadout of this .PT onto the stations (weapons drawn)')
    ap.add_argument('--stn', action='append', default=[], help='station load, e.g. 4=AIM7.JT:4 (repeatable)')
    ap.add_argument('--lay', default='DAY1.LAY', help='weather .LAY for lighting (factory LIB); "none" = no lighting tables')
    ap.add_argument('--time', type=float, default=12.0, help='time of day, hours')
    ap.add_argument('--bg', type=int, default=0x5F, help='background palette index')
    ap.add_argument('--detail', default='', help='object detail word,flags (default: EA.CFG = %d,0x%X)' % DETAIL[:2])
    ap.add_argument('--scale', type=float, default=1.0, help='scale the output image (grids default 0.5)')
    a = ap.parse_args(argv)
    W, H = (int(v) for v in a.size.lower().split('x'))
    views = SHEET if a.sheet else [tuple(float(x) for x in v.split(':')) for v in a.views.split(',')] if a.views else [(a.az, a.el)]
    kw = dict(size=(W, H), dist=a.dist, zoom=a.zoom, lay=a.lay, time_h=a.time, bg=a.bg,
              ang=[int(round(float(v) * 65536 / 360)) & 0xFFFF for v in a.ang.split(',')],
              vars={k: int(v, 0) for k, v in (x.split('=') for x in a.var)},
              obj=dict({k: int(v, 0) for k, v in (x.split('=') for x in a.obj)},
                       stations={**(pt_stations(a.pt) if a.pt else {}), **{int(k): (v.split(':')[0], int(v.split(':')[1]) if ':' in v else 1)
                                                                              for k, v in (x.split('=') for x in a.stn)}}),
              detail=tuple(int(v, 0) for v in a.detail.split(',')) if a.detail else None,
              target=tuple(float(v) for v in a.target.split(',')))
    res, f = render_views(a.sh, views, **kw)
    rows = [res]
    if a.diff:
        res2, _ = render_views(a.diff, views, **kw)
        rows = [res, res2]
    tiles = []
    errs = []
    for k, v in enumerate(views):
        col = []
        for r, src in zip(rows, [a.sh, a.diff]):
            img, err = r[k]
            if img is None:
                errs.append('%s az %g el %g: %s' % (os.path.basename(src), v[0], v[1], err))
                t = Image.new('RGB', (W, H), (90, 0, 0)); _label(t, 'FA CRASH: ' + err[:70])
            else: t = Image.fromarray(img)
            col.append(_label(t, '%s az %g el %g' % (os.path.basename(src), v[0], v[1])))
        if a.diff and rows[0][k][0] is not None and rows[1][k][0] is not None:
            m = (rows[0][k][0] != rows[1][k][0]).any(2)
            dimg = (rows[1][k][0] // 3).copy(); dimg[m] = (255, 0, 255)
            col.append(_label(Image.fromarray(dimg), 'diff: %d px' % int(m.sum())))
        tiles.append(col)
    if len(tiles) == 1 and len(tiles[0]) == 1:
        out = tiles[0][0]
    else:
        nc = len(tiles[0])
        per = nc if nc > 1 else 1
        cols = 1 if nc > 1 else min(4, len(tiles))
        if nc > 1:   # diff: each view is a row of (A, B, diff)
            out = Image.new('RGB', (W * nc, H * len(tiles)))
            for r, col in enumerate(tiles):
                for c, t in enumerate(col): out.paste(t, (c * W, r * H))
        else:
            rws = (len(tiles) + cols - 1) // cols
            out = Image.new('RGB', (W * cols, H * rws))
            for k, col in enumerate(tiles): out.paste(col[0], ((k % cols) * W, (k // cols) * H))
        if a.scale == 1.0: a.scale = 0.5
    if a.scale != 1.0: out = out.resize((int(out.width * a.scale), int(out.height * a.scale)), Image.LANCZOS)
    out.save(a.out)
    print('%s: %s, %d view(s), textures %s' % (a.out, os.path.basename(a.sh), len(views),
          sorted({n for n, r in f.tex_log if r and n != 'module'})))
    for e in errs: print('FA CRASH', e)
    return 1 if errs else 0


if __name__ == '__main__':
    sys.exit(main())

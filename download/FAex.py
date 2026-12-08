"""
kuoyichen (hawke) build 2026/06, inspired by ohyeah2389
2026/12: hitboxScale / playerHitboxScale config keys (projectile hit box
size for other objects / for your own aircraft, default 1.0)
2026/12/07: textured span fix for widths > 1024 (broken striped textures from
x=256 on carrier decks, fire, etc. at 1280x1024)
2026/12/08: HUD message lines (the 3 system message lines at the bottom of
the HUD) get their own colour: autoMsgColor = true picks light text over dark
backgrounds (sea, land, cockpit) and black text over light ones (sky)
2026/12/08: autohudColor = true does the same for the whole HUD (text and lines
in one colour, chosen each frame by the share of bright pixels in the HUD area)
"""

import ctypes
import ctypes.wintypes as wt
import os
import sys
import zlib

EXE_NAME = "FA.EXE"
CONFIG_NAME = "FAex_Config.txt"
VALID_CRC32S = (0xD4A6F273, 0x7EE82875)

HUD_PATCH_ADDRS = (
    0x00406323, 0x0040632E, 0x004063DE, 0x004063E9,
    0x004064BB, 0x004064C6, 0x0040665B, 0x00406666,
    0x004068E6, 0x004068F1,
)

# Each view update the game pulls the HUD anchor down until the HUD image
# bottom reaches the viewport bottom Y ([0x55C024]), which bottom-aligns the
# 600px HUD at any resolution. Replacing that load with an immediate re-targets
# the clamp so the HUD sits vertically centered instead.
HUD_CLAMP_ADDR   = 0x00406D1B  # A1 24 C0 55 00 (mov eax,[0x55C024]) -> B8 imm32
HUD_IMAGE_HEIGHT = 600

# Fill the space under the centered HUD via a stub replacing the HUD blit
# call at HUD_DRAW_CALL_ADDR:
#
#  - largerHUDpic: the HUD art itself is an oversized 2201x913 picture with a
#    painted dashboard (content padded 300px each side). The game anchors art
#    by its top-left corner, so the stub shifts the blit x by -300 to re-center
#    the original portion; panning still works as the game's own x varies under
#    the offset.
HUD_DRAW_CALL_ADDR = 0x004074B1  # E8 -> call 0x4B7FE0 (HUD image blit)
FN_BLIT            = 0x004B7FE0  # (0, img, 0, 0, dest, x, y, w, h) ret 0x24

LARGER_HUD_X_OFFSET = -300       # 2201x913 art padded 300px each side

RES_WIDTH_ADDR_1  = 0x0045DDCA  # mov word ptr [0x0055C06A], width
RES_WIDTH_ADDR_2  = 0x0045DC4B  # push imm32 width
RES_HEIGHT_ADDR_1 = 0x0045DDD3  # mov word ptr [0x0055C06C], height
RES_HEIGHT_ADDR_2 = 0x0045DC46  # push imm32 height

# Horizon scanline loop counter: original FE C9 (dec cl, 8-bit) overflows when
# scanlines > 255, causing corruption at resolutions wider/taller than 1024.
# Patch to 66 49 (dec cx, 16-bit) to support up to 65535 scanlines.
SCANLINE_LOOP_ADDR = 0x004C7C3C  # file offset 0x0C703C; FE C9 (dec cl) -> 66 49 (dec cx)

# Textured span fillers: four copies of the same affine texture span loop
# (0x449D.., 0x4C9D.., 0x4CA6.., 0x4CAB..) draw 4 pixels per pass and keep the
# pass count in CL (8-bit): "shr eax,2 / mov cl,al / sub edi,4 ... dec cl /
# jnz". A span longer than 1023 pixels has len/4 > 255, so only (len/4) mod 256
# passes run: a full 1280-wide span draws just 256 pixels and leaves the rest
# of the line holding the previous frame -> striped mesh from x=256. The
# low 16 bits of ECX are free (U is kept in the top 16 bits, all steps are
# <<16), so the launcher widens the counter to CX:
#   mov cl,al / sub edi,4  -> call stub (mov cx,ax / sub edi,4 / ret)
#   dec cl                 -> dec cx  (66 49)
TEXSPAN_SITES = (  # (addr of "8A C8 83 EF 04", addr of "FE C9")
    (0x00449DCE, 0x00449E30),
    (0x004C9D6B, 0x004C9DD1),
    (0x004CA67F, 0x004CA6E5),
    (0x004CABAD, 0x004CAC13),
)
TEXSPAN_STUB = b"\x66\x8B\xC8\x83\xEF\x04\xC3"  # mov cx,ax; sub edi,4; ret

# Projectile hit box scale (hitboxScale, default 1.0 = no change).
# FA tests a bullet/missile segment against the target's SH F2 box in the clip
# routine 0x42D050 (box words at [esp+0x1E0..0x1F4], <<8), after a sphere
# quick-reject in 0x42C9B0 (SH F2 radius). Both spots carry the projectile
# margin add (stock +50, 0 with the realistic-hitbox EXE) and only run for a
# projectile hitting an object whose typedef has a 0x1E00 flag (every
# aircraft). The launcher replaces those adds with calls to stubs that scale
# the box (and, when growing, the sphere) about the object origin, then do
# the original add. Missiles/bombs use the same test, so it scales for them too.
HITBOX_BOX_ADDR    = 0x0042D10B  # 05 imm32  (add eax, pad<<8)   -> call stub
HITBOX_SPHERE_ADDR = 0x0042CB84  # 81 C2 imm32 (add edx, pad<<8) -> call stub; nop
HITBOX_SCALE_MIN, HITBOX_SCALE_MAX = 0.1, 10.0
# playerHitboxScale: separate scale when the target is the local player's own
# aircraft (u16 object index at 0x520A1C; the target's index is the word the
# sphere test function 0x42C9B0 keeps at [esp+0x16]). The sphere stub runs
# first for each target, picks the scale and stores it for the box stub.
PLAYER_INDEX_ADDR = 0x00520A1C
HITBOX_DATA_OFF   = 0x80

# HUD message lines (autoMsgColor = true). 0x405E50 draws the radio/status line and the
# message lines at the bottom of the screen after the cockpit art. It sets the
# text colour once from the .HUD colour byte (0x5213D2 = record 0x72), so the
# messages always have the same colour as the HUD symbology. The launcher
# replaces both text calls (call 0x4986B0) with a stub that picks a colour for
# each line, then jumps to the original text routine:
#   - measures the line (0x4989F0 width, font height [[0x55BDD8]]), clips it
#     to the view (0x55BE20/0x55BEDC x, 0x556D60/0x55C024 y),
#   - reads the pixels already drawn under it (bitmap [0x501504]: +2 pitch,
#     +0xA pixels; every 2nd pixel, every row), brightness 2R+5G+B through the
#     current palette 0x583DC0 (6-bit, 8-bit detected),
#   - more than half the pixels brighter than AUTO_BRIGHT_PCT -> dark colour,
#     else light colour,
#   - takes the palette entry nearest that RGB and sets it (0x497680).
MSG_TEXT_CALLS = (0x00405EB7, 0x00405F1E)  # E8 -> call 0x4986B0
FN_TEXT        = 0x004986B0
MSG_STUB = bytes.fromhex(
    "6083ec2089ce89d78b4c2448b8f0894900ffd089c5f64424440174078d4dffd1"
    "f929cef644244402740329ee468d5c2effa120be550039c67d0289c6a1dcbe55"
    "0039c37e0289c389742408895c240ca1d8bd55008b008d5407ffa1606d550039"
    "c77d0289c7a124c0550039c27e0289c28954241031c0b9000300000a81bf3d58"
    "00e2f83c3f7602b102894c241431c0890424894424048b1d041550008b430289"
    "4424188b430a8944241c3b7c24107f5789f80faf4424180344241c8b7424083b"
    "74240c7f3f0fb614308d14520fb69ac03d58000fb6aac13d58000fb692c23d58"
    "008d1c5a8d6cad0001eb8a4c2414d3eb81fb333333337603ff0424ff44240483"
    "c602ebbb47eba38b4c2404bb111111118b042401c039c87605bb22222222895c"
    "2418c744241cffffff7f31ff31f68d147f31ed0fb682c03d58008a4c2414d3e8"
    "0fb64c241829c80fafc001c50fb682c13d58008a4c2414d3e80fb64c241929c8"
    "0fafc001c50fb682c23d58008a4c2414d3e80fb64c241a29c80fafc001c53b6c"
    "241c7306896c241c89fe4781ff00010000729b89f1b880764900ffd083c42061"
    "68b0864900c3"
)
MSG_LUM_MAX = 8 * 63          # 2R+5G+B with 6-bit components
AUTO_LIGHT_RGB  = (128, 255, 128)  # light green over dark backgrounds
AUTO_DARK_RGB   = (0, 0, 0)        # black over light backgrounds (sky)
AUTO_BRIGHT_PCT = 50               # pixel brightness that counts as "bright"

# HUD symbology (autohudColor = true). The HUD draw (0x406AD0..0x40AB00) sets the
# HUD colour from 0x5213D2 at 0x406AD6, again at 0x4073B5/0x4074C8 and in the
# target box routine at 0x40A8E8 (each "mov cl,[0x5213D2]"). All HUD text and
# lines use that colour, so one choice per frame keeps the whole HUD one colour:
#   hud_start (0x406AD6, before the cockpit art is drawn, so only the 3D view is
#     read): samples the HUD area = HUD box (record 0x62, screen pixels at
#     0x5213C2, from the HUD centre 0x521D94) widened to 2x its width and 1.5x
#     its height (the side/bottom texts sit outside the box); more than half
#     the pixels bright -> dark colour, else light colour.
#   hud_reuse (the other loads): the colour picked at hud_start.
# The blob is assembled relative to 0; HUD_RELOCS are dwords that get the stub
# address added (+0x800 holds the chosen colour).
HUD_COL_START = 0x00406AD6
HUD_COL_REUSE = (0x004073B5, 0x004074C8, 0x0040A8E8)
HUD_COL_LOAD  = bytes.fromhex("8A0DD2135200")  # mov cl,[0x5213D2]
HUD_STUB = bytes.fromhex(
    "600fbf05c61352000fbf35941d520029c68d5c46ff0fbf3d961d52000fbf05c4"
    "13520001c70fbf05c81352008d1440d1fa8d5417ffbd03000000e81700000088"
    "0d08080000610fb60d08080000c30fb60d08080000c383ec24896c2420a120be"
    "550039c67d0289c6a1dcbe550039c37e0289c3a1606d550039c77d0289c7a124"
    "c0550039c27e0289c289742408895c240c8954241031c0b9000300000a81bf3d"
    "5800e2f83c3f7602b102894c241431c0890424894424048b1d041550008b4302"
    "894424188b430a8944241c3b7c24107f5a89f80faf4424180344241c8b742408"
    "3b74240c7f3f0fb614308d14520fb69ac03d58000fb6aac13d58000fb692c23d"
    "58008d1c5a8d6cad0001eb8a4c2414d3eb81fb333333337603ff0424ff442404"
    "83c602ebbb037c2420eba08b4c2404bb111111118b042401c039c87605bb2222"
    "2222895c2418c744241cffffff7f31ff31f68d147f31ed0fb682c03d58008a4c"
    "2414d3e80fb64c241829c80fafc001c50fb682c13d58008a4c2414d3e80fb64c"
    "241929c80fafc001c50fb682c23d58008a4c2414d3e80fb64c241a29c80fafc0"
    "01c53b6c241c7306896c241c89fe4781ff00010000729b89f183c424c3"
)
HUD_RELOCS = (65, 73, 81)
HUD_SYMS = {'hud_start': 0, 'hud_reuse': 78}

CREATE_SUSPENDED        = 0x00000004
MEM_COMMIT_RESERVE      = 0x00003000
PAGE_EXECUTE_READ       = 0x20
PAGE_EXECUTE_READWRITE  = 0x40
MB_ICONERROR            = 0x10


class STARTUPINFOA(ctypes.Structure):
    _fields_ = [
        ("cb",              wt.DWORD),
        ("lpReserved",      wt.LPSTR),
        ("lpDesktop",       wt.LPSTR),
        ("lpTitle",         wt.LPSTR),
        ("dwX",             wt.DWORD),
        ("dwY",             wt.DWORD),
        ("dwXSize",         wt.DWORD),
        ("dwYSize",         wt.DWORD),
        ("dwXCountChars",   wt.DWORD),
        ("dwYCountChars",   wt.DWORD),
        ("dwFillAttribute", wt.DWORD),
        ("dwFlags",         wt.DWORD),
        ("wShowWindow",     wt.WORD),
        ("cbReserved2",     wt.WORD),
        ("lpReserved2",     ctypes.POINTER(wt.BYTE)),
        ("hStdInput",       wt.HANDLE),
        ("hStdOutput",      wt.HANDLE),
        ("hStdError",       wt.HANDLE),
    ]


class PROCESS_INFORMATION(ctypes.Structure):
    _fields_ = [
        ("hProcess",    wt.HANDLE),
        ("hThread",     wt.HANDLE),
        ("dwProcessId", wt.DWORD),
        ("dwThreadId",  wt.DWORD),
    ]


_kernel32 = ctypes.WinDLL("kernel32", use_last_error=True)
_user32   = ctypes.WinDLL("user32",   use_last_error=True)

_kernel32.CreateProcessA.argtypes = [
    wt.LPCSTR, wt.LPSTR, wt.LPVOID, wt.LPVOID, wt.BOOL,
    wt.DWORD, wt.LPVOID, wt.LPCSTR,
    ctypes.POINTER(STARTUPINFOA), ctypes.POINTER(PROCESS_INFORMATION),
]
_kernel32.CreateProcessA.restype = wt.BOOL

_kernel32.VirtualAllocEx.argtypes = [
    wt.HANDLE, wt.LPVOID, ctypes.c_size_t, wt.DWORD, wt.DWORD,
]
_kernel32.VirtualAllocEx.restype = wt.LPVOID

_kernel32.VirtualProtectEx.argtypes = [
    wt.HANDLE, wt.LPVOID, ctypes.c_size_t, wt.DWORD, ctypes.POINTER(wt.DWORD),
]
_kernel32.VirtualProtectEx.restype = wt.BOOL

_kernel32.WriteProcessMemory.argtypes = [
    wt.HANDLE, wt.LPVOID, wt.LPCVOID, ctypes.c_size_t,
    ctypes.POINTER(ctypes.c_size_t),
]
_kernel32.WriteProcessMemory.restype = wt.BOOL

_kernel32.ResumeThread.argtypes = [wt.HANDLE]
_kernel32.ResumeThread.restype  = wt.DWORD

_kernel32.TerminateProcess.argtypes = [wt.HANDLE, wt.UINT]
_kernel32.TerminateProcess.restype  = wt.BOOL

_kernel32.CloseHandle.argtypes = [wt.HANDLE]
_kernel32.CloseHandle.restype  = wt.BOOL

_user32.MessageBoxW.argtypes = [wt.HWND, wt.LPCWSTR, wt.LPCWSTR, wt.UINT]
_user32.MessageBoxW.restype  = ctypes.c_int


def fail(msg):
    print(f"[!] {msg}", file=sys.stderr)
    _user32.MessageBoxW(None, msg, "FA Launcher", MB_ICONERROR)
    sys.exit(1)


def info(msg):
    print(f"[*] {msg}")


def file_crc32(path):
    with open(path, "rb") as f:
        return zlib.crc32(f.read()) & 0xFFFFFFFF


def parse_config(path):
    cfg = {
        "hudPatch": False,
        "hudCenter": False,
        "largerHUDpic": False,
        "forceResolution": False,
        "resolutionWidth": 0,
        "resolutionHeight": 0,
        "hitboxScale": 1.0,
        "playerHitboxScale": 1.0,
        "autohudColor": True,
        "autoMsgColor": True,
    }
    with open(path, "r", encoding="utf-8") as f:
        for raw in f:
            line = raw.strip()
            if not line or line.startswith("#"):
                continue
            if " = " not in line:
                fail(f"Config parse error: {line!r}")
            key, _, value = line.partition(" = ")
            if key in ("hudPatch", "hudCenter", "largerHUDpic",
                       "forceResolution", "autohudColor", "autoMsgColor"):
                if value not in ("true", "false"):
                    fail(f"Value for '{key}' must be true or false")
                cfg[key] = value == "true"
            elif key in ("resolutionWidth", "resolutionHeight"):
                cfg[key] = int(value)
            elif key in ("hitboxScale", "playerHitboxScale"):
                try:
                    v = float(value)
                except ValueError:
                    fail(f"Value for '{key}' must be a number like 1.0, 0.8 or 1.2")
                if not (HITBOX_SCALE_MIN <= v <= HITBOX_SCALE_MAX):
                    fail(f"{key} must be between {HITBOX_SCALE_MIN} and {HITBOX_SCALE_MAX}")
                cfg[key] = v
            else:
                fail(f"Unknown config key: {key}")
    return cfg


def write_mem(hproc, addr, data):
    written = ctypes.c_size_t(0)
    ok = _kernel32.WriteProcessMemory(
        hproc, ctypes.c_void_p(addr), data, len(data), ctypes.byref(written),
    )
    if not ok or written.value != len(data):
        fail(f"WriteProcessMemory failed addr=0x{addr:08X} err={ctypes.get_last_error()}")


def protect_mem(hproc, addr, size, new_protect):
    old = wt.DWORD(0)
    ok = _kernel32.VirtualProtectEx(
        hproc, ctypes.c_void_p(addr), size, new_protect, ctypes.byref(old),
    )
    if not ok:
        fail(f"VirtualProtectEx failed addr=0x{addr:08X} err={ctypes.get_last_error()}")
    return old.value


def build_xoffset_stub(stub_addr, x_offset):
    """Stub replacing the HUD blit call: shift the x arg, jump to the blitter."""
    code = bytearray()
    code += (b"\x81\x44\x24\x18"                                    # add dword [esp+0x18],imm
             + (x_offset & 0xFFFFFFFF).to_bytes(4, "little"))
    rel = (FN_BLIT - (stub_addr + len(code) + 5)) & 0xFFFFFFFF
    code += b"\xE9" + rel.to_bytes(4, "little")                     # jmp blitter
    return bytes(code)


def inject_hud_stub(hproc, cfg):
    stub_addr = _kernel32.VirtualAllocEx(
        hproc, None, 0x1000, MEM_COMMIT_RESERVE, PAGE_EXECUTE_READWRITE,
    )
    if not stub_addr:
        fail(f"VirtualAllocEx failed err={ctypes.get_last_error()}")
    stub = build_xoffset_stub(stub_addr, LARGER_HUD_X_OFFSET)
    write_mem(hproc, stub_addr, stub)
    info(f"largerHUDpic stub injected at 0x{stub_addr:08X} ({len(stub)} bytes)")
    rel = (stub_addr - (HUD_DRAW_CALL_ADDR + 5)) & 0xFFFFFFFF
    return (HUD_DRAW_CALL_ADDR, b"\xE8" + rel.to_bytes(4, "little"))


def exe_bytes(va, n):
    """Read n bytes of FA.EXE on disk at virtual address va (.text section)."""
    with open(EXE_NAME, "rb") as f:
        f.seek(va - 0x401000 + 0x400)
        return f.read(n)


def build_hitbox_stubs(stub_addr, scale, player_scale, box_pad, sphere_pad):
    """Two stubs: sphere scaler (runs first, picks the scale for this target
    and stores it) and box scaler (uses the stored scale).
    Returns (code, sphere_offset)."""
    ke = int(round(scale * 65536))
    kp = int(round(player_scale * 65536))
    data = stub_addr + HITBOX_DATA_OFF
    d32 = lambda v: (v & 0xFFFFFFFF).to_bytes(4, "little")
    box = bytearray()
    box += b"\x50"                                   # push eax
    box += b"\x56"                                   # push esi
    box += b"\x8D\xB4\x24" + d32(0x1E0 + 12)          # lea esi,[esp+0x1EC] (box)
    box += b"\xB9\x06\x00\x00\x00"                   # mov ecx,6
    loop = len(box)
    box += b"\x8B\x06"                               # mov eax,[esi]
    box += b"\x8B\x15" + d32(data)                   # mov edx,[scale]
    box += b"\xF7\xEA"                               # imul edx  (edx:eax)
    box += b"\x0F\xAC\xD0\x10"                       # shrd eax,edx,16
    box += b"\x89\x06"                               # mov [esi],eax
    box += b"\x83\xC6\x04"                           # add esi,4
    box += b"\x49"                                   # dec ecx
    box += b"\x75" + bytes(((loop - (len(box) + 2)) & 0xFF,))  # jnz loop
    box += b"\x5E"                                   # pop esi
    box += b"\x58"                                   # pop eax
    box += b"\x05" + d32(box_pad)                    # add eax,pad (original)
    box += b"\xC3"                                   # ret
    sph_off = (len(box) + 15) & ~15
    sph = bytearray()
    sph += b"\x50"                                   # push eax
    sph += b"\x66\x8B\x44\x24\x1E"                   # mov ax,[esp+0x1E] (target index)
    sph += b"\x66\x3B\x05" + d32(PLAYER_INDEX_ADDR)   # cmp ax,[player index]
    sph += b"\xB8" + d32(ke)                         # mov eax,ke
    sph += b"\x75\x05"                               # jne +5
    sph += b"\xB8" + d32(kp)                         # mov eax,kp
    sph += b"\xA3" + d32(data)                       # mov [scale],eax
    sph += b"\x3D\x00\x00\x01\x00"                   # cmp eax,0x10000
    sph += b"\x7D\x05"                               # jge +5  (sphere only grows)
    sph += b"\xB8\x00\x00\x01\x00"                   # mov eax,0x10000
    sph += b"\x8B\xC8"                               # mov ecx,eax
    sph += b"\x8B\xC2"                               # mov eax,edx
    sph += b"\xF7\xE9"                               # imul ecx
    sph += b"\x0F\xAC\xD0\x10"                       # shrd eax,edx,16
    sph += b"\x8B\xD0"                               # mov edx,eax
    sph += b"\x58"                                   # pop eax
    sph += b"\x81\xC2" + d32(sphere_pad)            # add edx,pad (original)
    sph += b"\xC3"                                   # ret
    code = bytes(box) + b"\xCC" * (sph_off - len(box)) + bytes(sph)
    assert len(code) <= HITBOX_DATA_OFF
    code += b"\xCC" * (HITBOX_DATA_OFF - len(code)) + d32(ke)
    return code, sph_off


def inject_hitbox_stub(hproc, scale, player_scale):
    box_orig = exe_bytes(HITBOX_BOX_ADDR, 5)
    sph_orig = exe_bytes(HITBOX_SPHERE_ADDR, 6)
    if box_orig[0] != 0x05 or sph_orig[:2] != b"\x81\xC2":
        fail(f"hitboxScale: unexpected code in {EXE_NAME} at 0x{HITBOX_BOX_ADDR:08X}/"
             f"0x{HITBOX_SPHERE_ADDR:08X} ({box_orig.hex()} {sph_orig.hex()})")
    box_pad = int.from_bytes(box_orig[1:5], "little", signed=True)
    sph_pad = int.from_bytes(sph_orig[2:6], "little", signed=True)
    stub_addr = _kernel32.VirtualAllocEx(
        hproc, None, 0x1000, MEM_COMMIT_RESERVE, PAGE_EXECUTE_READWRITE,
    )
    if not stub_addr:
        fail(f"VirtualAllocEx failed err={ctypes.get_last_error()}")
    code, sph_off = build_hitbox_stubs(stub_addr, scale, player_scale,
                                       box_pad, sph_pad)
    write_mem(hproc, stub_addr, code)
    info(f"hitboxScale {scale:g}, playerHitboxScale {player_scale:g} stub injected "
         f"at 0x{stub_addr:08X} (projectile pad {box_pad >> 8})")
    rel_b = (stub_addr - (HITBOX_BOX_ADDR + 5)) & 0xFFFFFFFF
    rel_s = (stub_addr + sph_off - (HITBOX_SPHERE_ADDR + 5)) & 0xFFFFFFFF
    return [(HITBOX_BOX_ADDR, b"\xE8" + rel_b.to_bytes(4, "little")),
            (HITBOX_SPHERE_ADDR, b"\xE8" + rel_s.to_bytes(4, "little") + b"\x90")]


def inject_texspan_stub(hproc):
    for setup, dec in TEXSPAN_SITES:
        if exe_bytes(setup, 5) != b"\x8A\xC8\x83\xEF\x04" or \
           exe_bytes(dec, 2) != b"\xFE\xC9":
            fail(f"texture span fix: unexpected code in {EXE_NAME} at "
                 f"0x{setup:08X}/0x{dec:08X}")
    stub_addr = _kernel32.VirtualAllocEx(
        hproc, None, 0x1000, MEM_COMMIT_RESERVE, PAGE_EXECUTE_READWRITE,
    )
    if not stub_addr:
        fail(f"VirtualAllocEx failed err={ctypes.get_last_error()}")
    write_mem(hproc, stub_addr, TEXSPAN_STUB)
    info(f"texture span fix stub injected at 0x{stub_addr:08X}")
    patches = []
    for setup, dec in TEXSPAN_SITES:
        rel = (stub_addr - (setup + 5)) & 0xFFFFFFFF
        patches.append((setup, b"\xE8" + rel.to_bytes(4, "little")))
        patches.append((dec, b"\x66\x49"))  # dec cl -> dec cx
    return patches


def inject_msg_stub(hproc, cfg):
    for a in MSG_TEXT_CALLS:
        b = exe_bytes(a, 5)
        if b[0] != 0xE8 or (a + 5 + int.from_bytes(b[1:], "little", signed=True)) \
                & 0xFFFFFFFF != FN_TEXT:
            fail(f"autoMsgColor: unexpected code in {EXE_NAME} at 0x{a:08X} ({b.hex()})")
    code = MSG_STUB
    for ph, val in color_params().items():
        code = code.replace(ph, val)
    stub_addr = _kernel32.VirtualAllocEx(
        hproc, None, 0x1000, MEM_COMMIT_RESERVE, PAGE_EXECUTE_READWRITE,
    )
    if not stub_addr:
        fail(f"VirtualAllocEx failed err={ctypes.get_last_error()}")
    write_mem(hproc, stub_addr, code)
    info(f"HUD message colour (auto) stub injected at 0x{stub_addr:08X}")
    return [(a, b"\xE8" + ((stub_addr - (a + 5)) & 0xFFFFFFFF).to_bytes(4, "little"))
            for a in MSG_TEXT_CALLS]


def color_params():
    six = lambda rgb: bytes(v >> 2 for v in rgb) + b"\x00"
    thr = AUTO_BRIGHT_PCT * MSG_LUM_MAX // 100
    return {b"\x11" * 4: six(AUTO_LIGHT_RGB),
            b"\x22" * 4: six(AUTO_DARK_RGB),
            b"\x33" * 4: thr.to_bytes(4, "little")}


def inject_hud_color_stub(hproc, cfg):
    for a in (HUD_COL_START,) + HUD_COL_REUSE:
        if exe_bytes(a, 6) != HUD_COL_LOAD:
            fail(f"autohudColor: unexpected code in {EXE_NAME} at 0x{a:08X}")
    stub_addr = _kernel32.VirtualAllocEx(
        hproc, None, 0x1000, MEM_COMMIT_RESERVE, PAGE_EXECUTE_READWRITE,
    )
    if not stub_addr:
        fail(f"VirtualAllocEx failed err={ctypes.get_last_error()}")
    code = bytearray(HUD_STUB)
    for r in HUD_RELOCS:
        v = int.from_bytes(code[r:r + 4], "little") + stub_addr
        code[r:r + 4] = (v & 0xFFFFFFFF).to_bytes(4, "little")
    code = bytes(code)
    for ph, val in color_params().items():
        code = code.replace(ph, val)
    write_mem(hproc, stub_addr, code + b"\x00" * (0x800 - len(code)) + b"\x00" * 16)
    info(f"HUD colour (auto) stub injected at 0x{stub_addr:08X}")
    rel = lambda frm, to: ((to - (frm + 5)) & 0xFFFFFFFF).to_bytes(4, "little")
    patches = []
    patches.append((HUD_COL_START, b"\xE8" + rel(HUD_COL_START, stub_addr + HUD_SYMS["hud_start"]) + b"\x90"))
    for a in HUD_COL_REUSE:
        patches.append((a, b"\xE8" + rel(a, stub_addr + HUD_SYMS["hud_reuse"]) + b"\x90"))
    return patches


def build_patches(cfg):
    patches = []

    if cfg["hudPatch"]:
        for a in HUD_PATCH_ADDRS:
            patches.append((a, b"\x90\x90"))

    if cfg["largerHUDpic"] and not cfg["hudCenter"]:
        fail("largerHUDpic requires hudCenter")

    if cfg["hudCenter"]:
        h = cfg["resolutionHeight"]
        if not (cfg["hudPatch"] and cfg["forceResolution"]):
            fail("hudCenter requires hudPatch and forceResolution")
        if h <= HUD_IMAGE_HEIGHT:
            fail(f"hudCenter requires resolutionHeight > {HUD_IMAGE_HEIGHT}")
        clamp_y = (h + HUD_IMAGE_HEIGHT) // 2 - 1
        patches.append((HUD_CLAMP_ADDR, b"\xB8" + clamp_y.to_bytes(4, "little")))

    if cfg["forceResolution"]:
        w = cfg["resolutionWidth"]
        h = cfg["resolutionHeight"]
        if not (0 <= w <= 32767 and 0 <= h <= 32767):
            fail(f"Invalid resolution: {w}x{h}")
        wlo, whi = w & 0xFF, (w >> 8) & 0xFF
        hlo, hhi = h & 0xFF, (h >> 8) & 0xFF

        patches.append((RES_WIDTH_ADDR_1,
            bytes((0x66, 0xC7, 0x05, 0x6A, 0xC0, 0x55, 0x00, wlo, whi))))
        patches.append((RES_WIDTH_ADDR_2,
            bytes((0x68, wlo, whi, 0x00, 0x00))))
        patches.append((RES_HEIGHT_ADDR_1,
            bytes((0x66, 0xC7, 0x05, 0x6C, 0xC0, 0x55, 0x00, hlo, hhi))))
        patches.append((RES_HEIGHT_ADDR_2,
            bytes((0x68, hlo, hhi, 0x00, 0x00))))

        if w > 1024 or h > 1024:
            # Switch horizon scanline loop from 8-bit (dec cl) to 16-bit (dec cx)
            patches.append((SCANLINE_LOOP_ADDR, b"\x66\x49"))

    return patches


def main():
    here = os.path.dirname(os.path.abspath(sys.argv[0]))
    os.chdir(here)

    if not os.path.exists(EXE_NAME):
        fail(f"{EXE_NAME} not found — please run this program from the game folder")
    if not os.path.exists(CONFIG_NAME):
        fail(f"{CONFIG_NAME} not found")

    info(f"Loading {CONFIG_NAME}")
    cfg = parse_config(CONFIG_NAME)

    info(f"Verifying {EXE_NAME} CRC32")
    crc = file_crc32(EXE_NAME)
    if crc not in VALID_CRC32S:
        fail(f"{EXE_NAME} CRC32 mismatch (got 0x{crc:08X}) — please use version 1.02f")

    info(f"Launching {EXE_NAME} (suspended)")
    si = STARTUPINFOA()
    si.cb = ctypes.sizeof(si)
    pi = PROCESS_INFORMATION()
    ok = _kernel32.CreateProcessA(
        EXE_NAME.encode("ascii"), None, None, None, False,
        CREATE_SUSPENDED, None, None,
        ctypes.byref(si), ctypes.byref(pi),
    )
    if not ok:
        fail(f"CreateProcess failed err={ctypes.get_last_error()}")

    try:
        patches = build_patches(cfg)
        if cfg["largerHUDpic"]:
            patches.append(inject_hud_stub(pi.hProcess, cfg))
        if cfg["forceResolution"] and cfg["resolutionWidth"] > 1024:
            patches += inject_texspan_stub(pi.hProcess)
        if cfg["autoMsgColor"]:
            patches += inject_msg_stub(pi.hProcess, cfg)
        if cfg["autohudColor"]:
            patches += inject_hud_color_stub(pi.hProcess, cfg)
        if cfg["hitboxScale"] != 1.0 or cfg["playerHitboxScale"] != 1.0:
            patches += inject_hitbox_stub(pi.hProcess, cfg["hitboxScale"],
                                          cfg["playerHitboxScale"])
        if patches:
            min_a = min(a for a, _ in patches)
            max_a = max(a + len(d) for a, d in patches)
            info(f"Applying {len(patches)} patch(es) (range 0x{min_a:08X}-0x{max_a:08X})")
            protect_mem(pi.hProcess, min_a, max_a - min_a, PAGE_EXECUTE_READWRITE)
            for addr, data in patches:
                write_mem(pi.hProcess, addr, data)
            protect_mem(pi.hProcess, min_a, max_a - min_a, PAGE_EXECUTE_READ)

        info("Resuming main thread")
        if _kernel32.ResumeThread(pi.hThread) == 0xFFFFFFFF:
            fail(f"ResumeThread failed err={ctypes.get_last_error()}")
        info(f"{EXE_NAME} launched")
    except SystemExit:
        _kernel32.TerminateProcess(pi.hProcess, 1)
        raise
    finally:
        _kernel32.CloseHandle(pi.hProcess)
        _kernel32.CloseHandle(pi.hThread)


if __name__ == "__main__":
    main()

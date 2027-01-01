#!/usr/bin/env python3
"""擊沉的船慢慢下沉（＋隨機側傾 / 一端翹起），只改殘骸 SH（不改 FA.EXE）。見 ship_sink.c。

用法：python3 sink_build.py SH/ESSEX_A.SH 輸出資料夾 [版本號] [KEY=值 ...]
  輸出 NAME_ver.SH + NAME.SH（官方名，同一份）。PIC 不變（殘骸原本的 _NAME_A.PIC / _NAMEW.PIC）。
  參數（預設見 DEF）：TTOT 秒（下沉總時間）、DELAY 秒（爆炸後幾秒開始沉）、RMIN/RMAX 側傾度數、PMIN/PMAX 俯仰度數、
  TVAR 每艘時間變化比例、NSLOT 同型同時記幾艘。

做法：
  * 每個 LOD 入口（header C8/A6 的 rel16，或 WASP 容器 F0 的 push）改指到包裝：
      F0 x86：ship_sink(CODE 起點, HDR, lod) → [EVAR]，接著跑 [EVAR]：原 LOD / C4 零件 / NONE（00 00）。
      C4 零件：C4 00 pos(x,上,前) 角度(0, 俯仰, 滾轉) rel16 → [6 byte 範圍標頭 = CODE+8..C] 48 00 rel16 → 原 LOD；後面 00 00。
  * 所有 82 頂點緩衝的範本、每個 FC 面（位置、長度、原本前 3 byte、用到的頂點）存成表，x86 每次畫都重寫。
  * 頂點對應：從每個 LOD 入口照 FA 的順序走，82 載入後的槽位 → 全域頂點編號。
"""
import math, os, struct, sys, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SHGEN = os.path.dirname(HERE)
sys.path[:0] = [SHGEN, os.path.join(SHGEN, 'ship_wake')]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from rotor_stop import build_pe, idata_one, asm, SIG
from wake_curve import find_hooks
import capstone
MD = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_32)

DEF = dict(TTOT=100.0, DELAY=4.0, RMIN=5.0, RMAX=25.0, PMIN=8.0, PMAX=28.0, TVAR=0.25, NSLOT=24, CLEAR=1)
HN = 26
(H_NV, H_NBLK, H_NFACE, H_NLOD, H_W, H_TTOT, H_DELAY, H_R0, H_RMIN, H_RMAX, H_PMIN, H_PMAX,
 H_BLK, H_TMPL, H_FACE, H_LOD, H_FLAG, H_NSLOT, H_SLOT, H_NONE, H_STATE, H_TVAR, H_LH, H_BH, H_UFT, H_CLEAR) = range(26)
SLOT_SZ = 24


def compile_c():
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, 's.o'); b = os.path.join(td, 's.bin')
        subprocess.run(['gcc', '-m32', '-O2', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector',
                        '-fno-asynchronous-unwind-tables', '-mno-sse', '-fno-jump-tables', '-fno-builtin', '-c',
                        os.path.join(HERE, 'ship_sink.c'), '-o', o], check=True)
        rel = subprocess.run(['objdump', '-r', o], capture_output=True, text=True).stdout
        assert 'R_386' not in rel, rel
        sym = subprocess.run(['nm', o], capture_output=True, text=True).stdout
        off = int(next(l.split()[0] for l in sym.splitlines() if l.endswith(' ship_sink')), 16)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
        return off, open(b, 'rb').read()


def face_len(c, p):
    fl = struct.unpack_from('<H', c, p + 1)[0]; q = p + 5
    if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
    k = c[q]; wide = fl & 0x400; q += 1
    idx = [struct.unpack_from('<H', c, q + 2 * i)[0] if wide else c[q + i] for i in range(k)]
    q += 2 * k if wide else k
    if fl & 4: q += k * (2 if fl & 0x100 else 4)
    return q - p, idx


def map_faces(c, entries):
    """從每個 LOD 入口照 FA 的順序走。回傳 (blocks [(82 位置, n, slot0)], faces {位置: (長度, [全域頂點])})。
    狀態 = 依序載入過的 82（位置）；槽位 s → 最後一個涵蓋 s 的 82。"""
    h = lambda p: struct.unpack_from('<h', c, p)[0]
    blocks = {}                                         # 82 位置 → (n, slot0)
    faces = {}
    seen = set()

    def resolve(state, s):
        for b in reversed(state):
            n, s0 = blocks[b]
            if s0 <= s < s0 + n: return (b, s - s0)
        raise ValueError('slot %d not loaded' % s)

    def go(p, state, depth=0):
        assert depth < 200
        for _ in range(100000):
            key = (p, state)
            if key in seen: return state
            seen.add(key)
            op = c[p]
            if op == 0x1E: return state
            if op == 0xBC: p += 2; continue
            if op == 0x38: p = p + 3 + h(p + 1); continue
            if op not in (0xFC, 0xF6) and c[p + 1] != 0: raise ValueError('unknown op %02x at %x' % (op, p))
            if op == 0x00: return state
            if op == 0x82:
                n, t = struct.unpack_from('<HH', c, p + 2); assert t % 8 == 0
                blocks[p] = (n, t // 8); state = state + (p,); p += 6 + 6 * n
            elif op == 0xFC:
                ln, idx = face_len(c, p)
                g = [resolve(state, s) for s in idx]
                if p in faces: assert faces[p] == (ln, g), ('face reached with two vertex maps', hex(p))
                faces[p] = (ln, g); p += ln
            elif op == 0xF6: p += 7
            elif op == 0x06:
                go(p + 16 + h(p + 14), state, depth + 1); go(p + 18 + h(p + 16), state, depth + 1); p += 18
            elif op in (0x0C, 0x0E, 0x10):
                go(p + 12 + h(p + 10), state, depth + 1); go(p + 14 + h(p + 12), state, depth + 1); p += 14
            elif op == 0x6C:
                go(p + 8 + h(p + 6), state, depth + 1); go(p + 10 + h(p + 8), state, depth + 1); p += 10
            elif op == 0x12: go(p + 4 + h(p + 2), state, depth + 1); p += 4
            elif op == 0x48: p = p + 4 + h(p + 2)
            elif op == 0xC4: raise ValueError('C4 part in a wreck LOD at %x (not handled)' % p)
            elif op == 0xC8: go(p + 8 + h(p + 6), state, depth + 1); p += 8
            elif op == 0xA6: go(p + 6 + h(p + 2), state, depth + 1); p += 6
            elif op == 0x96: p += 6
            elif op in (0x72, 0xAC, 0xB8, 0xCA, 0xDA): p += 4               # 72 = line between loaded slots (stock NIMZ_A wires)
            elif op in (0xB2, 0x70): p += 2
            elif op == 0x46: p += 2                               # 46 00：FA 設旗標 0x51D57B（近距離）後繼續
            elif op in (0xD0, 0xE0): p += 4
            elif op == 0x7A: p += 10
            elif op == 0x78: p += 12
            elif op == 0x42:
                q = p + 2
                while c[q]: q += 1
                p = q + 1
            elif op == 0xE2: p += 16
            elif op == 0xF2: p += 4
            elif op == 0x40:
                raise ValueError('op 40 animation in wreck at %x (not handled)' % p)
            elif op == 0xF0:
                for ins in MD.disasm(bytes(c[p + 2:p + 400]), p + 2):
                    if ins.mnemonic == 'push' and ins.op_str.startswith('0x'):
                        v = int(ins.op_str, 16) - 0x1000
                        if 0 < v < len(c) and c[v:v + 2] != b'\xff\x25': go(v, state, depth + 1)
                    if ins.mnemonic == 'ret': break
                return state
            else: raise ValueError('unknown op %02x at %x' % (op, p))
        return state

    for e in entries: go(e, ())
    return blocks, faces


def build(src, P):
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    names = [s['name'] for s in secs]
    code = secs[0]
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    sig = bytes(c).rfind(SIG)
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    VA = lambda off: 0x1000 + off
    H = find_hooks(c, sig)
    wasp = names == ['CODE', '.idata', '.reloc', '$$DOSX']
    if wasp: assert H['thunk'] is not None and H['push'], H
    else:
        assert names == ['CODE', '.reloc', '$$DOSX'] and sig + 9 == len(c), names
        assert struct.unpack_from('<II', d, pe + 24 + 96 + 40)[1] == 0, '原檔已有重定位'
    targets = []
    if H['e2'] is not None: targets.append(('e2', H['e2']))           # E2 + 82 型（ARLE/TICON/BALAO）：原本從 E2 開始（版面時換成 E2 副本）
    for f, base in H['rel']: targets.append((('rel', f), base + h16(f)))
    for imm, off in H['push']: targets.append((('push', imm), off))
    assert targets

    for _, t in targets:
        assert bytes(c[t:t + 5]) != b'\xF0\x00\x9C\x60\x6A', '已經是下沉版殘骸：請用加下沉之前的 _A.SH（見 README）'
    blocks, faces = map_faces(bytes(c), [t for _, t in targets])
    border = sorted(blocks)
    gbase = {}; nv = 0
    for b in border: gbase[b] = nv; nv += blocks[b][0]
    tmpl = []
    for b in border:
        n = blocks[b][0]
        tmpl += [struct.unpack_from('<hhh', c, b + 6 + 6 * k) for k in range(n)]
    ups = [v[2] for v in tmpl]
    W = min(ups)                                          # 水線 = 最低點（船身沒有水下部分）
    R0 = max(ups) - W + 2                                 # 最高點（艦島頂）離水線
    LH = max(abs(f) for x, f, u in tmpl) + 2; BH = max(abs(x) for x, f, u in tmpl) + 2
    fl = sorted(faces)

    # ---- 版面（全部插在 at0 起）------------------------------------------------------------
    f2t = 0x12 + struct.unpack_from('<H', c, 0x10)[0]
    at0 = f2t if wasp else sig
    assert (not wasp) or f2t < sig
    WRLEN = 28
    p = at0
    WR = {}
    for key, t in targets: WR[key] = p; p += WRLEN
    C4B = {}
    for key, t in targets: C4B[key] = p; p += 28                  # C4(16) 00 00 | hdr(6) 48 00 rel16
    NONE = p; p += 2
    E2C = None
    if H['e2'] is not None: E2C = p; p += 20                      # E2 貼圖指令副本 + 48 → 原本的 82（原 E2 位置被蓋成跳躍）
    UPD = p
    cfn, cbin = compile_c()
    ulen = len(asm(upd_src(UPD + 5, UPD + 0x4000, UPD + 0x5000, UPD + 0x6000, 0), VA(UPD))) + 4
    CFN = UPD + ulen
    p = CFN + len(cbin); p += (-p) % 4
    HDR = p; p += 4 * HN
    EVAR = p; p += 4
    STATE = p; p += 4 * 8
    SLOTS = p; p += SLOT_SZ * P['NSLOT']
    BLK = p; p += 6 * len(border)
    TMPL = p; p += 6 * nv
    FACE = p; p += sum(8 + 2 * len(faces[f][1]) for f in fl)
    LOD = p; p += 4 * len(targets)
    FLAG = p; p += nv
    end = p
    L = end - at0
    newoff = (lambda o: o + L if o >= at0 else o) if wasp else (lambda o: o)
    for b in border: assert b < at0
    for f in fl: assert f < at0

    if wasp:
        thunk_va = VA(H['thunk'] + L)
    else:
        thunk = end + 9 + ((-(end + 9)) % 16)
        idfn, iat_off = idata_one()
        idata_va = (VA(thunk + 6) + 0xFFF) // 0x1000 * 0x1000
        thunk_va = VA(thunk)

    ins = bytearray()
    relocs = []
    sx, su, sf = struct.unpack_from('<hhh', c, 8)                 # 物件大小（x, 上, 前）→ C4 範圍標頭
    for li, (key, t) in enumerate(targets):
        at = WR[key]
        b = bytearray(b'\xF0\x00\x9C\x60\x6A' + bytes([li]) + b'\xE8' + struct.pack('<i', UPD - (at + 11)) + b'\x83\xC4\x04\x61\x9D')
        b += b'\xFF\x35'; relocs.append(at + len(b)); b += struct.pack('<I', VA(EVAR))
        b += b'\x68'; relocs.append(at + len(b)); b += struct.pack('<I', thunk_va)
        b += b'\xC3'
        assert len(b) == WRLEN, len(b)
        ins += b
    tgt_new = {}
    for key, t in targets: tgt_new[key] = E2C if key == 'e2' else newoff(t)
    for li, (key, t) in enumerate(targets):
        t = tgt_new[key]
        at = C4B[key]
        stub = at + 18 + 6
        b = b'\xC4\x00' + struct.pack('<6h', 0, 0, 0, 0, 0, 0) + struct.pack('<h', stub - (at + 16)) + b'\x00\x00'
        b += struct.pack('<hhh', sx, su, sf) + b'\x48\x00' + struct.pack('<h', t - (stub + 4))
        assert -32768 <= t - (stub + 4) < 32768
        assert len(b) == 28
        ins += b
    ins += b'\x00\x00'
    if E2C is not None:
        hi = H['e2']
        ins += bytes(c[hi:hi + 16]) + b'\x48\x00' + struct.pack('<h', newoff(hi + 16) - (E2C + 20))
    upd = asm(upd_src(UPD + 5, CFN + cfn, HDR, EVAR, 0), VA(UPD))
    assert len(upd) <= ulen
    ins += upd + b'\x90' * (ulen - len(upd)) + cbin + bytes(HDR - CFN - len(cbin))
    hdr = [0] * HN
    hdr[H_NV] = nv; hdr[H_NBLK] = len(border); hdr[H_NFACE] = len(fl); hdr[H_NLOD] = len(targets)
    hdr[H_W] = W; hdr[H_TTOT] = round(P['TTOT'] * 256); hdr[H_DELAY] = round(P['DELAY'] * 256); hdr[H_R0] = R0
    deg = lambda a: round(a * 65536 / 360)
    hdr[H_RMIN], hdr[H_RMAX], hdr[H_PMIN], hdr[H_PMAX] = deg(P['RMIN']), deg(P['RMAX']), deg(P['PMIN']), deg(P['PMAX'])
    hdr[H_BLK] = BLK                                              # 新增區塊內的位移（at0 起）本身就是新座標
    hdr[H_TMPL] = TMPL; hdr[H_FACE] = FACE; hdr[H_LOD] = LOD; hdr[H_FLAG] = FLAG
    hdr[H_NSLOT] = P['NSLOT']; hdr[H_SLOT] = SLOTS; hdr[H_NONE] = NONE; hdr[H_STATE] = STATE
    hdr[H_TVAR] = round(P['TVAR'] * 1024); hdr[H_LH] = LH; hdr[H_BH] = BH
    hdr[H_UFT] = 1 << struct.unpack_from('<H', c, 6)[0]; hdr[H_CLEAR] = P['CLEAR']    # 2^(shift-8) 呎 ×256
    ins += struct.pack('<%di' % HN, *hdr)
    ins += bytes(4) + bytes(32) + bytes(SLOT_SZ * P['NSLOT'])
    for b in border:
        ins += struct.pack('<HHH', newoff(b), blocks[b][0], gbase[b])
    for v in tmpl: ins += struct.pack('<hhh', *v)
    for f in fl:
        ln, g = faces[f]
        assert ln >= 3 and ln - 3 < 32768
        ins += struct.pack('<HH', newoff(f), ln) + bytes(c[f:f + 3]) + bytes([len(g)])
        ins += b''.join(struct.pack('<H', gbase[b] + k) for b, k in g)
    for key, t in targets: ins += struct.pack('<HH', C4B[key], tgt_new[key])
    ins += bytes(nv)
    assert at0 + len(ins) == end, (hex(at0 + len(ins)), hex(end))

    # 接上各 LOD 入口
    if H['e2'] is not None:
        hi = H['e2']
        c[hi:hi + 16] = b'\x48\x00' + struct.pack('<h', WR['e2'] - (hi + 4)) + b'\x1E' * 12
    for f, base in H['rel']:
        r = WR[('rel', f)] - base; assert -32768 <= r < 32768, ('rel16 out of range', hex(f))
        struct.pack_into('<h', c, f, r)

    if wasp:
        nxt = min(s['va'] for s in secs if s['va'] > code['va'])
        need = VA(len(c) + L) - nxt
        g = 0 if need <= 0 else (need + 0xFFF) // 0x1000 * 0x1000
        d2 = grow_vas(d, g) if g else d
        pe2, _, secs2 = pe_sections(d2)
        code2 = secs2[0]
        c0 = d[code['ro']:code['ro'] + code['vs']]
        cg = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])   # grow_vas 之後的 CODE（跳板 IAT，KAGA_1 教訓）
        for i in range(len(c)):
            if c[i] != c0[i]: cg[i] = c[i]
        c = cg
        struct.pack_into('<H', c, 0x10, struct.unpack_from('<H', c, 0x10)[0] + L)
        out = bytearray(insert_blocks(bytearray(d2), pe2, secs2, code2, c, at0, bytes(ins),
                                      extra_relocs=[r - at0 for r in relocs]))
        pe3, _, secs3 = pe_sections(out)
        cro = secs3[0]['ro']
        for imm, off in H['push']:
            struct.pack_into('<I', out, cro + imm, VA(WR[('push', imm)]))
        out = bytes(out)
        idv = next(s_ for s_ in secs3 if s_['name'] == '.idata')
        for t in range(sig + L, len(c) + L - 5):
            if out[cro + t:cro + t + 2] == b'\xff\x25':
                iat = struct.unpack_from('<I', out, cro + t + 2)[0]
                assert idv['va'] <= iat < idv['va'] + idv['vs'], ('thunk IAT outside .idata', hex(t), hex(iat))
    else:
        new = bytes(c[:sig]) + bytes(ins) + SIG
        new += bytes(thunk - len(new)) + b'\xff\x25' + struct.pack('<I', idata_va + iat_off)
        out = build_pe(d, new, idfn, [VA(r) for r in relocs] + [VA(thunk + 2)], dosx=d[secs[2]['ro']:secs[2]['ro'] + secs[2]['vs']])
    info = dict(nv=nv, nface=len(fl), nlod=len(targets), W=W, R0=R0, at0=at0, L=L, UPD=UPD, CFN=CFN + cfn, HDR=HDR,
                EVAR=EVAR, STATE=STATE, SLOTS=SLOTS, NONE=NONE, WR=WR, C4B=C4B, thunk_va=thunk_va, wasp=wasp,
                targets=[(k, tgt_new[k]) for k, t in targets], size=len(out), blocks=[(newoff(b), blocks[b][0]) for b in border])
    return out, info


def upd_src(here, cfn, hdr, evar, _):
    """F0 包裝呼叫：[esp+4] = lod。ship_sink(CODE 起點, HDR, lod) → EVAR"""
    return f"""
        call h
    h:
        pop ebx
        mov eax, dword ptr [esp + 4]
        push eax
        lea eax, [ebx + {hdr - here}]
        push eax
        lea eax, [ebx - {here}]
        push eax
        call {0x1000 + cfn}
        add esp, 12
        mov dword ptr [ebx + {evar - here}], eax
        ret
    """


def parse_kv(args):
    P = dict(DEF)
    for a in args:
        k, v = a.split('=')
        P[k] = type(DEF[k])(v)
    return P


if __name__ == '__main__':
    kv = [a for a in sys.argv[1:] if '=' in a]
    args = [a for a in sys.argv[1:] if '=' not in a]
    src, outdir = args[0], args[1]
    ver = args[2] if len(args) > 2 else '1'
    P = parse_kv(kv)
    out, info = build(src, P)
    assert len(out) < 65536, len(out)
    name = os.path.basename(src).split('.')[0].upper()
    os.makedirs(outdir, exist_ok=True)
    vn = f'{name}{ver}.SH'                                       # 殘骸：ESSEX_A + 1 → ESSEX_A1.SH
    if len(vn.split('.')[0]) > 8: vn = name.replace('_', '') + f'{ver}.SH'   # INVINC_A + 1 → INVINCA1.SH
    assert len(vn.split('.')[0]) <= 8, vn
    for nm in (vn, f'{name}.SH'):
        open(os.path.join(outdir, nm), 'wb').write(out)
    print(name, vn, {k: (hex(v) if isinstance(v, int) and k not in ('nv', 'nface', 'nlod', 'W', 'R0', 'size') else v)
                     for k, v in info.items() if k not in ('WR', 'C4B')})

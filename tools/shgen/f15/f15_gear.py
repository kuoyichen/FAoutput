#!/usr/bin/env python3
"""F-15 Eagle：3D 起落架 + 會轉的輪子，沿用原本的貼圖（Kuoyi 2026-12-24：「立體動態機輪 機輪起落架使用原先的貼圖（像F-8)」）。

原版 F15.SH（F15_2 之後）的起落架：
  * 前輪：F0 0x3cb6（gearDown）把 gearPos/2 寫進 C4 0x3ce6（0, 上 -8, 前 65）的 +10（俯仰，往前收；x86 的 ebx = C4+2）→ 零件 0x4a34：
    x=0 側視貼圖（u74-118 v166-230，輪心約 u107.5 v175、半徑 8 格）+ 正視貼圖（u80-92 v47-111）+ 一片斜板（色 145/149）
  * 主輪：C4 0x3d33 / 0x3d80（±13, 上 -11, 前 8），俯仰 = gearPos/2 → 零件 0x4973 / 0x47a5：
    x=±13 側視貼圖兩種（u122-158 / 160-196，v58-117；輪心 u140.5 v74.5、半徑 15.5 格）+ 正視貼圖（u0-21 v9-68）
  * 主輪艙門：C4 0x3dcd / 0x3e1d（零件 0x4866 / 0x4698，平板）— 不動
這支程式（接在 sh_ab_flame.py F15 之後）：
  * C4、F0 收放程式都不動；舊零件開頭（頂點表）換成 F0 跳板：呼叫轉輪程式 → push 新零件 → do_start_interp
  * 主輪：方形支柱（原側視圖的支柱段貼圖）、內側叉臂 + 輪軸、後上斜撐；輪子 = 原輪子貼圖的八角形兩片（子零件 C4，俯仰 = 轉動）+ 黑色胎面
  * 前輪：支柱、叉臂、輪軸、前方斜撐（原側視圖的支柱 / 斜撐段），單輪；原本那片斜板照抄
  * F-15 不是艦載機，沒有彈射縮短
用法：python3 f15_gear.py 輸入.SH 輸出.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
import f14_gear as G
from f14_gear import Part, node, spin_x86
from f18_gear import shrink_reloc
import keystone

G.STRIP = None
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
GEAR_F0 = 0x3cb6                   # 前輪 F0（拿它的 push do_start_interp）
OLD = {'R': 0x4973, 'L': 0x47a5, 'N': 0x4a34}
HDR_OLD = bytes.fromhex('a20055001401')
TEX, FLAT = 0x75C, 0x661
GREY, DARK, TIRE = 149, 151, 158
BASE, WBASE = 580, 640
HUB_M = (140.5, 74.5, 15.5)        # 原主輪貼圖：中心 (u, v)、半徑（格）；v 往上 = 上，u 往前減少
HUB_N = (107.5, 175, 8)
SPIN = int(os.environ.get('SPIN', '10'))  # 輪子 C4 的轉動欄位（C4+10 = 俯仰，軸沿 x）
STRUT_M = (138, 143, 117, 91)      # 主輪支柱：側視圖 u138-143，v117（機身端）→ v91（輪端）
FORK_M = (4, 7, 41, 20)            # 主輪叉臂：正視圖左邊的弧
STRUT_N = (102, 106, 230, 184)     # 前輪支柱：側視圖 u102-106
BRACE_N = (96, 99, 201, 196)


class TPart(Part):
    """單色面（4 角以上）一律拆成三角形扇：FA 在遠處把頂點捨入到粗的格子，小的四邊形會被扭成凹的，
    平面填色程式 0x4C6ECC 遇到負寬度的掃描線就會寫到別的記憶體 / 當機（F15_3 前輪胎面在 az 0 el 60 撞到過，
    見 tools/sh_crashfix.js）。三角形不會變凹。貼圖面不拆。回傳面編號的串列。"""
    def face(s, idx, col, inside, fl=FLAT, uvf=None):
        if fl != FLAT or len(idx) <= 3:
            return [Part.face(s, idx, col, inside, fl, uvf)]
        return [Part.face(s, [idx[0], idx[k], idx[k + 1]], col, inside, fl, uvf) for k in range(1, len(idx) - 1)]


def flat(F):
    out = []
    for f in F:
        if isinstance(f, list): out += flat(f)
        else: out.append(f)
    return out


def mid(p, idx):
    return tuple(sum(p.V[i][k] for i in idx) / len(idx) for k in range(3))


def strip_face(p, A, B, i, j, uv):
    u0, u1, va, vb = uv
    idx = [A[i], A[j], B[j], B[i]]
    m = dict(zip(idx, ((u0, va), (u1, va), (u1, vb), (u0, vb))))
    return p.face(idx, 0, mid(p, A + B), TEX, m)


def bar(p, xs, fs, up0, up1, uv=None, col=GREY, caps=True, dfwd=0):
    """直立方管：x xs、前 fs，從 up0 到 up1（底端前後再移 dfwd）；uv 有的話四面貼圖帶"""
    A = [p.v((x, f, up0)) for x, f in ((xs[0], fs[0]), (xs[1], fs[0]), (xs[1], fs[1]), (xs[0], fs[1]))]
    B = [p.v((x, f + dfwd, up1)) for x, f in ((xs[0], fs[0]), (xs[1], fs[0]), (xs[1], fs[1]), (xs[0], fs[1]))]
    inside = mid(p, A + B)
    F = [strip_face(p, A, B, i, (i + 1) % 4, uv) if uv else p.face([A[i], A[(i + 1) % 4], B[(i + 1) % 4], B[i]], col, inside)
         for i in range(4)]
    if caps:
        F.append(p.face(A, col, inside)); F.append(p.face(B, col, inside))
    return F


def tube(p, P0, P1, corners, uv):
    A = [p.v(tuple(P0[k] + c[k] for k in range(3))) for c in corners]
    B = [p.v(tuple(P1[k] + c[k] for k in range(3))) for c in corners]
    F = [strip_face(p, A, B, i, (i + 1) % len(A), uv) for i in range(len(A))]
    F.append(p.face(B, GREY, mid(p, A)))
    return F


def wheel_part(base, r, x0, x1, hub):
    """輪子子零件：兩側各一片八角形（原輪子貼圖，圓外透明），軸沿 x"""
    p = Part(base); hu, hv, hc = hub
    R0 = r / math.cos(math.pi / 8)
    uvf = lambda P, step: (round(hu - hc * P[1] / r), round(hv + hc * P[2] / r))
    for x in (x0, x1):
        idx = [p.v((x, R0 * math.cos(math.pi / 8 + i * math.pi / 4), R0 * math.sin(math.pi / 8 + i * math.pi / 4))) for i in range(8)]
        p.face(idx, 0, (0, 0, 0), TEX, uvf)
    return p


SPINTEST = int(os.environ.get('SPINTEST', '0'))   # 除錯：輪子 C4 固定轉這個角度、不跑轉輪程式（看轉軸對不對）


def c4(at, pos, target):
    b = bytearray(struct.pack('<BB6h', 0xC4, 0, *pos, 0, 0, 0) + struct.pack('<h', target - (at + 16)))
    if SPINTEST: struct.pack_into('<h', b, SPIN, SPINTEST)
    return bytes(b)


def main_block(side, at, header):
    """主輪零件（零件座標 = 原 C4 (±13, 上 -11, 前 8)）。R：內側 = -x"""
    sx = 1 if side == 'R' else -1
    X = lambda a, b: tuple(sorted((a * sx, b * sx)))
    st = TPart(BASE)
    S = bar(st, X(-1, 1), (-1, 1), 0, -6, STRUT_M, caps=False)            # 支柱 上 0 → -6
    Y = bar(st, X(-3, 1), (-1, 1), -6, -7, None, DARK)                     # 叉臂上橫樑（跨過輪子上方到內側）
    K = bar(st, X(-3, -2), (-1, 1), -7, -12, FORK_M, caps=False) + bar(st, X(-2, -1), (-1, 1), -11, -13, None, GREY)
    Br = tube(st, (0, 1, -3), (0, 4, 0), [(-sx * 1, 0, 0), (sx * 1, 0, 0), (sx * 1, 0, 1), (-sx * 1, 0, 1)], STRUT_M)
    hub = (0, 0, -12)                                                      # 輪心（x, 前, 上），半徑 4 → 輪底 -16 = 原圖地面
    T = G.tread(st, hub, 4, -1, 1)
    wp = wheel_part(WBASE, 4, -1, 1, HUB_M)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Yg, Kg, Bg, Tb = g(S), g(Y), g(K), g(Br), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # T0 (上 -7)：眼睛在上 → 先畫下面（輪子、叉臂），再畫上面
    # LOW (x = -1·sx)：眼睛在輪子那側 → 先叉臂再輪子；HIGH (上 -6)：先橫樑再 STR；STR (前 1)：眼睛在前 → 先支柱再斜撐
    T0 = at + len(out); LOW = T0 + 20; HIGH = LOW + 20; STR = HIGH + 20
    PK = STR + 20; PY = PK + len(Kg); PS = PY + len(Yg); PB = PS + len(Sg); WG = PB + len(Bg)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(T0, (0, 16384, 0), (0, 7, 0), LOW, HIGH)
    out += node(LOW, (16384 * sx, 0, 0), (sx, 0, 0), PK, WG)
    out += node(HIGH, (0, 16384, 0), (0, 6, 0), PY, STR)
    out += node(STR, (0, 0, 16384), (0, 0, -1), PS, PB)
    out += Kg + Yg + Sg + Bg + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC and out[PK - at] == 0xFC
    return bytes(out), [C]


def nose_block(at, header, plate):
    """前輪零件（零件座標 = 原 C4 (0, 上 -8, 前 65)）。叉臂在 +x 側（原正視圖）"""
    st = TPart(BASE)
    S = bar(st, (-1, 1), (-1, 1), 0, -12, STRUT_N, caps=False)            # 支柱 上 0 → -12
    Y = bar(st, (-1, 3), (-1, 1), -12, -13, None, DARK)
    K = bar(st, (2, 3), (-1, 1), -13, -16, None, GREY, caps=False) + bar(st, (1, 2), (-1, 1), -15, -17, None, GREY)
    Br = tube(st, (0, 1, -9), (0, 10, 0), [(-1, 0, 0), (1, 0, 0), (1, 0, 1), (-1, 0, 1)], BRACE_N)   # 前方斜撐
    # 原本那片斜板（x ±2，前 -5 → -1，上 -13 → 0），兩面
    pv = [st.v(q) for q in plate]
    c = mid(st, pv)
    P = [st.face(pv, 145, (c[0], c[1] + 1, c[2] - 1)), st.face(pv, GREY, (c[0], c[1] - 1, c[2] + 1))]
    hub = (0, 0, -16)                                                      # 輪心，半徑 3 → 輪底 -19 = 原圖地面
    T = G.tread(st, hub, 3, -1, 1)
    wp = wheel_part(WBASE, 3, -1, 1, HUB_N)
    out = bytearray(st.bytes())
    g = lambda F: st.group(flat(F))[0]
    Sg, Yg, Kg, Bg, Pg, Tb = g(S), g(Y), g(K), g(Br), g(P), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # T0 (上 -12)：眼睛在上 → 先 LOW；LOW (上 -13)：先 LOW2 再橫樑；LOW2 (x 1)：眼睛在 +x → 先輪子再叉臂
    # HIGH (前 -1)：眼睛在前 → 先斜板再 STR；STR (前 1)：先支柱再斜撐
    T0 = at + len(out); LOW = T0 + 20; LOW2 = LOW + 20; HIGH = LOW2 + 20; STR = HIGH + 20
    PK = STR + 20; PY = PK + len(Kg); PS = PY + len(Yg); PB = PS + len(Sg); PP = PB + len(Bg); WG = PP + len(Pg)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(T0, (0, 16384, 0), (0, 12, 0), LOW, HIGH)
    out += node(LOW, (0, 16384, 0), (0, 13, 0), LOW2, PY)
    out += node(LOW2, (16384, 0, 0), (-1, 0, 0), WG, PK)
    out += node(HIGH, (0, 0, 16384), (0, 0, 1), PP, STR)
    out += node(STR, (0, 0, 16384), (0, 0, -1), PS, PB)
    out += Kg + Yg + Sg + Bg + Pg + Tb + c4(C, (hub[0], hub[2], hub[1]), wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC
    return bytes(out), [C]


def asm(src):
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, 0)[0])


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1000:
        d = bytearray(grow_vas(d, 0x2000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for s, o in OLD.items(): assert c[o] == 0x82 and bytes(c[o - 6:o]) == HDR_OLD, s
    assert c[GEAR_F0:GEAR_F0 + 2] == b'\xf0\x00'
    thunk = struct.unpack_from('<I', c, GEAR_F0 + 0x2b)[0]
    assert c[GEAR_F0 + 0x2a] == 0x68 and c[GEAR_F0 + 0x2f] == 0xC3
    # 原前輪零件的斜板：頂點 (x, 前, 上)
    n, t = struct.unpack_from('<HH', c, OLD['N'] + 2)
    NV = [struct.unpack_from('<3h', c, OLD['N'] + 6 + 6 * i) for i in range(n)]
    plate = [(v[0], v[1], v[2]) for v in NV if abs(v[0]) == 2 and v[1] in (-5, -1)]
    plate = sorted(plate, key=lambda v: (v[1], v[0]))
    plate = [plate[0], plate[1], plate[3], plate[2]]
    assert len(set(plate)) == 4, (NV, plate)
    # 舊零件第一個面之前都是頂點表：跳板只能蓋在那裡
    span = {s: o + 6 + 6 * struct.unpack_from('<H', c, o + 2)[0] for s, o in OLD.items()}
    tail = bytes(c).find(SIG)
    VA = lambda off: code['va'] + off

    L = 0
    for _ in range(3):
        thunk_new = thunk + L
        blk = bytearray(); starts = {}; c4s = {}
        for side in 'RL':
            starts[side] = tail + len(blk)
            b, w = main_block(side, tail + len(blk), HDR_OLD); blk += b; c4s[side] = w
        starts['N'] = tail + len(blk)
        b, w = nose_block(tail + len(blk), HDR_OLD, plate); blk += b; c4s['N'] = w
        while len(blk) % 4: blk += b'\x00'
        spin_tbl = tail + len(blk); blk += bytes(32 * 8)
        subs = {}
        for side in 'RLN':
            S0 = tail + len(blk)
            body = asm(spin_x86(S0 + 7, spin_tbl, [a + SPIN for a in c4s[side]] if not SPINTEST else []) + '\nret')
            assert body[2] == 0xE8
            subs[side] = S0; blk += body
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = []
    for side, old in OLD.items():
        if side not in os.environ.get('GEAR_SIDES', 'RLN'): continue
        tr = bytearray(b'\xf0\x00')
        o = old + 2
        tr += b'\xe8' + struct.pack('<i', subs[side] - (o + 5)); o += 5
        tr += b'\x68' + struct.pack('<I', VA(starts[side])) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
        assert old + len(tr) <= span[side], side
        c[old:old + len(tr)] = tr
        relocs += [o + 1 - tail, o + 6 - tail]
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: gear block {len(blk)} B (room {room}), file {len(out)} B; parts {[hex(v) for v in starts.values()]}')


if __name__ == '__main__':
    main()

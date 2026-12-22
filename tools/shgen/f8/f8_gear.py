#!/usr/bin/env python3
"""F-8 十字軍：3D 起落架 + 會轉的輪子 + 前輪彈射縮短，和 F-14/F-18 式會長大的後燃器火焰（Kuoyi 2026-12-23）。

Kuoyi：3D 機輪與起落架盡量用原有的貼圖、原有的形狀角度；噴焰用 F14 F18 那種。

原版 F8.SH（高細節）：
  * 主起落架 R：F0 0x4d0a（gearDown 且 gearPos < 0x7000）設定 C6 0x4d4f（C6 = rel32 版的 C4，(7, 上 -1, 前 -14)，
    航向 = -pos/4、俯仰 = pos/2）→ 零件 0x6505；L：F0 0x5209 / C6 0x524b（x -7，航向 +pos/4）→ 0x663a。
    零件 = 支柱、斜撐兩條貼圖帶（u239-245）+ x=±9 的輪子貼圖板（u103-132 v23-53）
  * 前起落架：F0 0x59ac / C6 0x59e0 (0, 上 -2, 前 40)，俯仰 = -pos/4 → 零件 0x676f = x=0 的一張側視貼圖（u137-171 v60-104）
  * 火焰：F0 0x5a5b（後燃器）→ `6E 00 rel32` 0x5a72 → 0x69f8：82 八點 + 十字 4 面（fwd -80 → -121）+ 噴口圓面
這支程式（接在 f8_wing / f8_stores 之後）：
  * C6 和收放動作完全不動，舊零件開頭換成 F0 跳板（呼叫轉輪 / 縮短程式，再跳到新零件）
  * 主起落架：兩條原貼圖帶變成方管（位置、角度照原本那兩片），輪子 = 原輪子貼圖的圓盤兩片（子零件 C4，俯仰 = 轉動）+ 黑色胎面
  * 前起落架：支柱、後拖臂、輪軸（貼原側視圖的支柱段），雙輪（原輪子貼圖）；彈射器上（狀態 8）下半段往上縮 KNEEL，
    離開後 1 秒內恢復（F-14 的做法，Kuoyi 規則：所有艦載機都要）
  * 火焰：sh_ab_flame.py 的做法，長度照 F14/F18 的比例拉長（41 → 66），3 格動畫貼圖，點燃後 3 秒長到全長
用法：python3 f8_gear.py 輸入.SH 輸入.PIC 輸出.SH 輸出.PIC
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections, insert_blocks
import f14_gear as G
from f14_gear import Part, node, read_pic, put, spin_x86
from f18_gear import shrink_reloc
from ab_flame_tex import frame
import keystone

G.STRIP = None
SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
AB_F0 = 0x5a5b                     # 後燃器 F0（拿它的 push do_start_interp）
FL_CALL, FL_OLD = 0x5a72, 0x69f8
OLD = {'R': 0x6505, 'L': 0x663a, 'N': 0x676f}
SPAN_END = {'R': 0x660e, 'L': 0x6743, 'N': 0x67cc}
HDR_OLD = bytes.fromhex('80004c00f200')
TEX, FLAT = 0x75C, 0x661
GREY, TIRE = 149, 158
BASE, WBASE = 580, 640
HUB = (117, 38, 14)                # 原主輪貼圖：中心 (u, v)、半徑（格），v 往上增加
TOPN = int(os.environ.get('TOPN', '-4'))
KNEEL = int(os.environ.get('KNEEL', '2'))
FFWD = int(os.environ.get('FFWD', '1'))
FX, FLO, FHI = int(os.environ.get('FX', '4')), int(os.environ.get('FLO', '0')), int(os.environ.get('FHI', '9'))
NOZ, OTAIL, TAIL = -80, -121, int(os.environ.get('TAIL', '-146'))
SLOTS = [(160, 267, False), (208, 274, False), (133, 0, True)]
GROW = 3000


def strip_face(p, A, B, i, j, uv):
    """管子的側面 A[i] A[j] B[j] B[i]，貼圖帶 uv = (u0, u1, vA, vB)：A 端 vA、B 端 vB"""
    u0, u1, va, vb = uv
    idx = [A[i], A[j], B[j], B[i]]
    m = dict(zip(idx, ((u0, va), (u1, va), (u1, vb), (u0, vb))))
    return p.face(idx, 0, mid(p, A + B), TEX, m)


def mid(p, idx):
    return tuple(sum(p.V[i][k] for i in idx) / len(idx) for k in range(3))


def tube(p, P0, P1, corners, uv, cap1=True):
    A = [p.v(tuple(P0[k] + c[k] for k in range(3))) for c in corners]
    B = [p.v(tuple(P1[k] + c[k] for k in range(3))) for c in corners]
    F = [strip_face(p, A, B, i, (i + 1) % len(A), uv) for i in range(len(A))]
    if cap1: F.append(p.face(B, GREY, mid(p, A)))
    return F, A, B


def wheel_part(base, r, x0, x1):
    """輪子子零件：兩側各一片八角形（原輪子貼圖，圓外透明），軸沿 x"""
    p = Part(base); hu, hv, hc = HUB
    R0 = r / math.cos(math.pi / 8)
    uvf = lambda P, step: (round(hu + hc * P[1] / r), round(hv + hc * P[2] / r))
    for x in (x0, x1):
        idx = [p.v((x, R0 * math.cos(math.pi / 8 + i * math.pi / 4), R0 * math.sin(math.pi / 8 + i * math.pi / 4))) for i in range(8)]
        p.face(idx, 0, (0, 0, 0), TEX, uvf)
    return p


def c4(at, pos, target):
    return struct.pack('<BB6h', 0xC4, 0, *pos, 0, 0, 0) + struct.pack('<h', target - (at + 16))


def main_gear(side):
    sx = 1 if side == 'R' else -1
    mx = lambda v: (v[0] * sx, v[1], v[2])
    st = Part(BASE)
    # 支柱：原本那片 (0,0,0)(-1,1,-1) → (7,1,-8)(8,0,-7)，方管，貼圖 u239-245 v74（機身端）→ v12（輪端）
    S, _, _ = tube(st, mx((-1, 0, -1)), mx((7, 0, -9)), [mx(c) for c in ((0, 0, 0), (0, 1, 0), (1, 1, 1), (1, 0, 1))], (239, 245, 74, 12))
    # 斜撐：原本 (-1,1,-3)(-2,0,-4) → (8,0,-10)(9,1,-8)，貼圖 v134 → v77
    Bf, _, _ = tube(st, mx((-2, 0, -4)), mx((8, 0, -10)), [mx(c) for c in ((0, 0, 0), (0, 1, 0), (0, 1, 1), (0, 0, 1))], (239, 245, 134, 77))
    hub_x = 9 if sx > 0 else -11                      # 輪子 x 9..11（原輪子貼圖板在 x=9）
    T = G.tread(st, (hub_x, 0, -9), 4, 0, 2)
    wp = wheel_part(WBASE, 4, 0, 2)
    return st, S, Bf, T, wp, (hub_x, -9, 0), sx


def main_block(side, at, header):
    st, S, Bf, T, wp, wpos, sx = main_gear(side)
    out = bytearray(st.bytes())
    g = lambda F: st.group(F)[0]
    Sg, Bg, Tb = g(S), g(Bf), g(T)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # N1：眼睛在輪子外側（|x| 超過 9）→ 先畫支柱再畫輪子；否則先輪子
    # N2：支柱 / 斜撐之間的斜線 (-1,-2) → (8,-9)：眼睛在上面 → 先畫下面的斜撐
    N1 = at + len(out); N2 = N1 + 20; PB = N2 + 20; PS = PB + len(Bg); WG = PS + len(Sg)
    C = WG + len(Tb); wstart = C + 16 + 1 + len(header)
    out += node(N1, (16384 * sx, 0, 0), (-9 * sx, 0, 0), N2, WG)
    out += node(N2, (9100 * sx, 11700, 0), (sx, 2, 0), PB, PS) + Bg + Sg
    out += Tb + c4(C, wpos, wstart) + b'\x1e' + WB
    assert out[C - at] == 0xC4 and out[wstart - at] == 0x82 and out[WG - at] == 0xFC
    return bytes(out), [C], {}


def nose_block(at, header):
    st = Part(BASE)
    # 支柱：菱形管 (0,0,TOPN) → (0,0,-8)；F8_15（Kuoyi：前輪支柱穿出機身）頂端停在機腹 up -6（零件 -4），不伸進機身，貼原側視圖的支柱段 u144-151 v104 → v82
    S, _, _ = tube(st, (0, 0, TOPN), (0, 0, -8), [(1, 0, 0), (0, 1, 0), (-1, 0, 0), (0, -1, 0)], (144, 151, 104, 82), cap1=False)
    # 後拖臂：(前 0.5, 上 -7.5) → (前 -2.5, 上 -10.5)，寬 2（x -1..1）
    arm_top = [(-1, 0, -7), (1, 0, -7), (1, 1, -8), (-1, 1, -8)]
    arm_bot = [(-1, -3, -10), (1, -3, -10), (1, -2, -11), (-1, -2, -11)]
    A = [st.v(p) for p in arm_top]; B = [st.v(p) for p in arm_bot]
    Ar = [strip_face(st, A, B, i, (i + 1) % 4, (144, 151, 92, 82)) for i in range(4)]
    k_lo = list(B)
    ax0 = len(st.V)
    AX = G.box(st, (-1, 1), (-4, -2), (-12, -10), GREY)
    k_lo += list(range(ax0, len(st.V)))
    hub = (-3, -11)                                   # 輪心 (前, 上)：原圖輪心約 (-2.7, -10.5)，半徑 2.3
    t0 = len(st.V)
    TL = G.tread(st, (-2, hub[0], hub[1]), 2.3, 0, 1)
    TR = G.tread(st, (1, hub[0], hub[1]), 2.3, 0, 1)
    k_lo += list(range(t0, len(st.V)))
    wp = wheel_part(WBASE, 2.3, 0, 1)
    out = bytearray(st.bytes())
    g = lambda F: st.group(F)[0]
    Sg, Ag, Xg = g(S), g(Ar), g(AX)
    TLb, TRb = g(TL)[:-1], g(TR)[:-1]
    WB = header + wp.bytes() + wp.group(range(len(wp.F)))[0]
    # 結構：N1 (x=-1：左輪 / 其餘) → N2 (x=1：中段 / 右輪)；中段 = R1 (上 -8：下面 → 支柱) → R2 (上 -10：輪軸 → 拖臂)
    N1 = at + len(out); WL = N1 + 20; CL = WL + len(TLb); N2 = CL + 17
    WR = N2 + 20; CR = WR + len(TRb); R1 = CR + 17; R2 = R1 + 20
    PX = R2 + 20; PA = PX + len(Xg); PS = PA + len(Ag); wstart = PS + len(Sg) + len(header)
    out += node(N1, (16384, 0, 0), (1, 0, 0), WL, N2) + TLb + c4(CL, (-2, hub[1], hub[0]), wstart) + b'\x1e'
    out += node(N2, (16384, 0, 0), (-1, 0, 0), R1, WR) + TRb + c4(CR, (1, hub[1], hub[0]), wstart) + b'\x1e'
    out += node(R1, (0, 16384, 0), (0, 8, 0), R2, PS) + node(R2, (0, 16384, 0), (0, 10, 0), PX, PA)
    out += Xg + Ag + Sg + WB
    assert out[CL - at] == 0xC4 and out[CR - at] == 0xC4 and out[wstart - at] == 0x82, (hex(wstart), out[wstart - at])
    # 縮短：下半段頂點的「上」欄位、兩個輪子 C4 的「上」欄位
    kfields = {at + 6 + 6 * i + 4: st.V[i][2] for i in k_lo}
    kfields[CL + 4] = hub[1]; kfields[CR + 4] = hub[1]
    return bytes(out), [CL, CR], kfields


def kneel_x86(Lpos, tbl, fields):
    st = "\n".join(f"mov word ptr [ebx + {f - Lpos}], {v}\nadd word ptr [ebx + {f - Lpos}], ax" for f, v in fields.items())
    return f"""
        pushfd
        pushad
        call next
    next:
        pop ebx
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        mov edi, ecx
        and edi, 31
        lea edi, [ebx + edi*8 + {tbl - Lpos}]
        call dword ptr [0x593758]
        cmp word ptr [edi], cx
        je same
        mov word ptr [edi], cx
        mov word ptr [edi + 2], 0
        mov dword ptr [edi + 4], eax
    same:
        mov edx, eax
        sub edx, dword ptr [edi + 4]
        mov dword ptr [edi + 4], eax
        cmp edx, 1000
        jbe dtok
        mov edx, 1000
    dtok:
        movzx eax, word ptr [edi + 2]
        cmp byte ptr [esi + 0xe3], 8
        jne rest
        mov eax, {KNEEL * 256}
        jmp store
    rest:
        imul edx, edx, {KNEEL * 256}
        push eax
        mov eax, edx
        xor edx, edx
        mov ecx, 1000
        div ecx
        mov edx, eax
        pop eax
        sub eax, edx
        jns store
        xor eax, eax
    store:
        mov word ptr [edi + 2], ax
        add eax, 128
        sar eax, 8
        {st}
        popad
        popfd
        ret
    """


def flame_block(c, at, thunk_new):
    """新火焰區塊（從 at 開始）：F0 長大 x86 → 82 八點 → 4 面 × 3 格動畫 → 噴口面 → 1E"""
    n, t = struct.unpack_from('<HH', c, FL_OLD + 2); assert c[FL_OLD] == 0x82 and n == 8
    V = [list(struct.unpack_from('<3h', c, FL_OLD + 6 + 6 * i)) for i in range(n)]
    V0 = [list(v) for v in V]                       # 原廠座標：噴口發光圓面用（F8_20 Kuoyi：圓面改回原狀）
    for v in V:
        assert v[1] in (NOZ, OTAIL); v[1] = NOZ if v[1] == NOZ else TAIL
        # F8_19（Kuoyi：噴焰大了，要對齊噴口）：原廠火焰十字 x ±6、up -4..12 比噴口環（fwd -79：x ±4、up -1..10）大，
        # 縮到噴口內：x ±FX，up FLO..FHI（水平片留在 up 4）
        if abs(v[0]) == 6: v[0] = FX if v[0] > 0 else -FX
        if v[2] == -4: v[2] = FLO
        elif v[2] == 12: v[2] = FHI
    faces = []; p = FL_OLD + 6 + 6 * n
    for _ in range(4):
        fl = struct.unpack_from('<H', c, p + 1)[0]; assert c[p] == 0xFC and fl == 0x64C and c[p + 14] == 4
        hdr = bytearray(c[p:p + 14]); idx = list(struct.unpack_from('<4H', c, p + 15))
        cx = sum(V[i - t // 8][0] for i in idx) // 4; cz = sum(V[i - t // 8][2] for i in idx) // 4
        struct.pack_into('<3b', hdr, 11, cx, cz, (NOZ + TAIL) // 2)
        faces.append((hdr, idx)); p += 39
    disc_start = p
    q = p; assert c[q] == 0xFC
    disc = bytes(c[disc_start:c.index(b'\x1e', disc_start + 30)])      # 噴口圓面（31 位元組）
    assert len(disc) == 31, len(disc)
    # F8_20：圓面原本借用火焰十字的 4 個噴口點，火焰縮小後它也跟著小（出現黑邊）-> 圓面改用 4 個原廠座標的新點 8..11
    di = list(struct.unpack_from('<4H', disc, 15)); dl = [i - t // 8 for i in di]; assert all(0 <= j < 8 for j in dl)
    disc = bytearray(disc)
    for k, j in enumerate(dl):
        V.append(list(V0[j])); struct.pack_into('<H', disc, 15 + 2 * k, t // 8 + 8 + k)
    disc = bytes(disc)
    vert_plane = lambda idx: len({V[i - t // 8][0] for i in idx}) == 1

    def uv(slot, tt, s):
        fu, fv, rot = SLOTS[slot]
        return (fu + 60 * tt, fv + 40 * s) if rot else (fu + 40 * s, fv + 60 * tt)

    def face_bytes(hdr, idx, slot):
        out = bytearray(hdr) + b'\x04' + struct.pack('<4H', *idx)
        ax = 2 if vert_plane(idx) else 0
        lo = min(V[i - t // 8][ax] for i in idx); hi = max(V[i - t // 8][ax] for i in idx)
        for i in idx:
            v = V[i - t // 8]
            out += struct.pack('<HH', *(round(x) for x in uv(slot, 1 if v[1] == NOZ else 0, (v[ax] - lo) / (hi - lo))))
        return out

    # x86 長度先估：用假位址組一次
    def build(blk_va):
        Lpos = at + 2 + 2 + 5
        vb_at = None
        return Lpos
    # F8_20：火焰往前 FFWD 單位（噴口點 NOZ -> NOZ + FFWD；尾端點由長大程式每次寫，也從 NOZ + FFWD 起算）
    VD = [[v[0], v[1] + FFWD, v[2]] if k < 8 and v[1] == NOZ else v for k, v in enumerate(V)]
    vb = struct.pack('<BBHH', 0x82, 0, len(VD), t) + b''.join(struct.pack('<3h', *v) for v in VD)
    body = bytearray()
    for hdr, idx in faces:
        fb = [face_bytes(hdr, idx, k) for k in range(3)]
        body += b'FACE' + bytes([0])   # 佔位，下面重組
    return V, t, vb, faces, face_bytes, disc


def grow_src(Lpos, tbl, tails, code_va_next, thunk):
    st = "\n".join(f"mov word ptr [ebx + {tp - Lpos}], ax" for tp in tails)
    LEN = NOZ - TAIL
    return f"""
        pushfd
        pushad
        call next
    next:
        pop ebx
        movzx ecx, word ptr [0x580bec]
        mov edi, ecx
        and edi, 31
        shl edi, 4
        lea edi, [ebx + edi + {tbl - Lpos}]
        call dword ptr [0x593758]
        cmp word ptr [edi], cx
        jne restart
        mov edx, eax
        sub edx, dword ptr [edi + 8]
        cmp edx, 1000
        jbe keep
    restart:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
    keep:
        mov dword ptr [edi + 8], eax
        sub eax, dword ptr [edi + 4]
        cmp eax, {GROW}
        jbe ok
        mov eax, {GROW}
    ok:
        imul eax, eax, 850
        add eax, {150 * GROW}
        imul eax, eax, {LEN}
        xor edx, edx
        mov ecx, {1000 * GROW}
        div ecx
        neg eax
        add eax, {NOZ + FFWD}
        {st}
        popad
        popfd
        push {code_va_next}
        push {thunk}
        ret
    """


def asm(src):
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, 0)[0])


def main():
    src, psrc, dst, pdst = sys.argv[1:5]
    pb = bytearray(open(psrc, 'rb').read()); P = read_pic(pb)
    for k, (fu, fv, rot) in enumerate(SLOTS):
        F = frame(k)
        for r in range(61):
            for a in range(41):
                if rot: put(pb, P, fu + r, fv + a, F[r][a])
                else: put(pb, P, fu + a, fv + r, F[r][a])
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    for s, o in OLD.items(): assert c[o] == 0x82 and bytes(c[o - 6:o]) == HDR_OLD, s
    assert c[AB_F0:AB_F0 + 2] == b'\xf0\x00' and c[AB_F0 + 17] == 0x68 and c[AB_F0 + 22] == 0xC3
    assert c[FL_CALL:FL_CALL + 2] == b'\x6e\x00' and FL_CALL + 6 + struct.unpack_from('<i', c, FL_CALL + 2)[0] == FL_OLD
    thunk = struct.unpack_from('<I', c, AB_F0 + 18)[0]
    tail = bytes(c).find(SIG)
    VA = lambda off: code['va'] + off

    # 兩趟：第一趟算長度，第二趟用真位址
    L = 0
    for _ in range(3):
        thunk_new = thunk + L
        blk = bytearray(); starts = {}; c4s = {}; kf = {}
        for side in 'RL':
            starts[side] = tail + len(blk)
            b, w, _ = main_block(side, tail + len(blk), HDR_OLD); blk += b; c4s[side] = w
        starts['N'] = tail + len(blk)
        b, w, kf = nose_block(tail + len(blk), HDR_OLD); blk += b; c4s['N'] = w
        while len(blk) % 4: blk += b'\x00'
        spin_tbl = tail + len(blk); blk += bytes(32 * 8)
        kneel_tbl = tail + len(blk); blk += bytes(32 * 8)
        flame_tbl = tail + len(blk); blk += bytes(32 * 16)
        # 轉輪程式（三個起落架共用一張表，各自寫自己的輪子 C4 俯仰）
        subs = {}
        for side in 'RLN':
            S0 = tail + len(blk)
            body = asm(spin_x86(S0 + 7, spin_tbl, [a + 10 for a in c4s[side]]) + '\nret')
            assert body[2] == 0xE8
            subs[side] = S0; blk += body
        KS = tail + len(blk); blk += asm(kneel_x86(KS + 7, kneel_tbl, kf))
        # 火焰
        V, t, vb, faces, face_bytes, disc = flame_block(c, 0, thunk_new)
        FS = tail + len(blk)
        tails = None
        g0 = asm(grow_src(FS + 2 + 7, flame_tbl, [0] * 4, 0x7fffffff, 0x7ffffffe))
        VB = FS + 2 + len(g0)
        tails = [VB + 6 + 6 * i + 2 for i, v in enumerate(V) if v[1] == TAIL]
        g = asm(grow_src(FS + 2 + 7, flame_tbl, tails, VA(VB), thunk_new))
        assert len(g) == len(g0)
        fr = bytearray(b'\xf0\x00' + g); fl_relocs = [FS + 2 + g.index(struct.pack('<I', VA(VB))), FS + 2 + g.index(struct.pack('<I', thunk_new))]
        fr += vb
        for hdr, idx in faces:
            at = FS + len(fr)
            fb = [face_bytes(hdr, idx, k) for k in range(3)]
            Ls = [len(fb[0]) + 4, len(fb[1]) + 4, len(fb[2])]
            start = [at + 10, at + 10 + Ls[0], at + 10 + Ls[0] + Ls[1]]
            nn = at + 10 + sum(Ls)
            nd = bytearray(b'\x40\x00\x03\x00')
            for k in range(3): nd += struct.pack('<h', start[k] - (at + 4 + 2 * k))
            fr += nd
            for k in range(3):
                fr += fb[k]
                if k < 2:
                    j = FS + len(fr); fr += b'\x48\x00' + struct.pack('<h', nn - (j + 4))
            assert FS + len(fr) == nn
        fr += disc + b'\x1e'
        blk += fr
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = [r - tail for r in fl_relocs]
    # 跳板
    for side, old in OLD.items():
        tr = bytearray(b'\xf0\x00')
        o = old + 2
        tr += b'\xe8' + struct.pack('<i', subs[side] - (o + 5)); o += 5
        if side == 'N':
            tr += b'\xe8' + struct.pack('<i', KS - (o + 5)); o += 5
        tr += b'\x68' + struct.pack('<I', VA(starts[side])) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
        assert old + len(tr) <= SPAN_END[side]
        c[old:old + len(tr)] = tr
        relocs += [o + 1 - tail, o + 6 - tail]
    # 火焰呼叫改到新區塊（6E 是 rel32，直接到得了）
    struct.pack_into('<i', c, FL_CALL + 2, FS - (FL_CALL + 6))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out); open(pdst, 'wb').write(pb)
    print(f'gear+flame block {len(blk)} B (room {room}), file {len(out)} B; parts {[hex(v) for v in starts.values()]} flame {FS:#x}')


if __name__ == '__main__':
    main()

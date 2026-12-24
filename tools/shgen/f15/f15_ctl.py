#!/usr/bin/env python3
"""F-15 Eagle 可動翼面（Kuoyi 2026-12-24）：全動水平尾、副翼、雙方向舵。做法照 F-8（tools/shgen/f8/f8_ctl.py）。

沒有 C4 零件（靜止時和原檔完全一樣，Kuoyi 的 static-at-rest 規則）：每個會動的面換成 `6E 00 rel32`（呼叫）+ `38 rel16`（跳過原面），
呼叫的區塊 = F0（呼叫共用的翼面程式 CTL：算這架飛機的偏角，把所有掛勾區塊裡的頂點、面的法向量與平面點寫好）
→ 82（這個面要用的會動頂點的複本，放在 459 起的格子，畫之前才載入）→ 面（原本的位元組，索引改到複本）→ 1E。
每個掛勾畫之前都重算一次（共用位元組規則：用之前、從正在畫的飛機算）。

偏角 d（-256..256，5 個關鍵格線性內插），和 F-8 相同（f8_ctl.x86）：
  俯仰 p：玩家 = 桿 0x5451EC；AI = (G-1)/2。滾轉 r：玩家 = 桿 0x5451E8；AI = 滾轉率（每架飛機一格，45°/s 全偏）。
  水平尾 R = p + r/2、L = p - r/2（後緣上 STAB_UP、下 STAB_DN）；副翼 R = r、L = -r（AIL_DEG）；方向舵 = 玩家踏板 0x545200（RUD_DEG），AI 0。
原檔幾何（主 LOD，頂點 (x, 前, 上)；左右不完全對稱，是 Kuoyi 手調過的）：
  水平尾：R 面 0x41a4/0x41d1（410,409,408,411,320）+ 前緣條 0x4231/0x4258（406-409）；L 0x45df/0x460c（455,452,453,457,1）+ 0x4639/0x4660。
          整片繞 (前 STAB_PIV, 上 -1) 的 x 軸轉。根部 320 / 1 也被機身下的三角面用，所以水平尾用自己的複本。
  副翼：R 0x40f0/0x4111（後緣 390、397 動，鉸鏈 381-383 / 398-392 不動），L 0x44d7/0x4575（425、442）；軸 = 上下鉸鏈的中線。
  方向舵：原本垂直尾只是一片四邊形（R x=21：370,369,368,367 / L x=-22：415-418），沒有方向舵 → 切成
          下段 (370,369,H2,H1)、上段 (369,368,T2,H2)、方向舵 (H1,H2,T2r,T1r)；H1 (前 -55, 上 4) 在根部邊上、H2 (-57, 19)、
          T2 (-62, 19) 剛好在後緣線上；貼圖座標照原面的仿射對應算。方向舵繞 H1-H2 轉。
用法：python3 f15_ctl.py 輸入.SH 輸出.SH
"""
import math, os, struct, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, os.path.join(os.path.dirname(HERE), 'f8'))
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from f18_gear import shrink_reloc
import f8_ctl
from f8_ctl import rodrigues, KEYS, CH
import keystone

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
GEAR_F0 = 0x3cb6
STAB_PIV = (float(os.environ.get('STAB_PIV', '-56')), -1.0)
STAB_UP, STAB_DN = float(os.environ.get('STAB_UP', '25')), float(os.environ.get('STAB_DN', '15'))
AIL_DEG = float(os.environ.get('AIL_DEG', '20'))
RUD_DEG = float(os.environ.get('RUD_DEG', '25'))
XSLOT = 459                        # 掛勾區塊裡複本頂點的格子（畫之前才載入；主 82 用 0-458）
RUD_PTS = dict(H1=(-55, 4), H2=(-57, 19), T2=(-62, 19))


def asm(src):
    return bytes(keystone.Ks(keystone.KS_ARCH_X86, keystone.KS_MODE_32).asm(src, 0)[0])


def parse_face(c, o):
    assert c[o] == 0xFC
    fl = struct.unpack_from('<H', c, o + 1)[0]; q = o + 5; pl = None
    if fl & 0x60:
        pl = (q, bool(fl & 0x200)); q += 6 + (3 if fl & 0x200 else 6)
    k = c[q]; ci = q; q += 1
    w = 2 if fl & 0x400 else 1
    idx = [struct.unpack_from('<H', c, q + 2 * j)[0] if w == 2 else c[q + j] for j in range(k)]; q += w * k
    uv = None
    if fl & 4:
        uw = 1 if fl & 0x100 else 2
        uv = [(c[q + 2 * j], c[q + 2 * j + 1]) if uw == 1 else struct.unpack_from('<HH', c, q + 4 * j) for j in range(k)]
        q += 2 * uw * k
    return dict(o=o, fl=fl, pl=pl, idx=idx, uv=uv, ci=ci, end=q)


def face_bytes(c, f, idx, uv):
    """原面的表頭 + 新的索引 / UV（同樣的寬度）"""
    fl = f['fl']; b = bytearray(c[f['o']:f['ci']]) + bytes([len(idx)])
    for i in idx: b += struct.pack('<H', i) if fl & 0x400 else bytes([i])
    if fl & 4:
        for u, v in uv:
            b += bytes([round(u), round(v)]) if fl & 0x100 else struct.pack('<HH', round(u), round(v))
    return b


def newell(P):
    """P：(x, 前, 上) 的點 → 法向量 (x, 上, 前)"""
    n = [0.0, 0.0, 0.0]
    Q = [(p[0], p[2], p[1]) for p in P]
    for k in range(len(Q)):
        a, b = Q[k], Q[(k + 1) % len(Q)]
        n[0] += (a[1] - b[1]) * (a[2] + b[2]); n[1] += (a[2] - b[2]) * (a[0] + b[0]); n[2] += (a[0] - b[0]) * (a[1] + b[1])
    return n


def plane_of(P, ref_n, small):
    n = newell(P); L = math.sqrt(sum(v * v for v in n))
    s = 1 if sum(n[i] * ref_n[i] for i in range(3)) >= 0 else -1
    n = [s * 32767 * v / L for v in n]
    cen = [sum(p[k] for p in P) / len(P) for k in range(3)]
    pt = (cen[0], cen[2], cen[1])
    return n, pt


def affine_uv(P, uv):
    """(前, 上) → (u, v) 的最小平方仿射"""
    import numpy as np
    A = np.array([[p[1], p[2], 1.0] for p in P]); U = np.array(uv, float)
    M, *_ = np.linalg.lstsq(A, U, rcond=None)
    return lambda f, u: tuple(np.array([f, u, 1.0]) @ M)


class Hook:
    """一個掛勾區塊：取代 faces（原面位置），畫 local 頂點 + new_faces"""
    def __init__(s, at_face):
        s.at = at_face; s.verts = []; s.faces = []      # faces: (原面 dict, 索引（'L'+k = local k）, uv, 會動的通道 or None, 轉動函式)
    def lv(s, p, ch=None, fn=None):
        s.verts.append((tuple(p), ch, fn)); return ('L', len(s.verts) - 1)


def main():
    src, dst = sys.argv[1:3]
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    if nxt - code['va'] - code['vs'] < 0x1800:
        d = bytearray(grow_vas(d, 0x2000)); pe, opt, secs = pe_sections(d)
        code = next(s for s in secs if s['name'] == 'CODE'); nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    thunk = struct.unpack_from('<I', c, GEAR_F0 + 0x2b)[0]
    assert c[GEAR_F0 + 0x2a] == 0x68 and c[GEAR_F0 + 0x2f] == 0xC3
    # 主頂點表（LOD0 第一個 82：459 點，格 0）
    m0 = None; p = 0
    while True:
        p = bytes(c).find(b'\x82\x00', p)
        n, t = struct.unpack_from('<HH', c, p + 2)
        if n == 459 and t == 0: m0 = p; break
        p += 1
    V = [struct.unpack_from('<3h', c, m0 + 6 + 6 * i) for i in range(459)]
    F = lambda o: parse_face(c, o)
    hooks = []

    def stab_fn(P, dd):
        a = math.radians(STAB_UP * dd / 256 if dd > 0 else STAB_DN * dd / 256)
        x, fw, up = P; df, du = fw - STAB_PIV[0], up - STAB_PIV[1]; t = -a
        return (x, STAB_PIV[0] + df * math.cos(t) - du * math.sin(t), STAB_PIV[1] + df * math.sin(t) + du * math.cos(t))

    def rigid_hook(face_offs, moving, ch, fn):
        """faces 裡 moving 的頂點換成複本、跟著 fn 轉；其他頂點留在主表"""
        for o in face_offs:
            h = Hook(o); f = F(o); loc = {}
            for i in f['idx']:
                if i in moving and i not in loc: loc[i] = h.lv(V[i], ch, fn)
            h.faces.append((f, [loc.get(i, i) for i in f['idx']], f['uv'], ch, fn))
            hooks.append(h)

    # 水平尾
    rigid_hook([0x41a4, 0x41d1, 0x4231, 0x4258], {406, 407, 408, 409, 410, 411, 320}, CH['stabR'], stab_fn)
    rigid_hook([0x45df, 0x460c, 0x4639, 0x4660], {451, 452, 453, 454, 455, 457, 1}, CH['stabL'], stab_fn)
    # 副翼（+ = 後緣上）
    for sd, offs, te, A, B in (('R', [0x40f0, 0x4111], {390, 397}, (39, -21, 3), (59, -25, 3)),
                               ('L', [0x44d7, 0x4575], {425, 442}, (-39, -21, 3), (-59, -25, 3))):
        t0 = V[min(te)]
        sg = 1 if rodrigues(t0, A, B, 0.2)[2] > t0[2] else -1
        fn = (lambda A, B, sg: lambda P, dd: rodrigues(P, A, B, sg * math.radians(AIL_DEG) * dd / 256))(A, B, sg)
        rigid_hook(offs, te, CH['ail' + sd], fn)
    # 方向舵（+ = 後緣往右 = x+）
    for x, (a370, a369, a368, a367), offs in ((21, (370, 369, 368, 367), (0x14de, 0x3e3c)),
                                              (-22, (415, 416, 417, 418), (0x1470, 0x4282))):
        H1, H2, T2 = [(x, *RUD_PTS[k]) for k in ('H1', 'H2', 'T2')]
        assert V[a367][1:] == (-61, 5) and V[a368][1:] == (-63, 33) and V[a369][1:] == (-55, 33) and V[a370][1:] == (-28, 0)
        sg = 1 if rodrigues(V[a367], H1, H2, 0.2)[0] > V[a367][0] else -1
        fn = (lambda H1, H2, sg: lambda P, dd: rodrigues(P, H1, H2, sg * math.radians(RUD_DEG) * dd / 256))(H1, H2, sg)
        for o in offs:
            f = F(o); h = Hook(o)
            pos = {i: V[i] for i in f['idx']}
            uvf = affine_uv([V[i] for i in f['idx']], f['uv'])
            h1, h2, t2 = h.lv(H1), h.lv(H2), h.lv(T2)
            t1r, t2r = h.lv(V[a367], CH['rud'], fn), h.lv(T2, CH['rud'], fn)
            P = {a370: V[a370], a369: V[a369], a368: V[a368], h1: H1, h2: H2, t2: T2, t1r: V[a367], t2r: T2}
            fwd_order = f['idx'][0] == a370          # 0x14de 這面的順序是 367,368,369,370 還是反過來
            lower, upper, rud = [a370, a369, h2, h1], [a369, a368, t2, h2], [h1, h2, t2r, t1r]
            if f['idx'][0] == a367 or f['idx'][1] == a368:     # 原面 = 367→368→369→370 方向：反轉
                lower, upper, rud = lower[::-1], upper[::-1], rud[::-1]
            # 確認繞的方向和原面一樣
            ref = newell([V[i] for i in f['idx']])
            for poly in (lower, upper, rud):
                nn = newell([P[i] for i in poly]); assert sum(nn[k] * ref[k] for k in range(3)) > 0, (hex(o), poly)
            for poly, ch in ((lower, None), (upper, None), (rud, CH['rud'])):
                h.faces.append((f, poly, [uvf(P[i][1], P[i][2]) for i in poly], ch, fn if ch is not None else None, [P[i] for i in poly]))
            hooks.append(h)

    tail = bytes(c).find(SIG)
    VA = lambda off: code['va'] + off
    # ---- 區塊：資料、CTL 程式、掛勾 ----
    L = 0
    for _ in range(4):
        thunk_new = thunk + L
        blk = bytearray()
        DV = 0; blk += bytes(12)
        POSE = len(blk); blk += bytes(4)
        CT = len(blk); blk += bytes(32 * 8)
        TE = len(blk)
        ents = []                     # (block 內位置, ch, isbyte, base, deltas)
        hook_bytes = []
        # 先排掛勾（位置算好才知道表的內容）；表大小固定 = 筆數 × 16，先算筆數
        # 第一趟：表放空位，量出筆數
        def build_hooks(start, ctl_at):
            out = bytearray(); E = []; starts = []
            for h in hooks:
                at = start + len(out); starts.append(at)
                g = bytearray(b'\xf0\x00')
                g += b'\xe8' + struct.pack('<i', ctl_at - (at + 2 + 5))
                ret_to = at + 2 + 5 + 11
                g += b'\x68' + struct.pack('<I', VA(tail + ret_to)) + b'\x68' + struct.pack('<I', thunk_new) + b'\xc3'
                relo = [at + 2 + 5 + 1, at + 2 + 5 + 6]
                vb = at + len(g)
                g += struct.pack('<BBHH', 0x82, 0, len(h.verts), XSLOT * 8)
                for k, (pp, ch, fn) in enumerate(h.verts):
                    g += struct.pack('<3h', *[round(v) for v in pp])
                    if ch is not None:
                        K = [fn(pp, dd) for dd in KEYS]
                        for a in range(3):
                            vals = [round(q[a]) - round(pp[a]) for q in K]
                            if any(vals): E.append((vb + 6 + 6 * k + 2 * a, ch, False, round(pp[a]), vals))
                for fe in h.faces:
                    f, idx, uv, ch, fn = fe[:5]
                    gi = [XSLOT + i[1] if isinstance(i, tuple) else i for i in idx]
                    fo = at + len(g)
                    fb = face_bytes(c, f, gi, uv)
                    # 平面：靜止時用原面的（分割出來的面在同一平面上，也用原面的）
                    g += fb
                    if ch is not None and f['pl']:
                        q, small = f['pl']; qo = fo + (q - f['o'])
                        n0 = struct.unpack_from('<3h', c, q)
                        p0 = struct.unpack_from('<3b' if small else '<3h', c, q + 6)
                        rest = fe[5] if len(fe) > 5 else [V[i] if not isinstance(i, tuple) else h.verts[i[1]][0] for i in idx]
                        movable = [not isinstance(i, tuple) or h.verts[i[1]][1] is None for i in idx]
                        KP = []
                        for dd in KEYS:
                            Pm = [r if st else fn(r, dd) for r, st in zip(rest, movable)]
                            KP.append(plane_of(Pm, n0, small))
                        for a in range(3):
                            vals = [round(KP[s][0][a] - KP[2][0][a]) for s in range(5)]
                            if any(vals): E.append((qo + 2 * a, ch, False, n0[a], vals))
                            pv = [round(KP[s][1][a] - KP[2][1][a]) for s in range(5)]
                            if any(pv):
                                if small: E.append((qo + 6 + a, ch, True, p0[a], pv))
                                else: E.append((qo + 6 + 2 * a, ch, False, p0[a], pv))
                g += b'\x1e'
                out += g; hook_bytes.append(relo)
            return out, E, starts
        _, E0, _ = build_hooks(0, 0)
        NE = len(E0)
        blk += bytes(16 * NE)
        CTL = len(blk)
        Lpos = CTL + 7
        body = f"""
            pushfd
            pushad
            call next
        next:
            pop ebx
            sub ebx, {Lpos}
            {f8_ctl.x86(dict(dv=DV, ct=CT, te=TE, ne=NE, pose=POSE))}
            popad
            popfd
            ret
        """
        ctl = asm(body); assert ctl[2] == 0xE8
        blk += ctl
        HS = len(blk)
        hook_bytes.clear()
        hb, E, starts = build_hooks(HS, CTL)
        assert len(E) == NE
        blk += hb
        tb = bytearray()
        for addr, ch, isb, base, D in E:
            tb += struct.pack('<hBBh5h', addr, ch, 2 if isb else 0, base, *D)
        blk[TE:TE + len(tb)] = tb
        if len(blk) == L: break
        L = len(blk)
    room = nxt - code['va'] - len(c)
    assert len(blk) <= room, (len(blk), room)
    relocs = [r for rr in hook_bytes for r in rr]
    # 原面 → 6E 呼叫 + 38 跳過
    for h, at in zip(hooks, starts):
        f = F(h.at); o = h.at
        assert f['end'] - o >= 9
        pat = b'\x6e\x00' + struct.pack('<i', (tail + at) - (o + 6)) + b'\x38' + struct.pack('<h', f['end'] - (o + 6 + 3))
        c[o:o + len(pat)] = pat
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blk), extra_relocs=relocs)
    out = shrink_reloc(out)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(f'{dst}: ctl block {len(blk)} B (room {room}), {len(hooks)} hooks, {NE} entries, file {len(out)} B')


if __name__ == '__main__':
    main()

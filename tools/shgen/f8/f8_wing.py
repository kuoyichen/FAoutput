#!/usr/bin/env python3
"""F-8 十字軍：可變攻角機翼（抬起 7°、翼根露出紅色）＋ 停機折翼（Kuoyi 2026-12-22）。

不用 C4 零件：機翼的頂點直接在高解析 LOD 的頂點緩衝（CODE 0x1C78，368 點）裡改寫，所以停著的兩個姿勢
（放平、抬起、折起）都是機身頂點本身，不會有 C4 取整數造成的縫（靜止規則）。
  * 姿勢參數 s：0 = 抬起 7°（轉軸 = 翼根後緣 fwd -22、up 12 的橫軸），1024 = 放平，4096 = 折起 FOLD°
    （外翼 |x| > 32，以 x = ±32、up 10.5 的前後軸往上折）。s 在關鍵格 0/1024/2048/3072/4096 之間線性內插。
  * 目標：停住（|速度| < 1 ft/s、離地 < 60 ft、推力 < 20%、起落架放下）→ 4096；起落架放下或在彈射器上
    （狀態 8/9）→ 0；其他 → 1024。每架飛機一格（32 格，以物件編號 & 31），以遊戲時鐘 [0x552928] 移動。
  * 每畫一次（高 LOD 開頭，標頭的 48 跳躍改指到新區塊）就把機翼頂點、受影響面的法向量與平面點，
    依 s 寫回 SH（共用位元組規則：用之前先寫）。
  * 抬起時（s < 900）：翼根下露出的機身畫成紅色（161）。右邊：機身頂上原有的兩片細條改色；左邊原模型沒有
    細條，新增一片同位置的紅面。兩側各一片紅色三角形補翼根前緣下面的楔形縫。放平時這些紅面用 38 跳過。
只改高解析 LOD；中低 LOD 太遠，7° 看不出來。
用法：python3 f8_wing.py 輸入.SH 輸出.SH [FOLD 角度=80]
"""
import math, os, struct, sys
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections, insert_blocks
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
HDR48 = 0x6F                 # 標頭：A6 之後的 48 → 高 LOD
HI = 0x1C68                  # 高 LOD（E2 _f8.PIC）
BUF = 0x1C78                 # 高 LOD 頂點緩衝 82，368 點，(x, 前, 上)
RAISE = float(os.environ.get("RAISE", "7.0"))
HF, HU = -22.0, 12.0         # 抬起轉軸（翼根後緣）
FX, FU = 32.0, 10.5          # 折翼轉軸
RED = 161
# 右翼、左翼的面（CODE 位移），由 sh_flow 的高 LOD 面列表挑出（|x| >= 7、up 6..14、fwd -52..6 的機翼面）
WING_R = [0x2d1f, 0x4c00, 0x4bbb, 0x4bdb, 0x2cc1, 0x2ce4, 0x2cff, 0x2c8a, 0x2c9c, 0x2c65, 0x2bb6, 0x2bdb, 0x2c00, 0x2c25, 0x2c45]
WING_L = [0x5817, 0x57cd, 0x57f4, 0x5783, 0x57a4, 0x575a, 0x56cc, 0x562e, 0x5657, 0x5680, 0x56a3, 0x56ef, 0x5712, 0x5739]
# 機翼上另外畫的零件（前緣襟翼、後緣襟翼）：各自的 82（起始格 = 欄位/8），座標就是機身座標、沒有 C4
PARTS82 = [0x5c49, 0x5d52, 0x5e70, 0x5f94, 0x60be, 0x61dc, 0x62b5, 0x63eb]
WING_X = [0x4c2a, 0x5862]               # FA 畫到、sh_flow 漏掉的機翼下表面（右翼根、左翼）
SPINE = [0x413b, 0x4703, 0x3dc9, 0x3e10]   # v4（Kuoyi：翼根整個抬起來）：機翼正上方那段機身頂（背脊 fwd 4..-19）跟機翼一起抬
BEACON = [0x3862, 0x3912]                  # 背脊上的小紅燈（兩面）
RING = eval(os.environ.get("RING", "[159, 163, 115, 196, 197]"))  # 背脊 + 翼根在 fwd 4 的斷面（左到右）：抬起後這條線前面露出紅色的正面
HOST = {'R': 0x4c00, 'L': 0x5817}      # 各側第一個畫的機翼面：前面接紅面區塊
STRIPS = [0x46bb, 0x43fa]              # 右邊翼根下機身頂上的細條（抬起時改紅色）
NEWV = {84: (-8, 4, 12), 85: (-5, 6, 12), 86: (-5, -21, 11), 87: (-7, -22, 12)}   # 左邊紅面用的固定點（原本沒用到的格）
LE_R, LE_L = 193, 150                  # 翼根前緣上緣點（會跟著抬起）
H_R, A_R = 187, 195                    # 右邊機身上的固定點：翼根後緣下 (7,-22,12)、前緣下 (8,4,12)


def rd(c, o, f): return struct.unpack_from(f, c, o)


def face(c, o):
    fl, col = rd(c, o + 1, '<HH'); q = o + 5; pl = None
    if fl & 0x60:
        pl = (q, fl & 0x200 != 0); q += 6 + (3 if fl & 0x200 else 6)
    k = c[q]; q += 1
    idx = [rd(c, q + 2 * i, '<H')[0] for i in range(k)] if fl & 0x400 else list(c[q:q + k])
    q += 2 * k if fl & 0x400 else k
    if fl & 4: q += k * (2 if fl & 0x100 else 4)
    return dict(o=o, fl=fl, col=col, pl=pl, idx=idx, end=q)


def normal_point(P, byte_pt):
    n = [0, 0, 0]
    for k in range(len(P)):
        p, q = P[k], P[(k + 1) % len(P)]
        n[0] += p[1] * q[2] - p[2] * q[1]; n[1] += p[2] * q[0] - p[0] * q[2]; n[2] += p[0] * q[1] - p[1] * q[0]
    L = math.sqrt(sum(x * x for x in n)) or 1
    nrm = [-n[0] / L * 32767, -n[2] / L * 32767, -n[1] / L * 32767]     # (x, 上, 前)
    cen = [sum(p[i] for p in P) / len(P) for i in range(3)]
    return nrm, [cen[0], cen[2], cen[1]]


def face_bytes(fl, col, idx, P):
    """新面（平面色，0x200 = 平面點用 byte）；繞向照原檔：法向量朝外"""
    nrm, pt = normal_point(P, True)
    b = struct.pack('<BHH', 0xFC, fl, col) + struct.pack('<3h', *[round(v) for v in nrm]) + struct.pack('<3b', *[round(v) for v in pt])
    return b + bytes([len(idx)]) + bytes(idx)


def drawn_faces(path):
    """FA 自己畫高 LOD 時經過的所有 FC 面（tools/fa_render 跑 FA.EXE 的繪圖程式，各角度 + 襟翼收放兩種）。
    sh_flow 遇到 0x50/0x6E（BSP）會停，漏掉很多面，所以用這個。結果暫存在 /tmp（以檔案 md5 為名）。"""
    import hashlib, json, tempfile
    cache = os.path.join(tempfile.gettempdir(), 'f8faces_%s.json' % hashlib.md5(open(path, 'rb').read()).hexdigest())
    if os.path.exists(cache): return json.load(open(cache))
    sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'fa_render'))
    import fa_render as R
    from unicorn import UC_HOOK_CODE
    from unicorn.x86_const import UC_X86_REG_ESI
    out = set()
    for vv in ({}, {'_PLleftFlap': -1, '_PLrightFlap': -1}):
        f = R.FARender(width=640, height=480, dirs=[])
        cv = f.load_sh(path, vars=vv); dd = f.auto_dist()
        tab = struct.unpack('<256I', bytes(f.mu.mem_read(0x5183A0, 1024)))
        log = []
        hk = lambda mu, addr, size, u: log.append(mu.reg_read(UC_X86_REG_ESI) - cv - 2)
        for a in set(tab): f.mu.hook_add(UC_HOOK_CODE, hk, begin=a, end=a)
        for az in range(0, 360, 45):
            for el in (-60, -20, 20, 60):
                cam = R.orbit(az, el, dd, (0, 0, 0)); f.set_object(clock=1000, speed=400, thrust=80, alt=5000, agl=5000)
                try: f.draw([dict(code=cv, ang=(0, 0, 0))], cam_pos=cam, cam_ang=R.look_at(cam, (0, 0, 0)))
                except Exception: pass
        mem = bytes(f.mu.mem_read(cv, f.code_size))
        out |= set(o for o in log if 0 <= o < len(mem) and mem[o] == 0xFC)
    json.dump(sorted(out), open(cache, 'w'))
    return sorted(out)


def face16(fl, col, idx, P, bp=True):
    """新面，u16 索引（0x400）"""
    nrm, pt = normal_point(P, bp)
    fl |= 0x400 | 0x60
    if bp: fl |= 0x200
    else: fl &= ~0x200
    b = struct.pack('<BHH', 0xFC, fl, col) + struct.pack('<3h', *[round(v) for v in nrm])
    b += struct.pack('<3b' if bp else '<3h', *[round(v) for v in pt])
    return b + bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx)


def main():
    src, dst = sys.argv[1], sys.argv[2]
    FOLD = float(sys.argv[3]) if len(sys.argv) > 3 else 80.0
    DRAWN = drawn_faces(src)
    d = bytearray(open(src, 'rb').read())
    from f18g_growler import grow_vas
    d = bytearray(grow_vas(d, 0x3800))      # 加長的 CODE 不能蓋到後面 .idata 的 VA（F8 的 CODE 原本到 VA 0x8000）
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); CB = code['va']
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    assert c[HDR48] == 0x48 and HDR48 + 4 + rd(c, HDR48 + 2, '<h')[0] == HI, 'header 48 not stock'
    assert c[BUF] == 0x82 and rd(c, BUF + 2, '<HH') == (368, 0)
    V = [list(rd(c, BUF + 6 + 6 * i, '<3h')) for i in range(368)]
    vaddr = lambda i: BUF + 6 + 6 * i
    MAIN_END = PARTS82[0]
    drawn_main = [o for o in DRAWN if BUF < o < MAIN_END]
    WF = WING_R + WING_L + WING_X + SPINE
    for o in WF: assert o in drawn_main, hex(o)
    W = set(i for o in WF for i in face(c, o)['idx'])
    other = set(i for o in drawn_main if o not in WF for i in face(c, o)['idx'])
    # 空格：主緩衝裡沒有任何面用到、也沒有 F6 的格（< 256，給 u8 索引的面用）
    f6 = {}
    q = BUF + 6 + 6 * 368
    while c[q] == 0xF6: f6[rd(c, q + 1, '<H')[0]] = q; q += 7
    # v3（Kuoyi：翼根亂成一團）：機翼跟機身共用的點分成兩個 → 機身面留原點（不動），機翼面用新的一格（會動）。
    # 主緩衝 368 格全用滿了，新點放在新區塊自己的小 82（格 700+，每次畫 HI 之前載入）
    XS = int(os.environ.get("XS", "451"))       # 格 451 起（襟翼零件用到 450）；FA 的投影點陣列只到 479，索引 >= 480 會畫出亂飛的面
    assert XS >= 451
    V += [None] * (XS + 32 - len(V))
    dup = {}; xslots = []
    for v in sorted(W & other):
        dup[v] = XS + len(xslots); xslots.append(dup[v]); V[dup[v]] = list(V[v])
    FIDX = {}                        # 機翼面改過索引後的點
    RELO = {}                        # u8 索引的面放不下新格 → 整面搬到新區塊（u16），原位置 38 跳過去
    for o in WF:
        f = face(c, o); q = o + 5 + (6 + (3 if f['fl'] & 0x200 else 6) if f['fl'] & 0x60 else 0) + 1
        FIDX[o] = [dup.get(i, i) for i in f['idx']]
        if FIDX[o] == f['idx']: continue
        if f['fl'] & 0x400:
            for k, i in enumerate(FIDX[o]): struct.pack_into('<H', c, q + 2 * k, i)
        else:
            assert o not in HOST.values()
            k = len(f['idx'])
            assert c[q - 1] == k                     # q = 第一個索引
            RELO[o] = bytes([0xFC]) + struct.pack('<H', f['fl'] | 0x400) + bytes(c[o + 3:q]) + \
                b''.join(struct.pack('<H', i) for i in FIDX[o]) + bytes(c[q + k:f['end']])
    fidx = lambda o: FIDX[o] if o in FIDX else face(c, o)['idx']
    CTL = os.environ.get('CTL', '1') == '1'          # F8_18 起：可動翼面（f8_ctl.py）+ 方向舵裂縫
    if CTL:
        import f8_ctl
        r107 = f8_ctl.prepare(c, V, face, XS, xslots, RELO)
    Wm = (W - set(dup)) | set(dup.values())          # 會動的點
    side = {i: (1 if V[i][0] > 0 else -1) for i in Wm}
    NX = len(xslots); assert XS + NX <= 480, "FA 的投影點只到格 479"
    F6A = BUF + 6 + 6 * 368                          # 主 82 後面緊跟的 F6（82 自己一起讀）
    Q0 = F6A
    while c[Q0] == 0xF6: Q0 += 7
    assert c[BUF] == 0x82 and rd(c, BUF + 2, '<HH') == (368, 0)
    XF6 = b''.join(bytes([0xF6]) + struct.pack('<H', d_) + bytes(c[f6[v] + 3:f6[v] + 7]) for v, d_ in dup.items() if v in f6)
    vaddr0 = vaddr
    vaddr = lambda i: ('X', i - XS) if i >= XS else vaddr0(i)

    # 折起來的外翼面（|x| 31..，有點到 36 以外）：全折時原位置跳過，改畫在依眼睛 x 排序的靜態區塊
    def is_outer(P): return min(abs(p[0]) for p in P) >= 31 and max(abs(p[0]) for p in P) >= 36
    outer_v = set()
    for o in WF:
        P = [V[i] for i in fidx(o)]
        if is_outer(P): outer_v |= set(fidx(o))
    inner_v = set(i for o in WF if not is_outer([V[j] for j in fidx(o)]) for i in fidx(o))

    def folds(P, i=None):
        if abs(P[0]) > FX + 0.2: return True
        return i is not None and i in outer_v and i not in inner_v

    def pose_xyz(P, sx, s, i=None):
        x, f, u = P
        if s == 1: return (x, f, u)
        if s == 0:
            a = math.radians(RAISE); df, du = f - HF, u - HU
            return (x, HF + df * math.cos(a) - du * math.sin(a), HU + df * math.sin(a) + du * math.cos(a))
        if not folds(P, i): return (x, f, u)
        a = math.radians(FOLD * (s - 1) / 3); dx, du = x - sx * FX, u - FU
        if sx > 0: return (sx * FX + dx * math.cos(a) - du * math.sin(a), f, FU + dx * math.sin(a) + du * math.cos(a))
        return (sx * FX + dx * math.cos(a) + du * math.sin(a), f, FU - dx * math.sin(a) + du * math.cos(a))

    def pose(i, s):
        """s = 0..4 關鍵格：0 抬起、1 放平、2..4 折 1/3、2/3、全"""
        if i not in Wm or s == 1: return tuple(V[i])
        return pose_xyz(V[i], side[i], s, i)

    def rot_n(n, sx, s):
        """法向量（x, 上, 前）跟著姿勢轉"""
        x, u, f = n
        if s == 0:
            a = math.radians(RAISE); return (x, f * math.sin(a) + u * math.cos(a), f * math.cos(a) - u * math.sin(a))
        a = math.radians(FOLD * (s - 1) / 3)
        if sx > 0: return (x * math.cos(a) - u * math.sin(a), x * math.sin(a) + u * math.cos(a), f)
        return (x * math.cos(a) + u * math.sin(a), -x * math.sin(a) + u * math.cos(a), f)

    words, bytes_ = [], []          # (CODE 位移, [5 個關鍵值])
    for i in sorted(Wm):
        K = [pose(i, s) for s in range(5)]
        for a in range(3):
            vals = [round(k[a]) for k in K]
            if len(set(vals)) > 1:
                va = vaddr(i); words.append(((va[0], va[1], a) if isinstance(va, tuple) else va + 2 * a, vals))
    # 平面：FA 畫到的面裡用到會動點的（主緩衝）
    for o in drawn_main:
        f = face(c, o); fi = fidx(o)
        if not f['pl'] or not set(fi) & Wm: continue
        q, bp = f['pl']
        stock_n = list(rd(c, q, '<3h')); stock_p = list(rd(c, q + 6, '<3b' if bp else '<3h'))
        PK = [normal_point([pose(i, s) for i in fi], bp) for s in range(5)]
        for a in range(3):
            vals = [max(-32767, min(32767, round(stock_n[a] + PK[s][0][a] - PK[1][0][a]))) for s in range(5)]
            if len(set(vals)) > 1: words.append((q + 2 * a, vals))
            pv = [round(stock_p[a] + PK[s][1][a] - PK[1][1][a]) for s in range(5)]
            if len(set(pv)) > 1:
                if bp: bytes_.append((q + 6 + a, [max(-128, min(127, v)) for v in pv]))
                else: words.append((q + 6 + 2 * a, pv))
    # 機翼零件：頂點 + 之後到 1E 為止的面
    toggles = []                    # (面位移, 原 3 位元組, 跳過的 3 位元組)：全折時跳過
    panel = {1: [], -1: []}         # 靜態折翼區塊要畫的面：(fl, col, [座標], 原記錄位移, uv 位元組, [來源 (82, 格)])
    def add_outer(o, P, sx, uvb):
        f = face(c, o)
        toggles.append((o, bytes(c[o:o + 3]), b'\x38' + struct.pack('<h', f['end'] - (o + 3))))
        return f
    for o in WF:
        f = face(c, o); f = dict(f, idx=fidx(o)); P = [V[i] for i in f['idx']]
        if is_outer(P):
            add_outer(o, P, side[f['idx'][0]] if f['idx'][0] in side else (1 if P[0][0] > 0 else -1), None)
            sx = 1 if P[0][0] > 0 else -1
            panel[sx].append((f, [tuple(p) for p in P], [pose_xyz(p, sx, 4, i) for p, i in zip(P, f['idx'])], o))
    UP_VARIANT = {0x5c49, 0x5d52, 0x61dc, 0x63eb}
    for pb in PARTS82:
        assert c[pb] == 0x82
        n, st8 = rd(c, pb + 2, '<HH'); st = st8 // 8
        PV = [rd(c, pb + 6 + 6 * j, '<3h') for j in range(n)]
        PS = [1 if P[0] > 0 else -1 for P in PV]
        pouter = set()
        q = pb + 6 + 6 * n; fl_ = []
        while c[q] in (0xFC, 0xF6):
            if c[q] == 0xF6: q += 7; continue
            f = face(c, q); fl_.append(f); q = f['end']
        assert c[q] == 0x1E, hex(q)
        for f in fl_:
            if is_outer([PV[i - st] for i in f['idx']]): pouter |= set(i - st for i in f['idx'])
        pinner = set(i - st for f in fl_ if not is_outer([PV[j - st] for j in f['idx']]) for i in f['idx'])
        def ppose(j, t):
            P = PV[j]
            if t >= 2 and abs(P[0]) <= FX + 0.2 and j in pouter and j not in pinner:
                # 只屬於外翼面的鉸鍊內側點也跟著折
                a = math.radians(FOLD * (t - 1) / 3); sx = PS[j]; dx, du = P[0] - sx * FX, P[2] - FU
                if sx > 0: return (sx * FX + dx * math.cos(a) - du * math.sin(a), P[1], FU + dx * math.sin(a) + du * math.cos(a))
                return (sx * FX + dx * math.cos(a) + du * math.sin(a), P[1], FU - dx * math.sin(a) + du * math.cos(a))
            return pose_xyz(P, PS[j], t)
        for j in range(n):
            K = [ppose(j, t) for t in range(5)]
            for a in range(3):
                vals = [round(k[a]) for k in K]
                if len(set(vals)) > 1: words.append((pb + 6 + 6 * j + 2 * a, vals))
        for f in fl_:
            P = [PV[i - st] for i in f['idx']]
            if is_outer(P):
                add_outer(f['o'], P, PS[f['idx'][0] - st], None)
                if pb in UP_VARIANT:
                    sx = 1 if P[0][0] > 0 else -1
                    panel[sx].append((f, [tuple(p) for p in P], [ppose(i - st, 4) for i in f['idx']], f['o']))
            if not f['pl']: continue
            pq, bp = f['pl']
            stock_n = list(rd(c, pq, '<3h')); stock_p = list(rd(c, pq + 6, '<3b' if bp else '<3h'))
            PK = [normal_point([ppose(i - st, t) for i in f['idx']], bp) for t in range(5)]
            for a in range(3):
                vals = [max(-32767, min(32767, round(stock_n[a] + PK[t][0][a] - PK[1][0][a]))) for t in range(5)]
                if len(set(vals)) > 1: words.append((pq + 2 * a, vals))
                pv = [round(stock_p[a] + PK[t][1][a] - PK[1][1][a]) for t in range(5)]
                if len(set(pv)) > 1:
                    if bp: bytes_.append((pq + 6 + a, [max(-128, min(127, v)) for v in pv]))
                    else: words.append((pq + 6 + 2 * a, pv))
    ctl_ents = f8_ctl.entries(c, V, face, fidx, normal_point, vaddr, WF, r107) if CTL else []
    NE = len(ctl_ents); print("ctl entries", NE)
    # 紅面（抬起時才畫）：翼根下機身斷面 = 機身頂固定線（後緣鉸鍊、翼根前緣、前緣延伸根部）到抬起的機翼根部線，
    # 兩面都畫；加上機翼自己的根部端面（上下表面之間）
    def tri2(a, b, cc, P):
        return face16(0x261, RED, [a, b, cc], P) + face16(0x261, RED, [cc, b, a], P[::-1])
    RB = {'R': [b''], 'L': [b'']}
    # v5（Kuoyi：紅面從後面看得到、穿透）：紅色正面只畫朝前那一面，而且整架畫完才畫（06 節點：機身頂斜面以上才最後畫，
    # 以下就先畫、讓前面的機身蓋過去）
    WALL = {'L': [], 'R': []}
    WSIDE = int(os.environ.get('WSIDE', '-1'))
    def tri1(a, b, cc, P):
        ax, ay, az = (P[1][k] - P[0][k] for k in range(3)); bx, by, bz = (P[2][k] - P[0][k] for k in range(3))
        nf = az * bx - ax * bz                          # 法向量的 fwd 分量（x, fwd, up 座標）
        if (nf > 0) != (WSIDE > 0): a, cc, P = cc, a, P[::-1]
        return face16(0x261, RED, [a, b, cc], P)
    mv = lambda i: dup.get(i, i)
    for a_, b_ in zip(RING, RING[1:]):
        A0, B0, A1, B1 = tuple(V[a_]), tuple(V[b_]), pose(mv(a_), 0), pose(mv(b_), 0)
        sd = 'R' if A0[0] + B0[0] >= 0 else 'L'
        WALL[sd].append(tri1(a_, b_, mv(b_), [A0, B0, B1])); WALL[sd].append(tri1(a_, mv(b_), mv(a_), [A0, B1, A1]))
    # v6（Kuoyi：兩側與機翼相連處補垂直灰色面，不然看穿天空）：x = ±8 平面上，機身頂邊（後鉸鍊 → fwd 4）到抬起的翼根上緣
    GREY = 149                                       # 機身側原廠平塗灰（0x41a3 那片）
    for sd, FB, FF, UF, UB in (('L', 137, 139, 159, 149), ('R', 187, 195, 197, 198)):
        P = lambda i: tuple(V[i]) if i < 368 else pose(i, 0)
        RB[sd][0] += face16(0x261, GREY, [FB, FF, mv(UF)], [P(FB), P(FF), pose(mv(UF), 0)])
        RB[sd][0] += face16(0x261, GREY, [mv(UF), FF, FB], [pose(mv(UF), 0), P(FF), P(FB)])
        RB[sd][0] += face16(0x261, GREY, [FB, mv(UF), mv(UB)], [P(FB), pose(mv(UF), 0), pose(mv(UB), 0)])
        RB[sd][0] += face16(0x261, GREY, [mv(UB), mv(UF), FB], [pose(mv(UB), 0), pose(mv(UF), 0), P(FB)])
    # ---- 新區塊 ----
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    thunk = None
    for i in range(len(c) - 11):     # 原檔 F0 結尾的 push do_start_interp
        if c[i] == 0x68 and c[i + 5] == 0x68 and c[i + 10] == 0xC3:
            t = rd(c, i + 6, '<I')[0] - CB
            if t >= tail: thunk = t; break
    assert thunk
    NW, NB, NT = len(words), len(bytes_), len(toggles)

    # 靜態折翼區塊（每側一個）：E2 貼圖 + 自己的 82（全折座標，格 600+/660+）+ 面（u16 索引、全折的法向量/平面點，UV 照抄）
    E2 = bytes(c[HI:HI + 16]); assert E2[0] == 0xE2 and c[HI + 16] == 0x82
    def panel_block(sx, slot0):
        pts = []
        for f, P0, P1, o in panel[sx]:
            for p in P1:
                k = tuple(round(v) for v in p)
                if k not in pts: pts.append(k)
        b = bytearray(E2) + struct.pack('<BBHH', 0x82, 0, len(pts), slot0 * 8)
        for p in pts: b += struct.pack('<3h', *p)
        for f, P0, P1, o in panel[sx]:
            fl = f['fl']; idx = [slot0 + pts.index(tuple(round(v) for v in p)) for p in P1]
            q = o + 5; bp = bool(fl & 0x200)
            if fl & 0x60: q += 6 + (3 if bp else 6)
            k = c[q]; q += 1 + (2 * k if fl & 0x400 else k)
            uv = bytes(c[q:f['end']])
            P1r = [tuple(round(v) for v in p) for p in P1]
            rec = struct.pack('<BHH', 0xFC, fl | 0x400, f['col'])
            if fl & 0x60:
                nrm, pt = normal_point(P1r, bp)
                rec += struct.pack('<3h', *[round(v) for v in nrm]) + struct.pack('<3b' if bp else '<3h', *[round(v) for v in pt])
            rec += bytes([len(idx)]) + b''.join(struct.pack('<H', i) for i in idx) + uv
            b += rec
        return bytes(b + b'\x00\x00')
    PB = {1: panel_block(1, 600), -1: panel_block(-1, 660)}
    def node6(p, n0, d0, a, b):
        return struct.pack('<BB6h', 0x06, 0, n0, d0, 0, 0, 0, 0) + struct.pack('<hh', a - (p + 16), b - (p + 18))

    def build(L_total, lay):
        """lay: 各段在新區塊裡的位移（第一次估算後再組一次）"""
        base = tail                                   # 新區塊在 CODE 裡的位移
        sg = lambda v: f"+ {v}" if v >= 0 else f"- {-v}"
        x86 = f"""
            pushfd
            pushad
            call nx
        nx:
            pop ebx
            sub ebx, {lay['nx']}
            mov edx, 1024
            movzx ecx, word ptr [0x580bec]
            test ecx, ecx
            jz have
            mov esi, dword ptr [ecx*4 + 0x553848]
            test esi, esi
            jz have
            mov al, byte ptr [esi + 0xe3]
            cmp al, 8
            je raise
            cmp al, 9
            je raise
            test byte ptr [esi + 0x16f], 0x40
            jz have
            mov eax, dword ptr [esi + 0x34]
            add eax, 0xff
            cmp eax, 0x1fe
            ja raise
            mov eax, dword ptr [esi + 0x15]
            sub eax, dword ptr [esi + 0x2f]
            cmp eax, {60 << 8}
            jg raise
            cmp dword ptr [esi + 0x1ee], {20 << 8}
            jge raise
            mov edx, 4096
            jmp have
        raise:
            xor edx, edx
        have:
            mov eax, ecx
            and eax, 31
            lea edi, [ebx + eax*8 + {lay['st']}]
            mov eax, dword ptr [0x552928]
            cmp word ptr [edi], cx
            jne snap
            mov esi, eax
            sub esi, dword ptr [edi + 4]
            cmp esi, 256
            ja snap
            mov dword ptr [edi + 4], eax
            shl esi, 1
            movzx eax, word ptr [edi + 2]
            cmp eax, edx
            jl up
            sub eax, esi
            cmp eax, edx
            jge store
            mov eax, edx
            jmp store
        up:
            add eax, esi
            cmp eax, edx
            jle store
            mov eax, edx
            jmp store
        snap:
            mov word ptr [edi], cx
            mov dword ptr [edi + 4], eax
            mov eax, edx
        store:
            mov word ptr [edi + 2], ax
            mov word ptr [ebx + {lay['pose']}], ax
            push eax
            push ecx
            push esi
            cmp eax, 1024
            jae nowall
            mov word ptr [ebx + {lay['wnode'] + 16}], {lay['wallL'] - lay['wnode'] - 18}
            mov word ptr [ebx + {lay['wnode'] + 36}], {lay['wallR'] - lay['wnode'] - 38}
            jmp wdone
        nowall:
            mov word ptr [ebx + {lay['wnode'] + 16}], 0
            mov word ptr [ebx + {lay['wnode'] + 36}], 0
        wdone:
            cmp eax, 4096
            jb nf
            mov word ptr [ebx + {lay['nb2'] + 2}], {lay['node'] - lay['nb2'] - 4}
            lea esi, [ebx + {lay['tt']}]
            mov ecx, {NT}
        tfa:
            movsx eax, word ptr [esi]
            mov dx, word ptr [esi + 5]
            mov word ptr [ebx + eax], dx
            mov dl, byte ptr [esi + 7]
            mov byte ptr [ebx + eax + 2], dl
            add esi, 8
            dec ecx
            jnz tfa
            jmp fdone
        nf:
            mov word ptr [ebx + {lay['nb2'] + 2}], {HI - (tail + lay['nb2'] + 4)}
            lea esi, [ebx + {lay['tt']}]
            mov ecx, {NT}
        tfb:
            movsx eax, word ptr [esi]
            mov dx, word ptr [esi + 2]
            mov word ptr [ebx + eax], dx
            mov dl, byte ptr [esi + 4]
            mov byte ptr [ebx + eax + 2], dl
            add esi, 8
            dec ecx
            jnz tfb
        fdone:
            pop esi
            pop ecx
            pop eax
            cmp eax, 4095
            jbe sok
            mov eax, 4095
        sok:
            mov ecx, eax
            shr ecx, 10
            and eax, 1023
            mov ebp, eax
            xor eax, eax
            cmp word ptr [edi + 2], 900
            jb red_on
            mov word ptr [ebx + {lay['rbR'] + 1}], {lay['lenR']}
            mov word ptr [ebx + {lay['rbL'] + 1}], {lay['lenL']}
            mov word ptr [ebx {sg(STRIPS[0] + 3 - base)}], 149
            mov word ptr [ebx {sg(STRIPS[1] + 3 - base)}], 149
            jmp red_done
        red_on:
            mov word ptr [ebx + {lay['rbR'] + 1}], ax
            mov word ptr [ebx + {lay['rbL'] + 1}], ax
            mov word ptr [ebx {sg(STRIPS[0] + 3 - base)}], {RED}
            mov word ptr [ebx {sg(STRIPS[1] + 3 - base)}], {RED}
        red_done:
            lea esi, [ebx + {lay['tw']}]
            mov edi, {NW}
        lw:
            movsx edx, word ptr [esi + ecx*2 + 2]
            movsx eax, word ptr [esi + ecx*2 + 4]
            sub eax, edx
            imul eax, ebp
            sar eax, 10
            add eax, edx
            movsx edx, word ptr [esi]
            mov word ptr [ebx + edx], ax
            add esi, 12
            dec edi
            jnz lw
            lea esi, [ebx + {lay['tb']}]
            mov edi, {NB}
            test edi, edi
            jz bdone
        lb:
            movsx edx, byte ptr [esi + ecx + 2]
            movsx eax, byte ptr [esi + ecx + 3]
            sub eax, edx
            imul eax, ebp
            sar eax, 10
            add eax, edx
            movsx edx, word ptr [esi]
            mov byte ptr [ebx + edx], al
            add esi, 7
            dec edi
            jnz lb
        bdone:
            {f8_ctl.x86(dict(lay, ne=NE)) if NE else ''}
            popad
            popfd
            push {CB + base + lay['nb2']}
            push {CB + thunk + L_total}
            ret
        """
        enc, _ = ks.asm(x86, 0)
        enc = bytes(enc)
        nxo = enc.find(bytes.fromhex('5b81eb'))       # pop ebx; sub ebx → call 的回到位址 = 位移 nx
        return enc
    # 版面：F0 x86 | NB2: 48 → HI | 表（words）| 表（bytes）| 狀態表 32×8 | RB_R | RB_L
    lay = dict(dv=0, ct=0, te=0, pose=0, wnode=0, wallL=0, wallR=0, x82=0, fx=0, nx=0, st=0, rbR=0, rbL=0, lenR=0, lenL=0, tw=0, tb=0, nb2=0, tt=0, node=0, sub1=0, hij=0, pr=0, pl=0)
    for it in range(4):
        x = build(0, lay)
        callat = x.find(bytes.fromhex('e800000000')); lay['nx'] = 2 + callat + 5
        pos = 2 + len(x)
        lay['nb2'] = pos; pos += 4
        lay['tw'] = pos; pos += 12 * NW
        lay['tb'] = pos; pos += 7 * NB
        lay['st'] = pos; pos += 32 * 8
        lay['pose'] = pos; pos += 2                 # 這一架這次畫的姿勢（0 抬起 .. 1024 平 .. 4096 折），給 f8_stores 的外掛跟著抬
        lay['tt'] = pos; pos += 8 * NT
        lay['rbR'] = pos; lay['lenR'] = sum(len(b) for b in RB['R'])
        pos += 3 + lay['lenR'] + (WR_host := face(c, HOST['R']))['end'] - HOST['R'] + 3
        lay['rbL'] = pos; lay['lenL'] = sum(len(b) for b in RB['L'])
        pos += 3 + lay['lenL'] + face(c, HOST['L'])['end'] - HOST['L'] + 3
        lay['fx'] = pos; pos += sum(len(r) + 3 for r in RELO.values())
        lay['x82'] = pos; pos += 6 + 6 * (XS + NX) + (Q0 - F6A) + len(XF6)
        lay['wnode'] = pos; pos += 40
        lay['wallL'] = pos; pos += sum(len(w) for w in WALL['L']) + 2
        lay['wallR'] = pos; pos += sum(len(w) for w in WALL['R']) + 2
        lay['node'] = pos; pos += 20
        lay['sub1'] = pos; pos += 20
        lay['hij'] = pos; pos += 4
        lay['pr'] = pos; pos += len(PB[1])
        lay['pl'] = pos; pos += len(PB[-1])
        lay['dv'] = pos; pos += 10                  # F8_18 翼面：這次畫的 5 個偏轉量（放最後：前面的 48 跳 HI 要在 rel16 範圍內）
        lay['ct'] = pos; pos += 32 * 8              # 翼面：AI 滾轉速率表
        lay['te'] = pos; pos += 16 * NE             # 翼面：頂點 / 法向量 / 平面點表
        total = pos
    x = build(total, lay)
    assert 2 + len(x) == lay['nb2']
    blk = bytearray(b'\xf0\x00' + x)
    # NB2：48 → HI
    blk += b'\x48\x00' + struct.pack('<h', HI - (tail + lay['nb2'] + 4))
    host_copy = {}
    reloc_tbl = []
    # 先放 RB（因為表要記主機面的新位址）
    rb_bytes = bytearray()
    for sd in 'RL':
        at = lay['rb' + sd]; hf = face(c, HOST[sd]); ln = hf['end'] - HOST[sd]
        part = bytearray(b'\x38' + struct.pack('<h', 0)) + b''.join(RB[sd])
        host_copy[HOST[sd]] = (at + len(part), ln)
        part += c[HOST[sd]:hf['end']]
        back = tail + at + len(part)
        part += b'\x38' + struct.pack('<h', hf['end'] - (back + 3))
        assert len(part) == 3 + lay['len' + sd] + ln + 3
        rb_bytes += part
    fx_bytes = bytearray(); at = lay['fx']
    for o, rec in RELO.items():
        host_copy[o] = (at, 5 + 9 + 3)            # 只有面頭（法向量、平面點）會被表改寫
        back = tail + at + len(rec)
        fx_bytes += rec + b'\x38' + struct.pack('<h', face(c, o)['end'] - (back + 3)); at += len(rec) + 3
    def remap(off):
        if isinstance(off, tuple): return tail + lay['x82'] + 6 + 6 * (XS + off[1]) + 2 * off[2]
        if BUF + 6 <= off < BUF + 6 + 6 * 368: return tail + lay['x82'] + (off - BUF)
        for h, (cp, ln) in host_copy.items():
            if h <= off < h + ln: return tail + cp + (off - h)
        return off
    tw = bytearray()
    for off, vals in words: tw += struct.pack('<h5h', remap(off) - tail, *vals)
    tb = bytearray()
    for off, vals in bytes_: tb += struct.pack('<h5b', remap(off) - tail, *vals)
    tt = bytearray()
    for o, orig, jmp in toggles: tt += struct.pack('<h', o - tail) + orig + jmp
    rel_addrs = set(o for o, _ in words) | set(o for o, _ in bytes_)
    te = f8_ctl.table(ctl_ents, remap, tail, rel_addrs) if NE else b''
    blk += tw + tb + bytes(32 * 8) + b'\x00\x00' + tt + rb_bytes + fx_bytes
    # 新點要跟主 82（格 0）一起載入，不然 FA 不畫用到它們的貼圖面：主 82 整個搬到這裡，點數加長到 XS+NX
    # （368..XS-1 填 0，那些格是襟翼零件自己的 82 會重新載入），後面照抄 F6（82 自己一起讀）+ 新點的 F6，再 38 回原 F6 之後
    assert len(blk) == lay['x82']
    blk += struct.pack('<BBHH', 0x82, 0, XS + NX, 0) + bytes(c[BUF + 6:BUF + 6 + 6 * 368]) + bytes(6 * (XS - 368))
    blk += b''.join(struct.pack('<3h', *V[i]) for i in xslots) + bytes(c[F6A:Q0]) + XF6
    # v7（Kuoyi：稍遠的側面看得到紅面另一半）：紅面左右兩半各自排序。每半的平面 = 背脊中線（x 0, up 18）到那半外緣（x ±8, up 13）：
    # 眼睛在平面上方 → 那半整架畫完才畫（看得到）；下方 → 先畫，讓前面的背脊/機身蓋住。
    # N_L：成立先 N_R 再左半，否則左半再 N_R；N_R：成立先整架（Q0）再右半，否則右半再整架。
    # 紅面位移由 x86 設：抬起時才指向紅面，否則 0（= 節點後面的 00 00）
    W0 = lay['wnode']; assert len(blk) == W0
    nl = tail + W0; nr = nl + 20
    blk += struct.pack('<BB6h', 0x06, 0, -10240, 0, 16384, -18, 0, 0) + struct.pack('<hh', nr - (nl + 16), 0) + b'\x00\x00'
    blk += struct.pack('<BB6h', 0x06, 0, 10240, 0, 16384, -18, 0, 0) + struct.pack('<hh', Q0 - (nr + 16), 0) + b'\x00\x00'
    assert len(blk) == lay['wallL']
    blk += b''.join(WALL['L']) + b'\x00\x00'
    assert len(blk) == lay['wallR']
    blk += b''.join(WALL['R']) + b'\x00\x00'
    blk += node6(tail + lay['node'], 16384, -int(FX), tail + lay['sub1'], tail + lay['pr']) + b'\x00\x00'
    blk += node6(tail + lay['sub1'], -16384, int(FX), tail + lay['hij'], tail + lay['pl']) + b'\x00\x00'
    blk += b'\x48\x00' + struct.pack('<h', HI - (tail + lay['hij'] + 4))
    blk += PB[1] + PB[-1]
    assert len(blk) == lay['dv']
    blk += bytes(10) + bytes(32 * 8) + te
    assert len(blk) == total, (len(blk), total)
    # 跳板：主機面開頭 → RB
    for sd in 'RL':
        h = HOST[sd]; c[h:h + 3] = b'\x38' + struct.pack('<h', tail + lay['rb' + sd] - (h + 3))
    c[BUF:BUF + 3] = b'\x38' + struct.pack('<h', tail + lay['x82'] - (BUF + 3))
    for o in BEACON:                                 # 背脊上原廠的小紅燈：抬翼後孤零零浮在紅面前面（Kuoyi），不畫
        c[o:o + 3] = b'\x38' + struct.pack('<h', face(c, o)['end'] - (o + 3))
    for o, (cp, ln) in host_copy.items():
        if o in RELO: c[o:o + 3] = b'\x38' + struct.pack('<h', tail + cp - (o + 3))
    # 標頭 48 → 新區塊（F0）
    struct.pack_into('<h', c, HDR48 + 2, tail - (HDR48 + 4))
    pushes = [i for i in range(len(blk) - 5) if blk[i] == 0x68 and rd(blk, i + 1, '<I')[0] in (CB + tail + lay['nb2'], CB + thunk + total)]
    assert len(pushes) == 2, pushes
    d[code['ro']:code['ro'] + code['vs']] = c
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk), extra_relocs=[p + 1 for p in pushes])
    _, _, s2 = pe_sections(out); c2 = next(x for x in s2 if x['name'] == 'CODE')
    assert c2['va'] + max(c2['vs'], c2['rs']) <= min(x['va'] for x in s2 if x['va'] > c2['va']), 'CODE overlaps the next section VA: grow_vas more'
    if os.environ.get('STORES', '1') != '0':      # F8_8 起：AIM-9 / 油箱 / 炸彈 / 火箭巢（f8_stores.py）
        import f8_stores
        out = f8_stores.add(out, pose=tail + lay['pose'], nr=tail + W0 + 20, q0=Q0)
    open(dst, 'wb').write(out)
    print(dst, len(out), 'block', len(blk), 'words', NW, 'bytes', NB, 'W', len(W), 'dup', len(dup), 'toggles', NT, 'panel', len(panel[1]), len(panel[-1]), 'fold', FOLD)


if __name__ == '__main__':
    main()

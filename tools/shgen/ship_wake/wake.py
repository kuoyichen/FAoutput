#!/usr/bin/env python3
"""船尾跡（ship's wake）：船速越快尾跡越長。只改 SH（不改 FA.EXE）。

做法（Kuoyi 2026-12-08 選「分段尾跡＋泡沫動畫」）：
  * 尾跡 = 貼在水線（船身最低點）上的平面，在每個 LOD 開頭先畫（船身之後蓋上去）。
  * 8 段：中間白色＋淺藍綠泡沫帶（越往後越寬、越稀疏），兩側 19.5° 的 V 字浪。
  * F0 x86：讀「正在畫的這艘船」的速度 dword [obj+0x34]（呎/秒×256），
    長度 L = LMAX × 速度/30 節（上限 LMAX）。畫 m 段完整的段 + 1 段「尾端段」，
    尾端段的最後一排頂點由 x86 依 L 即時寫入（平滑伸長），貼圖從濃淡出到透明。
    每次畫之前先寫好（共用 SH 位元組規則），所以同型多艘船各自正確。
  * 船尾第一段的泡沫用 op 40 做 3 格動畫（每格停 2 幀）。
  * 貼圖放在共用的 _WAKE.PIC（256×256），之後別的船也用同一張。
  * 加大 CODE+4 包圍球半徑與 op 78 範圍盒，讓尾跡在船身出畫面時不會一起消失 / 被錯誤裁切。
  * 原檔沒有 .idata 時加一個只匯入 do_start_interp 的 .idata（rotor_stop.build_pe）。
用法：python3 wake.py SH/ARLE.SH PIC/_ARLE.PIC 輸出資料夾 [版本號]
"""
import math, os, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections
from rotor_stop import build_pe, idata_one, asm, SIG
from f14_nose import face_bytes

# ---- 船的設定（頂點單位）-------------------------------------------------------------------------
SHIPS = {
    'ARLE': dict(zw=-41, stern=-208, tex='_arle.PIC',
                 hi_e2=0x4A, hi_start=0x5A,            # 主 LOD：0x4A 的 E2 換成跳到包裝
                 lod_refs=[(0x34, 'C8'), (0x3C, 'C8'), (0x44, 'A6')]),
}
KT_MAX = 30
VMAX256 = round(KT_MAX * 1.68781 * 256)     # 30 節的速度（呎/秒×256）
VMIN256 = 2 * 256                            # 低於 2 呎/秒（約 1.2 節）不畫
NSEG = 8
SEG = 132                                    # 一段長（單位）：8 段 = 1056 = 船長 2.5 倍（4 呎/單位）
LMAX = NSEG * SEG
TAIL_MIN = SEG // 4                          # 尾端段最短（避免太細的面）
TAIL_OFF = SEG                               # 尾端段長 1～2 段：長長地收成尖端（Kuoyi 喜歡的樣子）
FLAGS = 0x14C                                # 有法向量、u8 UV、色號 0 → 貼圖 0xFF 透明（AEGIS/A47 同款）
FFH = 0xFF


def hw(s): return 26 + s // 10                       # 中間泡沫帶半寬
def ai(s): return 21 + ((s * 363) >> 10)             # V 字浪內緣（tan 19.5° ≈ 363/1024）
def ao(s): return ai(s) + 11 + ((s * 31) >> 10)      # V 字浪外緣


def row(s, y0, tail=False):
    y = y0 - s; h = hw(s) >> 3 if tail else hw(s)           # 尾端排：中間帶收窄到 1/8（尖端），尾巴變尖
    return [(-h, y), (h, y), (-ai(s), y), (-ao(s), y), (ai(s), y), (ao(s), y)]


# ---- 貼圖 ---------------------------------------------------------------------------------------
FOAM = [175, 175, 144, 128, 129, 130]       # 白 … 淺藍（固定色，不隨戰區變）
TURQ = [131, 132, 133, 134]                  # 含氣泡的藍綠色海水
LEVEL_D = [0.62, 0.46, 0.34, 0.22]
LEVEL_T = [0.85, 0.6, 0.4, 0.2]
TW, TH, AW = 48, 64, 16


def feather(t, r, soft):
    h, w = t.shape
    u = np.abs(np.linspace(-1, 1, w))[None, :]
    wav = np.interp(np.arange(h), np.linspace(0, h, 5), r.random(5))[:, None]
    wav2 = np.interp(np.arange(h), np.linspace(0, h, 17), r.random(17))[:, None]
    edge = 1 - soft * (0.55 + 0.3 * wav + 0.25 * wav2)
    p = np.clip((1 - u) / (1 - edge), 0, 1) ** 1.6
    t = t.copy(); t[~(r.random((h, w)) < p)] = FFH
    return t


def foam_tile(density, turq, w, h, seed, soft, streak=True):
    r = np.random.default_rng(seed)
    t = np.full((h, w), FFH, np.uint8)
    base = np.kron(r.random((h // 4 + 1, w // 2 + 1)), np.ones((4, 2)))[:h, :w]
    fine = r.random((h, w))
    val = 0.55 * base + 0.45 * fine
    if streak:
        cols = r.random(w)
        val = val * (0.6 + 0.6 * np.convolve(cols, np.ones(3) / 3, 'same'))[None, :]
    density = np.broadcast_to(np.asarray(density, float).reshape(-1, 1), (h, 1))
    turq = np.broadcast_to(np.asarray(turq, float).reshape(-1, 1), (h, 1))
    on = val < density
    t[on] = np.array(FOAM)[(fine[on] * len(FOAM)).astype(int).clip(0, len(FOAM) - 1)]
    fine2 = r.random((h, w)); blob = np.kron(r.random((h // 8 + 1, w // 4 + 1)), np.ones((8, 4)))[:h, :w]
    tq = (~on) & ((0.5 * fine2 + 0.5 * blob) < turq)
    t[tq] = np.array(TURQ)[(fine2[tq] * 97).astype(int) % len(TURQ)]
    return feather(t, r, soft)


def tail(t, seed):
    """尾端淡出：結尾線沿 u 不規則、兩邊先收（中間拖得較長），再以成團的雜點慢慢融入海裡。"""
    r = np.random.default_rng(seed); h, w = t.shape
    u = np.abs(np.linspace(-1, 1, w))
    wav = np.interp(np.arange(w), np.linspace(0, w - 1, 6), r.random(6))
    wav2 = np.interp(np.arange(w), np.linspace(0, w - 1, 15), r.random(15))
    end = 1.04 - 0.25 * u ** 2 - 0.12 * wav - 0.06 * wav2          # 每一欄淡完的位置（0..1 沿尾跡）
    v = np.linspace(0, 1, h)[:, None]
    clump = np.kron(r.random((h // 4 + 1, w // 4 + 1)), np.ones((4, 4)))[:h, :w]
    k = np.clip((end[None, :] - v) / 0.45, 0, 1)
    keep = (0.6 * r.random((h, w)) + 0.4 * clump) < k
    t = t.copy(); t[~keep] = FFH
    return t


def dens(s):
    """沿尾跡連續變化的泡沫 / 藍綠濃度（s = 距船尾單位），段與段交界不會跳一階。"""
    f = min(1.0, s / LMAX)
    return 0.66 - 0.44 * f ** 0.8, 0.88 - 0.68 * f ** 0.8


def make_atlas():
    """回傳 (256×256 貼圖, UV 表)。中間帶：每段一張（48×64），v 方向濃度從段頭漸變到段尾；
    ('c', i, fr) 完整段 i、('ct', m, fr) 尾端段（從第 m 排的濃度開始，再不規則淡出）；第 0 段 3 格動畫。
    兩側 V 字浪：('a', 0, 0) 完整段、('at', 0, 0) 尾端段（16×64，放在右邊 240..255 欄）。"""
    A = np.full((256, 256), FFH, np.uint8); U = {}
    tiles = []
    v = np.linspace(0, 1, TH)
    for i in range(NSEG - 1):
        d0, t0 = dens(i * SEG); d1, t1 = dens((i + 1) * SEG)
        for fr in (range(3) if i == 0 else [0]):
            tiles.append((('c', i, fr), foam_tile(d0 + (d1 - d0) * v, t0 + (t1 - t0) * v, TW, TH, 100 + 10 * i + fr, 0.42)))
    for m in range(NSEG):
        d0, t0 = dens(m * SEG)
        for fr in (range(3) if m == 0 else [0]):
            t = foam_tile(d0 * (1 - 0.2 * v), t0 * (1 - 0.2 * v), TW, TH, 200 + 10 * m + fr, 0.42)
            tiles.append((('ct', m, fr), tail(t, 300 + 10 * m + fr)))
    assert len(tiles) <= 20
    for k, (key, t) in enumerate(tiles):
        u0, v0 = (k % 5) * TW, (k // 5) * TH
        A[v0:v0 + TH, u0:u0 + TW] = t; U[key] = (u0, v0, u0 + TW - 1, v0 + TH - 1)
    for k, kind in enumerate(('a', 'at')):
        t = foam_tile(0.42, 0.18, AW, TH, 400 + k, 0.85, streak=False)
        if kind == 'at': t = tail(t, 500)
        u0, v0 = 240, k * TH
        A[v0:v0 + TH, u0:u0 + AW] = t; U[(kind, 0, 0)] = (u0, v0, u0 + AW - 1, v0 + TH - 1)
    return A, U


def write_pic(template, A):
    """照原本 256×256 PIC 的檔頭與列表，換掉像素（檔案由下往上存）。"""
    d = bytearray(open(template, 'rb').read())
    fmt, w, h, po = struct.unpack_from('<HIII', d, 0)
    assert (fmt, w, h) == (0, 256, 256)
    d[po:po + 65536] = A[::-1].tobytes()
    return bytes(d)


# ---- 位元組碼 -------------------------------------------------------------------------------------
LEVEL = [0, 1, 1, 2, 2, 3, 3, 3]
ANIM = [0, 0, 1, 1, 2, 2]                    # op 40：6 格 = 3 張圖各停 2 幀


def quad_uv(rect, flip=False):
    u0, v0, u1, v1 = rect
    return [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]


def oriented(P, idx, uv):
    """讓面朝上（從上面看得到）：FA 在 (x,y,z) 下 ΣP×P 朝內 → 朝上的面 ΣP×P 的 z 要 < 0。"""
    n = 0
    for k in range(len(P)):
        p, q = P[k], P[(k + 1) % len(P)]
        n += p[0] * q[1] - p[1] * q[0]
    if n > 0: return P[::-1], idx[::-1], uv[::-1]
    return P, idx, uv


def seg_faces(V, ra, rb, lv, kind, U, frame=0):
    """ra/rb = 前後兩排的頂點起始索引；回傳 (中間面 bytes 依動畫格, 左右浪 bytes)"""
    def face(ids, rect):
        P = [V[i] for i in ids]; uv = quad_uv(rect)
        P, ids, uv = oriented(P, ids, uv)
        return face_bytes(FLAGS, 0, ids, P, uv)
    ck = 'c' if kind == 'full' else 'ct'; ak = 'a' if kind == 'full' else 'at'
    centre = lambda fr: face([ra + 0, ra + 1, rb + 1, rb + 0], U[(ck, lv, fr)])
    arms = face([ra + 3, ra + 2, rb + 2, rb + 3], U[(ak, 0, 0)]) + face([ra + 4, ra + 5, rb + 5, rb + 4], U[(ak, 0, 0)])
    return centre, arms


def anim_block(at, variants):
    """40 00 N rel×N；每個分支 = 面 + 48 00 rel → 結尾。回傳 bytes。"""
    n = len(ANIM)
    head = 4 + 2 * n
    bodies, offs = [], []
    p = at + head
    for k in range(3):
        offs.append(p); bodies.append(variants[k]); p += len(variants[k]) + 4
    end = p
    b = bytearray(b'\x40\x00' + struct.pack('<H', n))
    for j, fr in enumerate(ANIM):
        rel_at = at + 4 + 2 * j
        b += struct.pack('<h', offs[fr] - rel_at)
    for k in range(3):
        b += variants[k]
        here = at + len(b)
        b += b'\x48\x00' + struct.pack('<h', end - (here + 4))
    assert at + len(b) == end
    return bytes(b)


def update_src(rel, y0):
    return f"""
        call here
    here:
        pop ebx
        lea edx, [ebx + {rel('NONE')}]
        movzx ecx, word ptr [0x580bec]
        cmp cx, word ptr [0x553838]
        jae store
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz store
        mov eax, dword ptr [esi + 0x34]
        test eax, eax
        jns pos
        neg eax
    pos:
        cmp eax, {VMIN256}
        jl store
        cmp eax, {VMAX256}
        jle capd
        mov eax, {VMAX256}
    capd:
        imul eax, eax, {LMAX}
        xor edx, edx
        mov ecx, {VMAX256}
        div ecx
        mov edi, eax
        sub eax, {TAIL_OFF}
        jns m0
        xor eax, eax
    m0:
        xor edx, edx
        mov ecx, {SEG}
        div ecx
        cmp eax, {NSEG - 2}
        jbe m1
        mov eax, {NSEG - 2}
    m1:
        imul ecx, eax, {SEG}
        mov edx, edi
        sub edx, ecx
        cmp edx, {TAIL_MIN}
        jge m2
        lea edi, [ecx + {TAIL_MIN}]
    m2:
        movzx edx, word ptr [ebx + eax*2 + {rel('ETBL')}]
        add edx, ebx
        lea esi, [ebx + {rel('TAILV')}]
        mov eax, {y0}
        sub eax, edi
        mov word ptr [esi + 2], ax
        mov word ptr [esi + 8], ax
        mov word ptr [esi + 14], ax
        mov word ptr [esi + 20], ax
        mov word ptr [esi + 26], ax
        mov word ptr [esi + 32], ax
        mov eax, edi
        xor ebp, ebp
        push edx
        mov ecx, 10
        xor edx, edx
        div ecx
        pop edx
        add eax, 26
        sar eax, 3
        mov word ptr [esi + 6], ax
        neg eax
        mov word ptr [esi + 0], ax
        mov eax, edi
        imul eax, eax, 363
        sar eax, 10
        add eax, 21
        mov word ptr [esi + 24], ax
        mov ecx, eax
        neg ecx
        mov word ptr [esi + 12], cx
        mov ecx, edi
        imul ecx, ecx, 31
        sar ecx, 10
        lea eax, [eax + ecx + 11]
        mov word ptr [esi + 30], ax
        neg eax
        mov word ptr [esi + 18], ax
    store:
        mov dword ptr [ebx + {rel('EVAR')}], edx
        ret
    """


def build(src, ship, U):
    S = SHIPS[ship]
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    assert [s['name'] for s in secs] == ['CODE', '.reloc', '$$DOSX'], [s['name'] for s in secs]
    assert struct.unpack_from('<II', d, pe + 24 + 96 + 40)[1] == 0, '原檔已有重定位'
    code = secs[0]
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    sig = bytes(c).rfind(SIG); assert sig + 9 == len(c)
    dosx = d[secs[2]['ro']:secs[2]['ro'] + secs[2]['vs']]
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    VA = lambda off: 0x1000 + off
    y0 = S['stern'] + 4; zw = S['zw']

    # 頂點：0..47 = 第 0..7 排，48..53 = 尾端排（x86 改）
    V = []
    for r in range(NSEG):
        V += [(x, y, zw) for x, y in row(r * SEG, y0)]
    V += [(x, y, zw) for x, y in row(SEG, y0)]      # 尾端排的初值（之後由 x86 覆寫）
    TAILR = NSEG * 6

    # 版面：UPD | EVAR(4) | ETBL(2*NSEG) | WAKE: E2, 82, F0 | ENTRY 0..7 | NONE | FULL_i | TAIL_m | 包裝 ×(1+LOD) | SIG
    fake = {'NONE': 0x100, 'ETBL': 0x100, 'TAILV': 0x100, 'EVAR': 0x100}
    ulen = len(asm(update_src(lambda k: fake[k], y0), VA(sig))) + 16
    UPD = sig
    EVAR = UPD + ulen + ((-ulen) % 4)
    ETBL = EVAR + 4
    WAKE = ETBL + 2 * NSEG
    E2 = lambda name: b'\xE2\x00' + name.encode().ljust(14, b'\0')
    # 順序：E2 → F0（先依這艘船寫好尾端排）→ 入口 m：12 呼叫 LOAD（82 載入）+ 各段 → 00
    # （82 若在 F0 前面，載入的會是上一艘船寫的尾端排：v3 另一艘船尾端是直的）
    p = WAKE + 16
    F0 = p; F0LEN = 2 + 2 + 5 + 2 + 6 + 5 + 1; p += F0LEN
    ENTRY = []
    for m in range(NSEG):
        ENTRY.append(p); p += 4 * (m + 2) + 2
    NONE = p; p += 2
    V82 = p; p += 6 + 6 * len(V) + 2
    TAILV = V82 + 6 + 6 * TAILR
    # 面
    blocks = bytearray(); FULL = []; TAIL = []
    def add_seg(ra, rb, lv, kind, first, Vg=V):
        nonlocal p
        at = p
        centre, arms = seg_faces(Vg, ra, rb, lv, kind, U)
        b = (anim_block(at, [centre(f) for f in range(3)]) if first else centre(0)) + arms + b'\x1E'
        p += len(b); return at, b
    for i in range(NSEG - 1):
        at, b = add_seg(6 * i, 6 * (i + 1), i, 'full', i == 0); FULL.append(at); blocks += b
    for m in range(NSEG):
        Vg = V[:TAILR] + [(x, y, zw) for x, y in row(min(m + 1, NSEG) * SEG + (SEG // 2 if m < NSEG - 1 else 0), y0, True)]   # 繞向照實際尾端位置（在第 m 排後面）
        at, b = add_seg(6 * m, TAILR, m, 'tail', m == 0, Vg); TAIL.append(at); blocks += b
    # 包裝：12 呼叫 WAKE；E2 原貼圖；48 → 原目標
    wraps = []
    targets = [('hi', S['hi_start'])]
    for at_, op in S['lod_refs']:
        t = at_ + 8 + h16(at_ + 6) if op == 'C8' else at_ + 6 + h16(at_ + 2)
        targets.append((at_, t))
    WR = {}
    wbytes = bytearray()
    for key, t in targets:
        at = p
        b = b'\x12\x00' + struct.pack('<h', WAKE - (at + 4)) + E2(S['tex']) + b'\x48\x00' + struct.pack('<h', t - (at + 4 + 16 + 4))
        WR[key] = at; wbytes += b; p += len(b)
    end = p
    thunk = end + 9 + ((-(end + 9)) % 16)
    idfn, iat_off = idata_one()
    idata_va = (VA(thunk + 6) + 0xFFF) // 0x1000 * 0x1000

    here = UPD + 5
    vals = {'NONE': NONE - here, 'ETBL': ETBL - here, 'TAILV': TAILV - here, 'EVAR': EVAR - here}
    upd = asm(update_src(lambda k: vals[k], y0), VA(UPD))
    assert len(upd) <= ulen
    upd += b'\x90' * (EVAR - UPD - len(upd))
    etbl = b''.join(struct.pack('<H', ENTRY[m] - here) for m in range(NSEG))

    relocs = []
    wk = bytearray(E2('_wake.PIC'))
    f0 = bytearray(b'\xF0\x00\x9C\x60\xE8') + struct.pack('<i', UPD - (F0 + 9)) + b'\x61\x9D'
    f0 += b'\xFF\x35'; relocs.append(VA(F0 + len(f0))); f0 += struct.pack('<I', VA(EVAR))
    f0 += b'\x68'; relocs.append(VA(F0 + len(f0))); f0 += struct.pack('<I', VA(thunk))
    f0 += b'\xC3'
    assert len(f0) == F0LEN
    wk += f0
    for m in range(NSEG):
        at = ENTRY[m]; b = bytearray(b'\x12\x00' + struct.pack('<h', V82 - (at + 4)))
        for i in range(m): b += b'\x12\x00' + struct.pack('<h', FULL[i] - (at + len(b) + 4))
        b += b'\x12\x00' + struct.pack('<h', TAIL[m] - (at + len(b) + 4)) + b'\x00\x00'
        assert len(b) == 4 * (m + 2) + 2
        wk += b
    wk += b'\x00\x00'
    assert WAKE + len(wk) == V82
    wk += struct.pack('<HHH', 0x82, len(V), 0) + b''.join(struct.pack('<hhh', *v) for v in V) + b'\x00\x00'
    assert WAKE + len(wk) == FULL[0], (hex(WAKE + len(wk)), hex(FULL[0]))
    new_tail = upd + bytes(4) + etbl + wk + blocks + wbytes
    assert UPD + len(new_tail) == end

    # 接上：主 LOD 的 E2 改成 48 → 包裝；C8/A6 改指包裝
    hi = S['hi_e2']; assert c[hi] == 0xE2
    c[hi:hi + 16] = b'\x48\x00' + struct.pack('<h', WR['hi'] - (hi + 4)) + b'\x1E' * 12
    for at_, op in S['lod_refs']:
        f = at_ + 6 if op == 'C8' else at_ + 2
        base = at_ + 8 if op == 'C8' else at_ + 6
        struct.pack_into('<h', c, f, WR[at_] - base)
    # 包圍球半徑與 78 範圍盒
    far = max(math.hypot(ao(LMAX) , y0 - LMAX), 260)
    R = int(far * 1.15)
    struct.pack_into('<H', c, 4, max(R, struct.unpack_from('<H', c, 4)[0]))
    for q in range(0x14, 0x5A):
        if c[q] == 0x78 and c[q + 1] == 0:
            hx, hu, hf = struct.unpack_from('<hhh', c, q + 4)
            struct.pack_into('<hhh', c, q + 4, max(hx, R), max(hu, R), max(hf, R)); break

    new = bytes(c[:sig]) + new_tail + SIG
    new += bytes(thunk - len(new)) + b'\xff\x25' + struct.pack('<I', idata_va + iat_off)
    relocs.append(VA(thunk + 2))
    out = build_pe(d, new, idfn, relocs, dosx)
    info = dict(UPD=UPD, EVAR=EVAR, ETBL=ETBL, WAKE=WAKE, V82=V82, TAILV=TAILV, F0=F0, ENTRY=ENTRY, NONE=NONE,
                FULL=FULL, TAIL=TAIL, WR=WR, thunk=thunk, R=R, size=len(out), y0=y0)
    return out, info


if __name__ == '__main__':
    src, pic, outdir = sys.argv[1], sys.argv[2], sys.argv[3]
    ver = sys.argv[4] if len(sys.argv) > 4 else '1'
    ship = os.path.basename(src).split('.')[0].upper()
    A, U = make_atlas()
    out, info = build(src, ship, U)
    assert len(out) < 65536
    os.makedirs(outdir, exist_ok=True)
    picb = write_pic(pic, A)
    for nm, data in ((f'{ship}_{ver}.SH', out), (f'{ship}.SH', out), (f'_WAKE_{ver}.PIC', picb), ('_WAKE.PIC', picb)):
        open(os.path.join(outdir, nm), 'wb').write(data)
    print({k: (hex(v) if isinstance(v, int) else v) for k, v in info.items()})

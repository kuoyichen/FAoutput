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
import math, os, re, struct, sys
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections, main_lod, insert_blocks
import sh_scale
from sh_scale import MD
from f18g_growler import grow_vas
from rotor_stop import build_pe, idata_one, asm, SIG
from f14_nose import face_bytes

# ---- 參數（configure() 依船的大小設定；預設 = ARLE）---------------------------------------------------
KT_MAX = 30
VMAX256 = round(KT_MAX * 1.68781 * 256)     # 30 節的速度（呎/秒×256）
VMIN256 = 2 * 256                            # 低於 2 呎/秒（約 1.2 節）不畫
NSEG = 12                                    # 彎曲版：12 排，每排 = DT 秒前船尾的位置
NSLOT, NSAMP = 24, 14
NARM = NSEG // 3                             # V 字浪只到第 NARM 排（全長 1/3）                        # 每種船最多同時記 24 艘；每艘記 14 個樣本（每 DT 一個）
SEG = 132                                    # 一段長（單位）：8 段 = 船長 2.5 倍
LMAX = NSEG * SEG
TAIL_MIN = SEG // 4                          # 尾端段最短（避免太細的面）
TAIL_OFF = SEG                               # 尾端段長 1～2 段：長長地收成尖端（Kuoyi 要的樣子）
HW0, AI0 = 26, 21                            # 船尾處：中間泡沫帶半寬、V 字浪內緣


SUB = False       # --sub（潛艇）：wake_trail.c 加 -DSUBSTATE，中間帶 WDIV 40（細）
WDIV = 10
SIZE_BOX = False   # 2026-12-08: 放大 CODE+8..C 不是當機原因（Kuoyi：ARLE_5 甲板上近看正常），預設不改，免得近看精度變差


def configure(seg, hw0):
    global SEG, LMAX, TAIL_MIN, TAIL_OFF, HW0, AI0
    SEG = seg; LMAX = NSEG * SEG; TAIL_MIN = SEG // 4; TAIL_OFF = SEG; HW0 = hw0; AI0 = hw0 - 5


FLAGS = 0x14C                                # 有法向量、u8 UV、色號 0 → 貼圖 0xFF 透明（AEGIS/A47 同款）
FFH = 0xFF


def hw(s): return HW0 + s // WDIV                       # 中間泡沫帶半寬
def ai(s): return AI0 + ((s * 363) >> 10)             # V 字浪內緣（tan 19.5° ≈ 363/1024）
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
    for m in [NSEG - 1]:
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
    """ra/rb = 前後兩排的頂點起始索引；回傳 (中間面 bytes 依動畫格, 左右浪 bytes)。
    V 字浪只畫前 NARM 段（Kuoyi 2026-12-09：細浪太長會閃，1/3 長即可），最後一段用淡出貼圖。"""
    def face(ids, rect):
        P = [V[i] for i in ids]; uv = quad_uv(rect)
        P, ids, uv = oriented(P, ids, uv)
        return face_bytes(FLAGS, 0, ids, P, uv)
    ck = 'c' if kind == 'full' else 'ct'
    ak = 'a' if kind == 'full' and lv < NARM - 1 else 'at'
    centre = lambda fr: face([ra + 0, ra + 1, rb + 1, rb + 0], U[(ck, lv, fr)])
    arms = face([ra + 3, ra + 2, rb + 2, rb + 3], U[(ak, 0, 0)]) + face([ra + 4, ra + 5, rb + 5, rb + 4], U[(ak, 0, 0)])
    if kind != 'full' or lv >= NARM: arms = b''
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
        add eax, {HW0}
        sar eax, 3
        mov word ptr [esi + 6], ax
        neg eax
        mov word ptr [esi + 0], ax
        mov eax, edi
        imul eax, eax, 363
        sar eax, 10
        add eax, {AI0}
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


def stub_src(rel, cfn_va, smk_va=None):
    """F0 呼叫的 x86：[ship_smoke(smk)]；wake_trail(vb, slots) → 入口 m（-1 = 不畫）→ EVAR"""
    sm = '' if smk_va is None else f"""
        lea eax, [ebx + {rel('SMK')}]
        push eax
        call {smk_va}
        add esp, 4"""
    return f"""
        call here
    here:
        pop ebx{sm}
        lea eax, [ebx + {rel('SLOTS')}]
        push eax
        lea eax, [ebx + {rel('VB')}]
        push eax
        call {cfn_va}
        add esp, 8
        lea edx, [ebx + {rel('NONE')}]
        test eax, eax
        js store
        movzx edx, word ptr [ebx + eax*2 + {rel('ETBL')}]
        add edx, ebx
    store:
        mov dword ptr [ebx + {rel('EVAR')}], edx
        ret
    """


def compile_trail(D, want=('wake_trail',)):
    """wake_trail.c → (各函式在 bin 裡的偏移..., 機器碼)。不能有重定位或外部呼叫。"""
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, 'w.o'); b = os.path.join(td, 'w.bin')
        subprocess.run(['gcc', '-m32', '-O2', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector',
                        '-fno-asynchronous-unwind-tables', '-mno-sse', '-fno-jump-tables', '-fno-builtin', '-c',
                        os.path.join(HERE, 'wake_trail.c'), '-o', o] + [f'-D{k}={v}' for k, v in D.items()], check=True)
        rel = subprocess.run(['objdump', '-r', o], capture_output=True, text=True).stdout
        assert 'R_386' not in rel, rel
        sym = subprocess.run(['nm', o], capture_output=True, text=True).stdout
        offs = [int(next(l.split()[0] for l in sym.splitlines() if l.endswith(' ' + w)), 16) for w in want]
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
        data = open(b, 'rb').read()
    return (*offs, data)


def ship_geometry(c):
    """主 LOD 的頂點：水線 = 最低點，船尾 = 最小 fwd，船長，船尾水線處的半寬。"""
    P = []
    for o, n, t, e in main_lod(c):
        if t == -1: break
        P += [struct.unpack_from('<hhh', c, o + 6 + 6 * k) for k in range(n)]
    P = np.array(P)
    zw = int(P[:, 2].min()); ymin, ymax = int(P[:, 1].min()), int(P[:, 1].max())
    length = ymax - ymin
    low = P[(P[:, 2] <= zw + 3) & (P[:, 1] <= ymin + max(8, length // 20))]
    shw = int(np.abs(low[:, 0]).max()) if len(low) else int(np.abs(P[:, 0]).max() * 0.8)
    return dict(zw=zw, stern=ymin, bow=ymax, length=length, shw=shw,
                halfw=int(np.abs(P[:, 0]).max()), maxf=int(np.abs(P[:, 1]).max()))


def find_hooks(c, sig):
    """LOD 入口：header 的 C8/A6（rel16）、E2+82 型主 LOD（ARLE/TICON）或 F0 push 型（WASP 容器）。"""
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    ops, _, _ = sh_scale.walk(bytes(c))
    H = dict(rel=[], e2=None, push=[], thunk=None, box=None)
    for p in sorted(q for q in ops if q < 0x80):
        op = ops[p]
        if op == 'C8': H['rel'].append((p + 6, p + 8))
        elif op == 'A6': H['rel'].append((p + 2, p + 6))
        elif op == '78': H['box'] = p
        elif op == 'E2' and c[p + 16] == 0x82: H['e2'] = p
        elif op == 'F0':
            # FA 自己的 LOD 選擇 F0：`push 位址; push do_start_interp; ret` 成對出現（反組譯會被中間的位元組碼打亂，所以直接找位元組）
            blk = bytes(c[p:p + 0x40])
            for k in range(len(blk) - 10):
                if blk[k] == 0x68 and blk[k + 5] == 0x68 and blk[k + 10:k + 11] == b'\xC3':
                    v, th = struct.unpack_from('<II', blk, k + 1)[0], struct.unpack_from('<I', blk, k + 6)[0]
                    off, toff = v - 0x1000, th - 0x1000
                    if not (sig <= toff < len(c) and 0 < off < sig): continue
                    H['thunk'] = toff
                    if c[off] == 0x48 and c[off + 1] == 0: H['rel'].append((off + 2, off + 4))
                    else: H['push'].append((p + k + 1, off))
    return H


# 煙囪冒煙（Kuoyi 2026-12-09）：smoke = dict(fx, fu, ff)（煙囪口，SH 單位：x 右、上、前），其餘用 SMOKE_DEF
# FA 世界單位 ≈ 0.1 m（Essex 266 m = 2572 單位；SH 單位 × 2^(shift-8) = 世界單位）。半徑/上升速度都是世界單位。
# SINT 0.31 秒一個、活 5 秒（每艘約 16 格效果表）；上升 44/秒 = FA 預設；30 節 ≈ 150/秒 → 煙約 16° 平。
# ESSEX_8（Kuoyi：煙至少要一個船身長；切換鏡頭時不要從根部長 → 剛看到船時沿航向一次補滿整條；30 節 150/秒 × 20 秒 = 3000 單位 > Essex 2572）：活 20 秒、半徑 30→120，每艘約 64 格（FA_FX2 有 1000 格）。
# SFREE 0（ESSEX_7，Kuoyi：艦砲大量開火後沒煙）：表滿時照放，FA 的 0x443C60 會回收最舊的效果。
# ESSEX_9（Kuoyi：30 節時煙應接近水平）：上升 44 → 4 單位/秒、壽命 20 → 56 秒隨船速（0..30 節）線性變化；每 0.625 秒一團（每艘最多 ~90 格）。
SMOKE_DEF = dict(SINT=160, SLIFE=20 * 256, SLIFE1=56 * 256, SR0=30, SR1=150, STYPE=8, SRISE=44, SRISE_MIN=4, SVREF=VMAX256,
                 SFREE=0, SEYE_W=60000, NSS=8)


def parse_smoke(s):
    """'x,up,fwd[,KEY=val...]'（煙囪口 SH 單位）→ dict"""
    parts = s.split(',')
    sm = dict(zip(('fx', 'fu', 'ff'), map(float, parts[:3])))
    sm.update({kv.split('=')[0]: int(kv.split('=')[1]) for kv in parts[3:]})
    return sm


def build(src, U, smoke=None):
    if smoke is None and os.environ.get('WAKE_SMOKE'):   # 測試工具（trail_test 等）用：WAKE_SMOKE=x,up,fwd
        smoke = parse_smoke(os.environ['WAKE_SMOKE'])
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    names = [s['name'] for s in secs]
    code = secs[0]
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    sig = bytes(c).rfind(SIG)
    h16 = lambda p: struct.unpack_from('<h', c, p)[0]
    VA = lambda off: 0x1000 + off
    tex = re.search(rb'\xe2\x00(_[A-Za-z0-9_]{1,10}\.PIC)\x00', bytes(c), re.I).group(1).decode()
    G = ship_geometry(c)
    configure(round(2.5 * G['length'] / NSEG), G['shw'] + 2)
    y0 = G['stern'] + 4; zw = G['zw']
    H = find_hooks(c, sig)
    wasp = names == ['CODE', '.idata', '.reloc', '$$DOSX']
    if wasp: assert H['thunk'] is not None and H['push'], H
    else:
        assert names == ['CODE', '.reloc', '$$DOSX'] and sig + 9 == len(c), names
        assert struct.unpack_from('<II', d, pe + 24 + 96 + 40)[1] == 0, '原檔已有重定位'
        assert H['e2'] is not None
    targets = []                                        # (key, 原本的目標)
    if H['e2'] is not None: targets.append(('e2', H['e2'] + 16))
    for f, base in H['rel']: targets.append((('rel', f), base + h16(f)))
    for imm, off in H['push']: targets.append((('push', imm), off))

    # 頂點：0..47 = 第 0..7 排，48..53 = 尾端排（x86 改）
    V = []
    for r in range(NSEG):
        V += [(x, y, zw) for x, y in row(r * SEG, y0)]
    V += [(x, y, zw) for x, y in row(NSEG * SEG, y0, True)]
    TAILR = NSEG * 6

    # 插入點：沒有 .idata 的（ARLE/TICON）插在簽章；WASP 容器插在 F2 表前面（F2 的 rel16 是無號數，
    # 包裝離 header 的 C8/A6 才在 32 KB 內：ESSEX 的簽章在 0x810E，超出範圍）
    f2t = 0x12 + struct.unpack_from('<H', c, 0x10)[0]
    at0 = f2t if wasp else sig
    assert (not wasp) or f2t < sig
    # 版面（全部插在 at0 起）：包裝 | UPD | EVAR | ETBL | WAKE: E2, F0 | 入口 | NONE | LOAD(82) | 各段
    E2 = lambda name: b'\xE2\x00' + name.encode().ljust(14, b'\0')
    WLEN = 4 + 16 + 4
    p = at0
    WR = {}
    for key, t in targets: WR[key] = p; p += WLEN
    shift = struct.unpack_from('<H', c, 6)[0]
    unit_ft = 2.0 ** (shift - 8)
    DT = round(LMAX * unit_ft / (KT_MAX * 1.68781) / NSEG * 256)       # 30 節走完 LMAX 的時間 / NSEG（1/256 秒）
    CD = dict(NSEG=NSEG, Y0=y0, DT=DT, HW0=HW0, AI0=AI0, SEGREF=SEG, SHIFT=shift, NSLOT=NSLOT, NSAMP=NSAMP, VMIN=VMIN256)
    CD['WDIV'] = WDIV
    if SUB: CD['SUBSTATE'] = 1                         # --sub：潛艇，只有浮航（攻擊狀態）才畫尾跡
    if smoke:
        S = dict(SMOKE_DEF, **{k: v for k, v in smoke.items() if k.isupper()})
        k256 = unit_ft * 256
        CD.update(SMOKE=1, SFX=round(smoke['fx'] * k256), SFU=round(smoke['fu'] * k256), SFF=round(smoke['ff'] * k256),
                  SEYE=min(32000, round(S['SEYE_W'] / unit_ft)), **{k: v for k, v in S.items() if k != 'SEYE_W'})
        cfn, sfn, cbin = compile_trail(CD, ('wake_trail', 'ship_smoke'))
        SMKLEN = 8 * S['NSS']
    else:
        cfn, cbin = compile_trail(CD); sfn = None; SMKLEN = 0
    fake = {'NONE': 0x100, 'ETBL': 0x100, 'EVAR': 0x100, 'SLOTS': 0x100, 'VB': 0x100, 'SMK': 0x100}
    ulen = len(asm(stub_src(lambda k: fake[k], 0x2000, None if sfn is None else 0x2000), VA(p))) + 8
    UPD = p
    CFN = UPD + ulen
    SLOTS = CFN + len(cbin); SLOTS += (-SLOTS) % 4
    SLEN = NSLOT * (8 + 16 * NSAMP) + SMKLEN
    SMK = SLOTS + NSLOT * (8 + 16 * NSAMP)
    EVAR = SLOTS + SLEN
    ETBL = EVAR + 4
    WAKE = ETBL + 2 * NSEG
    p = WAKE + 16
    F0 = p; F0LEN = 2 + 2 + 5 + 2 + 6 + 5 + 1; p += F0LEN
    ENTRY = [None] * NSEG
    ENTRY[NSEG - 1] = p; p += 4 * (NSEG + 1) + 2
    NONE = p; p += 2
    V82 = p; p += 6 + 6 * len(V) + 2
    TAILV = V82 + 6 + 6 * TAILR
    blocks = bytearray(); FULL = []; TAIL = []
    def add_seg(ra, rb, lv, kind, first, Vg=V):
        nonlocal p
        at = p
        centre, arms = seg_faces(Vg, ra, rb, lv, kind, U)
        b = (anim_block(at, [centre(f) for f in range(3)]) if first else centre(0)) + arms + b'\x1E'
        p += len(b); return at, b
    for i in range(NSEG - 1):
        at, b = add_seg(6 * i, 6 * (i + 1), i, 'full', i == 0); FULL.append(at); blocks += b
    TAIL = [None] * NSEG
    m = NSEG - 1
    at, b = add_seg(6 * m, TAILR, m, 'tail', False); TAIL[m] = at; blocks += b
    end = p
    L = end - at0                                       # 插入的長度

    # do_start_interp 跳板的位址
    if wasp:
        thunk_va = VA(H['thunk'] + L)                   # 原本簽章後的跳板往後移 L
    else:
        thunk = end + 9 + ((-(end + 9)) % 16)
        idfn, iat_off = idata_one()
        idata_va = (VA(thunk + 6) + 0xFFF) // 0x1000 * 0x1000
        thunk_va = VA(thunk)

    wb = bytearray()
    for key, t in targets:
        at = WR[key]
        if wasp and t >= at0: t += L                    # 目標在 F2 後面（NIMZ：hi|F2|low|mid）→ 插入後往後移 L（NIMZ_4 遠看船身消失）
        b = b'\x12\x00' + struct.pack('<h', WAKE - (at + 4)) + E2(tex) + b'\x48\x00' + struct.pack('<h', t - (at + WLEN))
        assert -32768 <= WAKE - (at + 4) < 32768 and -32768 <= t - (at + WLEN) < 32768
        wb += b
    here = UPD + 5
    vals = {'NONE': NONE - here, 'ETBL': ETBL - here, 'EVAR': EVAR - here, 'SLOTS': SLOTS - here, 'VB': V82 + 6 - here,
            'SMK': SMK - here}
    upd = asm(stub_src(lambda k: vals[k], VA(CFN + cfn), None if sfn is None else VA(CFN + sfn)), VA(UPD))
    assert len(upd) <= ulen
    upd += b'\x90' * (CFN - UPD - len(upd))
    upd += cbin + bytes(SLOTS - CFN - len(cbin)) + bytes(SLEN)
    assert UPD + len(upd) == EVAR
    etbl = b''.join(struct.pack('<H', ENTRY[NSEG - 1] - here) for m in range(NSEG))
    relocs = []                                         # CODE 偏移（新檔）
    wk = bytearray(E2('_wake.PIC'))
    f0 = bytearray(b'\xF0\x00\x9C\x60\xE8') + struct.pack('<i', UPD - (F0 + 9)) + b'\x61\x9D'
    f0 += b'\xFF\x35'; relocs.append(F0 + len(f0)); f0 += struct.pack('<I', VA(EVAR))
    f0 += b'\x68'; relocs.append(F0 + len(f0)); f0 += struct.pack('<I', thunk_va)
    f0 += b'\xC3'
    assert len(f0) == F0LEN
    wk += f0
    for m in [NSEG - 1]:
        at = ENTRY[m]; b = bytearray(b'\x12\x00' + struct.pack('<h', V82 - (at + 4)))
        for i in range(m): b += b'\x12\x00' + struct.pack('<h', FULL[i] - (at + len(b) + 4))
        b += b'\x12\x00' + struct.pack('<h', TAIL[m] - (at + len(b) + 4)) + b'\x00\x00'
        assert len(b) == 4 * (m + 2) + 2
        wk += b
    wk += b'\x00\x00'
    assert WAKE + len(wk) == V82
    wk += struct.pack('<HHH', 0x82, len(V), 0) + b''.join(struct.pack('<hhh', *v) for v in V) + b'\x00\x00'
    assert WAKE + len(wk) == FULL[0]
    ins = wb + upd + bytes(4) + etbl + wk + blocks
    assert at0 + len(ins) == end

    # 接上各 LOD 入口
    if H['e2'] is not None:
        hi = H['e2']
        c[hi:hi + 16] = b'\x48\x00' + struct.pack('<h', WR['e2'] - (hi + 4)) + b'\x1E' * 12
    for f, base in H['rel']:
        r = WR[('rel', f)] - base; assert -32768 <= r < 32768, ('rel16 out of range', hex(f))
        struct.pack_into('<h', c, f, r)
    # 包圍球半徑與 78 範圍盒
    R = int(max(math.hypot(ao(LMAX), y0 - 1.35 * LMAX), 260) * 1.15)     # 尾跡最長到 40 節
    struct.pack_into('<H', c, 4, max(R, struct.unpack_from('<H', c, 4)[0]))
    if H['box'] is not None:
        q = H['box']; hx, hu, hf = struct.unpack_from('<hhh', c, q + 4)
        struct.pack_into('<hhh', c, q + 4, max(hx, R), max(hu, R), max(hf, R))
    # CODE+8/+A/+C = 物件大小（x, 上, 前），FA 用 |眼睛| + 大小 決定 16 位元縮放（0x4D0FA4）。
    # 尾跡超出這個大小時，近看（站在甲板上、起飛）縮放太大 → 尾跡頂點 16 位元溢位 → 亂面 → 當機。
    # 依原本 大小/模型範圍 的比例，把 x 與前後放大到包住整條尾跡（多留 15%）。
    hx0, hu0, hf0 = struct.unpack_from('<hhh', c, 8)
    k = max(hx0 / max(G['halfw'], 1), hf0 / max(G['maxf'], 1))
    ext_x = int(math.ceil(k * ao(LMAX) * 1.15))
    ext_f = int(math.ceil(k * abs(y0 - LMAX) * 1.15))
    assert ext_f < 12000, ext_f
    if SIZE_BOX: struct.pack_into('<hhh', c, 8, max(hx0, ext_x), hu0, max(hf0, ext_f))

    if wasp:
        nxt = min(s['va'] for s in secs if s['va'] > code['va'])
        need = VA(len(c) + L) - nxt
        g = 0 if need <= 0 else (need + 0xFFF) // 0x1000 * 0x1000
        d2 = grow_vas(d, g) if g else d
        pe2, _, secs2 = pe_sections(d2)
        code2 = secs2[0]
        # grow_vas 改了 CODE 裡指向 .idata 的值（do_start_interp 跳板的 jmp [IAT]）；c 是 grow 之前讀的，
        # 直接用會把跳板指回舊 .idata 位址（KAGA_1/_2 一進任務就當機）。所以拿 grow 後的 CODE，再套上我們改的位元組。
        c0 = d[code['ro']:code['ro'] + code['vs']]
        cg = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])
        assert len(cg) == len(c0) == len(c)
        for i in range(len(c)):
            if c[i] != c0[i]: cg[i] = c[i]
        c = cg
        struct.pack_into('<H', c, 0x10, struct.unpack_from('<H', c, 0x10)[0] + L)   # F2 表往後移 L
        out = bytearray(insert_blocks(bytearray(d2), pe2, secs2, code2, c, at0, bytes(ins),
                                      extra_relocs=[r - at0 for r in relocs]))
        pe3, _, secs3 = pe_sections(out)
        cro = secs3[0]['ro']
        for imm, off in H['push']:                      # 原本 push 主 LOD 位址 → 改 push 包裝（重定位位置不變）
            struct.pack_into('<I', out, cro + imm, VA(WR[('push', imm)]))
        out = bytes(out)
        # 檢查：跳板 jmp [IAT] 必須落在新的 .idata 裡（KAGA_1 的錯誤）
        idv = next(s_ for s_ in secs3 if s_['name'] == '.idata')
        for t in range(sig + L, len(c) + L - 5):
            if out[cro + t:cro + t + 2] == b'\xff\x25':
                iat = struct.unpack_from('<I', out, cro + t + 2)[0]
                assert idv['va'] <= iat < idv['va'] + idv['vs'], ('thunk IAT outside .idata', hex(t), hex(iat))
    else:
        new = bytes(c[:sig]) + bytes(ins) + SIG
        new += bytes(thunk - len(new)) + b'\xff\x25' + struct.pack('<I', idata_va + iat_off)
        out = build_pe(d, new, idfn, [VA(r) for r in relocs] + [VA(thunk + 2)], dosx=d[secs[2]['ro']:secs[2]['ro'] + secs[2]['vs']])
    info = dict(DT=DT, SLOTS=SLOTS, CFN=CFN, SMK=SMK, SFN=None if sfn is None else CFN + sfn, smoke=CD if smoke else None, shift=shift, UPD=UPD, EVAR=EVAR, ETBL=ETBL, WAKE=WAKE, V82=V82, TAILV=TAILV, F0=F0, ENTRY=ENTRY, NONE=NONE,
                FULL=FULL, TAIL=TAIL, WR=WR, R=R, size=len(out), y0=y0, zw=zw, SEG=SEG, HW0=HW0, tex=tex,
                thunk_va=thunk_va, wasp=wasp, geom=G,
                ext=(struct.unpack_from('<hhh', d, code['ro'] + 8), struct.unpack_from('<hhh', c, 8)))
    return out, info


if __name__ == '__main__':
    SUB = '--sub' in sys.argv
    if SUB: WDIV = 40
    args = [a for a in sys.argv[1:] if not a.startswith('--smoke=') and a != '--sub']
    sm = [a for a in sys.argv[1:] if a.startswith('--smoke=')]
    src, outdir = args[0], args[1]
    ver = args[2] if len(args) > 2 else '1'
    ship = os.path.basename(src).split('.')[0].upper()
    smoke = None
    if sm: smoke = parse_smoke(sm[0][8:])          # --smoke=x,up,fwd[,KEY=val...]（煙囪口 SH 單位）
    A, U = make_atlas()
    out, info = build(src, U, smoke)
    assert len(out) < 65536, len(out)
    os.makedirs(outdir, exist_ok=True)
    picb = write_pic(os.path.join(HERE, '..', '..', '..', 'PIC', '_ARLE.PIC'), A)
    for nm, data in ((f'{ship}_{ver}.SH', out), (f'{ship}.SH', out), ('_WAKE.PIC', picb)):
        open(os.path.join(outdir, nm), 'wb').write(data)
    print(ship, {k: (hex(v) if isinstance(v, int) and k not in ('SEG', 'HW0', 'zw', 'y0', 'R', 'size') else v)
                 for k, v in info.items() if k not in ('ENTRY', 'FULL', 'TAIL', 'WR')})

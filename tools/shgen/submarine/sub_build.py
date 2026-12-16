#!/usr/bin/env python3
"""BALAO.SH：美國 Balao 級潛艇（USS Archerfish SS-311），會潛航／浮航（Kuoyi 2026-12-11，不改 FA.EXE）。
步驟：
 1. 用原廠 OSCAR.SH 的容器（沒有 .idata、E2 後面接 82 的主 LOD）畫新艇：一個 82 頂點區，後面四個入口
    SURF（浮航：艇身＋指揮塔＋潛望鏡＋甲板砲）、AWASH（陰影＋整座指揮塔）、PERI（陰影＋潛望鏡）、SUBM（只有水面陰影）。
    82 之後留一段空位（先用 38 跳過）。
 2. 照船艦標準加尾跡：tools/shgen/ship_wake/wake_curve.py（--sub：只有浮航＝攻擊狀態才畫）。
 3. 把空位換成 F0：呼叫 sub_state.c（看 obj+0xE3 的 AI 狀態＋每艘艇的轉換時間）選入口，位置無關、不需要重定位。
比例：shift 10（1 單位 = 4 世界單位），FA 慣例 10 世界單位/公尺 → 1 單位 = 0.4 m。Balao：全長 95 m、寬 8.3 m。
用法：python3 sub_build.py OUTDIR VER
"""
import os, sys, struct, math, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SHGEN = os.path.dirname(HERE)
sys.path[:0] = [SHGEN, os.path.join(SHGEN, 'ship_wake')]
from sh_subdivide import pe_sections
from rotor_stop import asm, SIG
from f14_nose import face_bytes
import wake_curve as WC

REPO = os.path.abspath(os.path.join(SHGEN, '..', '..'))
NAME = 'BALAO'
PH = 1400                  # F0 空位大小
NSLOT, TT = 32, 6 * 256    # 每種艇最多記 32 艘；浮上／下潛 6 秒

# ---- 顏色（FA 調色盤）----
HULLC, DECKC, TOWC, GUNC = 0x9d, 0x9c, 0x9d, 0x9e
SHADC = 0x8f               # 水面下的艇影（深藍黑）
MONO = 0x261               # 單色＋背面剔除＋光影，i8 平面點
FLAT = 0x241               # 單色＋背面剔除（陰影，不打光）

# ---- 艇身（x 右、f 前、z 上；單位 0.4 m；水線 z = 0）----
# (f, 水線半寬, 甲板半寬, 甲板高)
ST = [(-118, 1, 1, 4), (-104, 5, 3, 5), (-75, 9, 4, 5), (-35, 10, 5, 6), (40, 10, 5, 6),
      (78, 8, 4, 6), (104, 4, 3, 7), (119, 0, 0, 8)]
TOWER = [(0, 50), (3, 45), (4, 38), (4, 13), (3, 8), (-3, 8), (-4, 13), (-4, 38), (-3, 45)]   # (x, f) 平面
TOW_TOP = 17
PERI = (-1, 1, 25, 29, 28)   # x0 x1 f0 f1 頂
GUN_F = 62
TOWZ = 6                     # 指揮塔底（甲板）高
KAITEN = []                  # 甲板上的額外圓筒（如伊58 的回天）：(f0, f1, x, z0, 半徑)
ASM = 'balao.asm'           # 必須 9 字元（header 42 00 字串長度固定）
HDR_R, HDR_EXT, HDR_BOX = 135, (22, 30, 240), (16, 32, 125)
F2_HULL = (10, -4, 7, -118, 119)          # 半寬, z0, z1, f0, f1
F2_ALL = (11, 0, 28, -118, 119)
# 其他艇（伊58、U-boat）：SUB_GEOM=檔案.py 覆寫上面的參數（Balao 不設 → 逐位元組不變）
if os.environ.get('SUB_GEOM'):
    exec(open(os.environ['SUB_GEOM'], encoding='utf-8').read())


class Mesh:
    def __init__(s): s.V = []; s.idx = {}
    def v(s, x, f, z):
        k = (round(x), round(f), round(z))
        if k not in s.idx: s.idx[k] = len(s.V); s.V.append(k)
        return s.idx[k]


def oriented(M, ids, centre):
    """FA：82 頂點原始順序 (x, 前, 上) 下 ΣP×P 指向內側（同 f14_nose.face_bytes / wake_curve）。
    centre = 凸零件中心 (x, f, z)。BALAO_1/2 錯用 (x, 上, 前)：法向量反向 → FA 背面剔除，艇身透明。"""
    Q = [M.V[i] for i in ids]
    n = [0, 0, 0]
    for k in range(len(Q)):
        a, b = Q[k], Q[(k + 1) % len(Q)]
        n[0] += a[1] * b[2] - a[2] * b[1]; n[1] += a[2] * b[0] - a[0] * b[2]; n[2] += a[0] * b[1] - a[1] * b[0]
    m = [sum(q[i] for q in Q) / len(Q) for i in range(3)]
    out = sum(n[i] * (m[i] - centre[i]) for i in range(3))
    return ids[::-1] if out > 0 else ids


def check_out(M, ids, centre, b):
    """面的法向量（x 上 前）要朝外：n·(面中心 - 零件中心) > 0。"""
    nrm = struct.unpack_from('<hhh', b, 5)
    m = [sum(M.V[i][k] for i in ids) / len(ids) for k in range(3)]
    d = (m[0] - centre[0], m[2] - centre[2], m[1] - centre[1])
    assert sum(nrm[k] * d[k] for k in range(3)) > 0, (ids, nrm, d)


def faces(M, polys, col, fl, centre):
    b = b''
    for ids in polys:
        ids = [x for j, x in enumerate(ids) if x not in ids[:j]]
        if len(ids) < 3: continue
        ids = oriented(M, ids, centre)
        fb = face_bytes(fl, col, ids, [M.V[i] for i in ids])
        check_out(M, ids, centre, fb)
        b += fb
    return b


def up_faces(M, polys, col, fl):
    """朝上的平面（陰影）：原始 (x,前,上) 下 ΣP×P 的「上」分量要 < 0（同 wake_curve.oriented）。"""
    b = b''
    for ids in polys:
        Q = [M.V[i] for i in ids]
        n = sum(Q[k][0] * Q[(k + 1) % len(Q)][1] - Q[k][1] * Q[(k + 1) % len(Q)][0] for k in range(len(Q)))
        if n > 0: ids = ids[::-1]
        fb = face_bytes(fl, col, ids, [M.V[i] for i in ids])
        assert struct.unpack_from('<hhh', fb, 5)[1] > 0, ids     # 法向量朝上
        b += fb
    return b


def prism(M, plan, z0, z1):
    """凸多邊形平面 (x, f) 從 z0 擠到 z1：回傳 (側面, 頂面)。"""
    lo = [M.v(x, f, z0) for x, f in plan]; hi = [M.v(x, f, z1) for x, f in plan]
    n = len(plan)
    side = [[lo[k], lo[(k + 1) % n], hi[(k + 1) % n], hi[k]] for k in range(n)]
    return side, [hi]


def box(M, x0, x1, f0, f1, z0, z1):
    side, top = prism(M, [(x0, f0), (x1, f0), (x1, f1), (x0, f1)], z0, z1)
    return side + top


def geometry():
    M = Mesh()
    # 艇身（水線以上）
    rows = []
    for f, hw, dw, z in ST:
        rows.append([M.v(-hw, f, 0), M.v(-dw, f, z), M.v(dw, f, z), M.v(hw, f, 0)])
    hull_side, hull_deck = [], []
    for a, b in zip(rows, rows[1:]):
        hull_side += [[a[0], b[0], b[1], a[1]], [a[2], b[2], b[3], a[3]]]
        hull_deck.append([a[1], b[1], b[2], a[2]])
    hull_side.append(rows[0])                      # 艉端
    # 陰影（水線輪廓）
    shad = [[a[0], b[0], b[3], a[3]] for a, b in zip(rows, rows[1:])]
    # 指揮塔（浮航：從甲板起；awash：從水面起）
    tw_s, tw_top = prism(M, TOWER, TOWZ, TOW_TOP)
    ta_s, ta_top = prism(M, TOWER, 0, TOW_TOP)
    x0, x1, f0, f1, zt = PERI
    peri = box(M, x0, x1, f0, f1, TOW_TOP, zt)
    peri_low = box(M, x0, x1, f0, f1, 0, 10)       # 潛望鏡深度：只露出潛望鏡
    gun = box(M, -2, 2, GUN_F - 2, GUN_F + 2, TOWZ, TOWZ + 3) + box(M, -1, 0, GUN_F + 2, GUN_F + 13, TOWZ + 1, TOWZ + 2)
    ka = [prism(M, [(x + r * math.cos(a), f) for a in (0, 2.1, 4.2)] if False else
                [(x - r, f0), (x + r, f0), (x + r, f1), (x - r, f1)], z0, z0 + 2 * r) for f0, f1, x, z0, r in KAITEN]
    return M, dict(hull_side=hull_side, hull_deck=hull_deck, shad=shad, tw=tw_s + tw_top, ta=ta_s + ta_top,
                   peri=peri, peri_low=peri_low, gun=gun, ka=[a + b for a, b in ka])


def node06(n, dd, a, b, at):
    """06 00 n1 d1 n2 d2 n3 d3 relA relB（x, 上, 前）：Σn·(眼睛+d) ≥ 0 → 先 A 後 B。"""
    head = struct.pack('<BB6h', 0x06, 0, n[0], dd[0], n[1], dd[1], n[2], dd[2])
    return head + struct.pack('<hh', a - (at + 16), b - (at + 18))


def base_sh(path_out, wreck=False):
    """wreck=True → BALAO_A.SH（擊沉：只剩水面陰影＋半沉的指揮塔，沒有 x86、沒有尾跡）。"""
    d0 = open(os.path.join(REPO, 'SH', 'OSCAR.SH'), 'rb').read()
    pe, opt, secs = pe_sections(d0)
    cs = next(s for s in secs if s['name'] == 'CODE')
    c0 = d0[cs['ro']:cs['ro'] + cs['vs']]
    hdr = bytearray(c0[:0x5a])
    assert hdr[0x4a:0x4c] == b'\xe2\x00' and hdr[0x12:0x1e] == b'\x42\x00oscar.asm\x00'
    hdr[0x14:0x1d] = ASM.encode().ljust(9, b'\0')[:9]
    hdr[0x4c:0x5a] = b'_WAKE.PIC'.ljust(14, b'\0')
    struct.pack_into('<H', hdr, 4, HDR_R)                  # 半徑（單位）
    struct.pack_into('<3H', hdr, 8, *HDR_EXT)          # 全範圍 x 上 前
    struct.pack_into('<4h', hdr, 0x20, 0, 0, 0, 0)        # 7A 點 0 = 原點
    struct.pack_into('<3H', hdr, 0x2c, *HDR_BOX)      # 78 盒半邊長

    M, P = geometry()
    VB = struct.pack('<BBHH', 0x82, 0, len(M.V), 0) + b''.join(struct.pack('<3h', *v) for v in M.V)
    hc = (0, 0, 3)
    HULL = faces(M, P['hull_side'], HULLC, MONO, hc) + faces(M, P['hull_deck'], DECKC, MONO, hc) + b'\x00\x00'
    tfm = sum(f for x, f in TOWER) / len(TOWER) if os.environ.get('SUB_GEOM') else 29
    tc = (0, tfm, (TOWZ + TOW_TOP) / 2 if os.environ.get('SUB_GEOM') else 11)
    TW = faces(M, P['tw'], TOWC, MONO, tc) + b'\x00\x00'
    TA = faces(M, P['ta'], TOWC, MONO, (0, tfm, 8)) + b'\x00\x00'
    pfm = (PERI[2] + PERI[3]) / 2 if os.environ.get('SUB_GEOM') else 27
    PE = faces(M, P['peri'], GUNC, MONO, (0, pfm, (TOW_TOP + PERI[4]) / 2 if os.environ.get('SUB_GEOM') else 22)) + b'\x00\x00'
    PL = faces(M, P['peri_low'], GUNC, MONO, (0, pfm, 5)) + b'\x00\x00'
    GU = faces(M, P['gun'][:5], GUNC, MONO, (0, GUN_F, TOWZ + 1.5)) + faces(M, P['gun'][5:], GUNC, MONO, (-0.5, GUN_F + 7.5, TOWZ + 1.5))
    tf0, tf1 = min(f for x, f in TOWER), max(f for x, f in TOWER)
    KA_A, KA_F = b'', b''
    for (f0, f1, x, z0, r), polys in zip(KAITEN, P['ka']):
        fb = faces(M, polys, GUNC, MONO, (x, (f0 + f1) / 2, z0 + r))
        if f1 <= tf0: KA_A += fb
        else: KA_F += fb
    if GUN_F < tf0: KA_A += GU; GU = KA_F
    else: GU += KA_F
    GU += b'\x00\x00'
    KA_A += b'\x00\x00'
    SD = up_faces(M, P['shad'], SHADC, FLAT) + b'\x00\x00'

    # 版面
    c = bytearray(hdr)
    c += VB
    at_ph = len(c)
    if not wreck:
        c += b'\x38' + struct.pack('<h', 0)                # 先跳到 SURF（之後換成 F0）
        c += b'\x1e' * (PH - 3)
    else:
        c += b'\x38' + struct.pack('<h', 0)                # → WRECK
    E = {}
    blocks = {}

    def place(name, data):
        blocks[name] = len(c); c.extend(data)

    # 子程序
    place('HULL', HULL)
    if os.environ.get('SUB_GEOM'): place('KA', KA_A)
    place('TW', TW); place('TA', TA); place('PE', PE); place('PL', PL); place('GU', GU); place('SD', SD)
    call = lambda t: b'\x12\x00' + struct.pack('<h', blocks[t] - (len(c) + 4)) if False else None

    def seq(names):
        """依序呼叫子程序（12 00 rel），最後 00 00。"""
        out = bytearray(); p0 = len(c)
        for nm in names:
            out += b'\x12\x00' + struct.pack('<h', blocks[nm] - (p0 + len(out) + 4))
        return bytes(out) + b'\x00\x00'

    # SUPER：指揮塔→潛望鏡，甲板砲在前面（f > 54：先塔後砲）
    S1 = len(c); c.extend(seq(['TW', 'PE']))
    S2 = len(c); c.extend(seq(['GU']))
    if not os.environ.get('SUB_GEOM'):
        SUPER = len(c); c.extend(node06((0, 0, 16384), (0, 0, -54), S1, S2, SUPER) + b'\x00\x00')
    else:                                                # 前段（砲 / 前甲板物）｜塔｜後段（回天…）：依眼睛前後排序
        S12 = len(c); c.extend(node06((0, 0, 16384), (0, 0, -(tf1 + 1)), S1, S2, S12) + b'\x00\x00')
        S3 = len(c); c.extend(seq(['KA']))
        SUPER = len(c); c.extend(node06((0, 0, 16384), (0, 0, -(tf0 - 1)), S3, S12, SUPER) + b'\x00\x00')
    blocks['SUPER'] = SUPER
    # 入口
    E['SURF'] = len(c); c.extend(node06((0, 16384, 0), (0, -6, 0), blocks['HULL'], SUPER, len(c)) + b'\x00\x00')
    E['AWASH'] = len(c); c.extend(seq(['SD', 'TA', 'PE']))
    E['PERI'] = len(c); c.extend(seq(['SD', 'PL']))
    E['SUBM'] = len(c); c.extend(seq(['SD']))
    E['WRECK'] = len(c); c.extend(seq(['SD', 'TA']))
    struct.pack_into('<h', c, at_ph + 1, E['WRECK' if wreck else 'SURF'] - (at_ph + 3))
    # F2 碰撞盒（世界單位 = 單位 × 4），格式照 OSCAR：總盒 + 艇身 + 指揮塔
    W = 4
    a_, b_ = F2_ALL, F2_HULL
    tr = struct.pack('<BBBB6h', 0, 0x64, 3, 0, -a_[0] * W, a_[0] * W, a_[1] * W, a_[2] * W, a_[3] * W, a_[4] * W)
    tr += struct.pack('<BB6h', 0x80, 0x24, -b_[0] * W, b_[0] * W, b_[1] * W, b_[2] * W, b_[3] * W, b_[4] * W)
    tw_ = (8, 50) if not os.environ.get('SUB_GEOM') else (min(f for x, f in TOWER), max(f for x, f in TOWER))
    tr += struct.pack('<BB6h', 0x80, 0x24, -4 * W, 4 * W, TOWZ * W, TOW_TOP * W, tw_[0] * W, tw_[1] * W)
    tr += b'\x00\x00'
    trailer_at = len(c); c.extend(tr)
    c.extend(SIG)
    struct.pack_into('<h', c, 0x10, trailer_at - 0x12)
    for q in (0x3a, 0x42):                               # C8 → 同一個 LOD（E2）
        struct.pack_into('<h', c, q, 0x4a - (q + 2))
    struct.pack_into('<h', c, 0x46, 0x4a - (0x46 + 4))   # A6（rel 在 p+2，從 p+6 起算）
    # 寫成 PE：CODE 換掉，.reloc 清空
    out = rebuild(d0, secs, bytes(c))
    open(path_out, 'wb').write(out)
    return dict(PH=at_ph, E=E, nV=len(M.V), size=len(out))


def rebuild(d0, secs, code):
    """OSCAR 容器：CODE、.reloc（空）、$$DOSX。照 build_pe 的做法重排。"""
    al = lambda x, a: (x + a - 1) // a * a
    pe = struct.unpack_from('<I', d0, 0x3C)[0]
    opt = struct.unpack_from('<H', d0, pe + 20)[0]
    out = bytearray(d0[:0x400])
    ds = next(s for s in secs if s['name'] == '$$DOSX')
    dosx = d0[ds['ro']:ds['ro'] + ds['vs']]
    code_va = 0x1000
    reloc_va = al(code_va + len(code), 0x1000)
    dosx_va = reloc_va + 0x1000
    rt = b''
    S = [(b'CODE', len(code), code_va, al(len(code), 0x200), code),
         (b'.reloc', 0x200, reloc_va, 0x200, b''),
         (b'$$DOSX', len(dosx), dosx_va, al(len(dosx), 0x200), dosx)]
    body = bytearray(); ro = 0x400
    for k, (nm, vs, va, rs, data) in enumerate(S):
        h = pe + 24 + opt + 40 * k
        ch = struct.unpack_from('<I', d0, h + 36)[0]
        out[h:h + 40] = nm.ljust(8, b'\0') + struct.pack('<IIIIIIHHI', vs, va, rs, ro + len(body), 0, 0, 0, 0, ch)
        body += bytes(data) + bytes(rs - len(data))
    o = pe + 24
    struct.pack_into('<I', out, o + 4, al(len(code), 0x200))
    struct.pack_into('<I', out, o + 56, dosx_va + 0x1000)
    struct.pack_into('<II', out, o + 96 + 8 * 5, reloc_va, 0)
    return bytes(out + body)


def compile_state():
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, 's.o'); b = os.path.join(td, 's.bin')
        subprocess.run(['gcc', '-m32', '-O2', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector',
                        '-fno-asynchronous-unwind-tables', '-mno-sse', '-fno-jump-tables', '-fno-builtin', '-c',
                        os.path.join(HERE, 'sub_state.c'), '-o', o, f'-DNSLOT={NSLOT}', f'-DTT={TT}'], check=True)
        rel = subprocess.run(['objdump', '-r', o], capture_output=True, text=True).stdout
        assert 'R_386' not in rel, rel
        sym = subprocess.run(['nm', o], capture_output=True, text=True).stdout
        off = int(next(l.split()[0] for l in sym.splitlines() if l.endswith(' sub_state')), 16)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
        return off, open(b, 'rb').read()


def find_thunk_push(d, cs, th):
    """在 .reloc 裡找值 = 跳板 VA 的那個 CODE dword（wake F0 的 push imm32），回傳 CODE 內位移。"""
    pe, opt, secs = pe_sections(d)
    rs = next(s for s in secs if s['name'] == '.reloc')
    r = d[rs['ro']:rs['ro'] + rs['vs']]
    o = 0; hits = []
    while o + 8 <= len(r):
        pg, sz = struct.unpack_from('<II', r, o)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            w = struct.unpack_from('<H', r, o + 8 + 2 * k)[0]
            if w >> 12 != 3: continue
            va = pg + (w & 0xfff); off = va - cs['va']
            if 0 <= off < cs['vs'] - 3 and struct.unpack_from('<I', d, cs['ro'] + off)[0] == cs['va'] + th \
                    and d[cs['ro'] + off - 1] == 0x68:
                hits.append(off)
        o += sz
    assert hits, 'no relocated push of the thunk found'
    return hits[0]


def add_state(d, info):
    """wake_curve 之後：把空位換成 F0（位置無關）。"""
    pe, opt, secs = pe_sections(d)
    cs = secs[0]; assert cs['name'] == 'CODE'
    c = bytearray(d[cs['ro']:cs['ro'] + cs['vs']])
    at = info['PH']
    assert c[at] == 0x38 and c[at + 3:at + PH] == b'\x1e' * (PH - 3)
    sig = bytes(c).rfind(SIG)
    th = bytes(c).find(b'\xff\x25', sig + 9)        # wake_curve 會把跳板對齊（中間補 0）
    assert c[th:th + 2] == b'\xff\x25', c[th:th + 8].hex()
    # FA 載入後 CODE 裡的跳板位置不能直接用（BALAO_1 當機：跳到 CODE+0x3360 全是 0）。
    # 改讀 wake F0 的 `push 跳板` imm32：它有 .reloc，載入後就是 FA 修正過的真位址。
    thp = find_thunk_push(d, cs, th)
    cfn, cbin = compile_state()
    E = info['E']; order = ['SURF', 'AWASH', 'PERI', 'SUBM']
    # 版面：F0 00 | stub | ETBL(4×u16) | 對齊 | C | SLOTS
    def stub(rel):
        return f"""
        sub esp, 8
        pushfd
        pushad
        call here
    here:
        pop ebx
        lea eax, [ebx + {rel('SLOTS')}]
        push eax
        call {rel('CFN')} + here_va
        add esp, 4
        and eax, 3
        movzx eax, word ptr [ebx + eax*2 + {rel('ETBL')}]
        add eax, ebx
        mov dword ptr [esp + 40], eax
        mov edx, dword ptr [ebx + {rel('THP')}]
        mov dword ptr [esp + 36], edx
        popad
        popfd
        ret
        """
    VA = lambda off: 0x1000 + off
    slen = 0
    for _ in range(3):
        here = at + 2 + 9          # sub esp(3) + pushfd(1) + pushad(1) + call(5) = 10 → here = F0+2+10?
        L = {}
        p = at + 2 + slen
        L['ETBL'] = p; p += 8
        p = (p + 15) // 16 * 16
        L['C'] = p; L['CFN'] = p + cfn; p += len(cbin)
        p = (p + 3) // 4 * 4
        L['SLOTS'] = p; p += NSLOT * 16
        L['END'] = p
        here = at + 2 + 3 + 1 + 1 + 5
        rel = lambda k: L[k] - here if k != 'THP' else thp - here
        src = stub(rel).replace(' + here_va', f' + {VA(here)}').replace(f"call {rel('CFN')} + {VA(here)}", f"call {VA(L['CFN'])}")
        code = asm(src, VA(at + 2))
        if len(code) == slen: break
        slen = len(code)
    code = asm(src, VA(at + 2))
    assert len(code) == slen and L['END'] <= at + PH, (L, at + PH)
    blk = bytearray(b'\x1e' * PH)
    blk[0:2] = b'\xF0\x00'; blk[2:2 + slen] = code
    for k, nm in enumerate(order):
        struct.pack_into('<H', blk, L['ETBL'] - at + 2 * k, E[nm] - here)
    blk[L['C'] - at:L['C'] - at + len(cbin)] = cbin
    blk[L['SLOTS'] - at:L['END'] - at] = bytes(NSLOT * 16)
    c[at:at + PH] = blk
    out = bytearray(d)
    out[cs['ro']:cs['ro'] + len(c)] = c
    return bytes(out), dict(L=L, here=here, cfn=cfn, clen=len(cbin))


def build_all(outdir, ver):
    os.makedirs(outdir, exist_ok=True)
    base = os.path.join(outdir, f'_{NAME}_base.SH')
    info = base_sh(base)
    print('base', info)
    WC.SUB = True; WC.WDIV = 40
    A, U = WC.make_atlas()
    w, winfo = WC.build(base, U)
    out, sinfo = add_state(w, info)
    assert len(out) < 65536
    picb = WC.write_pic(os.path.join(REPO, 'PIC', '_ARLE.PIC'), A)
    wa = os.path.join(outdir, f'{NAME}_A.SH'); base_sh(wa, wreck=True)
    wreck = open(wa, 'rb').read()
    for nm, data in ((f'{NAME}_{ver}.SH', out), (f'{NAME}.SH', out), (f'{NAME}_A.SH', wreck), ('_WAKE.PIC', picb)):
        open(os.path.join(outdir, nm), 'wb').write(data)
    os.remove(base)
    print(NAME, ver, len(out), 'bytes; wake', {k: winfo[k] for k in ('SEG', 'HW0', 'zw', 'y0', 'size')}, 'state', {k: hex(v) for k, v in sinfo['L'].items()})
    return out, info, winfo, sinfo


def main():
    build_all(sys.argv[1] if len(sys.argv) > 1 else '/tmp/sub', sys.argv[2] if len(sys.argv) > 2 else '1')


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""TORP.SH v3（2026-12-15）：畫面兩段式 —— 自由落體 → 著水水花 → 海面直行＋航跡（torp_vis.c，見該檔說明）。
v1/v2 說明如下（航跡/雷身形狀照舊，位置改由 torp_vis.c 每幀算）。
TORP.SH：二戰直航魚雷（Mk 14 / Mk 13 / 九一式）的外形 + 細白航跡。
容器 = 原廠 SH/MK82.SH 的標頭（只改範圍、半徑、78 盒、名稱），其餘全部重寫，並加上 .idata（do_start_interp）。
比例：shift 8，1 單位 = 1 世界單位，模型照 FA 慣例 10 單位/公尺（Mk 14：6.25 m 長、0.53 m 粗）。
- 魚雷在水面上 AGL 呎跑（潛艇發射 = NT 掛點高度、魚雷機 = JT 巡航高度，都用 8）：雷身畫在水面下（-AGL-4），
  航跡畫在水面（-AGL），用船艦尾跡的共用貼圖 _WAKE.PIC 中間帶（由濃到淡，最後一段淡出）。
- F0 x86：讀正在畫的這顆魚雷（obj = [0x553848 + word[0x580BEC]*4]）。
  離水面 > 30 呎（魚雷機剛投下還在空中）→ 只畫雷身。
  航跡長度 = 已航行時間 × 速度（obj+0xE8 = 發射時刻，1/4 秒；時鐘 0x552928 = 1/256 秒；速度 obj+0x34 呎/秒×256），
  上限 LMAX，太短（< LMIN）不畫，避免零面積面。x86 每次畫之前改寫航跡各排的「前」座標（同一畫次內先寫後用）。
用法：python3 torp_build.py OUTDIR [VER]  → OUTDIR/TORP_VER.SH + TORP.SH
"""
import os, struct, sys, math
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from sh_subdivide import pe_sections
from rotor_stop import build_pe, idata_one, asm, SIG
from f14_nose import face_bytes

REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
AGL = 8            # 假設的離水高度（世界單位）
BODY_UP = -AGL - 4 # 雷身中心
NROW = 6           # 航跡段數
F_TAIL = -32       # 航跡起點（雷尾）
LMAX = 1200        # 航跡最長（單位）
LMIN = 60
HW = [4, 6, 8, 10, 12, 14, 16]   # 每排半寬（v2 加倍：Kuoyi 嫌航跡不明顯）
TILES = [3, 5, 7, 9, 11, 13]  # _WAKE.PIC 中間帶：濃 → 淡，13 = 尾端淡出
BODYC = 0x8e        # 水面下的深藍灰（入水後，Kuoyi 2026-12-15：維持這樣）
AIRC = 0x96         # 空中：灰色雷身
NOSEC = 0x9e        # 空中：黑頭
NOSE_SEG = 3        # 前 3 段（f 31..20）= 雷頭
FINC = 0x98
PROPC = 0x9d
SPIN = 512          # 螺旋槳角速度：時鐘（1/256 s）× 512 = 每秒 2 圈
WFL = 0x14C


def tile_rect(k):
    u0, v0 = (k % 5) * 48, (k // 5) * 64
    return (u0, v0, u0 + 47, v0 + 63)


def body():
    """六角斷面雷身：回傳 頂點 (x, 前, 上) 清單、面 [(索引)]。"""
    st = [(31, 0), (29, 1.6), (26, 2.6), (20, 3), (-22, 3), (-27, 2.2), (-31, 1.2)]
    V, F = [], []
    rings = []
    for f, r in st:
        if r == 0:
            V.append((0, f, BODY_UP)); rings.append([len(V) - 1] * 6); continue
        ring = []
        for k in range(6):
            a = math.pi / 6 + k * math.pi / 3
            V.append((round(r * math.cos(a)), f, round(BODY_UP + r * math.sin(a)))); ring.append(len(V) - 1)
        rings.append(ring)
    for i in range(len(rings) - 1):
        A, B = rings[i], rings[i + 1]
        for k in range(6):
            q = [A[k], A[(k + 1) % 6], B[(k + 1) % 6], B[k]]
            q = [x for j, x in enumerate(q) if x not in q[:j]]
            P = [V[x] for x in q]
            if len(set(P)) >= 3: F.append((q, NOSEC if i < NOSE_SEG else AIRC))
    F.append((list(reversed(rings[-1])), AIRC))
    return V, F


def extras(V):
    """空中才畫：十字平衡翼（雙面三角形）、雙葉螺旋槳（雙面，x86 繞軸轉）。回傳 (翼面, 槳面, 槳頂點起點, 槳頂點數)。"""
    def add(x, f, u):
        V.append((round(x), f, BODY_UP + round(u))); return len(V) - 1
    fins = []
    # 翼片 (前, 外) 座標：根部在雷身裡面一點，尖端外伸
    prof = [(-21, 2), (-30, 1), (-31, 6), (-26, 6)]
    for ax in ((0, 1), (0, -1), (1, 0), (-1, 0)):
        ids = [add(ax[0] * o, f, ax[1] * o) for f, o in prof]
        for t in ([ids[0], ids[1], ids[2]], [ids[0], ids[2], ids[3]]):
            fins += [t, t[::-1]]
    p0 = len(V)
    hub = add(0, -32, 0)
    prop = []
    for sgn in (1, -1):
        a = add(-2 * sgn, -32, 4 * sgn); b = add(2 * sgn, -33, 4 * sgn)
        prop += [[hub, a, b], [hub, b, a]]
    return fins, prop, p0, len(V) - p0


def oriented(P, ids, centre):
    """FA：(x,y,z) 下 ΣP×P 指向內側。"""
    n = [0, 0, 0]
    for k in range(len(P)):
        p, q = P[k], P[(k + 1) % len(P)]
        n[0] += p[1] * q[2] - p[2] * q[1]; n[1] += p[2] * q[0] - p[0] * q[2]; n[2] += p[0] * q[1] - p[1] * q[0]
    c = [sum(p[i] for p in P) / len(P) for i in range(3)]
    out = sum(n[i] * (c[i] - centre[i]) for i in range(3))
    return (ids[::-1], P[::-1]) if out > 0 else (ids, P)


def wake_verts(L):
    V = []
    for i in range(NROW + 1):
        f = F_TAIL - (L * i) // NROW
        V += [(-HW[i], f, -AGL), (HW[i], f, -AGL)]
    return V


NSLOT = 32
RADIUS = 4000        # 物件可能在 3000 單位高的空中，畫面卻在海面、前方最多 2500（拋物線）：包圍球/盒子要蓋得到


def compile_vis():
    import subprocess, tempfile
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, 'v.o'); b = os.path.join(td, 'v.bin')
        subprocess.run(['gcc', '-m32', '-O2', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector',
                        '-fno-asynchronous-unwind-tables', '-mno-sse', '-fno-jump-tables', '-fno-builtin', '-c',
                        os.path.join(HERE, 'torp_vis.c'), '-o', o], check=True)
        rel = subprocess.run(['objdump', '-r', o], capture_output=True, text=True).stdout
        assert 'R_386' not in rel, rel
        sym = subprocess.run(['nm', o], capture_output=True, text=True).stdout
        off = int(next(l.split()[0] for l in sym.splitlines() if l.endswith(' torp_vis')), 16)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
        return off, open(b, 'rb').read()


# 入水白煙（Kuoyi 2026-12-15：十字貼圖不真實，改白煙、不要透明）：幾團白色實心八面體，模板單位 1/16（x, 前, 上），
# 執行時乘上大小 s（x86 從 8 長到 40）。
PUFFS = [((0, 0, 7), 7, 0x90), ((-7, 3, 5), 5, 0x91), ((7, -3, 5), 5, 0x91), ((2, 7, 10), 5, 0x90), ((-2, -7, 11), 5, 0x92)]
SMOKE_W = 256       # 入水後 1 秒內放出白煙團（時鐘 1/256 s）


def splash_tmpl():
    V = []
    for k, ((cx, cf, cu), r, col) in enumerate(PUFFS):
        d = round(r * 0.7071)
        eq = [(r, 0), (0, r), (-r, 0), (0, -r)] if k % 2 == 0 else [(d, d), (-d, d), (-d, -d), (d, -d)]
        V += [(cx + x, cf + f, cu) for x, f in eq] + [(cx, cf, cu + r), (cx, cf, cu - r)]
    return []           # v6：改用 FA 的白色煙團（x86 呼叫 0x443e80），SH 不畫水花


def build(outdir, ver):
    d0 = open(os.path.join(REPO, 'SH', 'MK82.SH'), 'rb').read()
    pe, opt, secs = pe_sections(d0)
    cs = next(s for s in secs if s['name'] == 'CODE')
    c0 = d0[cs['ro']:cs['ro'] + cs['vs']]
    ds = next(s for s in secs if s['name'] == '$$DOSX')
    dosx = d0[ds['ro']:ds['ro'] + ds['vs']]
    hdr = bytearray(c0[:0x41])
    assert hdr[0x12:0x1d] == b'\x42\x00mk82.asm\x00' and hdr[0x27] == 0x78 and hdr[0x33] == 0xC8 and hdr[0x3b] == 0xA6
    hdr[0x14:0x1c] = b'torp.asm'
    struct.pack_into('<H', hdr, 4, RADIUS)                  # 包圍球半徑
    struct.pack_into('<3H', hdr, 8, 40, RADIUS, 3900)       # 範圍 x 上 前
    struct.pack_into('<3H', hdr, 0x2b, 40, RADIUS, 3900)    # 78 盒半邊長
    trailer = c0[0xb75:0xb87]

    BV, BF = body()                       # 雷身中心在 BODY_UP（檔案初始值 = 海面跑的樣子）
    FINS, PROP, P0, PN = extras(BV)
    nb = len(BV)
    WV = wake_verts(LMAX)
    nw = len(WV)
    ST = splash_tmpl()
    SV = [(x, f, z - AGL) for x, f, z in ST]                # 初始：s = 16，在海面
    ns = len(SV)
    allV = BV + WV + SV
    # 模板：雷身相對中心（上 0）；航跡/水花相對海面
    T = [(x, f, z - BODY_UP) for x, f, z in BV] + [(x, 0, 0) for x, f, z in WV] + ST

    def area2(q):
        a, b, c = (BV[i] for i in q)
        u = [b[k] - a[k] for k in range(3)]; v = [c[k] - a[k] for k in range(3)]
        return sum(x * x for x in (u[1]*v[2]-u[2]*v[1], u[2]*v[0]-u[0]*v[2], u[0]*v[1]-u[1]*v[0]))

    def body_faces():
        """回傳 [(面, aux)]；aux = 空中色號 << 8（入水後 x86 改回 BODYC）。"""
        b = []
        # 全部拆成三角形：頂點每格都被 x86 搬動、捨入後四邊形會不共面（扭面當機風險）
        tris = [([q[0], q[k], q[k + 1]], col) for q, col in BF for k in range(1, len(q) - 1)]
        tris = [t for t in tris if area2(t[0]) > 0]       # 共線（捨入後）的三角形面積 0，不畫也沒有洞
        for q, col in tris:
            P = [BV[i] for i in q]
            ids, _ = oriented(P, q, (0, 0, BODY_UP))
            fb = face_bytes(0x061, col, ids, [BV[i] for i in ids])     # 檔案初始 = 空中色（圖庫顯示空中樣子），x86 入水改 BODYC
            nrm = struct.unpack_from('<hhh', fb, 5); m = [sum(BV[i][k] for i in ids) / len(ids) for k in range(3)]
            assert nrm[0] * m[0] + nrm[1] * (m[2] - BODY_UP) + nrm[2] * m[1] > 0, (ids, nrm)
            b.append((fb, col << 8))
        return b

    def air_faces():
        """平衡翼 + 螺旋槳（只在空中畫）：aux bit1 = 色號固定，bit0 = 法向量跟著槳轉。"""
        b = []
        for q in FINS:
            assert area2(q) > 0
            b.append((face_bytes(0x061, FINC, q, [BV[i] for i in q]), FINC << 8 | 2))
        for q in PROP:
            assert area2(q) > 0
            b.append((face_bytes(0x061, PROPC, q, [BV[i] for i in q]), PROPC << 8 | 3))
        return b

    def wake_faces():
        b = []
        for i in range(NROW):
            a, c = nb + 2 * i, nb + 2 * (i + 1)
            ids = [a + 0, a + 1, c + 1, c + 0]
            u0, v0, u1, v1 = tile_rect(TILES[i])
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            P = [allV[k] for k in ids]
            n = 0
            for k in range(4):
                p, q = P[k], P[(k + 1) % 4]
                n += p[0] * q[1] - p[1] * q[0]
            if n > 0: ids, uv, P = ids[::-1], uv[::-1], P[::-1]
            fb = face_bytes(WFL, 0, ids, P, uv)
            assert struct.unpack_from('<hhh', fb, 5)[1] > 0
            b.append((fb, 0))
        return b

    def splash_faces():
        """（v5 八面體白煙，v6 起不用：splash_tmpl 回傳空）"""
        b = []
        if not ns: return b
        for k, ((cx, cf, cu), r, col) in enumerate(PUFFS):
            o = nb + nw + 6 * k
            for i in range(4):
                for pole in (4, 5):
                    q = [o + i, o + (i + 1) % 4, o + pole]
                    P = [allV[j] for j in q]
                    cen = (cx, cf, cu - AGL)
                    ids, P2 = oriented(P, q, cen)
                    fb = face_bytes(0x061, col, ids, P2)
                    b.append((fb, 0))
        return b

    def v82(V):
        return struct.pack('<BBHH', 0x82, 0, len(V), 0) + b''.join(struct.pack('<3h', *v) for v in V)

    E2 = b'\xE2\x00' + b'_WAKE.PIC'.ljust(14, b'\0')
    bfl, afl, wfl, sfl = body_faces(), air_faces(), wake_faces(), splash_faces()
    bf, af, wf, sf = (b''.join(f for f, _ in L_) for L_ in (bfl, afl, wfl, sfl))
    for fb, _ in bfl + afl + wfl + sfl:
        fl = struct.unpack_from('<H', fb, 1)[0]
        assert fl & 0x60 and not fl & 0x600, hex(fl)       # i16 平面點、u8 索引
    hv = len(v82(allV))
    # 檔案初始頂點（圖庫等靜態看圖顯示的樣子 = 空中）：航跡長度 0（縮在雷尾，不畫）；遊戲裡每次畫之前 x86 都會重寫
    fileV = BV + [(x, F_TAIL, z) for x, f, z in WV] + SV

    def ptab():
        # (平面點相對 VB 開頭的位移, 第一個頂點, 模板法向量 x 上 前, aux)；面的法向量在 face+5、平面點 face+11
        out, off = [], hv
        for grp, gap in ((bfl, 3), (afl, 3), (wfl, 3), (sfl, 0)):
            for fb, aux in grp:
                out.append((off + 11, fb[18]) + struct.unpack_from('<hhh', fb, 5) + (aux,)); off += len(fb)
            off += gap                                    # J0 / J1 / 航跡後的 38 跳躍
        return out
    PTL = ptab()
    npt = len(PTL)
    pbin = b''.join(struct.pack('<HHhhhH', *e) for e in PTL)
    cfn, cbin = compile_vis()
    tbin = b''.join(struct.pack('<3h', *v) for v in T)

    def layout(slen):
        L = {}
        p = 0x41
        L['LOD'] = p; p += len(E2)
        L['F0'] = p; p += 2 + slen
        L['JT'] = p; p += 8
        L['JT0'] = p; p += 4
        p = (p + 15) // 16 * 16
        L['C'] = p; L['CFN'] = p + cfn; p += len(cbin)
        p = (p + 3) // 4 * 4
        L['SLOTS'] = p; p += NSLOT * 36
        L['T'] = p; p += len(tbin)
        L['PT'] = p; p += len(pbin)
        L['VB'] = p; p += len(v82(allV)) + len(bf)
        L['J0'] = p; p += 3
        L['AF'] = p; p += len(af)
        L['J1'] = p; p += 3
        L['WF'] = p; p += len(wf) + 3
        L['SF'] = p; p += len(sf)
        L['END'] = p; p += 2
        L['TR'] = p; p += len(trailer)
        L['SIG'] = p; p += len(SIG)
        L['TH'] = p; p += 6
        L['FIN'] = p
        return L

    VA = lambda off: 0x1000 + off

    def stub(L):
        here = L['F0'] + 2 + 2 + 5           # pushfd pushad call
        r = lambda k: L[k] - here
        return f"""
        pushfd
        pushad
        call here
    here:
        pop ebx
        push {SMOKE_W}
        push {BODYC}
        push {PN}
        push {P0}
        push {SPIN}
        push {npt}
        lea eax, [ebx + {r('PT')}]
        push eax
        push {NROW}
        push {F_TAIL}
        push {LMIN}
        push {LMAX}
        push {NSLOT}
        lea eax, [ebx + {r('SLOTS')}]
        push eax
        push {ns}
        push {nw}
        push {nb}
        lea eax, [ebx + {r('T')}]
        push eax
        lea eax, [ebx + {r('VB') + 6}]
        push eax
        call {VA(L['CFN'])}
        add esp, 72
        mov ecx, eax
        and eax, 3
        movzx eax, word ptr [ebx + eax*2 + {r('JT')}]
        mov word ptr [ebx + {r('J1') + 1}], ax
        shr ecx, 2
        and ecx, 1
        movzx ecx, word ptr [ebx + ecx*2 + {r('JT0')}]
        mov word ptr [ebx + {r('J0') + 1}], cx
        popad
        popfd
        push {VA(L['VB'])}
        push {VA(L['TH'])}
        ret
        """

    slen = 0
    for _ in range(5):
        L = layout(slen)
        code = asm(stub(L), VA(L['F0'] + 2))
        if len(code) == slen: break
        slen = len(code)
    L = layout(slen)
    x86 = asm(stub(L), VA(L['F0'] + 2))
    assert len(x86) == slen

    c = bytearray(hdr)
    c += E2
    c += b'\xF0\x00' + x86
    jrel = lambda tgt: tgt - (L['J1'] + 3)
    c += struct.pack('<4h', jrel(L['END']), jrel(L['WF']), jrel(L['SF']), jrel(L['END']))
    c += struct.pack('<2h', L['AF'] - L['AF'], L['J1'] - L['AF'])     # J0：空中落入翼/槳、水中跳過
    c += b'\x00' * (L['C'] - len(c)) + cbin
    c += b'\x00' * (L['SLOTS'] - len(c)) + bytes(NSLOT * 36)
    c += tbin + pbin
    assert len(c) == L['VB']
    c += v82(fileV) + bf
    c += b'\x38' + struct.pack('<h', 0) + af
    assert len(c) == L['J1']
    c += b'\x38' + struct.pack('<h', jrel(L['END']))
    c += wf + b'\x38' + struct.pack('<h', L['END'] - (L['SF'] - 0))
    assert len(c) == L['SF'], (len(c), L['SF'])
    c += sf
    assert len(c) == L['END']
    c += b'\x00\x00'
    c += trailer + SIG
    idfn, iat_off = idata_one()
    idata_va = (VA(len(c) + 6) + 0xFFF) // 0x1000 * 0x1000
    c += b'\xff\x25' + struct.pack('<I', idata_va + iat_off)
    assert len(c) == L['FIN']
    struct.pack_into('<h', c, 0x10, L['TR'] - 0x12)
    struct.pack_into('<h', c, 0x39, L['LOD'] - 0x3b)
    struct.pack_into('<h', c, 0x3d, L['LOD'] - 0x41)
    # 重定位：stub 的兩個 push imm32（入口、跳板）+ 跳板自己的 IAT
    relocs = []
    for k in range(len(x86) - 4):
        if x86[k] == 0x68 and struct.unpack_from('<I', x86, k + 1)[0] in (VA(L['VB']), VA(L['TH'])):
            relocs.append(VA(L['F0'] + 2 + k + 1))
    assert len(relocs) == 2, relocs
    relocs.append(VA(L['TH'] + 2))
    out = build_pe(d0[:0x200], bytes(c), idfn, relocs, dosx)
    assert len(out) < 65536
    os.makedirs(outdir, exist_ok=True)
    for nm in (f'TORP_{ver}.SH', 'TORP.SH'):
        open(os.path.join(outdir, nm), 'wb').write(out)
    print('TORP', ver, len(out), 'bytes, verts', len(allV), 'relocs', len(relocs), {k: hex(v) for k, v in L.items()})
    return out, L


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else '/tmp/torp', sys.argv[2] if len(sys.argv) > 2 else '1')

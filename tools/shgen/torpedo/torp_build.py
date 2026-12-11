#!/usr/bin/env python3
"""TORP.SH：二戰直航魚雷（Mk 14 / Mk 13 / 九一式）的外形 + 細白航跡。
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
BODYC = 0x8e        # 水面下的深藍灰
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
            if len(set(P)) >= 3: F.append(q)
    F.append(list(reversed(rings[-1])))
    # 尾端十字舵
    return V, F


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
    struct.pack_into('<H', hdr, 4, 1300)                    # 包圍球半徑
    struct.pack_into('<3H', hdr, 8, 16, 32, 1300)           # 範圍 x 上 前
    struct.pack_into('<3H', hdr, 0x2b, 24, 40, 1300)        # 78 盒半邊長
    trailer = c0[0xb75:0xb87]

    BV, BF = body()
    nb = len(BV)
    WV = wake_verts(LMAX)
    allV = BV + WV
    cen = (0, 0, BODY_UP)

    def body_faces():
        b = b''
        for q in BF:
            P = [BV[i] for i in q]
            # 原始 (x, 前, 上) 判斷外側（TORP_1 錯用 (x, 上, 前) → 法向量朝內，FA 剔除）
            ids, _ = oriented(P, q, (0, 0, BODY_UP))
            fb = face_bytes(0x261, BODYC, ids, [BV[i] for i in ids])
            nrm = struct.unpack_from('<hhh', fb, 5); m = [sum(BV[i][k] for i in ids) / len(ids) for k in range(3)]
            assert nrm[0] * m[0] + nrm[1] * (m[2] - BODY_UP) + nrm[2] * m[1] > 0, (ids, nrm)
            b += fb
        return b

    def wake_faces():
        b = b''
        for i in range(NROW):
            a, c = nb + 2 * i, nb + 2 * (i + 1)
            ids = [a + 0, a + 1, c + 1, c + 0]
            u0, v0, u1, v1 = tile_rect(TILES[i])
            uv = [(u0, v0), (u1, v0), (u1, v1), (u0, v1)]
            P = [allV[k] for k in ids]   # 原始 x 前 上（同 wake_curve）
            n = 0
            for k in range(4):
                p, q = P[k], P[(k + 1) % 4]
                n += p[0] * q[1] - p[1] * q[0]
            if n > 0: ids, uv, P = ids[::-1], uv[::-1], P[::-1]
            fb = face_bytes(WFL, 0, ids, P, uv)
            assert struct.unpack_from('<hhh', fb, 5)[1] > 0
            b += fb
        return b

    def v82(V):
        return struct.pack('<BBHH', 0x82, 0, len(V), 0) + b''.join(struct.pack('<3h', *v) for v in V)

    E2 = b'\xE2\x00' + b'_WAKE.PIC'.ljust(14, b'\0')
    bf, wf = body_faces(), wake_faces()

    def layout(f0len):
        L = {}
        p = 0x41
        L['LOD'] = p; p += len(E2)
        L['F0'] = p; p += f0len
        L['ENT_W'] = p; L['VB'] = p + 6; p += len(v82(allV)) + len(bf) + len(wf) + 2
        L['ENT_N'] = p; p += len(v82(BV)) + len(bf) + 2
        L['EVAR'] = p; p += 4
        L['TR'] = p; p += len(trailer)
        L['SIG'] = p; p += len(SIG)
        L['TH'] = p; p += 6
        L['END'] = p
        return L

    VA = lambda off: 0x1000 + off

    def f0_src(L):
        rows = []
        for i in range(1, NROW + 1):
            for s in range(2):
                vb = L['VB'] + 6 * (nb + 2 * i + s) + 2          # 「前」欄位
                rows.append(f'mov eax, ecx\n imul eax, eax, {i * 1024 // NROW}\n sar eax, 10\n neg eax\n add eax, {F_TAIL}\n mov word ptr [{VA(vb)}], ax')
        return f"""
        pushfd
        pushad
        mov dword ptr [{VA(L['EVAR'])}], {VA(L['ENT_N'])}
        movzx eax, word ptr [0x580BEC]
        cmp ax, word ptr [0x553838]
        jae done
        mov esi, dword ptr [eax*4 + 0x553848]
        test esi, esi
        jz done
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2F]
        cmp eax, {30 * 256}
        jg done
        movzx ecx, word ptr [esi + 0xE8]
        shl ecx, 6
        mov eax, dword ptr [0x552928]
        sub eax, ecx
        and eax, 0x3FFFFF
        cmp eax, {120 * 256}
        jbe agek
        mov eax, {120 * 256}
    agek:
        mov edx, dword ptr [esi + 0x34]
        test edx, edx
        jns spdk
        neg edx
    spdk:
        sar edx, 8
        imul eax, edx
        sar eax, 8
        cmp eax, {LMAX}
        jle lenk
        mov eax, {LMAX}
    lenk:
        cmp eax, {LMIN}
        jl done
        mov ecx, eax
        {chr(10).join(rows)}
        mov dword ptr [{VA(L['EVAR'])}], {VA(L['ENT_W'])}
    done:
        popad
        popfd
        push dword ptr [{VA(L['EVAR'])}]
        push {VA(L['TH'])}
        ret
        """

    f0len = 0
    for _ in range(4):
        L = layout(f0len)
        code = asm(f0_src(L), VA(L['F0'] + 2))
        if len(code) + 2 == f0len: break
        f0len = len(code) + 2
    L = layout(f0len)
    x86 = asm(f0_src(L), VA(L['F0'] + 2))
    assert len(x86) + 2 == f0len

    c = bytearray(hdr)
    c += E2
    c += b'\xF0\x00' + x86
    assert len(c) == L['ENT_W']
    c += v82(allV) + bf + wf + b'\x00\x00'
    assert len(c) == L['ENT_N']
    c += v82(BV) + bf + b'\x00\x00'
    c += struct.pack('<I', VA(L['ENT_N']))
    c += trailer + SIG
    idfn, iat_off = idata_one()
    idata_va = (VA(len(c) + 6) + 0xFFF) // 0x1000 * 0x1000
    c += b'\xff\x25' + struct.pack('<I', idata_va + iat_off)
    assert len(c) == L['END']
    # 標頭 rel：F2 → 尾段、C8 / A6 → LOD
    struct.pack_into('<h', c, 0x10, L['TR'] - 0x12)
    struct.pack_into('<h', c, 0x39, L['LOD'] - 0x3b)
    struct.pack_into('<h', c, 0x3d, L['LOD'] - 0x41)
    # 重定位：x86 裡所有指向 CODE 的 dword + 跳板
    relocs = []
    lo, hi = VA(0), VA(L['END'])
    x0 = L['F0'] + 2
    for k in range(len(x86) - 3):
        v = struct.unpack_from('<I', x86, k)[0]
        if lo <= v < hi: relocs.append(VA(x0 + k))
    relocs.append(VA(L['EVAR'])); relocs.append(VA(L['TH'] + 2))
    out = build_pe(d0[:0x200], bytes(c), idfn, relocs, dosx)
    assert len(out) < 65536
    os.makedirs(outdir, exist_ok=True)
    for nm in (f'TORP_{ver}.SH', 'TORP.SH'):
        open(os.path.join(outdir, nm), 'wb').write(out)
    print('TORP', ver, len(out), 'bytes, verts', len(allV), 'relocs', len(relocs), {k: hex(v) for k, v in L.items()})
    return out, L


if __name__ == '__main__':
    build(sys.argv[1] if len(sys.argv) > 1 else '/tmp/torp', sys.argv[2] if len(sys.argv) > 2 else '1')

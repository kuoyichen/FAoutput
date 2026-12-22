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
RAISE = 7.0
HF, HU = -22.0, 12.0         # 抬起轉軸（翼根後緣）
FX, FU = 32.0, 10.5          # 折翼轉軸
RED = 161
# 右翼、左翼的面（CODE 位移），由 sh_flow 的高 LOD 面列表挑出（|x| >= 7、up 6..14、fwd -52..6 的機翼面）
WING_R = [0x2d1f, 0x4c00, 0x4bbb, 0x4bdb, 0x2cc1, 0x2ce4, 0x2cff, 0x2c8a, 0x2c9c, 0x2c65, 0x2bb6, 0x2bdb, 0x2c00, 0x2c25, 0x2c45]
WING_L = [0x5817, 0x57cd, 0x57f4, 0x5783, 0x57a4, 0x575a, 0x56cc, 0x562e, 0x5657, 0x5680, 0x56a3, 0x56ef, 0x5712, 0x5739]
# 機翼上另外畫的零件（前緣襟翼、後緣襟翼）：各自的 82（起始格 = 欄位/8），座標就是機身座標、沒有 C4
PARTS82 = [0x5c49, 0x5d52, 0x5e70, 0x5f94, 0x60be, 0x61dc, 0x62b5, 0x63eb]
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


def main():
    src, dst = sys.argv[1], sys.argv[2]
    FOLD = float(sys.argv[3]) if len(sys.argv) > 3 else 80.0
    d = bytearray(open(src, 'rb').read())
    from f18g_growler import grow_vas
    d = bytearray(grow_vas(d, 0x2000))      # 加長的 CODE 不能蓋到後面 .idata 的 VA（F8 的 CODE 原本到 VA 0x8000）
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); CB = code['va']
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    assert c[HDR48] == 0x48 and HDR48 + 4 + rd(c, HDR48 + 2, '<h')[0] == HI, 'header 48 not stock'
    assert c[BUF] == 0x82 and rd(c, BUF + 2, '<HH') == (368, 0)
    V = [list(rd(c, BUF + 6 + 6 * i, '<3h')) for i in range(368)]
    vaddr = lambda i: BUF + 6 + 6 * i
    for k, p in NEWV.items(): V[k] = list(p); struct.pack_into('<3h', c, vaddr(k), *p)
    # 這些面要整個搬到紅面區塊後面（跳板蓋掉原位置），之後平面資料的位址改成新位置
    WR = [face(c, o) for o in WING_R]; WL = [face(c, o) for o in WING_L]
    W = set(i for f in WR + WL for i in f['idx'])
    side = {i: (1 if V[i][0] > 0 else -1) for i in W}

    def pose(i, s):
        """s = 0..4 關鍵格：0 抬起、1 放平、2..4 折 1/3、2/3、全"""
        if i not in W or s == 1: return tuple(V[i])
        return pose_xyz(V[i], side[i], s)

    def pose_xyz(P, sx, s):
        x, f, u = P
        if s == 1: return (x, f, u)
        if s == 0:
            a = math.radians(RAISE); df, du = f - HF, u - HU
            return (x, HF + df * math.cos(a) - du * math.sin(a), HU + df * math.sin(a) + du * math.cos(a))
        if abs(x) <= FX + 0.2: return (x, f, u)
        a = math.radians(FOLD * (s - 1) / 3); dx, du = x - sx * FX, u - FU
        if sx > 0: return (sx * FX + dx * math.cos(a) - du * math.sin(a), f, FU + dx * math.sin(a) + du * math.cos(a))
        return (sx * FX + dx * math.cos(a) + du * math.sin(a), f, FU - dx * math.sin(a) + du * math.cos(a))

    words, bytes_ = [], []          # (CODE 位移, [5 個關鍵值])
    for i in sorted(W):
        K = [pose(i, s) for s in range(5)]
        for a in range(3):
            vals = [round(k[a]) for k in K]
            if len(set(vals)) > 1: words.append((vaddr(i) + 2 * a, vals))
    # 平面：所有用到會動的點的面（機翼 + 共用點的機身面）
    from_flow = sorted(set(WING_R + WING_L))
    allfaces = []
    o = 0
    # 找出高 LOD 裡所有引用 W 點的面：掃描 FC 記錄（用 sh_flow 的列表較準；這裡掃 HI..tail 能完整解析的 FC）
    import json, subprocess
    js = subprocess.run(['node', os.path.join(os.path.dirname(os.path.abspath(__file__)), 'faces.cjs'), src], capture_output=True, text=True, check=True).stdout
    offs = [f for f in json.loads(js) if any(s is not None and s[0] == 0 and s[1] in W for s in f['src'])]
    for fo in offs:
        f = face(c, fo['o'])
        if not f['pl']: continue
        q, bp = f['pl']
        stock_n = list(rd(c, q, '<3h')); stock_p = list(rd(c, q + 6, '<3b' if bp else '<3h'))
        PK = [normal_point([pose(i, s) for i in f['idx']], bp) for s in range(5)]
        for a in range(3):
            vals = [round(stock_n[a] + PK[s][0][a] - PK[1][0][a]) for s in range(5)]
            vals = [max(-32767, min(32767, v)) for v in vals]
            if len(set(vals)) > 1: words.append((q + 2 * a, vals))
            pv = [round(stock_p[a] + PK[s][1][a] - PK[1][1][a]) for s in range(5)]
            if len(set(pv)) > 1:
                if bp: bytes_.append((q + 6 + a, [max(-128, min(127, v)) for v in pv]))
                else: words.append((q + 6 + 2 * a, pv))
    # 機翼零件：頂點 + 之後到 1E 為止的面
    for pb in PARTS82:
        assert c[pb] == 0x82
        n, st8 = rd(c, pb + 2, '<HH'); st = st8 // 8
        PV = [rd(c, pb + 6 + 6 * j, '<3h') for j in range(n)]
        PS = [1 if P[0] > 0 else -1 for P in PV]
        for j in range(n):
            K = [pose_xyz(PV[j], PS[j], t) for t in range(5)]
            for a in range(3):
                vals = [round(k[a]) for k in K]
                if len(set(vals)) > 1: words.append((pb + 6 + 6 * j + 2 * a, vals))
        q = pb + 6 + 6 * n
        while c[q] in (0xFC, 0xF6):
            if c[q] == 0xF6: q += 7; continue          # 頂點法向量（Gouraud），不改
            f = face(c, q); q = f['end']
            if not f['pl']: continue
            pq, bp = f['pl']
            stock_n = list(rd(c, pq, '<3h')); stock_p = list(rd(c, pq + 6, '<3b' if bp else '<3h'))
            PK = [normal_point([pose_xyz(PV[i - st], PS[i - st], t) for i in f['idx']], bp) for t in range(5)]
            for a in range(3):
                vals = [max(-32767, min(32767, round(stock_n[a] + PK[t][0][a] - PK[1][0][a]))) for t in range(5)]
                if len(set(vals)) > 1: words.append((pq + 2 * a, vals))
                pv = [round(stock_p[a] + PK[t][1][a] - PK[1][1][a]) for t in range(5)]
                if len(set(pv)) > 1:
                    if bp: bytes_.append((pq + 6 + a, [max(-128, min(127, v)) for v in pv]))
                    else: words.append((pq + 6 + 2 * a, pv))
        assert c[q] == 0x1E, hex(q)
    # 紅面
    redR = face_bytes(0x261, RED, [A_R, LE_R, H_R], [V[A_R], pose(LE_R, 0), V[H_R]])
    nR = normal_point([V[A_R], pose(LE_R, 0), V[H_R]], True)[0]
    if nR[0] < 0: redR = face_bytes(0x261, RED, [H_R, LE_R, A_R], [V[H_R], pose(LE_R, 0), V[A_R]])
    triL = [84, LE_L, 87]
    redL = face_bytes(0x261, RED, triL, [V[84], pose(LE_L, 0), V[87]])
    if normal_point([V[84], pose(LE_L, 0), V[87]], True)[0][0] > 0: redL = face_bytes(0x261, RED, triL[::-1], [V[87], pose(LE_L, 0), V[84]])
    fp = [84, 85, 86, 87]
    footL = face_bytes(0x261, RED, fp, [V[i] for i in fp])
    if normal_point([V[i] for i in fp], True)[0][1] < 0: footL = face_bytes(0x261, RED, fp[::-1], [V[i] for i in fp[::-1]])
    RB = {'R': [redR], 'L': [redL, footL]}

    # ---- 新區塊 ----
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    thunk = None
    for i in range(len(c) - 11):     # 原檔 F0 結尾的 push do_start_interp
        if c[i] == 0x68 and c[i + 5] == 0x68 and c[i + 10] == 0xC3:
            t = rd(c, i + 6, '<I')[0] - CB
            if t >= tail: thunk = t; break
    assert thunk
    NW, NB = len(words), len(bytes_)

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
    lay = dict(nx=0, st=0, rbR=0, rbL=0, lenR=0, lenL=0, tw=0, tb=0, nb2=0)
    for it in range(4):
        x = build(0, lay)
        callat = x.find(bytes.fromhex('e800000000')); lay['nx'] = 2 + callat + 5
        pos = 2 + len(x)
        lay['nb2'] = pos; pos += 4
        lay['tw'] = pos; pos += 12 * NW
        lay['tb'] = pos; pos += 7 * NB
        lay['st'] = pos; pos += 32 * 8
        lay['rbR'] = pos; lay['lenR'] = sum(len(b) for b in RB['R'])
        pos += 3 + lay['lenR'] + (WR_host := face(c, HOST['R']))['end'] - HOST['R'] + 3
        lay['rbL'] = pos; lay['lenL'] = sum(len(b) for b in RB['L'])
        pos += 3 + lay['lenL'] + face(c, HOST['L'])['end'] - HOST['L'] + 3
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
    def remap(off):
        for h, (cp, ln) in host_copy.items():
            if h <= off < h + ln: return tail + cp + (off - h)
        return off
    tw = bytearray()
    for off, vals in words: tw += struct.pack('<h5h', remap(off) - tail, *vals)
    tb = bytearray()
    for off, vals in bytes_: tb += struct.pack('<h5b', remap(off) - tail, *vals)
    blk += tw + tb + bytes(32 * 8) + rb_bytes
    assert len(blk) == total, (len(blk), total)
    # 跳板：主機面開頭 → RB
    for sd in 'RL':
        h = HOST[sd]; c[h:h + 3] = b'\x38' + struct.pack('<h', tail + lay['rb' + sd] - (h + 3))
    # 標頭 48 → 新區塊（F0）
    struct.pack_into('<h', c, HDR48 + 2, tail - (HDR48 + 4))
    pushes = [i for i in range(len(blk) - 5) if blk[i] == 0x68 and rd(blk, i + 1, '<I')[0] in (CB + tail + lay['nb2'], CB + thunk + total)]
    assert len(pushes) == 2, pushes
    d[code['ro']:code['ro'] + code['vs']] = c
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk), extra_relocs=[p + 1 for p in pushes])
    _, _, s2 = pe_sections(out); c2 = next(x for x in s2 if x['name'] == 'CODE')
    assert c2['va'] + max(c2['vs'], c2['rs']) <= min(x['va'] for x in s2 if x['va'] > c2['va']), 'CODE overlaps the next section VA: grow_vas more'
    open(dst, 'wb').write(out)
    print(dst, len(out), 'block', len(blk), 'words', NW, 'bytes', NB, 'W', len(W), 'fold', FOLD)


if __name__ == '__main__':
    main()

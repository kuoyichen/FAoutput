#!/usr/bin/env python3
"""F-14 / F-18 3D 起落架的支柱、斜撐貼上原廠起落架貼圖（Kuoyi 2026-12-23：「起落架能否用原廠貼圖，用 F8 作法」）。

f14_gear.py / f18_gear.py 做的支柱是方管，側面原本整面貼同一小塊圓筒貼圖（F14 (206-212, 110-116)、
F18 (122-130, 29-39)，拉滿整條支柱）。這支程式只改這些面的 UV（位元組數不變，檔案大小不變；F14 已經 65,024，
不能再長）：每一面沿支柱長度貼原廠起落架圖裡的支柱那一條（上端 → 上、下端 → 下），端蓋貼中段一小塊。
貼圖條都是原廠 PIC 裡還在的原圖、全段不透明的那幾欄：
  F14 主輪：正視圖支柱 u232-235 v127→89；前輪：正視圖支柱 u90-92 v51→15
  F18 主輪：側視圖支柱 u123-129 v57→8；前輪：正視圖支柱 u183-185 v89→37
F14 的斜撐是單色面（色號 148），沒有 UV，要加 UV 檔案會超過 64K，所以不動。
全系列（Kuoyi 2026-12-23「依據此修改 F14 F18 全系列」）：
  F14   = F14 F14B FIR FBC（貼圖位置同 _F14.PIC）
  F14X  = F14J F14S F14W：PIC 原主輪支柱那條被別的圖蓋掉了，把 _F14.PIC 那條（4x39）複製到透明區 u249-252 v2-40（不可放進 sh_ab_flame 的火焰畫格）
          （要同時給 輸入.PIC 輸出.PIC）
  F18   = F18 F18F F18G F18U（644 高的 PIC）
  F18S  = F18C F18E F18M F18T（621 高的 PIC，圖往右移：主輪 u162-168、前輪 u197-199 v79→27、舊圓筒 u161-169）
用法：python3 gear_strip_uv.py F14|F14X|F18|F18S 輸入.SH 輸出.SH [輸入.PIC 輸出.PIC]
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections

PROF = {
    'F14': dict(OLD=((206, 116), (212, 116), (212, 110), (206, 110)), ORDER='LRN',
                MAIN=(232, 235, 127, 89), NOSE=(90, 92, 51, 15)),
    'F18': dict(OLD=((122, 39), (130, 39), (130, 29), (122, 29)), ORDER='RLN',
                MAIN=(123, 129, 57, 8), NOSE=(183, 185, 89, 37)),
    'F18S': dict(OLD=((161, 39), (169, 39), (169, 29), (161, 29)), ORDER='RLN',
                 MAIN=(162, 168, 57, 8), NOSE=(197, 199, 79, 27)),
}
# 2026-12-23 Kuoyi（F14S 後燃器下方一條線）：u183-186 v2-40 在火焰畫格 (184,0,41x61) 裡，改放 u249-252（UV、火焰格都沒用到的透明區）
PROF['F14X'] = dict(PROF['F14'], MAIN=(249, 252, 40, 2),
                    COPY=('_F14.PIC', (232, 235, 127, 89)))
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')


def pic_rows(b):
    fmt, w, h, po = struct.unpack_from('<HIII', b, 0)
    assert fmt == 0, 'only raw PIC'
    return w, h, po


def copy_strip(P, src_pic, dst_pic):
    """F14X: copy the stock main-strut strip of _F14.PIC into the transparent area of this PIC (v from the bottom row)"""
    name, (su0, su1, svt, svb) = P['COPY']
    du0, du1, dvt, dvb = P['MAIN']
    s = open(os.path.join(REPO, 'PIC', name), 'rb').read(); d = bytearray(open(src_pic, 'rb').read())
    sw, sh, sp = pic_rows(s); dw, dh, dp = pic_rows(d)
    for k in range(svt - svb + 1):
        for j in range(su1 - su0 + 1):
            o = dp + (dh - 1 - (dvb + k)) * dw + du0 + j
            assert d[o] == 255, 'target area not transparent'
            d[o] = s[sp + (sh - 1 - (svb + k)) * sw + su0 + j]
    open(dst_pic, 'wb').write(d)
    print(f'PIC: {name} 支柱圖複製到 u{du0}-{du1} v{dvb}-{dvt} -> {dst_pic}')
BASE = 594


def main():
    prof, src, dst = sys.argv[1:4]
    P = PROF[prof]
    if 'COPY' in P:
        assert len(sys.argv) == 6, 'F14X needs 輸入.PIC 輸出.PIC'
        copy_strip(P, sys.argv[4], sys.argv[5])
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
    c = d[ro:ro + code['vs']]
    old = set(P['OLD'])
    # 起落架零件的 82（槽 594 起）
    loads = []
    for p in range(0, len(c) - 6):
        if c[p] == 0x82 and c[p + 1] == 0:
            n, t = struct.unpack_from('<HH', c, p + 2)
            if t == BASE * 8 and 8 <= n <= 74:
                loads.append((p, [struct.unpack_from('<3h', c, p + 6 + 6 * i) for i in range(n)]))
    assert len(loads) == 3, [hex(p) for p, _ in loads]
    n_done = 0
    for p in range(len(c) - 31):
        if c[p] != 0xFC or struct.unpack_from('<H', c, p + 1)[0] != 0x75C: continue
        q = p + 5 + 6 + 3
        if c[q] != 4: continue
        idx = struct.unpack_from('<4H', c, q + 1); uvp = q + 9
        uv = [tuple(c[uvp + 2 * i:uvp + 2 * i + 2]) for i in range(4)]
        if set(uv) != old: continue
        k = max(i for i, (lp, _) in enumerate(loads) if lp < p)
        V = loads[k][1]
        if any(not 0 <= i - BASE < len(V) for i in idx): continue
        X = [V[i - BASE] for i in idx]
        side = P['ORDER'][k]
        u0, u1, vt, vb = P['NOSE'] if side == 'N' else P['MAIN']
        L = lambda a, b: sum((X[a][j] - X[b][j]) ** 2 for j in range(3)) ** 0.5
        e = [L(0, 1), L(1, 2), L(2, 3), L(3, 0)]
        if max(e) <= 3.5:                                   # 端蓋：中段一小塊
            vm = (vt + vb) // 2
            new = [(u0, vm + 1), (u1, vm + 1), (u1, vm - 1), (u0, vm - 1)]
        else:
            ends = ((0, 1), (2, 3)) if e[0] + e[2] < e[1] + e[3] else ((1, 2), (3, 0))
            up = [sum(X[i][2] for i in pr) / 2 for pr in ends]
            top, bot = (ends[0], ends[1]) if up[0] >= up[1] else (ends[1], ends[0])
            new = [None] * 4
            new[top[0]], new[top[1]] = (u0, vt), (u1, vt)
            # 下端：top[0] 的鄰點（索引差 1 或 3）用同一個 u
            a, b = bot
            if (top[0] - a) % 4 in (1, 3): new[a], new[b] = (u0, vb), (u1, vb)
            else: new[a], new[b] = (u1, vb), (u0, vb)
        for i, (u, v) in enumerate(new):
            d[ro + uvp + 2 * i] = u; d[ro + uvp + 2 * i + 1] = v
        n_done += 1
    open(dst, 'wb').write(d)
    assert n_done, 'no strut faces found (wrong profile?)'
    print(f'{prof}: {n_done} 面改貼原廠起落架貼圖 -> {dst}')


if __name__ == '__main__':
    main()

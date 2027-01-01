#!/usr/bin/env python3
"""YAMATO.NT 1945：從原廠 IOWA.NT 改名稱 / 形狀 / 武器。14 個掛點（數量不變，OBJ 大小字不用改）。
規則：只有 T1 主砲是主武器（$c，旗標 0x2 清掉），其他武器全部次要（$e / $a）。
座標 = 公尺 x 10（vu x 4）；x 右舷、上、前。
用法：python3 yamato_nt.py 原廠IOWA.NT 輸出YAMATO.NT"""
import sys, re, os
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__))]
import yamato_geom as G

def w(v): return int(round(v * 10))

def hps():
    H = []
    TU = G.TUR['trun'][1]
    for k, T in enumerate(G.TURRETS):                      # 46 cm 三聯（M109 = 大砲替身，非原廠 JT，跟船一起給）
        hd = 32760 if T['stow'] == 180 else 0
        H.append(('$e', 0, w(T['zr'] + TU), w(T['f']), hd, 0, 27300, 8190, 'M109.JT', 2000, T['name'] + ' 46cm'))
    for T in G.SEC3:                                       # 15.5 cm 三聯
        hd = 32760 if T['stow'] == 180 else 0
        H.append(('$a', 0, w(T['zr'] + G.TUR15['trun'][1]), w(T['f']), hd, 0, 27300, 12000, 'C_105.JT', 1500, T['name'] + ' 15.5cm'))
    S = {s['name']: s for s in G.sec_mounts()}
    for nm in ('H1S', 'H1P'):                 # 12.7 cm 高角砲（對空）
        s = S[nm]
        H.append(('$a', w(s['x']), w(s['z0'] + G.SEC['base'] + G.SEC['trun'][1]), w(s['f']), 16380 if s['x'] > 0 else 49140, 0,
                  16380, 16380, 'KS19.JT', 1500, nm + ' 12.7cm HA'))
    for f, x, z in (G.AA25[0], G.AA25[2]):                  # 25 mm 三聯
        z = G.zd(f) if z is None else z
        for sg in (1, -1):
            H.append(('$a', w(sg * x), w(z + 1.0), w(f), 16380 if sg > 0 else 49140, 0, 16380, 16380, 'M1939.JT', 2000, '25mm triple'))
    H.append(('$a', 0, w(G.TURRETS[2]['zr'] + G.TUR['h'] + 1.0), w(G.TURRETS[2]['f']), 32760, 0, 16380, 16380, '20MM_4.JT', 2000, '25mm on T3'))
    # v3：FA 的 AI 依「唯一主武器」JT 的旗標決定打什麼：M109 只有 Can damage ground（v1 只打船），KS19 只有 Can damage
    # planes（v2 只打飛機）。C_105 兩個都有（PROJ flags 0x770c4 bit16+17）→ 當唯一主武器、放第一個掛點；其他全部次要。
    k = next(i for i, h in enumerate(H) if h[8] == 'C_105.JT')
    pk = H.pop(k); H.insert(0, ('$8',) + pk[1:])
    H += [('$8', 0, 0, 0, 0, 0, 0, 0, 'VIS360.SEE', 1, 'visual'), ('$8', 0, 0, 0, 0, 0, 0, 0, 'TU160R.SEE', 1, 'radar')]
    return H

def main(src_p, dst_p):
    H = hps()
    assert len(H) == 14
    assert sum(1 for h in H if h[8].endswith('.JT') and not (int(h[0][1:], 16) & 2)) == 1, '必須剛好一個主武器'
    s = open(src_p, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    assert '    byte 14\n\tptr hards' in s
    for a_, b_ in (('string "Iowa"', 'string "Yamato"'), ('string "Iowa Class BB (1984)"', 'string "Yamato Class BB (1945)"'),
                   ('string "IOWA.NT"', 'string "YAMATO.NT"'), ('string "iowa.SH"', 'string "yamato.SH"')):
        assert a_ in s, a_
        s = s.replace(a_, b_, 1)
    s = s.replace('    dword 1984\n', '    dword 1945\n', 1)
    a = s.index(':hards\n'); b = s.index(':ot_names')
    out = [':hards']
    for k, (fl, x, up, fw, sh, sp, lh, lp, jt, q, note) in enumerate(H):
        out += [f';-------- hardpoint {k} {note}', f'    word {fl}', f'    word {x}', f'    word {up}', f'    word {fw}', f'    word {sh}',
                f'    word {sp}', f'    word {lh}', f'    word {lp}', f'\tptr defaultTypeName{k}', '    byte 0', f'    word {q}', '    byte 0']
    s = s[:a] + '\n'.join(out) + '\n' + s[b:]
    for k, h in enumerate(H):
        s, n = re.subn(rf'(:defaultTypeName{k}\n\tstring ")[^"]*(")', rf'\g<1>{h[8]}\g<2>', s)
        assert n == 1, k
    open(dst_p, 'wb').write(s.replace('\n', '\r\n').encode('latin-1'))
    for k, h in enumerate(H): print(k, h[0], h[1:4], h[8], h[10])

if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    main(*sys.argv[1:])

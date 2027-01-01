#!/usr/bin/env python3
"""二戰航艦 NT：從 ESSE.NT（$c8331 _CARRIERProc、攔截索）改外形/名稱/武器（shok_nt.py 一般化）。
規則（Kuoyi 2026-12-09）：只有一個主武器 $8（hp0），其餘武器 $a；感測器 VIS360OL + TU160R；掛點 ≤ 15（OBJ 大小字不用改，不足補空）。
用法：python3 cv_nt.py <ship> ESSE.NT 輸出.NT"""
import sys, re, os, importlib
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [_HERE, os.path.join(_HERE, '..', 'invincible')]
from nt_eye import set_eye

def main(ship, src_p, dst_p):
    S = importlib.import_module('ships.' + ship.lower())
    H = [(fl, x, up, fw, sh, 0, 16380, 16380, jt, 32767, note) for fl, x, up, fw, sh, jt, note in S.NT_HP]
    H += [('$8', 0, 0, 0, 0, 0, 0, 0, 'VIS360OL.SEE', 1, 'visual'), ('$8', 0, 0, 0, 0, 0, 0, 0, 'TU160R.SEE', 1, 'radar')]
    # Kuoyi 2026-12-16（IOWA/YAMATO 測試成功）：唯一主武器必須能打飛機也能打船（JT PROJ bit16+17），
    # KS19 只打飛機 → 主武器改成第一個雙用途武器（40mm/25mm/20mm），其他全部 $a。
    DUAL = ('M1939.JT', '20MM_4.JT', 'C_105.JT', 'PHALANX.JT', 'AAA30.JT', 'T30_1.JT')
    H = [(('$a' if h[0] == '$8' and h[8].endswith('.JT') else h[0]),) + h[1:10] + (h[10].replace(' (primary)', ''),) for h in H]
    k = next(i for i, h in enumerate(H) if h[8].upper() in DUAL)
    H[k] = ('$8',) + H[k][1:10] + (H[k][10] + ' (primary)',)
    assert len(H) == 15, f"需要 15 個掛點（OBJ 大小字照 ESSE），現在 {len(H)}"
    assert sum(1 for h in H if h[0] == '$8' and h[8].endswith('.JT')) == 1, '必須剛好一個主武器'
    s = open(src_p, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    assert s.count('string "essex.SH"') == 1 and '    byte 15\n\tptr hards' in s
    s = s.replace('string "essex.SH"', f'string "{S.NAME.lower()}.SH"').replace('string "ESSE.NT"', f'string "{S.NAME}.NT"')
    s = s.replace('string "Essex Class CV"', f'string "{S.NT_LONG}"').replace('string "Essex"', f'string "{S.NT_NAME}"')
    a = s.index(':hards\n'); b = s.index(':ot_names')
    hp = [':hards']
    for k, (fl, x, up, fw, sh, sp, lh, lp, jt, q, note) in enumerate(H):
        hp += [f';-------- hardpoint {k} {note}', f'    word {fl}', f'    word {x}', f'    word {up}', f'    word {fw}', f'    word {sh}',
               f'    word {sp}', f'    word {lh}', f'    word {lp}', f'\tptr defaultTypeName{k}', '    byte 0', f'    word {q}', '    byte 0']
    s = s[:a] + '\n'.join(hp) + '\n' + s[b:]
    for k, h in enumerate(H):
        s, n = re.subn(rf'(:defaultTypeName{k}\n\tstring ")[^"]*(")', rf'\g<1>{h[8]}\g<2>', s)
        assert n == 1, k
    t = set_eye(s.replace('\n', '\r\n'), *S.NT_EYE)
    open(dst_p, 'wb').write(t.encode('latin-1'))
    for k, h in enumerate(H): print(k, h[0], h[8], h[10])

if __name__ == '__main__':
    if len(sys.argv) != 4: sys.exit(__doc__)
    main(*sys.argv[1:])

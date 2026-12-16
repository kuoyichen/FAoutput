#!/usr/bin/env python3
"""潛艇 NT（伊58、U-boat VIIC）：從 NT/BALAO.NT 改（5 個掛點不變 → OBJ 大小字不用動）。
潛艇照 BALAO 例外：唯一主武器 = 艏魚雷 MK14（$8），其他副武器（$a）。座標 = SH 單位 × 4（x、上、前）。
用法：python3 sub_nt.py i58|uboat OUTDIR [VER]"""
import os, sys, re
REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..'))
SUBS = {
    'i58': dict(name='I58', short='I-58', long='I-58 (Type B3 SS, 1945)', year=1945, hp=500, spd=40, hards=[
        ('$8', 0, 8, 540, 0, 0, 16380, 1, 'MK14.JT', 19, 'bow tubes x6 (primary)'),
        ('$a', 0, 36, -240, 0, 0, 8190, 1, 'MK14.JT', 4, 'kaiten (aft deck)'),
        ('$a', 0, 76, -40, 32760, 0, 27300, 16380, 'M1939.JT', 32767, '25mm twin (tower)'),
        ('$a', 0, 40, 264, 0, 0, 27300, 16380, 'M1939.JT', 32767, '25mm twin (fwd deck)'),
        ('$8', 0, 0, 0, 0, 0, 0, 0, 'VIS360.SEE', 1, 'visual')]),
    'uboat': dict(name='UBOAT', short='U-boat VIIC', long='Type VIIC U-boat (1941)', year=1941, hp=350, spd=30, hards=[
        ('$8', 0, 8, 330, 0, 0, 16380, 1, 'MK14.JT', 11, 'bow tubes x4 (primary)'),
        ('$a', 0, 8, -330, 32760, 0, 8190, 1, 'MK14.JT', 3, 'stern tube'),
        ('$a', 0, 32, 80, 0, 0, 27300, 8190, 'C_105.JT', 220, '8.8cm SK C/35'),
        ('$a', 0, 60, -40, 32760, 0, 27300, 16380, '20MM_4.JT', 32767, '20mm (Wintergarten)'),
        ('$8', 0, 0, 0, 0, 0, 0, 0, 'VIS360.SEE', 1, 'visual')]),
}


def main(key, out, ver='1'):
    S = SUBS[key]
    s = open(os.path.join(REPO, 'NT', 'BALAO.NT'), 'rb').read().decode('latin-1').replace('\r\n', '\n')
    assert s.count(';-------- hardpoint') == 5
    s = s.replace('    dword 1943\n', f'    dword {S["year"]}\n', 1)
    a = s.index('general info'); b = s.index('movement info')
    g = s[a:b].split('\n'); fi = [i for i, l in enumerate(g) if re.match(r'\s+(byte|word|dword|ptr)', l)]
    assert g[fi[27]].strip() == 'word 400'; g[fi[27]] = f'    word {S["hp"]}'
    s = s[:a] + '\n'.join(g) + s[b:]
    s = re.sub(r'(movement info.*?)    word 34\n    word 34\n', lambda m: m.group(1) + f'    word {S["spd"]}\n    word {S["spd"]}\n', s, count=1, flags=re.S)
    a = s.index(':hards\n'); b = s.index(':ot_names')
    out_ = [':hards']
    for k, (fl, x, up, fw, sh, sp, lh, lp, jt, q, note) in enumerate(S['hards']):
        out_ += [f';-------- hardpoint {k} {note}', f'    word {fl}', f'    word {x}', f'    word {up}', f'    word {fw}', f'    word {sh}',
                 f'    word {sp}', f'    word {lh}', f'    word {lp}', f'\tptr defaultTypeName{k}', '    byte 0', f'    word {q}', '    byte 0']
    s = s[:a] + '\n'.join(out_) + '\n' + s[b:]
    s = s.replace('string "Balao"', f'string "{S["short"]}"').replace('string "Balao Class SS (USS Archerfish)"', f'string "{S["long"]}"')
    s = s.replace('string "BALAO.NT"', f'string "{S["name"]}.NT"').replace('string "balao.SH"', f'string "{S["name"]}.SH"')
    for k, h in enumerate(S['hards']):
        s, n = re.subn(rf'(:defaultTypeName{k}\n\tstring ")[^"]*(")', rf'\g<1>{h[8]}\g<2>', s); assert n == 1
    os.makedirs(out, exist_ok=True)
    for nm in (f'{S["name"]}_{ver}.NT', f'{S["name"]}.NT'):
        open(os.path.join(out, nm), 'wb').write(s.replace('\n', '\r\n').encode('latin-1'))
    print(S['name'], 'NT ok')


if __name__ == '__main__':
    if len(sys.argv) < 3: sys.exit(__doc__)
    main(*sys.argv[1:])

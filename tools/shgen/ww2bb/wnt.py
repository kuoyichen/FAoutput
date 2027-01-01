#!/usr/bin/env python3
"""通用 NT 產生器（wgeom 船）：拿原廠同類 NT 當底，依船的 MOUNTS / SS 的 aa、tt 位置重寫掛點。
船檔的 NT = dict(base='FLETCH', short='Fletcher', long='Fletcher Class DD (1943)', year=1943, hp=None,
                 types={'g5': ('C_105.JT', 1500, '5in/38')}, aa=('M1939.JT', 2000, '40mm'), tt=('MK14.JT', 10, 'TT'),
                 extra=[(f, x, z, JT, qty, note)], see=('VIS360.SEE', 'TU160R.SEE'))
規則：剛好一個主武器 = 第一個「能打飛機也能打船」的 JT（$8），其他全部次要（$a；M109 照 IOWA 用 $e）。
掛點數 <= 15（原廠最多 15）；aa 太多就挑分散的。座標 = 公尺 x 10；x 右舷、上、前。
OBJ 大小字 +24 / +17 每個掛點。
用法：BB_GEOM=wships.fletch python3 wnt.py 輸出.NT"""
import os, sys, re, importlib
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path[:0] = [HERE, os.path.join(REPO, 'tools')]
import nt_check

G = importlib.import_module(os.environ['BB_GEOM'])
MAXHP = 15


def w(v): return int(round(v * 10))


def dual(jt):
    f = nt_check.jt_proj_flags(jt)
    return f is not None and f & 0x30000 == 0x30000


def hps():
    S = G.NT; H = []
    TU = {}
    for name, typ, f, x, z0, zr, stow, arc, kind in G.MOUNTS:
        if typ not in S['types']: continue
        if 'only' in S and name not in S['only']: continue       # 掛點上限 15：只放列出的砲座
        jt, q, note = S['types'][typ]
        T = G.TYPES[typ]; tz = zr + T['trun'][1]
        if abs(x) < 0.5:
            hd = 32760 if stow == 180 else 0
            H.append(['$a', w(x), w(tz), w(f), hd, 0, 27300, 8190 if not dual(jt) else 16380, jt, q, f'{name} {note}'])
        else:
            H.append(['$a', w(x), w(tz), w(f), 16380 if x > 0 else 49140, 0, 16380, 16380, jt, q, f'{name} {note}'])
    aa = [s for s in G.SS if s[0] == 'aa']
    tt = [s for s in G.SS if s[0] == 'tt']
    ex = list(S.get('extra', []))
    nsee = len(S.get('see', ('VIS360.SEE', 'TU160R.SEE')))
    room = MAXHP - nsee - len(H) - (len(tt) if 'tt' in S else 0) - len(ex)
    if 'aa' in S and aa and room > 0:
        if len(aa) > room:                                           # 均勻挑
            idx = sorted({round(i * (len(aa) - 1) / max(room - 1, 1)) for i in range(room)})
            aa = [aa[i] for i in idx]
        jt, q, note = S['aa']
        for s in aa:
            f, x, z = s[1], s[2], s[3]
            H.append(['$a', w(x), w(z + 1.0), w(f), 16380 if x > 0 else (49140 if x < 0 else 0), 0, 16380 if x else 32760, 16380, jt, q, note])
    if 'tt' in S:
        jt, q, note = S['tt']
        for s in tt:
            f, x, z = s[1], s[2], s[3]
            H.append(['$a', w(x), w(z + 0.8), w(f), 16380, 0, 16380, 4000, jt, q, note])
    for f, x, z, jt, q, note in ex:
        H.append(['$a', w(x), w(z), w(f), 0, 0, 32760, 16380, jt, q, note])
    for h in H:
        if h[8] == 'M109.JT': h[0] = '$e'
    k = next(i for i, h in enumerate(H) if dual(h[8]))                 # 唯一主武器 → 第一個掛點
    pk = H.pop(k); pk[0] = '$8'; pk[10] += ' (primary)'; H.insert(0, pk)
    for se in S.get('see', ('VIS360.SEE', 'TU160R.SEE')):
        H.append(['$8', 0, 0, 0, 0, 0, 0, 0, se, 1, se.split('.')[0].lower()])
    assert len(H) <= MAXHP, len(H)
    return H


def main(dst_p):
    S = G.NT; H = hps()
    src = os.path.join(REPO, 'NT', S['base'] + '.NT')
    s = open(src, 'rb').read().decode('latin-1').replace('\r\n', '\n')
    n0 = len(re.findall(r';-------- hardpoint', s))
    m = re.search(r'    byte (\d+)\n\tptr hards', s); assert int(m.group(1)) == n0
    s = s[:m.start()] + f'    byte {len(H)}\n\tptr hards' + s[m.end():]
    L = s.split('\n'); gi = next(i for i, l in enumerate(L) if 'general info' in l)
    ws = [i for i in range(gi, gi + 12) if L[i].startswith('    word')][:2]
    for i, d in zip(ws, (24, 17)):
        L[i] = f'    word {int(L[i].split()[1]) + d * (len(H) - n0)}'
    s = '\n'.join(L)
    # 年份、HP（OBJ 19 / 27）
    a = s.index('general info'); b = s.index('movement info')
    gl = s[a:b].split('\n'); fi = [i for i, l in enumerate(gl) if re.match(r'\s+(byte|word|dword|ptr)', l)]
    gl[fi[19]] = f'    dword {S["year"]}'
    if S.get('hp'): gl[fi[27]] = f'    word {S["hp"]}'
    s = s[:a] + '\n'.join(gl) + s[b:]
    a = s.index(':hards\n'); b = s.index(':ot_names')
    out = [':hards']
    for k, (fl, x, up, fw, sh, sp, lh, lp, jt, q, note) in enumerate(H):
        out += [f';-------- hardpoint {k} {note}', f'    word {fl}', f'    word {x}', f'    word {up}', f'    word {fw}', f'    word {sh}',
                f'    word {sp}', f'    word {lh}', f'    word {lp}', f'\tptr defaultTypeName{k}', '    byte 0', f'    word {q}', '    byte 0']
    s = s[:a] + '\n'.join(out) + '\n' + s[b:]
    # 名字 + shape + defaultTypeName 表
    on = s.index(':ot_names\n'); sh = s.index(':shape\n')
    s = s[:on] + f':ot_names\n\tstring "{S["short"]}"\n\tstring "{S["long"]}"\n\tstring "{os.path.basename(S.get("ntname", dst_p)).upper()}"\n' + s[sh:]
    s = re.sub(r'(:shape\n\tstring ")[^"]*(")', rf'\g<1>{G.NAME}.SH\g<2>', s)
    d0 = s.index(':defaultTypeName0'); e = s.rindex('\tend')
    s = s[:d0] + ''.join(f':defaultTypeName{k}\n\tstring "{h[8]}"\n' for k, h in enumerate(H)) + s[e:]
    open(dst_p, 'wb').write(s.replace('\n', '\r\n').encode('latin-1'))
    for k, h in enumerate(H): print(k, h[0], h[1:4], h[8], h[10])


if __name__ == '__main__':
    if len(sys.argv) != 2: sys.exit(__doc__)
    main(sys.argv[1])

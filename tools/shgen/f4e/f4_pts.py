#!/usr/bin/env python3
"""Repo F-4 PTs -> new F-4 shapes (Kuoyi 2026-12-25: long nose USAF types on the F-4E shape, short nose types on F-4J).
The new SHs draw stores per station of Kuoyi's PT v3 (repo PT/F4J.PT), so every PT gets v3's hardpoint list and its default
stores; the F-4E/F types also get the M61 hardpoint of F4E_1.PT (hp10 $1008 (0,-12,99) x639).  Everything else (flight
data, envelope, names, sounds) stays the PT's own; only the shape name and the hardpoint count byte change.
Usage: python3 f4_pts.py REPO_PT_DIR OUT_DIR"""
import os, re, sys

SHAPE = {'F4.PT': ('f4eg.SH', False),   # F-4G Wild Weasel: long nose, no gun (APR-38 fairing not modelled: gun fairing shape)
         'F4E.PT': ('f4eg.SH', True),   # F-4E (EAF), grey
         'F4EE.PT': ('f4ed.SH', True),  # F-4E desert
         'F4EV.PT': ('f4eb.SH', True),  # F-4E Vietnam green
         'F4F.PT': ('f4e.SH', True),    # F-4F ICE
         'F4B.PT': ('f4j.SH', False), 'F4M.PT': ('f4j.SH', False), 'F4X.PT': ('f4x.SH', False)}
GUN = ''';-------- hardpoint {n}
    word $1008
    word 0
    word -12
    word 99
    word 0
    word 0
    word 0
    word 0
\tptr defaultTypeName{n}
    byte 0
    word 639
    byte 2
'''


def rd(p): return open(p, encoding='latin1', newline='').read().replace('\r\n', '\n')


def main():
    src, out = sys.argv[1:3]
    v3 = rd(os.path.join(src, 'F4J.PT'))
    v_h = v3[v3.index(':hards\n'):v3.index(':env\n')]
    v_d = v3[v3.index(':defaultTypeName'):v3.rindex('\tend')]
    nv = len(re.findall(r';-------- hardpoint', v_h))
    os.makedirs(out, exist_ok=True)
    for name, (shape, gun) in SHAPE.items():
        t = rd(os.path.join(src, name))
        top, rest = t[:t.index(':hards\n')], t[t.index(':env\n'):]
        n = nv + gun
        top, k = re.subn(r'(\n\s*byte )\d+(\n\tptr hards\n)', rf'\g<1>{n}\g<2>', top); assert k == 1
        env, strs = rest[:rest.index(':ot_names')], rest[rest.index(':ot_names'):rest.index(':defaultTypeName')]
        strs, k = re.subn(r'(:shape\n\tstring ")[^"]*(")', rf'\g<1>{shape}\g<2>', strs); assert k == 1, name
        h = v_h + (GUN.format(n=nv) if gun else '')
        dn = v_d + (f':defaultTypeName{nv}\n\tstring "M61.JT"\n' if gun else '')
        txt = top + h + env + strs + dn + '\tend\n'
        open(os.path.join(out, name), 'w', encoding='latin1', newline='').write(txt.replace('\n', '\r\n'))
        print(f'{name}: {shape}, {n} hardpoints{" (+M61)" if gun else ""}')
    open(os.path.join(out, 'F4J.PT'), 'w', encoding='latin1', newline='').write(v3.replace('\n', '\r\n'))


if __name__ == '__main__':
    main()

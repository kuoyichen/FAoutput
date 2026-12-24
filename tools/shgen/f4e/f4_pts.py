#!/usr/bin/env python3
"""Repo F-4 PTs -> new F-4 shapes (Kuoyi 2026-12-25: long nose USAF types on the F-4E shape, short nose types on F-4J).
The new SHs draw stores per station of Kuoyi's PT v3 (repo PT/F4J.PT), so every PT gets v3's hardpoint list; the F-4E/F
types also get the M61 hardpoint of F4E_1.PT (hp10 $1008 (0,-12,99) x639).  Flight data, envelope, names and sounds stay
the PT's own; the shape name and the hardpoint count byte change.
Loadouts per era (Kuoyi 2026-12-25, LOAD): hp3 centreline, hp4 Sparrow wells x4, hp5 inboard pylon (bombs hang under it),
hp6 outer AIM-9 rail, hp7 outboard tank pylon.  The SH draws AIM-9 / AIM-7 / AIM-120 / MK-8x (as MK-84) / GBU (PAVE) /
AGM (missile shape) / tanks; LAU rocket pods and MK-20 Rockeye are NOT drawn, so the wings carry bombs only.  hp0-2 (eye,
radar, ECM) keep the PT's own stock defaults; hp8/9 keep v3's.  Short-nose types get no gun pod.  F4J.PT (Kuoyi's PT v3)
is copied as is.
Usage: python3 f4_pts.py REPO_PT_DIR OUT_DIR"""
import os, re, sys

SHAPE = {'F4.PT': ('f4eg.SH', False),   # F-4G Wild Weasel: long nose, no gun (APR-38 fairing not modelled: gun fairing shape)
         'F4E.PT': ('f4eg.SH', True),   # F-4E (EAF), grey
         'F4EE.PT': ('f4ed.SH', True),  # F-4E desert
         'F4EV.PT': ('f4eb.SH', True),  # F-4E Vietnam green
         'F4F.PT': ('f4e.SH', True),    # F-4F ICE
         'F4B.PT': ('f4j.SH', False), 'F4M.PT': ('f4j.SH', False), 'F4X.PT': ('f4x.SH', False)}
T = lambda: {3: ('F500.GAS', 1), 7: ('F350.GAS', 2)}
LOAD = {   # hp -> (default store, count[, flags])
    'F4B.PT':  {4: ('AIM7E.JT', 4), 5: ('MK82.JT', 2), 6: ('AIM9B.JT', 2)},      # early Vietnam USN
    'F4X.PT':  {4: ('AIM7.JT', 4), 5: ('PAVEWAY.JT', 2), 6: ('AIM9M.JT', 2)},    # VX-4 1970s: AIM-7F, AIM-9L, GBU-12
    'F4M.PT':  {4: ('AIM7E.JT', 4), 5: ('MK84.JT', 2), 6: ('AIM9M.JT', 2)},      # RAF FGR.2 (Skyflash -> AIM-7E), AIM-9L
    'F4EV.PT': {4: ('AIM7E.JT', 4), 5: ('MK82.JT', 2), 6: ('AIM9D.JT', 2)},      # USAF Vietnam: AIM-7E, AIM-9J, Mk-82
    'F4EE.PT': {4: ('AIM7.JT', 4), 5: ('MK84.JT', 2), 6: ('AIM9M.JT', 2)},       # 1980s: AIM-7F, AIM-9L, Mk-84
    'F4E.PT':  {4: ('AIM7.JT', 4), 5: ('GBU10A.JT', 2), 6: ('AIM9M.JT', 2)},     # EAF: AIM-7F, AIM-9L, GBU-10
    'F4F.PT':  {4: ('AIM120.JT', 4, '$465'), 5: ('MK82.JT', 2), 6: ('AIM9M.JT', 2)},  # ICE: AIM-120C (+active radar bit), AIM-9L
    'F4.PT':   {4: ('AIM7.JT', 4), 5: ('AGM88.JT', 2), 6: ('AGM65D.JT', 2)},     # F-4G: AIM-7F, AGM-88 HARM, AGM-65D
}
KEEP = (0, 1, 2)
# new PTs for the short-nose reskins (Kuoyi 2026-12-25 "在飛機名稱後面 () 註明"): out -> (source PT, shape, short, long, load)
NEW = {
    'F4DV.PT': ('F4B.PT', 'f4b.SH', 'F-4D', 'F- 4D Phantom II (USAF)',      # Vietnam SEA camo, 1972 Paveway, AIM-4D Falcon
                {4: ('AIM7E.JT', 4), 5: ('GBU10A.JT', 2), 6: ('AIM4D.JT', 2)}),
    'F4DI.PT': ('F4B.PT', 'f4d.SH', 'F-4D', 'F- 4D Phantom II (Iran)',      # IIAF Asia Minor camo
                {4: ('AIM7E.JT', 4), 5: ('MK82.JT', 2), 6: ('AIM9D.JT', 2)}),
    'F4S.PT':  ('F4J.PT', 'f4g.SH', 'F-4S', 'F- 4S Phantom II (USN)',       # 1980s low-visibility grey
                {4: ('AIM7.JT', 4), 5: ('MK84.JT', 2), 6: ('AIM9M.JT', 2)}),
}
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
def dnames(t): return {int(a): b for a, b in re.findall(r':defaultTypeName(\d+)\n\s*string "([^"]*)"', t)}


def hp_edit(h, names):
    """names: hp -> (store or None, count or None, flags or None) -> new hards text + defaultTypeName strings"""
    parts = re.split(r'(;-------- hardpoint \d+\n)', h)
    out, strs = parts[0], ''
    for i in range(1, len(parts), 2):
        n = int(re.search(r'\d+', parts[i]).group()); L = parts[i + 1].split('\n')
        k = [j for j, l in enumerate(L) if l.strip() and not l.startswith(':')]
        rows = [L[j] for j in k]                 # flags x up fwd 0 0 0 0 ptr byte count byte
        assert len(rows) == 12, (n, rows)
        name, cnt, fl = names.get(n, (None, None, None))
        if fl: rows[0] = '    word ' + fl
        rows[8] = ('\tptr defaultTypeName%d' % n) if name else '\tdword 0'
        if cnt is not None: rows[10] = '    word %d' % cnt
        for j, r in zip(k, rows): L[j] = r
        out += parts[i] + '\n'.join(L)
        if name: strs += ':defaultTypeName%d\n\tstring "%s"\n' % (n, name)
    return out, strs


def main():
    src, out = sys.argv[1:3]
    v3 = rd(os.path.join(src, 'F4J.PT'))
    v_h = v3[v3.index(':hards\n'):v3.index(':env\n')]
    v_dn = dnames(v3)
    nv = len(re.findall(r';-------- hardpoint', v_h))
    os.makedirs(out, exist_ok=True)
    jobs = [(n, n, sh, g, None, LOAD[n]) for n, (sh, g) in SHAPE.items()] + \
           [(n, a[0], a[1], False, a[2:4], a[4]) for n, a in NEW.items()]
    for name, srcpt, shape, gun, nm, load in jobs:
        t = rd(os.path.join(src, srcpt))
        top, rest = t[:t.index(':hards\n')], t[t.index(':env\n'):]
        n = nv + gun
        top, k = re.subn(r'(\n\s*byte )\d+(\n\tptr hards\n)', rf'\g<1>{n}\g<2>', top); assert k == 1
        env, strs = rest[:rest.index(':ot_names')], rest[rest.index(':ot_names'):rest.index(':defaultTypeName')]
        strs, k = re.subn(r'(:shape\n\tstring ")[^"]*(")', rf'\g<1>{shape}\g<2>', strs); assert k == 1, name
        if nm:
            strs, k = re.subn(r':ot_names\n\tstring "[^"]*"\n\tstring "[^"]*"\n\tstring "[^"]*"\n',
                              f':ot_names\n\tstring "{nm[0]}"\n\tstring "{nm[1]}"\n\tstring "{name}"\n', strs); assert k == 1, name
        own = dnames(t)
        sel = {h: (v_dn.get(h), None, None) for h in range(nv)}
        sel.update({h: (own.get(h), None, None) for h in KEEP})
        for h, v in {**T(), **load}.items(): sel[h] = (v[0], v[1], v[2] if len(v) > 2 else None)
        h_txt, dn = hp_edit(v_h, sel)
        if gun:
            h_txt += GUN.format(n=nv); dn += f':defaultTypeName{nv}\n\tstring "M61.JT"\n'
        txt = top + h_txt + env + strs + dn + '\tend\n'
        open(os.path.join(out, name), 'w', encoding='latin1', newline='').write(txt.replace('\n', '\r\n'))
        print(f'{name}: {shape}, {n} hardpoints{" (+M61)" if gun else ""}, ' + ', '.join(f'hp{h} {sel[h][0]}' for h in (3, 4, 5, 6, 7)))
    open(os.path.join(out, 'F4J.PT'), 'w', encoding='latin1', newline='').write(v3.replace('\n', '\r\n'))


if __name__ == '__main__':
    main()

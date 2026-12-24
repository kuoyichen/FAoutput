#!/usr/bin/env python3
"""Repo F-4 PTs -> new F-4 shapes (Kuoyi 2026-12-25: long nose USAF types on the F-4E shape, short nose types on F-4J).
The new SHs draw stores per station of Kuoyi's PT v3 (repo PT/F4J.PT), so every PT gets v3's hardpoint list; the F-4E/F
types also get the M61 hardpoint of F4E_1.PT (hp10 $1008 (0,-12,99) x639).  Flight data, envelope, names and sounds stay
the PT's own; the shape name and the hardpoint count byte change.
Loadouts per era (Kuoyi 2026-12-25, LOAD): hp3 centreline, hp4 Sparrow wells x4, hp5/hp6 inner/outer side rails of the inboard pylon
(missiles only), hp7 outboard pylon (bombs, Kuoyi 2026-12-25).  The SH draws AIM-9 / AIM-7 / AIM-120 / MK-8x (as MK-84) / GBU (PAVE) /
AGM (missile shape) / tanks; LAU rocket pods and MK-20 Rockeye are NOT drawn, so the wings carry bombs only.  hp0-2 (eye,
radar, ECM) keep the PT's own stock defaults; hp8/9 keep v3's.  Short-nose types get no gun pod.  F4J.PT (Kuoyi's PT v3)
is copied with only the rail flags changed.
Usage: python3 f4_pts.py REPO_PT_DIR OUT_DIR"""
import os, re, sys

SHAPE = {'F4.PT': ('f4eg.SH', False),   # F-4G Wild Weasel: long nose, no gun (APR-38 fairing not modelled: gun fairing shape)
         'F4E.PT': ('f4eg.SH', True),   # F-4E (EAF), grey
         'F4EE.PT': ('f4ed.SH', True),  # F-4E desert
         'F4EV.PT': ('f4eb.SH', True),  # F-4E Vietnam green
         'F4F.PT': ('f4e.SH', True),    # F-4F ICE
         'F4B.PT': ('f4j.SH', False), 'F4M.PT': ('f4j.SH', False), 'F4X.PT': ('f4x.SH', False)}
T = lambda: {3: ('F500.GAS', 1)}
# Station roles (Kuoyi 2026-12-25 04:12, flags like stock F18.PT; bits: 1 ext, 4 sym, $20 active radar, $40 SARH, $80 IR,
# $100 other missile, $200 tank, $400 other stores, $1000 no air-to-air):
#   hp3 centreline: heavy only (big bombs, tanks)      hp4 belly wells x4: radar-guided missiles only
#   hp5 inboard pylon: bombs (hung under the pylon) and every missile, no tank
#   hp6 outer rail of the inboard pylon: missiles      hp7 outboard pylon: multi-role (bombs, missiles, AGM-65, tanks)
FLAGS = {3: '$1601', 4: '$65', 5: '$5e5', 6: '$1e5', 7: '$7e5'}
# weight limit = the PT Editor rule for the heaviest of these (and for the default store)
CAND = {3: [('F500.GAS', 1), ('MK84.JT', 1), ('GBU10A.JT', 1)], 4: [('AIM7.JT', 4), ('AIM120.JT', 4)],
        5: [('MK84.JT', 2), ('GBU10A.JT', 2), ('AGM65D.JT', 2), ('AGM88.JT', 2)], 6: [('AIM7.JT', 2), ('AGM65D.JT', 2), ('AGM88.JT', 2)],
        7: [('F350.GAS', 2), ('MK84.JT', 2), ('GBU10A.JT', 2), ('AGM65D.JT', 2), ('AGM88.JT', 2)]}
LOAD = {   # hp -> (default store, count[, flags])
    'F4B.PT':  {4: ('AIM7E.JT', 4), 5: ('AIM9B.JT', 2), 6: ('AIM9B.JT', 2), 7: ('MK82.JT', 2)},     # early Vietnam USN
    'F4X.PT':  {4: ('AIM7.JT', 4), 5: ('AIM9M.JT', 2), 6: ('AIM9M.JT', 2), 7: ('PAVEWAY.JT', 2)},   # VX-4: AIM-7F, AIM-9L, GBU-12
    'F4M.PT':  {4: ('AIM7E.JT', 4), 5: ('AIM9M.JT', 2), 6: ('AIM9M.JT', 2), 7: ('MK84.JT', 2)},     # RAF FGR.2
    'F4EV.PT': {4: ('AIM7E.JT', 4), 5: ('AIM9D.JT', 2), 6: ('AIM9D.JT', 2), 7: ('MK82.JT', 2)},     # USAF Vietnam
    'F4EE.PT': {4: ('AIM7.JT', 4), 5: ('AIM9M.JT', 2), 6: ('AIM9M.JT', 2), 7: ('MK84.JT', 2)},      # 1980s desert
    'F4E.PT':  {4: ('AIM7.JT', 4), 5: ('AIM9M.JT', 2), 6: ('AIM9M.JT', 2), 7: ('GBU10A.JT', 2)},    # EAF
    'F4F.PT':  {4: ('AIM120.JT', 4, '$465'), 5: ('AIM9M.JT', 2), 6: ('AIM9M.JT', 2), 7: ('MK82.JT', 2)},  # ICE
    # F-4G: one HARM on each inboard pylon (inner rail) + one on each outboard pylon (Kuoyi "外側也掛 HARM"); outer rail empty
    'F4.PT':   {4: ('AIM7.JT', 4), 5: ('AGM88.JT', 2), 6: (None, 2), 7: ('AGM88.JT', 2)},
}
KEEP = (0, 1, 2)
# new PTs for the short-nose reskins (Kuoyi 2026-12-25 "在飛機名稱後面 () 註明"): out -> (source PT, shape, short, long, load)
NEW = {
    'F4DV.PT': ('F4B.PT', 'f4b.SH', 'F-4D', 'F- 4D Phantom II (USAF)',      # Vietnam SEA camo, 1972 Paveway, AIM-4D Falcon
                {4: ('AIM7E.JT', 4), 5: ('AIM4D.JT', 2), 6: ('AIM4D.JT', 2), 7: ('GBU10A.JT', 2)}),
    'F4DI.PT': ('F4B.PT', 'f4d.SH', 'F-4D', 'F- 4D Phantom II (Iran)',      # IIAF Asia Minor camo
                {4: ('AIM7E.JT', 4), 5: ('AIM9D.JT', 2), 6: ('AIM9D.JT', 2), 7: ('MK82.JT', 2)}),
    'F4S.PT':  ('F4J.PT', 'f4g.SH', 'F-4S', 'F- 4S Phantom II (USN)',       # 1980s low-visibility grey
                {4: ('AIM7.JT', 4), 5: ('AIM9M.JT', 2), 6: ('AIM9M.JT', 2), 7: ('MK84.JT', 2)}),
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


VAL = re.compile(r'^(\s*)(byte|word|dword|ptr|symbol|string)(\s+)("[^"]*"|\S+)(.*)$')
ROOT = None


def num(v): return int(v[1:], 16) if v.startswith('$') else int(v)


def store_wt(name):
    """PT Editor auto-weight rule: .JT OBJ value 35; .GAS/.SEE/.ECM 3rd value (+ fuel, value 5, for .GAS)"""
    ext = name.rsplit('.', 1)[1].upper()
    t = rd(os.path.join(ROOT, ext, name.upper()))
    if ext == 'JT':
        sec, k = None, 0
        for l in t.split('\n'):
            if 'START OF OBJ_TYPE' in l: sec = 1; continue
            if sec and (m := VAL.match(l)):
                if k == 35: return num(m.group(4))
                k += 1
    v = [m.group(4) for l in t.split('\n')[:200] if not l.startswith(':') and (m := VAL.match(l))]
    return num(v[2]) + (num(v[4]) if ext == 'GAS' else 0)


def auto_weight(txt):
    """hardpoint Max Weight byte = ceil((w * max(qty, sym 2) + (sym 200 : 100)) / 100); empty 1000, SEE/ECM 0;
    aircraft Maximum Weight (PLANE 145) raised to empty (OBJ 35) + fuel (PLANE 82) + all hardpoint limits"""
    L = txt.split('\n'); dn = dnames(txt); tot = 0; ch = []
    hps = [i for i, l in enumerate(L) if l.startswith(';-------- hardpoint')]
    for i in hps:
        n = int(L[i].split()[-1]); rows = [j for j in range(i + 1, i + 13)]
        fl = num(L[rows[0]].split()[1]); qty = num(L[rows[10]].split()[1]); typ = dn.get(n) if 'ptr' in L[rows[8]] else None
        if not typ: need = 1000
        elif typ.upper().endswith(('.SEE', '.ECM')): need = 0
        else:
            sym = bool(fl & 4); need = store_wt(typ) * max(qty, 2 if sym else 1) + (200 if sym else 100)
        for st, q in CAND.get(n, []):
            need = max(need, store_wt(st) * max(q, 2 if fl & 4 else 1) + (200 if fl & 4 else 100))
        b = min(255, -(-need // 100)); old = num(L[rows[9]].split()[1])
        if b != old: ch.append(f'hp{n} {typ} {old * 100}->{b * 100}')
        L[rows[9]] = '    byte %d' % b; tot += b * 100
    vals = {}
    sec = None
    for i, l in enumerate(L):
        m = re.search(r'START OF (\w+)_TYPE', l)
        if m: sec = m.group(1); vals[sec] = []; continue
        if 'END OF' in l: sec = None; continue
        if sec and VAL.match(l): vals[sec].append(i)
    g = lambda s, k: num(VAL.match(L[vals[s][k]]).group(4))
    req = g('OBJ', 35) + g('PLANE', 82) + tot; mx = g('PLANE', 145)
    if mx < req:
        v = -(-req // 100) * 100; m = VAL.match(L[vals['PLANE'][145]])
        L[vals['PLANE'][145]] = m.group(1) + m.group(2) + m.group(3) + str(v) + m.group(5); ch.append(f'maxWt {mx}->{v}')
    return '\n'.join(L), ch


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
    global ROOT
    src, out = sys.argv[1:3]
    ROOT = os.path.dirname(os.path.abspath(src.rstrip('/')))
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
        for h, f in FLAGS.items(): sel[h] = sel[h][:2] + (f,)
        h_txt, dn = hp_edit(v_h, sel)
        if gun:
            h_txt += GUN.format(n=nv); dn += f':defaultTypeName{nv}\n\tstring "M61.JT"\n'
        txt, ch = auto_weight(top + h_txt + env + strs + dn + '\tend\n')
        if ch: print('   weight:', '; '.join(ch))
        open(os.path.join(out, name), 'w', encoding='latin1', newline='').write(txt.replace('\n', '\r\n'))
        print(f'{name}: {shape}, {n} hardpoints{" (+M61)" if gun else ""}, ' + ', '.join(f'hp{h} {sel[h][0]}' for h in (3, 4, 5, 6, 7)))
    # Kuoyi's PT v3: his stores and positions; station flags + weight limits as above
    sel = {h: (v_dn.get(h), None, FLAGS.get(h)) for h in range(nv)}
    j, ch = auto_weight(v3[:v3.index(':hards\n')] + hp_edit(v_h, sel)[0] + v3[v3.index(':env\n'):])
    print('F4J.PT:', '; '.join(ch))
    open(os.path.join(out, 'F4J.PT'), 'w', encoding='latin1', newline='').write(j.replace('\n', '\r\n'))


def land_feel(out):
    """Kuoyi STANDING RULE 2026-12-06 / 2026-12-25 "每一個 PT 都要做降落感處理": high-speed jet landing feel
    (1G 0 ft min 170 kt touchdown, HUD sink from 220 kt) via tools/shgen/env_land_feel.cjs"""
    import subprocess
    tool = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'env_land_feel.cjs')
    for n in sorted(os.listdir(out)):
        if n.upper().endswith('.PT'):
            p = os.path.join(out, n)
            r = subprocess.run(['node', tool, p, p], capture_output=True, text=True, check=True)
            print(n, r.stdout.strip().split('\n')[-1])


if __name__ == '__main__':
    main()
    land_feel(sys.argv[2])

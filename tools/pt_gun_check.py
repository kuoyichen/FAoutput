#!/usr/bin/env python3
"""pt_gun_check.py [--fix] FILE_OR_DIR...  (Kuoyi 2026-12-16)

Since FA.EXE r10 (MT8) every Secondary-weapon gun hardpoint fires BY ITSELF at targets in its arc (that is how the
B-17 / TBF gunners work). A Secondary hardpoint WITHOUT "Automatic Slewing" is a fixed gun that the pilot should aim
and fire, so it must be Primary:
  - pilot's fixed guns (single seat or not)  -> Primary   (flags without bit 0x2, e.g. $c)
  - gunner positions (turrets, flexible guns) -> Secondary + Automatic Slewing (e.g. $80a with slew/limit angles)
Reported: hardpoints whose default store is a gun JT (repo JT/ :proj gun class, or loc 2 Internal Gun) with bit 0x2
set and bit 0x800 clear.  --fix clears bit 0x2 in place."""
import os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def is_gun(name, loc):
    if not name.upper().endswith('.JT'): return False
    if loc == 2: return True
    return name.upper() in GUNS


def _guns():
    """gun JTs = rows of skill/FA_JT_weapons.MD whose real-weapon column names a calibre (e.g. 'NR-30 30mm')"""
    g = set()
    for l in open(os.path.join(ROOT, 'skill', 'FA_JT_weapons.MD'), encoding='utf-8'):
        m = re.match(r'\|\s*([A-Z0-9_$]+\.JT)\s*\|\s*([^|]*)\|', l)
        if m and re.search(r'\d(\.\d+)?\s*mm|\.50|\.303|\.30\b', m.group(2)): g.add(m.group(1).upper())
    return g


GUNS = _guns()


def scan(path, fix):
    t = open(path, 'r', encoding='latin1', newline='').read()
    L = t.split('\n'); bad = []
    names = {}
    for i, l in enumerate(L):
        m = re.match(r':(defaultTypeName\d+)', l.strip())
        if m and i + 1 < len(L):
            s = re.search(r'string "([^"]*)"', L[i + 1]); names[m.group(1)] = s.group(1) if s else ''
    for i, l in enumerate(L):
        if not re.match(r';-------- hardpoint \d+', l.strip()): continue
        fl = L[i + 1].strip().split()
        v = int(fl[1].replace('$', ''), 16) if fl[1].startswith('$') else int(fl[1])
        ref = L[i + 9].strip().split(); nm = names.get(ref[1], '') if ref[0] == 'ptr' else ''
        loc = int(L[i + 12].strip().split()[1])
        if (v & 2) and not (v & 0x800) and is_gun(nm, loc):
            bad.append('%s %s $%x %s loc %d' % (os.path.basename(path), l.strip()[9:].strip(), v, nm, loc))
            if fix: L[i + 1] = L[i + 1].replace(fl[1], '$%x' % (v & ~2))
    if fix and bad: open(path, 'w', encoding='latin1', newline='').write('\n'.join(L))
    return bad


def main():
    a = sys.argv[1:]; fix = '--fix' in a; a = [x for x in a if x != '--fix']
    files = []
    for x in a or [os.path.join(ROOT, 'PT')]:
        files += [os.path.join(x, f) for f in sorted(os.listdir(x)) if f.upper().endswith('.PT')] if os.path.isdir(x) else [x]
    bad = [b for f in files for b in scan(f, fix)]
    for b in bad: print(('fixed ' if fix else '') + b)
    print('%d fixed pilot gun(s) marked Secondary (auto-fire under FA.EXE MT8)%s' % (len(bad), ', fixed' if fix and bad else ''))
    sys.exit(1 if bad and not fix else 0)


if __name__ == '__main__': main()

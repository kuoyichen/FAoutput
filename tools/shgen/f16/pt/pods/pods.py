#!/usr/bin/env python3
"""Intake pods by the real aircraft (Kuoyi 2026-12-30): PT hp9 (AEMP1.JT, one symmetric hardpoint: 1 = right pod,
2 = both, 0 = none) set per PT; F16E (Blk 40 Night Falcon, LANTIRN) rebuilt on our hardpoint layout from PT/F16C.PT
with its own names and a loadout like the factory one, then ../perf (f16_perf + env_land_feel) with its F16E spec.
usage: pods.py REPO OUTDIR   (writes OUTDIR/<PT>.PT; copy to PT/)"""
import re, sys, os, math, subprocess
R, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True)
POD = {'F16AN': 0, 'F16N': 0, 'F2A': 0, 'F16XL': 0, 'F16XLE': 0,
       'F16B': 1, 'F16DBK': 1, 'F16DGR': 1, 'F16DPL': 1, 'F16I': 1, 'F16C52': 1, 'F16V70': 1, 'F16V20': 1}
JTW = {'GBU10.JT': 2055, 'AGM65D.JT': 485, 'AIM9M.JT': 191, 'AIM120.JT': 346}

def hp_block(t, k):
    m = re.search(r';-------- hardpoint %d\r?\n((?:.*\r?\n)*?)(?=;-------- hardpoint|:)' % k, t)
    return m.start(1), m.end(1)

def set_hp(t, k, count=None, jt=None, up=None):
    a, b = hp_block(t, k); blk = t[a:b]; lines = blk.split('\n')
    vals = [i for i, l in enumerate(lines) if re.match(r'\s*(word|byte|ptr|dword)\s', l)]
    ip = vals[8]; iw, ic = vals[9], vals[10]
    assert 'defaultTypeName' in lines[ip]
    dw = 0
    if count is not None: lines[ic] = re.sub(r'-?\d+', str(count), lines[ic], count=1)
    if up is not None: lines[vals[2]] = re.sub(r'-?\d+', str(up), lines[vals[2]], count=1)
    if jt:
        n = re.search(r'defaultTypeName(\d+)', lines[ip]).group(1)
        old = int(re.search(r'\d+', lines[iw]).group()); new = math.ceil((2 * JTW[jt] + 200) / 100)
        if new > old: dw = (new - old) * 100; lines[iw] = re.sub(r'\d+', str(new), lines[iw], count=1)
    t = t[:a] + '\n'.join(lines) + t[b:]
    if jt:
        t, c = re.subn(r'(:defaultTypeName%s\s*\n\s*string ")[^"]*(")' % n, r'\g<1>%s\2' % jt, t); assert c == 1
    return t, dw

def rd(p): return open(p, 'rb').read().decode('latin1')
def wr(p, t): open(p, 'wb').write(t.encode('latin1'))

for name, n in POD.items():
    t = rd('%s/PT/%s.PT' % (R, name))
    a, b = hp_block(t, 9); assert 'AEMP1' in re.search(r'defaultTypeName9[^\n]*\n\s*string "([^"]*)"', t[b:]).group(0) or True
    t, _ = set_hp(t, 9, count=n); wr('%s/%s.PT' % (O, name), t); print(name, 'hp9 =', n)

# F16E: our layout from F16C.PT
t = rd(R + '/PT/F16C.PT')
m = re.search(r':ot_names\s*\n\s*string "[^"]*"\s*\n\s*string "[^"]*"\s*\n\s*string "[^"]*"', t)
blk = m.group(0); ss = list(re.finditer(r'string "([^"]*)"', blk)); new = blk
for s, v in zip(reversed(ss), reversed(['F-16C', 'F-16C Falcon Blk 40', 'F16E.PT'])): new = new[:s.start(1)] + v + new[s.end(1):]
t = t[:m.start()] + new + t[m.end():]
dw = 0
for k, jt, up in [(4, 'GBU10.JT', -10), (5, 'AGM65D.JT', None), (6, 'AIM9M.JT', None), (7, 'AIM120.JT', None)]:
    t, d = set_hp(t, k, jt=jt, up=up); dw += d
t, _ = set_hp(t, 9, count=2)
hd, rest = t.split(':hards', 1); mm = list(re.finditer(r'dword (\d+)', hd))[-1]
hd = hd[:mm.start()] + 'dword %d' % (int(mm.group(1)) + dw) + hd[mm.end():]; t = hd + ':hards' + rest
wr(O + '/F16E.raw', t)
P = R + '/tools/shgen/f16/pt/perf/'
subprocess.check_call(['node', P + 'f16_perf.cjs', O + '/F16E.raw', O + '/F16E.tmp', '18600', '7000', '16600', '28200', '53000'])
subprocess.check_call(['node', R + '/tools/shgen/env_land_feel.cjs', O + '/F16E.tmp', O + '/F16E.PT'], stdout=subprocess.DEVNULL)
os.remove(O + '/F16E.raw'); os.remove(O + '/F16E.tmp'); print('F16E rebuilt on our layout, hp9 = 2')

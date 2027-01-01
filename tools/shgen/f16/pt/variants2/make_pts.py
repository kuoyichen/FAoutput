#!/usr/bin/env python3
"""F-16 variants 2 (Kuoyi 2026-12-30): factory-shape PTs moved onto our F-16 SHs + new Taiwan / Greek versions.
Each PT = a template PT with OUR hardpoint layout (stores drawn by f16_stores per station; bomb stations 3 units lower
than drawn, release rule) + the old PT's names + a loadout in the spirit of its old one.  Performance afterwards by
../perf (f16_perf.cjs + env_land_feel.cjs), see make.sh.
usage: make_pts.py REPO OUTDIR"""
import re, math, sys, os
R, O = sys.argv[1], sys.argv[2]; os.makedirs(O, exist_ok=True)
SC = R + '/tools/shgen/f16/pt/spine_cft/'
JTW = {'AGM84A.JT':1200,'AGM65G.JT':670,'AIM9X.JT':191,'MK12.JT':346,'MK84.JT':1970,'PAVEWAY.JT':611,'AGM88.JT':795,
       'GBU29.JT':2085,'PAVEWA3.JT':2350,'PYTHON4.JT':233,'AIM120.JT':346,'SA16.JT':1322,'PL8.JT':265,'AIM9M.JT':191,
       'F350.GAS':None}
#   name: (template, shape, ot_names[0], ot_names[1], {hp: (JT, up)})
B = {3:('F350.GAS',-17)}
PLAN = {
 'F16G': (R+'/PT/F16T.PT', 'f16g.SH', 'F-16A', 'F-16A Netz Blk 10',
          {**B, 4:('MK84.JT',-10), 5:('MK84.JT',-10), 6:('PL8.JT',None), 7:('PL8.JT',None)}),
 'F31E': (SC+'F16D.PT', 'f16bk.SH', 'F-16D', 'F-16D Barak II Blk 40',
          {**B, 4:('PAVEWA3.JT',-10), 5:('PAVEWAY.JT',-10), 6:('AIM9M.JT',None), 7:('PYTHON4.JT',None)}),
 'F16U': (R+'/PT/F16IS.PT', 'f16is.SH', 'F-16I', 'F-16I Sufa Blk 52',
          {**B, 4:('GBU29.JT',-10), 5:('PAVEWAY.JT',-10), 6:('PYTHON4.JT',None), 7:('AIM120.JT',None)}),
 'F31F': (SC+'F16CC.PT', 'f16cc.SH', 'F-16C', 'F-16C Falcon Blk 52+',
          {**B, 4:('GBU29.JT',-10), 5:('SA16.JT',-10), 6:('AIM120.JT',None), 7:('AIM120.JT',None)}),
 'F16CC': (SC+'F16CC.PT', 'f16cc.SH', 'F-16V', 'F-16V Viper Blk 70 ROCAF',
          {**B, 4:('AGM84A.JT',-10), 5:('AGM65G.JT',-10), 6:('AIM9X.JT',None), 7:('MK12.JT',None)}),
 'F16DG': (SC+'F16D.PT', 'f16dg.SH', 'F-16D', 'F-16D Block 50 Hellenic AF',
          {**B, 4:('GBU29.JT',-10), 5:('AGM88.JT',-10), 6:('AIM9X.JT',None), 7:('MK12.JT',None)}),
 'F16DPL': (SC+'F16I.PT', 'f16i.SH', 'F-16D', 'F-16D Blk 52+ Polish AF',
          {**B, 4:('GBU29.JT',-10), 5:('AGM65G.JT',-10), 6:('AIM9X.JT',None), 7:('MK12.JT',None)}),
 'F16B': (SC+'F16D.PT', 'f16d.SH', 'F-16B', 'F-16B Falcon Blk 20 ROCAF',
          {**B, 4:('AGM84A.JT',-10), 5:('AGM65G.JT',-10), 6:('AIM9M.JT',None), 7:('AIM120.JT',None)}),
}
def loadout(t, plan):
    head, rest = t.split(':hards', 1); dw = 0
    for k, (jt, up) in plan.items():
        parts = re.split(r'(;-------- hardpoint \d+)', rest)
        lines = parts[2 + 2*k].split('\n')
        vals = [i for i, l in enumerate(lines) if re.match(r'\s*(word|byte|ptr|dword)\s', l)]
        iu, ip, iw = vals[2], vals[8], vals[9]
        if up is not None: lines[iu] = re.sub(r'-?\d+', str(up), lines[iu], count=1)
        assert 'defaultTypeName' in lines[ip], lines[ip]
        if JTW[jt]:
            old = int(re.search(r'\d+', lines[iw]).group()); new = math.ceil((2*JTW[jt] + 200)/100)
            if new > old: dw += (new - old)*100; lines[iw] = re.sub(r'\d+', str(new), lines[iw], count=1)
        n = re.search(r'defaultTypeName(\d+)', lines[ip]).group(1)
        parts[2 + 2*k] = '\n'.join(lines); rest = ''.join(parts)
        rest, c = re.subn(r'(:defaultTypeName%s\s*\n\s*string ")[^"]*(")' % n, r'\g<1>%s\2' % jt, rest); assert c == 1, (k, jt)
    m = list(re.finditer(r'dword (\d+)', head))[-1]          # PLANE[145] maxWt, only raised
    head = head[:m.start()] + 'dword %d' % (int(m.group(1)) + dw) + head[m.end():]
    return head + ':hards' + rest
for name, (tpl, shape, n0, n1, plan) in PLAN.items():
    t = open(tpl, 'rb').read().decode('latin1')
    m = re.search(r':ot_names\s*\n\s*string "[^"]*"\s*\n\s*string "[^"]*"\s*\n\s*string "[^"]*"', t)
    blk = m.group(0); ss = list(re.finditer(r'string "([^"]*)"', blk))
    new = blk
    for s, v in zip(reversed(ss), reversed([n0, n1, name + '.PT'])): new = new[:s.start(1)] + v + new[s.end(1):]
    t = t[:m.start()] + new + t[m.end():]
    t, c = re.subn(r'(:shape\s*\n\s*string ")[^"]*(")', r'\g<1>%s\2' % shape, t); assert c == 1, name
    t = loadout(t, plan)
    t, c = re.subn(r'string "[^"]*\.HUD"', 'string "f16c.HUD"', t, flags=re.I); assert c == 1, name   # F-16 cockpit (Kuoyi OK 2026-12-30)
    open('%s/%s.PT' % (O, name), 'wb').write(t.encode('latin1')); print(name, 'ok')

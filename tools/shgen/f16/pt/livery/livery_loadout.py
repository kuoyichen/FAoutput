import re, math, sys
JTW = {'AGM84A.JT':1200,'AGM65G.JT':670,'AIM9X.JT':191,'MK12.JT':346,'LAU61.JT':660,'MK82.JT':531,'MK84.JT':1970,
       'PAVEWAY.JT':611,'LAU10.JT':503,'AGM88.JT':795,'F350.GAS':None}
PLAN = {   # hp: (JT, up or None)
 'F16T':  {3:('F350.GAS',-17), 4:('AGM84A.JT',-10), 5:('AGM65G.JT',-10), 6:('AIM9X.JT',None), 7:('MK12.JT',None)},
 'F16N':  {3:('F350.GAS',-17), 4:('LAU61.JT',-10), 5:('MK82.JT',-10), 6:('AIM9X.JT',None), 7:('AIM9X.JT',None)},
 'F16IS': {3:('F350.GAS',-17), 4:('MK84.JT',-10), 5:('PAVEWAY.JT',-10), 6:('AIM9X.JT',None), 7:('MK12.JT',None)},
 'F16TI': {3:('F350.GAS',-17), 4:('LAU10.JT',-10), 5:('AGM88.JT',-10), 6:('AIM9X.JT',None), 7:('MK12.JT',None)},
}
def edit(src, dst, plan):
    b = open(src,'rb').read(); nl = b'\r\n' if b'\r\n' in b else b'\n'
    t = b.decode('latin1')
    head, rest = t.split(':hards', 1)
    parts = re.split(r'(;-------- hardpoint \d+)', rest)
    # parts: [pre, hdr0, body0, hdr1, body1, ...]
    dw = 0
    for k, (jt, up) in plan.items():
        body = parts[2 + 2*k]
        lines = body.split('\n')
        vals = [i for i, l in enumerate(lines) if re.match(r'\s*(word|byte|ptr|dword)\s', l)]
        # order: flags x up fwd s s s s ptr wt qty loc
        iu, ip, iw = vals[2], vals[8], vals[9]
        if up is not None: lines[iu] = re.sub(r'-?\d+', str(up), lines[iu], 1)
        assert 'defaultTypeName' in lines[ip], lines[ip]
        if JTW[jt]:
            old = int(re.search(r'\d+', lines[iw]).group()); new = math.ceil((2*JTW[jt] + 200)/100)
            if new > old: dw += (new - old) * 100; lines[iw] = re.sub(r'\d+', str(new), lines[iw], 1)
        n = re.search(r'defaultTypeName(\d+)', lines[ip]).group(1)
        parts[2 + 2*k] = '\n'.join(lines)
        t2 = head + ':hards' + ''.join(parts)
        t2, c = re.subn(r'(:defaultTypeName%s\s*\n\s*string ")[^"]*(")' % n, r'\g<1>%s\2' % jt, t2); assert c == 1
        head, rest = t2.split(':hards', 1); parts = re.split(r'(;-------- hardpoint \d+)', rest)
    t = head + ':hards' + ''.join(parts)
    # maxWt = the dword right before :hards (PLANE[145])
    h, r = t.split(':hards', 1)
    m = list(re.finditer(r'dword (\d+)', h))[-1]
    h = h[:m.start()] + 'dword %d' % (int(m.group(1)) + dw) + h[m.end():]
    open(dst, 'wb').write((h + ':hards' + r).encode('latin1')); return dw
for p, plan in PLAN.items():
    print(p, '+maxWt', edit('z/%s.PT' % p, 'out/%s.PT' % p, plan))

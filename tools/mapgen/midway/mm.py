# MDW.MM: map objects + ground tiles (format notes: skill/FA_map.MD sec. 3 and 10; names wrapped in 0x01).
# No aircraft (Kuoyi 2026-12-18: missions add them). Guns and both fleets are at battle stations:
# react $c000 = attack fighters + bombers. Time 08:00 (06:30, the Japanese strike over Midway, drew a night sky in FA).
import numpy as np, json
exec(open('geo.py').read())
OUT = '/tmp/mw/out'
T = np.load('/tmp/mw/tiles.npy'); SEA = np.load('/tmp/mw/tilesea.npy'); pos = np.load('/tmp/mw/tilepos.npy')
stock = open('/tmp/fa1/WTA0.PIC', 'rb').read()
names = []
for img, sea, (tx, ty) in zip(T, SEA, pos):
    n = 'MW%03d%03d' % (tx*4, ty*4); names.append((n, tx*4, ty*4, np.where(sea, 255, img)))   # tdic from the sea-cell mask
    open('%s/tiles/%s.PIC' % (OUT, n), 'wb').write(stock[:64]+img.tobytes()+stock[64+65536:])
D = json.load(open('objects_dc.json'))
exec(open('objects.py').read().split('# ---------------------------------------------------------------- Eastern')[0])   # at()
exec('\n'.join(l for l in open('objects.py').read().splitlines() if l.startswith('LABELS') or l.startswith("          ('")))
L = []; A = L.append
A('textFormat'); A('map mdw.T2'); A('layer day2.LAY 0'); A('clouds 0'); A('wind 70 12')
A('view 4149 %d %d' % ll2ft(-177.36, 28.24))
A('sides4 ')
for i in range(64): A('\t$80' if i == 8 else '\t$0')
A('time 8 0')   # 06:30 gave a night sky in game (Kuoyi 2026-12-18); 08:00 daylight, US carrier strikes airborne
alias = [-10100]
def ft(lon, lat): X, Z = ll2ft(lon, lat); return int(round(X)), int(round(Z))
def ang(h): h = ((h+180) % 360)-180; return int(round(h))
ACTIVE_GUNS = ('Battery D 3-inch AA', '3-inch AA Battery (south)')   # same as objects.py
def obj(t, lon, lat, h, flags, name=None, unit=False, nat=0, react='$c000'):
    X, Z = ft(lon, lat)
    A('obj'); A('\ttype '+t); A('\tpos %d 0 %d' % (X, Z)); A('\tangle %d 0 0' % ang(h)); A('\tnationality3 %d' % nat)
    A('\tflags '+flags); A('\tspeed 0'); A('\talias %d' % alias[0]); alias[0] -= 1
    if name: A('\tname \x01'+name+'\x01')
    if unit: A('\tskill 2'); A('\treact %s $0 $0' % react); A('\tsearchDist 25')
    A('\t.')
for t, lo, la, h, n in D['A']: obj(t, lo, la, h, '$4003', n)
for t, lo, la, h, n in D['B']: obj(t, lo, la, h, '$1', n)
for t, lo, la, h, n in D['G']: obj(t, lo, la, h, '$3', n, unit=True, react='$c000' if n in ACTIVE_GUNS else '$0')
for t, lo, la, h, n, nat in D['S']: obj(t, lo, la, h, '$3', n, unit=True, nat=nat)
for n, lo, la in LABELS:
    X, Z = ft(lo, la); A('special'); A('\tpos %d 0 %d' % (X, Z)); A('\tname \x01'+n+'\x01'); A('\tcolor 48'); A('\ticon -1'); A('\tflags $0'); A('\t.')
for n, x, y, img in names: A('tmap_named %s %d %d' % (n.lower(), x, y))
for n, x, y, img in names:
    A('tdic 256')
    blk = [[img[(3-r)*64:(4-r)*64, c*64:(c+1)*64] for c in range(4)] for r in range(4)]
    for r in range(4): A('\t'+' '.join('1' if (blk[r][c] != 255).all() else '0' for c in range(4)))
    for r in range(4): A('\t'+' '.join('1' if (blk[r][c] == 255).all() else '0' for c in range(4)))
open(OUT+'/MDW.MM', 'wb').write(('\r\n'.join(L)+'\r\n').encode('latin1'))
print('objs', sum(len(v) for v in D.values()), 'tiles', len(names), 'lines', len(L))

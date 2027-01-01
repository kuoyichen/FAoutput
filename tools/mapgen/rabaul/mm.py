# RAB.MM + ground tiles RAB<n>.PIC. Numbered tiles (like stock WTA0..67.PIC): `tmap X Y TILE ROT`, one tdic per tile.
import numpy as np, json, os
exec(open('geo.py').read())
OUT='/tmp/rb/out'; os.makedirs(OUT+'/tiles', exist_ok=True)
H=np.load('/tmp/rb/H.npy'); IM=np.load('/tmp/rb/tiles.npy'); TM=json.load(open('/tmp/rb/tmap.json'))
dc=json.load(open('objects_dc.json')); exec(open('objects.py').read())   # LABELS
w0=open('/tmp/fa1/WTA0.PIC','rb').read()
for i,img in enumerate(IM):
    open('%s/tiles/RAB%d.PIC'%(OUT,i),'wb').write(w0[:64]+img.tobytes()+w0[64+65536:])
L=[]; A=L.append
A('textFormat'); A('map rab.T2'); A('layer day2.LAY 0'); A('clouds 0'); A('wind 120 8')
A('view 4149 %d %d'%ll2ft(147.6,-8.0))
A('sides4 ')
for i in range(64): A('\t$80' if i==8 else '\t$0')
A('time 9 30')
alias=[-10100]
def ft(lon,lat): X,Z=ll2ft(lon,lat); return int(round(X)),int(round(Z))
def cellh(lon,lat):
    # v8: ground height where the object stands = FA's interpolation between the 4 cell corners (H[r,c] = SW corner)
    X,Z=ll2ft(lon,lat); c,r=int(X//CELL_FT),int(Z//CELL_FT); fx,fz=X/CELL_FT-c,Z/CELL_FT-r
    h=(H[r,c]*(1-fx)*(1-fz)+H[r,c+1]*fx*(1-fz)+H[r+1,c]*(1-fx)*fz+H[r+1,c+1]*fx*fz)
    return int(round(h*256))
def ang(h): h=((h+180)%360)-180; return int(round(h))
FIGHT_SHIPS={'TAKAO.NT','NAGARA.NT','MURA.NT'}
def obj(t,lon,lat,h,flags,name,nat,unit=False,fight=False,alt=None):
    X,Z=ft(lon,lat); a=cellh(lon,lat) if alt is None else alt
    A('obj'); A('\ttype '+t); A('\tpos %d %d %d'%(X,a,Z)); A('\tangle %d 0 0'%ang(h)); A('\tnationality3 %d'%nat)
    A('\tflags '+flags); A('\tspeed 0'); A('\talias %d'%alias[0]); alias[0]-=1
    if name: A('\tname \x01'+name+'\x01')            # FA strings are wrapped in \x01
    if unit and fight: A('\tskill 2'); A('\treact $c000 $0 $0'); A('\tsearchDist 25')   # manned AA: fighters + bombers
    elif unit: A('\tskill 1'); A('\treact $0 $0 $0'); A('\tsearchDist 0')
    A('\t.')
NOOBJ=os.environ.get('RAB_NOOBJ')                 # diagnostic: terrain only
if NOOBJ: dc={k:[] for k in dc}
if os.environ.get('RAB_ONESTRIP'):               # diagnostic: one DTSTRP (airfield) per field, no chains
    dc['A']=[r for r in dc['A'] if r[4]]
for t,lo,la,h,n,nat in dc['A']: obj(t,lo,la,h,'$4003',n,nat)
for t,lo,la,h,n,nat in dc['B']: obj(t,lo,la,h,'$1',n,nat)
for t,lo,la,h,n,nat in dc['G']: obj(t,lo,la,h,'$3',n,nat,unit=True,fight=True)
for t,lo,la,h,n,nat in dc['U']: obj(t,lo,la,h,'$3',n,nat,unit=True)
for t,lo,la,h,n,nat in dc['S']: obj(t,lo,la,h,'$3',n,nat,unit=True,fight=t in FIGHT_SHIPS,alt=0)
for n,lo,la in LABELS:
    X,Z=ft(lo,la); A('special'); A('\tpos %d 0 %d'%(X,Z)); A('\tname \x01'+n+'\x01'); A('\tcolor 48'); A('\ticon -1'); A('\tflags $0'); A('\t.')
NOTILES=os.environ.get('RAB_NOTILES')
if NOTILES: TM=[]; IM=IM[:0]
for x,y,t,r in TM: A('tmap %d %d %d %d'%(x,y,t,r))
for img in IM:
    A('tdic 256')
    blk=[[img[(3-r)*64:(4-r)*64, c*64:(c+1)*64] for c in range(4)] for r in range(4)]
    for r in range(4): A('\t'+' '.join('1' if (blk[r][c]!=255).all() else '0' for c in range(4)))
    for r in range(4): A('\t'+' '.join('1' if (blk[r][c]==255).all() else '0' for c in range(4)))
open(OUT+'/RAB.MM','wb').write(('\r\n'.join(L)+'\r\n').encode('latin1'))
print('objs',sum(len(v) for v in dc.values()),'tiles',len(IM),'tmap',len(TM),'lines',len(L))

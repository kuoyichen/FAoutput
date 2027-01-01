import numpy as np, struct, json, math
exec(open('geo.py').read()); exec(open('objects.py').read())
H=np.load('H.npy')
OUT='/tmp/ph/out'
T=np.load('tiles.npy'); pos=np.load('tilepos.npy')
hdr=open('/tmp/fa1/WTA0.PIC','rb').read()[:64]
names=[]
for img,(tx,ty) in zip(T,pos):
    n='PH%03d%03d'%(tx*4,ty*4); names.append((n,tx*4,ty*4,img))
    open('%s/tiles/%s.PIC'%(OUT,n),'wb').write(hdr+img.tobytes()+open('/tmp/fa1/WTA0.PIC','rb').read()[64+65536:])
L=[]
A=L.append
A('textFormat'); A('map pha.T2'); A('layer day2.LAY 0'); A('clouds 0'); A('wind 65 7')
A('view 4149 %d %d'%ll2ft(-157.96,21.42))
A('sides4 ')
for i in range(64): A('\t$80' if i==8 else '\t$0')
A('time 7 55')
alias=[-10100]
def ft(lon,lat): X,Z=ll2ft(lon,lat); return int(round(X)),int(round(Z))
def cellh(lon,lat):
    X,Z=ll2ft(lon,lat); return int(H[int(Z//CELL_FT),int(X//CELL_FT)])*256
def ang(h):
    h=((h+180)%360)-180; return int(round(h))
NAMEALIAS={}
def obj(t,lon,lat,h,flags,name=None,unit=False,alt=None,fight=False,nat=0,react=None,extra=()):
    X,Z=ft(lon,lat); a=cellh(lon,lat) if alt is None else alt
    A('obj'); A('\ttype '+t); A('\tpos %d %d %d'%(X,a,Z)); A('\tangle %d 0 0'%ang(h)); A('\tnationality3 %d'%nat)
    A('\tflags '+flags); A('\tspeed 0'); A('\talias %d'%alias[0]); alias[0]-=1
    if name: A('\tname \x01'+name+'\x01')  # FA strings are wrapped in \x01
    if name: NAMEALIAS[name]=alias[0]+1
    if react: A('\tskill 3'); A('\treact '+react); A('\tsearchDist 25')   # Kido Butai units
    elif unit and fight: A('\tskill 2'); A('\treact $c000 $0 $0'); A('\tsearchDist 25')   # manned: attack fighters/bombers
    elif unit: A('\tskill 1'); A('\treact $0 $0 $0'); A('\tsearchDist 0')  # Sunday morning: ships ignore everything (Kuoyi) until a mission sets react
    for e in extra: A(e)
    A('\t.')
    return alias[0]+1
for t,lo,la,h,n in AIRFIELDS: obj(t,lo,la,h,'$4003',n)
for t,lo,la,h,n in BUILD: obj(t,lo,la,h,'$1',n)
# route.json (route.py): one ship sails out of the harbor at 10 kt; first leg heading = its start heading
import os as _os
ROUTE=json.load(open('route.json')) if _os.path.exists('route.json') else None
def leg_heading(p,q):
    X1,Z1=ll2ft(*p); X2,Z2=ll2ft(*q); return math.degrees(math.atan2(X2-X1,Z2-Z1))
def waypoints(al,pts,speed=17):
    n=len(pts)-1+2; X0,Z0=ft(*pts[0]); A('waypoint2 %d'%n)
    def W(i,fl,goal,pos2,sp,wng):
        A('\tw_index %d'%i); A('\tw_flags $%x'%fl); A('\tw_goal %d'%goal); A('\tw_next 0'); A('\tw_pos2 '+pos2)
        A('\tw_speed %d'%sp); A('\tw_wng '+wng); A('\tw_react $0 $0 $0'); A('\tw_searchDist 0')
        A('\tw_preferredTargetId2 $0'); A('\tw_name \x01\x01'); A('')
    W(0,1,0,'0   0   %d 0 %d'%(X0,Z0),0,'0 0 0 0')
    for i,p in enumerate(pts[1:]):
        X,Z=ft(*p); W(i+1,4,1,'1   0   %d 0 %d'%(X,Z),speed,'1 0 256 0')
    W(n-1,2,0,'0   0   0 0 0',0,'0 0 0 0')
    A('\tw_for %d'%al); A('\t.')
for t,lo,la,h,n in SHIPS:
    if ROUTE and n==ROUTE['ship']:
        P=ROUTE['points']; h=leg_heading(P[0],P[1])
        al=obj(t,P[0][0],P[0][1],h,'$3',n,unit=True,alt=0); waypoints(al,P)
    else: obj(t,lo,la,h,'$3',n,unit=True,alt=0,fight=n in ACTIVE_SHIPS)
for t,lo,la,h,n in AAA: obj(t,lo,la,h,'$3',n,unit=True,fight=True)
exec(open('strike.py').read()); strike(NAMEALIAS)   # Japanese carrier strike (v11)
for n,lo,la in LABELS:
    X,Z=ft(lo,la); A('special'); A('\tpos %d 0 %d'%(X,Z)); A('\tname \x01'+n+'\x01'); A('\tcolor 48'); A('\ticon -1'); A('\tflags $0'); A('\t.')
for n,x,y,img in names: A('tmap_named %s %d %d'%(n.lower(),x,y))
for n,x,y,img in names:
    A('tdic 256')
    blk=[[img[(3-r)*64:(4-r)*64, c*64:(c+1)*64] for c in range(4)] for r in range(4)]
    for r in range(4): A('\t'+' '.join('1' if (blk[r][c]!=255).all() else '0' for c in range(4)))
    for r in range(4): A('\t'+' '.join('1' if (blk[r][c]==255).all() else '0' for c in range(4)))
open(OUT+'/PHA.MM','wb').write(('\r\n'.join(L)+'\r\n').encode('latin1'))
print('objs',len(AIRFIELDS)+len(BUILD)+len(SHIPS),'tiles',len(names),'lines',len(L))

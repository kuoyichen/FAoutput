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
def obj(t,lon,lat,h,flags,name=None,unit=False,alt=None):
    X,Z=ft(lon,lat); a=cellh(lon,lat) if alt is None else alt
    A('obj'); A('\ttype '+t); A('\tpos %d %d %d'%(X,a,Z)); A('\tangle %d 0 0'%ang(h)); A('\tnationality3 0')
    A('\tflags '+flags); A('\tspeed 0'); A('\talias %d'%alias[0]); alias[0]-=1
    if name: A('\tname \x01'+name+'\x01')  # FA strings are wrapped in \x01
    if unit: A('\tskill 1'); A('\treact $0 $0 $0'); A('\tsearchDist 0')  # Sunday morning: ships ignore everything (Kuoyi) until a mission sets react
    A('\t.')
for t,lo,la,h,n in AIRFIELDS: obj(t,lo,la,h,'$4003',n)
for t,lo,la,h,n in BUILD: obj(t,lo,la,h,'$1',n)
for t,lo,la,h,n in SHIPS: obj(t,lo,la,h,'$3',n,unit=True,alt=0)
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

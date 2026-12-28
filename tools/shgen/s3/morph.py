"""E2C (s1 scaled stock, 10 units/m) -> S-3B Viking morph. Coords (x right, y fwd, z up)."""
import json,sys,numpy as np
def pl(tab,x):
    xs=[a for a,b in tab]; ys=[b for a,b in tab]
    if xs[0]>xs[-1]: xs=xs[::-1]; ys=ys[::-1]
    return float(np.interp(x,xs,ys))
P=dict(EDGE=8, POD_X=32, POD_Z=-9.5, POD_R=6.5, POD_F=32, POD_R_Y=-1, PYL=1.5)
FUS=[(76,76),(64,64),(50,55),(32,42),(16,24),(-22,-11),(-38,-26),(-66,-51),(-90,-72)]
def Y(y): return pl(FUS,y)
def SPAN(s): return s if s<=10 else 10.5+(s-10)*94.1/110
def X(x): return (1 if x>=0 else -1)*SPAN(abs(x))
LEo=lambda s: 14-(s-10)*12/110
TEo=lambda s: -22+(s-8)*10/112
LEn=lambda s: 24+(s-10.5)/94.1*(1.5-24)
TEn=lambda s: -11+(s-10.5)/94.1*(-14.6+11)
BOLD=[(76,-6),(70,-14),(64,-16),(-38,-16),(-66,-14),(-90,-6)]
def nb(y): return pl([(-20,-16),(-72,-3)],y) if y<-20 else -16
def nt(y): return pl([(-48,8),(-72,5)],y) if y<-48 else 8
def wingz(s,z): return z-0.05*max(0,s-10)
def is_roto(x,y,z): return z>=26 and -62<y<16 and abs(x)<=40
def is_pylon(x,y,z): return abs(x)<=4.5 and 9<=z<29 and -46<=y<=-12
def is_nac(x,y,z): return 24<=abs(x)<=40 and -14<=y<=37 and (z<1.5 or y>14) and z<7
def fin_map(y,z):
    # inner fin (old x +-20..22) -> central fin at x 0
    T={(-72,10):(-28,7.5),(-84,10):(-60,4),(-88,12):(-70,6.5),(-88,30):(-86,43),(-78,30):(-75,43)}
    return T.get((y,z))
def F(p,buf=None):
    x,y,z=p; s=abs(x); sg=1 if x>=0 else -1
    if is_roto(x,y,z) or is_pylon(x,y,z): return [x,Y(y),z]          # faces skipped
    if buf in (1,2) or (18<=s<=24 and y<=-70 and z>=10 and fin_map(y,z) and buf is not None and buf>=13 and False):
        q=fin_map(y,z)
        if q: return [0,q[0],q[1]]
    if y<=-70 and s>=36:                    # outer fins (faces skipped) -> follow tailplane tip
        z=min(z,12)
    if y<=-66 and (s>6 or (z>=8 and y<=-70)):   # tailplane
        so=min(s,44); f=(y+90)/((-72-(so-22)*0.1 if so>=22 else -70+so*(-2/22))+90); f=max(0,min(1,f))
        sn=so*40.5/44; t=sn/40.5
        LE=-52+t*(-66+52); TE=-71+t*(-72.5+71)
        zr=nt(TE+f*(LE-TE)) if sn<2 else None
        zn=5.5+t*2.5
        return [sg*sn, TE+f*(LE-TE), zn]
    if is_nac(x,y,z):
        dx=s-33; dz=z+5; u=dx/5; w=dz/9
        yn=P['POD_R_Y']+(y+12)*(P['POD_F']-P['POD_R_Y'])/48
        if z>=1:   # pylon (nacelle top at the wing)
            sn=SPAN(s); wz=wingz(s,z)
            xn=P['POD_X']+(1 if dx>=0 else -1)*P['PYL']
            yn=min(yn,LEn(P['POD_X'])+2)
            return [sg*xn,yn,min(z,wz)]
        r=(u*u+w*w)**.5 or 1
        k=min(1,r)/r
        xn=P['POD_X']+P['POD_R']*u*k; zn=P['POD_Z']+P['POD_R']*w*k
        if abs(y-36)<0.5 or y>=34: pass
        return [sg*xn,yn,zn]
    if s<=12 or (s<=16 and z>=2 and -24<=y<=18):     # fuselage
        yn=Y(y); zn=z
        if y>=64 and z<=0: zn=z-4*(y-64)/12
        if 20<=yn<=48 and z>8: zn=8+(z-8)*0.3
        if yn<-20:
            ob=pl(BOLD,y); ot=8.0
            t=(z-ob)/(ot-ob); zn=nb(yn)+t*(nt(yn)-nb(yn))
        return [x,yn,zn]
    # wing
    so=s; f=(y-TEo(so))/(LEo(so)-TEo(so)); sn=SPAN(so)
    yn=TEn(sn)+f*(LEn(sn)-TEn(sn))
    return [sg*sn,yn,wingz(so,z)]
GEAR_DY=-8
GEAR_X=9                         # v2: F-18 style main legs from the fuselage sides (C4 at the lower side, up MAIN_UP)
MAIN_UP=-12
GROUND=-26                         # v13: gear 2 shorter again (v10 -28, v8 -30); v8 (Kuoyi "前輪伸長三個單位"): nose wheel bottom -14-13-3 = main wheel bottom -12-14-4 = F2 up min
def morph_all(m):
    out={}
    for v in m['verts']:
        b=m['bufs'][v['buf']]; p=v['p']
        if b['id'] in (9,10,11): out[v['id']]=list(p); continue      # C4 gear parts: local coords
        if b['id']==14:                                                 # LOD1 main gear (world): to the fuselage side
            sg=1 if p[0]>=0 else -1; out[v['id']]=[p[0]-sg*13,p[1]+GEAR_DY,p[2]]; continue
        if b['lod']==2 and 28<=abs(p[0])<=36 and p[2]<=-12 and -4<=p[1]<=8:   # LOD2 main gear billboards
            sg=1 if p[0]>=0 else -1; out[v['id']]=[p[0]-sg*13,p[1]+GEAR_DY,p[2]]; continue
        q=F(p,b['id'] if b['lod']==0 else None)
        out[v['id']]=[round(c) for c in q]
    return out
if __name__=='__main__':
    m=json.load(open(sys.argv[1])); json.dump(morph_all(m),open(sys.argv[2],'w'))

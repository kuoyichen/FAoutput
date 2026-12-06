"""KIN.SH (ALZ geometry, old units) -> A6M2b Zero Model 21 (10 units/m) vertex morph.
New outlines from Kuoyi's A6M2b 3-view (2.87 px per unit, nose spinner tip fwd 36, thrust line up 2)."""
import json,sys,numpy as np
def pl(tab,x):
    xs=[a for a,b in tab]; ys=[b for a,b in tab]
    if xs[0]>xs[-1]: xs=xs[::-1]; ys=ys[::-1]
    return float(np.interp(x,xs,ys))
cl=lambda v,a,b:max(a,min(b,v))
K=1.13
# ---------------- fuselage (old tables = ALZ/KIN) ----------------
HW_O=[(33,0.5),(31,3),(29,4),(22,5),(18,5),(15,4.5),(3,6),(-5,6),(-16,5),(-28,4),(-33,3),(-42,1.2),(-47,0.6)]
TOP_O=[(33,2),(31,5),(29,6),(22,7),(18,8),(13,12),(7,13),(5,13),(3,11.5),(-5,10),(-6,9.5),(-14,8),(-16,6.5),(-27,6),(-33,3),(-42,1.5),(-47,1)]
BOT_O=[(33,2),(31,-2),(29,-3),(22,-4),(15,-4),(3,-5),(-16,-5),(-33,-6),(-36,-6),(-42,-4),(-47,-2)]
ZC_O=[(33,2),(-27,2),(-47,0)]
U_MAP=[(33,36),(31,32),(29,30.6),(22,19.5),(18,13.2),(13,9),(7,3),(3,-1),(-5,-6),(-15,-13.5),(-27,-35.3),(-33,-43),(-42,-50.5),(-47,-54.4)]
L_MAP=[(33,36),(31,32),(29,30.6),(22,24),(18,21),(16,19.5),(4,5),(3,3.5),(-3,-5.3),(-5,-7.5),(-16,-19),(-28,-36),(-33,-43),(-42,-50.5),(-47,-54.4)]
HW_N=[(36,0.3),(32,2.3),(30.6,5.0),(28,5.6),(19,5.7),(5,5.7),(-8,5.4),(-19,4.5),(-29,3.5),(-40,2.4),(-50,1.0),(-54.4,0.4)]
TOP_N=[(36,2.0),(32,4.3),(30.6,7.6),(25,8.0),(19.5,8.3),(13.2,9.0),(9,12.9),(2,13.2),(-6,12.6),(-13.5,9.0),(-26,7.3),(-37,5.9),(-45,4.2),(-54.4,1.4)]
BOT_N=[(36,2.0),(32,-0.3),(30.6,-3.8),(25,-4.8),(19,-5.5),(10,-5.7),(-5,-5.6),(-16,-4.3),(-26,-2.6),(-37,-1.2),(-47,0.2),(-54.4,1.0)]
ZC_N=[(36,2),(-30,2),(-54.4,1.1)]
def fus(x,y,z):
    w=cl((z-1)/5,0,1) if -27<y<22 else 0.0
    yn=(1-w)*pl(L_MAP,y)+w*pl(U_MAP,y)
    u=x/pl(HW_O,y); xn=u*pl(HW_N,yn)
    zc=pl(ZC_O,y); zcn=pl(ZC_N,yn)
    if z>=zc: v=(z-zc)/max(0.5,pl(TOP_O,y)-zc); zn=zcn+v*(pl(TOP_N,yn)-zcn)
    else: v=(zc-z)/max(0.5,zc-pl(BOT_O,y)); zn=zcn-v*(zcn-pl(BOT_N,yn))
    return [xn,yn,zn]
# ---------------- wing: inner wing up to the fold hinge (tip panel generated later) ----------------
def LE_O(s): return 16.0
def TE_O(s): return pl([(4,-3),(25,2),(48,6)],s)
def ZW_O(s): return pl([(4,-2.5),(25,-3),(48,-3)],s)
S_O=(4,48); S_N=(6.3,54.0)
DIH=0.0875                                   # 5 deg
def LE_N(s): return 19.5-(s-6.3)*0.0979
def TE_N(s): return -5.3+(s-6.3)*0.1936
def ZW_N(s): return -3.0+0.1*max(0,s-6.3)
def wing(x,y,z):
    s=abs(x); sg=1 if x>=0 else -1
    sn=S_N[0]+(s-S_O[0])*(S_N[1]-S_N[0])/(S_O[1]-S_O[0])
    c=min(1.06,(LE_O(s)-y)/(LE_O(s)-TE_O(s)))
    le,te=LE_N(sn),TE_N(sn)
    yn=le-c*(le-te)
    zn=ZW_N(sn)+(z-ZW_O(s))*1.5*(1-0.5*(sn-6.3)/48)
    return [sg*sn,yn,zn]
def is_wing(x,y,z): return abs(x)>=4 and z<=0 and -8<=y<=17 and not (abs(x)<6.5 and z>-1.5 and y<3)
# ---------------- h-stab ----------------
ST_LE=[(0,-29),(2.5,-29.5),(4,-30),(18.5,-37.3),(21,-38.6),(23,-39.8)]
ST_TE=[(0,-46),(2.5,-45.5),(4,-45),(18.5,-43.3),(21,-42.3),(23,-41.0)]
def stab(x,y,z):
    s=abs(x); sg=1 if x>=0 else -1
    sn=pl([(0,0),(2,2.5),(4,4),(17,21),(18,23)],s)
    leo=pl([(2,-28.5),(4,-28),(17,-31),(18,-32)],s); teo=pl([(2,-40),(17,-39),(18,-38)],s)
    c=cl((leo-y)/(leo-teo),-0.2,1.2)
    le,te=pl(ST_LE,sn),pl(ST_TE,sn)
    return [sg*sn, le-c*(le-te), 3.0+(z-1.5)*1.0]
def is_stab(x,y,z): return y<=-27 and abs(x)>=2 and abs(z-1.5)<=1.6
# ---------------- fin (IDW control points old (x,y,z) -> new) ----------------
FIN_C=[((0,-27,7),(0,-35.3,5.0)),((0,-32,10),(0,-39.3,10.2)),((0,-37,22),(0,-42.8,17.0)),((0,-42,22),(0,-46.5,18.7)),
 ((0,-44,21),(0,-49.5,17.8)),((0,-41,19),(0,-46.2,16.2)),((0,-39,3),(0,-45.5,3.0)),((0,-45,19),(0,-51.8,14.8)),((0,-46,2),(0,-54.4,1.3)),
 ((2,-44,19),(1.5,-50.6,15.6)),((-2,-44,19),(-1.5,-50.6,15.6)),((3,-44,2),(2,-52,1.5)),((-3,-44,2),(-2,-52,1.5)),
 ((0,-33,3),(0,-44,4)),((0,-42,1),(0,-50,2))]
def fin(x,y,z):
    num=np.zeros(3); den=0
    for o,n in FIN_C:
        d=np.sqrt((x-o[0])**2+(y-o[1])**2+(z-o[2])**2)
        if d<1e-6: return list(n)
        w=1/d**3; num+=w*(np.array(n)-np.array(o)); den+=w
    q=np.array([x,y,z])+num/den
    return [x*0.8 if abs(x)<1.5 else q[0],q[1],q[2]]
def is_fin(x,y,z): return abs(x)<=3.5 and y<=-26.5 and (z>=6.5 or (abs(y+46)<0.6 and abs(z-2)<0.6))
# ---------------- prop / spinner ----------------
PR=14.5/16
def is_prop(x,y,z): return y>=31.5 and (abs(x)>=10 or abs(z-2)>=10)
def prop(x,y,z): return [x*PR,34.0,2.0+(z-2)*PR]
def is_hub(x,y,z): return y>=31.5 and abs(x)<=2 and abs(z-2)<=2
def hub(x,y,z): return [x*1.1,32+(y-31)*2,2.0+(z-2)*1.1]
def F(p,kind=None):
    x,y,z=p
    if kind=='fin' or (kind is None and is_fin(x,y,z)): return fin(x,y,z)
    if is_prop(x,y,z): return prop(x,y,z)
    if is_hub(x,y,z): return hub(x,y,z)
    if is_stab(x,y,z): return stab(x,y,z)
    if is_wing(x,y,z): return wing(x,y,z)
    return fus(x,y,z)
RIGID={4:(0,-30,-5),5:(0,-34,-6),6:(0,-36,-5)}
GEAR_K=1.2
def morph_all(m):
    out={}
    for v in m['verts']:
        b=m['bufs'][v['buf']]; p=v['p']
        if b['id'] in (1,2): q=[c*GEAR_K for c in p]
        elif b['id'] in RIGID:
            a=RIGID[b['id']]; fa=F(a); q=[fa[i]+K*(p[i]-a[i]) for i in range(3)]
        elif b['id'] in (7,8,9): q=F(p,'fin')
        else: q=F(p)
        out[v['id']]=[round(c) for c in q]
    return out
if __name__=='__main__':
    m=json.load(open(sys.argv[1])); json.dump(morph_all(m),open(sys.argv[2],'w'))

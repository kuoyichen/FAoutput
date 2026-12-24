"""stock A7.SH -> A-7 line drawing. p = [x, fwd, up] SH units (nose tip fwd 69). Line scale 2.09 px/unit, side datum row 281 = up 0."""
import json,sys,numpy as np
def pl(t,x): t=sorted(t); return float(np.interp(x,[a for a,b in t],[b for a,b in t]))
# fuselage stations: fwd remap (wing-root TE ring goes aft like the drawing)
G=[(80,80),(69,69),(7,7),(-7,-11),(-9,-12.5),(-16,-19.5),(-17,-20.3),(-18,-21.2),(-19,-22),(-27,-28.5),(-37,-37),(-120,-120)]
g=lambda s: pl(G,s)
ST=[(69,-1),(67,4),(64,11),(-16,11),(-27,12),(-54,12),(-55,6),(-70,6)]
SB=[(69,-1),(67,-5),(64,-13),(40,-14),(-16,-14),(-18,-13.5),(-30,-11.5),(-40,-9.7),(-55,-7),(-66,-5),(-70,-5)]
LT=[(69,-1),(67,1.6),(64,3.4),(60.4,5.3),(57.5,7.2),(54.6,8.1),(51.8,9.6),(48.9,10.0),(46,10.5),(37,10.5),(31,10.0),(20,9.6),
    (-20,9.6),(-29.5,10.5),(-37,10.9),(-54,10.9),(-55,5.6),(-70,5.6)]
LB=[(69,-1),(67,-3.6),(64,-10),(57.5,-11),(46,-11.5),(23,-12),(-11,-12),(-17,-11),(-23,-10.5),(-28.6,-10),(-34,-9.6),(-40,-8.6),
    (-46,-7.7),(-52,-6.7),(-57,-5.3),(-60,-4.8),(-66,-4.0),(-70,-4)]
SW=[(69,0.3),(67,4),(64,6),(40,6),(7,7),(-16,7),(-55,6),(-66,5),(-70,5)]
LW=[(69,0.3),(67,2.8),(64,5.0),(40,7.2),(31.7,7.7),(26,8.1),(-40,8.1),(-55,6.9),(-66,5.5),(-70,5.5)]
def C(s): return min(69,max(-70,s))
def vz(s,z):
    sb,st=pl(SB,C(s)),pl(ST,C(s)); gs=C(g(s)); lb,lt=pl(LB,gs),pl(LT,gs)
    if st-sb<0.3: return z+(lb+lt)/2-(sb+st)/2
    return lb+(z-sb)*(lt-lb)/(st-sb)
def kx(s): return pl(LW,C(g(s)))/pl(SW,C(s))
# wing (top view): SH LE/TE vs x ; line LE/TE vs new x
WLE=[(7,22.3),(33,2.5),(57,-19)]; WTE=[(7,-19),(34,-25),(57,-31)]
def wx(x): return 8.1+(x-7)*(57.5-8.1)/50
def lle(X): return 18-(X-10)*0.866
def lte(X): return -21.5-(X-9)*0.293 if X<56.5 else -35.0
# stab
SLE=[(6,-41),(25,-62),(28,-66)]; STE=[(6,-55),(28,-71)]
SLL=[(7.4,-44),(9,-45.8),(17,-54),(24.4,-61.5),(26,-63.3)]; STL=[(7.4,-62.3),(25,-67.8),(26,-68)]
def sx(x): return 7.4+(x-6)*(26-7.4)/22
# fin (side view), param by SH height z
zl=lambda z: 10.88+(z-12)*(32-10.88)/31
FLE=[(12,-27),(13,-33),(16,-37),(18,-39),(43,-61)];   FLEn=[(12,-27.5),(13,-30.2),(16,-34.6),(18,-36.7),(43,-60)]
FTE=[(9,-61),(38,-69.5),(43,-69)];                    FTEn=[(9,-65),(38,-68.3),(43,-68)]
def F(p,buf=0):
    x,y,z=[float(c) for c in p]; s=y; X=abs(x); sg=1 if x>=0 else -1
    if (buf in (1,2,3) and X<=5.5) or (X<=1.5 and s<-30 and z>=9):          # fin + rudder
        a,b=pl(FLE,z),pl(FTE,z); u=(s-a)/(b-a); an,bn=pl(FLEn,z),pl(FTEn,z)
        return [x, an+u*(bn-an), zl(z)]
    if s<-38 and X>=6 and abs(z)<=2.5:                                       # stab
        a,b=pl(SLE,X),pl(STE,X); u=(s-a)/(b-a); Xn=sx(X); an,bn=pl(SLL,Xn),pl(STL,Xn)
        return [sg*Xn, an+u*(bn-an), vz(-45,z)]
    if X>7.5 and s>-38:                                                      # wing
        a,b=pl(WLE,X),pl(WTE,X); u=(s-a)/(b-a); Xn=wx(X); an,bn=lle(Xn),lte(Xn)
        return [sg*Xn, an+u*(bn-an), vz(max(s,-30),z)]
    return [x*kx(s), g(s), vz(s,z)]                                          # fuselage
if __name__=='__main__':
    m=json.load(open(sys.argv[1])); B={b['id']:b for b in m['bufs']}; out={}
    for v in m['verts']:
        b=B[v['buf']]
        if b['lod']==2 or v['buf'] in range(10,16): continue     # far LOD (own scale) and gear (local C4 coords) kept
        out[v['id']]=[round(c) for c in F(v['p'],v['buf'])]
    json.dump(out,open(sys.argv[2],'w')); print(len(out),'verts moved')

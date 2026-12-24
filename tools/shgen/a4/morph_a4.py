"""stock A4.SH -> A-4M line drawing. p=[x,fwd,up] SH units (~0.102 m), nose tip fwd 60."""
import json,sys,numpy as np
def pl(t,x): return float(np.interp(x,[a for a,b in t],[b for a,b in t]))
# fuselage spine top (model) and wanted change, y descending -> sort
T=[(60,-9),(56,-6),(50,-4.1),(44,-2),(41,-1),(38,1),(37,3),(36,4),(32,6),(26,7),(21,6),(14,9),(0,8.6),(-14,7),(-27,9)]
D=[(60,0),(41,0),(38,0),(37,-0.6),(36,-1.0),(32,-1.0),(26,-1.5),(21,-1.0),(14,-1.7),(0,-1.4),(-14,-1.4),(-27,-1.6)]
B=[(60,-9),(56,-9.8),(52,-10),(10,-9.5),(-10,-8.7),(-18,-8.3),(-26,-8),(-30,-7.4),(-45,-5),(-56,-2),(-60,-2)]
DB=[(60,0),(-16,0),(-24,-0.5),(-30,-0.7),(-45,-1.8),(-50,-1.8),(-56,-1.6),(-60,-1.6)]
S=lambda t: sorted(t)
T,D,B,DB=S(T),S(D),S(B),S(DB)
# fin: model LE (z->y), target LE (z'->y'), TE -60 both
FLE_M=[(9,-28),(11,-33),(26,-52),(27,-55)]
FLE_T=[(7.4,-28),(8.9,-32),(10.1,-34),(11.6,-36),(14.9,-40),(18.3,-44),(21.7,-48),(25.1,-52),(26.2,-54)]
def fin(x,y,z):
    zn=7.4+(z-9)*(26.2-7.4)/(27-9)
    u=(y-pl(FLE_M,z))/(-60-pl(FLE_M,z))
    lt=pl(FLE_T,zn); return [x,lt+u*(-60-lt),zn]
STAB={-54:(16,-52),-55:(16,-53),-56:(17,-55),-59:(17,-58)}   # tip points (LOD0 -54/-56/-59, LOD1 -55/-59)
def stab(x,y,z):
    sg=1 if x>=0 else -1
    if abs(x)<1: return [0,-39 if y>-50 else -58,z-2]
    X,Y=STAB[int(y)]; return [sg*X,Y,z-2]
def F(p):
    x,y,z=[float(c) for c in p]
    if y<=-27 and abs(x)<=2 and z>=8.5: return fin(x,y,z)
    if y<=-42 and 4<z<9 and (abs(x)>=4 or y>=-60) and not (abs(x)<=2 and y<-59.5): 
        if abs(x)>=4 or (abs(x)<1 and z==7 and y in (-43,-59)): return stab(x,y,z)
    if y<=-27.5: t,d=4,0.0
    else: t,d=pl(T,y),pl(D,y)
    b,db=pl(B,y),pl(DB,y)
    if abs(x)>9: return [x,y,z]                         # wing untouched
    z0=0.5 if y>=10 else 2.0; zm=0.0 if y>-50 else 1.0
    w=float(np.clip((z-z0)/max(t-z0,0.5),0,1))
    if 24<y<=41 and abs(x)<=1 and z>=4.5: d,w=-1.0,1.0  # pilot billboard top + canopy top
    wb=float(np.clip((zm-z)/max(zm-b,0.5),0,1)) if abs(x)<=6 else 0.0
    return [x,y,z+d*w+db*wb]
def rnd(v): return int(np.floor(v+0.5))
def setup(m): pass
if __name__=='__main__':
    m=json.load(open(sys.argv[1])); out={}
    for v in m['verts']:
        if m['bufs'][v['buf']]['sub']: continue
        q=[rnd(c) for c in F(v['p'])]
        if q!=v['p']: out[v['id']]=q
    json.dump(out,open(sys.argv[2],'w')); print(len(out),'moved',file=sys.stderr)

"""stock F16.SH -> F-16A line drawing (Kuoyi 2026-12-27). p=[x,fwd,up] SH units (10/m); s = 88-fwd (nose tip s 0)."""
import json,sys,numpy as np
def pl(t,x): return float(np.interp(x,[a for a,b in t],[b for a,b in t]))
def cl(v,a,b): return max(a,min(b,v))
NOSE=88.0
# wing/strake leading edge (s) by |x|: stock and drawing; trailing edge 108.9 -> 107.1
LE_SH=[(5.5,22.0),(6,25.8),(8,41.4),(10,49.4),(12,56.1),(14,63.5),(16,68.7),(20,71.8),(30,79.4),(40,87.1),(46,91.7),(52,96.3)]
DLE=[(5.5,4.0),(10,4.8),(13,5.2),(16,3.0),(20,2.8),(30,3.1),(40,4.0),(52,4.0)]
TE_SH=108.9; DTE=-1.8
# fin: stock LE/TE by up, drawing LE/TE by new up; height 39.1 -> 33.6 above root 9.5
FIN_K=(33.6-9.5)/(39.1-9.5)
FLE_SH=[(9.5,100.5),(10,102.5),(14,112.6),(20,118.4),(24,120.9),(28,126.1),(32,130.1),(36,133.7),(39.5,137)]
FTE_SH=[(9.5,137.7),(14,137.7),(20,139.9),(24,141.1),(28,142.6),(32,143.9),(36,145.4),(39.5,146.3)]
FLE_R=[(9.5,101.4),(10,103.4),(14,113.2),(20,119.6),(24,124.2),(28,128.2),(32,132.5),(34,134.5)]
FTE_R=[(9.5,135.0),(14,135.9),(20,138.7),(24,140.5),(28,142.3),(32,144.2),(34,144.8)]
# stab: same LE, TE 146.9 -> 140.5, tip x 29.1 -> 27.6
SLE=[(9,120),(12,121.8),(14,123.3),(16,125.2),(20,128.5),(24,131.9),(26,133.4),(30,136.2)]
STE_SH,STE_R=146.9,140.5
# aft body: s>108 compressed so the nozzle end 146.9 -> 142.5
def aft(s): return s if s<=108 else 108+(s-108)*(142.5-108)/(146.9-108)
# spine/canopy hump lowering (drawing top line), by s
TOP=[(36,0),(42,-0.5),(48,-0.9),(54,-0.8),(57,-1.0),(66,-1.5),(96,-1.5),(102,-0.5),(108,0)]
TOPN=[(12,0),(15,-0.5),(18,-0.9),(21,-0.5),(25,0)]
AB=[(112,0),(120,1.2),(126,1.5),(132,1.6),(138,2.0),(146,2.0)]
BB=[(86,0),(92,1.4),(100,1.2),(106,0)]
# nose: tip up, chin up, plan narrower
NT=[(0,0.9),(12,0)]
BL=[(0,0),(9,0.5),(15,1.8),(21,2.0),(27,1.8),(33,1.6),(39,1.2),(42,0)]
XS=[(12,1),(15,0.95),(18,0.86),(21,0.8),(24,0.83),(27,0.86),(30,0.9),(36,0.95),(42,1)]
def F(p,buf=0):
    x,f,u=[float(c) for c in p]; s=NOSE-f; X=abs(x); sg=1 if x>=0 else -1
    if buf in (17,20): return [x,f+4.4,u]                       # afterburner flame rides with the nozzle
    # fin (and rudder poses)
    if X<=3.5 and u>=9.5 and s>=98:
        un=9.5+(u-9.5)*FIN_K
        fr=cl((s-pl(FLE_SH,u))/(pl(FTE_SH,u)-pl(FLE_SH,u)),0,1)
        sf=pl(FLE_R,un)+fr*(pl(FTE_R,un)-pl(FLE_R,un))
        w=cl((u-9.5)/1.5,0,1); sn=w*sf+(1-w)*aft(s)
        return [x,NOSE-sn,un]
    # stabilator
    if s>=115 and X>=9 and -4<=u<=4:
        le=pl(SLE,X); fr=cl((s-le)/(STE_SH-le),0,1)
        Xn=X if X<=11 else 11+(X-11)*0.94
        sn=pl(SLE,Xn)+fr*(STE_R-pl(SLE,Xn))
        return [sg*Xn,NOSE-sn,u]
    # wing + strake (planform band)
    le=pl(LE_SH,X)
    if buf in (8,9,10,11) or X>=46 or (X>=5.5 and -3.5<=u<=5 and le-3<=s<=TE_SH+1.5):
        fr=cl((s-le)/(TE_SH-le),0,1); dle=pl(DLE,X)
        sn=s+dle+fr*(DTE-dle)
        Xn=X if X<=12 else 12+(X-12)*0.975
        return [sg*Xn,NOSE-sn,u]
    # body
    sn=aft(s); un=u; xn=x
    if u>4: un+=pl(TOP,s)*cl((u-4)/4,0,1)
    un+=pl(NT,s)
    if u>1: un+=pl(TOPN,s)*cl((u-1)/3,0,1)
    if u<0 and s>=112: un+=pl(AB,s)*cl(-u/5,0,1)
    if u<0: un+=pl(BL,s)*cl(-u/3,0,1)
    if s<42: xn=x*pl(XS,s)
    if u<=-2 and 36<=s<=80 and X<=11:                        # intake lip + lower forward fuselage 3.4 forward
        sn-=3.4*cl((80-s)/18,0,1)*cl((-u-2)/2,0,1)
    if u<-6 and 100<=s<=120 and X>=3: un+=(-6+(u+6)*0.67)-u  # ventral fins shallower
    return [xn,NOSE-sn,un]
if __name__=='__main__':
    v=json.load(open(sys.argv[1])); res={}
    gear=set(range(1,8))   # C4 parts (local coords): moved via their C4 records
    for q in v['verts']:
        b=q['buf']
        if b in gear: continue
        if b==19:   # LOD1 gear (static, down): nose +6.5, mains +10 fwd (LOD1 mains sat 6 aft of LOD0's)
            p=q['p']; n=[p[0],p[1]+(6.5 if 88-p[1]<75 else 10),p[2]]
        else: n=F(q['p'],b)
        n=[int(round(c)) for c in n]
        if n!=q['p']: res[str(q['id'])]=n
    json.dump(res,open(sys.argv[2],'w')); print(len(res),'verts moved')

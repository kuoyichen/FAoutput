"""BUC.SH (FA's F-101B stand-in, Buccaneer geometry) -> F-101A line drawing.
p = [x, fwd, up] SH units. Drawing: 2.0 px/unit, nose tip fwd 105, side datum: up 0 = row 72."""
import json,sys,numpy as np
def pl(t,x): t=sorted(t); return float(np.interp(x,[a for a,b in t],[b for a,b in t]))
# body station map (BUC fwd -> new fwd)
G=[(95,105),(89,99),(83,93),(79,88),(72,78),(70,76),(59,62),(48,31),(11,8),(-27,-36),(-67,-64),(-91,-100)]
GN=[(48,31),(43,28.5),(27,19),(11,6),(-27,-36),(-67,-64),(-91,-100)]          # nacelle (|x|>=8.5) station map
g=lambda s: pl(G,s); gn=lambda s: pl(GN,s)
# BUC body top/bottom (no canopy / fin)
ST=[(95,-1),(79,2),(72,4),(48,4),(43,6),(11,8),(-27,12),(-67,4),(-91,-1)]
SB=[(95,-1),(79,-5),(72,-7),(48,-9),(-27,-9),(-67,-6),(-91,-1)]
# F-101 top/bottom (new fwd)
LT=[(105,-3),(102,-0.8),(99,0.5),(96,1.7),(93,2.5),(90,3.2),(87,4.0),(84,4.7),(81,5.2),(78,6.0),(76,6.5),(62,8.0),(47,9.6),(44,10.4),(30,10.7),
    (-40,10.7),(-64,10.7),(-100,9.5)]
LB=[(105,-3),(102,-4.5),(99,-5.5),(96,-6.3),(93,-6.8),(90,-7.3),(87,-7.5),(84,-7.8),(-48,-7.8),(-51,-7.3),(-54,-5.8),(-57,-5.0),(-60,-4.3),
    (-64,-1.5),(-69,1.0),(-75,3.5),(-84,4.5),(-90,5.3),(-100,6.5)]
# BUC half widths: inner fuselage / nacelle outer
WB=[(95,0),(89,2),(79,4),(72,6),(48,6),(11,6),(-27,6),(-67,5),(-91,0.01)]
# F-101 fuselage half width (no intakes) and nacelle outer
WF=[(105,0.3),(102,2.1),(99,3.5),(96,4.4),(93,5.2),(90,5.7),(87,6.2),(84,6.6),(81,7.1),(78,7.4),(75,7.7),(72,7.9),(66,8.4),(60,9.0),(54,9.4),
    (48,9.6),(40,9.8),(31,10.3),(19,10.5),(6,10.5),(-36,10.0),(-48,9.0),(-64,5.3),(-75,4.0),(-100,1.5)]
WN=[(31,19.0),(19,20.0),(6,16.5),(-12,13.5),(-36,11.5),(-48,10.5),(-64,6.0),(-100,1.6)]
def vz(s,z,f):
    sb,st=pl(SB,s),pl(ST,s); lb,lt=pl(LB,f),pl(LT,f)
    if st-sb<0.3: return z+(lb+lt)/2-(sb+st)/2
    return lb+(z-sb)*(lt-lb)/(st-sb)
def bx(x,s,f,nac):
    X=abs(x); sg=1 if x>=0 else -1
    wb=pl(WB,s); wf=pl(WF,f)
    if s>48.5 or s<-27.5 or X<=wb+0.01:
        return sg*X*wf/max(wb,0.01)
    # nacelle band 6..12.5
    wn=pl(WN,f); return sg*(wf+(X-wb)/(12.5-wb)*(wn-wf)) if X<=12.5 else sg*(wn+(X-12.5)*0.5)
# canopy (single seat): BUC canopy station -> new, z by its own map
GC=[(72,79),(70,77),(59,63),(58,60),(48,52),(43,47),(41,45)]
def canopy(x,s,z):
    f=pl(GC,s)
    # base z 4 -> sill, top 11 -> 13.2
    sill=pl([(79,6.0),(77,6.4),(63,8.3),(47,9.8),(45,10.2)],f)
    top=pl([(79,6.0),(77,7.0),(63,13.0),(60,13.2),(52,12.6),(47,11.2),(45,10.9)],f)
    zb=4 if s>44 else 6; zt=pl([(72,4),(70,4),(58,11),(41,10)],s)
    zn=sill+(z-zb)*(top-sill)/max(zt-zb,1e-3) if z>zb else sill+(z-zb)*0.5
    return [x*1.15, f, zn]
# fin / stab explicit (coordinate keyed: same in every LOD)
FIN={(-1,-26,12):(-1,-40,11),(1,-26,12):(1,-40,11),(0,-41,15):(0,-50,14.5),(0,-50,21):(0,-70,29),(0,-50,28):(0,-74,33.8),
     (0,-51,24):(0,-72.5,31.5),(0,-61,5):(0,-90,11),(0,-66,21):(0,-94,29),(0,-68,24):(0,-93,31.5),(0,-70,21):(0,-99.5,29.5),
     (0,-67,4):(0,-95,10.5),(3,-69,21):(3,-98.5,29.5),(-3,-69,21):(-3,-98.5,29.5),(3,-64,4):(3,-94,10.5),(-3,-64,4):(-3,-94,10.5),
     (0,-75,21):(0,-101.5,30),(0,-75,28):(0,-101.5,33),(-19,-61,24):(-24.2,-93.2,31.5),(19,-61,24):(24.2,-93.2,31.5),
     (-19,-70,24):(-24.2,-101.8,31.5),(19,-70,24):(24.2,-101.8,31.5)}
# wing: BUC LE (12,27)->(57,-6) straight TE -27 ; new planform
def bLE(X): return 27-(X-12)*33/45
def nLE(X): return pl([(12,28),(19.9,28),(20,17.2),(22,15.3),(60.5,-20.9)],X)
def nTE(X): return pl([(12,-32.2),(20,-27.5),(30,-22),(60.5,-32.5)],X)
def wing(x,s,z):
    X=abs(x); sg=1 if x>=0 else -1
    u=(s-bLE(X))/(-27-bLE(X)); u=min(1.0,max(0.0,u)); t=(X-12)/(57.5-12)
    # new root at chordwise u : LE root (20,19) .. TE root (11.5,-36)
    rx=20-u*8.5; Xn=rx+t*(60.5-rx)
    a,b=nLE(Xn),nTE(Xn); sn=a+u*(b-a)
    # root LE point exactly at (20,19)
    zn=-1+ (z+1)
    return [sg*Xn, sn, zn]
FLX={9:5,5:2,13:8,12:7.2}; FLS={-27:-62,-59:-90}; FLZ={-2:-1.5,-5:-4.5,2:1.5}
def flame(p):
    x,y,z=[int(round(c)) for c in p]; return [(1 if x>0 else -1)*FLX[abs(x)], FLS[y], FLZ[z]]
NACF=set()
def F(p,buf=0,vid=-1):
    if buf==13: return flame(p)
    if buf in (9,10,11,12): return wing(*[float(c) for c in p])
    x,y,z=[float(c) for c in p]; s=y; X=abs(x)
    k=(int(round(x)),int(round(y)),int(round(z)))
    if k in FIN: return list(FIN[k])
    if s<-25 and z>=4.5 and X<=1.5: # other fin points (LOD1/2): IDW of the explicit fin points
        W=0; D=np.zeros(3)
        for (a,b,c),q in FIN.items():
            if abs(a)>3: continue
            dd=((b-s)**2+(c-z)**2)**0.5+1e-6; w=dd**-3; W+=w; D+=w*(np.array(q)-np.array([a,b,c]))
        return list(np.array([x,s,z])+D/W)
    if X>13.5 and -28<=s<=28 and abs(z+1)<=1.5:   # wing
        return wing(x,s,z)
    if 40<=s<=72.5 and X<=5.5 and z>=4 and not (s==72 and z<=3.5):  # canopy
        if not (s>=71.5 and X>=3.5): return canopy(x,s,z)
    nac = (X>=8.5 and -27.5<=s<=48.5) or vid in NACF
    f = gn(s) if nac else g(s)
    return [bx(x,s,f,nac), f, vz(s,z,f)]
if __name__=='__main__':
    m=json.load(open(sys.argv[1])); B={b['id']:b for b in m['bufs']}; out={}
    P={v['id']:v['p'] for v in m['verts']}
    for f in m['faces']:
        if f['col']==158 and all(abs(P[i][1]-48)<0.6 for i in f['vids']) and len(f['vids'])>=5: NACF.update(f['vids'])
    print('intake verts',sorted(NACF))
    for v in m['verts']:
        b=B[v['buf']]
        if v['buf'] in (1,2,3): continue
        out[v['id']]=[int(round(c)) for c in F(v['p'],v['buf'],v['id'])]
    json.dump(out,open(sys.argv[2],'w')); print(len(out),'verts moved')

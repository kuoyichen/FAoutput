"""F16_2: Kuoyi's hand-edited F16.SH (src/F16_kuoyi.SH) + fixes from the overlap/penetration check + shorter gear + smaller canopy.
usage: python3 f16k_fix.py VERTS.json FACES.json map.json   (vexp / fexp of Kuoyi's file) -> vertex map for apply.cjs
       python3 f16k_fix.py --uv IN.SH FACES.json OUT.SH FACES_KUOYI.json  (after apply.cjs: gear/door UV crop + F2 ymin)"""
import json,sys,struct,math
import os
D=int(os.environ.get('GEAR_D','0'))   # F16_2/3: 6 = gear one main wheel shorter; Kuoyi 2026-12-28 wanted the original length back -> 0
CANOPY={(4,42,7):(3,42,7),(-4,42,7):(-3,42,7),(5,52,7):(4,52,7),(-5,52,7):(-4,52,7),       # sill 20% narrower
        (0,43,13):(0,43,12),(0,51,12):(0,51,11),(2,43,11):(2,43,10),(-2,43,11):(-2,43,10),(2,51,11):(2,51,10),(-2,51,11):(-2,51,10)}  # bubble 1 lower
FIXES={(0,-9,7):(0,-9,9),                        # fin-root fairing ridge start back on the spine (u7 was under the spine faces -> drawn through)
       (51,-11,0):(50,-11,0),(51,-11,2):(50,-11,2),(51,-10,1):(50,-10,1)}   # right wing tip LE back to the rail's inner face (x51 cut into the rail box)
# Kuoyi 2026-12-28: nose back to stock (his chin +1 at fwd 62/70 and nose top -1 at fwd 70 undone)
NOSE={(-4,70,-2):(-4,70,-3),(2,70,-3):(2,70,-4),(-2,70,-3):(-2,70,-4),(-5,62,-2):(-5,62,-3),(5,62,-2):(5,62,-3),
      (4,70,-2):(4,70,-3),(2,62,-3):(2,62,-4),(-2,62,-3):(-2,62,-4),(1,70,4):(1,70,5),(-1,70,4):(-1,70,5)}
LOD1_CANOPY={(4,41,7):(3,41,7),(-4,41,7):(-3,41,7),(4,49,7):(3,49,7),(-4,49,7):(-3,49,7)}
def rudder(p,sg):
    # deflected rudder poses (buf 12/13) rebuilt from Kuoyi's new neutral rudder (buf 14): rotate its TE about the hinge 37 deg
    H0,H1,T0,T1=(0,-40,11),(0,-60,33),(0,-54,11),(0,-64,33); a=math.radians(37)
    def rot(H,T): dx,df=T[0]-H[0],T[1]-H[1]; return [round(H[0]+sg*(-df)*math.sin(a)),round(H[1]+df*math.cos(a)),T[2]]
    x,f,u=p
    if u<20: return list(H0) if abs(f+40)<1 and x==0 else rot(H0,T0)
    return list(H1) if x==0 else rot(H1,T1)
def vmap(vj):
    V=json.load(open(vj))['verts']; res={}
    for q in V:
        b=q['buf']; p=tuple(q['p']); n=None
        if b==0: n=CANOPY.get(p) or FIXES.get(p) or NOSE.get(p)
        elif D==0 and b in (1,2,3,4,5,6,7,19): n=None
        elif b in (2,4,7) and p[2]==-13: n=(p[0],p[1],-13+D)                 # gear leg billboards: wheel end up D
        elif b in (1,3) and p[2]==-9: n=(p[0],p[1],-7)                       # main doors 2 shorter
        elif b==5 and p[2]==-7: n=(p[0],p[1],-4)                             # nose door 3 shorter
        elif b==6 and p[2] in (-7,-6): n=(p[0],p[1],p[2]+3)                   # nose gear drag brace: lower end 3 up (meets the shorter strut above the wheel)
        elif b in (12,13): n=rudder(p,1 if b==12 else -1)
        elif b==17: n=(p[0],p[1]-2,p[2])                                      # flame follows the nozzle Kuoyi moved 2 aft
        elif b==18: n=LOD1_CANOPY.get(p)
        elif b==19:                                                           # LOD1 gear
            x,f,u=p
            if abs(x)>=3:   n=(x,f,u+D) if u<=-14 else None                  # mains
            elif u<=-15:    n=(x,f,u+5)                                       # nose wheel
            elif u==-14:    n=(x,f,u+4)                                       # nose fork
        if n and list(n)!=q['p']: res[str(q['id'])]=list(n)
    return res
def uvfix(inp,fj,out,fj0):
    """UVs of the gear/door billboards from an affine fit of each face's ORIGINAL corners (Kuoyi's file):
    legs: picture moves up D with the wheel, strut top cropped; nose door: bottom cropped."""
    import numpy as np
    d=bytearray(open(inp,'rb').read()); c0=0x400
    if D==0: open(out,'wb').write(d); return
    F0={f['o']:f for f in json.load(open(fj0))}
    for f in json.load(open(fj)):
        if not f['uv'] or f['buf'] not in (2,4,5,7) or f['lod']!=0: continue
        o=F0[f['o']]; P0=np.array(o['P'],float); U0=np.array(o['uv'],float)
        A=np.linalg.lstsq(np.c_[P0,np.ones(len(P0))],U0,rcond=None)[0]
        P=np.array(f['P'],float)
        if f['buf']!=5:
            # wheel-end corners keep their UV; other corners take the picture from D lower, measured along the face's own
            # slope (down direction projected into the original plane: the slanted front-view struts lean in x)
            n=np.cross(P0[1]-P0[0],P0[2]-P0[0]); n/=np.linalg.norm(n); dn=np.array([0,0,-1.0])-n*n[2]*-1.0; dn/=-dn[2]
            lo=P0[:,2].min(); P=np.array([P0[i] if P0[i,2]==lo else P0[i]+dn*D for i in range(len(P0))])
        uv=np.rint(np.c_[P,np.ones(len(P))]@A).astype(int).tolist()
        for i,(a_,b_) in enumerate(uv):
            if f['fl']&0x100: d[c0+f['uvAt']+2*i:c0+f['uvAt']+2*i+2]=bytes([a_,b_])
            else: struct.pack_into('<HH',d,c0+f['uvAt']+4*i,a_,b_)
    # F2 bbox ymin (resting height): gear bottom -21 -> -15
    t=0x12+struct.unpack_from('<h',d,c0+0x10)[0]; assert d[c0+0xE]==0xF2
    yo=c0+t+8; assert struct.unpack_from('<h',d,yo)[0]==-21; struct.pack_into('<h',d,yo,-21+D)
    open(out,'wb').write(d)
if __name__=='__main__':
    if sys.argv[1]=='--uv': uvfix(*sys.argv[2:6])
    else: m=vmap(sys.argv[1]); json.dump(m,open(sys.argv[3],'w')); print(len(m),'verts moved')

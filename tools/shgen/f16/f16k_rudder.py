"""F16_8: rudder deflected poses (bufs 12 right / 13 left) rebuilt from the neutral rudder (buf 14) of Kuoyi's fin edit
(src/F16_kuoyi3.SH): hinge corners kept, trailing-edge corners rotated 37 deg about the hinge (stock angle), UVs copied
from the neutral faces corner by corner.
usage: python3 f16k_rudder.py VERTS.json map.json                   -> vertex map for apply.cjs
       python3 f16k_rudder.py --uv IN.SH FACES.json OUT.SH          (after apply.cjs)"""
import json,sys,struct,math
A=math.radians(37)
def roles(V):
    n=[tuple(v['p']) for v in V if v['buf']==14]
    lo=sorted([p for p in n if p[2]==min(q[2] for q in n)],key=lambda p:-p[1]); hi=sorted([p for p in n if p[2]==max(q[2] for q in n)],key=lambda p:-p[1])
    H0,T0=lo; H1,T1=hi
    return H0,T0,H1,T1
def rot(H,T,s): df=T[1]-H[1]; return (s*round(-df*math.sin(A)),H[1]+round(df*math.cos(A)),T[2])
def poses(V):
    H0,T0,H1,T1=roles(V); out={}
    for b,s in ((12,1),(13,-1)): out[b]={'H0':H0,'T0':rot(H0,T0,s),'H1':H1,'T1':rot(H1,T1,s)}
    return out,{'H0':H0,'T0':T0,'H1':H1,'T1':T1}
def role_of(p,b,V):
    # stock layout: corner by position (hinge x==0 lower/upper, TE x!=0 lower/upper)
    lo=p[2]<20
    if p[0]==0: return 'H0' if lo else 'H1'
    return 'T0' if lo else 'T1'
def vmap(vj):
    V=json.load(open(vj))['verts']; P,_=poses(V); res={}
    for v in V:
        if v['buf'] in (12,13):
            r=role_of(v['p'],v['buf'],V); res[str(v['id'])]=list(P[v['buf']][r])
    return res
def uvfix(inp,fj,out):
    F=json.load(open(fj)); d=bytearray(open(inp,'rb').read()); c0=0x400
    neu=[f for f in F if f['buf']==14 and f['uv']][0]; UV={tuple(p):tuple(u) for p,u in zip(neu['P'],neu['uv'])}
    H0,T0,H1,T1=sorted(UV,key=lambda p:(p[2],-p[1])); U={'H0':UV[H0],'T0':UV[T0],'H1':UV[H1],'T1':UV[T1]}
    for f in F:
        if f['buf'] not in (12,13) or not f['uv']: continue
        for i,p in enumerate(f['P']):
            lo=p[2]<20; r=('H0' if lo else 'H1') if p[0]==0 else ('T0' if lo else 'T1'); a,b=U[r]
            if f['fl']&0x100: d[c0+f['uvAt']+2*i:c0+f['uvAt']+2*i+2]=bytes([a,b])
            else: struct.pack_into('<HH',d,c0+f['uvAt']+4*i,a,b)
    open(out,'wb').write(d)
if __name__=='__main__':
    if sys.argv[1]=='--uv': uvfix(*sys.argv[2:5])
    else: m=vmap(sys.argv[1]); json.dump(m,open(sys.argv[2],'w')); print(len(m),'rudder verts', m)

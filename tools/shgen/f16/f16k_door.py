"""F16_5: Kuoyi's second hand-edited F16.SH (src/F16_kuoyi2.SH = his tweak of F16_4) with every gear door half as tall.
usage: python3 f16k_door.py VERTS.json map.json                     (vexp) -> vertex map for apply.cjs
       python3 f16k_door.py --uv IN.SH FACES_IN.json FACES_OUT.json OUT.SH   (nose-door picture: keep the top, crop the bottom)"""
import json,sys,struct
# main doors (bufs 1 L / 3 R): hinge u0, slanted panel to |x|5 u-5 (L) / u-4 (R), outer panel down to u-9.
# Half height: outer panel bottom -9 -> -5, slanted panel end -> -2 (outer panel 3 tall; 2 would be a twisted thin strip).
MAIN={-9:-5,-5:-2,-4:-2}
NOSE={-7:-4}     # nose door (buf 5) 7 -> 4 tall (3.5 rounded)
def vmap(vj):
    res={}
    for q in json.load(open(vj))['verts']:
        b=q['buf']; x,f,u=q['p']; n=None
        if b in (1,3) and u in MAIN: n=[x,f,MAIN[u]]
        elif b==5 and u in NOSE: n=[x,f,NOSE[u]]
        if n: res[str(q['id'])]=n
    return res
def uvfix(inp,fj0,fj,out):
    import numpy as np
    d=bytearray(open(inp,'rb').read()); c0=0x400
    F0={f['o']:f for f in json.load(open(fj0))}
    for f in json.load(open(fj)):
        if not f['uv'] or f['buf']!=5 or f['lod']!=0: continue
        o=F0[f['o']]; P0=np.array(o['P'],float); U0=np.array(o['uv'],float)
        A=np.linalg.lstsq(np.c_[P0,np.ones(len(P0))],U0,rcond=None)[0]
        uv=np.rint(np.c_[np.array(f['P'],float),np.ones(len(P0))]@A).astype(int).tolist()
        for i,(a_,b_) in enumerate(uv):
            if f['fl']&0x100: d[c0+f['uvAt']+2*i:c0+f['uvAt']+2*i+2]=bytes([a_,b_])
            else: struct.pack_into('<HH',d,c0+f['uvAt']+4*i,a_,b_)
        print('nose door uv',hex(f['o']),uv)
    open(out,'wb').write(d)
if __name__=='__main__':
    if sys.argv[1]=='--uv': uvfix(*sys.argv[2:6])
    else: m=vmap(sys.argv[1]); json.dump(m,open(sys.argv[2],'w')); print(len(m),'verts moved')

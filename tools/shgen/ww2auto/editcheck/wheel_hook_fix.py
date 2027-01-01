#!/usr/bin/env python3
"""wheel_hook_fix.py ORIG.SH HIS.SH IN.SH OUT.SH [--hook]   (Kuoyi 2026-12-13, minor fix 2)
1. Spinning wheels: Kuoyi shortens gear by pulling the WHOLE wheel part buffer up dz units in the editor; the wheel
   C4 pivot (axle) stays put, so in game the wheel orbits the old axle (hangs below the leg, texture not turning
   about its centre).  For every C4-placed part buffer he moved as a whole by (0,0,dz): vertices -dz, every C4 that
   places it +dz on its up field -> same parked shape, wheel centred on its axle again.
2. --hook: the carrier hook part (found by hookfind.cjs) becomes a closed solid red A-blade prism, 1 unit wide, as
   12 TRIANGLES flags 0x671 like the generator (thin quads, open or closed, draw as outlines / two lines in FA).
   --hook-only IN OUT: just the hook (wheels already done).
   DEFAULT now (Kuoyi 2026-12-14): the hook is ONE red line like F14.SH (degenerate triangle); --solid = the old prism.
ORIG = the build he edited, HIS = the SH to compare with ORIG: pass the edit_check.py --fix OUTPUT (= IN), not his raw
file, so a tail wheel he only half-selected (completed by edit_check, P40 2026-12-14) is re-centred too."""
import json,struct,subprocess,sys,os,tempfile,collections,numpy as np
HERE=os.path.dirname(os.path.abspath(__file__))
COL=161
def face(P,idx,n):
    n=np.array(n,float); n=n/np.linalg.norm(n); nb=tuple(int(round(32767*c)) for c in (n[0],n[2],n[1]))  # (x,up,fwd)
    b=b'\xFC'+struct.pack('<HH',0x671,COL)+struct.pack('<hhh',*nb)
    x,f,u=P[0]; return b+struct.pack('<bbb',x,u,f)+bytes([len(P)])+b''.join(struct.pack('<H',i) for i in idx)
def hook_part(tf,tu,slot,tgt):
    # solid A-blade prism (x 0..1): hinge 1 deep, hook point 2 fwd / 2 down of the tip; closed, every face outward
    A=[(0,0),(tf,tu),(tf+2,tu-2),(0,-1)]
    V=[(0,f,u) for f,u in A]+[(1,f,u) for f,u in A]
    c=np.mean(np.array(V,float),0)
    quads=[[0,1,2,3],[4,5,6,7]]+[[k,(k+1)%4,(k+1)%4+4,k+4] for k in range(4)]
    out=b''
    for q in quads:
        P=[np.array(V[i],float) for i in q]; n=np.cross(P[1]-P[0],P[2]-P[0])
        if np.dot(n,np.mean(P,0)-c)<0: q=q[::-1]; n=-n
        for t in ((q[0],q[1],q[2]),(q[0],q[2],q[3])):   # triangles (generator THIN_TRI): thin quads draw as outlines in FA
            out+=face([V[i] for i in t],[slot+i for i in t],n)
    return b'\x82\x00'+struct.pack('<H',8)+tgt+b''.join(struct.pack('<3h',*p) for p in V)+out+b'\0\0'
def line_part(tf,tu,slot,tgt):
    """Kuoyi 2026-12-14 "one line like the F14, red": F14.SH's hook = a degenerate triangle (two vertices at the
    hinge, one at the tip), both sides, flags 0x671 -> FA draws a single line."""
    V=[(0,0,0),(0,0,0),(0,tf,tu)]
    def fb(idx,nx):
        return (b'\xFC'+struct.pack('<HH',0x671,COL)+struct.pack('<hhh',nx,0,0)+struct.pack('<bbb',0,0,0)+bytes([3])
                +b''.join(struct.pack('<H',slot+i) for i in idx))
    return b'\x82\x00'+struct.pack('<H',3)+tgt+b''.join(struct.pack('<3h',*p) for p in V)+fb([0,1,2],-32765)+fb([2,1,0],32765)+b'\0\0'
def fix_hook(B,f):
    r=json.loads(subprocess.check_output(['node',os.path.join(HERE,'hookfind.cjs'),f]))['bufs'][0]
    o=1024+r['o']; e=1024+r['end']; assert B[e:e+2]==b'\0\0'
    V=[struct.unpack('<3h',B[o+6+6*k:o+12+6*k]) for k in range(r['n'])]
    if r['n'] in (3,8): tf,tu=V[-1 if r['n']==3 else 1][1],V[-1 if r['n']==3 else 1][2]
    else: tf,tu=[round(sum(V[k][i] for k in (4,5,6,7))/4) for i in (1,2)]
    p=(line_part if LINE else hook_part)(tf,tu,r['slot'],bytes(B[o+4:o+6])); z=e+2
    while B[z]==0: z+=1
    L=z-o; assert len(p)<=min(L,420),(len(p),L)
    B[o:o+len(p)]=p; B[o+len(p):e+2]=b'\0'*max(0,e+2-o-len(p))
    return f'hook tip {(tf,tu)} {len(p)} B'
def fix_wheels(B,orig,his):
    t=tempfile.mktemp(suffix='.json'); subprocess.run(['node',os.path.join(HERE,'moved.cjs'),orig,his,t],check=True,capture_output=True)
    d=json.load(open(t)); os.remove(t); H=open(his,'rb').read()[1024:]
    c=collections.defaultdict(list)
    for m in d['moved']:
        if m['part']: c[m['o']].append(tuple(b-a for a,b in zip(m['a'],m['b'])))
    msg=[]
    for o,l in c.items():
        n=struct.unpack('<H',H[o+2:o+4])[0]
        if not(len(l)==n and len(set(l))==1): continue
        dx,df,dz=l[0]; O=1024+o          # 2026-12-15 DO335 nose wheel moved (0,-2,5): any whole-buffer shift
        assert B[O:O+6+6*n]==H[o:o+6+6*n],(o,'buffer differs')
        refs=[i for i in range(len(H)-16) if H[i]==0xC4 and H[i+1]==0 and i+16+struct.unpack('<h',H[i+14:i+16])[0]==o]
        for k in range(n):
            x,y,zz=struct.unpack('<3h',B[O+6+6*k:O+12+6*k]); B[O+6+6*k:O+12+6*k]=struct.pack('<3h',x-dx,y-df,zz-dz)
        for i in refs:
            I=1024+i; assert B[I:I+16]==H[i:i+16]
            x,u,fw=struct.unpack('<3h',B[I+2:I+8]); B[I+2:I+8]=struct.pack('<3h',x+dx,u+dz,fw+df)
        msg.append(f'wheel buf {o} recentred d {(dx,df,dz)}, C4 x{len(refs)}')
    return msg
a=[x for x in sys.argv[1:] if not x.startswith('--')]
LINE='--solid' not in sys.argv
if '--hook-only' in sys.argv: orig=his=None; src,dst=a[:2]
else: orig,his,src,dst=a[:4]
B=bytearray(open(src,'rb').read()); n0=len(B)
m=fix_wheels(B,orig,his) if orig else []
if '--hook' in sys.argv or '--hook-only' in sys.argv: m.append(fix_hook(B,src))
assert len(B)==n0; open(dst,'wb').write(B); print(os.path.basename(dst),'; '.join(m) or 'no change')

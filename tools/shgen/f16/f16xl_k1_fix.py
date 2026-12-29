#!/usr/bin/env python3
"""F16XL_3 (Kuoyi 2026-12-29): his curved leading edge (src/F16XL_kuoyi1.SH) + the crank point he could not pick (it sat
on the pylon, (+-34,-15,1)) moved onto his curve at (41,-13,1) in all 4 surface tables, normals of the fan triangles
recomputed.  usage: python3 f16xl_k1_fix.py src/F16XL_kuoyi1.SH OUT.SH 41,-13,1"""
import struct,sys
sys.path[:0]=['/home/user/FAoutput/tools/shgen','/home/user/FAoutput/tools/shgen/f15']
from sh_subdivide import pe_sections
from f15_ctl import parse_face, plane_of
src,dst,new=sys.argv[1],sys.argv[2],tuple(int(v) for v in sys.argv[3].split(','))
d=bytearray(open(src,'rb').read()); pe,o,s=pe_sections(d); c=next(x for x in s if x['name']=='CODE'); base=c['ro']
cc=bytes(d[base:base+c['vs']]); k=0; nt=0; nn=0
while True:
    k=cc.find(b'\x82\x00\x0f\x00\xc0\x12',k)
    if k<0: break
    P=[list(struct.unpack_from('<3h',d,base+k+6+6*i)) for i in range(15)]
    sx=1 if P[0][0]>0 else -1
    if P[10]==[sx*34,-15,1]:
        P[10]=[sx*new[0],new[1],new[2]]; struct.pack_into('<3h',d,base+k+6+60,*P[10]); nt+=1
    up=P[0][2]; p=k+6+90
    for j in range(13):
        f=parse_face(bytes(d[base:base+c['vs']]),p); T=[P[i-600] for i in f['idx']]
        old=struct.unpack_from('<3h',d,base+f['pl'][0])
        n,pt=plane_of(T,(0,1 if up else -1,0),True)
        nw=[round(v) for v in n]
        if any(abs(a-b)>300 for a,b in zip(nw,old)): nn+=1
        struct.pack_into('<3h',d,base+f['pl'][0],*nw); struct.pack_into('<3b',d,base+f['pl'][0]+6,*[round(v) for v in pt])
        p=f['end']
    assert d[base+p]==0x1e
    k+=1
open(dst,'wb').write(d); print('tables moved',nt,'normals changed',nn)

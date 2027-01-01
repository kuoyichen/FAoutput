"""tail.py IN OUT: AT3A tail draw order. The stabilisers (up 9) cross the rudder (up -2..23), so order the tail by the
eye's side (x): eye right -> fin L, left stab, rudder, fin R, right stab ; eye left -> right stab, rudder, fin R, fin L, left stab.
Rudder x86 state chains (0x30BC: states 0/-1, 0x3129: state 1) stay in place (absolute pushes + relocs) and are called with 12."""
import sys,struct
src,dst=sys.argv[1:3]; d=bytearray(open(src,'rb').read()); ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]
c=d[ro:ro+0x5e4a]
def flen(p):
    fl=struct.unpack_from('<H',c,p+1)[0];q=p+5
    if fl&0x60:q+=6+(3 if fl&0x200 else 6)
    k=c[q];q+=1+(2*k if fl&0x400 else k)
    if fl&4:q+=k*(2 if fl&0x100 else 4)
    return q-p
def face(p): assert c[p]==0xFC; return bytes(c[p:p+flen(p)])
# expected layout (AT3A_kuoyi / BAHA)
assert c[0x3048]==0x6C and c[0x3070]==0x06 and c[0x2f11]==0x6C and c[0x30bc]==0xF0 and c[0x3129]==0xF0
FINL,LSB,LST,FINR=face(0x3055),face(0x3085),face(0x30a1),face(0x310e)
RSTAB=0x2f77; CH01,CH1=0x30bc,0x3129
call=lambda at,t: b'\x12\x00'+struct.pack('<h',t-(at+4))
out=bytearray(c)
def put(at,bs): out[at:at+len(bs)]=bs; return at+len(bs)
# right stab: 0x2f11 B branch -> straight to its 1E (0x2fad); the faces 0x2f77/0x2f92 + 1E become a callable run
assert c[0x2fad]==0x1E
struct.pack_into('<h',out,0x2f11+8,0x2fad-(0x2f11+10))
SEQL=0x3055; p=put(SEQL,FINL+LSB+LST+b'\x1e'); assert p==0x30a7
p=put(0x310d,FINR+b'\x1e'); assert p<=CH1,hex(p)
for k in range(p,CH1): out[k]=0x1E
# 0x3030: N1 6C(eye x vs 0): A = left group (fin L, left stab), B = N2 6C(x vs 0): A = rudder chains, B = right group
# (fin R, right stab).  eye x>=0: L, rudder, R ; eye x<0: R, rudder, L
def node6c(at,A,B): return b'\x6c\x00\x06\x00\x00\x00'+struct.pack('<hh',A-(at+8),B-(at+10))
RUD,RT=0x3046,None
RT=0x30a7
p=put(0x3030,node6c(0x3030,SEQL,0x303b)+b'\x1e')
p=put(p,node6c(p,RUD,RT)+b'\x1e'); assert p==RUD
p=put(p,call(p,CH01)+call(p+4,CH1)+b'\x1e')
for k in range(p,SEQL): out[k]=0x1E
p=put(RT,call(RT,0x310d)+call(RT+4,RSTAB)+b'\x1e')
for k in range(p,CH01): out[k]=0x1E
d[ro:ro+len(out)]=out; open(dst,'wb').write(d); print('tail reordered')

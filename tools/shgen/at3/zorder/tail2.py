"""tail2.py IN OUT (after tail.py): order rear fuselage (F = old 0xADC A subtree) against the tail by eye position.
see the node comment below.
Uses dead bytes: chine faces 0x22E4 / 0x25F7 (enclosed in the wing root, skipped), degenerate 0x2F1E, unreachable 0x2F5F."""
import sys,struct
src,dst=sys.argv[1:3]; d=bytearray(open(src,'rb').read()); ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]
c=bytearray(d[ro:ro+0x5e4a])
assert c[0xadc]==0x06 and c[0x22e4]==0xFC and c[0x25f7]==0xFC and c[0x2f1e]==0xFC and c[0x2f5f]==0xFC and c[0x3030]==0x6C
F=0xadc+16+struct.unpack_from('<h',c,0xadc+14)[0]; assert F==0xaf1
RUD,XT,LG,RG=0x3046,0x3030,0x3055,0x30a7
call=lambda at,t: b'\x12\x00'+struct.pack('<h',t-(at+4))
jmp=lambda at,t: b'\x38'+struct.pack('<h',t-(at+3))
def n6c(at,var,val,A,B): return b'\x6c\x00'+struct.pack('<Hh',var,val)+struct.pack('<hh',A-(at+8),B-(at+10))
def skip(p,L):   # face at p (L bytes) -> jump over it, return free range
    c[p:p+3]=jmp(p,p+L); return p+3,p+L
def put(at,bs): c[at:at+len(bs)]=bs; return at+len(bs)
def fill(a,b):
    for k in range(a,b): c[k]=0x1E
a1,b1=skip(0x22e4,27); a2,b2=skip(0x25f7,24); a3,b3=skip(0x2f1e,24); a4,b4=0x2f5f,0x2f77
# a node always draws BOTH branches (only the order changes), so the orders are built as nested nodes:
# NFWD(eye fwd vs -47): A = rudder, B = Q ; Q(eye up vs 9): A = F, B = XS ; XS(eye x vs 0): A = left group, B = right group
# front-above: rudder, F, stabs ; front-below: rudder, stabs, F ; behind-above: F, stabs, rudder ; behind-below: stabs, F, rudder
Q=a1; XS=a2
p=put(0xadc,n6c(0xadc,10,-47,RUD,Q)); p=put(p,jmp(p,0x3153)); fill(p,0xaf1)
p=put(Q,n6c(Q,8,9,F,XS)+b'\x1e'); fill(p,b1)
p=put(XS,n6c(XS,6,0,LG,RG)+b'\x1e'); fill(p,b2)
fill(a3,b3); fill(a4,b4)
d[ro:ro+len(c)]=c; open(dst,'wb').write(d); print('tail2: F',hex(F),'Q',hex(Q),'XS',hex(XS))

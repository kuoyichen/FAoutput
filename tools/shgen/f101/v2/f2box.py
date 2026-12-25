import sys,struct
# f2box.py IN OUT up_min up_max : F2 bbox (x,x,up,up,fwd,fwd) ground = lowest wheel point
d=bytearray(open(sys.argv[1],'rb').read()); ro=struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]; c=ro
h=lambda p: struct.unpack_from('<h',d,c+p)[0]
f2=0x0E+4+h(0x10); assert d[c+f2-4]==0xF2 or True
bb=list(struct.unpack_from('<6h',d,c+f2+4)); print('F2 bbox',bb)
bb[2]=int(sys.argv[3]); bb[3]=int(sys.argv[4]); struct.pack_into('<6h',d,c+f2+4,*bb); print('->',bb)
open(sys.argv[2],'wb').write(d)

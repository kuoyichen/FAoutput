import sys,struct
d=bytearray(open(sys.argv[1],'rb').read()); o=0x400+int(sys.argv[2],16); assert d[o]==0xC4
x,u,f=struct.unpack_from('<3h',d,o+2); print('C4 pos',x,u,f,'->',int(sys.argv[3]))
struct.pack_into('<h',d,o+6,int(sys.argv[3])); open(sys.argv[1],'wb').write(d)

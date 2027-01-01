import sys,struct
# c4set.py SH off x up fwd
d=bytearray(open(sys.argv[1],'rb').read()); o=0x400+int(sys.argv[2],16); assert d[o]==0xC4
print('C4',sys.argv[2],struct.unpack_from('<3h',d,o+2),'->',sys.argv[3:6])
struct.pack_into('<3h',d,o+2,*[int(v) for v in sys.argv[3:6]]); open(sys.argv[1],'wb').write(d)

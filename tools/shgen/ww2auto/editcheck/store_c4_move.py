# store_c4_move.py IN OUT UP_OLD UP_NEW: move wing store slots x +-25 -> +-31 (KI100 tanks / N1K bombs clear of the gear, 2026-12-15)
import sys,struct
src,dst,up_old,up_new=sys.argv[1],sys.argv[2],int(sys.argv[3]),int(sys.argv[4])
d=bytearray(open(src,'rb').read()); n=0
for i in range(len(d)-14):
    if d[i]==0xC4 and d[i+1]==0:
        x,u,f,a,b,g=struct.unpack_from('<6h',d,i+2)
        if a==b==g==0 and abs(x)==25 and u==up_old and f==0:
            struct.pack_into('<3h',d,i+2,31 if x>0 else -31,up_new,f); n+=1
open(dst,'wb').write(d); print(dst,'store C4 moved',n)

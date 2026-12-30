import struct,sys; sys.path.insert(0,'/tmp/aw'); sys.path.insert(0,'/home/user/aw/tools/shgen/glb2sh')
from reasm import *
GROW=0x6000
from f18g_growler import grow_vas
import f14_glb as F
def hokut():
    h=open('/home/user/aw/SH/HOKUT.SH','rb').read()
    hg=bytearray(grow_vas(bytearray(h),GROW)); pe,secs,hco,hc=code_of(hg); return hg,pe,secs,hco,hc
def rebuild_with(ops, src_c, dst, old_delta):
    hg,pe,secs,hco,hc=hokut()
    blob,relocs,labs,pos,delta=emit(ops,old_delta,None)
    nc=bytearray(src_c[:R0]+blob+hc[R1:])     # header from the AW file (its LOD rels + PIC name), tail from HOKUT
    struct.pack_into('<h',nc,0x10,labs['TRAILER']-0x12); struct.pack_into('<h',nc,0x46,labs['RET1E']-0x48)
    nxt=min(s['va'] for s in secs if s['va']>hco['va']); room=nxt-hco['va']
    assert len(nc)<=room,(len(nc),room)
    F.R0,F.R1=R0,R1
    out=F.rebuild(hg,pe,secs,hco,nc,delta,relocs)
    open(dst,'wb').write(out); return len(out),len(nc),room
if __name__=='__main__':
    hg,pe,secs,hco,hc=hokut()
    d=open(sys.argv[1],'rb').read(); _,_,co,c=code_of(d)
    ops,end=disasm(c,hc[R1:R1+64])
    from collections import Counter; print(len(ops),Counter(o['kind'] for o in ops))
    print(rebuild_with(ops,c,sys.argv[2],end-R1))

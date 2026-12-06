"""Collect every face of F6F_3's main LOD with its draw context."""
import sys,struct,json
sys.path.insert(0,'/home/user/FAoutput/tools/shgen/a6m'); sys.path[:0]=['/home/user/FAoutput/tools/shgen','/home/user/FAoutput/tools/shgen/glb2sh','/home/user/FAoutput/tools/shgen/u2','/home/user/FAoutput/tools/shgen/shuttle']
from shlib import *
VARS={0x4f88:'gearDown',0x4f8e:'gearPos',0x4f94:'hook',0x4f9a:'lflap',0x4fa0:'rflap',0x4fa6:'rudder'}
def run(path):
    d,ro,vs,c,ops=load(path)
    from sh_inspect import load as sload, thunks
    d0,_,secs0,code0,c0=sload(path)
    NAMES={'_PLgearDown':'gearDown','_PLgearPos':'gearPos','_PLhook':'hook','_PLleftFlap':'lflap','_PLrightFlap':'rflap','_PLrudder':'rudder'}
    VARS={a:NAMES[n] for a,n in thunks(d0,secs0,code0,c0).items() if n in NAMES}
    bufs=[]  # (addr, slot0, n, verts)
    for p in sorted(ops):
        if c[p]==0x82 and p<0x3121:
            n,t=H(c,p+2),H(c,p+4)//8
            bufs.append((p,t,n,[(h(c,p+6+6*i),h(c,p+8+6*i),h(c,p+10+6*i)) for i in range(n)]))
    f6={}
    for p in sorted(ops):
        if c[p]==0xF6 and p<0x3121:
            f6[H(c,p+1)]=(c[p+3],struct.unpack_from('<3b',c,p+4))
    def vpos(slot,addr):
        best=None
        for (bp,t,n,V) in bufs:
            if t<=slot<t+n and bp<addr and (best is None or bp>best[0]): best=(bp,V[slot-t])
        if slot<233: return bufs[0][3][slot]
        return best[1]
    faces={}; seen={}
    sys.setrecursionlimit(100000)
    def go(p,ctx,e0=None):
        while True:
            key=(p,ctx)
            if key in seen: return
            seen[key]=1
            op=c[p]
            if op==0x1E or (op==0 and c[p+1]==0): return
            if op==0x38: p=p+3+h(c,p+1); continue
            if op==0x48: p=p+4+h(c,p+2); continue
            if op==0x82: p+=6+6*H(c,p+2); continue
            if op==0xF6: p+=7; continue
            if op==0xE0: e0=c[p+2]; p+=4; continue
            if op==0xE2: e0=None; p+=16; continue
            if op==0xFC:
                F=face(c,p); 
                if p in faces and faces[p]['ctx']!=list(ctx): faces[p].setdefault('alt',[]).append(list(ctx))
                if p not in faces:
                    F['ctx']=list(ctx); F['e0']=e0
                    F['P']=[vpos(i,p) for i in F['idx']]
                    F['f6']=[f6.get(i) for i in F['idx']]
                    faces[p]=F
                p=F['end']; continue
            if op==0x06: go(p+16+h(c,p+14),ctx); go(p+18+h(c,p+16),ctx); return
            if op in(0x0C,0x0E,0x10): go(p+12+h(c,p+10),ctx); go(p+14+h(c,p+12),ctx); return
            if op==0x6C: go(p+8+h(c,p+6),ctx); go(p+10+h(c,p+8),ctx); return
            if op==0x12: go(p+4+h(c,p+2),ctx); p+=4; continue
            if op==0x40:
                n=H(c,p+2)
                for i in range(n): go(p+4+2*i+h(c,p+4+2*i),ctx+('anim%d'%i,))
                return
            if op==0xC4: go(p+16+h(c,p+14),ctx+('c4@%x'%p,)); p+=16; continue
            if op==0xF0:
                if c[p+2:p+5]==b'\x66\x83\x3d':
                    var=VARS[struct.unpack_from('<I',c,p+5)[0]-0x1000]; imm=struct.unpack('b',bytes([c[p+9]]))[0]
                    if c[p+23]==0x12:
                        go(p+27+h(c,p+25),ctx+('%s=%d'%(var,imm),))
                        q=p+27   # F0 resume
                        r=struct.unpack_from('<I',c,q+3)[0]-0x1000; p=r; continue
                    else:  # gear C4 controller: resume at C4
                        cont=None
                        from capstone import Cs,CS_ARCH_X86,CS_MODE_32
                        for ins in Cs(CS_ARCH_X86,CS_MODE_32).disasm(bytes(c[p+2:p+80]),p+2):
                            if ins.mnemonic=='push' and ins.op_str.startswith('0x'):
                                v=int(ins.op_str,16)-0x1000
                                if v<0x4f00: cont=v; break
                        go(cont,ctx+(var+'=1',)); 
                        # else branch: find jne target -> F0 resume
                        return_after=None
                        for ins in Cs(CS_ARCH_X86,CS_MODE_32).disasm(bytes(c[p+2:p+80]),p+2):
                            if ins.mnemonic=='jne': return_after=int(ins.op_str,16); break
                        # jne goes to code that pushes resume; parse push there
                        for ins in Cs(CS_ARCH_X86,CS_MODE_32).disasm(bytes(c[return_after:return_after+20]),return_after):
                            if ins.mnemonic=='push': p=int(ins.op_str,16)-0x1000; break
                        continue
                # plain resume F0
                r=None
                from capstone import Cs,CS_ARCH_X86,CS_MODE_32
                for ins in Cs(CS_ARCH_X86,CS_MODE_32).disasm(bytes(c[p+2:p+40]),p+2):
                    if ins.mnemonic=='push': r=int(ins.op_str,16)-0x1000; break
                p=r; continue
            raise Exception('op %02x at %x'%(op,p))
    go(0x58,())
    return faces,f6,bufs
if __name__=='__main__':
    faces,f6,bufs=run(sys.argv[1])
    import collections
    cnt=collections.Counter(tuple(f['ctx']) for f in faces.values()); 
    for k,v in sorted(cnt.items()): print(v,k)
    print('alt',sum(1 for f in faces.values() if 'alt' in f), [ (hex(p),f['ctx'],f['alt']) for p,f in faces.items() if 'alt' in f][:10])
    print('e0',[(hex(p),f['e0']) for p,f in faces.items() if f['e0'] is not None])
    json.dump({hex(p):{k:v for k,v in f.items()} for p,f in faces.items()},open(sys.argv[2],'w'))

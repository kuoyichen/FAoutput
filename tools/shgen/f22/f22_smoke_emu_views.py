import sys, struct
"""Unicorn check of the F22_16/17 sort-word logic over several views (main scale 1000 / panel 200, eye above/below, G): python3 f22_smoke_emu_views.py F22_16.SH 0x700"""
sys.path.insert(0,'/home/user/FAoutput/tools/shgen')
from sh_subdivide import pe_sections
from unicorn import *
from unicorn.x86_const import *
d=open(sys.argv[1],'rb').read(); G=int(sys.argv[2],0); EYE=[int(x) for x in (sys.argv[3] if len(sys.argv)>3 else '0,100,-300').split(',')]
pe,opt,secs=pe_sections(bytearray(d)); code=next(s for s in secs if s['name']=='CODE')
c=d[code['ro']:code['ro']+code['vs']]; va=code['va']
stub=0x30C0; assert c[stub:stub+3]==b'\xf0\x00\x68'
tgt=struct.unpack_from('<I',c,stub+3)[0]; tk=struct.unpack_from('<I',c,stub+8)[0]
print('F0 at',hex(tgt),'thunk',hex(tk))
mu=Uc(UC_ARCH_X86,UC_MODE_32)
mu.mem_map(0,0x20000); mu.mem_write(va,c[:0x10000-va] if len(c)>0x10000-va else c)
mu.mem_map(0x400000,0x200000)   # EXE range
OBJ=0x5f0000
mu.mem_write(0x51cdaa,struct.pack('<3h',*EYE)); mu.mem_write(0x51ce26,struct.pack('<i',5)); mu.mem_write(0x580bec,struct.pack('<H',3))
mu.mem_write(0x553848+12,struct.pack('<I',OBJ))
obj=bytearray(0x200); obj[0]=4
struct.pack_into('<3i',obj,0x11,1000<<8,2000<<8,3000<<8); struct.pack_into('<3h',obj,0x1d,0x100,0x200,0x300)
struct.pack_into('<i',obj,0x19b,G); struct.pack_into('<i',obj,0x34,800<<8); mu.mem_write(OBJ,bytes(obj))
mu.mem_map(0x7f0000,0x10000); sp=0x7ff000; mu.reg_write(UC_X86_REG_ESP,sp)
mu.mem_write(sp,struct.pack('<I',0x7f0100))   # return addr unused
PUFF=0x5e0000
mu.mem_write(PUFF+0x40,struct.pack('<i',5000))
calls=[]
def hook(uc,addr,size,ud):
    esp=uc.reg_read(UC_X86_REG_ESP)
    a=lambda i: struct.unpack('<i',uc.mem_read(esp+4*i,4))[0]
    def ret(n,eax):
        r=a(0); uc.reg_write(UC_X86_REG_ESP,esp+4+4*n); uc.reg_write(UC_X86_REG_EIP,r); uc.reg_write(UC_X86_REG_EAX,eax)
        for reg in (UC_X86_REG_ECX,UC_X86_REG_EDX): uc.reg_write(reg,0xdeadbeef)
    if addr==0x4d5e58:
        calls.append(('mat',hex(a(1)),a(2),a(3),a(4))); uc.mem_write(a(1),b'\x11'*18); ret(4,0)
    elif addr==0x4d64d8:
        v=struct.unpack('<3i',uc.mem_read(a(1),12)); calls.append(('rot',[x/256 for x in v])); ret(2,0)
    elif addr==0x443e80:
        pos=struct.unpack('<3i',uc.mem_read(a(3),12))
        calls.append(('puff',a(1),a(2),[x/256 for x in pos],a(4),a(5),a(6),a(7))); ret(7,PUFF)
    elif addr==tgt+2 and False: pass
    elif addr==tk:
        print('-> thunk, target',hex(a(0)),'esp delta',sp-esp-4); uc.emu_stop()
mu.hook_add(UC_HOOK_CODE,hook)
mu.mem_write(tk,b'\x90')
for f in (0x4d5e58,0x4d64d8,0x443e80): mu.mem_write(f,b'\x90')

def run(scale, eye, g):
    mu.mem_write(0x518308, struct.pack('<i', scale)); mu.mem_write(0x51cdaa, struct.pack('<3h', *eye))
    o=bytearray(mu.mem_read(OBJ,0x200)); struct.pack_into('<i',o,0x19b,g); mu.mem_write(OBJ,bytes(o))
    mu.reg_write(UC_X86_REG_ESP, sp); calls.clear()
    mu.emu_start(tgt+2, 0, count=40000)
    print(f'scale {scale} eye {eye} G {g/256:.1f}: puffs {sum(1 for c in calls if c[0]=="puff")}, CODE+2 =', struct.unpack('<h',mu.mem_read(va+2,2))[0])
for args in [(1000,(0,-100,-300),0x700),(200,(0,100,-300),0x700),(1000,(0,100,-300),0x700),(200,(0,-100,-300),0x300),(1000,(0,100,-300),0x300),(1000,(0,100,-300),0x700)]:
    run(*args)

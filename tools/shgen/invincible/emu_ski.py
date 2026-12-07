"""Unicorn check of the INVINC.SH ski-jump F0: python3 emu_ski.py INVINC.SH"""
import sys,struct
import os; sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
from sh_subdivide import pe_sections
from unicorn import *; from unicorn.x86_const import *
d=open(sys.argv[1],'rb').read(); pe,o,s=pe_sections(d)
code=next(x for x in s if x['name']=='CODE'); c=d[code['ro']:code['ro']+code['vs']]
R0=0x8c; assert c[R0:R0+2]==b'\xf0\x00'
BASE=0x10000000
def run(ship, plane, pitch0):
    mu=Uc(UC_ARCH_X86,UC_MODE_32)
    mu.mem_map(BASE,0x20000); mu.mem_write(BASE+0x1000,bytes(c))
    mu.mem_map(0x500000,0x100000); mu.mem_map(0x7000000,0x10000)
    mu.mem_write(0x580BEC,struct.pack('<H',3)); mu.mem_write(0x520A1C,struct.pack('<H',5))
    S,P=0x7001000,0x7002000
    mu.mem_write(0x553848+12,struct.pack('<I',S)); mu.mem_write(0x553848+20,struct.pack('<I',P))
    def setobj(a,x,y,z,surf,pitch=0):
        mu.mem_write(a+0x11,struct.pack('<iii',x<<8,y<<8,z<<8)); mu.mem_write(a+0x2F,struct.pack('<i',surf<<8)); mu.mem_write(a+0x193,struct.pack('<i',pitch))
    setobj(S,*ship); setobj(P,*plane,pitch=pitch0)
    mu.reg_write(UC_X86_REG_ESP,0x7008000)
    st=BASE+0x1000+R0+2
    # relocate pushes: values are VA (imagebase 0) -> add BASE
    blk=bytearray(c)
    p=bytes(c).index(b'\x61\x9d\x68', R0)
    for off in (p+3, p+8):
        v=struct.unpack_from('<I',blk,off)[0]; struct.pack_into('<I',blk,off,v+BASE)
    mu.mem_write(BASE+0x1000,bytes(blk))
    end=[None]
    def hk(uc,addr,size,u):
        if uc.mem_read(addr,1)==b'\xc3': end[0]=addr; uc.emu_stop()
    mu.hook_add(UC_HOOK_CODE,hk)
    mu.emu_start(st,BASE+0x20000)
    esp=mu.reg_read(UC_X86_REG_ESP); th,nx=struct.unpack('<II',mu.mem_read(esp,8))
    return struct.unpack('<i',mu.mem_read(P+0x193,4))[0]/256, hex(nx-BASE), hex(th-BASE)
for k in (0,1,10,20,31,32):
    print('ramp k',k, run((0,0,500,0),(-96,148+k+22,1100,148+k),0))
print('far', run((0,0,500,0),(-96,170,3000,170),0))
print('hover', run((0,0,500,0),(-96,148+20+60,1100,168),0))
print('already higher', run((0,0,500,0),(-96,190,1100,168),15*256))

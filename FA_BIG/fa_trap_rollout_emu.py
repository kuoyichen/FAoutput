# Emulates FA_TR5 AI trap (touchdown cave 0x4BC41E + roll-out 0x4166E5): python3 fa_trap_rollout_emu.py FA_TR5.EXE
import struct
from unicorn import *
from unicorn.x86_const import *
d=open('' + (__import__('sys').argv[1] if len(__import__('sys').argv) > 1 else 'FA_TR5.EXE') + '','rb').read()
pe=struct.unpack_from('<I',d,0x3c)[0]; ns=struct.unpack_from('<H',d,pe+6)[0]; so=pe+24+struct.unpack_from('<H',d,pe+20)[0]
mu=Uc(UC_ARCH_X86,UC_MODE_32); mu.mem_map(0x400000,0x200000); mu.mem_write(0x400000,d[:0x1000])
for i in range(ns):
    vs,va,rs,ro=struct.unpack_from('<IIII',d,so+40*i+8); mu.mem_write(0x400000+va,d[ro:ro+rs])
mu.mem_map(0x10000000,0x100000); STK=0x100f0000; TPL=0x10001000
def w(a,v,n=4): mu.mem_write(a,int(v&((1<<8*n)-1)).to_bytes(n,'little'))
def r(a,n=4,s=True): return int.from_bytes(mu.mem_read(a,n),'little',signed=s)
D=0x5c5800
calls=[]; res={}
def hook(uc,addr,size,ud):
    if addr==0x464300: calls.append(uc.reg_read(UC_X86_REG_ECX)); esp=uc.reg_read(UC_X86_REG_ESP); uc.reg_write(UC_X86_REG_EIP,r(esp,4,False)); uc.reg_write(UC_X86_REG_ESP,esp+4)
    if addr==0x47B020: esp=uc.reg_read(UC_X86_REG_ESP); uc.reg_write(UC_X86_REG_EIP,r(esp,4,False)); uc.reg_write(UC_X86_REG_ESP,esp+4)
    if addr in (0x4BC37A,0x4BD14F,0x7fff0000,0x4168B6): res['end']=addr; uc.emu_stop()
mu.hook_add(UC_HOOK_CODE,hook)
w(0x50D0B1,TPL); w(TPL+0xc8,0); w(TPL+0xcc,0); w(TPL+0xd0,10000<<8); w(TPL+0xda,0,2)
def touch(cur,z,clock,speed=236<<8):
    w(0x4F6FBC,cur,2); w(0x50CE91,0); w(0x50CE95,0); w(0x50CE99,z<<8); w(0x50CEB4,speed); w(0x552928,clock)
    calls.clear(); res.clear(); mu.reg_write(UC_X86_REG_ESP,STK); mu.emu_start(0x4BC41E,0,count=5000)
    print(f'touch cur={cur} z={z}: end={res.get("end",0):#x} calls={calls} FLAG={r(D,1)} MODE={r(D+2,1)} WIRE={r(D+1,1):#x} PIDX={r(D+12,2)} TT={r(D+28)} V0={r(D+4)>>8}')
def roll(cur,clock,speed=100<<8):
    w(0x4F6FBC,cur,2); w(0x50CEB4,speed); w(0x552928,clock); calls.clear(); res.clear()
    mu.reg_write(UC_X86_REG_ESP,STK-4); w(STK-4,0x7fff0000); mu.reg_write(UC_X86_REG_EIP,0)
    mu.emu_start(0x4166E5,0,count=5000)
    print(f'roll cur={cur} t={clock}: end={res.get("end",0):#x} speed={r(0x50CEB4)>>8} calls={calls} FLAG={r(D,1)} esp_ok={mu.reg_read(UC_X86_REG_ESP)==STK}')
for z,exp in ((10000-200,'0x12'),(10000+20,'0x13'),(10000+100,'0x14'),(10000+300,'0x15')):
    w(D,0,1); touch(5,z,1000); print('  expect',exp)
w(D,0,1); touch(5,10100,1000)
touch(5,10150,1010)
touch(6,10100,1010)
for t in (1100,1500,1900,1000+r(D+28)+1): roll(5,t)
w(D,0,1); touch(5,10100,3000); roll(6,3100,77<<8)

"""Emulator test (unicorn) of the autohudColor / autoMsgColor stubs in
download/FAex.py: sky/sea split screens -> HUD colour and message line colour.
Run from the repo root: python tools/faex_hudcolor/test_hudcolor.py"""
import os, tempfile
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
CFG = os.path.join(tempfile.gettempdir(), "faex_hudcolor_cfg.txt")
open(CFG, "w").write("autohudColor = true\nautoMsgColor = true\n")
import ctypes, struct, pefile, unicorn as U, unicorn.x86_const as X
class F:
    def __getattr__(s,n): return F()
    def __call__(s,*a,**k): return F()
ctypes.WinDLL=lambda *a,**k: F()
src=open(os.path.join(ROOT,'download','FAex.py')).read().replace('if __name__ == "__main__":','if False:')
g={'__name__':'x'}; exec(src,g)
def f(m): raise SystemExit(m)
g['fail']=f; g['EXE_NAME']=os.path.join(ROOT,'FA.EXE')
pe=pefile.PE(os.path.join(ROOT,'FA.EXE')); base_img=bytes(pe.get_memory_mapped_image())
def scene(split):
    addrs=iter([0x30000000,0x31000000]); mem={}
    class K:
        def VirtualAllocEx(self,*a): return next(addrs)
    g['_kernel32']=K(); g['write_mem']=lambda h,a,d: mem.__setitem__(a,d)
    cfg=g['parse_config'](CFG)
    patches=g['inject_msg_stub'](None,cfg)+g['inject_hud_color_stub'](None,cfg)
    img=bytearray(base_img)
    for a,d in patches: img[a-0x400000:a-0x400000+len(d)]=d
    mu=U.Uc(U.UC_ARCH_X86,U.UC_MODE_32)
    mu.mem_map(0x400000,len(img)//0x1000*0x1000+0x1000); mu.mem_write(0x400000,bytes(img))
    for a,d in mem.items(): mu.mem_map(a,0x1000); mu.mem_write(a,d)
    mu.mem_map(0x20000000,0x400000); mu.mem_map(0xdead0000,0x1000)
    pal=bytearray(768)
    for i in range(256): pal[i*3:i*3+3]=bytes((20,20,20))
    pal[0:3]=bytes(3); pal[43*3:43*3+3]=bytes((31,63,30)); pal[100*3:100*3+3]=bytes((40,50,63)); pal[101*3:101*3+3]=bytes((5,15,35))
    mu.mem_write(0x583dc0,bytes(pal))
    W,H=1920,1080; fb=0x20100000
    mu.mem_write(fb,bytes([100])*(split*W)+bytes([101])*((H-split)*W))
    mu.mem_write(0x20000000,b"\0\0"+struct.pack('<I',W)+b"\0"*4+struct.pack('<I',fb)); mu.mem_write(0x501504,struct.pack('<I',0x20000000))
    font=0x20001000; mu.mem_write(font,struct.pack('<I',8)+struct.pack('<I',0x4986a6)*256+struct.pack('<I',7)*256); mu.mem_write(0x55bdd8,struct.pack('<I',font))
    for a,v in ((0x55be20,0),(0x55bedc,W-1),(0x556d60,0),(0x55c024,H-1)): mu.mem_write(a,struct.pack('<i',v))
    mu.mem_write(0x501500,b"\1"); mu.mem_write(0x5213d2,b"\x3c")
    mu.mem_write(0x521d94,struct.pack('<hh',960,540)); mu.mem_write(0x5213c2,struct.pack('<4h',-104,-96,210,202))
    S=0x20300000-0x100
    mu.reg_write(X.UC_X86_REG_ESP,S); mu.emu_start(0x406ad4,0x406ae1)
    c1=mu.mem_read(0x55be18,1)[0]
    mu.reg_write(X.UC_X86_REG_ESP,S); mu.emu_start(0x4073b3,0x4073c0)
    c2=mu.mem_read(0x55be18,1)[0]
    # messages line straddling: y split-2 (6 rows above? font 8 -> 2 rows sky 6 sea)
    mu.mem_write(0x20002000,b"Cat one!\0")
    mu.mem_write(S,struct.pack('<III',0xdead0000,1,0x20002000)); mu.reg_write(X.UC_X86_REG_ESP,S)
    mu.reg_write(X.UC_X86_REG_ECX,960); mu.reg_write(X.UC_X86_REG_EDX,split-2)
    col=[]; h=mu.hook_add(U.UC_HOOK_CODE,lambda m,a,sz,u: col.append(m.mem_read(0x55be18,1)[0]),begin=0x4986b0,end=0x4986b0)
    mu.emu_start(0x30000000,0xdead0000)
    return c1,c2,col
# HUD area y: 540-96=444 .. 444+303=747
for split,desc in ((444,'all sea'),(560,'~38% sky'),(650,'~68% sky'),(800,'all sky')):
    print(desc, 'hud start/reuse colour, msg line (2 sky rows/6 sea):', scene(split))

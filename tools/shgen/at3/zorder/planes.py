"""planes.py dump A.SH B.SH > planes.json : node payloads (06/0C/0E/10) that differ between A and B
   planes.py apply IN.SH planes.json OUT.SH : write them (checks the op byte)"""
import sys,json,struct
L={0x06:18,0x0C:14,0x0E:14,0x10:14}
def code(path):
    d=bytearray(open(path,'rb').read()); return d,struct.unpack_from('<I',d,d.find(b'CODE')+20)[0]
if sys.argv[1]=='dump':
    a,ra=code(sys.argv[2]); b,rb=code(sys.argv[3]); out={}
    import os; sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..','..','a6m'))
    import sh_scale2 as SS
    for p,o in sorted(SS.walk(bytes(b[rb:rb+0x5e4a]))[0].items()):
        op=int(o,16) if o in ('06','0C','0E','10') else None
        if op is None: continue
        pa,pb=a[ra+p+2:ra+p+L[op]-4],b[rb+p+2:rb+p+L[op]-4]
        if pa!=pb: out['%#x'%p]=[op,pb.hex()]
    print(json.dumps(out,indent=0))
else:
    d,ro=code(sys.argv[2]); P=json.load(open(sys.argv[3]))
    for k,(op,hx) in P.items():
        p=ro+int(k,16); assert d[p]==op,(k,d[p]); bs=bytes.fromhex(hx); d[p+2:p+2+len(bs)]=bs
    open(sys.argv[4],'wb').write(d); print('planes applied',len(P))

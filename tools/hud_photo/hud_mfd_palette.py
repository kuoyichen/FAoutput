# Fixed palette slots: idx 0 = black, 15/16/23/24 = white. The target-cam bar uses .HUD bytes 0x4A8-0x4AA (set to 15 = white).
# Pixels that used those indices move to the nearest remaining colour (0-38 incl. the fixed ones, 47-60 grey ramp).
import sys,struct,glob,os
import numpy as np
FIX={0:(0,0,0),15:(63,63,63),16:(63,63,63),23:(63,63,63),24:(63,63,63)}
def pal(b):
  q=struct.unpack_from('<I',b,0x12)[0];return q,np.frombuffer(bytes(b),np.uint8,192,q).reshape(64,3).copy()
def runs(b):
  # type-1 PIC: run list at 0x1A offset; pixel data at 0xA
  po=struct.unpack_from('<I',b,0xA)[0];ps=struct.unpack_from('<I',b,0xE)[0];return po,ps
for base in sys.argv[1:]:
  art=sorted(glob.glob('HUD/~%s*.PIC'%base))
  sb=bytearray(open('HUD/~%sS.PIC'%base,'rb').read());q,old=pal(sb)
  new=old.copy()
  for i,c in FIX.items(): new[i]=c
  o=old.astype(float);n=new.astype(float)
  lut=np.arange(256,dtype=np.uint8)
  free=[i for i in range(39) if i not in FIX]
  for i in FIX:
    if (old[i]==new[i]).all(): continue
    # free a slot: merge the two closest free colours (or reuse grey ramp 47-60 if a colour matches it closer)
    best=None
    for x in range(len(free)):
      for y in range(len(free)):
        if x==y: continue
        a,b_=free[x],free[y];e=((n[a]-n[b_])**2).sum()
        if best is None or e<best[0]: best=(e,a,b_)
    g=list(range(47,61));eg=((n[g]-o[i])**2).sum(1);gi=g[int(eg.argmin())]
    if eg.min()<=best[0]: lut[i]=gi;continue
    e,a,b_=best
    lut[lut==b_]=a;lut[i]=b_;new[b_]=old[i];n=new.astype(float)
  print(base,{i:(old[i].tolist(),int(lut[i]),new[lut[i]].tolist()) for i in FIX})
  for f in art:
    b=bytearray(open(f,'rb').read())
    if struct.unpack_from('<I',b,0x16)[0]==192:   # art (has its own palette)
      q2,p2=pal(b)
      if not (p2==old).all(): print('  skip (other palette)',f);continue
      po,ps=runs(b);px=np.frombuffer(bytes(b[po:po+ps]),np.uint8);b[po:po+ps]=lut[px].tobytes()
      b[q2:q2+192]=new.tobytes();open('/tmp/mfdfix/out/'+os.path.basename(f),'wb').write(b);print('  art',f)
    elif f.upper().endswith('_P.PIC'):
      a=np.frombuffer(bytes(b),np.uint8,81*80,0x40);used=set(np.unique(a).tolist())&set(FIX)
      b[0x40:0x40+81*80]=lut[a].tobytes();open('/tmp/mfdfix/out/'+os.path.basename(f),'wb').write(b);print('  _P',f,'remapped',used)

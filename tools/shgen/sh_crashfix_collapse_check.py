#!/usr/bin/env python3
"""Keep only the collapsed faces (from sh_crashfix_collapse.py) that change no pixel (>3 px) in 6 closeup views.
Usage: python3 sh_crashfix_collapse_check.py NAME ORIG.SH COLLAPSED.SH _NAME.PIC OUT.SH
(Kuoyi 2026-12-15: collapsing thin faces left white slits on cowls; per-face check keeps only invisible ones.)"""
import sys, subprocess, numpy as np
from PIL import Image, ImageChops
import os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
from sh_subdivide import parse_face
name, orig, fixed, pic = sys.argv[1:5]
a=open(orig,'rb').read(); b=open(fixed,'rb').read()
diff=[i for i in range(len(a)) if a[i]!=b[i]]
c=a[0x400:]
# group diffs by face: scan back for FC
faces={}
for i in diff:
    o=i-0x400
    for s in range(o, o-80, -1):
        f=parse_face(c,s)
        if f and s<=o<f['end'] and c[s]==0xFC: faces[s]=f['end']; break
views=[(40,25),(220,-25),(140,-40),(300,20),(0,-60),(180,10)]
def rend(sh,tag):
    out=[]
    for az,el in views:
        p=f'/tmp/collapse_check/{name}_{tag}_{az}.png'
        subprocess.run(['python3',os.path.join(HERE,'ww2auto','closeup.py'),sh,pic,p,str(az),str(el),'4'],capture_output=True)
        out.append(np.array(Image.open(p).convert('L'),int))
    return out
import os; os.makedirs('/tmp/collapse_check',exist_ok=True)
base=rend(orig,'a')
good=[]
for s,e in sorted(faces.items()):
    t=bytearray(a); t[0x400+s:0x400+e]=b[0x400+s:0x400+e]; p=f'/tmp/collapse_check/{name}_t.SH'; open(p,'wb').write(t)
    r=rend(p,'t'); n=sum(int((abs(x-y)>30).sum()) for x,y in zip(base,r))
    print(hex(s), n, flush=True)
    if n<=3: good.append((s,e))
t=bytearray(a)
for s,e in good: t[0x400+s:0x400+e]=b[0x400+s:0x400+e]
open(sys.argv[5],'wb').write(t); print('kept',len(good),'of',len(faces))

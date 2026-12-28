# S3VIK_2/6 overlay: body faces from fexp of h.SH (pod faces dropped) + the A310 engines as s3_engine.py places them. usage (in the build dir): ovl2.py OUT.png
import json,sys
sys.path.insert(0,'/home/user/FAoutput/tools/shgen/s3'); sys.path.insert(0,'/home/user/FAoutput/tools/shgen')
from PIL import Image,ImageDraw
from skip import SK
import s3_engine as E
F=json.load(open('h_f.json')); S=set(SK)|{f['o'] for f in E.faces_of(F,0)}
A310={f['o']:f for f in json.load(open('a310f.json'))}
K=3; im=Image.open('/tmp/s3/ref3v.png').convert('RGB'); im=im.resize((im.width*K,im.height*K))
d=ImageDraw.Draw(im); s=1.185*K
def top(p): return (146.7*K+p[0]*s, 303*K-(76-p[1])*s)
def side(p): return (48.75*K+(76-p[1])*s, 381.25*K-(p[2]+16)*s)
def front(p): return (146.7*K+p[0]*s, 83.3*K-(p[2]+16)*s)
polys=[f['P'] for f in F if f['lod']==0 and f['o'] not in S]
for sd in (1,-1):
    for o in E.COWL+E.RING+E.CORE: polys.append([E.S(E.xf(p,sd)) for p in A310[o]['P']])   # v6: 2/3 size
    for prof in (E.PYL_A, E.PYL_B): polys.append([(sd*E.CX, f, u) for f, u in prof])
for P in polys:
    for pr in (top,side,front):
        pts=[pr(p) for p in P]; d.line(pts+[pts[0]],fill=(255,0,0),width=1)
im.save(sys.argv[1])

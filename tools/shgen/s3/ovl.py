import json,sys
from PIL import Image,ImageDraw
sys.path.insert(0,'/tmp/e2c'); from skip import SK
F=json.load(open(sys.argv[1])); out=sys.argv[2]; S=set(SK)
K=3; im=Image.open('/tmp/s3/ref3v.png').convert('RGB'); im=im.resize((im.width*K,im.height*K))
d=ImageDraw.Draw(im); s=1.185*K
def top(p): return (146.7*K+p[0]*s, 303*K-(76-p[1])*s)
def side(p): return (48.75*K+(76-p[1])*s, 381.25*K-(p[2]+16)*s)
def front(p): return (146.7*K+p[0]*s, 83.3*K-(p[2]+16)*s)
for f in F:
    if f['lod']!=0 or f['o'] in S: continue
    for pr in (top,side,front):
        pts=[pr(p) for p in f['P']]; d.line(pts+[pts[0]],fill=(255,0,0),width=1)
im.save(out)

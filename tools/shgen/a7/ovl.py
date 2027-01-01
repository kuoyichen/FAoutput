import json,sys
from PIL import Image,ImageDraw,ImageFilter
# usage: ovl.py out.png faces.json [faces2.json]   (first = blue/old, last = red/new)
S=float(sys.argv[4]) if len(sys.argv)>4 else 2.09
NOSE_TOP=(136,36); NOSE_SIDE=(270,None); SIDE_UP0=float(sys.argv[5]) if len(sys.argv)>5 else 300
Z=3
SKIP=set(range(10,18))
def top(x,y,z): return (NOSE_TOP[0]+x*S, NOSE_TOP[1]+(69-y)*S)
def side(x,y,z): return (270+(69-y)*S, SIDE_UP0-z*S)
ref=Image.open('/tmp/a7/ref.png').convert('RGB'); ref=ref.resize((ref.width*Z,ref.height*Z),Image.LANCZOS)
def edge(fn,skip=()):
    m=Image.new('L',ref.size,0); d=ImageDraw.Draw(m)
    for p in json.load(open(fn)):
        if p["lod"]!=0 or p["buf"] in SKIP: continue
        for f in (side,top): d.polygon([tuple(Z*c for c in f(*q)) for q in p['P']],fill=255)
    e=m.filter(ImageFilter.FIND_EDGES).point(lambda v:255 if v else 0)
    return e.filter(ImageFilter.MaxFilter(3))
out=Image.blend(ref,Image.new('RGB',ref.size,'white'),0.3)
fs=sys.argv[2:4] if len(sys.argv)>3 and sys.argv[3].endswith('.json') else [sys.argv[2]]
cols=[(40,90,255),(230,0,0)] if len(fs)>1 else [(230,0,0)]
for fn,c in zip(fs,cols): out.paste(c,mask=edge(fn))
out.save(sys.argv[1])

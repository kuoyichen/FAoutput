import json,sys
from PIL import Image,ImageDraw,ImageFilter
REF='/mnt/user-data/uploads/3a952b0a-image.png'
Z=4
import os; LOD=int(os.environ.get('LOD','0'))
KT=float(sys.argv[3]) if len(sys.argv)>3 else 1.757
KS=float(sys.argv[4]) if len(sys.argv)>4 else 1.69
NOSE=135
def top(x,f,u): return (121.5+x*KT, 3+(NOSE-f)*KT)
def side(x,f,u): return (144+(NOSE-f)*KS, SIDE_Y0-u*KS)
SIDE_Y0=float(sys.argv[5]) if len(sys.argv)>5 else 80
ref=Image.open(REF).convert('RGB'); ref=ref.resize((ref.width*Z,ref.height*Z),Image.LANCZOS)
def edge(fj,which):
    m=Image.new('L',ref.size,0); d=ImageDraw.Draw(m)
    for p in json.load(open(fj)):
        if p['lod']!=LOD or p['buf'] in (11,14): continue
        if which=='top' and p['buf'] in (1,2,3,4,5,10): continue
        fn=top if which=='top' else side
        d.polygon([tuple(Z*c for c in fn(*q)) for q in p['P']],fill=255)
    return m.filter(ImageFilter.FIND_EDGES).point(lambda v:255 if v else 0)
out=Image.blend(ref,Image.new('RGB',ref.size,'white'),0.4)
cols=[(40,90,255),(230,0,0)]
for i,fj in enumerate(sys.argv[2].split(',')):
    for w in ('top','side'): out.paste(cols[i],mask=edge(fj,w))
out.save(sys.argv[1])

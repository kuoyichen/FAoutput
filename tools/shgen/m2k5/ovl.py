# overlay SH faces (fexp json, lod0, subs at rest) on Kuoyi's colour 3-view. usage: ovl.py faces.json out.png [old.json] [S]
import json,sys
from PIL import Image,ImageDraw,ImageFilter
REF=__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'ref','M2000-5_TW_3view.png')
S=float(sys.argv[4]) if len(sys.argv)>4 else 794/144   # px per unit
NOSE=float(sys.argv[5]) if len(sys.argv)>5 else 97
ZB=float(sys.argv[6]) if len(sys.argv)>6 else -6
def side(x,y,z): return (988+(NOSE-y)*S, 499-(z-ZB)*S)
def top(x,y,z): return (268+x*S, 23+(NOSE-y)*S)   # top view: nose up, +x to image right
SKIP={1,2,3,8,9,10,11,12}  # gear legs, flame? keep surfaces
def edge(fn,fj,size):
    m=Image.new('L',size,0); d=ImageDraw.Draw(m)
    for p in json.load(open(fj)):
        if p['lod']!=0 or p['buf'] in SKIP: continue
        P=[fn(*q) for q in p['P']]
        if len(P)<3: d.line(P,fill=255); continue
        d.polygon(P,fill=255)
    return m.filter(ImageFilter.FIND_EDGES).point(lambda v:255 if v else 0)
ref=Image.open(REF).convert('RGB')
out=Image.blend(ref,Image.new('RGB',ref.size,'white'),0.35)
if len(sys.argv)>3 and sys.argv[3]!='-': out.paste((40,90,255),mask=edge(side,sys.argv[3],ref.size)); out.paste((40,90,255),mask=edge(top,sys.argv[3],ref.size))
out.paste((230,0,0),mask=edge(side,sys.argv[1],ref.size)); out.paste((230,0,0),mask=edge(top,sys.argv[1],ref.size))
out.crop((0,0,1817,866)).save(sys.argv[2])

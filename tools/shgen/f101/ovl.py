import json,sys
from PIL import Image,ImageDraw,ImageFilter
# ovl.py out.png faces_new.json [faces_old.json]
K=2.0; Z=3; NOSE=105
def top(x,y,z): return (5+(NOSE-y)*K, 237-x*K)
def side(x,y,z): return (6+(NOSE-y)*K, 72-z*K)
ref=Image.open(__import__('os').path.join(__import__('os').path.dirname(__import__('os').path.abspath(__file__)),'ref','F101_line.png')).convert('RGB'); ref=ref.resize((ref.width*Z,ref.height*Z),Image.LANCZOS)
def edge(fn_json):
    m=Image.new('L',ref.size,0); d=ImageDraw.Draw(m)
    for p in json.load(open(fn_json)):
        if p['lod']!=0: continue
        for fn in (side,top): d.polygon([tuple(Z*c for c in fn(*q)) for q in p['P']],fill=255)
    return m.filter(ImageFilter.FIND_EDGES).point(lambda v:255 if v else 0)
out=Image.blend(ref,Image.new('RGB',ref.size,'white'),0.3)
if len(sys.argv)>3: out.paste((40,90,255),mask=edge(sys.argv[3]))
out.paste((230,0,0),mask=edge(sys.argv[2]))
out.crop((0,0,1290,1090)).save(sys.argv[1])

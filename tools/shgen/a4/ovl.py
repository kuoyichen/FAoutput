import json,sys
from PIL import Image,ImageDraw,ImageFilter
KS,KP=9.4,9.475; ZN=-9
def side(x,y,z): return (166+(60-y)*KS, 441-(z-ZN)*KS)
def top(x,y,z): return (103+(60-y)*KP, 677-x*KP)
ref=Image.open('ref.png').convert('RGB')
plan=Image.open('plan_r.png').convert('RGB')
def edge(fn_json,fn,size,parts):
    m=Image.new('L',size,0); d=ImageDraw.Draw(m)
    for p in json.load(open(fn_json)):
        if p['lod']!=0: continue
        if (p['buf']!=0)!=parts: continue
        if len(p['P'])<3: d.line([fn(*q) for q in p['P']],fill=255,width=1); continue
        d.polygon([fn(*q) for q in p['P']],fill=255)
    e=m.filter(ImageFilter.FIND_EDGES).point(lambda v:255 if v else 0)
    return e
def make(fn,base,crop):
    out=Image.blend(base,Image.new('RGB',base.size,'white'),0.45)
    if len(sys.argv)>3: out.paste((40,90,255),mask=edge(sys.argv[3],fn,base.size,False))
    out.paste((0,160,0),mask=edge(sys.argv[1],fn,base.size,True))
    out.paste((230,0,0),mask=edge(sys.argv[1],fn,base.size,False))
    return out.crop(crop)
a=make(side,ref,(140,80,1320,650)); b=make(top,plan,(60,240,1320,1100))
W=max(a.width,b.width); o=Image.new('RGB',(W,a.height+b.height),'white'); o.paste(a,(0,0)); o.paste(b,(0,a.height)); o.save(sys.argv[2])

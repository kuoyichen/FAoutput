"""Overlay SH polygons (list of {'P':[...]}) on the A6M2b 3-view (ref3.png, x3). red = new, blue = old."""
import json,sys
from PIL import Image,ImageDraw
S=3; K=2.87*S
V=dict(top=(72.5*S,523*S),side=(73*S,168*S),front=(345*S,296*S))
def tr(view,q):
    x,y,z=q
    if view=='top': X0,Y0=V['top']; return (X0+(36-y)*K, Y0-x*K)
    if view=='side': X0,Y0=V['side']; return (X0+(36-y)*K, Y0-(z-2)*K)
    X0,Y0=V['front']; return (X0-x*K, Y0-(z-2)*K)
def draw(im,polys,col):
    d=ImageDraw.Draw(im,'RGBA')
    for p in polys:
        pts=p['P']
        for view in ('top','side','front'):
            if view=='side' and all(q[0]>1 for q in pts): continue
            if view=='top' and all(q[2]<-1 for q in pts) and False: continue
            L=[tr(view,q) for q in pts]; d.polygon(L,outline=col)
if __name__=='__main__':
    im=Image.open('/tmp/a6m/ref3.png').convert('RGB'); im=Image.blend(im,Image.new('RGB',im.size,'white'),0.35)
    i=1
    while i+1<len(sys.argv)-1:
        polys=json.load(open(sys.argv[i])); col=tuple(int(c) for c in sys.argv[i+1].split(','))+(255,)
        draw(im,polys,col); i+=2
    im.save(sys.argv[-1])
    im.crop((60*S,60*S,345*S,230*S)).save(sys.argv[-1].replace('.png','_side.png'))
    im.crop((60*S,340*S,370*S,710*S)).save(sys.argv[-1].replace('.png','_top.png'))
    im.crop((160*S,240*S,530*S,330*S)).save(sys.argv[-1].replace('.png','_front.png'))

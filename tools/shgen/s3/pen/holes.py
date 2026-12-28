import sys,numpy as np,collections
sys.path.insert(0,'/tmp/pen'); import pen
def dil(m,k):
    o=m.copy()
    for dy in range(-k,k+1):
        for dx in range(-k,k+1): o|=np.roll(np.roll(m,dy,0),dx,1)
    return o
def ero(m,k): return ~dil(~m,k)
SH=sys.argv[1]
views=[(az,el) for el in (-40,-15,-3,5,20,45) for az in range(0,360,30)]
res=pen.run(SH,views,170,(0,-3,5),{"_PLgearDown":1})
tot=0; near=collections.Counter()
for r in res:
    cov=r['ZI']>=0
    clo=ero(dil(cov,2),2)
    h=clo&~cov
    n=int(h.sum()); tot+=n
    if n:
        ys,xs=np.nonzero(h)
        for y,x in zip(ys,xs):
            w=r['ZI'][max(0,y-3):y+4,max(0,x-3):x+4]; ids=set(w[w>=0].tolist())
            for i in ids: near[r['faces'][i]['o']]+=1
print(SH,'hole px',tot)
F={}
for r in res:
    for f in r['faces']:
        P=[q for q in f['p'] if q]; F.setdefault(f['o'],[round(sum(q[i] for q in P)/len(P)) for i in range(3)])
for o,n in near.most_common(30): print(hex(o),F[o],n)
from PIL import Image
best=sorted(res,key=lambda r:-int((ero(dil(r['ZI']>=0,2),2)&~(r['ZI']>=0)).sum()))[:6]
tiles=[]
for r in best:
    cov=r['ZI']>=0; h=ero(dil(cov,2),2)&~cov
    img=np.zeros(cov.shape+(3,),np.uint8); img[cov]=(110,110,110); img[r['BAD']]=(60,60,160); img[h]=(255,0,0)
    im=Image.fromarray(img); 
    from PIL import ImageDraw; ImageDraw.Draw(im).text((3,3),f"{r['az']}:{r['el']}",fill=(255,255,0)); tiles.append(im)
W,H=tiles[0].size; o=Image.new('RGB',(W*3,H*2))
for i,t in enumerate(tiles): o.paste(t,((i%3)*W,(i//3)*H))
o.save(sys.argv[2])

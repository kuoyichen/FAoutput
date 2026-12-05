import sys; sys.path.insert(0,'/tmp/f6f/v4'); sys.path.insert(0,'/tmp/f6f')
import emu, view, json
from render import loadpic
from PIL import Image, ImageChops
st=json.loads(sys.argv[2]); V=json.loads(sys.argv[3]); out=sys.argv[4]
st['stations']={int(k):v for k,v in st.get('stations',{}).items()}
import os; pic=loadpic(os.environ.get('PICP','out/_F6F_4.PIC')); sh=emu.SH(sys.argv[1]); rows=[]
for az,el in V:
    P=sh.run(view.eye_of(az,el),dict(st),runs=int(os.environ.get('RUNS','2')))
    a=view.draw(P,pic,az,el,S=7,W=900,H=600); b=view.draw(P,pic,az,el,S=7,W=900,H=600,zbuf=True)
    d=ImageChops.difference(a.convert('RGB'),b.convert('RGB')).convert('L').point(lambda x:255 if x>40 else 0)
    print(az,el,'diff px',sum(1 for x in d.getdata() if x))
    row=Image.new('RGB',(2700,600)); row.paste(a,(0,0)); row.paste(b,(900,0)); row.paste(d.convert('RGB'),(1800,0)); rows.append(row)
W=Image.new('RGB',(2700,600*len(rows)))
for i,r in enumerate(rows): W.paste(r,(0,600*i))
W.save(out)

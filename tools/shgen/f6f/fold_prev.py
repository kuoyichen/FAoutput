import sys; sys.path[:0]=['/tmp/f6f/v4','/tmp/f6f']
import emu, view
from render import loadpic
from PIL import Image, ImageDraw
import os; pic=loadpic(os.environ['PICP']); sh=emu.SH(os.environ['SHP'])
st=dict(vars={'_PLgearDown':1,'_PLgearPos':0},speed=0,thrust=0)
W,H=700,480; out=Image.new('RGB',(W*2,H*2),'white')
for k,(az,el) in enumerate([(0,1),(90,1),(0,89),(150,30)]):
    P=sh.run(view.eye_of(az,el),dict(st),runs=60); im=view.draw(P,pic,az,el,S=4.5,W=W,H=H)
    ImageDraw.Draw(im).text((10,8),'az %d el %d'%(az,el),fill=(0,0,0)); out.paste(im,((k%2)*W,(k//2)*H))
out.save('fold.png')

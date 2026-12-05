import sys; sys.path[:0]=['/tmp/f6f/v4','/tmp/f6f']
import emu, view
from render import loadpic
from PIL import Image, ImageDraw
import os; pic=loadpic(os.environ['PICP']); sh=emu.SH(os.environ['SHP'])
ST={'stations':{2:('TANK',1),3:('MK-82',2),4:('MK-83',2)}}
rows=[('flight, gear up, stores', dict(ST,vars={'_PLgearDown':0,'_PLgearPos':0},alt=512000,speed=300,thrust=80),[(35,25),(215,-25)],2),
      ('gear down + stores', dict(ST,vars={'_PLgearDown':1,'_PLgearPos':0},alt=512000,speed=150,thrust=60),[(60,10),(240,-15)],2),
      ('parked: wings folded, prop stopped (idle, not rolling)', dict(vars={'_PLgearDown':1,'_PLgearPos':0},speed=0,thrust=10),[(40,25),(140,20)],60),
      ('roll right + pull: ailerons / elevators', dict(vars={'_PLgearDown':0,'_PLgearPos':0},alt=512000,speed=300,thrust=80,player=True,roll=-20000,pitch=20000),[(200,30),(20,20)],2)]
W,H=800,520; out=Image.new('RGB',(W*2,H*len(rows)),'white')
for r,(t,st,vs,runs) in enumerate(rows):
    for c,(az,el) in enumerate(vs):
        P=sh.run(view.eye_of(az,el),dict(st),runs=runs)
        im=view.draw(P,pic,az,el,S=5.5,W=W,H=H); ImageDraw.Draw(im).text((10,8),t+'  (az %d el %d)'%(az,el),fill=(0,0,0)); out.paste(im,(c*W,r*H))
out.save(os.environ.get('OUTP','prev.png'))

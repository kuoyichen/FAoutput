import sys; sys.path.insert(0,'/home/user/FAoutput/tools/shgen/a6m')
import emu, view, json, os
from render import loadpic
from PIL import Image
sh=emu.SH(sys.argv[1]); pic=loadpic(sys.argv[2]); st=json.loads(sys.argv[3]); V=json.loads(sys.argv[4]); out=sys.argv[5]
S=float(os.environ.get('S','7')); W=int(os.environ.get('W','900')); H=int(os.environ.get('H','600'))
ims=[]
for az,el in V:
    P=sh.run(view.eye_of(az,el),dict(st),runs=int(os.environ.get('RUNS','2')))
    ims.append(view.draw(P,pic,az,el,S=S,W=W,H=H,zbuf=True))
cols=int(os.environ.get('COLS','2')); rows=(len(ims)+cols-1)//cols
M=Image.new('RGB',(W*cols,H*rows),(255,255,255))
for i,im in enumerate(ims): M.paste(im,((i%cols)*W,(i//cols)*H))
M.save(out)

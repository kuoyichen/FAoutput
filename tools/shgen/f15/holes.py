# render many views with bg magenta; count enclosed bg pixels (holes) per view; save a sheet of the worst
import sys,subprocess,numpy as np
from PIL import Image
from scipy import ndimage
sh=sys.argv[1]; out=sys.argv[2]; DIST=sys.argv[3] if len(sys.argv)>3 else '300'; extra=sys.argv[4:] 
R='/home/user/FAoutput/tools/fa_render/fa_render.py'
views=[(az,el) for el in (-30,-10,5,20,40,65) for az in range(0,360,30)]
res=[]
import os
for az,el in views:
    p=f'/tmp/f15/h_{az}_{el}.png'
    subprocess.run(['python3',R,sh,p,'--az',str(az),'--el',str(el),'--size','800x600','--bg','1','--dist',DIST]+extra,capture_output=True)
    a=np.array(Image.open(p).convert('RGB')).astype(int)
    bg=(a[:,:,0]>250)&(a[:,:,1]<5)&(a[:,:,2]>250)
    lab,n=ndimage.label(bg)
    border=set(np.unique(np.r_[lab[0],lab[-1],lab[:,0],lab[:,-1]]))
    holes=np.isin(lab,[i for i in range(1,n+1) if i not in border])
    k=int(holes.sum()); res.append((k,az,el,p))
    if k:
        a2=a.copy(); a2[holes]=[0,255,0]; Image.fromarray(a2.astype(np.uint8)).save(p)
res.sort(reverse=True)
for r in res[:15]: print(r[:3])
ims=[Image.open(r[3]) for r in res[:6] if r[0]>0]
if ims:
    W=Image.new('RGB',(800*3,600*2))
    for i,im in enumerate(ims): W.paste(im,((i%3)*800,(i//3)*600))
    W.resize((1200,600)).save(out)

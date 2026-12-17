# coarse land cover (8x8 samples per cell) + land fraction per cell
exec(open('geo.py').read())
wc_load(8)
S=8
c=(np.arange(NC*S)+0.5)*CELL_FT/S
X,Z=np.meshgrid(c,c)            # rows = Z (south first)
lon,lat=ft2ll(X,Z)
L=lc(lon,lat)
np.save('/tmp/rb/lc_coarse.npy',L)
land=is_land(L)
frac=land.reshape(NC,S,NC,S).mean(axis=(1,3))
np.save('/tmp/rb/landfrac.npy',frac)
tl=land.reshape(NC//4,4*S,NC//4,4*S).any(axis=(1,3))
print('land cells',(frac>=0.5).sum(),'tiles with land',tl.sum())
from PIL import Image
im=np.zeros((NC*S,NC*S,3),np.uint8); im[:]=(20,50,120); im[land]=(60,150,60)
Image.fromarray(im[::-1]).resize((1024,1024)).save('/tmp/rb/coarse.png')

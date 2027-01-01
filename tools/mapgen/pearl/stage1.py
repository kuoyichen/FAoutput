exec(open('geo.py').read())
wc_load(4)
S=8
c=(np.arange(256*S)+0.5)*CELL_FT/S
X,Z=np.meshgrid(c,c)            # rows = Z (south first)
lon,lat=ft2ll(X,Z)
L=lc(lon,lat)
np.save('lc_coarse.npy',L)
land=is_land(L)
frac=land.reshape(256,S,256,S).mean(axis=(1,3))
np.save('landfrac.npy',frac)
tl=land.reshape(64,4*S,64,4*S).any(axis=(1,3))
print('land cells',(frac>=0.5).sum(),'tiles with land',tl.sum())
from PIL import Image
im=np.zeros((256*S,256*S,3),np.uint8); im[:]=(20,50,120); im[land]=(60,150,60)
Image.fromarray(im[::-1]).resize((1024,1024)).save('coarse.png')
print(lon.min(),lon.max(),lat.min(),lat.max())

import math,os,sys,io,numpy as np,urllib.request
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
def t(lon,lat,z):
    n=2**z; x=(lon+180)/360*n; y=(1-np.arcsinh(np.tan(np.radians(lat)))/np.pi)/2*n; return x,y
def get(z,x,y):
    p='/tmp/ph/dem/%d_%d_%d.png'%(z,x,y)
    if not os.path.exists(p):
        for k in range(4):
            try:
                d=urllib.request.urlopen('https://s3.amazonaws.com/elevation-tiles-prod/terrarium/%d/%d/%d.png'%(z,x,y),timeout=30).read(); open(p,'wb').write(d); break
            except Exception as e: err=e
    return p
def mosaic(z,lon0,lat0,lon1,lat1):
    x0,y0=t(lon0,lat1,z); x1,y1=t(lon1,lat0,z)
    xs=range(int(x0),int(x1)+1); ys=range(int(y0),int(y1)+1)
    with ThreadPoolExecutor(16) as ex: list(ex.map(lambda a:get(z,*a),[(x,y) for x in xs for y in ys]))
    M=np.zeros((len(ys)*256,len(xs)*256),np.float32)
    for j,y in enumerate(ys):
        for i,x in enumerate(xs):
            a=np.array(Image.open('/tmp/ph/dem/%d_%d_%d.png'%(z,x,y)).convert('RGB')).astype(np.float32)
            M[j*256:(j+1)*256,i*256:(i+1)*256]=a[:,:,0]*256+a[:,:,1]+a[:,:,2]/256-32768
    return M,(xs[0],ys[0],z)
def sample(M,org,lon,lat):
    x0,y0,z=org; x,y=t(lon,lat,z); px=(x-x0)*256; py=(y-y0)*256
    # bilinear
    px=np.clip(px,0,M.shape[1]-1.001); py=np.clip(py,0,M.shape[0]-1.001)
    i=np.floor(px).astype(int); j=np.floor(py).astype(int); fx=px-i; fy=py-j
    return (M[j,i]*(1-fx)*(1-fy)+M[j,i+1]*fx*(1-fy)+M[j+1,i]*(1-fx)*fy+M[j+1,i+1]*fx*fy)

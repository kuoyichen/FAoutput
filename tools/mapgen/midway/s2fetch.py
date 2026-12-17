# Sentinel-2 L2A (AWS sentinel-cogs, cloud-free 2024 scenes) of the three atolls on a 0.0001 deg lon/lat grid:
# TCI (true colour) + B08 (near infrared). Output /tmp/mw/s2/<name>.npz (rgb, nir, bounds).
import rasterio, numpy as np, os, sys
from rasterio.warp import reproject, Resampling
from rasterio.transform import from_bounds
B='https://sentinel-cogs.s3.us-west-2.amazonaws.com/sentinel-s2-l2a-cogs/1/R/'
ATOLLS={'midway':('DM/2024/3/S2A_1RDM_20240307_0_L2A',-177.45,28.16,-177.29,28.30),
        'kure':  ('CM/2024/2/S2A_1RCM_20240206_0_L2A',-178.39,28.37,-178.26,28.47),
        'ph':    ('FL/2024/2/S2B_1RFL_20240228_0_L2A',-176.00,27.74,-175.70,27.98)}
RES=0.0001
os.makedirs('/tmp/mw/s2',exist_ok=True)
for n,(sc,L,Bo,R,T) in ATOLLS.items():
    W=int(round((R-L)/RES)); H=int(round((T-Bo)/RES)); tr=from_bounds(L,Bo,R,T,W,H)
    rgb=np.zeros((3,H,W),np.uint8); nir=np.zeros((H,W),np.uint16)
    with rasterio.open('/vsicurl/'+B+sc+'/TCI.tif') as r:
        for b in range(3): reproject(rasterio.band(r,b+1),rgb[b],dst_transform=tr,dst_crs='EPSG:4326',resampling=Resampling.bilinear)
    with rasterio.open('/vsicurl/'+B+sc+'/B08.tif') as r:
        reproject(rasterio.band(r,1),nir,dst_transform=tr,dst_crs='EPSG:4326',resampling=Resampling.bilinear)
    np.savez_compressed('/tmp/mw/s2/%s.npz'%n,rgb=np.moveaxis(rgb,0,-1),nir=nir,bounds=np.array([L,Bo,R,T]))
    print(n,rgb.shape,nir.max())

# per-vertex height from AWS terrarium z10: 0.5*mean + 0.5*max of 7x7 samples within +-0.5 cell
exec(open('geo.py').read()); exec(open('dem.py').read())
lon0,lat0=ft2ll(0,0); lon1,lat1=ft2ll(NC*CELL_FT,NC*CELL_FT)
M,o=mosaic(10,lon0-0.05,lat0-0.05,lon1+0.05,lat1+0.05)
print(M.shape)
off=(np.arange(7)-3)/6.0*CELL_FT
c=np.arange(NC)*CELL_FT
Z=c[:,None,None,None]+off[None,None,:,None]+0*off[None,None,None,:]
X=c[None,:,None,None]+off[None,None,None,:]+0*off[None,None,:,None]
lon,lat=ft2ll(X+0*Z,Z+0*X)
e=sample(M,o,lon,lat)
H=0.5*e.mean(axis=(2,3))+0.5*e.max(axis=(2,3))
np.save('/tmp/rb/dem_vert.npy',H)
print(H.max(), np.percentile(H,99))

exec(open('geo.py').read()); exec(open('dem.py').read())
lon0,lat0=ft2ll(0,0); lon1,lat1=ft2ll(256*CELL_FT,256*CELL_FT)
z=10
M,o=mosaic(z,lon0,lat0,lon1,lat1)
print(M.shape)
# per vertex: 7x7 samples within +-0.5 cell
H=np.zeros((256,256))
off=(np.arange(7)-3)/6.0*CELL_FT
for r in range(256):
    Z=r*CELL_FT+off[:,None]+0*off[None,:]; 
    for cidx in range(256):
        X=cidx*CELL_FT+off[None,:]+0*off[:,None]
        lon,lat=ft2ll(X,Z); e=sample(M,o,lon,lat)
        H[r,cidx]=0.5*e.mean()+0.5*e.max()
np.save('dem_vert.npy',H)
print(H.max(), np.percentile(H,99))

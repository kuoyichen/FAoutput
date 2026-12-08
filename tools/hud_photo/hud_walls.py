# side walls (Kuoyi green areas): sill line (459,730)->(0,880) and mirror, painted down to the bottom
def side_walls(can,op,x0,xr,Y0L,Y0R,K=0.33):
  H,W=op.shape
  samp=can[0:1,0:1].reshape(-1,3).astype(np.float32)
  base=np.array([84,88,96],np.float32)
  blur=cv2.GaussianBlur(can,(0,0),6).astype(np.float32)
  rng=np.random.default_rng(7)
  yy,xx=np.mgrid[0:H,0:W].astype(np.float32)
  for side in (0,1):
    # local coordinate u = distance from the photo edge outward, sill y at u
    if side==0: u=x0-xx; ex=x0
    else: u=xx-xr; ex=xr
    ys=(Y0L if side==0 else Y0R)+K*u  # sill line y: only goes down outward
    reg=(u>-45)&(yy>=ys-18)
    d=yy-ys  # depth below sill line
    col=np.zeros((H,W,3),np.float32)
    # wall: base colour darkened with depth and toward the outside
    k=np.clip(0.95-0.0025*np.maximum(d,0)-0.0006*np.maximum(u,0),0.45,1)
    col[:]=base[None,None,:]
    col*=k[...,None]
    # sill rail: 18 px band above the line, light top edge, dark lip under it
    rail=(d>=-18)&(d<0)
    t=(d+18)/18
    railc=np.array([128,134,142],np.float32)*(1.1-0.45*t)[...,None]
    col=np.where(rail[...,None],railc,col)
    col[(d>=-18)&(d<-15)]=np.array([170,176,184],np.float32)
    col[(d>=0)&(d<5)]=np.array([22,24,28],np.float32)
    # panel seams parallel to the sill and vertical frame seams
    for off in (60,125):
      col[(np.abs(d-off)<1.5)&(d>5)]*=0.55
    for uu in (120,260,380):
      col[(np.abs(u-uu)<1.5)&(d>5)]*=0.55
    # rivets along the seams
    for off in (60,125):
      for uu in np.arange(20,ex if side==0 else W-xr,24):
        yv=(Y0L if side==0 else Y0R)+K*uu+off-8
        xv=ex-uu if side==0 else ex+uu
        cv2.circle(col,(int(xv),int(yv)),2,(150,156,164),-1)
    # slight grain so it matches the stylised photo
    col+=rng.normal(0,4,col.shape[:2])[...,None]
    # blend the first 70 px with the mirrored (blurred) photo edge so there is no seam
    FB=70
    for j in range(FB):
      xc=ex-1-j if side==0 else ex+1+j
      xsrc=ex+1+j if side==0 else ex-1-j
      a=0.85*(1-j/FB)
      m=(d[:,xc]>0)
      col[m,xc]=a*blur[m,xsrc]+(1-a)*col[m,xc]
    sel=reg&~op
    can[sel]=np.clip(col[sel],0,255).astype(np.uint8)
    op|=sel
  return op

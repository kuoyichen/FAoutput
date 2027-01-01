import numpy as np
from PIL import Image
from scipy import ndimage as nd
Z=3
im=Image.open('ref.png').convert('L'); im=im.resize((im.width*Z,im.height*Z),Image.LANCZOS)
A=np.array(im)<225
def dsil(box,it=3):
    x0,y0,x1,y1=[v*Z for v in box]; a=A[y0:y1,x0:x1]
    a=nd.binary_dilation(a,iterations=it)
    lab,n=nd.label(~a); bg=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))
    inside=~np.isin(lab,list(bg))
    full=np.zeros(A.shape,bool); full[y0:y1,x0:x1]=nd.binary_erosion(inside|a,iterations=it)
    return full
T=dsil((0,113,428,362)); S=dsil((0,0,428,89))
np.save('dsil.npy',np.stack([T,S]))
Image.fromarray(((T|S)*255).astype(np.uint8)).save('dsil.png')

"""F0-aware preview (elevator states / hangar eye): python3 nimz_state_preview.py CLOCK out.png [dir]"""
import sys, json, subprocess, numpy as np
import os; HERE=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,HERE)
import cv_view, sh_view
from sh_view import load_tex, load_pal
from PIL import Image
D=sys.argv[3] if len(sys.argv)>3 else '/mnt/project-files/nimitz/v15/'
tex=load_tex(D+'_NIMZ.PIC'); pal=load_pal(HERE+'/../../../PIC/PALETTE.PAL')
def faces(clock, eye):   # eye (x,fwd,up)
    subprocess.run(['node',HERE+'/nimz_flow_dump.cjs',D+'NIMZ.SH',str(clock),str(eye[0]),str(eye[2]),str(eye[1]),'/tmp/nimz_flow_f.json'],check=True,capture_output=True)
    out=[]
    for f in json.load(open('/tmp/nimz_flow_f.json'))['faces']:
        P=np.array(f['p'],float); n=f['n']
        pt=(P[0][0],P[0][2],P[0][1]) if n else None
        out.append((P,f['c'],tuple(n) if n else None,pt,f['fl'],[tuple(u) for u in f['uv']] if f['uv'] else None))
    return out
def render(clock, eye, tgt, W=1000, H=560):
    F=faces(clock, eye); sh_view.run=lambda c,e,s:F
    return sh_view.render(None, tex, pal, eye, tgt, W=W, H=H, fov=0.9)
views=[(int(sys.argv[1]),(700,-400,260),(40,-120,40)),(int(sys.argv[1]),(260,40,60),(70,-60,30)),
       (int(sys.argv[1]),(-260,-120,60),(-70,-260,30)),(int(sys.argv[1]),(0,0,30),(30,-200,30))]
g=Image.new('RGB',(2000,1120))
for k,(c,e,t) in enumerate(views): g.paste(Image.fromarray(np.asarray(render(c,e,t))),((k%2)*1000,(k//2)*560))
g.save(sys.argv[2]); print(sys.argv[2])

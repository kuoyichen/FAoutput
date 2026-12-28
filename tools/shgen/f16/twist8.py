"""split only the twisted faces created by Kuoyi's F16 point moves (stock ones left as they are)"""
import sys,os
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),'..'))
import sh_crashfix as C
# 8 from his point moves (nozzle sides, stab tips) + 2 main-door edge strips made 2 thin by the shorter gear
NEW=(0x38b3,0x38cc,0x3f42,0x3f5b,0x42cd,0x42e6,0x4606,0x464b,0x49b7,0x49ce)
orig=C.risky_faces
C.risky_faces=lambda c,T,a:[t for t in orig(c,T,a) if t[0] in NEW]
out,n=C.fix(open(sys.argv[1],'rb').read(),2.0,False); assert n==len(NEW),n
open(sys.argv[2],'wb').write(out); print('split',n)

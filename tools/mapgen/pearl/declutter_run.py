import json
import os
if os.path.exists("objects_dc.json"): os.remove("objects_dc.json")
exec(open('geo.py').read()); exec(open('objects.py').read()); exec(open('declutter.py').read())
src=[list(r) for r in AIRFIELDS+BUILD+SHIPS+AAA]
wc_load(2)
A,B,S,G,log=declutter(AIRFIELDS,BUILD,SHIPS,'declutter_log.txt',AAA)
json.dump({'src':src,'A':A,'B':B,'S':S,'G':G},open('objects_dc.json','w'))
print(len(src),'->',len(A)+len(B)+len(S)+len(G)); print(sum('DROPPED' in l for l in log),'dropped',sum('moved' in l for l in log),'moved')

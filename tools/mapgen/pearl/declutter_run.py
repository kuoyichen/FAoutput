import json
import os
if os.path.exists("objects_dc.json"): os.remove("objects_dc.json")
exec(open('geo.py').read()); exec(open('objects.py').read()); exec(open('declutter.py').read())
src=[list(r) for r in AIRFIELDS+BUILD+SHIPS]
wc_load(2)
A,B,S,log=declutter(AIRFIELDS,BUILD,SHIPS,'declutter_log.txt')
json.dump({'src':src,'A':A,'B':B,'S':S},open('objects_dc.json','w'))
print(len(src),'->',len(A)+len(B)+len(S)); print(sum('DROPPED' in l for l in log),'dropped',sum('moved' in l for l in log),'moved')

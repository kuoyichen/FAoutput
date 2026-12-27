import json,sys
sys.path.insert(0,'/tmp/e2c'); from skip import SK
F=json.load(open('/tmp/e2c/mf.json')); S=set(SK)
P=[p for f in F if f['lod']==0 and f['o'] not in S for p in f['P']]
bb=[min(p[0] for p in P),max(p[0] for p in P),min(p[2] for p in P),max(p[2] for p in P),min(p[1] for p in P),max(p[1] for p in P)]
print(bb); json.dump(bb,open('/tmp/e2c/bbox.json','w'))

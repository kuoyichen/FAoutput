# painter-vs-depth check (from a6 A6_kuoyi_check/pen.py; v6: cull by the face header normal like FA). usage: python3 drv.py X.SH  [V2=1 other views]
import sys,json
sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__))); import pen
SH=sys.argv[1]
import os
views=[(az,el) for el in (-30,-10,10,30) for az in range(0,360,45)] if not os.environ.get("V2") else [(az+22,el) for el in (-45,-20,-5,5,20,45) for az in range(0,360,45)]
res=pen.run(SH,views,260,(0,-5,5),{"_PLgearDown":1})
tot={};allbad=0
for r in res:
    allbad+=r['bad']; F=r['faces']
    for (a,b),n in r['pairs'].items():
        k=(F[a]['o'],F[b]['o']); tot[k]=tot.get(k,0)+n
print(SH,'bad px',allbad)
for (a,b),n in sorted(tot.items(),key=lambda x:-x[1])[:40]: print(hex(a),'drawn over',hex(b),n)
geo={}
for r in res:
    for f in r['faces']:
        P=[q for q in f['p'] if q]
        geo.setdefault(f['o'],(f['col'],hex(f['fl']),[round(sum(q[i] for q in P)/len(P)) for i in range(3)],len(P)))
import pickle; pickle.dump((tot,geo),open(SH.split('/')[-1]+'.pk','wb'))
for (a,b),n in sorted(tot.items(),key=lambda x:-x[1])[:25]: print(hex(a),geo[a],'|',hex(b),geo[b],n)

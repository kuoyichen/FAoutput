import sys,pickle
sys.path.insert(0,'/tmp/pen'); import pen
SH=sys.argv[1]
views=[(az,el) for el in (-8,0,6) for az in range(0,360,30)]
res=pen.run(SH,views,200,(0,-5,5),{"_PLgearDown":1})
tot={};geo={};per={}
for r in res:
    F=r['faces']; per[(r['az'],r['el'])]=r['bad']
    for f in F:
        P=[q for q in f['p'] if q]; geo.setdefault(f['o'],(f['col'],[round(sum(q[i] for q in P)/len(P)) for i in range(3)],len(P)))
    for (a,b),n in r['pairs'].items():
        k=(F[a]['o'],F[b]['o']); tot[k]=tot.get(k,0)+n
print(SH,'bad',sum(per.values())); print(sorted(per.items(),key=lambda x:-x[1])[:8])
for (a,b),n in sorted(tot.items(),key=lambda x:-x[1])[:25]: print(n,hex(a),geo[a],'over',hex(b),geo[b])

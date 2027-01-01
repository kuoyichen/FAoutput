"""F4J -> line drawing touch-up. p = [x, fwd, up] SH units. Fin taller (+5 at top), nose cone droops (tip -3) + deeper chin."""
import json,sys
WORLD={0,1,2,3,20,22,23}          # buffers in world coords (main LODs + rudder); gear/flap/hook/flame parts untouched
FIN_K=0.0                         # fin kept at stock height (Kuoyi 2026-12-24)
def clamp(v,a,b): return max(a,min(b,v))
def F(p):
    x,f,u=[float(c) for c in p]
    if f<=-40 and abs(x)<=3 and u>10: u=u+(u-10)*FIN_K
    if f>50:
        w=clamp((f-56)/(94-56),0,1)
        u-=3.0*w**1.2                                  # whole cone droops toward the tip
        if u<-5: u-=1.5*clamp((f-50)/14,0,1)*clamp((94-f)/16,0,1)   # deeper radome chin
    return [x,f,u]
if __name__=='__main__':
    m=json.load(open(sys.argv[1])); out={}
    for v in m['verts']:
        if v['buf'] not in WORLD: continue
        q=[round(c) for c in F(v['p'])]
        if q!=v['p']: out[v['id']]=q
    json.dump(out,open(sys.argv[2],'w')); print(len(out),'verts moved',file=sys.stderr)

# Declutter: no two map objects may overlap (Kuoyi 2026-12-17).
# Footprint = top view of every face the object's SH draws (shfoot.cjs -> footprints.json, 40 ft cells),
# rotated by the MM heading (compass; X east, Z north) and grown by one cell of margin.
# Objects are placed in priority order: airfields (fixed), docks/cranes, ships, buildings. An object that
# overlaps one already placed moves to the nearest free spot (same heading; ships stay on water, buildings
# keep their centre on land); if there is none within the search radius it is dropped, so fewer objects
# stand for the group.
import json, math
import numpy as np
R=40
_FP=json.load(open('footprints.json'))
_LOC={}
def local_pts(t):
    if t in _LOC: return _LOC[t]
    v=_FP[t]; g=np.array(list(v['bits']),np.uint8).reshape(v['h'],v['w'])
    j,i=np.nonzero(g); P=[]
    for sx in (0.15,0.5,0.85):
        for sz in (0.15,0.5,0.85): P.append(np.stack([(v['x0']+i+sx)*R,(v['z0']+j+sz)*R],1))
    _LOC[t]=np.concatenate(P); return _LOC[t]
def world_cells(t,X,Z,h,margin=1):
    a=math.radians(h); P=local_pts(t)
    wx=X+P[:,0]*math.cos(a)+P[:,1]*math.sin(a); wz=Z-P[:,0]*math.sin(a)+P[:,1]*math.cos(a)
    c=np.unique(np.stack([np.floor(wx/R),np.floor(wz/R)],1).astype(np.int64),axis=0)
    if margin:
        c=np.unique(np.concatenate([c+[dx,dz] for dx in range(-margin,margin+1) for dz in range(-margin,margin+1)]),axis=0)
    return c
def _key(c): return c[:,0]*1000003+c[:,1]
def _landfrac(c):
    lo,la=ft2ll((c[:,0]+0.5)*R,(c[:,1]+0.5)*R)
    return float(np.mean(is_land(lc(lo,la))))
NUDGE_N={'Ford Island NAS':3000}   # ft north (Kuoyi 2026-12-17 23:07)
def fit_airfield(rec, occ, maxd=1600):
    # FA objects are ~3x real size: slide/turn (90 deg steps) the airfield so as much of it as possible is on land.
    # If it still does not fit (Ford Island is smaller than any FA airfield, Kuoyi 2026-12-17) search further out
    # (up to 40,000 ft) for the nearest open land where it fits whole and touches no other airfield.
    t,lo,la,h,n=rec; X,Z=ll2ft(lo,la)
    def search(md,step,need):
        best=None
        for hh in (h,h+90,h+180,h+270):
            full=world_cells(t,X,Z,hh); core=world_cells(t,X,Z,hh,0)[::3]
            for dx in range(-md,md+1,step):
                for dz in range(-md,md+1,step):
                    if dx*dx+dz*dz>md*md: continue
                    if occ and not occ.isdisjoint(_key(full+[dx,dz]).tolist()): continue
                    lf=_landfrac(core+[dx,dz])
                    if need and lf<need: continue
                    f=(-math.hypot(dx,dz)) if need else lf-0.02*math.hypot(dx,dz)*R/1000-(0.01 if hh!=h else 0)
                    if best is None or f>best[0]: best=(f,dx,dz,hh,lf)
        return best
    best=search(maxd//R,5,None)
    if best[4]<0.95:
        occ=set(occ)|RESERVED     # keep clear of the 1941 buildings and berths: it goes to open ground
        best=search(40000//R,25,0.98) or best
    f,dx,dz,hh,lf=best; lo2,la2=ft2ll(X+dx*R,Z+dz*R)
    if n in NUDGE_N:   # Kuoyi: push this airfield further north, then re-fit on whole land from there
        lo3,la3=ft2ll(X+dx*R,Z+dz*R+NUDGE_N[n])
        occ2=set(occ)|RESERVED; best2=None
        X3,Z3=ll2ft(lo3,la3); full=world_cells(t,X3,Z3,hh); core=world_cells(t,X3,Z3,hh,0)[::3]
        for r in range(0,6000//R,5):
            for ex in range(-r,r+1,5):
                for ez in range(-r,r+1,5):
                    if max(abs(ex),abs(ez))!=r or ez<0: continue
                    if not occ2.isdisjoint(_key(full+[ex,ez]).tolist()): continue
                    if _landfrac(core+[ex,ez])<0.98: continue
                    best2=(ex,ez); break
                if best2: break
            if best2: break
        if best2:
            lo2,la2=ft2ll(X3+best2[0]*R,Z3+best2[1]*R)
            print('  nudged north %d ft (+%d,%d)'%(NUDGE_N[n],best2[0]*R,best2[1]*R))
    print('airfield %-22s land %.2f -> %.2f  moved %d ft turn %d'%(n,_landfrac(world_cells(t,X,Z,h,0)),lf,math.hypot(dx,dz)*R,(hh-h)%360))
    return (t,float(lo2),float(la2),hh%360,n)
def declutter(AIRFIELDS,BUILD,SHIPS,report=None,AAA=()):
    occ=set(); out={'A':[],'B':[],'S':[],'G':[]}; log=[]
    def put(kind,rec,maxd,fixed=False,need=None):
        t,lo,la,h,n=rec; X,Z=ll2ft(lo,la)
        base=world_cells(t,X,Z,h); core=world_cells(t,X,Z,h,0)
        size=max(_FP[t]['w'],_FP[t]['h'])          # cells
        md=max(maxd//R,int(0.6*size)); st=max(1,size//25)
        offs=[(0,0)] if fixed else [(0,0)]+sorted(((dx,dz) for dx in range(-md,md+1,st) for dz in range(-md,md+1,st)
                                                   if 0<dx*dx+dz*dz<=md*md), key=lambda o:o[0]**2+o[1]**2)
        for dx,dz in offs:
            k=_key(base+[dx,dz])
            if not fixed and not occ.isdisjoint(k.tolist()): continue
            if need=='water' and (dx or dz) and _landfrac(core+[dx,dz])>0.10: continue
            if need=='land' and (dx or dz):
                lo2,la2=ft2ll(X+dx*R,Z+dz*R)
                if not is_land(lc(lo2,la2)): continue
            occ.update(_key(core+[dx,dz]).tolist())
            lo2,la2=ft2ll(X+dx*R,Z+dz*R); out[kind].append((t,float(lo2),float(la2),h,n))
            if dx or dz: log.append('moved %s %s %d ft'%(t,n or '',math.hypot(dx,dz)*R))
            return
        log.append('DROPPED %s %s'%(t,n or ''))
    global RESERVED
    RESERVED=set()
    for t,lo,la,h,n in list(BUILD)+list(SHIPS)+list(AAA):
        X,Z=ll2ft(lo,la); RESERVED.update(_key(world_cells(t,X,Z,h,3)).tolist())
    for r in AIRFIELDS: put('A',fit_airfield(r,occ),0,fixed=True)
    docks=[r for r in BUILD if r[0].upper().startswith(('DOCK','PIER','CRANE'))]
    rest=[r for r in BUILD if r not in docks]
    for r in docks: put('B',r,300)
    for r in AAA: put('G',r,900,need='land')
    pri={'IOWA.NT':0,'NORL.NT':1,'STLOU.NT':1,'FLETCH.NT':2,'BALAO.NT':3,'CIM.NT':4,'CARGO2.NT':4,'CARGO.NT':5}
    for r in sorted(SHIPS,key=lambda r:pri.get(r[0],6)): put('S',r,1500,need='water')   # battleships first
    for r in rest: put('B',r,900,need='land')
    # a group name lost with a dropped object goes to the next survivor of the same type nearby
    if report: open(report,'w').write('\n'.join(log)+'\n')
    return out['A'],out['B'],out['S'],out['G'],log

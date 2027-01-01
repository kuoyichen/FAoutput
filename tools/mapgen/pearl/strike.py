# Kido Butai (Kuoyi 2026-12-17): three Japanese carriers at sea north of Oahu, sailing toward Pearl Harbor,
# each with a full deck of one aircraft type in one wing, launching at mission start, attacking, flying home.
# Historically the fleet launched ~200 NM north of Oahu (26N 158W lies past the map's north edge, 25.3N),
# so the carriers sit at 24.9N, ~200 NM out. Formats follow the mission skill (deck start, carrier landing
# w_goal 34 at the carrier's initial X/Z, dive bombing, anti-ship tuple). Exec'd by mm.py (needs A, ft, obj).
JAPAN=8|0x80                       # nationality3: Japan, enemy side
# v12 (Kuoyi 2026-12-17 23:37): KAGA.NT is the modern JS Kaga -> WWII Soryu; fleet moved to ~14 NM SOUTH of
# Pearl Harbor (about 5 minutes' flight, not historical, so testing needs no long wait), two Yukikaze escorts.
CARRIERS=[('AKAG.NT','Akagi',  -158.000,21.10,'ZERO21.PT','fighter'),
          ('SORY.NT','Soryu',  -157.960,21.10,'B5N.PT','torpedo'),
          ('SHOK.NT','Shokaku',-157.920,21.10,'D3A.PT','dive')]
ESCORTS=[('YUKI.NT','Yukikaze',-158.025,21.125),('YUKI.NT','Isokaze',-157.895,21.125)]
CV_HDG=0; CV_SPEED=40              # 24 kt toward Oahu
CV_GOAL_LAT=21.21                  # last waypoint ~6 NM off the south shore
PLANES_ON_MAP=False               # v14 (Kuoyi): no planes in the map; missions add them
NPLANES=9                          # wing members 0..8 (stock missions use up to 10)
SPOTS=[(x,z) for z in (-1100,-960,-820,-680,-540) for x in (-80,80)][:NPLANES]   # aft deck, 2 abreast
FT_NM=6076.12
def rot(cx,cz,h,x,z):
    a=math.radians(h); return cx+x*math.cos(a)+z*math.sin(a), cz-x*math.sin(a)+z*math.cos(a)
def wp_group(al,pts):
    # pts: list of dicts (visible points); START at the object's own position
    n=len(pts)+2; A('waypoint2 %d'%n)
    def W(i,fl,goal,pos2,sp,wng,react='$0 $0 $0',sd=0,tgt='$0',name=''):
        A('\tw_index %d'%i); A('\tw_flags $%x'%fl); A('\tw_goal %d'%goal); A('\tw_next 0'); A('\tw_pos2 '+pos2)
        A('\tw_speed %d'%sp); A('\tw_wng '+wng); A('\tw_react '+react); A('\tw_searchDist %d'%sd)
        A('\tw_preferredTargetId2 '+tgt); A('\tw_name \x01%s\x01'%name); A('')
    W(0,1,0,'0   0   %d %d %d'%pts[0]['start'],0,'0 0 0 0')
    for i,p in enumerate(pts):
        W(i+1,p.get('flags',0),p.get('goal',1),p['pos2'],p['speed'],p.get('wng','1 0 2048 0'),
          p.get('react','$0 $8000 $0'),p.get('sd',0),p.get('tgt','$0'),p.get('name',''))
    W(n-1,2,0,'0   0   0 0 0',0,'0 0 0 0')
    A('\tw_for %d'%al); A('\t.')
def P(lon,lat,alt,speed,**k):
    X,Z=ft(lon,lat); d=dict(pos2='0   0   %d %d %d'%(X,alt,Z),speed=speed); d.update(k); return d
def tgt16(al): return '$%x'%(al&0xffff)
def toward(lon,lat,brg,dist_ft):
    X,Z=ll2ft(lon,lat); X+=dist_ft*math.sin(math.radians(brg)); Z+=dist_ft*math.cos(math.radians(brg)); return ft2ll(X,Z)
def strike(NAMEALIAS):
    for nt,name,lon,lat in ESCORTS:
        al=obj(nt,lon,lat,CV_HDG,'$3',name,unit=True,alt=0,fight=True,nat=JAPAN)
        gx,gz=ft(lon,CV_GOAL_LAT+(lat-CARRIERS[0][3]))
        cx,cz=ft(lon,lat)
        wp_group(al,[dict(start=(cx,0,cz),flags=4,goal=1,pos2='1   0   %d 0 %d'%(gx,gz),speed=CV_SPEED,wng='1 0 256 0',react='$c000 $0 $0',sd=25)])
    for nt,name,lon,lat,pt,role in CARRIERS:
        cx,cz=ft(lon,lat)
        al=obj(nt,lon,lat,CV_HDG,'$3',name,unit=True,alt=0,fight=True,nat=JAPAN)
        gx,gz=ft(lon,CV_GOAL_LAT)
        wp_group(al,[dict(start=(cx,0,cz),flags=4,goal=1,pos2='1   0   %d 0 %d'%(gx,gz),speed=CV_SPEED,wng='1 0 256 0',react='$c000 $0 $0',sd=25)])
        land=dict(goal=34,pos2='1   0   %d 0 %d'%(cx,cz),speed=0,name='Recover')
        rv=ft(*toward(lon,lat,0,3*FT_NM))
        sp={'fighter':300,'torpedo':255,'dive':270}[role]
        common=[P(*ft2ll(*rv),{'fighter':5000,'dive':9000,'torpedo':1500}[role],sp,name='Rendezvous')]
        if role=='fighter':
            mid=[P(-157.950,21.365,5000,sp,react='$ffff $0 $0',sd=10,name='Pearl Harbor'),
                 P(-157.945,21.335,3000,sp,react='$ffff $0 $0',sd=10,name='Hickam')]
        elif role=='dive':
            T=[r for r in BUILD if r[4]=='Hickam Hangar Line'][0]; ta=NAMEALIAS['Hickam Hangar Line']
            Ay=12000; S=toward(T[1],T[2],0,0.3681*Ay); Apt=toward(T[1],T[2],0,0.10665*Ay)
            mid=[P(*S,Ay,sp,wng='3 0 512 0',name='Dive setup'),
                 P(*Apt,Ay,sp,goal=4,react='$ffff $0 $0',sd=0,tgt=tgt16(ta),name='Dive')]
        else:
            T=[r for r in SHIPS if r[4]=='West Virginia'][0]; ta=NAMEALIAS['West Virginia']
            C=toward(T[1],T[2],135,5*FT_NM); D=toward(T[1],T[2],135,4000)
            mid=[P(*C,1500,sp,name='Torpedo run in'),
                 P(*D,150,sp,goal=4,react='$2000 $8000 $0',sd=0,tgt=tgt16(ta),name='Torpedo drop'),
                 P(*toward(T[1],T[2],225,2*FT_NM),2000,sp,name='Egress')]
        route=common+mid+[land]
        if not PLANES_ON_MAP: continue
        assert len(route)<=8
        for m,(x,z) in enumerate(SPOTS):
            px,pz=rot(cx,cz,CV_HDG,x,z); plo,pla=ft2ll(px,pz)
            pal=obj(pt,plo,pla,CV_HDG,'$4017',('%s %d'%(name,m+1)),unit=True,alt=0,
                    fight=True,nat=JAPAN,react=('$c000 $0 $0' if role=='fighter' else '$0 $c000 $0'),
                    extra=['\twing %d %d'%(10+CARRIERS.index((nt,name,lon,lat,pt,role)),m),'\twng 1 0 2048 0'])
            route[0]['start']=(int(round(px)),0,int(round(pz)))
            wp_group(pal,route)

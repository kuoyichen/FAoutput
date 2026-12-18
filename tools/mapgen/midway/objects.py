# Midway, 4 June 1942: objects of the MDW map (lon, lat; compass headings).
# Sources: Heinl, "Marines at Midway" (USMC Historical Section 1948, ch. 3 "Midway girds for battle"); Wikipedia
# "World War II Facilities at Midway" (NHL: Sand Island batteries clockwise from the NW corner); Britannica
# "Battle of Midway" map (Kuoyi's picture: roads, seaplane hangar, Eastern Island runways, power plant); Sentinel-2
# image 2024-03-07 (Eastern Island's 1942 runway triangle is still visible); Wikipedia "Midway order of battle" and
# "List of shipwrecks in the Pacific Ocean" (sinking positions); Enterprise action report (enemy positions, 4 June).
import math
FT_LAT = 110860.0/0.3048; FT_LON = 111320.0*math.cos(math.radians(29.3))/0.3048
def at(lon, lat, ox, oz, h):                  # offset ox (right) / oz (forward) ft, rotated by heading h
    r = math.radians(h)
    X = ox*math.cos(r) + oz*math.sin(r); Z = -ox*math.sin(r) + oz*math.cos(r)
    return lon + X/FT_LON, lat + Z/FT_LAT
def bearing(a, b):
    return math.degrees(math.atan2((b[0]-a[0])*FT_LON, (b[1]-a[1])*FT_LAT)) % 360
def length(a, b): return math.hypot((b[0]-a[0])*FT_LON, (b[1]-a[1])*FT_LAT)
# ---------------------------------------------------------------- Eastern Island airfield: the 1942 runway triangle
# Three runways (traced on the Sentinel-2 image / Britannica map). v3 (Rabaul lesson 2026-12-18: every DTSTRP piece is
# one FA airfield, too many = "Not enough memory"; rule = ONE airfield object per field): the triangle is painted into
# the ground tiles (terrain.py) and ONE DTSTRP stands at the middle of the main runway, on its heading. To be replaced
# by the runway-only small airfield (Kuoyi: DTSTRP only takes helicopters / VTOL).
RUNWAYS = [('Eastern Island Airfield', (-177.3405, 28.2067), (-177.3245, 28.2108)),   # 072 deg, ~5,300 ft
           ('Eastern Island Runway 2', (-177.3350, 28.2070), (-177.3268, 28.2146)),   # 044 deg, ~3,800 ft
           ('Eastern Island Runway 3', (-177.3322, 28.2128), (-177.3250, 28.2068))]   # 135 deg, ~2,600 ft
AIRFIELDS = []                                # (OT, lon, lat, heading, name)
nm, a, b = RUNWAYS[0]
AIRFIELDS.append(('STRIP4M.OT', (a[0]+b[0])/2, (a[1]+b[1])/2, bearing(a, b), nm))
BUILD = []
def grid(ot, lon, lat, h, nx, nz, sx, sz, oh=None, name=None):
    for i in range(nx):
        for j in range(nz):
            lo, la = at(lon, lat, (i-(nx-1)/2)*sx, (j-(nz-1)/2)*sz, h)
            BUILD.append((ot, lo, la, h if oh is None else oh, name if (i == 0 and j == 0) else None))
def one(ot, lon, lat, h=0, name=None): BUILD.append((ot, lon, lat, h, name))
# Sand Island: Naval Air Station seaplane base (hangar + ramps on the harbor), Cable Station, Pan Am hotel, radio
# station, Marine barracks / CP, power house, avgas tanks (hit on 4 June)
one('HANGR.OT', -177.3702, 28.2120, 90, 'Seaplane Hangar'); one('HANGR.OT', -177.3720, 28.2104, 90)
grid('DOCK1.OT', -177.3668, 28.2110, 90, 1, 2, 0, 540, 0, 'Seaplane Ramps')
one('BLDG1.OT', -177.3800, 28.2166, 70, 'Cable Station'); one('BLDG2.OT', -177.3818, 28.2160, 70)
one('BLDG2.OT', -177.3765, 28.2164, 70, 'Pan Am Hotel')
one('COMM.OT', -177.3845, 28.2068, 0, 'Radio Station'); grid('TOWER.OT', -177.3850, 28.2078, 60, 2, 1, 400, 0, 0)
grid('BARKSA.OT', -177.3790, 28.2122, 60, 2, 1, 520, 0, 60, 'Marine Barracks'); one('CMHQ1.OT', -177.3815, 28.2096, 60, 'Sand Island Command Post')
one('BLDG3.OT', -177.3748, 28.2138, 60, 'Sand Island Power House'); grid('STORE.OT', -177.3728, 28.2142, 60, 3, 1, 220, 0, 60)
grid('FUEL.OT', -177.3890, 28.2042, 60, 3, 2, 340, 340, 0, 'Sand Island Fuel Tanks')
# Eastern Island: power plant (hit on 4 June), CP, aviation fuel, tower, tents
one('BLDG3.OT', -177.3369, 28.2082, 70, 'Eastern Island Power Plant'); one('CMHQ1.OT', -177.3386, 28.2077, 70, 'Eastern Island Command Post')
grid('FUEL.OT', -177.3292, 28.2082, 0, 3, 1, 340, 0, 0, 'Aviation Fuel'); one('CTWR1.OT', -177.3335, 28.2100, 0, 'Eastern Island Tower')
grid('TENT1.OT', -177.3420, 28.2080, 70, 4, 1, 150, 0); grid('STORE.OT', -177.3310, 28.2120, 45, 2, 1, 220, 0, 45)
# ---------------------------------------------------------------- guns (6th Defense Battalion + 3d Def Bn AA group)
# Stand-ins: 3-inch AA / naval 3-inch -> KS12 (85 mm AA), 5-inch and 7-inch coast guns -> KS19 (100 mm),
# 37 mm -> M1939 (37 mm), 20 mm / .50 AA -> ZPU.
GUNS = []
def battery(nt, lon, lat, n, name, h=0, sp=160):
    for k in range(n):
        lo, la = at(lon, lat, (k-(n-1)/2)*sp, 0, h)
        GUNS.append((nt, lo, la, h, name if k == 0 else None))
# Sand Island, clockwise from the NW corner (NHL list)
battery('KS19.NT', -177.3905, 28.2158, 2, 'Battery C 5-inch', 315)
battery('KS12.NT', -177.3832, 28.2178, 2, 'Naval 3-inch Battery', 345)
battery('KS12.NT', -177.3760, 28.2183, 4, 'Battery F 3-inch AA', 345)
battery('KS19.NT', -177.3685, 28.2180, 2, 'Battery A 5-inch (north)', 20)
battery('KS12.NT', -177.3628, 28.2104, 4, 'Battery D 3-inch AA', 90)
battery('KS19.NT', -177.3838, 28.2025, 2, '7-inch Battery (Sand)', 160)
battery('KS19.NT', -177.3765, 28.2048, 2, 'Battery A 5-inch (south)', 160)
battery('KS12.NT', -177.3925, 28.1990, 4, '3d Def Bn Battery D 3-inch AA', 225)
# Eastern Island: 7-inch and naval 3-inch side by side on the south shore near the western tip; 3-inch AA; 5-inch
battery('KS19.NT', -177.3442, 28.2060, 2, '7-inch Battery (Eastern)', 180)
battery('KS12.NT', -177.3422, 28.2062, 2, 'Naval 3-inch (Eastern)', 180)
battery('KS12.NT', -177.3375, 28.2122, 4, '3-inch AA Battery (north)', 330)
battery('KS12.NT', -177.3305, 28.2068, 4, '3-inch AA Battery (south)', 150)
battery('KS19.NT', -177.3248, 28.2086, 2, '5-inch Battery (Eastern)', 90)
# 37 mm: four on each island, high on the dune line; 20 mm / MG AA spread around both islands
for lo, la in [(-177.3950, 28.2000), (-177.3870, 28.2170), (-177.3700, 28.2160), (-177.3640, 28.2085)]: battery('M1939.NT', lo, la, 1, None)
for lo, la in [(-177.3460, 28.2068), (-177.3340, 28.2140), (-177.3270, 28.2140), (-177.3330, 28.2062)]: battery('M1939.NT', lo, la, 1, None)
GUNS[[i for i, g in enumerate(GUNS) if g[0] == 'M1939.NT'][0]] = GUNS[[i for i, g in enumerate(GUNS) if g[0] == 'M1939.NT'][0]][:4]+('37 mm AA',)
for lo, la in [(-177.3920, 28.2080), (-177.3800, 28.2185), (-177.3725, 28.2080), (-177.3880, 28.2000), (-177.3680, 28.2125), (-177.3970, 28.1965),
               (-177.3395, 28.2090), (-177.3360, 28.2060), (-177.3300, 28.2110), (-177.3262, 28.2105), (-177.3420, 28.2075), (-177.3280, 28.2160)]:
    battery('ZPU.NT', lo, la, 1, None)
GUNS[[i for i, g in enumerate(GUNS) if g[0] == 'ZPU.NT'][0]] = GUNS[[i for i, g in enumerate(GUNS) if g[0] == 'ZPU.NT'][0]][:4]+('20 mm AA',)
# Kuoyi 2026-12-18 (MIDWAY2 test: ground fire too strong): keep 1/4 of the guns = the lead gun of each of the 13 named
# batteries + one 37 mm (14 of 56); only TWO heavy AA guns fire (mm.py ACTIVE_GUNS), the rest are not manned (react 0).
GUNS = [g for g in GUNS if g[4] and g[4] != '20 mm AA']
ACTIVE_GUNS = ('Battery D 3-inch AA', '3-inch AA Battery (south)')   # Sand Island NE / Eastern Island by the runway
# ---------------------------------------------------------------- the fleets
JAPAN = 8 | 0x80
SHIPS = []          # (NT, lon, lat, heading, name, nationality)
def screen(lon, lat, h, members, nat):
    # members: (NT, name, right_ft, forward_ft) relative to (lon, lat) and heading h
    for nt, nm, ox, oz in members:
        lo, la = at(lon, lat, ox, oz, h); SHIPS.append((nt, lo, la, h, nm, nat))
JH = 70             # Nagumo turned ENE (about 070) at 09:17 to close the US carriers
# Kido Butai: carriers at their documented positions of 4/5 June (Kaga and Soryu where they sank 4 June evening,
# Akagi where she was scuttled at dawn 5 June, Hiryu where Enterprise's scouts found her at 16:45 4 June).
# Stand-ins: Kaga (no WWII Kaga model; KAGA.NT is the modern JS Kaga) -> SHOK.NT Shokaku; Haruna/Kirishima (Kongo class)
# -> NAGATO.NT; Tone/Chikuma -> TAKAO.NT; Kagero/Yugumo-class destroyers -> YUKI.NT (Yukikaze is a Kagero).
screen(-179.2833, 30.3833, JH, [('SHOK.NT', 'Kaga', 0, 0), ('YUKI.NT', 'Hagikaze', -4500, 2500), ('YUKI.NT', 'Maikaze', 4500, 2500)], JAPAN)
screen(-179.2167, 30.6333, JH, [('SORY.NT', 'Soryu', 0, 0), ('YUKI.NT', 'Isokaze', -4500, 2500), ('YUKI.NT', 'Hamakaze', 4500, 2500)], JAPAN)
screen(-178.6667, 30.5000, JH, [('AKAG.NT', 'Akagi', 0, 0), ('YUKI.NT', 'Arashi', -4500, 2500), ('YUKI.NT', 'Nowaki', 4500, 2500)], JAPAN)
screen(-179.0833, 31.2500, JH, [('HIRY.NT', 'Hiryu', 0, 0), ('YUKI.NT', 'Makigumo', -4500, 2500), ('YUKI.NT', 'Kazagumo', 4500, 2500)], JAPAN)
screen(-179.0500, 30.5000, JH, [('NAGARA.NT', 'Nagara', 0, 0), ('NAGATO.NT', 'Kirishima', -9000, -6000), ('NAGATO.NT', 'Haruna', 9000, -6000),
                                ('TAKAO.NT', 'Tone', -12000, 9000), ('TAKAO.NT', 'Chikuma', 12000, 9000),
                                ('YUKI.NT', 'Tanikaze', -18000, 0), ('YUKI.NT', 'Urakaze', 18000, 0),
                                ('YUKI.NT', 'Yugumo', -6000, 16000), ('YUKI.NT', 'Akigumo', 6000, 16000)], JAPAN)
# US carriers: Yorktown where she sank (TF17), TF16 near the 4 June 06:30 rendezvous 31-30N 176-30W.
# Stand-ins: Enterprise and Hornet -> YORK.NT (their Yorktown-class sister; ENTE.NT wears the 1944 dazzle),
# Northampton/Pensacola-class and New Orleans-class cruisers -> NORL.NT, Atlanta -> STLOU.NT, destroyers -> FLETCH.NT.
UH = 90
screen(-176.5667, 30.6000, UH, [('YORK.NT', 'Yorktown', 0, 0), ('FLETCH.NT', 'Hammann', 3000, 0),
                                ('NORL.NT', 'Astoria', -7000, 6000), ('NORL.NT', 'Portland', 7000, -6000),
                                ('FLETCH.NT', 'Anderson', 0, 12000), ('FLETCH.NT', 'Hughes', -12000, -3000), ('FLETCH.NT', 'Morris', 12000, 4000),
                                ('FLETCH.NT', 'Russell', 0, -12000), ('FLETCH.NT', 'Gwin', -9000, 9000)], 0)
screen(-176.5000, 31.3000, UH, [('YORK.NT', 'Enterprise', 0, 0), ('NORL.NT', 'Northampton', -7000, 6000), ('NORL.NT', 'Vincennes', 7000, -6000),
                                ('NORL.NT', 'Pensacola', 7000, 7000), ('FLETCH.NT', 'Balch', 0, 12000), ('FLETCH.NT', 'Benham', -12000, -3000),
                                ('FLETCH.NT', 'Aylwin', 12000, 0), ('FLETCH.NT', 'Monaghan', 0, -12000)], 0)
screen(-176.3500, 31.2000, UH, [('YORK.NT', 'Hornet', 0, 0), ('NORL.NT', 'Minneapolis', -7000, 6000), ('NORL.NT', 'New Orleans', 7000, -6000),
                                ('STLOU.NT', 'Atlanta', -7000, -7000), ('FLETCH.NT', 'Phelps', 0, 12000), ('FLETCH.NT', 'Worden', -12000, 0),
                                ('FLETCH.NT', 'Ellet', 12000, 0), ('FLETCH.NT', 'Maury', 0, -12000), ('FLETCH.NT', 'Conyngham', 9000, 9000)], 0)
# USS Nautilus (SS-168, stand-in BALAO.NT) attacked the Kido Butai that morning (battleship Kirishima, then Kaga)
SHIPS.append(('BALAO.NT', -179.1500, 30.4300, 300, 'Nautilus', 0))
LABELS = [('Midway Atoll', -177.3700, 28.2600), ('Sand Island', -177.3800, 28.2000), ('Eastern Island', -177.3330, 28.2030),
          ('Kure Atoll', -178.3300, 28.4500), ('Pearl and Hermes Atoll', -175.8400, 27.9900),
          ('Kido Butai', -179.0000, 30.8000), ('Task Force 16', -176.4300, 31.4200), ('Task Force 17', -176.5700, 30.7200)]

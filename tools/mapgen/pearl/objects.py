# Pearl Harbor 7 Dec 1941 map objects. Harbor positions in harbor_wc.png pixels (24000 px/deg, origin -157.995, 21.395)
import math
def hp(x, y): return (-157.995 + x/24000.0, 21.395 - y/24000.0)
SHIPS = []   # (NT, lon, lat, heading, name)
def row(nt_names, x, y, hdg, beam=(7, 7)):
    for i, (nt, nm) in enumerate(nt_names):
        lon, lat = hp(x + beam[0]*i, y + beam[1]*i); SHIPS.append((nt, lon, lat, hdg, nm))
BBH = 225                         # Battleship Row bows to the SW
# Arizona = USS Arizona Memorial 21.3647 N 157.9500 W; quays every ~250 m to the SW (heading 225); outboard = +SE
ax, ay = (157.995-157.9500)*24000, (21.395-21.3647)*24000
def along(d_m, out_m=0):
    s = d_m/4.63; o = out_m/4.63
    return ax - 18 - s*0.7071 + o*0.7071, ay - 18 + s*0.7071 + o*0.7071
for nt, nm, d, o in [('IOWA.NT','Nevada',-260,0), ('IOWA.NT','Arizona',0,0), ('CARGO2.NT','Vestal',0,38),
                     ('IOWA.NT','Tennessee',260,0), ('IOWA.NT','West Virginia',260,38),
                     ('IOWA.NT','Maryland',520,0), ('IOWA.NT','Oklahoma',520,38),
                     ('CIM.NT','Neosho',780,0), ('IOWA.NT','California',1100,0)]:
    x, y = along(d, o); lon, lat = hp(x, y); SHIPS.append((nt, lon, lat, BBH, nm))
# Ford Island NW side (F-10..F-13), heading 45 along the shore
for nt, nm, x, y in [('CARGO2.NT','Tangier',686,655), ('IOWA.NT','Utah',735,620), ('STLOU.NT','Raleigh',785,588), ('STLOU.NT','Detroit',835,555)]:
    lon, lat = hp(x, y); SHIPS.append((nt, lon, lat, 225, nm))
# Navy Yard
for nt, nm, x, y, h in [('STLOU.NT','Helena',900,975,270), ('CARGO2.NT','Oglala',900,965,270),
                        ('IOWA.NT','Pennsylvania',955,1090,200), ('FLETCH.NT','Cassin',948,1112,200), ('FLETCH.NT','Downes',963,1112,200),
                        ('FLETCH.NT','Shaw',735,1010,200),
                        ('NORL.NT','New Orleans',1105,1045,200), ('NORL.NT','San Francisco',1135,1052,200),
                        ('STLOU.NT','Honolulu',1170,1035,200), ('STLOU.NT','St. Louis',1185,1027,200),
                        ('FLETCH.NT','Bagley',1220,1050,250), ('CARGO2.NT','Rigel',1075,1040,200),
                        ('CIM.NT','Ramapo',1000,975,200), ('CARGO2.NT','Argonne',940,960,200)]:
    lon, lat = hp(x, y); SHIPS.append((nt, lon, lat, h, nm))
# Submarine base / Southeast Loch
for nt, nm, x, y, h in [('BALAO.NT','Narwhal',1262,885,200), ('BALAO.NT','Dolphin',1272,893,200), ('BALAO.NT','Tautog',1252,905,200),
                        ('CARGO2.NT','Pelias',1255,860,200)]:
    lon, lat = hp(x, y); SHIPS.append((nt, lon, lat, h, nm))
# East Loch nests
row([('CARGO2.NT','Dobbin'),('FLETCH.NT','Phelps'),('FLETCH.NT','MacDonough'),('FLETCH.NT','Worden'),('FLETCH.NT','Dewey'),('FLETCH.NT','Hull')], 975, 410, 315, (-7, -7))
row([('CARGO2.NT','Whitney'),('FLETCH.NT','Selfridge'),('FLETCH.NT','Case'),('FLETCH.NT','Tucker'),('FLETCH.NT','Reid'),('FLETCH.NT','Conyngham')], 1040, 350, 315, (-7, -7))
row([('FLETCH.NT','Monaghan'),('FLETCH.NT','Farragut'),('FLETCH.NT','Dale'),('FLETCH.NT','Aylwin')], 890, 280, 315, (-7, -7))
row([('FLETCH.NT','Henley'),('FLETCH.NT','Patterson'),('FLETCH.NT','Ralph Talbot')], 940, 330, 315, (-7, -7))
for nt, nm, x, y, h in [('FLETCH.NT','Blue',1170,360,330), ('STLOU.NT','Phoenix',1230,420,330), ('CARGO2.NT','Solace',1150,500,330),
                        ('FLETCH.NT','Allen',1200,545,330), ('FLETCH.NT','Chew',1210,553,330)]:
    lon, lat = hp(x, y); SHIPS.append((nt, lon, lat, h, nm))
# Middle Loch / off Pearl City
row([('FLETCH.NT','Ramsay'),('FLETCH.NT','Gamble'),('FLETCH.NT','Montgomery')], 300, 470, 300, (8, 0))
row([('FLETCH.NT','Trever'),('FLETCH.NT','Breese'),('FLETCH.NT','Zane'),('FLETCH.NT','Perry'),('FLETCH.NT','Wasmuth')], 360, 540, 300, (8, 0))
for nt, nm, x, y, h in [('CARGO2.NT','Medusa',470,610,300), ('CARGO2.NT','Curtiss',520,660,300),
                        ('FLETCH.NT','Helm',520,1350,0), ('FLETCH.NT','Ward',590,1700,180)]:
    lon, lat = hp(x, y); SHIPS.append((nt, lon, lat, h, nm))

# ---------------------------------------------------------------- shore facilities (lon, lat)
AIRFIELDS = [  # OT, lon, lat, heading, name
    ('STRIP4.OT',  -157.9605, 21.3640,  45, 'Ford Island NAS'),
    ('STRIP6A.OT', -157.9480, 21.3305,   0, 'Hickam Field'),
    ('STRIP5A.OT', -157.9220, 21.3270,   0, 'John Rodgers Airport'),
    ('STRIP4.OT',  -158.0390, 21.4810,   0, 'Wheeler Field'),
    ('STRIP2.OT',  -157.7680, 21.4500,  40, 'Kaneohe NAS'),
    ('DTSTRP.OT',  -158.0500, 21.3230,  60, 'Ewa MCAS'),
    ('DTSTRP.OT',  -157.7120, 21.3640,  30, 'Bellows Field'),
    ('DTSTRP.OT',  -158.1980, 21.5780,   0, 'Haleiwa Field'),
]

BUILD = []   # (OT, lon, lat, heading, name or None)
FT_LAT = 110574.0/0.3048; FT_LON = 111320.0*math.cos(math.radians(21.3649))/0.3048
def at(lon, lat, ox, oz, h):
    r = math.radians(h)
    X = ox*math.cos(r) + oz*math.sin(r); Z = -ox*math.sin(r) + oz*math.cos(r)
    return lon + X/FT_LON, lat + Z/FT_LAT
def grid(ot, lon, lat, h, nx, nz, sx, sz, oh=None, name=None):
    for i in range(nx):
        for j in range(nz):
            lo, la = at(lon, lat, (i-(nx-1)/2)*sx, (j-(nz-1)/2)*sz, h)
            BUILD.append((ot, lo, la, h if oh is None else oh, name if (i == 0 and j == 0) else None))
def one(ot, lon, lat, h=0, name=None): BUILD.append((ot, lon, lat, h, name))

# Ford Island NAS: patrol plane hangars at the south end, utility hangars NW side, tower, fuel
# Ford Island patrol plane hangars (HANGRB, two big dark roofs) removed: Kuoyi 2026-12-17
grid('HANGR.OT',  -157.9665, 21.3655, 45, 3, 1, 260, 0, 135, 'Utility Plane Hangars')
one('CTWR1.OT', -157.9600, 21.3605, 0, 'Ford Island Tower'); grid('FUEL.OT', -157.9555, 21.3660, 45, 2, 1, 330, 0)
grid('BARKSA.OT', -157.9585, 21.3615, 45, 2, 1, 520, 0, 45)
# Hickam Field: flight-line hangars, Hale Makai barracks, tower, fuel
grid('HANGRB.OT', -157.9480, 21.3365, 70, 5, 1, 520, 0, 160, 'Hickam Hangar Line')
grid('BARKSA.OT', -157.9530, 21.3405, 70, 3, 1, 520, 0, 70, 'Hale Makai Barracks')
one('CTWR1.OT', -157.9435, 21.3345, 0, 'Hickam Tower'); grid('FUEL.OT', -157.9585, 21.3355, 0, 3, 1, 340, 0)
grid('STORE.OT', -157.9405, 21.3385, 70, 4, 1, 200, 0)
# John Rodgers Airport
grid('HANGR.OT', -157.9195, 21.3335, 0, 3, 1, 300, 0, 180, 'John Rodgers Hangars'); one('CTWR2.OT', -157.9170, 21.3330)
# Wheeler Field + Schofield Barracks
grid('HANGR.OT', -158.0335, 21.4860, 60, 8, 1, 300, 0, 150, 'Wheeler Hangars'); one('CTWR1.OT', -158.0300, 21.4845)
grid('BARKSA.OT', -158.0285, 21.4885, 60, 3, 1, 520, 0, 60); grid('FUEL.OT', -158.0440, 21.4870, 0, 2, 1, 340, 0)
grid('BARKSA.OT', -158.0640, 21.4975, 0, 3, 2, 560, 1000, 90, 'Schofield Barracks'); grid('BARKSB.OT', -158.0640, 21.4935, 0, 3, 1, 560, 0, 90)
grid('STORE.OT', -158.0570, 21.4990, 0, 2, 3, 220, 220); one('FLAGR1.OT', -158.0605, 21.4955)
# Kaneohe NAS, Ewa MCAS, Bellows, Haleiwa
grid('HANGRB.OT', -157.7725, 21.4440, 40, 3, 1, 520, 0, 130, 'Kaneohe Hangars'); one('CTWR1.OT', -157.7700, 21.4460)
grid('FUEL.OT', -157.7655, 21.4415, 0, 2, 1, 340, 0)
grid('HANGR.OT', -158.0455, 21.3260, 60, 2, 1, 300, 0, 150, 'Ewa Hangars'); grid('TENT1.OT', -158.0430, 21.3290, 60, 4, 1, 150, 0)
one('HANGR.OT', -157.7095, 21.3660, 120, 'Bellows Hangar'); grid('TENT1.OT', -157.7085, 21.3680, 30, 3, 1, 150, 0)
one('HANGR.OT', -158.1960, 21.5795, 90, 'Haleiwa Hangar')
# Navy Yard: 1010 dock, piers, cranes, shops, storehouses
grid('DOCK1.OT', -157.9575, 21.3531, 90, 1, 8, 0, 540, 0, '1010 Dock')
grid('IND1.OT', -157.9510, 21.3480, 20, 3, 2, 450, 450, 20, 'Navy Yard Shops'); grid('IND2.OT', -157.9455, 21.3470, 20, 2, 2, 450, 450, 20)
grid('STORE.OT', -157.9560, 21.3470, 20, 3, 2, 220, 220, 20); grid('FACT1.OT', -157.9480, 21.3445, 20, 2, 1, 600, 0, 20)
for lo, la in [(-157.9545, 21.3500), (-157.9530, 21.3495), (-157.9505, 21.3520), (-157.9455, 21.3525), (-157.9420, 21.3520), (-157.9575, 21.3525)]:
    one('CRANE.OT', lo, la, 20)
grid('DOCK1.OT', -157.9480, 21.3537, 20, 1, 4, 0, 540, 0)
# Submarine Base + CINCPAC HQ
grid('DOCK1.OT', -157.9420, 21.3575, 20, 1, 4, 0, 540, 0, 'Submarine Base')
grid('STORE.OT', -157.9390, 21.3540, 20, 3, 2, 220, 220, 20); grid('BARKSA.OT', -157.9365, 21.3505, 20, 2, 1, 520, 0, 20)
one('CMHQ1.OT', -157.9380, 21.3485, 20, 'CINCPAC HQ'); one('CRANE.OT', -157.9415, 21.3555, 20)
# Oil tank farms (upper farm by Makalapa, lower farm by the sub base)
grid('FUEL.OT', -157.9335, 21.3560, 20, 5, 5, 360, 360, 0, 'Oil Storage')
grid('FUEL.OT', -157.9445, 21.3460, 20, 3, 2, 360, 360, 0)
# Naval Hospital, Fort Kamehameha, Pearl City, Aiea / Waipahu / Ewa sugar mills
grid('BLDG1.OT', -157.9660, 21.3440, 30, 3, 1, 300, 0, 30, 'Naval Hospital')
grid('BARKSA.OT', -157.9600, 21.3235, 70, 2, 1, 520, 0, 70, 'Fort Kamehameha'); grid('BUNKER.OT', -157.9580, 21.3215, 110, 4, 1, 400, 0, 200)
grid('TWNBKA.OT', -157.9720, 21.3850, 40, 1, 1, 0, 0, 40, 'Pearl City')
one('FACT1.OT', -157.9300, 21.3830, 0, 'Aiea Sugar Mill'); one('FACT1.OT', -158.0110, 21.3880, 0, 'Waipahu Sugar Mill'); one('FACT1.OT', -158.0060, 21.3450, 0, 'Ewa Sugar Mill')
# Honolulu: downtown blocks, harbor piers, Aloha Tower, Waikiki, Army posts
for k, (dx, dz) in enumerate([(i, j) for i in range(3) for j in range(2)]):
    one('CTYBK%s.OT' % 'BC'[k % 2],   # v14 (Kuoyi): low 1941 blocks only, no high-rises
         *at(-157.8600, 21.3110, (dx-1)*2000, (dz-0.5)*2100, 0), 0, 'Honolulu' if k == 0 else None)
one('CITY2.OT', -157.8250, 21.3050, 0)   # low-rise town spread (no towers)
grid('DOCK1.OT', -157.8700, 21.3105, 300, 1, 6, 0, 540, 30, 'Honolulu Harbor'); grid('CRANE.OT', -157.8720, 21.3120, 300, 1, 2, 0, 900, 30)
one('TOWER.OT', -157.8660, 21.3075, 0, 'Aloha Tower')
grid('TWNBKE.OT', -157.8290, 21.2775, 60, 1, 1, 0, 0, 60, 'Waikiki')   # v14: was 3 apartment towers
grid('BARKSA.OT', -157.8800, 21.3450, 0, 2, 1, 560, 0, 90, 'Fort Shafter'); grid('BARKSB.OT', -157.8340, 21.2810, 0, 2, 1, 560, 0, 0, 'Fort DeRussy')
grid('BUNKER.OT', -157.8060, 21.2620, 0, 3, 1, 600, 0, 180, 'Fort Ruger')
# Opana radar
one('COMM.OT', -158.0280, 21.6990, 0, 'Opana Radar')
# Other islands: airfields and towns
AIRFIELDS += [('DTSTRP.OT', -159.3400, 21.9800, 20, 'Lihue (Kauai)'), ('DTSTRP.OT', -156.4560, 20.8200, 20, 'Puunene (Maui)'),
              ('DTSTRP.OT', -157.0960, 21.1530, 50, 'Homestead (Molokai)'), ('STRIP1.OT', -155.0480, 19.7200, 80, 'Hilo (Hawaii)')]
grid('TWNBKD.OT', -159.3700, 21.9750, 0, 1, 1, 0, 0, 0, 'Lihue'); grid('TWNBKC.OT', -156.4750, 20.8880, 0, 1, 1, 0, 0, 0, 'Wailuku')
grid('TWNBKD.OT', -155.0880, 19.7240, 0, 1, 1, 0, 0, 0, 'Hilo'); grid('TWNBKE.OT', -156.6780, 20.8700, 0, 1, 1, 0, 0, 0, 'Lahaina')

LABELS = [('Pearl Harbor', -157.9500, 21.3900), ('Honolulu', -157.8580, 21.3150), ('Oahu', -158.0000, 21.5600),
          ('Kauai', -159.5300, 22.0700), ('Niihau', -160.1500, 21.9000), ('Molokai', -157.0200, 21.1800), ('Lanai', -156.9300, 20.8300),
          ('Maui', -156.3300, 20.8000), ('Kahoolawe', -156.6100, 20.5500), ('Hawaii', -155.5000, 19.9000), ('Kaena Point', -158.2800, 21.5750)]

# Ford Island AA (Kuoyi 2026-12-17: two heavy AA guns that fire, flak bursts): KS-12 85 mm stands in for the 3-inch/5-inch guns
AAA = [('KS12.NT', -157.9580, 21.3655, 45, 'Ford Island AA 1'), ('KS12.NT', -157.9630, 21.3612, 45, 'Ford Island AA 2')]
ACTIVE_SHIPS = set()   # v11: Kuoyi - Monaghan does not fire either; only the Ford Island AA guns are manned     # ready-duty destroyer: the only ship whose crew is at the guns
# overlap-free placement (declutter.py, cached in objects_dc.json; delete it to recompute)
import json as _json, os as _os
if _os.path.exists('objects_dc.json'):
    _d=_json.load(open('objects_dc.json'))
    if _d.get('src')==[list(r) for r in AIRFIELDS+BUILD+SHIPS+AAA]:
        AIRFIELDS=[tuple(r) for r in _d['A']]; BUILD=[tuple(r) for r in _d['B']]; SHIPS=[tuple(r) for r in _d['S']]; AAA=[tuple(r) for r in _d['G']]
    else: print('objects_dc.json is stale: run declutter_run.py')

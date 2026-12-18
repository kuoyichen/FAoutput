# RAB map, late July 1942 (after the Japanese took Lae/Salamaua on 8 March 1942; Tainan Kokutai Zeros at Lae Apr-Jul 1942
# crossing the Owen Stanley Range to raid the Port Moresby fields; Buna/Gona landing 21-22 July; RAAF 75/76 Sqn to Milne Bay
# late July). Positions (lon, lat), compass headings. No aircraft (they come from mission files).
# Sources: Wikipedia "Port Moresby Airfield Complex" (Jackson, Kila, Wards, Berry, Schwimmer, Durand, Rogers coordinates),
# "Lakunai Airfield", "Vunakanau Airfield", "Gurney Airport", "Lae Airfield", "Invasion of Salamaua-Lae"; Pacific Wrecks
# airfield pages (Lae 6-43-54S 146-59-47E E-W runway 1,350 yd, hangars at the SE end; Salamaua strip south of town by the
# Francisco River NE-SW; Gasmata 6-17S 150-19-52E 3,200 ft; Wau 7-20-44S 146-43-07E ENE-WSW uphill 3,600 ft elevation;
# Bulolo 7-13-16S 146-39-05E); AWM Journal 34 (Shindo, Japanese air operations over New Guinea); AWM Wartime 93
# (RAAF at Milne Bay); Kuoyi's "Rabaul and its airfields, Nov 1943" map (Lakunai between Simpson and Matupi Harbors,
# Vunakanau on the plateau). Runway headings that no source gives are estimates from the terrain / modern runways.
import math
import os as _os
_SC = 320.0/int(_os.environ.get('RAB_NC', '320'))   # squeezed map: offsets stay true feet in game
FT_LAT = 110574.0/0.3048*_SC; FT_LON = 111320.0*math.cos(math.radians(-7.0))/0.3048*_SC
def at(lon, lat, ox, oz, h):                  # offset ox (right) / oz (forward) ft, rotated by heading h
    r = math.radians(h)
    X = ox*math.cos(r) + oz*math.sin(r); Z = -ox*math.sin(r) + oz*math.cos(r)
    return lon + X/FT_LON, lat + Z/FT_LAT
JP = 136                       # nationality3 of Japan (enemy side, sides4 index 8 = $80)
AL = 0                         # Allied (US / Australia)
# ---------------------------------------------------------------- airfields: chains of 1,200 ft DTSTRP pieces
# (name, lon, lat, heading, length ft, nationality, pad elevation hint)
FIELDS = [
    ('Lakunai Airfield',        152.1840, -4.2130, 170, 4700, JP),
    ('Vunakanau Airfield',      152.1328, -4.3269, 120, 5000, JP),
    ('Lae Airfield',            146.9940, -6.7320, 145, 4000, JP),
    ('Salamaua Airfield',       147.0444, -7.0631,  23, 3000, JP),
    ('Gasmata Airfield',        150.3300, -6.2680,  75, 3200, JP),
    ('Jackson (7-Mile) Drome',  147.2200, -9.4433, 140, 5400, AL),
    ('Kila (3-Mile) Drome',     147.1920, -9.4903, 160, 5000, AL),
    ('Wards (5-Mile) Drome',    147.1819, -9.4303, 140, 6000, AL),
    ('Berry (12-Mile) Drome',   147.2452, -9.3888, 130, 4500, AL),
    ('Schwimmer (14-Mile) Drome', 147.2325, -9.3738, 130, 5000, AL),
    ('Durand (17-Mile) Drome',  147.1733, -9.3826, 140, 5000, AL),
    ('Rogers (30-Mile) Drome',  146.8945, -9.0437, 140, 4500, AL),
    ('Milne Bay No.1 Strip',    150.3336, -10.3114, 90, 5000, AL),
    ('Wau Airfield',            146.7186, -7.3456,  70, 3000, AL),
    ('Bulolo Airfield',         146.6514, -7.2211, 150, 3600, AL),
    ('Kokoda Airfield',         147.7310, -8.8810,  90, 2400, AL),
]
AIRFIELDS = []                 # (OT, lon, lat, heading, name, nat)
# v7 (Kuoyi 2026-12-18): every field = STRIP4M.OT (RNWY4M.SH, runway only, fixed-wing; DTSTRP is helicopter/VTOL only).
# ONE airfield object per field: every DTSTRP counts as an airbase and 56 of them (true-length chains, RAB_1..4) made FA stop at
# mission start with "Not enough memory." (an object failing to start); 16 work (RAB_T3, Kuoyi 2026-12-18).
for nm, lo, la, h, L, nat in FIELDS:
    n = 1
    for k in range(n):
        f = (k+0.5)/n - 0.5
        p = at(lo, la, 0, f*L, h)
        AIRFIELDS.append(('STRIP4M.OT', p[0], p[1], h, nm if k == 0 else None, nat))
FIELD = {nm: (lo, la, h, L, nat) for nm, lo, la, h, L, nat in FIELDS}
BUILD = []                     # (OT, lon, lat, heading, name, nat)
def near(field, ot, ox, oz, name=None, hh=None):
    lo, la, h, L, nat = FIELD[field]; p = at(lo, la, ox, oz, h)
    BUILD.append((ot, p[0], p[1], h if hh is None else hh, name, nat))
def one(ot, lon, lat, h, name, nat): BUILD.append((ot, lon, lat, h, name, nat))
# Rabaul (Japanese 8th Area / 4th Fleet base since 23 Jan 1942)
one('TWNBKE.OT', 152.1650, -4.1990, 0, 'Rabaul', JP)
for k, (lo, la) in enumerate([(152.1700, -4.2050), (152.1740, -4.2075), (152.1660, -4.2060)]):
    one('DOCK1.OT', lo, la, 90, 'Rabaul Main Wharf' if k == 0 else None, JP)
one('BLDG2.OT', 152.1720, -4.2030, 0, 'Rabaul Warehouses', JP); one('BLDG2.OT', 152.1760, -4.2045, 0, None, JP)
for k in range(3): one('FUEL.OT', 152.1800+0.0012*k, -4.2010, 0, 'Rabaul Fuel Dump' if k == 0 else None, JP)
one('CMHQ1.OT', 152.1600, -4.1950, 0, '8th Fleet HQ', JP)
near('Lakunai Airfield', 'HANGR.OT', 900, 0, 'Lakunai Hangar'); near('Lakunai Airfield', 'FUEL.OT', 800, -1500)
near('Lakunai Airfield', 'TENT1.OT', -700, 800); near('Lakunai Airfield', 'TENT1.OT', -700, 1000)
near('Vunakanau Airfield', 'HANGR.OT', 1000, 600, 'Vunakanau Hangars'); near('Vunakanau Airfield', 'HANGR.OT', 1000, -600)
near('Vunakanau Airfield', 'FUEL.OT', -900, 1600); near('Vunakanau Airfield', 'FUEL.OT', -900, 1950)
near('Vunakanau Airfield', 'BARKSA.OT', 1400, 1800, 'Vunakanau Barracks')
# Lae: pre-war Guinea Airways hangars and workshops at the SE end by the Huon Gulf (runway NW-SE, still open ground in
# the modern city on WorldCover)
near('Lae Airfield', 'HANGR.OT', -700, 1500, 'Lae Hangars'); near('Lae Airfield', 'HANGR.OT', -700, 1000)
near('Lae Airfield', 'BLDG2.OT', -800, 400, 'Lae Workshops'); near('Lae Airfield', 'FUEL.OT', 700, 1400, 'Lae Fuel')
near('Lae Airfield', 'TENT1.OT', 700, 0); near('Lae Airfield', 'TENT1.OT', 700, -400); near('Lae Airfield', 'TENT1.OT', 700, -800)
one('DOCK1.OT', 147.0100, -6.7380, 0, 'Voco Point Wharf', JP); one('STORE.OT', 147.0070, -6.7350, 0, 'Lae Township', JP)
one('STORE.OT', 147.0025, -6.7360, 0, None, JP)
near('Salamaua Airfield', 'TENT1.OT', 500, 300, 'Salamaua'); one('STORE.OT', 147.0640, -7.0420, 0, 'Salamaua Township', JP)
near('Gasmata Airfield', 'TENT1.OT', 500, 0, 'Gasmata')
# Port Moresby (Allied): town, wharf, fuel; fighter / bomber camps at the dromes
one('TWNBKE.OT', 147.1520, -9.4780, 0, 'Port Moresby', AL)
one('DOCK1.OT', 147.1480, -9.4720, 0, 'Port Moresby Wharf', AL); one('DOCK1.OT', 147.1490, -9.4705, 0, None, AL)
for k in range(3): one('FUEL.OT', 147.1430+0.0012*k, -9.4690, 0, 'Moresby Fuel Tanks' if k == 0 else None, AL)
near('Jackson (7-Mile) Drome', 'CMHQ1.OT', 1200, 0, 'Port Moresby Ops')
for k in range(4): near('Jackson (7-Mile) Drome', 'TENT1.OT', -900, -1500+500*k)
near('Jackson (7-Mile) Drome', 'FUEL.OT', 1000, 1800, '7-Mile Fuel'); near('Jackson (7-Mile) Drome', 'FUEL.OT', 1000, 2200)
near('Kila (3-Mile) Drome', 'TENT1.OT', 700, 0, 'Kila Camp'); near('Kila (3-Mile) Drome', 'TENT1.OT', 700, 400)
for f in ('Berry (12-Mile) Drome', 'Schwimmer (14-Mile) Drome', 'Durand (17-Mile) Drome', 'Rogers (30-Mile) Drome', 'Wards (5-Mile) Drome'):
    near(f, 'TENT1.OT', 700, 0)
near('Milne Bay No.1 Strip', 'TENT1.OT', 700, 0, 'Milne Bay Camp'); near('Milne Bay No.1 Strip', 'TENT1.OT', 700, 400)
near('Milne Bay No.1 Strip', 'FUEL.OT', -800, 1500)
one('DOCK1.OT', 150.3600, -10.3290, 0, 'Gili Gili Wharf', AL)
near('Wau Airfield', 'STORE.OT', 600, 0, 'Wau'); near('Bulolo Airfield', 'STORE.OT', 600, 0, 'Bulolo')
near('Kokoda Airfield', 'TENT1.OT', 500, 0, 'Kokoda')
# ---------------------------------------------------------------- guns (manned: react $c000)
# Stand-ins: Japanese Type 88 75 mm / Australian 3.7-inch heavy AA -> KS12; 25 mm / Bofors 40 mm -> M1939; .50 cal -> ZPU
GUNS = []
def battery(field, nt, n, ox, oz, name=None, sp=200):
    lo, la, h, L, nat = FIELD[field]
    for k in range(n):
        p = at(lo, la, ox+(k-(n-1)/2)*sp, oz, h); GUNS.append((nt, p[0], p[1], h, name if k == 0 else None, nat))
def gun(nt, lon, lat, name, nat): GUNS.append((nt, lon, lat, 0, name, nat))
battery('Lakunai Airfield', 'KS12.NT', 4, 1500, 1500, 'Lakunai Heavy AA'); battery('Lakunai Airfield', 'M1939.NT', 2, -900, -1800, 'Lakunai 25 mm')
battery('Vunakanau Airfield', 'KS12.NT', 4, -1800, 0, 'Vunakanau Heavy AA'); battery('Vunakanau Airfield', 'M1939.NT', 2, 1500, -2000, 'Vunakanau 25 mm')
for k in range(2): gun('KS12.NT', 152.2040+0.002*k, -4.2310, 'Matupi AA' if k == 0 else None, JP)
for k in range(2): gun('KS12.NT', 152.1700+0.002*k, -4.1880, 'Sulphur Creek AA' if k == 0 else None, JP)
battery('Lae Airfield', 'KS12.NT', 4, 1800, 0, 'Lae Heavy AA'); battery('Lae Airfield', 'M1939.NT', 4, -1500, -500, 'Lae 25 mm', 400)
battery('Salamaua Airfield', 'M1939.NT', 2, -800, 0, 'Salamaua 25 mm')
battery('Jackson (7-Mile) Drome', 'KS12.NT', 4, 2200, -800, '7-Mile 3.7-inch AA'); battery('Jackson (7-Mile) Drome', 'M1939.NT', 4, -1600, 0, '7-Mile Bofors', 500)
battery('Kila (3-Mile) Drome', 'M1939.NT', 2, -900, 0, 'Kila Bofors')
for k in range(4): gun('KS12.NT', 147.1555+0.0012*k, -9.4815, 'Paga Hill 3.7-inch AA' if k == 0 else None, AL)
battery('Milne Bay No.1 Strip', 'M1939.NT', 2, 1200, 0, 'Milne Bay Bofors'); battery('Milne Bay No.1 Strip', 'ZPU.NT', 4, -1200, 0, 'Milne Bay .50 cal', 500)
battery('Wau Airfield', 'ZPU.NT', 2, -700, 0, 'Wau MG AA')
# ---------------------------------------------------------------- ships
# Stand-ins: Chokai (Takao class, arrived Rabaul 30 Jul 1942) -> TAKAO; Tenryu/Tatsuta/Yubari -> NAGARA (5,500-ton CL, 1942);
# Mutsuki-class destroyers -> MURA; marus -> CARGO2; landing craft (Daihatsu) -> BARGE. Allied merchantmen -> CARGO2.
SHIPS = []                     # (NT, lon, lat, heading, name, nat)
def ship(nt, lon, lat, h, name, nat): SHIPS.append((nt, lon, lat, h, name, nat))
for nt, nm, lo, la, h in [('TAKAO.NT', 'Chokai', 152.1720, -4.2230, 330), ('NAGARA.NT', 'Tenryu', 152.1650, -4.2200, 300),
                          ('NAGARA.NT', 'Tatsuta', 152.1620, -4.2250, 300), ('NAGARA.NT', 'Yubari', 152.1690, -4.2300, 310),
                          ('MURA.NT', 'Mutsuki', 152.1780, -4.2150, 0), ('MURA.NT', 'Yayoi', 152.1700, -4.2180, 0),
                          ('MURA.NT', 'Uzuki', 152.1590, -4.2150, 270),
                          ('CARGO2.NT', 'Ryoyo Maru', 152.1680, -4.2120, 90), ('CARGO2.NT', 'Kotoku Maru', 152.1740, -4.2110, 90),
                          ('CARGO2.NT', 'Kinai Maru', 152.1600, -4.2300, 45), ('CARGO2.NT', 'Myoko Maru', 152.1650, -4.2350, 45),
                          ('CARGO2.NT', 'Kenyo Maru', 152.1580, -4.2400, 30), ('BARGE.NT', None, 152.1710, -4.2085, 180),
                          ('BARGE.NT', None, 152.1760, -4.2095, 180)]:
    ship(nt, lo, la, h, nm, JP)
# Gona / Basabua beachhead (landing 21-22 July 1942): Ayatosan Maru unloading, barges on the beach
ship('CARGO2.NT', 148.3300, -8.6150, 110, 'Ayatosan Maru', JP)
for k in range(3): ship('BARGE.NT', 148.3200+0.004*k, -8.6300, 200, 'Basabua Landing' if k == 0 else None, JP)
# Lae roads
ship('CARGO2.NT', 147.0200, -6.7470, 90, 'Lae Supply Maru', JP); ship('BARGE.NT', 147.0130, -6.7420, 0, None, JP)
# Allied
ship('CARGO2.NT', 147.1420, -9.4760, 30, 'Port Moresby Supply Ship', AL)
ship('CARGO2.NT', 150.3660, -10.3350, 300, 'Milne Bay Supply Ship', AL)
# Buna/Gona beachhead troops (Yokoyama Advance Force)
UNITS = [('TROOPS.NT', 148.3250, -8.6380, 180, 'Yokoyama Force', JP), ('TROOPS.NT', 148.3350, -8.6400, 180, None, JP)]
LABELS = [('Rabaul', 152.1650, -4.1850), ('Simpson Harbor', 152.1650, -4.2250), ('Lae', 146.9964, -6.7150),
          ('Salamaua', 147.0640, -7.0300), ('Port Moresby', 147.1520, -9.4900), ('Milne Bay', 150.4500, -10.3500),
          ('Owen Stanley Range', 147.6000, -8.8000), ('Finisterre Range', 146.3000, -5.9500), ('Saruwaged Range', 147.0000, -6.3500),
          ('Huon Gulf', 147.2000, -7.0000), ('Bismarck Sea', 148.5000, -4.8000), ('Solomon Sea', 150.0000, -7.8000),
          ('Coral Sea', 148.8000, -10.3000), ('New Britain', 150.5000, -5.8000), ('Wau', 146.7186, -7.3200),
          ('Kokoda', 147.7310, -8.8600), ('Buna-Gona', 148.3500, -8.6000), ('Gasmata', 150.3311, -6.2600),
          ('Madang', 145.8000, -5.2200), ('Finschhafen', 147.8500, -6.5700), ('Cape Gloucester', 148.4500, -5.4500),
          ('Kokopo', 152.2700, -4.3500), ('Kavieng (north)', 151.0000, -3.5000)]

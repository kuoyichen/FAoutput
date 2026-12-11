# Historical re-arm of the WWII batch (Kuoyi 2026-12-11): M2.JT in his JT set = BLU-107 Durandal, T20_1 = Kh-38M -> real guns.
import json, sys
P = '/home/user/FAoutput/tools/shgen/ww2auto/pt/'
def gun(t, x, up, fwd, qty, wt=None):
    return {"flags": "c", "x": x, "up": up, "fwd": fwd, "type": t, "wt": wt if wt is not None else WT[t], "qty": qty, "loc": 2}
def tur(h, t, qty=None, wt=None):        # keep turret geometry, change gun
    h = dict(h); h['type'] = t; h['wt'] = wt if wt is not None else WT[t]
    if qty: h['qty'] = qty
    return h
def st(flags, x, up, fwd, t, qty, loc):
    return {"flags": flags, "x": x, "up": up, "fwd": fwd, "type": t, "wt": 16, "qty": qty, "loc": loc}
WT = {'T30_1.JT': 1, 'T12_4.JT': 2, '20MM_4.JT': 5, 'ADEN.JT': 5, 'C_40.JT': 5}
MG30, MG50, C20, C30, C37 = 'T30_1.JT', 'T12_4.JT', '20MM_4.JT', 'ADEN.JT', 'C_40.JT'
NOTE = {}
def arm(n, fn, note):
    j = json.load(open(P + n + '.json')); H = j['hardpoints']
    j['hardpoints'] = fn(H); j['armament'] = note
    json.dump(j, open(P + n + '.json', 'w'), indent=1, ensure_ascii=False)
A = arm
# ---- batch 1
A('P51D', lambda H: [H[0], gun(MG50, 22, -5, 2, 1880), H[2], st('1705', 34, -6, -2, 'LAU10.JT', 6, 4)],
  '6 x .50 M2 (1,880 rds) | 2 x 75 gal tanks or 2 x 1,000 lb bombs | 6 x 5 in HVAR (LAU-10 Zuni stand-in)')
A('FW190A', lambda H: [H[0], gun(MG50, 1, 6, 22, 950), gun(C20, 6, -3, 10, 780), H[3]],
  '2 x 13 mm MG 131 (.50 stand-in) + 4 x 20 mm MG 151/20 | ETC 501 SC 250 (Mk-82) / SC 500 / 300 l tank')
A('FW190D', lambda H: [H[0], gun(MG50, 1, 5, 22, 950), gun(C20, 6, -3, 5, 500), H[3]],
  '2 x 13 mm MG 131 + 2 x 20 mm MG 151/20 | ETC 504 300 l tank or SC 500')
A('JU87', lambda H: [H[0], gun(MG30, 26, -5, 6, 1000), H[2], H[3],
  {"flags": "80a", "x": 0, "up": 8, "fwd": -14, "slewH": 32767, "slewP": 2730, "limH": 10920, "limP": 8190, "type": MG30, "wt": 1, "qty": 900, "loc": 2}],
  '2 x 7.92 mm MG 17 wings (GAU-2B 7.62 stand-in) + 1 x MG 15 rear | SC 500 trapeze (FAB-500) + 4 x SC 50 (Mk-82 pair stand-in)')
A('D3A', lambda H: [H[0], gun(MG30, 2, 6, 20, 1200), st('1701', 0, -8, 0, 'MK82.JT', 1, 0), H[3],
  {"flags": "80a", "x": 0, "up": 8, "fwd": -12, "slewH": 32767, "slewP": 2730, "limH": 10920, "limP": 8190, "type": MG30, "wt": 1, "qty": 600, "loc": 2}],
  '2 x 7.7 mm Type 97 + 1 x 7.7 mm Type 92 rear | 250 kg centre (Mk-82) + 2 x 60 kg wings')
A('B5N', lambda H: [H[0], {"flags": "80a", "x": 0, "up": 8, "fwd": -16, "slewH": 32767, "slewP": 2730, "limH": 10920, "limP": 8190, "type": MG30, "wt": 1, "qty": 600, "loc": 2},
  st('1701', 0, -9, 0, 'MK46.JT', 1, 0), H[3]],
  '1 x 7.7 mm Type 92 rear | Type 91 torpedo (Mk-46 stand-in) or 800 kg | 250 kg wing bombs (Mk-82)')
A('ME110', lambda H: [H[0], gun(MG30, 3, 2, 38, 4000), gun(C20, 2, -4, 30, 360), H[3], H[4],
  {"flags": "80a", "x": 0, "up": 8, "fwd": -20, "slewH": 32767, "slewP": 2730, "limH": 10920, "limP": 8190, "type": MG30, "wt": 1, "qty": 750, "loc": 2}],
  '4 x 7.92 mm MG 17 + 2 x 20 mm MG FF/M nose + 1 x MG 15 rear | 2 x SC 500 | 2 x 300 l tanks')
A('MOSQ', lambda H: [H[0], gun(MG30, 2, 3, 34, 3000), gun(C20, 0, -5, 26, 600), H[3], H[4], st('1705', 50, -3, 2, 'LAU10.JT', 8, 4)],
  '4 x .303 Browning + 4 x 20 mm Hispano | 2 x 500 lb bay + 2 x 500 lb wings | 8 x RP-3 (LAU-10 stand-in)')
A('P38', lambda H: [H[0], gun(MG50, 1, 1, 36, 2000), gun(C20, 0, -1, 34, 150), H[3], st('1705', 24, -3, 0, 'LAU10.JT', 10, 4)],
  '4 x .50 M2 + 1 x 20 mm Hispano | 2 x tanks or 1,000/2,000 lb bombs | 10 x HVAR (P-38L, LAU-10 stand-in)')
A('G4M1', lambda H: [tur(H[0], H[0]['type']) if False else H[0], tur(H[1], MG30), tur(H[2], MG30), tur(H[3], MG30), tur(H[4], MG30), tur(H[5], C20, 400),
  st('1701', 0, -8, 0, 'MK82.JT', 4, 0)],
  '7.7 mm Type 92 nose, dorsal, 2 waist + 20 mm Type 99 tail | 4 x 250 kg (Mk-82) or 800 kg torpedo')
A('ME262', lambda H: [H[0], gun(C30, 0, 3, 36, 360), st('1705', 4, -6, 9, 'MK82.JT', 2, 4), st('1705', 30, -4, 0, 'B13.JT', 24, 4)],
  '4 x 30 mm MK 108 (Aden stand-in) | 2 x SC 250 (Mk-82) | 24 x R4M 55 mm (S-5 stand-in)')
A('ME163', lambda H: H, '2 x 30 mm MK 108 (Aden stand-in), no stores')
A('LANCA', lambda H: [H[0], tur(H[1], MG30), tur(H[2], MG30), tur(H[3], MG30, 10000), st('1701', 0, -10, 0, 'MK84.JT', 7, 0)],
  'FN5 nose 2 x .303, FN50 dorsal 2 x .303, FN20 tail 4 x .303 | 14,000 lb bombs (7 x Mk-84 stand-in)')
A('F4U', lambda H: [H[0], gun(MG50, 32, -6, 9, 2350), H[2], H[3], st('1705', 34, -7, 0, 'LAU10.JT', 8, 4)],
  '6 x .50 M2 | centre tank | 2 x 1,000 lb (Mk-82) | 8 x HVAR (F4U-1D, LAU-10 stand-in)')
A('P40', lambda H: [H[0], gun(MG50, 23, -6, 4, 1686), H[2]],
  '6 x .50 M2 (281 rpg) | centre 500 lb or tank')
A('P39', lambda H: [H[0], gun(C37, 0, 0, 34, 30), gun(MG50, 0, 3, 30, 400), H[2], gun(MG50, 18, -6, 4, 600)],
  '37 mm M4 (N-37 stand-in) + 2 x .50 nose + 2 x .50 under-wing pods (Q) | centre 500 lb or tank')
A('B25', lambda H: [H[0], tur(H[1], MG50)] + H[2:],
  '.50 M2: nose fixed package + dorsal, waist, tail turrets | 3,000 lb (6 x Mk-82)')
A('B24', lambda H: H, '10 x .50 M2 (nose, top, ball, waist, tail) | 8,000 lb (16 x Mk-82)')
# ---- batch 2
A('F4F', lambda H: [H[0], gun(MG50, 25, -3, 7, 1440), H[2]], '6 x .50 M2 (240 rpg) | 2 x 58 gal tanks or 2 x 100 lb')
A('P47', lambda H: [H[0], gun(MG50, 26, -4, 5, 3400), H[2], H[3], st('1705', 32, -8, 0, 'LAU10.JT', 10, 4)],
  '8 x .50 M2 | centre tank | 2 x 1,000 lb (Mk-82) | 10 x HVAR (LAU-10 stand-in)')
A('A5M4', lambda H: [H[0], gun(MG30, 0, 5, 10, 1000), H[2]], '2 x 7.7 mm Type 89 | 160 l tank')
A('I16', lambda H: [H[0], gun(MG30, 0, 4, 8, 1300), gun(MG50, 0, 4, 10, 300), H[2], st('1705', 18, -4, 0, 'B8.JT', 6, 4)],
  '2 x 7.62 mm ShKAS + 1 x 12.7 mm UBS | 2 x 100 kg (FAB-250 stand-in) | 6 x RS-82 (S-8 stand-in)')
A('SPIT', lambda H: [H[0], gun(C20, 20, -3, 10, 240), gun(MG50, 22, -3, 8, 500), H[2], H[3]],
  '2 x 20 mm Hispano + 2 x .50 M2 (E wing) | 500 lb centre + 2 x 250 lb')
A('HE162', lambda H: [H[0], gun(C20, 0, -5, 20, 240)], '2 x 20 mm MG 151/20 (A-2)')
A('TBF', lambda H: [H[0], gun(MG50, 30, -5, 10, 600), tur(H[2], MG50), st('1701', 0, -8, 0, 'MK46.JT', 1, 0),
  {"flags": "80a", "x": 0, "up": -6, "fwd": -24, "slewH": 32767, "slewP": -2730, "limH": 10920, "limP": 8190, "type": MG30, "wt": 1, "qty": 500, "loc": 2}],
  '2 x .50 wings + .50 dorsal turret + .30 ventral | Mk 13 torpedo (Mk-46 stand-in) or 2,000 lb')
A('SBD', lambda H: [H[0], gun(MG50, 3, 7, 18, 720), tur(H[2], MG30, 2000), st('1701', 0, -9, 0, 'MK82.JT', 2, 0), H[4]],
  '2 x .50 M2 + 2 x .30 rear | 1,000 lb centre (2 x Mk-82) + 2 x 100 lb')

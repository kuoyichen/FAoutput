# WWII gun JTs (Kuoyi 2026-12-11): every WWII gun hardpoint gets the JT of its REAL gun type and count
# (tools/ww2_guns.cjs: GUNxN.JT, one consistent scale). Replaces the stand-ins of rearm.py (T30_1 minigun for
# rifle-calibre MGs, T12_4 = 4 x .50 for any .50 group, 20MM_4, ADEN for MK 108, C_40 for M4 37 mm).
#   python3 rearm_guns.py            -> edits pt/*.json (ww2auto planes); repo PTs via rearm_guns_pt.cjs
import json, re, os
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'pt') + '/'
M = {  # plane: {hardpoint index: JT}
 'A5M4': {1: 'T97X2'},
 'B24': {1: 'M2_50X2', 2: 'M2_50X2', 3: 'M2_50X2', 4: 'M2_50X1', 5: 'M2_50X1', 6: 'M2_50X2'},
 'B25': {1: 'M2_50X6', 2: 'M2_50X2', 3: 'M2_50X1', 4: 'M2_50X1', 5: 'M2_50X2'},
 'B5N': {1: 'T92X1'},
 'D3A': {1: 'T97X2', 4: 'T92X1'},
 'F4F': {1: 'M2_50X6'}, 'F4U': {1: 'M2_50X6'}, 'P40': {1: 'M2_50X6'}, 'P47': {1: 'M2_50X8'}, 'P51D': {1: 'M2_50X6'},
 'FW190A': {1: 'MG131X2', 2: 'MG151X4'}, 'FW190D': {1: 'MG131X2', 2: 'MG151X2'},
 'G4M1': {1: 'T92X1', 2: 'T92X1', 3: 'T92X1', 4: 'T92X1', 5: 'T99X1'},
 'HE162': {1: 'MG151X2'},
 'I16': {1: 'SHKASX2', 2: 'UBSX1'},
 'JU87': {1: 'MG17X2', 4: 'MG15X1'},
 'LANCA': {1: 'BR303X2', 2: 'BR303X2', 3: 'BR303X4'},
 'ME110': {1: 'MG17X4', 2: 'MGFFX2', 5: 'MG15X1'},
 'ME163': {1: 'MK108X2'}, 'ME262': {1: 'MK108X4'},
 'MOSQ': {1: 'BR303X4', 2: 'HISPX4'},
 'P38': {1: 'M2_50X4', 2: 'HISPX1'},
 'P39': {1: 'M4_37X1', 2: 'M2_50X2', 4: 'M2_50X2'},
 'SBD': {1: 'M2_50X2', 2: 'M1919X2'},
 'SPIT': {1: 'HISPX2', 2: 'M2_50X2'},
 'TBF': {1: 'M2_50X2', 2: 'M2_50X1', 4: 'M1919X1'},
}
OLD = {'T12_4.JT', 'T30_1.JT', '20MM_4.JT', 'ADEN.JT', 'C_40.JT'}
if __name__ == '__main__':
    for n, m in M.items():
        f = P + n + '.json'; j = json.load(open(f)); H = j['hardpoints']
        for i, t in m.items():
            assert H[i]['type'] in OLD | {t + '.JT'}, (n, i, H[i]['type'])
            H[i]['type'] = t + '.JT'
        left = [i for i, h in enumerate(H) if h.get('type') in OLD]
        assert not left, (n, left)
        j['armament'] = re.sub(r' \((?:\.50|GAU-2B 7\.62|Aden|N-37) stand-in\)', '', j.get('armament', ''))
        json.dump(j, open(f, 'w'), indent=1, ensure_ascii=False)
        print(n, {i: t for i, t in m.items()})

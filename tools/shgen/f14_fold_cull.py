"""F14_46: the 2 radome black triangles folded by Kuoyi's F14J_44 edit ((+-6,95,4),(+-5,105,2),(+-5,102,3))
face inward, so FA draws them from the OPPOSITE side through the nose (thin black line on the grey radome,
seen from the other side / below). Give each the stored normal + plane point of the black face it folds under
((+-6,95,4),(+-3,105,4),(+-5,105,2)): now culled from the far side, and from the near side it only draws black
inside that black face (one shared normal, SU30MKM rule).
usage: python3 f14_fold_cull.py IN.SH OUT.SH   (F14J/F14S _45 -> _46)"""
import json, subprocess, sys, os
HDR = 512  # sh_face_list 'o' = CODE offset; F14J/S use the short header (CODE at file 0x200)

def faces(fn):
    js = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sh_face_list.cjs')
    out = subprocess.run(['node', js, fn], capture_output=True, text=True, check=True).stdout
    return [json.loads(l) for l in out.splitlines() if l.strip()]

def fix(fn_in, fn_out):
    d = bytearray(open(fn_in, 'rb').read()); F = faces(fn_in)
    def find(vs):
        S = sorted(map(tuple, vs)); r = [f for f in F if sorted(map(tuple, f['v'])) == S]
        assert len(r) == 1, (vs, len(r)); p = r[0]['o'] + HDR
        assert d[p] == 0xFC and d[p+2] & 0x02, d[p:p+5].hex(); return p
    for s in (1, -1):
        bad = find([[6*s, 95, 4], [5*s, 105, 2], [5*s, 102, 3]])
        good = find([[6*s, 95, 4], [3*s, 105, 4], [5*s, 105, 2]])
        d[bad+5:bad+14] = d[good+5:good+14]   # normal 3xi16 + plane point 3xi8
    open(fn_out, 'wb').write(d)

if __name__ == '__main__':
    fix(sys.argv[1], sys.argv[2])

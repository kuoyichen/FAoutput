# find removed holes that change flowdump draw lists; write compacted SH without them
import sys, os, json, subprocess
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import shcompact as SC
src, dst = sys.argv[1], sys.argv[2]
FD = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'tools', 'shgen', 'ww2auto', 'flowdump.cjs')
CHK = [(s, az, el) for s in ('parked', 'flight', 'flaps', 'player') for az, el in ((40, 25), (220, -25), (140, -40), (300, 20), (90, 0), (270, 5))]
def faces(sh):
    out = []
    for s, az, el in CHK:
        subprocess.run(['node', FD, sh, '/tmp/rd/bis.json', s, str(az), str(el)], check=True, capture_output=True)
        out.append(sorted(json.dumps(f['P']) + str(f['uv']) + str(f['col']) for f in json.load(open('/tmp/rd/bis.json'))['faces']))
    return out
P = SC.plan(src); base = faces(src); KEEP=[int(x,16) for x in os.environ.get("KEEP","").split(",") if x]; allh = [h for h in P["holes"] if not any(h[0]<=k<h[1]+2 for k in KEEP)]
def ok(hs):
    P['holes'] = hs; out, st, m = SC.compact(P); open('/tmp/rd/bis.SH', 'wb').write(out)
    return faces('/tmp/rd/bis.SH') == base
def find_bad(hs):
    if ok(hs): return []
    if len(hs) == 1: return hs
    m = len(hs) // 2
    return find_bad(hs[:m]) + find_bad(hs[m:])
bad = find_bad(allh)
good = [h for h in allh if h not in bad]
assert ok(good)
P['holes'] = good; out, st, m = SC.compact(P); open(dst, 'wb').write(out)
print(os.path.basename(src), 'bad holes', [(hex(a), hex(b)) for a, b in bad], 'kept removal', sum(b - a for a, b in good), 'size', len(out))

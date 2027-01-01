"""Draw every SH in the given folders with fa_render (2 views each) and report which crash or draw nothing.
usage: python3 tools/fa_render/test_all.py [SH dirs/files ...]   (default: repo SH/)"""
import sys, os, time, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from fa_render import FARender, orbit, look_at

def main(args):
    paths = []
    for a in args or [os.path.join(os.path.dirname(__file__), '..', '..', 'SH')]:
        if os.path.isdir(a): paths += [os.path.join(a, f) for f in sorted(os.listdir(a)) if f.upper().endswith('.SH')]
        else: paths.append(a)
    f = FARender(); f.set_weather('DAY1.LAY')
    res = collections.Counter(); bad = []; t0 = time.time()
    for p in paths:
        fn = os.path.basename(p)
        try:
            cv = f.load_sh(p); f.set_object(); d = f.auto_dist(); npx = 0
            for az in (30, 210):
                c = orbit(az, 25, d); f.clear(0)
                f.draw([dict(code=cv)], cam_pos=c, cam_ang=look_at(c), max_ins=50_000_000)
                npx += int((f.frame() != 0).sum())
            k = 'ok' if npx else 'empty'
            if not npx: bad.append((fn, 'draws nothing'))
        except Exception as e:
            k = 'crash'; bad.append((fn, str(e).split('\n')[0][:110]))
        res[k] += 1
    print('%d SH in %.0f s: %s' % (len(paths), time.time() - t0, dict(res)))
    groups = collections.defaultdict(list)
    for fn, m in bad: groups[m].append(fn)
    for m, l in sorted(groups.items(), key=lambda x: -len(x[1])):
        sh = [x for x in l if not x.upper().endswith('_S.SH')]
        print('%4d %s (%d shadows) %s' % (len(l), m, len(l) - len(sh), ' '.join(sh[:80])))
    return 1 if res['crash'] else 0

if __name__ == '__main__': sys.exit(main(sys.argv[1:]))

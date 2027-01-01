#!/usr/bin/env python3
"""One-command pre-delivery check for WWII (and any) aircraft builds (skill/FA_WW2_aircraft.MD section 3).

  python3 tools/shgen/ww2/ww2_check.py X_N.SH [_X_N.PIC] [X_N.PT] [--orig PRE_STATIC.SH] [--png views.png]

Checks (PASS / WARN / FAIL), exit code 1 on any FAIL:
  names     DOS 8.3 file names (Kuoyi rule 2026-12-07)
  sh size   < 65,536 bytes (FA's SH limit); texture name _X.PIC (official name, no _N) inside the SH
  pic       rows <= 1024 (FA.EXE 1024-entry PIC row table, ZERO21_3 crash), width
  pt        PLANE[2]/[3] = first / last envelope block G; 1G minimum at 0 ft and PLANE[31] landing feel
            (slow / prop planes: PLANE[31] = 0.3 x Vs; jets: 287 fps and 371 - min); shape name = official SH name
  flow      runs the SH like FA.EXE (tools/sh_flow.js, ww2_flow_dump.cjs) in flight / player / parked states from 40
            eyes each: interpreter errors, x86 failures, faces using a vertex slot not loaded in this draw (the
            B17_21 "streaks with several aircraft" bug), concave / zero-area polygons after rounding (FA filler crash,
            F6F_9), painter-order vs z-buffer pixel differences (occlusion), see-through holes (background enclosed by
            the aircraft)
  sh_flow   tools/test_sh_flow.cjs on the file (editor parser + byte-identical save)
  static    with --orig (the SH before stable_part / fold_static): stable_part/verify.cjs, 0 faces moved
Needs node, numpy, scipy (holes)."""
import os, sys, re, json, struct, subprocess, argparse, tempfile
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
TOOLS = os.path.normpath(os.path.join(HERE, '..', '..'))
RES = []
OCC_T = 1.0                 # occlusion: depth error (SH units) that counts as a wrong draw order


def rep(kind, name, msg):
    RES.append((kind, name, msg)); print(f'{kind:4}  {name:10} {msg}')


def official(stem):
    return re.sub(r'_\d+$', '', stem)


def check_names(paths):
    """official names (no _N) must be DOS 8.3 (they go into the LIB); a longer versioned test name is only a warning"""
    ok83 = lambda n: re.fullmatch(r'[^.\\/]{1,8}(\.[^.\\/]{1,3})?', n) is not None
    bad, warn = [], []
    for p in paths:
        n = os.path.basename(p); st, ext = os.path.splitext(n)
        if not ok83(official(st) + ext): bad.append(n)
        elif not ok83(n): warn.append(n)
    if bad: rep('FAIL', 'names', 'official name not 8.3: ' + ', '.join(bad))
    elif warn: rep('WARN', 'names', 'versioned test name longer than 8.3 (official name OK): ' + ', '.join(warn))
    else: rep('PASS', 'names', 'all DOS 8.3')


def check_sh(sh, pic):
    d = open(sh, 'rb').read(); n = len(d)
    rep('FAIL' if n >= 65536 else 'WARN' if n > 63488 else 'PASS', 'sh size', f'{n:,} bytes (limit 65,536)')
    if pic:
        want = official(os.path.splitext(os.path.basename(pic))[0]).upper() + '.PIC'
        rep('PASS' if want.encode() in d.upper() else 'WARN', 'sh tex', f'{want} {"found" if want.encode() in d.upper() else "NOT found"} in the SH')


def check_pic(pic):
    d = open(pic, 'rb').read(); w, h = struct.unpack_from('<II', d, 2)
    rep('FAIL' if h > 1024 else 'PASS', 'pic', f'{w} x {h} (rows <= 1024)')


def check_pt(pt, sh):
    js = r"""
const fs=require('fs'),vm=require('vm');const ctx={};ctx.globalThis=ctx;vm.createContext(ctx);
vm.runInContext(fs.readFileSync(process.argv[2],'utf8'),ctx);const P=ctx.PTCore;
const pt=P.parse(fs.readFileSync(process.argv[3],'latin1'));const L=P.envList(pt);
const e1=L.find(e=>e.g===1);
const shape=(()=>{for(const s of ['OBJ'])for(let k=0;k<12;k++){const v=P.ptrStr(pt,s,k);if(/\.SH$/i.test(v))return v;}return '';})();
console.log(JSON.stringify({g2:P.get(pt,'PLANE',2),g3:P.get(pt,'PLANE',3),gFirst:L.length?L[0].g:null,gLast:L.length?L[L.length-1].g:null,
 pts:e1?e1.pts.slice(0,e1.n):null,
 p31:P.get(pt,'PLANE',31),p32:P.get(pt,'PLANE',32),shape}));"""
    f = tempfile.NamedTemporaryFile('w', suffix='.cjs', delete=False); f.write(js); f.close()
    try:
        o = json.loads(subprocess.check_output(['node', f.name, os.path.join(TOOLS, 'pt_core.js'), pt], text=True))
    except Exception as e:
        rep('WARN', 'pt', f'could not read: {e}'); return
    finally: os.unlink(f.name)
    ok = o['g2'] == o['gFirst'] and o['g3'] == o['gLast']
    rep('PASS' if ok else 'FAIL', 'pt G', f"PLANE[2]/[3] {o['g2']}/{o['g3']} vs envelope blocks {o['gFirst']}..{o['gLast']}")
    if o['pts']:
        vs = o['pts'][0][0]; p31 = o['p31']                        # envelope points are (speed fps, altitude ft)
        if vs < 250:
            want = round(0.3 * vs); good = abs(p31 - want) <= max(3, 0.1 * want)
            rep('PASS' if good else 'WARN', 'pt land', f'slow plane: 1G min {vs} fps at 0 ft, PLANE[31] {p31} (rule 0.3 x Vs = {want})')
        else:
            good = abs(vs - 287) <= 3 and abs(p31 - (371 - vs)) <= 3
            rep('PASS' if good else 'WARN', 'pt land', f'jet: 1G min {vs} fps (rule 287), PLANE[31] {p31} (rule {371 - vs})')
    if sh and o['shape']:
        want = official(os.path.splitext(os.path.basename(sh))[0]).lower() + '.sh'
        rep('PASS' if o['shape'].lower() == want else 'WARN', 'pt shape', f"shape {o['shape']} (official {want})")


# ---------------------------------------------------------------- flow based checks
def cam(az, el):
    a, e = np.radians(az), np.radians(el)
    d = np.array([np.cos(e) * np.sin(a), np.cos(e) * np.cos(a), np.sin(e)])      # toward the eye (x, fwd, up)
    up = np.array([0.0, 0.0, 1.0])
    r = np.cross(up, d); r = r / (np.linalg.norm(r) or 1) if np.linalg.norm(r) > 1e-6 else np.array([1.0, 0, 0])
    u = np.cross(d, r)
    return d, r, u


def raster(polys, az, el, S, W=600, H=420, zbuf=False):
    d, r, u = cam(az, el)
    zb = np.full((H, W), -1e18); ib = np.full((H, W), -1, int)
    for pi, q in polys:
        X = q @ r * S + W / 2; Y = -(q @ u) * S + H / 2; Z = q @ d
        for k in range(1, len(q) - 1):
            t = [0, k, k + 1]; x_, y_, z_ = X[t], Y[t], Z[t]
            x0, x1 = int(max(0, np.floor(x_.min()))), int(min(W - 1, np.ceil(x_.max())))
            y0, y1 = int(max(0, np.floor(y_.min()))), int(min(H - 1, np.ceil(y_.max())))
            if x1 < x0 or y1 < y0: continue
            den = (y_[1] - y_[2]) * (x_[0] - x_[2]) + (x_[2] - x_[1]) * (y_[0] - y_[2])
            if abs(den) < 1e-9: continue
            gx, gy = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            a = ((y_[1] - y_[2]) * (gx - x_[2]) + (x_[2] - x_[1]) * (gy - y_[2])) / den
            b = ((y_[2] - y_[0]) * (gx - x_[2]) + (x_[0] - x_[2]) * (gy - y_[2])) / den
            m = (a >= -1e-3) & (b >= -1e-3) & (1 - a - b >= -1e-3)
            sub = ib[y0:y1 + 1, x0:x1 + 1]
            z = a * z_[0] + b * z_[1] + (1 - a - b) * z_[2]; sz = zb[y0:y1 + 1, x0:x1 + 1]
            if zbuf: m &= z >= sz - 1e-6
            sz[m] = z[m]; sub[m] = pi
    return ib, zb


def check_flow(sh, png=None):
    with tempfile.TemporaryDirectory() as td:
        js = os.path.join(td, 'f.json')
        try: subprocess.check_output(['node', os.path.join(HERE, 'ww2_flow_dump.cjs'), sh, js], text=True, stderr=subprocess.STDOUT)
        except subprocess.CalledProcessError as e:
            rep('FAIL', 'flow', 'sh_flow could not run the shape: ' + e.output.strip()[-200:]); return
        D = json.load(open(js))
    runs = D['runs']; err = [r for r in runs if r.get('error') or r.get('unknown') or r.get('x86bad')]
    rep('FAIL' if err else 'PASS', 'flow run', f"{len(runs)} draws, {len(err)} with interpreter / x86 errors" +
        (f" (first: {err[0]['state']} {err[0].get('error') or ''})" if err else ''))
    stale, conc, flat = set(), set(), set()
    for r in runs:
        for f in r.get('faces', []):
            if any(p is None for p in f['pts']): stale.add(f['o']); continue
            P = np.array(f['pts'], float)
            if len(P) < 3: continue
            n = sum(np.cross(P[k], P[(k + 1) % len(P)]) for k in range(len(P)))
            if np.linalg.norm(n) < 1e-6: flat.add(f['o']); continue
            if len(P) < 4: continue
            n /= np.linalg.norm(n)
            s = [np.dot(np.cross(P[i] - P[i - 1], P[(i + 1) % len(P)] - P[i]), n) for i in range(len(P))]
            if min(s) < -0.05: conc.add(f['o'])
    rep('FAIL' if stale else 'PASS', 'slots', f'{len(stale)} faces use a vertex slot not loaded in that draw' +
        (' (several aircraft of this type will draw streaks, B17_21): ' + ', '.join(hex(o) for o in sorted(stale)[:8]) if stale else ''))
    rep('FAIL' if conc else 'PASS', 'concave', f'{len(conc)} concave polygons' + (': ' + ', '.join(hex(o) for o in sorted(conc)[:8]) if conc else ''))
    rep('WARN' if flat else 'PASS', 'zero-area', f'{len(flat)} zero-area faces' + (': ' + ', '.join(hex(o) for o in sorted(flat)[:8]) if flat else ''))
    # painter vs z-buffer + holes
    try: from scipy import ndimage
    except ImportError: ndimage = None
    S = 260.0 / max(D['radius'], 1); diff = {}; holes = {}; worst = []
    for r in runs:
        if r.get('error') or 'faces' not in r: continue
        eye = np.array(r['eye'], float); polys = []
        for i, f in enumerate(r['faces']):
            if any(p is None for p in f['pts']) or len(f['pts']) < 3: continue
            P = np.array(f['pts'], float)
            n = np.array(f['nrm'], float)[[0, 2, 1]] if f['nrm'] else -sum(np.cross(P[k], P[(k + 1) % len(P)]) for k in range(len(P)))
            if np.dot(n, eye - P[0]) <= 0: continue                    # back face: FA does not draw it
            polys.append((i, P))
        (a, za), (b, zb) = raster(polys, r['az'], r['el'], S), raster(polys, r['az'], r['el'], S, zbuf=True)
        wrong = (b >= 0) & (zb - za > OCC_T)              # painter shows a face lying behind the nearest one
        dpx = int(wrong.sum()); diff[r['state']] = diff.get(r['state'], 0) + dpx
        worst.append((dpx, r['state'], r['az'], r['el'], a, b, za, zb))
        if ndimage is not None:
            bg = b < 0; lab, _ = ndimage.label(bg)
            border = set(lab[0]) | set(lab[-1]) | set(lab[:, 0]) | set(lab[:, -1])
            h = bg & ~np.isin(lab, list(border))
            h = ndimage.binary_opening(h, np.ones((2, 2)))                # 1-px specks are raster seams
            holes[r['state']] = holes.get(r['state'], 0) + int(h.sum())
    n = {s: sum(1 for r in runs if r['state'] == s) for s in diff}
    rep('INFO', 'occlusion', f'px per view where the painter order shows a face > {OCC_T} unit behind the nearest: ' + ', '.join(f'{s} {diff[s] / n[s]:.0f}' for s in diff) +
        ' (compare with the previous version; thin edge slivers are normal)')
    if holes: rep('INFO', 'holes', 'see-through px per view: ' + ', '.join(f'{s} {holes[s] / n[s]:.0f}' for s in holes) +
                   ' (tools/shgen/a6m/holes3d.py locates them in 3D)')
    if png and worst:
        from PIL import Image
        worst.sort(key=lambda t: -t[0]); rows = []
        rng = np.random.default_rng(1); pal = rng.integers(40, 255, (4096, 3)).astype(np.uint8)
        for dpx, st, az, el, a, b, za, zb in worst[:4]:
            img = [np.where((x >= 0)[..., None], pal[x % 4096], 0).astype(np.uint8) for x in (a, b)]
            m = (b >= 0) & (zb - za > OCC_T); dm = np.zeros(a.shape + (3,), np.uint8); dm[m] = (255, 0, 255)
            rows.append(np.hstack(img + [dm]))
        Image.fromarray(np.vstack(rows)).save(png)
        rep('INFO', 'png', f'{png}: 4 worst views (painter | z-buffer | difference)')


def check_test_flow(sh):
    try:
        o = subprocess.run(['node', os.path.join(TOOLS, 'test_sh_flow.cjs'), sh], capture_output=True, text=True, timeout=300)
        last = (o.stdout.strip().splitlines() or [''])[-1]
        rep('PASS' if o.returncode == 0 else 'WARN', 'sh_flow', 'web editors vs FA: ' + last[:110])
    except Exception as e: rep('WARN', 'sh_flow', str(e))


def check_static(orig, sh, fold_orig=None):
    sp = os.path.join(HERE, '..', 'stable_part')
    with tempfile.TemporaryDirectory() as td:
        tj = os.path.join(td, 't.json')
        mid = fold_orig or sh                  # folding wings: stable_part step checked up to the pre-fold SH
        subprocess.run(['node', os.path.join(sp, 'survey_json.cjs'), orig, tj], capture_output=True)
        o = subprocess.run(['node', os.path.join(sp, 'verify.cjs'), orig, mid, tj], capture_output=True, text=True)
        line = next((l for l in o.stdout.splitlines() if 'faces compared' in l), o.stdout.strip()[-120:])
        rep('PASS' if o.returncode == 0 else 'FAIL', 'static', line.strip())
        if fold_orig:                          # Kuoyi 2026-12-17 (F9F): fold_static spread + folded twins
            o = subprocess.run(['node', os.path.join(sp, 'verify_fold.cjs'), fold_orig, sh], capture_output=True, text=True)
            line = next((l for l in o.stdout.splitlines() if 'faces compared' in l), o.stdout.strip()[-120:])
            ok = o.returncode == 0 and ' bad 0 ' in line + ' '
            rep('PASS' if ok else 'FAIL', 'fold', line.strip())


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('files', nargs='+', help='X.SH [_X.PIC] [X.PT]')
    ap.add_argument('--orig', help='SH before stable_part / fold_static (static-at-rest verify)')
    ap.add_argument('--fold-orig', help='SH after stable_part, before fold_static (folding wings)')
    ap.add_argument('--png', help='write the worst painter vs z-buffer views')
    ap.add_argument('--no-flow', action='store_true'); ap.add_argument('--no-test-flow', action='store_true')
    a = ap.parse_args()
    sh = next((f for f in a.files if f.upper().endswith('.SH')), None)
    pic = next((f for f in a.files if f.upper().endswith('.PIC')), None)
    pt = next((f for f in a.files if f.upper().endswith('.PT')), None)
    check_names(a.files)
    if sh: check_sh(sh, pic)
    if pic: check_pic(pic)
    if pt: check_pt(pt, sh)
    if sh and not a.no_flow: check_flow(sh, a.png)
    if sh and not a.no_test_flow: check_test_flow(sh)
    if sh and a.orig: check_static(a.orig, sh, a.fold_orig)
    nf = sum(1 for k, *_ in RES if k == 'FAIL'); nw = sum(1 for k, *_ in RES if k == 'WARN')
    print(f'---- {nf} FAIL, {nw} WARN')
    sys.exit(1 if nf else 0)


if __name__ == '__main__':
    main()

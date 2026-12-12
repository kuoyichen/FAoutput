#!/usr/bin/env python3
"""wreck_spec.py specs/NAME.py PLANE.SH OUTDIR [KINDS] [PLANE.PIC]
Wrecks A..D of a ww2auto plane from a FINISHED SH (e.g. Kuoyi's hand-tuned copy), cut where wreck.py cuts the
generator model of the same spec.  The PIC is wreck.py's _NAMEW.PIC (plane paint, prop rows = wreck block); it is
rebuilt with wreck.py first when OUTDIR has none.  Prop blades (faces textured in the prop rows) get a flat colour."""
import os, sys, types
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
import wreck as Wk, wreck_sh as WS
W = Wk.W


def params():
    M, recs, blades = Wk.world_mesh()
    U, S0 = W.U, W.S0
    span = max(w[0] for w in W.WING)
    xs = [W.fus_w(s) + 1.0 for s in np.linspace(min(w[1] for w in W.WING), max(w[2] for w in W.WING), 9)]
    for nc in W.NACELLES: xs.append(abs(nc['x']) + nc.get('r', 1.5) + 0.8)
    xc = float(np.clip(max(xs), 0.33 * span, 0.75 * span))
    le = min(w[1] for w in W.WING) - 0.6; te = max(w[2] for w in W.WING) + 0.6
    tp_le = min(s for s, x in W.TP['out']) - 0.3 if W.TP else 1e9
    zlo = min(w[4] - w[3] for w in W.WING) - 1.0; zhi = max(w[4] + w[3] for w in W.WING) + 1.0
    L = W.LENGTH
    ck_s = max((S0 - np.mean([M.V[i] for i in r['ids']], 0)[1] / U) for r in recs) if recs else 0
    wing_te = max(w[2] for w in W.WING)
    fin_le = min([min(s for s, z in fn['out']) for fn in W.FINS] + ([min(s for s, x in W.TP['out'])] if W.TP else []) + [L])
    lo = max(wing_te + 0.8, min(ck_s + 0.5, fin_le - 0.5)); hi = fin_le - 0.5
    sc = float(np.clip(2.0 / 3.0 * L, lo, hi)) if lo <= hi else hi
    a = types.SimpleNamespace(wing=((xc * U), (S0 - min(te, tp_le)) * U, (S0 - le) * U), zlo=zlo * U, zhi=zhi * U,
                              zmax=None, cut=(S0 - sc) * U, tailless=None)
    if wing_te + 0.3 > sc:
        wle = min(w[1] for w in W.WING) - 0.6
        fw = max(W.fus_w(s) for s in np.linspace(wle, wing_te, 9)) + 0.3
        a.tailless = (fw * U, (S0 - (wing_te + 0.6)) * U, (S0 - wle) * U)
    print('cut: wing |x| %.1f ft, fuselage s %.1f ft of %.1f%s' % (xc, sc, L, ' (tailless: wing stays on C)' if a.tailless else ''))
    return a


if __name__ == '__main__':
    spec, sh, od = sys.argv[1:4]; kinds = sys.argv[4] if len(sys.argv) > 4 else 'ABCD'
    W.load_spec(spec); os.makedirs(od, exist_ok=True)
    a = params()
    base = W.NAME
    pic = os.path.join(od, '_%sW.PIC' % base)
    W.layout(); row0 = W.LAY['prop']
    if len(sys.argv) > 5:                      # the PIC the SH was delivered with
        plane = W.readpic(sys.argv[5]).copy()
    else:
        tmp = os.path.join(od, '_tmp_body.PIC'); W.paint(tmp); plane = W.readpic(tmp).copy(); os.remove(tmp)
    img = plane.copy(); img[row0:row0 + 64, :] = Wk.wreck_block(); W.write_pic(pic, img)
    import shutil; shutil.copy(pic, pic + '.in')
    WS.setup_ready(pic + '.in', base, od, row0, None); os.remove(pic + '.in')
    WS.PIC0[0] = plane
    for k in kinds: print(WS.build_piece(sh, base, k, od, a))

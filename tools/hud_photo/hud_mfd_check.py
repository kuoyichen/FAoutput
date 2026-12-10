# MFD check for cockpit .HUD files (Kuoyi 2026-12-09: no more in-game trial and error for the target-cam bar,
# MFD frame and MFD contents). Reads each .HUD + its art PICs + ~xxx_P frame and checks, for EVERY art set
# (low / H / S, because each resolution uses the palette of its own art):
#   1. TARGET CAM colours = .HUD file bytes 0x4A8/0x4A9/0x4AA (record 0x2A8-0x2AA, FA.EXE 0x521608-0x52160A).
#      Bar (0x43abf1) = the brightest of the three; title/labels (0x43a0f4/0x43a138/0x43a421) use them singly.
#      FAIL if the brightest is not white (min channel < 200; Kuoyi wants a white bar on black). The three
#      indices are shown in the preview (factory often uses idx 0 for 2 and 3).
#   2. Reserved palette 40-60 (radar/RWR colours 40-46, frame grey ramp 47-59, black 60) equal to a factory palette.
#   2b. No see-through holes inside the art (enclosed transparent areas of 20..3000 px).
#   3. MFD frame ~xxx_P (.HUD name 0x475): present, 81x80; interior (the big centre area) must be black in this
#      palette (F6F bug: ~m17_p interior idx 39 = garbage colour in the F6F palette); frame must stand out.
# Writes a preview PNG per HUD (frame + bar + title colours as the game would show them) and a summary.
# usage: python3 hud_mfd_check.py [--png DIR] HUD/F15C.HUD HUD/*.HUD ...   (PICs looked up next to the .HUD,
#        then repo HUD/, then factory_HUD/). Exit code 1 if anything FAILs.
import os, sys, glob, struct
import numpy as np
D = os.path.dirname(os.path.abspath(__file__)); R = os.path.abspath(os.path.join(D, "..", ".."))
REC = 0x200                       # .HUD record starts at file 0x200 (CODE section)
ART = {"low": 0x01, "H": 0x0E, "S": 0x1B}   # record offsets of the art names
PIC_P = 0x275
TC = (0x2A8, 0x2A9, 0x2AA)

def name(d, o):
    return d[REC + o:REC + o + 13].split(b"\0")[0].decode("latin1")

def find(n, here):
    n = n.lower() + ".pic"
    for dd in (here, os.path.join(R, "HUD"), os.path.join(R, "factory_HUD")):
        for f in glob.glob(os.path.join(dd, "*")):
            if os.path.basename(f).lower() == n: return f
    return None

def palette(f):
    d = open(f, "rb").read()
    q, qs = struct.unpack_from("<II", d, 0x12)
    if qs != 192: return None
    return np.round(np.frombuffer(d, np.uint8, 192, q).reshape(64, 3).astype(float) * 255 / 63)

def raw_pic(f):
    d = open(f, "rb").read(); w, h = struct.unpack_from("<II", d, 2); po = struct.unpack_from("<I", d, 0xA)[0]
    return np.frombuffer(d, np.uint8, w * h, po).reshape(h, w), w, h

REFS = [x for x in (palette(f) for f in glob.glob(os.path.join(R, "factory_HUD", "~*S.PIC"))) if x is not None]
def art_holes(f, minpx=20):
    # transparent areas not connected to the art border and smaller than a window = painted detail keyed as
    # background (F35A v1: purple icon above the left MFD showed the world through it). 1-px specks ignored.
    from scipy import ndimage
    sys.path.insert(0, D); import pic
    pp = pic.load(f); t = ~pp["m"]; big = 3000 * pp["w"] * pp["h"] / (2201 * 913); l, k = ndimage.label(t); s = ndimage.sum(t, l, range(1, k + 1))
    b = set(np.unique(np.r_[l[0], l[-1], l[:, 0], l[:, -1]])) - {0}
    return [(int(s[i]),) + tuple(int(v) for v in np.argwhere(l == i + 1).mean(0)[::-1]) for i in range(k) if i + 1 not in b and minpx <= s[i] < big]
lum = lambda c: 0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]

def check(hud, pngdir=None):
    d = open(hud, "rb").read(); here = os.path.dirname(os.path.abspath(hud))
    out, bad = [], False
    def say(level, msg):
        nonlocal bad
        out.append(f"  {level:4} {msg}"); bad |= level == "FAIL"
    tc = [d[REC + o] for o in TC]
    pn = name(d, PIC_P); pf = find(pn, here) if pn else None
    if not pn: say("WARN", "no MFD frame name (0x475) -> game draws no frame")
    elif not pf: say("FAIL", f"MFD frame {pn}.PIC not found")
    pa = None
    if pf:
        pa, w, h = raw_pic(pf)
        if (w, h) != (81, 80): say("FAIL", f"{pn} is {w}x{h}, must be 81x80")
    views = []
    for res, o in ART.items():
        an = name(d, o); af = find(an, here) if an else None
        if not af: say("WARN" if res != "S" else "FAIL", f"{res}: art {an or '(none)'} not found"); continue
        p = palette(af)
        if p is None: say("FAIL", f"{res}: {an} has no 64-colour palette"); continue
        holes = art_holes(af)
        if holes: say("FAIL", f"{res}: {an} has {len(holes)} see-through hole(s) inside the cockpit (px, x, y): {holes[:5]}")
        cols = [p[i] for i in tc]; br = max(range(3), key=lambda k: cols[k].sum())
        bc = cols[br]
        if bc.min() < 200: say("FAIL", f"{res}: TARGET CAM bar = idx {tc[br]} {bc.astype(int).tolist()} not white (set 0x4A8-0x4AA to a white idx)")
        dv = np.min([np.abs(p[40:61] - r[40:61]).max(1) for r in REFS], 0)   # vs any factory palette
        if dv.max() > 8: say("WARN", f"{res}: reserved idx {[40 + int(i) for i in np.where(dv > 8)[0]]} differ from every factory palette (max {int(dv.max())}/255)")
        if pa is not None:
            u, n = np.unique(pa[10:70, 10:71], return_counts=True); ii = int(u[n.argmax()])
            ic = p[ii]
            if ic.max() > 40: say("FAIL", f"{res}: MFD interior idx {ii} = {ic.astype(int).tolist()} in this palette, must be black")
            fr = pa != ii; fl = np.array([lum(p[i]) for i in pa[fr]])
            if fl.mean() < 40: say("FAIL", f"{res}: MFD frame too dark (mean lum {fl.mean():.0f})")
            sat = np.array([p[i].max() - p[i].min() for i in pa[fr]])
            if sat.mean() > 60: say("WARN", f"{res}: MFD frame very coloured (mean saturation {sat.mean():.0f}), check the preview")
            views.append((res, p, ii, bc, cols, br))
    if pngdir and views:
        import cv2
        tiles = []
        for res, p, ii, bc, cols, br in views:
            img = p[pa].astype(np.uint8)                      # frame as drawn
            img = cv2.resize(img, None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST)
            ys, xs = np.where(pa == ii); y0, y1, x0, x1 = ys.min() * 4, ys.max() * 4 + 4, xs.min() * 4, xs.max() * 4 + 4
            cv2.rectangle(img, (x1 - 22, y0 + 40), (x1 - 10, y1 - 10), bc.tolist(), -1)   # damage bar (brightest)
            for k, c in enumerate(cols):
                cv2.putText(img, f"#{k+1} idx {tc[k]}" + (" (bar)" if k == br else ""), (x0 + 8, y0 + 22 + 26 * k), cv2.FONT_HERSHEY_SIMPLEX, 0.6, c.tolist(), 1, cv2.LINE_AA)
            lab = np.full((24, img.shape[1], 3), 255, np.uint8); cv2.putText(lab, res, (6, 17), cv2.FONT_HERSHEY_SIMPLEX, 0.55, (0, 0, 0), 1)
            tiles += [np.vstack([lab, img]), np.full((344, 8, 3), 255, np.uint8)]
        os.makedirs(pngdir, exist_ok=True)
        cv2.imwrite(os.path.join(pngdir, os.path.basename(hud)[:-4] + "_mfd.png"), np.hstack(tiles)[..., ::-1])
    return bad, out, tc, pn

if __name__ == "__main__":
    a = sys.argv[1:]; png = None
    if a[:1] == ["--png"]: png, a = a[1], a[2:]
    nbad = 0
    for h in a:
        bad, out, tc, pn = check(h, png)
        print(f"{'FAIL' if bad else 'OK  '} {os.path.basename(h)}  target-cam idx {tc}  frame {pn}"); [print(x) for x in out]
        nbad += bad
    sys.exit(1 if nbad else 0)

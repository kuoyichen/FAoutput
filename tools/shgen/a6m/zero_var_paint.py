"""zero_var_paint.py 32|52 _ZERO21.PIC OUT.PIC [png]: ZERO32 / ZERO52 skin (Kuoyi 2026-12-16).
Same planar blocks as ZERO21 (zero_paint.py, rows 443..952 of _ZERO21.PIC), repainted from the reference profiles:
dark green upper / grey under (A6M3 Model 32 Tainan Ku "94-180", A6M5 Model 52 381st Ku "81-161"), black cowling,
hinomaru with a white rim on the fuselage, plain on the wings, yellow IFF strips on the inner leading edges, same
panel lines as ZERO21_3 (drawn darker on the green), no red band, no tail code (Kuoyi rule: no tail text unless asked).
The SH UVs are unchanged, so _ZERO21's stock rows (cockpit, prop, gear...) are kept as they are."""
import sys, os, numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
sys.argv, ARGS = sys.argv[:1], sys.argv[1:]
import zero_paint as Z
import a6m_build as B
import ww2_insignia as INS

ver, src, out = ARGS[:3]
DGN, GRY, YEL, WHT, BLK, BLK_D = 110, 155, 187, 144, 159, 160
GRY_L = 154
SEN = -1


def dk(c, k): e = (c // 16) * 16 + 15; return min(e, c + k)


def seam(c, s):
    """map a zero_paint seam colour onto base colour c"""
    if s == SEN: return c
    if s == Z.COWL_SEAM: return s
    if s == Z.LINE: return dk(c, 2) if c != GRY else 152
    if s == Z.FAINT: return dk(c, 1) if c != GRY else 151
    if s == Z.GREY_D: return dk(c, 1)
    return s


def zdem(fw):                          # green / grey line on the fuselage side (low at the wing, rising to the tail)
    return -3.0 + max(0.0, -fw) * 0.09


def paint(px, R):
    rng = np.random.default_rng(int(ver))
    def skin(c): r = rng.random(); return c if r < 0.8 else (c - 1 if r < 0.9 else c + 1)
    def black(): return BLK if rng.random() < 0.9 else BLK_D
    Cw = dict(red=Z.RED, red_d=Z.RED_D, white=WHT)
    def colour(kind, x, fw, z):
        if kind in ('top', 'bottom'):
            ax = abs(x); base = DGN if kind == 'top' else GRY
            c = skin(base)
            if Z.COWL_REAR < fw < Z.COWL_FRONT + 6 and ax < 7: return seam(black(), Z.seam_plan(kind, x, fw, SEN))
            if (fw < Z.ELEV_HINGE and ax > 4) or abs(fw - Z.ELEV_HINGE) < 0.3 and ax > 4:
                c = dk(base, 1) if abs(fw - Z.ELEV_HINGE) < 0.3 else c
            c = seam(c, Z.seam_plan(kind, x, fw, SEN))
            if 7.0 < ax < 30.0 and Z.wing_le(ax) - 1.6 < fw < Z.wing_le(ax) + 1.0: c = YEL       # IFF strip
            h = INS.hinomaru(ax - Z.WING_H[0], fw - Z.WING_H[1], Z.WING_H[2], edge=0.35, C=Cw)
            if h is not None: c = h
            if kind == 'top' and 6.5 < ax < 7.0 and -6 < fw < 14: c = dk(DGN, 2)
            return c
        if kind == 'side':
            if Z.COWL_REAR < fw < Z.COWL_FRONT + 6:
                c = black()
                if abs(fw - Z.COWL_REAR) < 0.25: c = BLK_D
                return seam(c, Z.seam_side(fw, z, SEN))
            base = DGN if z > zdem(fw) else GRY
            c = skin(base)
            if abs(fw - Z.RUD_HINGE) < 0.3 and z > 4: c = dk(base, 2)
            for fr in (-5.0, -29.0, -36.0):
                if abs(fw - fr) < 0.26 and z < 8: c = dk(base, 2) if base == DGN else 152
            c = seam(c, Z.seam_side(fw, z, SEN))
            h = INS.hinomaru(fw - Z.FUS_H[0], z - Z.FUS_H[1], Z.FUS_H[2], edge=0.35, white=0.55, C=Cw)
            if h is not None: c = h
            return c
        if kind == 'front': return skin(DGN if z > -1.0 else GRY)
        return black()
    return Z.PL.paint(px, R, colour)


d, px = B.read_px(src)
assert px.shape[0] == 953, px.shape
R = Z.regions(443)
q = paint(px[:443].copy(), R)
B.write_px(out, q, d)
if len(ARGS) > 3:
    from PIL import Image
    pal = None
    Image.fromarray(q).save(ARGS[3])
print('wrote', out, q.shape)

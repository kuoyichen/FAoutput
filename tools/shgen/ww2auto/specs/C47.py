# Douglas C-47 Skytrain, D-Day paratrooper transport (Kuoyi 2026-12-31: "建立C-47 使用DC-3 SH ... 只改塗裝").
# Geometry = the DC3 spec unchanged (the delivered C47.SH is the finished repo SH/DC3.SH with only its texture name
# changed to _C47.PIC, see tools/shgen/c47/c47_build.py); this spec only repaints the planar PIC blocks.
# Livery from Kuoyi's C-47 3-view + texture sheet (2026-12-31): olive drab (brownish, palette 94) upper / sides,
# neutral grey under, D-Day invasion stripes (5 white/black) on both wings outboard of the nacelles and round the rear
# fuselage, 1943 star-and-bar with dark blue surround (fuselage sides centred on the stripes, wings upper LEFT /
# lower RIGHT like the 3-view and USAAF practice), light grey codes "J8" ahead of the cabin windows and "B" on the fin,
# six square cabin windows, cargo door outline on the left side, black props with yellow tips.
_DC3 = os.path.join(os.path.dirname(os.path.abspath(sys.argv[1])), 'DC3.py')   # run as: ww2auto.py specs/C47.py
exec(compile(open(_DC3).read(), _DC3, 'exec'), globals())
NAME = BASE = 'C47'
POLISH_BASE = None              # painted, not natural metal

OD, ODS, GREY, GREYS, WHT, BLK, LTG, CKG = 94, 95, 154, 155, 144, 159, 149, 158
STAR_C = dict(blue=143, white=144)
STRIPES_FUS = (40.0, 49.5)      # 5 x 1.9 ft just ahead of the tailplane
STRIPES_WING = (13.5, 24.0)     # 5 x 2.1 ft outboard of the nacelles
WINDOWS = [17.0 + 3.3 * i for i in range(6)]
DOOR = (35.0, 38.6, 1.2, 6.0)   # left side cargo door outline (s0, s1, z0, z1)


def _stripe(t, t0, t1):
    if not (t0 <= t < t1): return None
    return WHT if int((t - t0) / ((t1 - t0) / 5)) % 2 == 0 else BLK


def _belly(s, z):
    zt, zb = fus_zt(s), fus_zb(s)
    return z < zb + 0.18 * (zt - zb)


def _side(s, z, left):
    c = _cockpit(s, z)
    if c is not None: return c
    nac = abs(z - NAC_Z) < 2.5 and 9.6 < s < 25.1 and z < 1.6
    if nac:
        if s < 10.6: return BLK                                      # spinners
        return GREY if z < NAC_Z - 1.2 else OD
    if s > 51.0 and z > 7.4:                                         # fin + rudder: "B"
        if text_at('B', (s - 60.4) if left else (60.4 - s), z - 12.0, 2.8, edge=0) == 1: return LTG
        return ODS if on(s, 59.4, 0.08) else OD
    st = _stripe(s, *STRIPES_FUS)
    zm = (fus_zt(44.75) + fus_zb(44.75)) / 2
    c = INS.us_star(s - 44.75, z - zm, 2.0, '1943', STAR_C)
    if c is not None: return c
    if st is not None: return st
    if 6.0 < s < 36.0 and 4.4 < z < 5.5 and any(abs(s - w) < 0.5 for w in WINDOWS): return CKG   # cabin windows
    if text_at('J8', (s - 10.6) if left else (10.6 - s), z - 3.2, 3.0, edge=0) == 1: return LTG
    base = GREY if _belly(s, z) else OD
    if left:                                                          # cargo door outline
        s0, s1, z0, z1 = DOOR
        if (s0 - 0.08 <= s <= s1 + 0.08 and z0 - 0.08 <= z <= z1 + 0.08 and
                (on(s, s0, 0.08) or on(s, s1, 0.08) or on(z, z0, 0.08) or on(z, z1, 0.08))): return seam_col(base, 'L')
    k = 'F' if any(on(s, p, 0.08) for p in (7.6, 11.6, 24.4, 37.2, 50.1)) else None
    return seam_col(base, k)


def _top(s, x, bottom):
    a = abs(x)
    base = GREY if bottom else OD
    on_fus = a < fus_w(s) + 0.15
    if abs(a - NAC_X) < 1.0 and 9.6 <= s < 10.6: return BLK          # spinners
    if on_fus and not bottom and 3.4 < s < 4.3 and a < 0.75 * fus_w(s):   # windscreen
        return OD if a < 0.15 or s > 4.15 else CKG
    if on_fus:
        st = _stripe(s, *STRIPES_FUS)
        if st is not None: return st
        return seam_col(base, 'F' if any(on(s, p, 0.08) for p in (24.4, 37.2, 50.1)) else None)
    if s > 52.0:                                                      # tailplane
        return seam_col(base, 'L' if on(s, 62.3, 0.09) and a > 0.5 else None)
    if abs(a - NAC_X) < 2.6 and s < 25.1 and s < chord_s(a, 0.0) + 0.7: return seam_col(base, None)   # nacelle
    st = _stripe(a, *STRIPES_WING)
    if st is not None: return st
    if (x < 0) != bottom:                                             # star upper LEFT, lower RIGHT
        c = INS.us_star(a - 36.0, chord_s(36.0, 0.42) - s, 2.3, '1943', STAR_C)
        if c is not None: return c
    return seam_col(base, seam_wing_generic(s, a, bottom, panels=(16.7, 35.9)))


def PAINT(kind, s, a, left):
    if kind[0] in 'RL':
        c = _side(s, a, left)
        if kind[1] == '1' and c == OD: c = OD - 1                     # paint() darkens lower-facing sides by one step;
        return c                                                      # keep the olive (95 is near black)
    return _top(s, a, kind == 'B')

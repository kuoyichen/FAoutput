"""WWII period markings for planar skins (skill/FA_WW2_aircraft.MD, Kuoyi rule 7: drop FA's generic national insignia
faces and paint the period marking).  Every marking is a pure function of the texel's position in the marking's own
plane, so it comes out as a true circle / straight bar whatever the block scale:

    c = hinomaru(a, b, r)            a = across (right), b = along the marking's "up" (forward on a wing, up on a side)
    if c is not None: colour = c     both in the same units as r (SH units or feet), measured from the centre

Returns a palette index or None (= keep the skin).  Colours are FA GLOBAL palette indices (PIC/PALETTE.PAL); pass
C=dict(...) to override.  Textured faces are lit along the palette ramps: red 177/176 (179 shows orange), white 144,
black 159, yellow 187, blue 141/142 (blue-grey ramp 128-143), green 166.

Markings
  hinomaru(a, b, r, edge=0.35, white=0)        Japan: red disc, darker rim `edge` wide, optional white border
  balkenkreuz(a, b, H, style='early'|'late')   Germany: early = black cross, white arms, black thin edge (BF109F4);
                                               late (1943-45) = outline only (white L-shaped edges, no black fill)
  us_star(a, b, r, era)                        USA, r = blue disc radius; era '1941' (red centre), '1942', '1943r'
                                               (bars + red surround, Jun-Sep 1943), '1943' (bars + blue surround)
  raf_roundel(a, b, r, kind)                   UK, r = outer radius; kind 'A' 1:3:5, 'A1' 1:3:5:7, 'B' 2:5,
                                               'C' 3:4:8, 'C1' 3:4:8:9 (diameter ratios, red centre outward)
  raf_fin_flash(a, b, w, h, kind='1942')       UK fin flash: '1940' red/white/blue 8:8:8, '1942' 11:2:11 (red forward)
  red_star(a, b, r, white=0)                   USSR red star, optional white outline
  band(t, t0, t1, col='yellow')                ID band along one coordinate (yellow wing LE / fuselage bands, RC5 style)
  invasion_stripes(t, t0, w, n=5)              D-Day stripes: n stripes of width w from t0, white/black alternate
Preview sheet: python3 ww2_insignia.py out.png"""
import math
import numpy as np

C0 = dict(red=177, red_d=176, white=144, black=159, yellow=187, blue=141, blue_d=142, green=166)


def _c(C, k): return (C or C0).get(k, C0[k])


_STAR = {}


def _star(a, b, R, inner=0.381966):
    """point inside a regular five-pointed star of circumradius R, one point straight up (+b) (even-odd test on the
    10-corner outline)."""
    if math.hypot(a, b) > R: return False
    if inner not in _STAR:
        _STAR[inner] = [((inner if k % 2 else 1.0) * math.sin(k * math.pi / 5), (inner if k % 2 else 1.0) * math.cos(k * math.pi / 5))
                        for k in range(10)]
    x, y = a / R, b / R; inside = False; P = _STAR[inner]
    for k in range(10):
        (x1, y1), (x2, y2) = P[k], P[(k + 1) % 10]
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1): inside = not inside
    return inside


def hinomaru(a, b, r, edge=0.35, white=0.0, C=None):
    d = np.hypot(a, b)
    if d < r: return _c(C, 'red') if d < r - edge else _c(C, 'red_d')
    if white and d < r + white: return _c(C, 'white')
    return None


def balkenkreuz(a, b, H, style='early', C=None):
    """H = half size (arm length from the centre).  early: 2 black core 0.19H, white 0.37H, thin black edge 0.42H
    (same proportions as BF109F4).  late: only the white outline (0.19H..0.30H), the skin shows inside."""
    a, b = abs(a), abs(b)
    def inc(w, L): return (a <= w and b <= L) or (b <= w and a <= L)
    if style == 'late':
        if inc(0.19 * H, H * 0.86): return None            # skin shows through the open cross
        if inc(0.30 * H, H): return _c(C, 'white')
        return None
    if inc(0.19 * H, H): return _c(C, 'black')
    if inc(0.37 * H, H): return _c(C, 'white')
    if inc(0.42 * H, H): return _c(C, 'black')
    return None


def us_star(a, b, r, era='1943', C=None):
    """r = radius of the blue disc; the white star's points touch it.  1943 bars: 1 r long beyond the disc, 1/2 r
    high, top edge level with the star's side points; surround 1/8 r (red Jun-Sep 1943, then blue)."""
    s = 1 / 8 * r
    if era == '1947':                     # USAF Jan 1947: 1943 star-and-bar + red stripe in the middle third of each bar
        top = r * math.sin(math.radians(18)); bot = top - 0.5 * r
        if r < abs(a) <= 2 * r and math.hypot(a, b) > r and bot + r / 6 <= b <= top - r / 6: return _c(C, 'red')
        era = '1943'
    if era in ('1943', '1943r'):
        sur = _c(C, 'red') if era == '1943r' else _c(C, 'blue')
        top = r * math.sin(math.radians(18)); bot = top - 0.5 * r
        inbar = abs(a) <= 2 * r and bot <= b <= top
        indisc = math.hypot(a, b) <= r
        if indisc and _star(a, b, r): return _c(C, 'white')
        if indisc: return _c(C, 'blue')
        if inbar: return _c(C, 'white')
        if math.hypot(a, b) <= r + s or (abs(a) <= 2 * r + s and bot - s <= b <= top + s): return sur
        return None
    if math.hypot(a, b) > r: return None
    if era == '1941' and math.hypot(a, b) <= 0.381966 * r * 0.8: return _c(C, 'red')
    return _c(C, 'white') if _star(a, b, r) else _c(C, 'blue')


RAF = {'A': (('red', 1), ('white', 3), ('blue', 5)), 'A1': (('red', 1), ('white', 3), ('blue', 5), ('yellow', 7)),
       'B': (('red', 2), ('blue', 5)), 'C': (('red', 3), ('white', 4), ('blue', 8)),
       'C1': (('red', 3), ('white', 4), ('blue', 8), ('yellow', 9))}


def raf_roundel(a, b, r, kind='A1', C=None):
    rings = RAF[kind]; d = math.hypot(a, b) / r * rings[-1][1]
    for col, k in rings:
        if d <= k: return _c(C, col)
    return None


def raf_fin_flash(a, b, w, h, kind='1942', C=None):
    """a = aft from the front edge (0..w), b = up from the bottom (0..h): red forward, then white, blue aft."""
    if not (0 <= a <= w and 0 <= b <= h): return None
    p = (8, 8, 8) if kind == '1940' else (11, 2, 11)
    t = a / w * sum(p)
    return _c(C, 'red') if t < p[0] else _c(C, 'white') if t < p[0] + p[1] else _c(C, 'blue')


def red_star(a, b, r, white=0.0, C=None):
    if _star(a, b, r): return _c(C, 'red')
    if white and _star(a, b, r + white * 2.6): return _c(C, 'white')
    return None


def band(t, t0, t1, col='yellow', C=None):
    return _c(C, col) if min(t0, t1) <= t <= max(t0, t1) else None


def invasion_stripes(t, t0, w, n=5, C=None):
    """t0 = start of the first (white) stripe, stripes run toward +t; white, black, white, black, white."""
    k = (t - t0) / w
    if 0 <= k < n: return _c(C, 'white') if int(k) % 2 == 0 else _c(C, 'black')
    return None


def sheet(path, px_per=40):
    """preview PNG of every marking in the FA palette (also used as a self-test)."""
    import os
    from PIL import Image
    pal = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', '..', 'PIC', 'PALETTE.PAL'), 'rb').read()[:768]
    items = [('hinomaru', lambda a, b: hinomaru(a, b, 1.0, edge=0.04)),
             ('hinomaru + white', lambda a, b: hinomaru(a, b, 0.85, edge=0.04, white=0.15)),
             ('Balkenkreuz early', lambda a, b: balkenkreuz(a, b, 1.0)),
             ('Balkenkreuz late', lambda a, b: balkenkreuz(a, b, 1.0, 'late')),
             ('US 1941', lambda a, b: us_star(a, b, 1.0, '1941')), ('US 1942', lambda a, b: us_star(a, b, 1.0, '1942')),
             ('US Jun-Sep 1943', lambda a, b: us_star(a * 2.2, b * 2.2, 1.0, '1943r')),
             ('US 1943-', lambda a, b: us_star(a * 2.2, b * 2.2, 1.0, '1943')),
             ('RAF A', lambda a, b: raf_roundel(a, b, 1.0, 'A')), ('RAF A1', lambda a, b: raf_roundel(a, b, 1.0, 'A1')),
             ('RAF B', lambda a, b: raf_roundel(a, b, 1.0, 'B')), ('RAF C', lambda a, b: raf_roundel(a, b, 1.0, 'C')),
             ('RAF C1', lambda a, b: raf_roundel(a, b, 1.0, 'C1')),
             ('fin flash 1942', lambda a, b: raf_fin_flash(a + 0.8, b + 1.0, 1.6, 2.0)),
             ('red star', lambda a, b: red_star(a, b, 0.9, white=0.05)),
             ('invasion stripes', lambda a, b: invasion_stripes(a, -1.0, 0.4)),
             ('yellow band', lambda a, b: band(a, -0.3, 0.3))]
    S = int(2.4 * px_per); cols = 6; rows = (len(items) + cols - 1) // cols
    im = Image.new('RGB', (cols * S, rows * (S + 14)), (110, 110, 110))
    from PIL import ImageDraw
    dr = ImageDraw.Draw(im)
    for k, (name, fn) in enumerate(items):
        ox, oy = (k % cols) * S, (k // cols) * (S + 14)
        for y in range(S):
            for x in range(S):
                a = (x + 0.5 - S / 2) / px_per; b = -(y + 0.5 - S / 2) / px_per
                c = fn(a, b)
                if c is not None: im.putpixel((ox + x, oy + y), tuple(min(255, v * 4) for v in pal[3 * c:3 * c + 3]))
        dr.text((ox + 4, oy + S), name, fill=(255, 255, 255))
    im.save(path)


if __name__ == '__main__':
    import sys
    sheet(sys.argv[1] if len(sys.argv) > 1 else 'insignia.png')

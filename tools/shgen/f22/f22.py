#!/usr/bin/env python3
"""F-22 production build: outline (f22_outline) -> grow CODE -> 3D gear (f22_gear) -> AB flame (f22_ab) -> underwing stores (f22_stores).
Usage (sources = the factory files kept in tools/shgen/f22/stock/; SH/ and PIC/ now hold the release builds):
       python3 f22.py stock/ATF.SH stock/_ATF.PIC ATF.SH _ATF.PIC --nobadge   (game F-22, camo; Release #19 ATF.SH)
       python3 f22.py stock/F22.SH stock/_F22.PIC F22.SH _F22.PIC --nocamo    (black/white F22.SH; Release #19)
       add --aileron for moving ailerons (f22_aileron, F22_27 test), --movestab for stabilators that pitch with the G (f22_stabmove, F22_23 test)
"""
import os, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..'))
import f22_outline, f22_gear, f22_ab, f22_stores, f22_camo, f22_vapor, f22_badge, f22_stab, f22_wingtip, f22_stabmove, f22_aileron
from f18g_growler import grow_vas
from sh_subdivide import pe_sections

GROW = 0x3000


def build(src, pb, camo=True, vapor='cloud', badge=True, movestab=False, aileron=False):
    tmp = tempfile.mktemp(suffix='.SH')
    f22_outline.main(src, tmp); d = open(tmp, 'rb').read(); os.remove(tmp)
    d = f22_wingtip.wingtip(d)                         # clipped aft wingtip + flaperon TE on the cut (F22_20 / ATF_14)
    d = grow_vas(d, GROW)
    d = f22_gear.add_gear(d, pb)
    d = f22_ab.add_ab(d, pb)
    d = f22_stores.make(d)
    d = f22_gear.gear_order(d)
    if camo:                                           # ATF only; F22.SH keeps its stock black/white scheme
        d = f22_camo.camo(grow_vas(d, 0x1000), pb)    # camo block (~3.8 KB) needs more CODE VA room
    d = f22_stab.stab(d)                               # 5-sided production stabilators (F22_19 / ATF_13)
    if vapor:                                          # high-G vapour over the wing roots: 'cloud' (F22_5/6), 'puffs' = FA white smoke puffs (F22_8), 'clear' = Sidewinder smoke (F22_9)
        if vapor == 'puffs': d = f22_vapor.add_smoke(grow_vas(d, 0x1000))                         # F22_8
        elif vapor == 'clear': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.SIDEWINDER)  # F22_9
        elif vapor == 'puffs2': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.NO_PULL)    # F22_10
        elif vapor == 'clear2': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.NO_PULL, **f22_vapor.SIDEWINDER)  # F22_11
        elif vapor == 'puffs3': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.DYN)       # F22_12
        elif vapor == 'clear3': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.DYN, **f22_vapor.SIDEWINDER)  # F22_13
        elif vapor == 'puffs4': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.SPREADING)  # F22_14
        elif vapor == 'clear4': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.SPREADING, **f22_vapor.SIDEWINDER)  # F22_15
        elif vapor == 'puffs5': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.MAIN_ONLY)  # F22_16
        elif vapor == 'clear5': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.MAIN_ONLY, **f22_vapor.SIDEWINDER)  # F22_17
        elif vapor == 'demo': d = f22_vapor.add_smoke(grow_vas(d, 0x1000), **f22_vapor.DEMO)       # F22_T
        else: d = f22_vapor.add_vapor(grow_vas(d, 0x2000), pb, style=vapor)
    if badge: d = f22_badge.badge(d)                  # F22_18: smaller nose badge, flat on the nose side
    if aileron: d = f22_aileron.aileron(d)            # F22_27 test: inboard flaperons only, outboard ailerons roll with the stick
    if movestab: d = f22_stabmove.stabmove(d)         # F22_23 test: stabilators pitch with the G (pilot's pitch input)
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert code['va'] + code['vs'] <= nxt, 'CODE overlaps .idata'
    assert len(d) < 65536
    return d


if __name__ == '__main__':
    src, psrc, dst, pdst = sys.argv[1:5]
    f22_aileron.RATE_ALL = '--rateall' in sys.argv
    f22_stabmove.AUTO_TV = '--autotv' in sys.argv     # F22_34 test: pulling the stick switches FA's pitch TV on
    f22_stabmove.TV_DEAD = next((int(a.split('=')[1]) for a in sys.argv if a.startswith('--tvdead=')), 0)
    f22_stabmove.TV_SIGN = -1 if '--tvneg' in sys.argv else 1   # check build: player ailerons follow the roll rate too
    pb = bytearray(open(psrc, 'rb').read())
    vap = next((a.split('=')[1] for a in sys.argv if a.startswith('--vapor=')), 'clear5')
    out = build(src, pb, camo='--nocamo' not in sys.argv, vapor=None if vap == 'none' else vap,
                badge='--nobadge' not in sys.argv, movestab='--movestab' in sys.argv,
                aileron='--aileron' in sys.argv)
    open(dst, 'wb').write(out); open(pdst, 'wb').write(pb)
    print('wrote', dst, len(out))

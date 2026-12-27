#!/usr/bin/env python3
"""A-6 parked wing fold (Kuoyi 2026-12-27 "做折翼", after A6_5): tools/shgen/a7/a7_fold.py with the A-6 settings
(the a7 fold itself came from the 2026-12-22 A-6A work fold a6a_fold.py, same stock A6 byte layout).  Run AFTER
a6_stores.py, then stable_part/fold_static.py, a6_ctl.py and a6_lodsel.py (build3.sh).

The A-6 wing (semi-span 78) is two big textured quads per surface from the root (x 15) to the tip (x 69..78); the real
fold line is at about half span, just outboard of the outer pylons, so the hinge is |x| = H 38 (hp5 pylon x 36..37),
parallel to the centreline at the wing top surface (UH 4).  The panels fold up about 105 deg (a little past vertical).
Stock sub-shapes: flap-up subs go into the panels, flap-down subs keep only their inboard piece, the closed wingtip
speed brake AND the open one go into the panels, chosen there by the stock brake test (A6_7; A6_6 dropped the open one).
No ailerons on the A-6 (roll = wing-top spoilers in a6_ctl.py, kept inboard of the hinge).
Usage: python3 a6_fold.py in.SH out.SH [--folded]"""
import os, sys
sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'a7')]
import a7_fold as F

F.H = int(os.environ.get('A6_H', 38))
F.UH = 4
F.FOLD_DEG = float(os.environ.get('A6_FOLD', 105))
F.FOLD = round(F.FOLD_DEG * 65536 / 360)
F.AGL_MAX = 40 * 256          # generous: the gear-down + |speed| < 1 ft/s tests decide
F.HSLOT = 430                 # free: main 0..320, subs 349..424, stores 480+, parts 580+
F.FLAP_UP = (0x41ad, 0x42b4)  # stock A6 sub 82 offsets (unchanged by linefix / gear / stores)
F.FLAP_DN = (0x4226, 0x432d)
F.TIP_CLOSED, F.TIP_OPEN = (0x4655,), (0x4502,)
F.SUB_KIND = {**{a: 'up' for a in F.FLAP_UP}, **{a: 'dn' for a in F.FLAP_DN},
              **{a: 'tc' for a in F.TIP_CLOSED}, **{a: 'to' for a in F.TIP_OPEN}}
F.ALT_UP = 2
F.ALT = (0x3822, 1)           # Kuoyi 2026-12-27 "翼端煞車片怎麼沒了": the panels keep both wingtip speed-brake subs and
                              # pick one with the stock test (F0 at 0x3822: word [_PLbrake] == 1 -> open)
F.AIL_H = {}
_split = F.ail_split
F.ail_split = lambda poly, s: [poly] if not F.AIL_H else _split(poly, s)

if __name__ == '__main__':
    F.main()

# A-7 Corsair II: stock A7.SH fitted to the line drawing (A7_1)

Point-only edit of the factory A7.SH (no new faces, same size, same texture/PT/shadow/wrecks).
Line drawing scale 2.09 px per SH unit, nose tip fwd 69, side-view row 281 = up 0.

- `morph_a7.py`  vertex map: fuselage station tables (height/width per station, wing-root TE ring moved aft),
  wing / stab planform remap (LE/TE per span), fin remap (height 43 -> 32, curved LE). Far LOD and gear parts kept.
- `tjfix.py`     keeps stock T-junctions closed after the morph (fixes the left-wing crack, which stock also had).
- `final_a7.py`  F2 bbox, CE wing tips, 6C view tests, BSP plane refit.
- `core.cjs` = sh_editor_core.js with the extra exports the scripts use.
- `build.sh OUT` runs everything in /tmp/a7 (needs A7.SH, v.json from vexp.cjs, f.json/f0.json from fexp/fexp0, ref.png = the line drawing,
  plus shlib.py/sh_scale2.py/sh_subdivide.py from tools/shgen/a6m and tools/shgen).

## A7_2 = Kuoyi's own A7 edit + follow-up (2026-12-26)
Kuoyi hand-edited LOD0 of stock A7.SH (body above the belly 2 lower, shorter fin). A7_1 dropped.
- `kdisp.py` displacement field stock -> his edit; `fix_k.py` moves the parts he left behind
  (rudder deflected L/R bufs 1/2, speed brake 4/5, flap-down 6/8, exhaust 17) and LOD1 by it. Culling/BSP planes NOT refit
  (refit by face match made gaps at grazing views; his file renders clean as is).
- `sweep.py A B out.png [n]` FA-render diff sweep (VV='{"_PLrudder":1,...}' env for control states); `zpaint.py` painter vs z-buffer probe.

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

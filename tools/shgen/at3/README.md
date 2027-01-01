# AT-3 Tzu Chung (AT3A) skin re-texture

Kuoyi 2026-12-26: he built AT3A.SH by hand from the Hawk 100 (HAWK.SH). The shape is fine, but stretching the faces
scrambled the Hawk texture. Ask: put the paint back in the right places from his Thunder Tigers (雷虎小組) 6-view
(`src/AT3A_6view.png`), keep the cockpit and canopy as they are.

`sh build.sh OUT.SH OUT.PIC` reproduces AT3A_1 byte-identically from `src/` (Kuoyi's originals).

`at3_paint.py` (planar skin, skill/FA_skin_retexture.MD, done IN PLACE: same SH size, only UV bytes / face colours / flags change):
- every LOD0 textured skin face gets new UVs on planar charts: top / bottom (mirrored |x|, symmetric paint),
  right side, left side (separate, so "2103" and the fin badge read correctly on both sides), split into
  fuselage / stab / fin charts. Fuselage faces whose normal is >= 0.45 sideways use the side charts.
- u8-UV faces must stay in PIC rows < 256: the charts there are packed at the largest density that fits (1.75 texels per unit);
  u16-UV faces (wing) get 3 texels per unit below. PIC 256 x 642 (< 1024 rows).
- texels are painted by sampling the drawing (3x3 supersampling, nearest of 8 colour classes):
  fuselage by fwd landmarks (nose tip 80, windscreen 55, canopy rear 10, nacelle rear -17, nozzle -47, tail -56),
  wing / stab / fin by normalised planform (span + chord fraction, planforms measured from the mesh) so the swoosh
  follows the model's own wing.
- kept (texels moved as whole rectangles, UVs shifted): cockpit, canopy glass, pilots, gear (col 0), intake fronts +
  cockpit black (159), nozzle (157), underwing pylons (150 / 0x6ED). E0 insignia faces untouched.
- untextured faces (nose cone tip, LOD1 / LOD2) get the drawing's flat colour; Gouraud flag 0x02 cleared.
- colours: white 144, seam 147, black 159, red 177 (top / bottom) / 178 (sides), blue 170, yellow 187.
  FA lights top surfaces strongly at noon (red shows orange, blue light blue, as with every FA texture).

## AT3A_2 (Kuoyi 2026-12-26 on AT3A_1)
- "2103" sat on the engine nozzles: moved aft onto the flat rear-fuselage sides (centre fwd -33) by moving the digits
  inside the drawing before sampling (`DIGITS`, `move_digits`).
- the two engine nozzles are back: the nacelle rear caps 0x1ED8 / 0x203C use the Hawk PIC's orange nozzle ellipse.
  core.cjs (fexp) misses 19 FC records of this SH; `extra_faces()` now reads them with the walker: cockpit / nozzle art
  keeps its texels (moved with the other kept art), 5 stray skin slivers point at a white patch. (AT3A_1 had painted
  chart texels over the art those missed faces still used.)
- belly red/blue chevron moved 6 units aft (`BELLY_SHIFT`, bottom view fuselage only).
- the white strip along the fin root / dorsal fillet is dark blue (`FINBASE`: fwd -47..-22, side up 8.5..13, top |x| <= 2.5).

## AT3A_3 (draw order, normals, twisted faces) - `sh build3.sh OUT.SH OUT.PIC`

Kuoyi moved the Hawk 100 (SH/BAHA.SH) points by hand; normals, F6 vertex normals and draw-order planes were still the Hawk's.
- `zorder/zo.py SH` - FA painter order (tools/sh_flow.js order + stored-normal culling) vs a z-buffer over 84 views;
  prints wrongly painted pixel totals and face pairs. `zorder/lca.py` maps pairs to the deciding node; `zorder/zview.py` = labelled z-buffer render.
- Geometry (`zorder/movev.cjs`): the wing-root top points sat 4 units inside the widened fuselage (Hawk x 8 vs AT-3 side x 12) and the
  stab trailing-edge root (fwd -50) cut through the rudder: moved onto the fuselage surface / hinge line (11 points, hidden areas only).
- `zorder/renorm_from_base.cjs BAHA.SH EDIT.SH OUT` - every FC normal + plane point and F6 normal touching a moved point,
  parsing the base SH (whose normals still match) so no face is lost (core.cjs drops faces whose stored normal disagrees).
- `zorder/tail.py`, `tail2.py` - stabs (up 9) cross the rudder (up -2..23): nested 6C nodes order rear fuselage / rudder / stabs by eye side,
  height and fore-aft; enclosed chine faces 0x22E4 / 0x25F7 skipped, their bytes reused.
- `zorder/planes.json` - 13 refitted planes (wing/body tilted plane, 0x22CF = chine plane, 11 found by `zorder/opt.py`, greedy search vs zo.py).
Result (wrong pixels, gear up, 60 / 150 units): Hawk stock 24,166 / 2,460; AT3A_2 271,285 / 46,195; AT3A_3 27,335 / 3,633.
Twist: 10 faces 0.35-0.68 units off plane (integer rounding, Hawk-like); crash-check list 33 (stock Hawk 31, mostly far LODs), not changed.

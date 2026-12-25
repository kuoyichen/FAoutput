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

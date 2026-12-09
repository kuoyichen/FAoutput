# FA aircraft skin re-texture ("貼圖重製") — standard method

Kuoyi's standard for every new or reworked aircraft (2026-12-10, after ZERO21_3):
1. First tune the 3D faces (shape, overlay, gaps, moving parts).
2. When Kuoyi says **"貼圖重製"** (redo the texture), redo the whole skin like ZERO21_3 from the reference image he gives
   (usually a 3-view with markings):
   - every skin face gets a **planar UV**: top / bottom / side / front blocks at ~2 texels per SH unit, appended under the
     stock PIC (the PIC grows taller, but an SH texture PIC must stay <= 1024 rows: FA.EXE has a 1024-entry row-pointer table (0x55C070); 1043 rows overflowed it into the import table and crashed FA when the gear came down (ZERO21_3/_4). ZERO21_5 = 953 rows)
   - the blocks are painted from **world position**: base colour, coloured areas (cowling...), national markings as true
     circles, bands; no tail text unless asked
   - add **some** skin seam lines from the reference (not all): spar, control-surface outlines + trim tabs, flap hinge,
     hatches, filler caps, walkway, frames, longeron, cowling seams. 1-texel lines; markings are drawn over seams
   - cockpit, glass, pilot, gear, engine-face faces keep their stock UVs
   - close see-through gaps found by the hole check in the same pass (wing roots, empty cockpit bays)
3. Checks: holes3d, concave check, painter vs z-buffer (zcmp), static-part verify; deliver with before/after views.

Reference implementation: `tools/shgen/a6m/zero_paint.py` (`regions`, `affine`, `kind_of`, `retexture`, `paint`,
`seam_plan`, `seam_side`), wired into `a6m_build.py` with `Z21_PAINT=1` / `Z21_SEAMS`; see `tools/shgen/a6m/README.md`
(ZERO21_2 PR #556, ZERO21_3 PR #557).

Pitfalls:
- Faces on the rear fuselage whose normal is only partly sideways must still use the SIDE block, or a fuselage roundel is
  split between blocks.
- FA lights textured faces up the palette ramp: red 179 showed orange in game; use 177 / 176.
- u16 UVs are needed once a block lies below PIC row 255 (face_bytes picks u8 only when all UVs <= 255).

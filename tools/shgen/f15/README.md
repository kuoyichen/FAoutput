# F-15 Eagle (F15.SH) upgrade

Source = Kuoyi's hand-tuned `SH/F15.SH` (stretched nose, lower fins, moved wing tips vs factory FA_2 F15.SH).

`sh build.sh OUT.SH` (F15_1, 2026-12-23):
1. Crack behind the cockpit (right side, top of the intake shoulder): vertices 332/329/316 stayed at fwd 38 when the
   nose was stretched (the left mirror 6/12/219 went to 47), so glove face 0x3a33 became non-planar and FA dropped it.
   Moved to fwd 47.
2. LOD1/LOD2 had none of the LOD0 edits: `lodxfer.py` carries factory->current LOD0 displacements onto them (IDW, 6
   nearest); LOD1 nose gear +12.
3. Nose gear C4 0x3ce6 pos fwd 53 -> 65 (wheel centre local fwd 0, from the _F15.PIC billboard): under the line
   drawing's nose wheel.
   F15_2: main gear C4s (wheels 0x3d33/0x3d80, struts 0x3dcd/0x3e1d) fwd +5, LOD1 mains +5 (wheel under the drawing's).
4. `renorm_all.cjs`: FC normal + plane point recomputed where the stored plane no longer fits the face (cos < 0.97 or a
   corner > 0.75 off), main buffers only (sub-part faces skipped).

Checks: `ovl.py` (silhouette vs the 3-view, KT 1.757 KS 1.69 side y0 65), `holes.py` (fa_render views on magenta, enclosed
background = holes; gear/door gaps and wing-stab gaps are false positives).

## F15_3 (2026-12-24): afterburner flame + 3D gear

- `sh_ab_flame.py F15` (profile added): stock flame block 0x4DD0 (16 verts, cross faces, nozzle fwd -60) -> 62 long (tail -122),
  3 animated frames written into free 41x61 areas of `_F15.PIC` ((165,138) (208,138) (214,240): 0xFF and no face uses them), grows in 3 s.
- `f15_gear.py`: old gear parts 0x4973 (R main) / 0x47A5 (L main) / 0x4A34 (nose) -> F0 trampolines (spin sub + new part);
  stock C4s and retract F0s untouched (they write pitch = C4+10 because the x86 `ebx` = C4+2; main doors 0x4866/0x4698 kept).
  Main: square strut (side-view strut strip u138-143), yoke + inboard fork + axle, aft brace, tread + wheel discs from the
  original wheel picture (u140.5 v74.5 r15.5). Nose: strut, yoke, +x fork, axle, forward drag brace, the stock slanted plate,
  single wheel (u107.5 v175 r8). Wheel spin = nested C4 pitch (C4+10) written by `f14_gear.spin_x86` (speed obj+0x34).
- `sh build.sh OUT.SH OUT.PIC` builds F15_3 (needs `pip install keystone-engine`).

## F15_4 (2026-12-24): moving control surfaces

- `f15_ctl.py` (after f15_gear): all-moving stabs (25 up / 15 down about fwd -56), ailerons 20, twin rudders 25,
  inputs exactly like the F-8 (`f8_ctl.x86`: player stick/pedals, AI from G and bank rate). No C4: each moving face is
  replaced by `6E rel32` (call) + `38` (skip); the called block runs the shared CTL x86, loads copies of the moving
  vertices (slots 459+) and draws the face with its plane rewritten for the current deflection, so at rest it is the stock shape.
- The stock fins had no rudder: each fin side (R x=21, L x=-22) is split into lower fin / upper fin / rudder
  (hinge (fwd -55, up 4) -> (-57, 19), TE point (-62, 19) on the stock TE line), UVs from the stock face's affine map.
- f15_gear.py: untextured gear faces with 4+ corners are split into triangles (small quads can turn concave on screen).
- fa_render sweeps show a rare emulator crash at exactly az 0 el 60 dist 220; F8/F14/F18 (all fine in game) show the same rate.

## F15_5 (2026-12-24): right wing cracks closed (Kuoyi: sky line on the right wing seen from behind the cockpit)

Both were already in Kuoyi's hand-tuned F15.SH (and the factory-derived edits), only on the right side:
- Wing root: the right fuselage-shoulder outer edge (337/341 at x 19, 342 at 18) was 1 unit inboard of the left (-20/-19),
  so the right wing-root edge (19,28,5)->(21,-21,4) floated above the slanted shelf face and you could look under it.
  Points moved to x 20 / 20 / 19 (mirror of the left side) in `build.sh` (apply.cjs map), planes renormalled afterwards.
- Outer wing: the right outer upper triangle is split by an extra point 377 (52,-17,4) that lies on the big wing face's
  edge 381->378 in plan but 0.5 unit above it = sky wedge along the trailing part at shallow angles.
  `f15_rootfix.py`: face 0x4021 uses 378 instead of 377 (straight shared edge), face 0x3fd7 skipped.
- Debug method: copy the SH, clear flag 0x02 and set a palette colour (161 red, 164 yellow, 170 blue...) on flat faces,
  or skip a face with `38 rel16` over its record, and render the reproducing view with `--bg 1`.

## F15_6 (2026-12-24): pylons + stores from Kuoyi's F15.PT

- `f15_stores.py` (f14_stores-style module of `f18_stores.py`), run right after the shape fix and BEFORE flame/gear/ctl
  (the stock tree's rel16 jumps must still reach the store hooks). Build order: shape -> stores -> flame -> gear -> ctl.
- hp4 centreline tank drawn at up -14 (PT -10 would bury half of it in the belly at -9) on a 1-unit stub pylon;
  hp5 = 4 AIM-120 at the intake lower corners, fore (fwd 26) and aft (fwd -14) per side; hp6 wing tank pylon;
  hp7 (AIM-9M, inboard) / hp9 (AIM-120, outboard) on 1-unit-thick side rails from the hp6 pylon; hp8 outer pylon AIM-120.
- No AIM-54; AGM / bombs / JDAM shapes replaced by an invisible stub (file limit ~64 KB): file 64,000 B.

## F15_7 (2026-12-24): Kuoyi on F15_6 "整體很好但有一大堆穿透問題", intake front missile back

- hp5: front AIM-120 drawn 3 units further aft (fwd 23) so its tail is 1 unit ahead of the rear missile's nose;
  both drawn 1 unit lower so the inboard fin no longer pokes into the intake floor (-11.5).
- Draw order: sh_order had put the right tank / hp6 pylon on another branch (a fin face) drawn after the wing, so from
  outboard the pylon painted over the hp9 AIM-120. `placer` now hangs each wing's whole group on that wing's lower-surface
  branch (R 0x417d, L 0x4337) with the same eye plane (up 1), drawn inboard -> outboard:
  hp7 rail + AIM-9, hp6 pylon, tank, hp9 rail + AIM-120, hp8 pylon + AIM-120 (above the wing: all before = hidden).

## F15_8 (2026-12-24): vertical pylons 1 unit wide (Kuoyi "都縮到1")

- hp6 / hp8 wing pylons and the hp4 centre pylon: width 1 (integer vertices: right side x centre..+1, left -1..centre,
  separate R/L parts so the pair stays mirror-symmetric); hp7 / hp9 rails now end at the pylon faces.

## F15_9 (2026-12-24): afterburner flame 1 unit lower (Kuoyi "後燃器焰往下一單位")

- sh_ab_flame.py profile key DUP (up offset of all flame vertices); F15 DUP=-1.

## F15_10 (2026-12-24): MK-84 drawn (Kuoyi "能塞一個 MK84 炸彈嗎")

- MK-8x / CBU stations draw a low-poly MK-84 (`_mk84`: diamond body + two-sided cross fins, FA MK84.SH size); FA's own MK84.SH
  (73 verts / 52 faces) would push the file to 65,536 B. File now 65,024 B (same as the F/A-18 that works in game).

## F15_11 (2026-12-24): wing pylons never stick out ahead of the wing leading edge (Kuoyi)

- `wing_le(x)` = 55 - |x| (LE (21,34)->(66,-11)); a pylon top front is clamped to LE - 1 at its outer x, bottom keeps its sweep
  offset. hp8 pylon front 14 -> 9 (bottom 12 -> 7); hp6 already behind the LE.

## F-15C camo (F15_18) and F-15C Gold Eagle F15G (F15G_1)
`CAMO=2 F15C_BASE=151 F15C_CAMO=53 sh build.sh F15.SH _F15.PIC` = light F15 (= F15_22; F15_23 nose cone 0x9b via F15C_NOSE=155 was rejected).
`CAMO=2 F15C_BASE=157 F15C_CAMO=159 F15C_CAMO_FIN=158 F15C_BASE149=156 F15C_LINES=158 sh build.sh G.SH _F15G.PIC`, then rename
the 3 `E2 00 _f15.PIC` texture names to `_f15g.PIC` = F15G.SH; PT/F15H.PT (Golden Eagle) and PT/F15M.PT (Golden Eagle ABM) use
shape f15g.SH.

## Nose wheel texture (2026-12-25)

Kuoyi: white stripe across the 3D nose wheel on every F-15. The point-mirror fix (PR #1091) looked worse and was reverted;
`f15_nosewheel_pic.py IN.PIC OUT.PIC` now writes Kuoyi's own hand-painted wheel texels (33, u103-112 v179-184, from his
_F15I.PIC) into any F-15 PIC. Applied to repo PIC/_F15, _F15A, _F15E, _F15I; run it on any new F-15 PIC (camo, _F15G...).

- F-15CJ flame livery (F15J_1): `CAMO=J sh build.sh J.SH _J.PIC` then `sh build_f15j.sh J.SH _J.PIC ../../../PT/F15J.PT OUTDIR` (f15j_flame.py; livery faces drawn unlit so the navy stays navy)

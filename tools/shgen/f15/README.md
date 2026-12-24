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

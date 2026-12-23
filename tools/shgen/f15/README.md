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

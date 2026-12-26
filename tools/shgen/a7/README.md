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

## A7_3 (2026-12-26): gear, stores, wing fold, moving surfaces (Kuoyi: "依據我給你的 PT 做派龍 武器掛載 折翼 3D 機輪 可動機翼 沒有後燃器 / 最外側派龍剛好切齊折翼點")
`sh build3.sh A7_2.SH OUT.SH` (A7_3 md5 37d394c8, 64,000 B; needs keystone, capstone):
`a7_linefix.py` (crash fix: Kuoyi's lowered windscreen line face 0x1451 is zero-area; FA's flat filler wrote off-screen over
the F6 table from straight ahead, next frame crashed; skipped, 0 px change) -> `a7_gear.py` (3D gear from the stock pictures,
slanted diamond main struts, twin nose wheels, spin + catapult kneel; stock wheel pictures are clean, PIC unchanged) ->
`a7_stores.py` (A-4 store shapes / X fins; Kuoyi's PT stations hp4 AIM-9 rails (+-8,-12,2), hp5 tank (+-13), hp6 Mk-84 (+-22),
hp7 HARM (+-31); zero-area faces dropped from store shapes (a 45-deg HARM fin collapsed to a line made the filler overwrite
the tank part); MK-83 drawn as Mk-82 to fit 65,024 B) -> `a7_fold.py` (from the A-6A WIP fold: hinge x 34 = stock panel
root, roll 100 deg, panel faces split along the aileron hinge) -> `stable_part/fold_static.py` -> `a7_ctl.py` (A-4 method:
stabs pitch, ailerons on the spread panel parts; stock rudder / flap / brake alternatives kept) -> `a7_lodsel.py` (parked
aircraft use the main LOD). PT = Kuoyi's A7 (1).PT unchanged. fa_render: 0 crashes in flight / parked / catapult sweeps.

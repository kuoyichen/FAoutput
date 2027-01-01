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

## A7_4 (2026-12-27): pylons (Kuoyi: "內側兩個派龍會穿透機翼，最外側頂面也縮短一單位")
Same `sh build3.sh A7_2.SH OUT.SH` (A7_4 md5 c35e842d, 64,000 B). `a7_stores.py`: Kuoyi's edit moved the wing LE back
(LE ~17 / 9 / 2 at x 13 / 22 / 31, measured by ray-casting his faces), so the pylon tops stuck out ahead of the LE: top front
now TOPF 12 / 5 / -2 (wing upper surface >= ~1 above the pylon top), bottom front at most 4 ahead of it; outer pylon top 1
lower (up 3; wing 2.1..4.2 there). Draw order: the default placer put the inner pylons behind x planes, drawn after the wing
whenever the eye was outboard -> seen through the wing from above; now `sh_order.place` (measured painter errors) places all
store units. `a7_fold.py`: hinge-clipped / aileron-split faces with a repeated corner are dropped (zero area).
NOTE: the A7_3 "crash" findings (windscreen line 0x1451, HARM fin) were a fa_render bug: the surface header +0xa (pixel
base used by FA's span filler 0x497770) was 0, so those spans were written over the SH image at VA 0. Fixed in
tools/fa_render; the skips are kept (zero-area faces, 0 px change).

## A7_5 (2026-12-27): store-shape crash fix (Kuoyi's dump: external view from behind)
Dump FA.EXE.18360: RET to 0 after FA's flat filler 0x4C6ECC left the stack 16 B off (negative-span leak) on a 5-corner
store-shape face (part 0xb8c2, face 0xbb1e: projected ~7 px pentagon squeezed concave). `a7_stores.py` now drops repeated
corners and draws every store-shape face with >= 4 corners and a corner < A7_TRI_T (0.7) units from its neighbours' line as
a triangle fan (sh_crashfix.triangulate); body / gear / pylons untouched. A7_5 md5 7b5697dd, 64,512 B, 0 px change.
NOTE fa_render: default detail d7 0xFFFF = Gouraud on; Kuoyi's game has [0x515EF0] = 0x1DFFB (Gouraud off, perspective
textures on): pass d7=0x1DFFB to test the flat filler path. The first dump (rear view, 15224) crashed in the
perspective-texture span loop on a terrain polygon (rows 1024..1034 on a 1280x1024 screen), not on an A7 face.

## A-7A / A-7D / A-7E PTs (2026-12-27)
Kuoyi approved A7_5.SH ("SH OK") -> SH/A7.SH. `a7_variants.cjs A7_kuoyi.PT stockA7D stockA7V OUT` builds PT/A7.PT (A-7E),
A7D.PT and A7V.PT (A-7A) from Kuoyi's A7.PT (A7_kuoyi.PT), so all three keep the 9 stations a7.SH draws:
| | A-7A (A7V) | A-7D | A-7E (A7) |
|---|---|---|---|
| engine | TF30-P-6 11,350 | TF41-A-1 14,250 | TF41-A-2 15,000 |
| empty / max / fuel lb | 15,105 / 34,500 / 10,200 | 19,792 / 42,000 / 9,263 | 19,127 / 42,000 / 8,697 |
| 1G max fps SL (kt) | 997 (591), 0.90 of A-7E above 13,000 ft | 1004 (595) | 1013 (600) |
| gun | 20MM_4 Colt Mk 12 x2, 680 | M61 1000 | M61 1000 |
| cheek | AIM-9B | AIM-9J (AIM9D.JT) | AIM-9L (AIM9M.JT) |
| inboard / middle / outboard | F350 / MK20 Rockeye / LAU-10 Zuni | F350 / MK82 / AGM-65D | F350 / MK84 / AGM-88 |
Station limits (all versions): fuselage 500, inboard 2,500, middle/outboard 3,500 lb -> PT byte 12 / 52 / 72 / 72
(pair = 2 x limit + 200). Landing feel jet rule (1G 0 ft 287 fps, P31 84, P32 15). Ceiling 42,000 ft kept for all.
Identity/flag/sound/damage fields (OBJ 4,10,12,16,17,20,27,61,62, PLANE 0,30,80) come from the stock A7D/A7V PTs.

## A7_6 + thrust (2026-12-27, Kuoyi: "推力不足 飛不起來 增加推力 火箭筒前面有孔洞" / "Maverick 畫成 Maverick 的外型")
- PT thrust = real x 1.5 (A-7E 22,500 / A-7D 21,400 / A-7A 17,000): with the landing-feel 1G 0 ft min (287 fps) the
  loaded take-off run was 4,700-5,400 ft in tools/fa_flight_model.js; now ~3,000-3,400 ft (F-18 ~3,500).
- A7_6.SH (md5 afcf2f36, 64,000 B, `sh build3.sh A7_2.SH OUT.SH`): AGM-65 gets the empty JDAM kind with the Maverick
  shape (AGM-88/45 keep HARM); fuselage rails draw AIM-9 only, Maverick not on the inboard pylons; Paveway (GBU-)
  is drawn with the Mk-82 shape (file budget, like MK-83). Rocket pod front = one HOLE face (straight-edge corners
  dropped, not fan-triangulated) textured with the A-4 LAU-61 tube picture, painted by `a7_pic.py` into _A7.PIC
  u 220..251 v 480..519 (free white block). Leak sweep (d7 0x1DFFB, 1280x1024, 300 views x A7D/A7V loads): 0.

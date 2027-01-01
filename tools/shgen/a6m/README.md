# A6M2b Zero Model 21 (A6M2B.SH) from KIN.SH

Thread "Build A6M2b Zero Model 21" (Kuoyi, 2026-12-06): Zero 21 from KIN.SH (same mesh as ALZ.SH, so the F6F
pipeline applies), F6F lessons kept, no stores yet, only the wingtips fold, silver paint, black cowling, hinomaru,
shape by overlay on Kuoyi's 3-view (2.87 px per unit, 10 units per metre: length 90.6, span 120).

`bash base/build.sh A6M2B_1` rebuilds A6M2B_1.SH / _A6M2B_1.PIC / A6M2B_1.PT in /tmp/a6m/out (byte-identical).

## Steps
1. `sh_scale2.py` x1.13 (part/header numbers), `morph_a6m.py` per-vertex morph KIN -> Zero (fuselage upper/lower
   station maps, wing to the fold hinge |x| 54 with 5.7 deg dihedral, stab, fin by IDW control points, prop r 14.5).
2. `paint_a6m.py`: KIN's texture by world position: silver greys kept, stock markings -> grey, black cowling,
   7-cylinder engine face, 3-blade aluminium prop blur frames with red tips.
3. `final_a6m.py` (F6F final.py): normals, BSP planes, untextured grey/black, rear crew + mast removed (single seat),
   whole KIN canopy kept transparent (Zero greenhouse), E2 -> _a6m2b.PIC, F2 box.
4. `hino.py`: the faces under the hinomaru get new UVs on planar blocks (wing 3 texels/unit, PIC grown 395 -> 443
   rows; fuselage 2 texels/unit in rows < 256 for its u8 UVs) with a crisp red disc. KIN's coarse wing UVs gave a
   ragged disc.
5. `a6m_build.py` (fork of f6f/f6f_build.py, F6F_15): main LOD rebuilt in a painter tree with
   * added rounded wingtip panels (tip_panel, |x| 53..59.6, two-sided) that fold UP 90 deg (C4 roll, right +, left -,
     emu.rotm sign) about the hinge (54, fwd 9, up 2) when parked (gear down, stopped, on the ground, throttle < 20 %);
   * KIN's E0 insignia faces dropped (FA country roundel); hinomaru painted instead;
   * 3-blade aluminium prop with red tips that stops when unpowered (rotor_stop logic), stock blur when fast;
   * main legs (r 1 struts, 3-unit tyres, spinning hubs) retract INWARD (C4 roll), tail wheel aft;
   * no moving ailerons, half-chord flaps, elevators with the control-surface cap (fixed strip |x| 3..5);
   * concave fixes: fan_concave on the body before the tree, tjfix_tree on all trees incl. faces that round
     concave without an insertion, back-tracking corners removed;
   * twisted-face crash fix OFF (A6M_CRASHFIX=1 to turn it on).
6. `a6m2b_pt.cjs`: A6M2B.PT from Kuoyi's F6F.PT: names, shape a6m2b.SH, hardpoints 2-4 dropped (gun 20MM_4 120 rds),
   PLANE[65] parked pitch 11, A6M2 envelope (stall 118 fps, 486 fps at 14,930 ft, ceiling 32,800), thrust 2,600,
   empty 4,100, fuel 830, max 6,164, roll 80 deg/s, Vne 360 kt.

## A6M2B_1 checks
Painter vs z-buffer (zcmp): flight 63-126 px, parked folded 52-774 px. Concave faces 2 (lower LOD, stock morph).
SH ce91a2bd (41,472 B), PIC 62d404aa (256x443), PT 72118f7c. CODE 33.9 KB (> 32 KB like F6F_15).

## ZERO21 (2026-12-09, Kuoyi: rename A6M2B -> ZERO21, build on his A6M2B_2.SH)

`bash base/build.sh ZERO21_1` reproduces ZERO21_1.SH / _ZERO21_1.PIC / ZERO21_1.PT byte-identically.

- His 6 vertex moves in A6M2B_2.SH = `EDITS` in a6m_build.py (load_faces). His extra triangle
  (6,-10,-2)/(6,-7,-2)/(6,-9,-2) has zero area after his (7,-7,-2) -> (6,-7,-2) move and is not added.
- Horizontal tail: stock KIN stab faces dropped (`is_stock_stab`), new even-thickness slab `stab_slab` (z 2..3) with
  the 3-view planform `STAB_OUT` (rounded tips, whole-unit convex outline), root at x 0 so it runs through the tail
  cone. The existing partition cuts the elevators at fwd -41 with the 2-unit cap at |x| 3..5.
- `crackfill_tree`: fills the thin triangular slits between neighbouring faces that end on different rounded points.
- `holes3d.py SH STATE_JSON [out.json]`: see-through check (z-buffer id render of the emulator draw list, 40 views,
  background enclosed by the plane = hole, reported with its 3D place). A6M2B_2 3,502 px -> ZERO21_1 ~1,100 px
  (left: wing-root front below the cowling, also in stock KIN).
- `base/static.sh`: static-at-rest rule = stable_part.py (elevators) + fold_static.py (tips, roll 16384).
- Cockpit HUD: tools/hud_photo/ZERO21_gpt.json (no-HUD mode, reflector glass cleared with `clear`, lavender-grey
  mirror glass with `mirror_grey`, GPT image squeezed in x by 1/1.11 because its round gauges were oval (`Kx`), then x1.1 per Kuoyi (x1.05 more was tried and reverted): K 1.43, Kx 1.2883, ay 420 / ch 953).
  HUD rebuild (in a work dir with out/): `hud_gpt.py ZERO21_gpt.json; hud_photo_pic.py 420 ZERO;
  hud_frame_p.py HUD/~F35A_P.PIC HUD/~F35AS.PIC out/~ZEROS.PIC out/~ZERO_P.PIC 46; node hud_photo_hud.cjs 420 ZERO ZERO21.HUD`
  (byte-identical; hud_mfd_check OK). Paused by Kuoyi before any game test.

## ZERO21_2 (2026-12-09, Kuoyi after testing ZERO21_1: messy texture, see-through rear seat, wing not joined, grey patch on the cowl)

`bash base/build.sh ZERO21_2` reproduces ZERO21_2.SH / _ZERO21_2.PIC / ZERO21_2.PT (any NAME other than ZERO21_1 sets
`Z21_PAINT=1 F6F_GROW=0x8000`).

- `zero_paint.py`: every skin face (colour 148/101/157) gets a planar UV (top / bottom / side / front blocks at
  2 texels per unit, PIC grown 443 -> 1043 rows) painted from world position: light grey, black cowling (fwd > 19),
  hinomaru on wings (top + bottom) and fuselage, red fuselage band, fabric elevators / rudder, panel lines, no tail
  code. Rear-fuselage faces with |nx| > 0.3 (> 0.1 near the hinomaru) use the side block so the disc stays whole.
  Red = 177 / 176 (179 showed orange in game).
- `rear_deck` + `bulkhead_tex`: floor under the ex-KIN rear seat glass (cockpit floor art) and the black rear
  bulkhead textured with the cockpit wall art.
- `root_fill`: two-sided triangle fan closing the open-edge loop at the wing-root front (+ a left belly slit).
  Holes 1,250 -> 752 px (rest = holes3d false positives framed by the prop disc, and the flap end at x 29).
- Checks: concave 0, zcmp flight 18-81 px, verify static / fold 0 bad. CODE 45 KB (> 32 KB like F6F_15).

## ZERO21_3 (2026-12-10, Kuoyi: "too perfect, add some seam lines")

`zero_paint.py` SEAMS (`Z21_SEAMS=1`, default; build.sh sets 0 only for ZERO21_2): from the A6M 3-view, some panel
lines only: wing main spar, aileron outline + trim tab, flap hinge, gun-bay hatch, fuel filler cap, left wing-root
walkway, frames over spine / belly, cowling seam + cowl flaps (dark grey on the black), longeron seam, rear access
hatch, rudder / elevator trim tabs. SH is identical to ZERO21_2 (6cd4ce6b), only the PIC changes (8d6563a8).

## ZERO21_5 (gear-down crash fix)
Kuoyi: ZERO21_3/_4 crash the moment the gear goes down. Crash dump: FA keeps a row-pointer table per PIC with room
for 1024 rows (FA.EXE 0x55C070); the 1043-row _ZERO21.PIC overflowed it, the extra row pointers overwrote FA.EXE's
import table and the next QueryPerformanceCounter call jumped into the PIC pixels (C000001D). RULE: every PIC must
stay <= 1024 rows. zero_paint COMPACT (default, Z21_COMPACT=1) draws the plain FRONT block at D/2 and the black NOSE
block at D/4 -> 256x953 PIC; regions() asserts <= 1024. `bash base/build.sh ZERO21_5` -> SH 0362dfc1, PIC 81ff0551.

## ZERO21_6 (stores)
Kuoyi's own ZERO21.PT (base/ZERO21.PT, 2026-12-10): hp3 centre (0, up -10, fwd 0) F150.GAS, flags $701 (tank or
bomb), hp4 +-8 (up -10, fwd 10) MK-82 pair. Z21_STORES=1 sets these slots; bombs and tanks only (any non-tank JT
is drawn as a bomb, no rocket pod); the centre slot shows a bomb when one is loaded. F6F_OSTW=20 (was 200): with 200
the separating planes x = +-4.3 / +-11.7 between the store boxes cut ~90 body faces and the main buffer went to 902
vertices (limit 880); with 20 it is 644 and the 12-view zcmp differences are only thin edge slivers.
`bash base/build.sh ZERO21_6` -> SH b4f096bc, PIC = _5's 81ff0551, PT = base/ZERO21.PT.
Kuoyi's A6M5 3-view overlay (2026-12-10): fuselage length matches when cowl front and rudder end are aligned; no stretch.

## ZERO21_7 (flight model)
Kuoyi's 2nd ZERO21.PT (base/ZERO21.PT; his 1st is base/ZERO21_6.PT) + `zero21_fm.cjs`: A6M2 envelopes whose high-G
blocks end below Vmax (HF 3 G 0.98 .. 7 G 0.78 of Vmax): ~6.6 G at 190 kt, 4.4 G at 220 kt, ~2.5 G at top speed (SL).
Roll 90 deg/s with roll accel 360 (FA can't lower roll with speed), G onset 10, G drag 40, empty 4,100 / fuel 830 /
max 6,900 lb, load cuts 20 %, load Cd 15 %, landing feel slow rule PLANE[31] 35. FA model: 3,275 ft/min at 121 kt,
239 kt SL / 280 kt at 14,930 ft. `bash base/build.sh ZERO21_7` -> PT 42ba85bb (SH/PIC = _6).

Shared WWII code (2026-12-10): `crackfill_tree`, `tjfix_tree`, `convex`, `open_edges` now live in `../ww2/ww2_meshfix.py`;
`zero_paint.py` uses `../ww2/ww2_planar.py` (blocks) and `../ww2/ww2_insignia.py` (hinomaru). ZERO21_2/_3/_5/_7 rebuild byte-identically.

## ZERO32 / ZERO52 (2026-12-16, Kuoyi: "two more Zeros, Type 32 and 52, edit the Type 21")
- **ZERO52** (A6M5): SH = repo ZERO21.SH byte for byte except the texture name `_ZERO52.PIC` (Kuoyi: same SH,
  folding tips, bombs like the 21).
- **ZERO32** (A6M3): ZERO21.SH + texture `_ZERO32.PIC`, the rounded tip panels squared off at |x| 55 (11.0 m span;
  7 points per side of the spread static tip buffers 33575 / 34269 moved) and the tip fold switched off
  (`mov edi, 1024` -> `mov edi, 0` in the fold target at file 0x1b78, so the tips never leave the spread pose).
- `zero_var_paint.py 32|52 _ZERO21.PIC OUT.PIC`: the ZERO21 planar blocks (rows 443..952) repainted: dark green 110
  upper / grey 155 under (side line `zdem`), black cowl, white-rimmed fuselage hinomaru, yellow IFF strips on the
  inner leading edges, ZERO21_3 seams in darker shades, no red band, no tail code. Stock rows unchanged.
- `zero_var_pt.cjs ZERO21.PT 32|52 OUT.PT`: names/shape/shadow, year, own 1G envelopes (zero21_fm method, sources in
  the file), thrust 3,100 / 3,150 (Sakae 21), weights, roll 100 (32, clipped wing) / 90, 20 mm drum 200 rds
  (52: T992X2.JT). Then `pt_envfix.py fix --inplace`.
- `zero_var_fairing.py NAME.SH _NAME.PIC` (Kuoyi: grey-white behind the canopy): the 6 rear-fairing faces (ex-KIN
  glazing behind the pilot) painted body green in place; run after zero_var_paint, before the wrecks.
- Shadows `shadow_sh.py`, wrecks `wreck_sh.py NAME.SH _NAME.PIC NAME OUT --wing 14 -8 21 --cut -10`.

## ZERO21_10 (2027-01-01)
Kuoyi hand-moved 21 cockpit points (windscreen front frame y -1 -> -4, z up to 8; rear frame z -1) in the
SH Editor on top of repo SH/ZERO21.SH (thinfix build). Checks on his file: concave/twisted faces 0,
holes 1,293 px (repo 1,325), painter vs z-buffer only edge slivers (15 flight + 15 gear-down views).
Only fix: 8 faces his moves collapsed to zero area (two corners on one point, y -6 z 8) deleted in place
(editor-core delete = jump 0x38 + pad) -> base/ZERO21_10.SH (md5 7271cae4). Not yet in SH/ (awaiting test).
ZERO32 / ZERO52 got the same edit (Kuoyi 2027-01-01 "用同樣方式修改另外兩架零戰"): their vertex/face layout equals
ZERO21's, so the 774 bytes that differ between old SH/ZERO21.SH and ZERO21_10 were copied into both (no byte
conflicts). Concave 0, holes 1,405 -> 1,373 (32) / 1,325 -> 1,293 (52). SH/ZERO21/32/52.SH now carry it; wrecks/shadows unchanged.

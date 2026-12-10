# Bf 109F-4/Trop generator

`python3 bf109.py OUTDIR [NAME]` writes `NAME.SH` (default `BF109F4`), `_BF109F4.PIC` and `pic_preview.png` into OUTDIR.
`node bf109_pt.cjs PT/F51.PT OUT.PT` writes the PT (names, shape `bf109f4.SH`, parked pitch 12, cockpit eye).
`python3 bf109_overlay.py NEW.json OLD.json 3view.jpg OUT.png` draws the overlay check (red = new, blue = F51.SH)
from SHCore polygon dumps (`polys()` of `tools/sh_editor_core.js`, gear down).

- Container: `SH/F51.SH` (FA's "F-51D"; imports `_PLgearDown`, `_PLgearPos`, flaps, rudder). F51.SH is not changed
  (IL10 and YAK9 use it too); the whole shape is new and generated, like the U-2 (`../u2`) and the shuttle.
- Shape: measured on a Bf 109F-2 3-view; length 29.3 ft, span 32.5 ft, U = 3.06 SH units per foot (F-14 scale).
- Paint: planar projection texture (side R/L in two shades, top and bottom mirrored across the centre line),
  desert scheme: sand upper, light blue under, yellow nose / wing tips / rudder, white band, crosses, white "5".
- Cockpit (BF109F4_2, Kuoyi rule 2026-12-05): F51.SH's own transparent canopy glass, pilot, instrument panel and
  cockpit pictures, dumped by `node f51_cockpit_dump.cjs SH/F51.SH f51_cockpit.json`, mapped onto the hood and drawn
  as one object in the painter tree; the F51 PIC rows they use are copied under our texture.
- Gear: main legs hinge at the wing root and fold outward (C4 roll = `_PLgearPos` >> 2, left negated), spinning
  hubs (F-14 method), retractable tail wheel; 3-frame propeller blur disc (op 40).
- Needs numpy, Pillow, keystone-engine, capstone and the modules in `tools/shgen`, `tools/shgen/glb2sh`,
  `tools/shgen/shuttle`, `tools/shgen/u2`.

## BF109F4_7 (moving parts, Kuoyi 2026-12-06)
- Built on Kuoyi's hand-edited BF109F4_5: his wing-tip / wing-root / windshield / rear-glass moves are in `EDITS` /
  `CK_EDITS` (matched by rounded position); non-planar faces are triangulated; the deck faces under the canopy are
  drawn inside the cockpit object, before the glass.
- Propeller: 3 real blades (C4 `BLADES`, roll = angle) below 2.5 rev/s, blur disc above; powered = airborne, or alive
  and (thrust >= 20 % or rolling) (F6F_5 rule). State table after the wheel-spin table in `SPIN_TBL`.
- Ailerons (x 8.6..14.2 ft, aft 25 %), split elevators (hinge s 27.0) and rudder (hinge s 27.6) are C4 parts, +-20 deg
  (M.33 method, b17_ctl rules). Directions checked in `../f6f/emu.py`.
- Main gear from a front photo: hinge at x 1.75 ft under the wing root, legs splay 22 deg, wheels cambered 11 deg
  (tops inward): the tread band is tilted in the leg mesh, the spinning hub sits in a nested static C4 roll
  (`u2_core` wheels accept a 5th camber value).

## BF109F4_8 (Kuoyi 2026-12-06: tyre octagon not wrapped, two wing-tip holes)
- Tread band moved into the nested camber C4 (`u2_core.CAMBER_BAND`): axis-aligned octagon there, same corners as the
  spinning hub. Tilted in the leg mesh its rounded corners missed the hub, and the `CAM_SIGN -1` of _7 put the hub
  11 deg the wrong way; now `CAM_SIGN = 1` (tops inward, emulator-checked from behind).
- Wing tips: Kuoyi's `(44,5,1) -> (44,5,-1)` sank the upper skin under the lower one on the 6-point ring (triangle
  hole at the tip LE): now `-> (44,5,0)`, and edited points are no longer deduped onto the other skin.

## BF109F4_9 (Kuoyi 2026-12-06: tail surfaces a jumble from the side)
- Tailplanes and elevators are thin closed lenses (`fan_lens`: outline at zero thickness, apex +-1 unit on the root
  chord, all triangles), so they get shading and edges; fin and rudder stay zero-thickness plates in x = 0, so the
  tailplane roots meet the fin plane without interpenetrating.
- Tail wheel drawn outside the painter tree (`u2_core` `Gear.first_if_up`: 6C on eye height, before the model when
  the eye is above the tail belly): in the tree the slanted belly faces made a cycle and it showed through the
  fuselage from above.

## BF109F4_10 (Kuoyi 2026-12-06: notch on the rudder top, tail looks ragged; one even thickness)
- Fin, tailplanes, rudder and elevators are slabs of one thickness (`slab`, +-1 unit: flat fans top/bottom + flat
  side walls); tailplane roots sit on the fin's side faces.
- Rudder top: M33_6 rule (fixed cap 2 units deep along the fin top over the rudder, rudder top 1 unit inside it)
  because FA draws C4 parts +-1 unit off the body.
- Painter order: the main tree is forced to split first at the elevator hinge plane, then (aft side) at the rudder
  hinge plane (`u2_core.FORCE`); rudder + cap are one object (`GROUPS`), elevator order boxes are clipped aft of their
  hinge (`oclip`).  Fuselage rings were added at both hinge stations so the planes split nothing there.
- CODE grew to ~49 KB (grow 0x8000).

## BF109F4_12 (Kuoyi 2026-12-10: base = his hand-edited BF109F4_11; fix occlusion, Zero-style wing tips, seams)
- His _11 is _9 plus point moves, so the _9 tail (plate fin/rudder, lens tailplanes/elevators) is the default again
  (`BF_TAIL=slab` rebuilds _10). His moves are `EDITS_11` (12 ft ring LE, 14.2 ft ring flat top, bigger tailplane
  tips) and `PART_EDITS_11` (elevator / rudder part points); `apply_edits` now matches on the original positions.
- Wing tips (`tip_slab`, ZERO21 tailplane method): outboard of the 14.5 ft ring a flat slab, top z 0 / bottom z -1,
  rounded convex whole-unit planform `TIP_OUT`, vertical walls, flat top/bottom fans (`BF_TIP=old` = old loft).
- Painter: each aileron bay and its aileron are one object split by the vertical hinge plane (`ail_group`,
  `u2_core.GROUP_PRE` draws the bay end walls before the part). The aileron front face / bay hinge wall showed
  through the wing as a grey patch. Painter vs z-buffer (60 views, 2 px opening) 54,252 -> 37,608 px.
- Skin seams (`SEAMS`, ZERO21_3 rule, some lines only): aileron/flap hinge + aileron ends, LE slats, spar,
  chordwise panels, wheel wells + leg slots and access panels underneath, cowling seams, fuselage frames, longeron,
  radio hatch (left), rudder and elevator hinges. `BF_TIP=old` / `BF_TAIL=slab` turn them off for old rebuilds.
- `python3 bf109.py OUT BF109F4_12` -> SH 784865c0, PIC 05b14e41; `BF_TIP=old python3 bf109.py OUT BF109F4_9`
  is still byte-identical to _9, `BF_TAIL=slab BF_TIP=old` to _10.

## BF109F4_13 (Kuoyi 2026-12-10: _12 good except the main wing tips; tips back to _11)
- `BF_TIP` now picks the tip: `k11` (default) = the old tip loft + the _5 edits + his _11 tip moves (`EDITS_11_TIP`,
  applied after the other edits because they act on edited points), `slab` = the _12 Zero-style tip (did not suit
  the main wing), `old` = plain _9 / _10 rebuilds. The _11 edits, aileron painter fix and seams stay on for k11/slab.
- `python3 bf109.py OUT BF109F4_13` -> SH 3010f56b (tip vertices identical to his _11), PIC 05b14e41 (= _12);
  `BF_TIP=slab` -> _12, `BF_TIP=old` -> _9. Painter vs z-buffer 37,409 px (_12 37,608), concave 0.

## BF109F4_15 (Kuoyi 2026-12-10: his hand-edited BF109F4_14, fix occlusion at his changes)
- His _14 moves (wing tip / outer aileron-bay corner, aileron outer TE corner) are `EDITS_14` (applied after
  `EDITS_11_TIP` on the current positions) and `PART_EDITS_11['AILR'/'AILL']`.
- `drop_flat`: zero-area faces and back-tracking corners left by the moves are removed (_14 had 6 zero-area faces
  and 2 concave ones at the tip; now concave 0).
- The outer aileron-bay end wall and the aileron's outer end cap are left out: after the cut-back they lay inside
  the tip and the painter drew them over the tip underside (tan sliver from below / behind).
- `python3 bf109.py OUT BF109F4_15` -> SH 903f3ce7, PIC = _12/_13 05b14e41. `BF_TIP=slab` / `old` still rebuild _12 / _9.

## BF109F4_17 (antenna, static control surfaces, flight model)
- Kuoyi's BF109F4_16 (= _15 + antenna mast top lowered / leaned back) folded in as `EDITS_16` (`BF_MAST16=0` = _15 mast).
  `python3 bf109.py OUT BF109F4_17` gives exactly his _16 vertex set.
- Static-at-rest for ailerons, elevators and rudder (they shook in game: C4 parts sit +-1 unit off):
  `node ../stable_part/survey_json.cjs OUT/BF109F4_17.SH T.json && python3 ../stable_part/stable_part.py OUT/BF109F4_17.SH S.SH T.json`
  -> 5 parts (0x2918/0x376e/0x3814 tail, 0x78f6/0x80fa ailerons) static at rest; `verify.cjs` 0 bad faces. SH 5e5854c7, 50,688 B.
- Flight model `bf109_fm.cjs IN.PT OUT.PT` (B&Z): 1 G envelope max = dive limit (FA clamps speed to it), Cd 470 makes level
  speed real: FA model 283 kt SL / 342 kt at 19,700 ft, dive limit 403 kt SL / 501 kt at 19,700 ft, climb ~4,000 ft/min SL,
  ceiling 38,000 ft, stall 87 kt, empty 5,700 / fuel 670 / max 10,000 lb, thrust 2,900, G drag 55, roll 110, Vne 760/920,
  landing feel slow rule PLANE[31] 44. PT 90fce911 (from the device BF109F4.PT = _10's c10d9147).

## BF109F4_18 (external stores)
Kuoyi's BF109F4.PT (`BF109F4_18.PT`, md5 363deb33): hp3 centre (0,-10,0) F150.GAS `$1701`, hp4 pair (+-15,-9,2) LAU10.JT
`$1705`; both already allow tanks and other stores (MK-82). `BF_STORES=1` (default) adds three store slots (`store_gears`):
an F0 reads this object's station record (obj + [obj+0x114] + hp*0x11) and draws GAS -> 300 l drop tank, JT `MK-8..` ->
FA's MK82.SH rolled 45 deg, any other JT -> rocket pod, nothing when empty; right wing store needs count 2, left 1.
Store tops sit at the hardpoint. grow 0x9000 (CODE 53 KB). Then the stable_part step as in _17.
SH 4e677a19 (59,904 B); PIC unchanged (05b14e41).

## BF109F4_19 (stores snug, pod front)
Kuoyi: no pylons are drawn, so the stores must sit right on the fuselage / wing; the rocket pod front had no texture.
- `snug_slots`: store top = lowest body skin over the footprint (x +-1.5, fwd -13..11), floor: centre -10 -> -6,
  wings -9 -> -5. `BF109F4_19.PT` = his PT with hp3 / hp4 `up` moved to match (weapons leave from where they are drawn).
- Pod: plain caps (the tiny 0.01-radius end rings had made radial back-facing fans), front textured from POD_UV
  (192, 452, 16): grey disc with 19 tube mouths. PIC 6b8ea7c7.
- SH 9ded4c27 (58,880 B, after stable_part).

## BF109F4_20 (side cross)
Kuoyi: the lower part of the fuselage-side cross was cut off. The side faces (R0 + R1) reach down only to z -0.72 ft at
s 19.4; below that the belly faces use the bottom projection. `CROSS_UP` (default; `BF_CROSSUP=0` = old): cross centre
z -0.05 -> 0.55 ft, half size 1.2 -> 1.05 ft; "5" centre z 0.25 -> 0.6 ft. PIC only (a3023ba3); SH = _19.

## BF109F4_21 (black drop tank)
Kuoyi: the drop tank must be black, not light blue. `TANK_COL` 158 (near-black, still shades; `BF_TANKCOL`). SH 2ee3b292; PIC = _20, PT = _19.

## FINAL (2026-12-10, Kuoyi 定稿)
OK folder: BF109F4.SH = _21 (2ee3b292), _BF109F4.PIC = _20 (a3023ba3), BF109F4.PT = his edit (b96f3bf0: hp3/hp4 up back to -10/-9, hp4 no default store). Copied to repo SH/ PIC/ PT/ and `BF109F4_final.PT` here.

Shared WWII code (2026-12-10, after the final): `fan_plate`, `fan_lens`, `slab`, `tip_slab`, `drop_flat`,
`triangulate_nonplanar` call `../ww2/ww2_geom.py` and the crosses come from `../ww2/ww2_insignia.py` (`balkenkreuz`);
output byte-identical (SH 200b3f79, PIC a3023ba3).

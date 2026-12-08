# Macchi M.33 flying boat generator

The real 1925 Schneider Trophy racer that inspired the "Porco Rosso" aircraft, built as a new FA shape in our own
red racing livery (not the film's design or markings) with a generic pilot.

`python3 m33.py OUTDIR [NAME]` writes `NAME.SH` (default `M33`), `_M33.PIC` and `pic_preview.png` into OUTDIR.
`node m33_pt.cjs PT/F51.PT OUT.PT` writes the PT (names "M.33" / "Macchi M.33", shape `m33.SH`, parked pitch 0, cockpit eye).
`python3 m33_overlay.py M33.SH OUT.png` draws the overlay check (red = new shape, blue = published size box).

- No stock SH is close (FA has no flying boat), so the whole shape is generated in the `SH/F51.SH` container
  (like `../bf109`); F51.SH is not changed.
- Real size at 10 SH units per metre: length 8.55 m, span 9.74 m, height 2.68 m, wing 15 m^2 (Wikipedia specifications).
  Single-step V-bottom hull, cantilever shoulder wing with 2 deg dihedral, Curtiss D-12 nacelle on two inverted-V strut
  pairs with a chin radiator, 2-blade 2.1 m tractor propeller, wing floats on struts, zero-thickness fin and
  braced tailplane (ALZ / Bf 109 style).
- Open cockpit (no canopy): F51.SH's own pilot side picture and floor / seat pictures (faces + texture rows copied
  into `_M33.PIC`); the F51 glass faces and the black panel shroud in front of the pilot are dropped. In their place a
  small 3-pane racing windscreen (front + 2 side panes, double-sided, flags 0x34c) with a red painted frame and a
  transparent (0xFF) interior, texture block at PIC (192,320) 64x64.
- Propeller (rotor_stop rules, Kuoyi 2026-12-05): one F0 per frame keeps a per-object state (32 x 16 bytes after
  `SPIN_TBL`): power = thrust obj+0x1EE >= 3 % and HP > 0, or airborne; spin up 8 s, down 15 s. Below 2.5 rev/s
  the real blades (C4 part `BLADES`, roll = angle) are drawn, above it the 3-frame blur disc (op 40).
- No landing gear: the boat rests on its keel (ground = keel).
- Painter tree: bsp EPS 1.0 (0.6 left split slivers that collapsed into cracks on the wing root at 1-unit rounding,
  2.5 drew the wing over the nacelle); split pieces get T-junction vertices inserted.
- Check with the F6F emulator (`../f6f/emu.py`, start at the E2 op): blades on the ground, disc in flight.
- Moving control surfaces (M33_2): ailerons (outer TE 2.95..4.45 m, 25 % chord), split elevators (hinge 7.70 m)
  and rudder (hinge 8.20 m) are C4 parts, +-20 deg. Each has an F0 that writes the C4 angle: pitch/roll from the
  player stick (0x5451EC / 0x5451E8) or, for AI, G and bank rate (b17_ctl rules, roll rate table after the prop
  table); rudder from `_PLrudder` (-1/0/1). Directions checked in the emulator: stick back = elevators TE up, stick
  right = right aileron up / left down, right rudder = rudder TE right.
- Water: FA.EXE turns every touchdown on a water terrain tile (tile kind 1) into result 7 (destroyed), even with the
  gear down and a gentle sink rate (0x4774f0 / 0x4774b9); landable object boxes (F2 box id 0x10, as on carriers)
  count as dry ground. So a sea landing needs a landable object on the water, not a change to the SH.
- M33_4 (from Kuoyi's hand-edited M33_3.SH): his rounder fin leading edge (FIN_OUT), narrower hull at s 5.25 and
  wing leading-edge points (`EDITS`, matched after dedupe) are built into the generator. Fin + rudder top run on
  smoothly over the hinge; `_PLrudder` clamped to -1..1. Wing, nacelle, struts and prop raised `RAISE` = 0.4 m,
  front nacelle struts moved aft so their feet sit just behind the wing LE, 4 cabane struts hull -> wing.
  Painter: `bsp.CO_NORMAL = 0.95` (thin strut faces inside the EPS band are not treated as coplanar with a
  non-parallel split plane; that put float struts behind the hull side). Emulator painter vs z-buffer diff 2703 -> 1163 px.
- M33_7 (Kuoyi 2026-12-08): wing swept back 20 deg (`SWEEP`): every wing station (and the ailerons, floats, float /
  nacelle / cabane strut feet, wing paint) sheared aft by |x| tan 20; Kuoyi's M33_3 LE nudges are skipped for the
  swept wing. CODE grew to 46 KB (grow 0x7000).
- M33_9 (from Kuoyi's hand-edited M33_8.SH): his wing-tip pulls (`EDITS_SW`, final-frame keys) in the generator;
  tailplane LE/TE swept 20 deg like the wing with a straight tip side (`TP_RECT` + `tp_shear`); elevator hinge swept
  (C4 heading +-20 deg), elevator LE 1 unit under the fixed tailplane (a flush swept hinge opened a rounding gap) and
  its tip 1 unit inside a fixed 2-unit tip cap (ctl-surface cap rule).
- M33_11 (superseded by M33_12, 6 units) (from Kuoyi's hand-edited M33_10.SH): his tailplane tip LE edit is in `TP_TIP_LE`. Engine shortened 9 units
  (`ENG_CUT` 0.9 m): the nacelle stations in the mid barrel `NAC_MID` 1.55..2.95 are squeezed by 0.9 m and everything
  ahead (nose fairing, spinner, prop plane `PROP_S`) moves 0.9 m aft; the rear fairing is unchanged. Nacelle paint
  is looked up in the original stations (`nac_s_inv`), exhaust stubs are spread over the shortened row (`EXH_S`),
  radiator moved to 2.40..3.05. Prop plane now 1.2 units ahead of the wing-root LE. Painter vs z-buffer diff 899 px.
- M33_12 (Kuoyi): same as M33_11 but `ENG_CUT` 0.6 m (engine 6 units shorter, prop 6 units aft). Painter diff 905 px.
- M33_13 (Kuoyi screenshot: red patches on the spinner top/bottom): spinner faces always use the side texture (all METAL), not the top/bottom projection. Painter diff 680 px.
- M33_14 (Kuoyi): rear nacelle strut pair keeps only its front (near-vertical) leg; fin LE knee (7.35, 1.80) -> (7.40, 1.80) (slot 531 fwd -44 -> -45). Painter diff 677 px.
- M33_15 (Kuoyi screenshot: cockpit deck grey): the copied F51 deck block's background index 59 (shows grey in game) is
  painted RED, so the deck reads as red side walls with the seat / pilot / instrument pictures in the middle.
  Static-at-rest rule now applied as the LAST pipeline step (all 5 control surfaces: ailerons, elevators, rudder):
  `node ../stable_part/survey_json.cjs M33.SH T.json && python3 ../stable_part/stable_part.py M33.SH M33_sp.SH T.json`
  then `node ../stable_part/verify.cjs M33.SH M33_sp.SH x 2be8,3669,370f,3da5,43bf` (ailerons deflected: 1.4 units
  off because the swept rest heading is rounded; static in every rest state). Painter diff 677 px.
- M33_16 (Kuoyi): both outer tailplane tip corners cut round (`TP_ROUND`, worked out in the swept frame: obtuse LE corner 3-point arc r 0.2 m, acute TE corner chamfer r 0.3 m; smaller radii collapsed to a square step after whole-unit rounding). stable_part last; verify: only deflected elevators 1.4 units off. Painter diff 677 px.
- M33_17.PT (Kuoyi: real aerodynamics + landing feel): `m33_perf.cjs` on the M33.PT (R3C_2 method: real 1G envelope 100 fps stall / 319 fps max, ceiling ~20,000 ft assumed, thrust 1,215 = 450 hp x 2.7, F51 drop tanks + LAU-10 removed, empty 2,320 / fuel 440 / max 3,790, roll 90, dive 230 kt), then `../env_land_feel.cjs OUT OUT slow` (PLANE[31] 30 = sink from 77 kt). SH/PIC unchanged.

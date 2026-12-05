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
- Open cockpit (no canopy): F51.SH's own pilot side picture, instrument panel shroud and floor / seat pictures
  (faces + texture rows copied into `_M33.PIC`); the F51 glass faces are dropped.
- Propeller (rotor_stop rules, Kuoyi 2026-12-05): one F0 per frame keeps a per-object state (32 x 16 bytes after
  `SPIN_TBL`): power = thrust obj+0x1EE >= 3 % and HP > 0, or airborne; spin up 8 s, down 15 s. Below 2.5 rev/s
  the real blades (C4 part `BLADES`, roll = angle) are drawn, above it the 3-frame blur disc (op 40).
- No landing gear: the boat rests on its keel (ground = keel).
- Painter tree: bsp EPS 1.0 (0.6 left split slivers that collapsed into cracks on the wing root at 1-unit rounding,
  2.5 drew the wing over the nacelle); split pieces get T-junction vertices inserted.
- Check with the F6F emulator (`../f6f/emu.py`, start at the E2 op): blades on the ground, disc in flight.

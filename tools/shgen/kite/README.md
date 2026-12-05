# KITE four-wing fighter (original design)

`python3 kite.py OUTDIR [NAME]` writes `NAME.SH` (default KITE), `_KITE.PIC` (256x256 hand-painted atlas) and
`pic_preview.png`. `python3 kite_view.py X.SH _KITE.PIC out.png [open 0..1]` renders six textured views in FA's
draw order with the wings at the given opening.

- Container: `SH/F104.SH` (gear, afterburner imports). Scale 10.04 SH units per metre.
- Wings: four C4 parts hinged along the fuselage axis; roll = `_PLgearPos >> 3` (0 closed with the gear down,
  22.5 deg open with the gear up). Upper wings open tip-up, lower wings tip-down.
- `kite_core.py` = `u2/u2_core.py` + Gear(var='ALWAYS'), swept part boxes, UV-preserving face splits.

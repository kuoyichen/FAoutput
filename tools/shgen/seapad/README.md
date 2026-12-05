# SEAPAD: landable sea lane (seaplane alighting area)

FA.EXE turns every touchdown on a water terrain tile into a crash (0x4774f0: surface kind 1 -> result 7, even with
the gear down), but a landable object box (F2 record 0x80 id 0x10 on an object whose typedef +9 has 0x408000, as on
runways, DTSTRP and carriers) counts as dry ground: the sweep 0x42b800 passes kind 0 for object boxes.

`python3 seapad.py OUTDIR [SX SF TOP]` copies the stock dirt strip `SH/DTSTRP.SH` + `OT/DTSTRP.OT` (`_STRIPProc`,
typedef $108021) to `SEAPAD.SH` / `SEAPAD.OT` / `SEAPAD.PIC`: stretched x1.5 wide, x3 long (box +-186 x +-1788 ft),
box top `TOP` (3) ft above the water, repainted as a marked sea lane (white edges + dashed centre line, orange
buoys, yellow/white thresholds). Named points (0x11 ...) are scaled with it. Place SEAPAD.OT on the sea in a
mission like an airfield; land with the gear selected down.

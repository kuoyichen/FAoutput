# U-2S Dragon Lady generator

`python3 u2.py OUTDIR` writes `U2DR.SH`, `_U2DR.PIC` (64x64, round wheel hub texture only) and the
preview `pic_preview.png` into OUTDIR. `python3 u2_view.py OUTDIR/U2DR.SH out.png` renders six views in FA's
draw order. `node u2_pt.cjs PT/U2.PT U2_1.PT` moves the cockpit eye onto the new shape (rename to `U2.PT` in game).

- Container: `SH/U2DR.SH` (FA's own U-2R; imports `_PLgearDown`, `_PLgearPos`, flaps; no afterburner).
- Scale 3.06 SH units per foot (F-14 scale): 63 ft long, 103 ft span, 16 ft high.
- `u2_core.py` = `tools/shgen/sr71/sr_core.py` plus spinning wheels (F-14 method: nested C4 to a textured hub
  sub-part, pitch written each frame from the object's speed and `timeGetTime`) and pogo wheels drawn only
  while the gear is down and the speed is under about 60 kts.
- Gear: twin main wheels and twin tail wheels retract forward (C4 pitch = `_PLgearPos` / 2, like the stock F-14
  nose gear). Pogos do not retract; they drop away on the take-off roll.
- Needs numpy, Pillow, keystone-engine, capstone and the modules in `tools/shgen`, `tools/shgen/glb2sh`,
  `tools/shgen/shuttle`.

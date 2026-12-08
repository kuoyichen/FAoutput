# Curtiss R3C-3 racing seaplane generator

1926 Schneider Trophy racer, built on the Macchi M.33 pipeline (`../m33/m33.py` is imported and re-pointed: F51.SH
container, F51 open-cockpit pilot pictures, 3-pane windscreen, propeller that stops, C4 control surfaces, painter
tree and projected textures). Kuoyi 2026-12-08: navy overall, wings navy with yellow stripes, yellow rudder, yellow
float bottoms, M.33-style cockpit and windscreen, gull bends on both wings.

```
python3 r3c.py OUTDIR [NAME]                    # NAME.SH (default R3C), _R3C.PIC, pic_preview.png
node ../stable_part/survey_json.cjs R3C.SH T.json
python3 ../stable_part/stable_part.py R3C.SH R3C_1.SH T.json   # static-at-rest gap fix (all 5 surfaces)
node ../stable_part/verify.cjs R3C.SH R3C_1.SH x                 # must report bad 0
node r3c_pt.cjs ../../../PT/F51.PT R3C.PT && node ../env_land_feel.cjs R3C.PT R3C.PT slow
python3 r3c_overlay.py R3C_1.SH 3VIEW.png OUT.png   # Kuoyi's 3-view behind the red outline (registration in the file)
python3 r3c_prev.py R3C_1.SH _R3C.PIC OUT.png       # emulator renders: flight / parked / deflected / top / front
```

- Shape from Kuoyi's 3-view at 10 SH units per metre; real size (Wikipedia "Curtiss R3C"): length 6.71 m (float tip
  to rudder), span 6.71 m, height 3.15 m. Origin s 1.8 m behind the spinner tip, 1.5 m above the float keel.
- Fuselage 17 rings (10 points), flat-topped around the cockpit; upper wing on the fuselage top, lower wing at the
  bottom, both gull: 13 deg to the knee at |x| 0.85 m, then 1.5 deg, rounded tips. No interplane struts (as the
  3-view): thin flying / landing wires. Twin floats on V struts from the fuselage bottom, spreader bars.
- Moving parts: upper-wing ailerons (|x| 1.75..2.62 m, 25 % chord), elevators (hinge s 5.41, tip 1 unit inside a
  fixed 2-unit tip cap), rudder (hinge s 5.47, top 1 unit under a fixed 2-unit fin cap). Static at rest via stable_part.
- Propeller: 2 metal blades, 2.44 m, rotor_stop rules (m33 prop F0); 3-frame blur disc when spinning.
- Texture: side / top / bottom projections (u = (s + 0.85) x 37 px); floats use only the side projection so the float
  bottoms (yellow below 0.30 m) do not share texels with the wing undersides. Palette: navy 143, yellow 188.
- PT: F51.PT names / shape / eye changed, R3C-2 weights, 245 mph SL, stall 117 fps, slow-plane landing feel
  (PLANE[31] = 0.3 x stall = 35).
- R3C_2.PT (Kuoyi: not enough thrust): F51's default drop tanks (2 x F150.GAS, 822 lb each) and LAU-10 pods
  (503 lb each) removed: they nearly doubled the weight and put the load at ~520 %, which multiplies Cd by ~2.6 and cuts
  the G / roll limits. Max weight 3,730 (full fuel = 30 % load), thrust 1,900 (R3C-3 700 hp). Sensor + gun kept.
- R3C_3.SH (Kuoyi: pilot out of scale): the F51 pilot picture is drawn at half size (`PILOT_K`), feet kept on the
  seat. The PIC keeps R3C_1's dark cockpit walls (m33's M33_15 red-wall repaint is undone for the R3C).

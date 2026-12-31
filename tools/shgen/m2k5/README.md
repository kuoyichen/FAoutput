# Mirage 2000-5EI ROCAF (M2K5) from the stock Mirage 5 (MR5.SH)

Kuoyi 2026-12-31: "先做幻象2000-5 台灣版本，不要用M20系列（面數太差）用MR5為底，加上兩片進氣道的固定小翼", "貼圖也一併處理".
References (his): `ref/M2000-5_TW_3view.png` (colour top / bottom / side, used for shape AND paint), `ref/M2000_line.png`,
`ref/M2000-5_TW_texsheet.png`.

`sh build.sh OUT.SH OUT.PIC` builds M2K5_1 (SH md5 4dd1f04a, PIC 3462f539). PT = PT/M2000.PT with names
"M2000-5EI / Mirage 2000-5EI ROCAF", file M2K5.PT, shape m2k5.SH (shadow still mr5_s.SH).

- Shape: the 3-view is 794 px / 144 units (14.4 m). Target nose fwd 88, tail -56. Fuselage stations remapped
  (`FY`), width x1.25 (nose taper), height x1.45 above / x0.95 below the fwd axis; wing by normalised planform
  (root x 8.75 LE s 59 -> tip x 40.3 s 117, TE s 121); fin by height fraction (root up 10 s 99.5, tip up 33.5 s 134,
  TE s 143); rudder poses (bufs 4-6) use the fin map. Gear C4 pivots move with the point they hang from
  (mains x 21 fwd -3, nose fwd 46). `ovl.py faces.json out.png - 5.514 88 -5.5` = red outline on the 3-view.
- Strakes: `strakes.py` (static version of f16/f16_canard.py): plate (9.5,33,3)-(9.5,24,3)-(13,25,3)-(13,27,3) per side.
- Paint: in-place planar charts (at3_paint helpers); every texel = orthographic sample of the 3-view (side view = left
  side; the right side uses a copy with the "2024 / E124" and nose script mirrored). Painted roundels removed (FA E0
  insignia, rule 2026-12-22). Base median-filtered + 2-tone majority, classes light 148 / camo 78 / dark 157-158 /
  yellow 188 / red 178; radome (fwd > 70.5) 154, nozzle (fwd < -46) 156. Seams: Hough on the 3-view's thin dark lines,
  snapped, 1 texel, 2 grey steps darker. u8-UV skin charts in fore/aft pieces (rows < 256, 1.65 tex/unit), u16 charts
  2.8-3.0 tex/unit. Kept stock art (cockpit, canopy, pilot, wheels, flame) re-packed; its tan -> grey.

## M2K5_2 nose (2026-12-31, Kuoyi "機鼻多兩環，我要手調")
`nose2.py` (build step 5): the 8 cone faces tip -> ring 70 become tip (0,88,-1) -> ring fwd 82 -> ring fwd 76 -> ring 70,
each ring = the ring-70 section (8 points) scaled on whole units, 40 triangles, untextured smooth Gouraud radome
(F6 colour 154, `NOSE_MODE=tex` keeps the old cone UVs but they sample the chart edges). New points in their own 82 block,
slots 420-444 (tip 436, ring 70 copy 437-444 = body slots 229/231/255/237/265/234/233/230). The unit hangs under a
fwd>=70 plane wrapped around the LOD-0 BSP root (0xb43): placing it deeper (f16_canard.place) let a body face paint over
the nose bottom from below. `test_sh_flow.cjs`: editor draws what FA draws.

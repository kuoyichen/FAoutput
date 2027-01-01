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

## M2K5_4 moving surfaces + 3D gear (2026-12-31, on Kuoyi's MR5 base)
`build_k.sh OUT.SH OUT.PIC` = src/MR5_kuoyi.SH -> `k_strakes.py` -> `m2k_ctl.py` -> `m2k_gear.py` -> sh_crashfix.
- `m2k_ctl.py` (f16_ctl.py with MR5 config): elevon neutral faces R 0x3e88/0x3eb1, L 0x3fe6/0x400f (TE slots 327/328,
  338/339) pitch + roll 20 deg about the hinge fwd -27; rudder faces 0x3c71/0x3c49 (TE 308/309) 25 deg about
  (0,-38,9)-(0,-47,29). Neutral poses always drawn, deflected stock poses never. Rest = stock pixels (diff 0).
- `m2k_gear.py` (f16_gear.py with MR5 config): stock billboard legs R 0x3863 / L 0x3942 / N 0x3a21 -> F0 trampolines.
  Main: diamond strut (0,-3,0)->(+-1,-3,-10), hub (+-2,-3,-10) r 3 with the clean 2nd stock wheel disc (u 182, v 104);
  nose: raked strut (0,0,0)->(0,-2,-7), trailing arm, hub (0,-4,-9) r 2 (disc u 223.5 v 110.5, top half mirrored).
  Wheel bottoms = stock (-16, F2 ymin -17 unchanged). Texture renamed _m2k5.PIC (stock _MR5.PIC untouched).

## M2K5_5 afterburner + stores (2026-12-31)
`build_k.sh OUT.SH OUT.PIC OUT.PT` adds:
- `m2k_flame.py` (f16_flame.py config): stock AB part 0x4040 (called 0x2108) -> 3-frame animated cross, 29 -> 34 long,
  grows in 3 s; frames painted at PIC (u144 v236), (u95 v226), (u0 v0 turned). LOD1 flame stock.
- `m2k_stores.py` (f18_stores machinery): hp4 centre tank (0,-10,0), hp5 front fuselage MICA pair (7,-6,24), hp6 rear
  fuselage pair (7,-6,-16), hp7 inner wing (26,-10,-8) tank / MICA / Super 530D / Magic, hp8 outer wing Magic (33,-6,-15).
  FA MICA.SH / M55.SH / M53.SH (thin faces split), low-poly tank, trapezoid wing pylons, belly rails. JT short names
  "Mica", "R.55", "S.53". The root is wrapped (rootwrap 6E): ROOT = the copied root node (6C) inside the wrap, and the
  placer looks through the 6E trampolines into the original BSP (sh_bsp now follows 6E calls).
- `m2k_pt.py`: M2K5.PT stations above (defaults F350.GAS, MICA.JT, ADENIN.JT = Mica IR, F500.GAS, R550.JT).
  Note: fa_render --pt skips ADENIN.JT (its gun-name filter matches "ADEN"); use --stn to show it.

## M2K5_6 ROCAF skin (2026-12-31) = complete Mirage 2000-5 Taiwan
`build_k.sh` now paints right after the strakes: `m2k_paint_k.py` = m2k_paint.py with every model point first mapped
onto the 3-view's own geometry (Kuoyi's model keeps the Mirage 5 planform): x * 40.3/39; fwd per spanwise station
(ahead of the local LE / chord fraction LE..TE / behind the TE); side view above up 7 by fin chord and height fractions
(model fin LE (up 7, fwd -7) -> tip (33, -45), TE -51; 3-view (10, -11.5) -> (33.5, -46), TE -55). Radome fwd > 67 grey
154. fexp does not follow the rootwrap 6E calls, so `fix_wrapped` repaints those units (nose rings -> radome patch +
F6 colour 154, strakes -> colour class). The repaint moves the stock u8 art, so m2k_gear.follow_art shifts its wheel /
strut picture constants by the move of the stock gear faces, and m2k_flame finds free texels for its frames.
Known: fin serial is soft (u8 fin faces, D 1.95 texels per unit).

## M2K5_7 (2026-12-31, Kuoyi: fin black edges, his shorter nose)
- `src/M2K5_kuoyi7.SH` = his edit of M2K5_6: nose tip 97 -> 93, rings 90/82/75 -> 86/80/74. `m2k_nose7.py` (first build
  step) copies those points onto src/MR5_kuoyi.SH and redoes the nose unit's face planes and F6 normals.
- Paint: nose unit faces now get skin charts (`nose_faces`, fexp misses the 6E unit); radome grey = the 3 rings from the
  tip (fwd > 74), the 4th ring (74 -> 67) = body skin. Fin samples the 3-view fin inside 7 % of its chord at LE / TE and
  below 96 % of its height (no dark 3-view background on the edges).

## M2K5_8

Kuoyi's point edits of M2K5_7 (`src/M2K5_kuoyi8.SH`): nose tip fwd 93 -> 91, strake tips x 12 -> 10 and tip LE fwd 29 -> 32 (`k_strakes.py`, `STRAKE_K8=1`). Radome grey only for the first 2 rings from the tip (`M2K_RADOME=80`), rings 3-4 body skin. SH cb1bae44, PIC 089b5997, PT c20812cc.

## M2K5_9

Kuoyi: from above, the fuselage MICAs showed through the wing/body seam. They hung at x 7 with their X fins reaching x 10 / up -3, i.e. under the wing root, and the BSP put them on the wing's side of the x~8 split, so they were drawn after the fuselage side. Stations 5/6 moved to (6, -8, fwd) (`m2k_stores.PT`, `m2k_pt.py`): fully under the fuselage, below the belly; the store units are split from their branch by the horizontal plane at the store's top (`UNDER`). `build_k.sh` now deletes OUT.SH first (sh_crashfix writes nothing when it changes nothing). SH e4ec7122, PIC 089b5997.

## M2K5_10 (Kuoyi's final nose = base for the other Mirage 2000s)

His nose edit of M2K5_9 (`src/M2K5_kuoyi10.SH`): tip (0,84,-2), rings fwd 79/75/71, and the ring-67 body points raised 1-2. `m2k_nose7.py` now copies every moved main-LOD point (`M2K_NOSE_ALLMAIN=1`), then `sh_renormal.py` recomputes the 31 body faces around ring 67 (87 faces in all). Radome grey to fwd 75 (first 2 rings). SH 7f2d13c3, PIC d9dbee5d, PT = M2K5_9.

## M2K5D_1 (Mirage 2000-5DI two-seater)

`M2KD=1 build_k.sh M2K5D.SH _M2K5D.PIC M2K5D.PT`: the M2K5_10 build + `m2k_twoseat.py` after the stores: the F/A-18 two-seat cockpit of `src/F18_a7d1.SH` (the F18.SH that f16/f16d_cockpit.py's face offsets belong to) re-placed on the Mirage (windscreen 67, bow 56, frame 32, glass end 26, taper tip (0,18,8); seats fwd 47 / 35), its _F18.PIC blocks in new rows under the picture (897 rows, own texture `_m2k5d.PIC`), single-seat cockpit + spine top (fwd 43 -> 11) + bulkhead skipped, spine patch behind the taper textured from the stock spine UVs. PT names M2000-5DI / m2k5d.SH (`m2k_pt.py ... D`). Single-seat build unchanged (same md5). SH 6816370a, PIC 93c8fd1c.

## M2K5D_2

Kuoyi on M2K5D_1: the grey 3-D taper behind the canopy -> camo light blue (texel 78, one solid 8x8 block in the new rows, `M2KD_TAPER`); from above the belly missiles showed through the whole cockpit -> the cockpit block now hangs around the LOD 0 root (`rootwrap.py`) under the plane through the sill (0,6,40) leaning back over the fin tip (0,36,-45): eye above it draws the model and stores first, then the cockpit. SH 97ea2726, PIC 23ff2f24, PT = M2K5D_1.

# F-101A Voodoo (F101A.SH / _F101A.PIC / F101A.PT) from FA's BUC.SH

Kuoyi 2026-12-25: "製作 F-101A，不需要用美國國徽，找 FA 裡面最相近的來改".
Base = factory `BUC.SH` (FA's own F-101B stand-in, used by F101B.PT; Buccaneer geometry: T-tail, twin engines, swept mid wing).
Points only moved (no new faces); factory shadow `buc_s.SH` kept.

`sh build.sh OUT.SH OUT.PIC` (needs node, python3, numpy, Pillow; `W=` work dir):
- `morph_f101.py`  vertex map to the line drawing `ref/F101_line.png` (2.0 px/unit, nose tip fwd 105, side row 72 = up 0):
  fuselage station/height/width tables, nacelles -> wing-root intakes (front at fwd 31, x 19-20), wing planform with the
  inboard trailing-edge notch, fin + T-stab by explicit points (IDW for the far LODs), single-seat canopy (fwd 79..45),
  flaps/rudder/spoiler alternates (body-coordinate subs), afterburner flames moved under the tail boom.
- `c4set.py` gear C4s: nose fwd 49 -> 56, mains (±15/16, fwd -5) = wheels on the drawing's wheel marks.
- `final_f101.py` F2 bbox, CE tips, 6C view tests, BSP plane refit; `renorm.cjs` face normals (gear subs skipped only).
- `f101_paint.py` natural metal (stock panel shading kept, Buccaneer numbers/colours dropped), black radome + anti-glare,
  rear pilot erased (single seat). No painted insignia: FA factory E0 insignia slots stay. Texture name -> `_f101a.PIC`.
- `skipprobe.py` skips the Buccaneer refuel-probe billboard above the nose.
- `ovl.py` overlay (red = model) on the drawing; `sil.py` drawing silhouettes.
`F101A.PT` = F101B.PT with f101a.SH, 4x 20 mm (20MM_4.JT, primary, nose), centreline MK82, F350.GAS tanks, year 1957.

## v2 (F101A_2, 2026-12-25) — tools/shgen/f101/v2
Master shape = Kuoyi's hand edit `F101A_kuoyi_edit1.SH`. `sh build2.sh OUT.SH OUT.PIC` reproduces F101A_2 byte-identically.
- geocheck.py: twist / pierce / cover check of LOD0; untwist.py finds ±1 point moves; fix2.json applied by ptfix.py (0 twisted faces after).
- f101_paint2.py + swatch.py: P-51/P-47 polished aluminium bands by facet angle, flat one-colour swatches so chrome and the black anti-glare panel have straight edges.
- f101_gear.py: 3D gear + spinning wheels (f15_gear method), 1/3 shorter (ground up -18), mains straight down from mid-wing (C4 ±30,-2,-6). f2box.py sets the F2 bbox.

## v3 (F101A_3, 2026-12-25) — tools/shgen/f101/v3
`sh build3.sh OUT.SH OUT.PIC` reproduces F101A_3 byte-identically (uses v2 scripts).
- f101_grey.py: F101A_1 grey skin back (Kuoyi cancelled the polished aluminium), black radome / anti-glare decided per face + swatches = straight edges.
- f101_flame.py: the LOD0 afterburner was BUC's x ±5 cross at fwd -62..-90 (never morphed; F0 0xF39 -> block 0x2BEE). Replaced by an animated 3-frame op-40 flame (sh_ab_flame.py method, grows over 3 s) at the real nozzles (x ±11, up -1, fwd -36 -> -84). LOD1 flame (F0 0x3BA4, buf 13) already sat on the nozzles, left as is.

## v4 (F101A_4, 2026-12-25) — tools/shgen/f101/v4
Master = Kuoyi's edit of F101A_3 (`F101A_kuoyi_edit2.SH`). `sh build4.sh OUT.SH` (PIC from v3). intake_patch.py closes the open hole under each intake mouth at fwd 31 and makes mouth + patch one solid black block (black swatch UVs); called via `12 00` from the old hexagon record.

## v5 (F101A_5, 2026-12-25) — tools/shgen/f101/v5
`sh build5.sh OUT.SH` (PIC from v3; `--nogrow` = preview build with full-length flame).
- intake_rim.py: intake mouth + hole patch drawn grey, inset black 5-gon on top = black block with a grey ring.
- flame_order.py: each engine's flame is a leaf hung on the main BSP root (node per side: eye beside/behind the nozzle line -> flame drawn after the body, else before) so the boom/rear fuselage no longer paints over the near flame. Leaves = F0 x86 (3 s grow + _PLafterBurner test); the old call site at 0x2BEE just returns. grow_vas +0x1000.

## v6 (F101A_6, 2026-12-25) — tools/shgen/f101/v6
SH = Kuoyi's edit3 as is (`F101A_kuoyi_edit3.SH`). engine_ring.py paints the last 8 units of the nacelle strip (texels u >= 76, fwd -28..-36) black = exposed engine ring ahead of each nozzle. `F3PIC=<F101A_3 PIC> sh build6.sh OUT.PIC`.

## v7 (F101A_7, 2026-12-25) — tools/shgen/f101/v7
nose_star.py: USAF 1947 star-and-bar (ww2_insignia.us_star) as a decal quad on each nose side (fwd 49..63, up -4..3), texture at 4 px/unit in a free 57x29 PIC area, drawn right after the nose-side face via a `12 00` hook. Kuoyi asked for it explicitly (exception to the factory-insignia rule for this plane).

## v8: stores against the belly (F101A_8)

Kuoyi 2026-12-25: "照 PT 畫出武器外型，貼近機身一點就不用派龍只有油箱和炸彈".
`v8/f101_stores.py` is an f18_stores aircraft module with no pylons. It draws only two kinds:
- hp3: 2 × F350.GAS tanks (`tank330`), centred at (±10, -9, 0). The tank tops sit right under the nacelles.
- hp5: 1 × MK-82, centred at (0, -10, -5). It is drawn in bomb green with a yellow nose band.

Every other store kind is an invisible stub. The PT hp3 up value changes from -10 to -9 to match.

To rebuild: `F6PIC=<F101A_6 PIC> sh v8/build8.sh OUT.SH OUT.PIC OUT.PT`. The output is byte-identical to the delivered F101A_8.

## v9: intake draw order (F101A_9)

Kuoyi 2026-12-25: "進氣道黑色面穿越機身". The intake mouth blocks from v4/v5 sat in a BSP leaf that is drawn after the forward fuselage, so the black of the far-side intake showed through the spine.
`v9/intake_order.py` hangs each intake block on the main root chain with a plane at x = ∓9. When the eye is on that intake's side, the body is drawn first and the intake on top; otherwise the intake is drawn first and the body covers it. The old call sites become no-op jumps.

To rebuild: `F6PIC=<F101A_6 PIC> sh v9/build9.sh OUT.SH OUT.PIC OUT.PT`. The output is byte-identical to the delivered F101A_9.

## v10: real envelope + landing feel (F101A_10)

Kuoyi 2026-12-25: "依照實機調整包絡線 降落感調整". `v10/f101_env.cjs` rewrites the F101A_9 PT envelope (the PT came from F101B) using the NMUSAF fact sheet and Wikipedia:
- 1G top speed: 1,475 fps (M1.52) at 35,000 ft.
- Sea-level dash: 1,120 fps (PLANE[4] Vne 1,150).
- Ceiling: 50,300 ft.
- G blocks: -2..6, from the 6.33 g airframe limit. The block count is the same as before, so the PT size is unchanged.

Landing-feel jet rule: 287 fps touchdown, PLANE[31] 84 / [32] 15. The SH and PIC are the same as v9.

To rebuild: `node v10/f101_env.cjs <F101A_9 PT> OUT.PT`

# New FA cockpit + HUD from a real cockpit photo (照片 → FA 座艙 HUD)

Status 2026-12-08. First aircraft: **F15C** (from a 536×572 F-15EX/QA cockpit photo; the F15E version comes later).
The final version is v10. Kuoyi tested it in game and approved the scale and spacing. This file records the
method plus every rule Kuoyi set while we iterated v1 → v10, so the next aircraft can be built in one pass.

Background on the formats: `skill/FA_HUD.MD` covers the HUD PIC run format, the .HUD record, mirror masks
and FAex. This approach replaces Kuoyi's older method, where he had ChatGPT paint the lower half and pasted
the top and bottom halves together by hand. That left seams and colour gaps, and it only worked for planes
that already had art.

## 1. Pipeline (tools/hud_photo/)

Run all steps in an empty work dir that has an `out/` folder. `pic.py` is the PIC loader.

| step | script | does |
|---|---|---|
| 1 | `python hud_photo_art.py [photo.png]` | Upscales and stylises the photo onto the 2201×CH canvas, cuts out the windows, draws the 3 bow mirrors and the side walls (`hud_walls.py`), then quantises to 39 colours plus the mirror colour plus the reserved slots. Writes `idx/op/pal6/mirmasks.npy` and `out/F15CS_preview.png`. |
| 2 | `python hud_photo_pic.py` | Writes `out/~F15CS.PIC`, the S mirror masks `~F15C_LS/CS/RS.PIC`, the H/low set (`~F15CH.PIC`, `~F15C.PIC`, `_LH/_CH/_RH`, `_L/_C/_R`) and `pos.json` (mask positions). |
| 3 | `node hud_photo_hud.cjs` | `out/F15C.HUD` is built from factory `factory_HUD/F18.HUD`. It sets the art names, anchors (`ax_s 800`, `ay_s` = canvas anchor y), 3 mirror masks plus positions, and the MFD frame name `~f15c_p` at 0x275. |
| 4 | `python hud_frame_p.py factory_HUD/~F18_P.PIC HUD/~F18S.PIC pal6.npy out/~F15C_P.PIC 46` | Recolours the donor MFD frame into the new palette (section 4). |
| 5 | by hand | In the PT, change the hud string to `F15C.HUD` (F15.PT). Deliver to `C:\Temp\FAoutput\F15C_HUD_N` with `F15_N.PT` plus the official names, and md5-check. |

Reproduces v10 byte-identically from `F15C_src.png`.

### Per-photo constants (top of hud_photo_art.py)
- `HC` is the HUD centre in the photo: the middle of the HUD glass/symbology.
- `E` is the canopy-arch ellipse fitted on the photo (`cv2.fitEllipse` on hand-picked arch points). `ring` = outer(+1) minus inner(-23 px photo).
- `coam` is the coaming/glareshield polygon (photo px). Everything below it is opaque.
- The HUD post rectangles are posts only. The combiner glass stays transparent.
- `S` is the scale. `SHIFT` moves the photo up. `TOP` is extra canvas rows above the old 913 (anchor `AY = 300 + TOP`).
- Side-wall line: `side_walls(can,op, xL, xR, Y0+18, Y0+18, K=0.46)` (section 3).

## 2. Scale and placement rules (Kuoyi)
1. **Scale the WHOLE picture. Never move parts.** Moving only the HUD posts outward breaks the cockpit proportions and was rejected.
2. **HUD post clearance:** the symbology must have clear space on both sides. Measure the inner gap between the posts against the HUD text width and pick the scale from that. F15C: photo ×2.4 was too tight, ×4.3 and ×3.9 too big, ×3.0 still tight, so the final is **×3.3** (×3.0 × 1.1). Under FAex 1280×1024 the post inner edges end up about 265 px apart on screen (x ≈ 505 and 770), with the symbology in between.
3. **Not too much empty space under the HUD text:** the photo was shifted up 60 px at ×3.0, which is 66 px at ×3.3.
4. **Keep the arch top inside the canvas.** If the arch top would be cut, add rows on top (`TOP` = 40 and 60 were both tested OK) and raise `ay_s` by the same amount. Do not crop the arch. Bottom padding stays as is.
5. **Keep the factory-style layout even off-screen.** Kuoyi turns his head left and right with FAex, so the side mirrors at ±52° on the arch stay even if they fall outside 1280 px.
6. **Centre mirror centred on the HUD centre (x = 1100), not on the arch apex.** Photo arches are often slightly off-centre. Solve for the arch parameter t where the ring mid-line crosses x = AX. Side mirrors sit at tC − 52° and at the t whose x mirrors it about AX.
7. Scale every change about the HUD centre (1100, AY). When the picture grows by k, the wall line point and ring edge x scale by k too.

## 3. Window and side-wall rules
- The windows (transparent) must run all the way down to the screen bottom. No sudden end.
- **The cockpit's lower edge only goes DOWN as it goes outward. It never rises.** The side wall outside the canopy arch starts where the cockpit edge (coaming line) meets the arch and continues that edge as a vanishing line down to the canvas side. F15C v10: wall top meets the ring outer edge at y ≈ 877 (x 274 / 1938) with slope 0.46 px per px outward. Kuoyi drew this line in green on v8. Everything outside the ring and above that line is transparent (`op &= outer` before `side_walls`).
- Wall look: light rail band (18 px) on the line, dark lip, grey wall with depth/outward darkening, seams and rivets, light grain. The first 70 px blend with the mirrored, blurred photo edge so there is no seam.

## 4. Colours (must follow)
- The HUD art palette has 64 colours. **Indices 40-63 are RESERVED** for the corner MFD windows (radar/RWR): 40-46 greens/orange, 47-59 grey ramp, 60 black, 61-63 magenta. Copy them unchanged from a factory art (we use `HUD/~F14S.PIC`). Art may use 0-39 only (0-38 art, 39 = mirror glass fill).
- **MFD frame = `~xxx_P.PIC`**, named at .HUD 0x275. It is an 81×80 fmt-0 raw picture with no palette, drawn with the cockpit art's palette. A copied .HUD that still points at the donor's `_P` therefore draws a wrongly coloured frame. Always make the plane its own `_P` by recolouring the donor frame by nearest colour into the new palette. Keep the donor's screen-interior index (F18 = 46) as is. Kuoyi's F6F had the same bug and was fixed with `~F6F_P.PIC` from `~M17_P.PIC` (`C:\Temp\FAoutput\F6F_HUD_P`).

## 5. Mirrors
- Three mirrors are drawn on the arch: housing, highlight, glass in fill colour (118,160,206) = index 39.
- Every glass needs a matching mask PIC (`_LS/_CS/_RS`, plus H and low sets) and its position in the .HUD, or it stays flat blue. FA renders the rear view through the masks.

## 6. Still to do
- The art looks like ink-wash painting (水墨畫) because of the bilateral filter and edge ink on a small photo. Improving it is the next task. A larger source photo would also help.
- F15E: same pipeline with its own photo, `HC`, `E` and `coam`.

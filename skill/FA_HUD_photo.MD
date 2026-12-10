# New FA cockpit + HUD from a real cockpit photo (照片 → FA 座艙 HUD)

**Kuoyi's rule (2026-12-08): from now on, every new HUD is made by the ChatGPT route in section 6.**
Kuoyi paints the cockpit in ChatGPT; Claude cuts it out, scales and places it by the rules below, and builds the files.
Sections 1-5 are the photo route and the rules it produced. Those rules (scale, placement, edges, colours) still apply.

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
- **TARGET CAM colours (Kuoyi, 2026-12-09, proven in FA.EXE and tested on F6F/F15C/F15SE/F35A):** the
  TARGET CAM damage bar and its titles are drawn with three art palette indices stored in the .HUD file at
  **file offset 0x4A8, 0x4A9, 0x4AA** (record 0x2A8-0x2AA, FA.EXE 0x521608-0x52160A; HUD Editor fields
  "Target cam colour 1-3"). The bar (0x43abf1) uses the brightest (R+G+B) of the three; titles use them singly.
  The value comes with the donor .HUD: F18.HUD = 5,0,0 (idx 5 of the NEW palette: grey on F15C/F35A, yellow on
  F15SE), MIG17.HUD = 15,15,15. Kuoyi wants a white bar on black, so **every new HUD: bytes 0x4A8-0x4AA =
  15,15,15 and palette idx 15 = white (63,63,63)** (`hud_photo_hud.cjs` sets them). The earlier "palette slot"
  theory was wrong; it only worked on the F6F because its donor already had 15,15,15. `hud_gpt.py` /
  `hud_mfd_palette.py` still fix idx 0 black + 15/16/23/24 white (harmless, keeps idx 15 white).
- **MFD frame `_P` (.HUD name 0x475):** 81x80 fmt-0 PIC drawn in the art's own palette. Its big centre area
  (interior) must be black/dark in this palette (F6F bug: `~m17_p` interior idx 39 was garbage in the F6F
  palette). Make it with `hud_frame_p.py` from an approved `_P`.
- **Automatic check (no game test needed for these):** `python3 tools/hud_photo/hud_mfd_check.py --png OUT
  HUD/NAME.HUD`. For the low, H and S art it checks: bar colour white, reserved 40-60 equal to a factory
  palette, `_P` present 81x80 with a black interior and a visible frame. Writes `OUT/NAME_mfd.png` (frame +
  bar + the three colours as drawn). Exit 1 on FAIL. It catches both old F6F bugs and the F15C/F15SE grey/yellow bar.
- **MFD frame = `~xxx_P.PIC`**, named at .HUD 0x275. It is an 81×80 fmt-0 raw picture with no palette, drawn with the cockpit art's palette. A copied .HUD that still points at the donor's `_P` therefore draws a wrongly coloured frame. Always make the plane its own `_P` by recolouring the donor frame by nearest colour into the new palette. Keep the donor's screen-interior index (F18 = 46) as is. Kuoyi's F6F had the same bug and was fixed with `~F6F_P.PIC` from `~M17_P.PIC` (`C:\Temp\FAoutput\F6F_HUD_P`).

## 5. Mirrors
- Three mirrors are drawn on the arch: housing, highlight, glass in fill colour (118,160,206) = index 39.
- Every glass needs a matching mask PIC (`_LS/_CS/_RS`, plus H and low sets) and its position in the .HUD, or it stays flat blue. FA renders the rear view through the masks.

## 6. ChatGPT route (the default for every new HUD)

The straight photo route looks like ink-wash painting (水墨畫). Kuoyi now paints the cockpit with his own
ChatGPT account; there is no API key here, and he uploads the result to the thread. The image:
- has a pure magenta (255,0,255) background where the outside world shows (canopy windows),
- has light grey-blue mirror glass (about 150,165,195) on the canopy bow, 3 mirrors,
- has a HUD combiner glass between two posts, with symbology drawn on it.

Run `python tools/hud_photo/hud_gpt.py cfg.json` in a work dir with `out/`. Example config:
`tools/hud_photo/F15C_gpt.json`. Then run `hud_photo_pic.py <ay> <NAME>`, `node hud_photo_hud.cjs <ay> <NAME> <NAME>.HUD`
and `hud_frame_p.py ... out/~<NAME>_P.PIC 46`. The F15C repo files reproduce byte-identically.

What hud_gpt.py does:
1. **Key the background:** `min(r,b) - g > 30` = transparent. **RULE (Kuoyi, 2026-12-10): nothing inside the
   instrument panel / cockpit is ever cut see-through unless Kuoyi says so.** Only the real canopy windows are
   transparent: areas connected to the image border, or enclosed areas bigger than `min_hole` (2000 px). Smaller
   enclosed purple/magenta areas are painted details and stay opaque (F35A v1: a purple icon above the left MFD
   became a hole showing the terrain). Transparent pixels get the colour of the nearest
   opaque pixel before scaling, so magenta does not bleed into the edges.
2. **Remove the HUD glass and symbology:** inside the `glass` box (between the posts' inner edges, from the
   frame top to the glareshield), drop every saturated pixel (`max - min > 35`). Then drop the remaining
   small pieces (< 400 px). Only the grey posts/frame stay. Kuoyi: 去掉 HUD 上的文字.
3. **Wrong inner canopy ring (`inner_ring: true`):** GPT sometimes draws a second ring inside the canopy
   bow (F15C image). Kuoyi: it is wrong, remove it.
   - Fit an ellipse E1 to the outer sides of the 3 window slots between the rings (the outer ring's inner edge).
   - Fit an ellipse E2 to the main window's top edge (the inner ring's inner edge), skipping the HUD.
   - Clear everything between E1 (+8 px) and E2 (-25 px, which also catches lamps hanging below it), except the HUD box.
   - Drop opaque islands inside the arch that are not connected to the cockpit.
4. **Mirrors:** the 3 largest grey-blue blobs (holes filled), ordered L/C/R, become index 39 and the mirror masks.
5. **Scale and place (section 2 rules):** `K = 261 / (post inner gap)`, so the posts keep the approved v10
   clearance around the symbology. The HUD centre goes to (1100, ay). `hud_y` = midway between the glass
   top and the glareshield. Raise `ay` and `ch` together until the arch top fits (F15C: ay 350, ch 963;
   F15EX: 300/913).
6. Palette and `_P` frame as in section 4.
7. **Side edges (`python hud_edge_fill.py edge.json`, run after hud_gpt.py, before hud_photo_pic.py):**
   Kuoyi: the cockpit side edge must continue along its vanishing line all the way to the canopy ring.
   No gaps, no spikes. Give two canvas points on each clean part of the edge (F15C: `F15C_edge.json`)
   and the ring-inner ellipse in canvas coords. Above the line, outside the clean part, the leftovers are
   cut (F15C v13 had a spike on the right). Below the line, gaps are filled by copying the wall along the
   line direction. Check the bottom corners of every new HUD for this.

Delivered and approved:
- **F15C** (classic F-15C panel, inner ring removed): repo `HUD/F15C.HUD` + `HUD/~F15C*.PIC`. `PT/F15.PT` hud string is `F15C.HUD` (it was `av8.HUD`).
- **F15SE** (glass cockpit, from the 2nd GPT image; first named F15EX, renamed because F15SE.PT on `f15e.SH` is the closest F-15EX in the game): repo `HUD/F15SE.HUD` + `HUD/~F15S*.PIC` (base `F15S` keeps `~F15S_LS` within DOS 8.3); `PT/F15SE.PT` hud `gripen.HUD` -> `F15SE.HUD`.
- **F35A** (no-HUD mode above): repo `HUD/F35A.HUD` + `HUD/~F35A*.PIC`; `PT/F35A.PT`, `F35B.PT`, `F35C.PT` use it.

**Aircraft without a HUD (F-35, 2026-12-09):** Kuoyi: the F-35 has no HUD, but FA still draws the
symbology; let it float where the HUD would be. The GPT image has no posts, no glass and no mirrors, so
give `hud_gpt.py` `"K"` (scale) and `"hud_x"` (image x of the HUD centre) instead of `"posts"`, and leave
`"glass"` out. F35A: K 1.3 (canopy arch about the size of F15C's), HUD centre 124 canvas px above the
glareshield top (same gap as F15C), ay 300 / ch 913. Mirrors were drawn into the image first (3 grey-blue
plates on the middle line of the canopy ring at 0 / +-52 deg, dark frame) so the rear view still works.
One HUD serves F35A/B/C.PT (`ptr hudName` + `:hudName "F35A.HUD"`; the PTs had `dword 0` there = no HUD file).

## 7. Still to do
- Photo route art looks like ink-wash painting; solved by the ChatGPT route (section 6).
- F15E and others: ChatGPT route (section 6).

## 8. Delivery checklist (Kuoyi, 2026-12-08, after F15C v13-v15)
Kuoyi approved F15C v15 only after three rounds of fixes. Check every item below before any HUD goes to
his PC. Zoom in on the finished `~xxxS.PIC` (as PNG), not the GPT input.
1. **Background fully removed (去背去乾淨).** Magenta keying is not enough. The HUD glass in GPT images is
   often a low-saturation lavender haze that passes `sat > 35`. `hud_gpt.py` also drops
   `b - max(r,g) > 22` inside the glass box. Zoom on the strip just above the HUD base/glareshield. No
   misty pixels may remain there (v14 had them).
2. **Cockpit edge vanishing lines (座艙邊緣消失線).** Both side edges run straight down and outward along
   the cockpit-edge line to the canopy ring (`hud_edge_fill.py`). The lower edge only goes DOWN outward.
   - **No odd spikes (不要有奇怪的突起):** nothing sticks up above the line. v13 had a spike on the right.
   - **No gaps:** both bottom corners must be closed. v13 had two missing patches.
3. **Wrong inner ring:** if GPT draws a second canopy ring, remove it with the ellipse fits (section 6 step 4).
4. **Mirrors:** the centre mirror sits over the HUD centre (x = 1100). The side mirrors are symmetric about it.
5. **Arch top not cut:** raise `ay` and `ch` together until it fits.
6. **Posts:** the inner gap is 261 art px. There is not too much empty space under the HUD text.
7. **Palette + MFD:** art uses idx 0-38 (39 = mirror glass); idx 15 white (and 0 black). 40-63 are untouched MFD colours. The `_P` frame is regenerated for this plane. .HUD bytes 0x4A8-0x4AA = 15,15,15. Run `hud_mfd_check.py --png` on the .HUD: must say OK, and look at the `_mfd.png` (white bar, readable frame). Only then deliver.
7b. **No see-through holes inside the cockpit** (rule above): `hud_mfd_check.py` FAILs on enclosed transparent areas (20 px up to window size) in the low/H/S art.
8. **Names:** everything is DOS 8.3, including `~xxx_LS` etc. (base name <= 4-5 chars).
9. Re-run the pipeline from the repo inputs and check it reproduces the delivered files byte-identically before committing.

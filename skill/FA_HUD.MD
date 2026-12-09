# FA cockpit HUD (.HUD + ~*.PIC) — notes

Status 2026-12-08. Sources: Kuoyi's explanation, his FAex.py launcher and converters
(`fa_hud_pic2png.py`, `fa_hud_png2pic.py`, kept on his PC in `C:\Temp\FAoutput\_HUD\原始放大\`,
not in the repo), and a comparison with the factory files in `Lib_factory/`.

## 1. Files

| file | what | factory copy |
|---|---|---|
| `XXX.HUD` | per-aircraft HUD/cockpit layout, 4608-byte MZ/PE container like SH/PT. Names the cockpit PICs and their screen positions, plus GEAR/FLAP/BRAKE/HOOK lamps and the `winfont` | `Lib_factory/FA_2.LIB` (46 `.HUD`) |
| `~XXXS.PIC` | the main front-view cockpit art (the picture FAex `largerHUDpic` re-centres) | `Lib_factory/FA_1.LIB` |
| `~XXX.PIC`, `~XXXH.PIC`, `~XXX_L/C/R[H/S].PIC`, `~XXX_P/W.PIC` | `_L/_C/_R` = rear-view mirror masks (see section 6); `_P` = 81x80 MFD (radar/RWR) frame drawn in the art palette (name at .HUD 0x275, see `skill/FA_HUD_photo.MD` sec 4) | `FA_1.LIB` |

The aircraft's PT names its `.HUD` file. Find any factory piece with `grep -i "~F29" Lib_factory/INDEX.txt`,
then `python tools/falib.py unpack Lib_factory/FA_1.LIB <outdir>`.

## 2. HUD PIC format (type 1, run-length cut-out)

Verified against the FA.EXE loader `0x4B7CD0` and blitter `0x4B7FE0` (from `fa_hud_png2pic.py`):

```
+0x00 u16 1           +0x02 u32 width     +0x06 u32 height
+0x0A u32 pixel block offset (0x40)       +0x0E u32 pixel block size
+0x12 u32 palette offset                  +0x16 u32 palette size (192 = 64 colours, 6-bit VGA; 0 = none)
+0x1A u32 run list offset                 +0x1E u32 run list size = (runs + 1) * 10
run = {y i16, x1 i16, x2 i16, src u32 (offset in pixel block)}, list ends with y = -1.
```

Pixels not covered by a run are transparent (the 3D world shows through).
**Palette rule:** the loader copies the PIC palette over the global palette at `0x583DC0`;
never ship more than 64 colours or the terrain/sky colours break. Each aircraft has its own
64-colour cockpit palette; the converter keeps a table of them taken from the factory PICs.
**Reserved palette slots 40-63 (found 2026-12-08 with the F15C test):** the corner MFD windows
(other view, target, RWR, radar) are drawn with cockpit-palette indices, so every factory HUD PIC keeps
40-46 = radar/RWR colours (bright green, orange, magenta, light/mid/dark green, near-black green),
47-59 = frame grey ramp (63..0), 60 = black, 61-63 = magenta. New cockpit art may only use indices
0-39 (mirror glass colour included) and must copy 40-63 from a factory PIC, else the MFDs turn into
light green boxes with wrong frames.
Mirror mask PICs like `~F29_RS.PIC` have no palette (size 0) and use the current one.
TARGET CAM bar/title colours (2026-12-09, from FA.EXE): .HUD file bytes 0x4A8/0x4A9/0x4AA (record 0x2A8-0x2AA,
0x521608-0x52160A) are art palette indices; the damage bar uses the brightest of the three. Our HUDs use
15,15,15 with idx 15 = white. Check any .HUD with `tools/hud_photo/hud_mfd_check.py` (see
`skill/FA_HUD_photo.MD` section 4).

## 3. Large HUD art for high resolutions (Kuoyi's FAex workflow)

FA only supports an 800x600 cockpit. Kuoyi's launcher `FAex.py` (`release/hitbox_scale/FAex.py`; it patches
the running FA.EXE in memory, the EXE file is not changed) has these config keys:

- `forceResolution` + `resolutionWidth/Height` (e.g. 1280x1024; choose 1024x768 in sim options),
- `hudPatch` (show the HUD art at any resolution),
- `hudCenter` (centre the 600 px HUD vertically: HUD clamp at `0x406D1B` set to `(h+600)/2-1`),
- `largerHUDpic` (the HUD blit call at `0x4074B1` goes through a stub that moves x by -300).

So the large HUD PIC is the factory art (for example `~F14S.PIC`, 1601x613) placed at x=300, y=0 on a
**2201x913** canvas (300 px padding left, right and below). Kuoyi painted the instrument panel into the
padding by hand and kept the original art unchanged. Some art is wider (`~B2S` 2337x933, `~F117S` 2685x933,
`~EF2S/~F16S/~SU35S` 2280x913, `~F29S` 2235x913).

Converters (Kuoyi's, Python + Pillow):
- `fa_hud_pic2png.py IN.PIC [OUT.png] [--pad 300]`: PIC -> padded PNG, transparent = magenta (255,0,255).
- `fa_hud_png2pic.py IN.png [OUT.PIC] [--dither] [--palette-from REF.PIC]`: PNG -> PIC, magenta or
  alpha < 128 = no run; colours quantised to the plane's 64-colour palette picked by file name.

## 4. Factory bug fixed: F-29 right mirror mask

- `~F29_RS.PIC`: the factory file is wrong art (269x272). Kuoyi's fix is the left panel `~F29_LS.PIC`
  (146x241) mirrored left-to-right (checked pixel by pixel).
- `F29.HUD`: one i16 changed at file offset `0x3D3`: -28 -> 73. After the PIC names at `0x33C..0x3A4`
  (`~f29_l/c/r`, `_lh/ch/rh`, `_ls/cs/rs`) there are 9 (x, y) pairs from `0x3B1`, one per piece:
  `(-242,21) (-70,-93) (189,19) | (-578,51) (-163,-223) (457,47) | (-738,72) (-208,-278) (595,-28)`.
  The fixed value is the y of `~f29_rs` (the S set), now 73, level with `~f29_ls` (72).
  These pairs are the top-left offsets of the L/C/R panel PICs from the HUD centre for the low, H and S sets.
  Confirmed by FA.EXE: these are the panel (x, y) positions, see section 6.

## 5. Where things live

- Repo `HUD/`: the finished large HUD art of 25 factory aircraft + `~F6FS.PIC`, `F6F.HUD`, the F-29 fix,
  plus the ToolKit `ITEM.DAT/PROJECT.DAT/README.TXT` of Kuoyi's old `_HUD.LIB` project.
- `JKP601_H.LIB` (`LIB/JKP601.txt` H rule, explicit names): all 28 game files of `HUD/`. It replaces
  `_HUD.LIB`. Only use it with FAex `largerHUDpic`; at plain 800x600 leave it out.
- Factory originals: **`factory_HUD/`** = all factory HUD files already unpacked (46 `.HUD`, 229 `~*.PIC`, 12 HUD/window fonts; `files.txt` lists them). Everything else: `Lib_factory/` (`INDEX.txt` lists every file and its LIB).

## 6. .HUD record field map (decoded from FA.EXE, 2026-12-08)

FA.EXE copies the first 690 bytes of the 699-byte CODE record to `0x521360` (`0x406193`) and reads
fields by absolute address, so "offset" below = address - 0x521360 = CODE offset (file offset = +0x200).
Full table with types: `tools/hud_core.js` (`FIELDS`); checked by `node tools/test_hud_core.cjs`
(all 46 factory HUDs + repo HUDs round-trip byte-identical).

- Three resolution sets: **low** = 320x200 (and other sizes), **H** = 640x480, **S** = 800x600 (`0x406300`).
  FAex `hudPatch` NOPs the 800x600 checks so higher resolutions use the S set.
- `0x01 / 0x0E / 0x1B` cockpit art PIC name (13 bytes) for low / H / S; `0x28 / 0x2C / 0x30` (x, y) anchor =
  the art pixel put on the HUD centre (`0x407480`: blit at centre - anchor).
- `0x38` HUD font base name (`"%s%d%d"` -> HUD00/01/11.FNT), `0x51` HUD symbol font, `0x297` winfont, `0x72` HUD colour index.
- `0x62` HUD box (x, y, w, h from the HUD centre), `0x6A` second box, `0x231` low-altitude box shown when
  `0x23E` > altitude value. These and the text positions `0x265` (GEAR/FLAP/BRAKE/HOOK lines, words at `0x245`
  8 bytes each), `0x269 / 0x26D / 0x271` are in 320x200 units, shifted left 1 when the screen is wider than 320 /
  taller than 240 (`0x47a5a0`). `0x241` message text (x, y) is not scaled.
- `0x138` panel count (max 3); panel names `0x13C` (low), `0x163` (H), `0x18A` (S), 13 bytes each L/C/R;
  panel (x, y) = top-left from HUD centre at `0x1B1` (low), `0x1BD` (H), `0x1C9` (S). **These "panels" are the
  rear-view mirror masks** (FA.EXE 0x406608 loads them, 0x4075d0 draws): the game renders the rear 3D view into a
  buffer sized to the largest mask, then blits it through each mask's run list at centre + (x, y). The mask
  (index 0, no palette, fmt 1, runs at the next 16-byte boundary, 10-byte terminator) equals the mirror-glass
  colour area of the art. If the art's mirror is made bigger, the mask must be remade from the new glass area
  (and x/y changed if its top-left moves), else the new glass stays a flat colour. Done 2026-12-08 for
  F18/F29/RAF (glass cut at the old 600-line bottom). Earlier notes wrongly called these side/top frame
  pieces seen when the view pans.
- `0x1E1..0x230` three instrument blocks (position x/y scaled + values; meaning guessed).
- **Weapon mode** (`0x406e24..0x406f6c` -> `[0x521694]`: 1 NAV, 2 ILS, 3 CCIP, 4 LCOS, 5 ARM, 6 HAB; labels at
  `0x4ec000..`): for a bomb-type store (JT flag `0x10`), **`0x239` != 0 -> CCIP**, else **`0x23A` != 0 -> HAB**
  (level bombing, B-2/BMBROH), else plain ARM. Factory HUDs with `0x239` = 0: B2, BMBROH, F104, F14, MIG17,
  MIG21, SEAHAR, SU33, YAK141. That is why F6F (built on MIG17.HUD) had no bomb CCIP; F6F_1.HUD sets it to 1.
  Full rule: record byte `0x000` != 0 (all factory 0) forces NAV always. Otherwise no usable weapon -> NAV, which
  becomes ILS near the home runway/carrier at low altitude; JT flag `0x80` (gun) -> LCOS; bomb as above; any other
  weapon -> ARM. NAV/ILS/LCOS/ARM have no .HUD setting; only `0x000`, `0x239`, `0x23A` affect the mode.
- `0x2A8..0x2B1` misc bytes/words (unknown); `0x2B2..0x2BA` constant, not copied by the game.

## 7. HUD Editor

`tools/hud_editor.html` (+ `tools/hud_core.js`): opens repo `HUD/` files, the 46 factory HUDs in `factory_HUD/`,
or local `.HUD/.PIC/.LIB` files; draws the cockpit art and panel PICs at their in-game places for
320x200 / 640x480 / 800x600 / FAex 1280x1024 (largerHUDpic -300), plus HUD boxes, texts and instruments;
everything can be dragged or typed; saves the .HUD with only the changed bytes.

## 8. New cockpit from a real photo
See `skill/FA_HUD_photo.MD` (F15C, tools/hud_photo/).

## HUD / message colour auto switch (FAex, 2026-12-08)

FA draws all HUD text and lines with one palette index, the .HUD colour byte `0x72` (`[0x5213D2]`), loaded with
`mov cl,[0x5213D2]` at `0x406AD6`, `0x4073B5`, `0x4074C8`, `0x40A8E8` and set through `0x497680` (`0x55BE18`).
The bottom system messages (`0x405E50`, called at the end of the HUD draw) use the same colour, so a black HUD
makes them vanish over the cockpit art. The .HUD has no separate message colour.

FAex.py fixes this in memory only (FA.EXE file unchanged), Kuoyi tested OK 2026-12-08 (FAex_6):
- `autohudColor = true`: at `0x406AD6` (before the cockpit art, so only the 3D view is read) sample the HUD box
  (`0x5213C2`, from HUD centre `0x521D94`) widened 2x / 1.5x; more than half the pixels bright -> black, else light
  green. The other three loads reuse that colour, so the whole HUD stays one colour (per-string colours looked wrong).
- `autoMsgColor = true`: the two text calls in `0x405E50` (`0x405EB7`, `0x405F1E`) pick the colour per message line
  by the same majority vote over the pixels under the line.
- `false` = game default. Stub sources and emulator test: `tools/faex_hudcolor/`.

# FA cockpit HUD (.HUD + ~*.PIC) — notes

Status 2026-12-08. Sources: Kuoyi's explanation, his FAex.py launcher and converters
(`fa_hud_pic2png.py`, `fa_hud_png2pic.py`, kept on his PC in `C:\Temp\FAoutput\_HUD\原始放大\`,
not in the repo), and a comparison with the factory files in `Lib_factory/`.

## 1. Files

| file | what | factory copy |
|---|---|---|
| `XXX.HUD` | per-aircraft HUD/cockpit layout, 4608-byte MZ/PE container like SH/PT. Names the cockpit PICs and their screen positions, plus GEAR/FLAP/BRAKE/HOOK lamps and the `winfont` | `Lib_factory/FA_2.LIB` (46 `.HUD`) |
| `~XXXS.PIC` | the main front-view cockpit art (the picture FAex `largerHUDpic` re-centres) | `Lib_factory/FA_1.LIB` |
| `~XXX.PIC`, `~XXXH.PIC`, `~XXX_L/C/R[H/S].PIC`, `~XXX_P/W.PIC` | other cockpit pieces (side panels for left/centre/right views, etc.) | `FA_1.LIB` |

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
Side-panel PICs like `~F29_RS.PIC` have no palette (size 0) and use the current one.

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

## 4. Factory bug fixed: F-29 right side panel

- `~F29_RS.PIC`: the factory file is wrong art (269x272). Kuoyi's fix is the left panel `~F29_LS.PIC`
  (146x241) mirrored left-to-right (checked pixel by pixel).
- `F29.HUD`: one i16 changed at file offset `0x3D3`: -28 -> 73. After the PIC names at `0x33C..0x3A4`
  (`~f29_l/c/r`, `_lh/ch/rh`, `_ls/cs/rs`) there are 9 (x, y) pairs from `0x3B1`, one per piece:
  `(-242,21) (-70,-93) (189,19) | (-578,51) (-163,-223) (457,47) | (-738,72) (-208,-278) (595,-28)`.
  The fixed value is the y of `~f29_rs` (the S set), now 73, level with `~f29_ls` (72).
  So these pairs are most likely the screen offsets of the L/C/R pieces for each of the three sets (plain, H, S).
  This is the start of the `.HUD` field map; the rest is not decoded yet.

## 5. Where things live

- Repo `HUD/`: the finished large HUD art of 25 factory aircraft + `~F6FS.PIC`, `F6F.HUD`, the F-29 fix,
  plus the ToolKit `ITEM.DAT/PROJECT.DAT/README.TXT` of Kuoyi's old `_HUD.LIB` project.
- `JKP601_H.LIB` (`LIB/JKP601.txt` H rule, explicit names): all 28 game files of `HUD/`. It replaces
  `_HUD.LIB`. Only use it with FAex `largerHUDpic`; at plain 800x600 leave it out.
- Factory originals: `Lib_factory/` (`INDEX.txt` lists every file and its LIB).

## 6. Next: HUD Editor

Planned web page: open both factory-size and large HUD PICs (show/add the 300 px padding, magenta
transparency, 64-colour palette per plane, save byte-compatible PIC), and edit `.HUD` files (piece
names and positions first, from section 4).

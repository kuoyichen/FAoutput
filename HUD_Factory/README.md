# HUD_Factory: factory Fighters Anthology cockpit HUD files

Unpacked from the factory LIBs in `Lib_factory/` (2026-12-08) so the original HUD files can be taken
directly, without unpacking a LIB. Do not edit these: they are the reference copies.

| files | what | from |
|---|---|---|
| `*.HUD` (46) | cockpit HUD layout records | `FA_2.LIB` |
| `~*.PIC` (229) | cockpit art: `~XXX` (320x200), `~XXXH` (640x480), `~XXXS` (800x600), panels `_L/_C/_R` (+`H`/`S`), `_P` | `FA_1.LIB` |
| `HUD*.FNT`, `HUI*.FNT`, `WIN*.FNT`, `WII*.FNT` (12) | HUD, HUD symbol and window fonts | `FA_1.LIB` |

`files.txt` lists every file (the HUD Editor reads it). Format notes: `skill/FA_HUD.MD`.
Kuoyi's large 2201x913 art for high resolutions (FAex `largerHUDpic`) is in `HUD/`.

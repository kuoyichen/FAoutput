# RAB — Rabaul / New Guinea theater (late July 1942), real scale

Story (Kuoyi 2026-12-18): after the Japanese took Lae and Salamaua (8 March 1942), Tainan Kokutai Zeros at Lae and the
Rabaul bombers crossed the **Owen Stanley Range** to raid the Port Moresby fields (until the end of July 1942, AWM Journal 34).
The Finisterre Range is on the map too (its raids on Gusap/Nadzab were Nov-Dec 1943, when Lae was already Allied; Kuoyi
picked the 1942 version).

Map name **RAB** (3 letters). Files: `MAP/RAB.T2`, `MAP/RAB.MM`, `MAP/RAB.PIC` (editor map), `MAP/IFMRAB.PIC` (in-flight
map), 298 ground tiles `MAP/RABAUL_tiles/RAB0..RAB297.PIC` (numbered tiles like stock WTA0..67: `tmap X Y TILE ROT`).

- **First map larger than 256 cells: 320 x 320 cells** of 8192 ft = 799 km square, true scale (equirectangular at 7 S),
  SW corner 145.45 E 10.65 S. Rabaul, the Gazelle Peninsula, New Britain, the Huon Peninsula (Finisterre / Saruwaged),
  Lae-Salamaua, Wau/Bulolo, Kokoda, Buna-Gona, Port Moresby, Milne Bay, Madang. T2 header: extent 320<<21, 40x40
  blocks. IFMRAB.PIC is 320x320 (stock IFM size follows the map: IFMEGY 200, IFMWTA 256).
- Heights: AWS terrarium z10, 0.5*mean + 0.5*max per vertex, real (1 step = 256 ft), slopes capped at 6 steps/cell,
  max 47 steps (12,000 ft). Pads flattened under every airfield + Rabaul / Port Moresby; objects get ALT = pad height
  (Wau 3,600 ft, Bulolo, Kokoda, Vunakanau on the plateau).
- Land cover: ESA WorldCover 10 m (9 tiles S12..S06 / E144..E150, read at 40 m). Modern built-up outside the 1942
  settlements -> grass. `paint.py` tile budget (<= 298 of 300): 5 generic all-land tiles (rainforest x2, kunai grass,
  mixed, swamp) with random rotation; 181 unique tiles painted from the land cover, chosen by distance to the key
  areas; the rest of the coast = one tile per 4x4 land/sea cell pattern shared through its 4 rotations (smoothed shore).
  1,905 tmap.
- Objects (`objects.py`, sources in its header): 16 airfields, ONE DTSTRP each at the real position and runway heading (Japanese: Lakunai, Vunakanau, Lae, Salamaua, Gasmata; Allied: Jackson 7-Mile, Kila 3-Mile, Wards 5-Mile,
  Berry 12-Mile, Schwimmer 14-Mile, Durand 17-Mile, Rogers 30-Mile, Milne Bay No.1, Wau, Bulolo, Kokoda); Rabaul town,
  wharves, fuel, 8th Fleet HQ; Lae hangars/workshops (Guinea Airways, SE end), Voco Point wharf; Port Moresby town,
  wharf, fuel, camps; guns (KS12 = Type 88 75 mm / 3.7-inch, M1939 = 25 mm / Bofors, ZPU = .50 cal; manned react $c000);
  Simpson Harbor: Chokai (TAKAO), Tenryu/Tatsuta/Yubari (NAGARA 1942), Mutsuki/Yayoi/Uzuki (MURA), 5 marus (CARGO2),
  barges; Gona/Basabua beachhead (Ayatosan Maru, barges, Yokoyama Force troops); one Allied supply ship each at Port Moresby
  and Milne Bay. Japan = nationality3 136 (sides4 index 8 = $80), Allied = 0. Warships and guns fire at aircraft, marus
  and barges do not. No aircraft (missions add them). Time 09:30.
- `declutter.py`: no overlaps (Pearl Harbor rule); docks must sit on the shore (20-80% land), buildings/guns on land,
  ships on open water. 185 objects, 2 Moresby fuel tanks dropped (inside the town block).

Rebuild: `python3 stage1.py; python3 stage2.py; python3 footprints_run.py; python3 t2.py; python3 paint.py;
python3 t2.py final; python3 declutter.py; python3 mm.py; python3 edpic.py;
python3 ifm.py /tmp/rb/out/RAB.T2 /tmp/fa1/IFMWTA.PIC /tmp/rb/out/IFMRAB.PIC; python3 viewcheck.py /tmp/rb/view;
python3 ../objcell_check.py /tmp/rb/out/RAB.T2 /tmp/rb/out/RAB.MM /tmp/rb/out/RAB.T2` (v8 adds plateau.py + a second `t2.py final` after declutter.py)
(WorldCover tifs in /tmp/rb/wc, /tmp/fa1 = unpacked Lib_factory/FA_1.LIB, rasterio + scipy, node). `overview.py out.png
[lon0 lat0 lon1 lat1 px]` draws the tile mosaic with objects (tools/img/rabaul).

## v8 (RAB_8, Kuoyi 2026-12-18: Salamaua tent floating; airfields need a flat plateau)
- T2 heights are cell CORNERS (H[r,c] = SW corner) and FA interpolates, so one flattened cell is not flat. plateau.py
  (after declutter): every corner vertex of the cells under each runway and the objects within 12,000 ft gets one height
  (0 if a vertex belongs to a sea cell, else the median); `t2.py final` applies it and ramps the neighbours.
  Rebuild order now: ... t2.py final; declutter.py; plateau.py; t2.py final; mm.py ...
- mm.py object height = bilinear interpolation of the 4 corners (ships 0).

## v7 (RAB_7, Kuoyi 2026-12-18)
- Every airfield = STRIP4M.OT (SH/RNWY4M.SH: stock RNWY4 main runway only, 764 x 4,308 ft, fixed-wing; DTSTRP is
  helicopter/VTOL only). declutter slides each runway up to 10,000 ft (same or reversed heading) to lie fully on land
  cells + drawn land: Lakunai 2,059 ft (reversed), Gasmata 1,897, Salamaua 1,000, Kila 600, the rest in place.

## v6 (RAB_6, Kuoyi 2026-12-18: objects on water, black edges on the sea texture, terrain x4)
- Coast like stock WTA (skill/FA_map.MD sec 13): land cell = land >= 0.8; inside unique tiles any cell with > 2 % open-sea
  water becomes a sea cell (`t2.py final` rewrites the T2 with paint.py's mask). Shore drawn on sea cells, water 255,
  no 255 within 2 px of a land cell (also across tiles: coast pattern key = 4x4 cells + neighbour land cells).
  Each airfield keeps one land cell within 2,000 ft (Lae, Salamaua, Gasmata, Kila).
- Heights x4 (`RAB_HX`), land cells touching the sea <= 2 steps, slope <= 12 steps per cell, pads x4.
- declutter.py tests drawn.py (what FA draws), not WorldCover: airfields slide (same or reversed heading) until the whole
  strip is on land cells + drawn land; buildings on drawn land; guns/troops on land cells first; docks 30-70 % drawn land,
  the rest FA sea; ships with margin 100 % on FA sea. viewcheck.py: 0 objects on the wrong surface.

## Lesson: airfield count (RAB_1..RAB_5, Kuoyi 2026-12-18)
RAB_1 opened in the mission editor but every mission stopped at start with "Fatal error: Not enough memory." FA.EXE calls
that fatal (0x44a420) for many failures, incl. an object that fails to start (0x4a77f9 -> 0x4a7827). Bisect: 190 tiles,
no tiles, 256x256 IFM, a 256-cell squeezed map (RAB_NC=256), ALT 0 -- all still failed; no objects (RAB_T2) and ONE
DTSTRP per field (RAB_T3, 16 airfields) worked. Cause = 56 DTSTRP pieces (each is an airbase); Midway's 9 and Pearl's 12
were fine. Exact limit between 16 and 55 unknown. RAB_5 = one DTSTRP per field. With RAB_T3: 320 cells, 298 tiles, 320x320 IFM and
objects at pad height all work.
Diagnostic switches: RAB_TILES=n (paint), RAB_NOTILES / RAB_NOOBJ / RAB_ONESTRIP (mm), RAB_NC=256 (whole pipeline).

Last step of every rebuild (Kuoyi 2026-12-18 sink rule, skill/FA_map.MD): `python3 ../objcell_check.py /tmp/rb/out/RAB.T2 /tmp/rb/out/RAB.MM /tmp/rb/out/RAB.T2` -- cells under ground objects get type 0 (not sea); RAB_9 fixed 4 cells.

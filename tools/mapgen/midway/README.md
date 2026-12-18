# MDW — Midway theater (4 June 1942), real scale

Map name **MDW** (3 letters: FA loads `<first 3 letters>.T2`, see ../pearl/README.md). Files: `MAP/MDW.T2`, `MAP/MDW.MM`,
`MAP/MDW.PIC` (mission-editor map), `MAP/IFMMDW.PIC` (in-flight map), 14 ground tiles `MAP/MIDWAY_tiles/MWxxxyyy.PIC`
(`tmap_named mwxxxyyy X Y`).

- Grid 256 x 256 cells of 8192 ft = 639 km square, true scale (equirectangular, scale true at 29.3 N). Sand Island sits 330 km
  from the west edge and 230 km from the south edge: Kure Atoll, Midway, Pearl and Hermes Atoll and the whole 4 June battle
  area (Kido Butai ~150 NM NW, Task Forces 16/17 ~150-200 NM NE) are inside. Longitudes past 180 stay continuous (-180.5).
- No DEM: the atolls rise < 12 m, every height is 0.
- Land/lagoon from Sentinel-2 L2A 10 m (AWS sentinel-cogs; ESA WorldCover has no tiles here): `s2fetch.py` (TCI + B08 on a
  0.0001 deg grid, cloud-free 2024 scenes), `atoll.py` classes: NIR > 1000 = land or surf; land = survives a 50 m opening
  (holes filled, so the modern asphalt runways become island); shallow lagoon = bright green water; atoll = filled reef
  ring; the rest of it = deep lagoon. Sand Island's post-war runways are painted as sand/scrub (1942 had none there).
- `terrain.py` (v3, Kuoyi 2026-12-18 "black edges on the sea"): drawn like the stock coasts. EVERY cell is a sea cell
  (colour 255, type 1; no Midway cell is more than 29% island); islands, beaches, surf and the shallow lagoon are opaque
  tile texels drawn over the sea cells, ocean and deep lagoon are 255 (transparent) so FA's own sea shows. v1/v2 made
  the atoll cells land cells with painted water, and a seam showed where painted water met FA's sea. Smooth world-space
  colour blobs (no per-pixel random). The 1942 runway triangle is painted on Eastern Island. Also writes
  /tmp/mw/ifm_src.T2 (atoll cells marked land) for the in-flight map.
- `objects.py` (sources in its header): Eastern Island's 1942 runway triangle painted in the ground plus ONE STRIP4M (runway-only cut
  of stock RNWY4, made by the Rabaul thread; DTSTRP only takes helicopters/VTOL) on the main runway (one airfield object per field: many DTSTRP pieces = "Not enough memory", Rabaul lesson), Sand Island seaplane base/hangars/ramps, Cable Station, Pan Am hotel, radio
  station, Marine barracks + CPs, power houses, fuel tanks; 56 guns of the 6th Defense Battalion (Sand Island batteries
  clockwise from the NW corner as in the NHL list; Eastern Island 7-inch + naval 3-inch on the south shore near the
  western tip, 3-inch AA, 5-inch, 37 mm, 20 mm) with stand-ins KS12 (3"), KS19 (5"/7"), M1939 (37 mm), ZPU (20 mm);
  both fleets: Kaga/Soryu/Akagi at their sinking/scuttling positions, Hiryu where Enterprise's scouts found her (16:45),
  battleships/cruisers/destroyers around them (heading 070); Yorktown where she sank, Enterprise and Hornet near the
  06:30 rendezvous 31-30N 176-30W with their screens (heading 090); USS Nautilus near the Kido Butai. No aircraft.
- `declutter.py` (uses ../pearl/declutter.py footprints): runways fixed, buildings/guns moved onto the islands clear of
  each other, ships on open water. `dcview.py out.png` = atoll layout, `overview.py out.png` = theater.
- Ships: `react $c000 $0 $0`; guns (Kuoyi 2026-12-18): 14 of 56 kept (lead gun per battery + one 37 mm), only ACTIVE_GUNS (2 heavy 3-inch AA) react $c000, rest react $0, skill 2, searchDist 25. US nat 0,
  Japan nationality3 136, sides4 index 8 = $80. Time 08:00 (06:30 = night sky in FA; hours before 7 look dark).

Rebuild: `python3 s2fetch.py; python3 atoll.py; python3 terrain.py; python3 footprints_run.py; python3 declutter.py;
python3 mm.py; python3 edpic.py; python3 ../pearl/ifm.py /tmp/mw/ifm_src.T2 /tmp/fa1/IFMWTA.PIC /tmp/mw/out/IFMMDW.PIC`
(needs /tmp/fa1 = unpacked Lib_factory/FA_1.LIB, rasterio + scipy, node).

v5 (Kuoyi 2026-12-18): parked on the runway over a sea cell = sank. terrain.py sets type 0 (colour stays 255) on the 5 cells under objects (OBJCELLS; MDW_VARIANT=A confirmed). Check: `python3 ../objcell_check.py /tmp/mw/out/MDW.T2 /tmp/mw/out/MDW.MM`.

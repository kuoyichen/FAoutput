# PEARL — Pearl Harbor / Hawaii theater (7 Dec 1941), real scale

**Map file names must be 3 letters** (PHA, like WTA/BAL/NSK): the mission editor lists PEARL.MM but then loads `<first 3 letters>.T2` ("LoadFile: can't load PEA.T2", Kuoyi 2026-12-17). Tile names (tmap_named) are free.

Output: `MAP/PHA.T2`, `MAP/PHA.MM`, `MAP/PHA.PIC` (mission-editor map) + 200 ground tiles `MAP/PEARL_tiles/PHxxxyyy.PIC`
(loaded by `tmap_named phxxxyyy X Y`, like KURILE's K*.PIC). All names 8.3.

- Grid 256 x 256 cells of 8192 ft = 639 km square, true scale (equirectangular around Ford Island, 21.3649 N 157.9603 W,
  which sits 274 km from the west edge and 200 km from the south edge): Niihau/Kauai .. Maui, north half of Hawaii island,
  ~440 km of open sea north of Oahu (Kido Butai launch area).
- Land/sea + land cover: ESA WorldCover 10 m 2021 (S3 COG tiles). 1941 look: modern built-up outside the 1941 towns/bases
  becomes cane/pineapple fields; the 1977 reef runway off Honolulu is removed.
- Heights: AWS terrarium z10, per vertex 0.5*mean + 0.5*max, real heights (1 step = 256 ft, max 45). 4x4 cells under every
  airfield/building cluster flattened; objects get ALT = their pad height (Wheeler/Schofield 1024 ft).
- Tiles: 256x256, 128 ft/px; land texture copied from stock WTA tiles (forest WTA33, shrub WTA32, grass WTA30, fields WTA51/52,
  towns WTA1) shifted along the 192-207 land ramp; water inside land cells = 248-251, beach 217-223, sea = 255 transparent.
  tdic: mask 1 = 4x4 sub-cells fully opaque, mask 2 = fully transparent, rows south first (PIC row 0 = north).
- Objects (`objects.py`): 12 airfields (Ford Island, Hickam, John Rodgers, Wheeler, Kaneohe, Ewa, Bellows, Haleiwa + Lihue,
  Puunene, Molokai, Hilo), Navy Yard, 1010 dock, submarine base, CINCPAC, oil tank farms, Schofield and other Army posts,
  Honolulu, Opana radar; 67 US ships at their 7 Dec 1941 berths (Wikipedia list "Ships of Pearl Harbor attack") with stand-in
  NTs: battleships IOWA, heavy cruisers NORL, light cruisers STLOU, destroyers FLETCH, submarines BALAO, tenders/aux CARGO/CARGO2,
  oilers TANKER. US = nationality3 0, sides4 Japan $80, time 7 55.

Rebuild (cloud): `python3 stage1.py; python3 stage2.py; python3 paint.py; python3 t2.py; python3 mm.py; python3 edpic.py`
(needs /tmp/fa1 = unpacked Lib_factory/FA_1.LIB for the WTA tiles, rasterio + scipy, WorldCover tifs in /tmp/ph/wc).

## Lesson: MM name strings
Names in obj/special blocks must be wrapped in 0x01 bytes (`name \x01Ford Island NAS\x01`), like every stock MM. PHA_2 wrote plain names: the editor showed no objects and the mission crashed at start. Fixed in PHA_3.

## In-flight map IFMPHA.PIC
At mission start FA loads `IFM<map>.PIC` (stock IFMWTA.PIC etc. in FA_1.LIB). PHA_3 lacked it -> `LoadFile: can't load "IFMPHA.PIC"`. `python3 ifm.py PHA.T2 IFMWTA.PIC IFMPHA.PIC` builds it (256x256, 1 px/cell, north up). Shipped from PHA_4.

## v5 (2026-12-17): no overlapping objects, calmer ground textures
- Overlaps: `python3 footprints_run.py` (top view of every face each object's SH draws, via shfoot.cjs + tools/sh_editor_core.js, 40 ft cells -> footprints.json), then `python3 declutter_run.py` -> objects_dc.json (objects.py loads it). Order: airfields (slid/turned 90 deg steps to sit on land as much as possible), docks/cranes, ships (battleships first, moved up to 1500 ft on water), buildings (up to 900 ft, centre on land). No room -> dropped (declutter_log.txt). `dcview.py out.png` draws the harbor layout. FA objects are about 3x real size, so a true-scale harbor cannot hold every 1941 ship: 282 -> 239 objects.
- Ground palette (DAY2.LAY, read at offset 1427+3*i): 192-197 greens light->dark, 198 white, 199-207 sand -> dark brown, 208-216 teal, 217-223 blue-teal. v1-v4 shifted the green stock tiles into the brown/white range -> harsh mosaic. Now vegetation uses stock WTA30/32/33 as is, crop = light greens, bare = 201-203, city WTA1 squeezed to 200-204, beach 199-201, 5x5 majority filter on land cover.
- TANKER.NT is a fuel truck: Neosho/Ramapo now CIM.NT (Cimarron-class oiler, which Neosho was).
- v6: an airfield that still sits under 95% on land (Ford Island, Kaneohe) is moved to the nearest open land (>=98% land, clear of every 1941 building/berth footprint + 120 ft) within 40,000 ft (Kuoyi: the island is smaller than the airfield). Ships get `react $0 $0 $0` (Sunday morning: they ignore everything until a mission sets a reaction).
- v10: two KS12.NT (85 mm heavy AA, flak bursts) on Ford Island (objects.py AAA, placed by declutter after the docks) and the ready-duty destroyer Monaghan (ACTIVE_SHIPS) are manned: skill 2, `react $c000 $0 $0` (attack fighters + bombers), searchDist 25. Every other ship stays at react 0.
- v9: Helm starts where Kuoyi pinned it (west of Ford Island, `python3 route.py Helm -157.96997 21.36320`) and sails straight down the main channel.
- v8: a map object can carry waypoints (stock ~UKR*.MM do it: `waypoint2 N ... w_for <alias>` after the object). `python3 route.py Helm` plans the destroyer Helm's way out of the harbor: A* on a 40 ft grid, blocked = land + every other object's footprint, grown by half-beam + 80 ft; straight legs that stay in free water -> route.json; mm.py writes the ship at the route start, heading along the first leg, with ship waypoints (`w_flags $4`, `w_pos2 1 0 X 0 Z`, `w_speed 17` = 10 kt, `w_wng 1 0 256 0`, react 0). Ward (nearest to the mouth) already lies at the channel mouth, so Helm (historically under way at 07:55) was used.
- v11: Kido Butai strike (strike.py, exec'd by mm.py). Akagi/Kaga/Shokaku (AKAG/KAGA/SHOK.NT, nationality3 136 = Japan enemy) at 24.9N, ~200 NM north of Oahu (historical 26N launch point is past the map's north edge), heading 180 at 24 kt (w_speed 40) to 22.15N. Each carries 9 planes of one type on the aft deck (0 ft / speed 0 = deck start), one wing per carrier (`wing 10..12 m`, `wng 1 0 2048 0`): Akagi ZERO21 sweep over Pearl Harbor + Hickam (`$ffff` sd 10), Kaga B5N torpedo run from the SE on West Virginia (anti-ship tuple `$2000 $8000 $0`, preferredTargetId2), Shokaku D3A dive on Hickam Hangar Line (skill dive geometry S 0.3681*Ay, A 0.10665*Ay, Ay 12,000 ft). All return via Kaena/Kahuku and land with `w_goal 34` at their own carrier's initial X/Z. obj() gained nat/react/extra and fills NAMEALIAS (name -> alias) for targets.
- v11 also: Ford Island NAS (already moved to Aiea) pushed a further 3,000 ft north (declutter.py NUDGE_N, re-fit on >=98% land clear of all footprints); Monaghan no longer manned (ACTIVE_SHIPS empty), only the two Ford Island AA guns fire.
- v12 (Kuoyi): KAGA.NT is the modern JS Kaga -> torpedo carrier is now Soryu (SORY.NT). Two Yukikaze-class escorts (YUKI.NT: Yukikaze, Isokaze). Not historical, for testing: the fleet sits ~14 NM south of Pearl Harbor (21.10N, about 5 minutes' flight), heading north at 24 kt to 21.21N; routes go straight in (rendezvous 3 NM ahead) and straight home.
- v13 (Kuoyi): planes removed from the map (strike.py PLANES_ON_MAP=False); the 5 Japanese ships stay (Akagi, Soryu, Shokaku, Yukikaze, Isokaze, heading north at 24 kt). Planes come from the mission file.
- v14 (Kuoyi): nothing post-1941: CARGO.NT (container ship) -> CARGO2.NT for the tenders; Honolulu uses only the low CTYBKB/C blocks, Waikiki one TWNBKE instead of 3 APTLA towers, Lihue TWNBKD instead of TWNBKB (towers).

Last step of every rebuild (Kuoyi 2026-12-18 sink rule, skill/FA_map.MD): `python3 ../objcell_check.py PHA.T2 PHA.MM` -- every ground object must sit on a type-0 cell (PHA: 0 bad cells).

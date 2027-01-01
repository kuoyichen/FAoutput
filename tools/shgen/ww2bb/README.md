# ww2bb — WWII battleships (first: USS Iowa 1944)

Kuoyi 2026-12-16: WWII Iowa from the TZoli 3-view, same file names as stock (IOWA.SH, _IOWA.PIC, IOWA.NT, IOWA_A.SH),
rotating turrets with elevating barrels.

```
python3 iowa_pic.py OUT/_IOWA.PIC                 # v2: whole teak deck top view (3 strips sampled from the TZoli 3-view) + wall tile
python3 bb_build.py ../../../SH/WASP.SH OUT/IOWA.SH   # [--teak]; also writes OUT/_WAKE.PIC + IOWA.SH.json
python3 iowa_nt.py ../../../NT/IOWA.NT OUT/IOWA.NT
python3 bb_test.py OUT/IOWA.SH OUT/_IOWA.PIC prev/    # Unicorn: F0 + C4, several ships, targets, header LOD entries
python3 bb_zcheck.py OUT/IOWA.SH OUT/_IOWA.PIC zc.png  # painter vs z-buffer penetration check (v2: ~1.5K bad px, v1 642K)
# wreck
python3 iowa_pic.py OUT/_IOWA_A.PIC --wreck
python3 bb_build.py ../../../SH/WASP.SH W/IOWA_A.SH --wreck
python3 ../ship_sink/sink_build.py W/IOWA_A.SH OUT 2
```

Layout (IOWA.SH, 63.5 KB of 64): WASP container; hi LOD in the rel16 region; wake_curve inserted at the F2 table
(NSLOT 8 to save space); then turret insertion: 28-byte F0 stubs per mount, mid/low far stubs, turret.c
(bb_turret: target obj+0xEE, bearing/elevation, slew rates, main guns surface-only), slot table, mid + low LODs,
per-mount static blocks (model frame, used at rest = static-at-rest rule) + C4 blocks into shared parts
(house C4 heading -> nested barrel C4 pitch; F0 writes the angles right before the C4, shared-bytes rule).
Draw order inside a mount is hand-built (front-slope node, barrels sorted by x planes) - no BSP splits.
Header LOD rel16: 0x39 (base 0x3b) low, 0x41 (0x43), 0x45 (A6, base 0x49!), 0x61 (0x63) mid.

v2 (Kuoyi 2026-12-16 "穿透問題很多 / 木甲板 / 沒有貼圖細節 / 殘骸很醜"):
- Draw order: superstructure parts are CObj (real vertices + own face planes), ordered by obj_order (recursive plane
  split, straddlers split only if > SPLIT_MIN deep); geometry fixed so parts don't interpenetrate (conning tower on 03
  level, bridge block stops at its back, aft director/tower on 03 level, rangefinder arms outside the director house,
  barrels start at the turret face: barrel_root()).
- PIC: v 0-191 = deck in 3 strips (bb_build.deck_uv, 256x64 each), sampled from the 3-view top view; 1990 helo deck
  and T1 barrel shadows repainted as 1944 teak. v 192-255 = superstructure side walls (portholes, doors, deck lines),
  mapped on walls with |normal x| > 0.7 (WALLTEX). Superstructure tops steel grey.
- Wreck: same mapping with burn blotches over deck + walls; in-game "ugly white wreck" in v1 was the stock IOWA_A.SH
  shape with the new PIC (copy IOWA_A.SH too).

## Yamato (1945)
Kuoyi 2026-12-16: "依據 IOWA 經驗打造大和號" with a model-kit 3-view (/mnt/project-files/ww2ship/ref/YAMATO.png, bow left).
bb_build picks the geometry module from BB_GEOM (default iowa_geom); yamato_geom.py supplies its own superstructure()
(pagoda tower, raked funnel, mainmast, aft director, 25 mm tubs, stern catapults/crane) and mounts() (kind 0 46 cm x3,
kind 2 15.5 cm triple x2, kind 1 12.7 cm HA twin x12; turret D may set surf/air).
```
export BB_GEOM=yamato_geom
python3 yamato_pic.py OUT/_YAMATO.PIC                    # deck sampled from the kit top view, wood redrawn as planks
python3 bb_build.py ../../../SH/WASP.SH OUT/YAMATO.SH
python3 yamato_nt.py ../../../NT/IOWA.NT OUT/YAMATO.NT
python3 bb_test.py OUT/YAMATO.SH OUT/_YAMATO.PIC prev/ ; python3 bb_zcheck.py OUT/YAMATO.SH OUT/_YAMATO.PIC zc.png
python3 yamato_pic.py OUT/_YAMATOW.PIC --wreck            # 8.3: _YAMATO_A is too long
python3 bb_build.py ../../../SH/WASP.SH W/YAMATO_A.SH --wreck
python3 ../ship_sink/sink_build.py W/YAMATO_A.SH OUT 1    # versioned copy YAMATOA1.SH
```

## Batch 2: spec-driven ships (wships/)
Kuoyi 2026-12-16 21:15: "依據此前打造二戰艦艇的經驗，製作以下船艦（都不是航艦），做完直接給我 flat zip，若 JKP 中已有同名船，就用相同名稱蓋掉".
Each ship is one spec file `wships/<ship>.py` (hull stations ST/ZD, TYPES via `tur()`, MOUNTS, superstructure list SS,
REF_SIDE/REF_TOP colour-reference sampling with `blank` boxes, NT dict) read by the generic modules
wgeom.py (geometry for bb_build), wpic.py (PIC), wnt.py (NT from NT/<base>.NT, first dual JT = the one primary) and wprev.py (preview).
```
bash wmake.sh fletch /tmp/b2/FLETCH          # PIC, SH, wreck PIC, sinking _A.SH (+A1), NT, nt_check, bb_test, preview
python3 bb_zcheck.py /tmp/b2/FLETCH/FLETCH.SH /tmp/b2/FLETCH/_FLETCH.PIC zc.png
```
Ships: fletch (FLETCH.NT replaces stock), sumn (SUMN.SH, NT = ALLENMS.NT replaces stock), yuki, takao, prinz, norl, stlou, nagara, nagato, bism, hood.
Penetration lessons: side mounts must clear deckhouse walls even when rotated; no funnel/AA starting inside a lvl;
a deckhouse wall whose base is below a raised deck right behind it always bleeds (Nagara well, ~8K px, accepted).
Submarines I-58 / U-boat VIIC: tools/shgen/submarine (`SUB_GEOM=subs/i58.py python3 sub_build.py ...`, sub_nt.py).
LESSON (2026-12-16, FLETCH/TAKAO crash): an 82 vertex block with count 0 makes FA loop 65,536 times (decrement-then-test at 0x4D1EB3) and read/write past the shape. Thin barrels (gr < ~0.3 m) rounded to nothing and left the barrel C4 part empty. wgeom floors barrel radius (0.36/0.3 m); bb_build asserts n > 0 on every 82.

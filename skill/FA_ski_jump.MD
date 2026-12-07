# FA.EXE and a carrier ski-jump ramp (HMS Invincible build, 2026-12-07)

Static analysis of FA.EXE (base 0x400000). Read-only, no patch.
Question from Kuoyi: can the ship SH show Invincible's bow ski jump, and will a Harrier / F-35B
rolling over it really be thrown upward?

## Short answer

- The ramp can be drawn in the SH (any sloped faces).
- The landing surface can follow it: a staircase of SH F2 `0x10` boxes, each a little higher, lifts an
  aircraft rolling over it (its height follows the box tops).
- But FA does NOT pitch the aircraft up and gives it no upward speed there: the slope FA uses on the
  ground comes from the *hit object's attitude* (a ship is always level), not from the box. So the
  aircraft leaves the lip level, only ~3 m higher than the deck. A real ski-jump kick would need an
  EXE patch (not done; ask Kuoyi first) or an experimental SH-x86 write from the ship's draw code.

## How the ground is found

- `0x4ABAB0(idx, obj, pos, slopeOut, kindOut, flags)` returns the surface height under `pos` minus
  the object's SH bbox ymin (rest height); optional slope (heading/pitch/roll words) via `0x42BD30`.
- Downward sweep `0x42B800`: terrain hit -> record `0x537230` + slope `0x537218` (terrain triangle
  slope); object hit (`0x42CFF7` -> `0x42DE60`) -> record `0x537240`, slope copied from **`[hitObj+0x1D]`
  = the hit object's heading/pitch/roll** into `0x536AF8`. Nearest hit wins (`0x42DF23`), so
  overlapping boxes are fine: the highest top under the aircraft is used.
- Per-object cache written at `0x42BC16`: `+0x2F` surface height, `+0x2B/+0x2D` slope, `+0x33` kind.

## What the on-ground code does with it (`0x477240`, own aircraft)

- `0x47AF20`: on-ground byte `0x54B728` (= `0x411910`), surface `0x54B6DC`, slope along heading
  `0x54B6EA` -> angle `0x54B6A0`, cross slope `0x54B6EC`.
- If the surface moved less than 25 ft between frames (`cmp 0x1900`), y snaps to the new surface
  (`0x47728D`); always `y >= surface` while on the ground (`0x4773B8`).
- Flight-path angle `0x50D013` is clamped/pulled toward the slope angle (`0x4773E0`, `0x477474`,
  90 deg/s when below it); roll `0x50D00F` toward the cross slope (`0x477493`).
- With a level ship the slope angle is 0, so the aircraft only climbs the steps; gamma stays 0.

## Carrier typedef flags that matter here (NT 5th line, see fa-carrier-autoland)

Take-off mode chooser `0x4BAA27` (carrier struct bytes from the NT flags):
`+0xE9` (0x40000) catapult -> state 7; VTOL aircraft (typedef+0xBA bit 0x20) with `+0xEB`
(0x100000, INVN.NT/`$108331`) -> 0xD vertical take-off; `+0xEC` (0x200000, KUZN.NT `$288331`) ->
0x11 free deck run (Kuznetsov's flat "ski-jump" take-off, no ramp boxes in stock KUZN.SH); none -> -1.

## Ramp in INVINC.SH (tools/shgen/invincible)

- Port-side bow ramp (as in the 3-view and photos), f 120..197 vu, x -42.7..-8 vu, height
  `32 + 8.4 t^2` vu (lip 3.4 m, ~12 deg), 8 sloped textured faces.
- F2: 12 `0x10` boxes x -171..-32, tops 149..179 (deck 148), each step < 0.6 m, far below the
  aircraft rest height (F-14 2.2 m), so the step sides are never hit while rolling.

## INVINC_2: real ski-jump kick from the ship's SH (no EXE patch)

Body pitch is `0x50D013` (working copy of obj+0x193, deg<<8): FA moves the aircraft along
pitch − alpha (`0x476E7C`, clamped ±90°), and on the ground at high speed it does not pull the
pitch back down (`0x477444`: rate 0 when speed ≥ take-off speed − 0x2C). So writing obj+0x193 is
enough for both the nose-up look and an upward flight path off the lip.

`inv_skijump.py` puts an `F0` block at the start of INVINC.SH's high LOD (runs each time the ship
is drawn): ship = `[0x553848 + word[0x580BEC]*4]`, player = `[0x553848 + word[0x520A1C]*4]`; if the
player is within 1280 ft of the ship, AGL (`+0x15 − +0x2F`) < 40 ft and its surface is 1..31 units
above the deck (= on the ramp steps), pitch is raised to the slope at that height (table, 2.1° at
the first step to 11.8° at the lip; never lowered). Returns with `push next; push do_start_interp; ret`
(2 HIGHLOW relocs added to .reloc). Unicorn test: `emu_ski.py INVINC.SH`.
Limits: player aircraft only (AI untouched); needs the ship drawn (looking at the deck), high LOD.

## Lesson from ELIZ (Queen Elizabeth, 2026-12-07): keep the lip inside the F2 bbox

ELIZ.SH's ramp lip was the front end of the ship, so the lip sat exactly on the F2 header bbox edge
(fb = lip). Aircraft exploded the moment they left the lip (manual take-off; more often in external
view), even with an INVINC-identical ramp and kick. Extending the F2 header bbox (fb) and radius 200
units past the bow fixed it (ELIZ_5, tested by Kuoyi). INVINC never hit this because its forecastle
lies ahead of the lip. Rule: the ramp lip must be well inside the ship's F2 bbox.

## Slow aircraft off the lip (ELIZ_8, 2026-12-07, experimental)

Kuoyi on ELIZ_5: F-35B with AB always OK, without AB (140-150 kt at the lip) always explodes; Sea Harrier
FA2 ~170 kt OK, slower FRS1 / AV-8B nearly always explode. Cause = FA's lift model, not the ship:
- Lift `0x47C980`: 0 below Vs0 (1G envelope 0 ft min; `0x49D1B0` > V skips the lift force), else
  L = V / (Vs + min(Vs,146)) (min 160/256) up to full lift. The missing lift is integrated into the
  vertical velocity `0x50CFFB` (= obj+0x17B, fps<<8, positive = DOWN, clamped by PLANE[14]/[15],
  rate PLANE[16]/[17]; update `0x47CBE0`), which `0x476FB0` adds to the position. On the ground
  `0x4774A1` only clears a downward vz.
- Vertical thrust T*sin(nozzle `0x50D076`) also goes into that force (`0x47A8C0` -> `0x47A860`), so VEC
  helps a VTOL aircraft off the ramp.
- F35B.PT Vs0 287 fps (landing-feel rule) = lift 0 at 145 kt; SEAHAR/AV8 Vs0 170 fps = full lift only
  from ~340 fps.
Fix tried: `inv_skijump.f0_block(vz=80, lipk=56)` sets obj+0x17B to at least 80 fps UP while the
player's surface is on the last ramp steps (k >= lipk), i.e. the ballistic exit speed of a real ski
jump. Kuoyi tested ELIZ_8 "perfect" -> now the default: ELIZ (vz 80, lipk 56) and INVINC_5 (vz 80, lipk 21 = last 3 steps). Override with `ELIZ_EXP=vz=N[,lipk=K]`.

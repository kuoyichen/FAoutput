# HMS Invincible R05 (INVINC.SH) generator

WASP.SH container, same pipeline as the Essex CV-9 build (essex_build.py, essex_pic.py copied here).

```
python3 inv_pic.py ../../../PIC/_TICON.PIC _INVINC.PIC [pic.png]      # any 256x256 FA PIC as header template
python3 inv_build.py ../../../SH/WASP.SH INVINC.SH
python3 inv_nt.py ../../../NT/INVN.NT INVN.NT                          # shape -> invinc.SH, gun hardpoints moved
python3 inv_preview.py INVINC.SH _INVINC.PIC preview.png
python3 inv_overlay.py INVINC.SH ../../../SH/INVN.SH reference_3view.png overlay.png
```

Scale: 209 m long, vu = 0.4 m, 1.204 vu per 3-view pixel (shipbucket 514 px image). Waterline = top of the
red anti-fouling. Ski-jump ramp and why FA lifts but does not pitch the aircraft: skill/FA_ski_jump.MD.
Ski-jump kick x86 (INVINC_2+): inv_skijump.py, unicorn check emu_ski.py. Wreck: INVINC_A.SH = copy of SH/INVN_A.SH.

## HMS Queen Elizabeth R08 (ELIZ.SH)

Same WASP container and ski-jump F0 as INVINC. Reference: 725x405 3-view (bow left), 284 m = 675 px -> 1.052 vu/px.

```
python3 eliz_pic.py ../../../PIC/_TICON.PIC _ELIZ.PIC [pic.png]
python3 eliz_build.py ../../../SH/WASP.SH ELIZ.SH
python3 eliz_nt.py ../../../NT/ELIZ.NT ELIZ.NT          # shape cdeg.SH -> eliz.SH, 3 Phalanx + 4x 30mm (20MM_4 stand-in), 14 -> 9 hardpoints
python3 eliz_preview.py ELIZ.SH _ELIZ.PIC preview.png
python3 eliz_overlay.py ELIZ.SH ../../../SH/WASP.SH reference_3view.png overlay.png
```

Deck z 48 vu (19 m), two starboard islands, no catapults. Ski jump f 181..355 (16.8 vu high, ~11 deg exit) = 24 equal-rise
0x10 boxes; inv_skijump.f0_block(..., kmax 68, sh 1, rng 0x60000). Wreck ELIZ_A.SH = copy of SH/CDEG_A.SH.

## JS Kaga DDH-184 (KAGA.SH / _KAGA.PIC / KAGA.NT, 2026-12-07)
Izumo class after the 2024 refit (square bow, yellow F-35B line), WASP container, no ski jump, single starboard island,
deck-edge lift aft of the island. Measured from Kuoyi's top-view photo (248 m, vu = 0.4 m, deck z 40).
```
python3 kaga_pic.py ../../../PIC/_TICON.PIC _KAGA.PIC [pic.png]
python3 kaga_build.py ../../../SH/WASP.SH KAGA.SH
python3 kaga_nt.py ../../../NT/ELIZ.NT KAGA.NT       # $108331 VTOL take-off, 2 Phalanx + 2 SeaRAM (SEA_SPAR.JT stand-in)
python3 kaga_preview.py KAGA.SH _KAGA.PIC preview.png
python3 kaga_overlay.py KAGA.SH ../../../SH/WASP.SH top_photo.png overlay.png
```
KAGA_A.SH = copy of INVN_A.SH.

## Admiral Kuznetsov 063 (KUZN.SH / _KUZN.PIC / KUZN.NT, 2026-12-07)
Replaces the stock Kiev-like kuzn.SH (flat-texture island). Measured from Kuoyi's side + top drawing (bow right,
305 m = 1.384 vu/px, deck z 43); shared dimensions in kuzn_geom.py. Angled deck 7.5 deg to port with 4 arresting wires
(C0 0x12..0x15 across the landing area, 0x18 landing heading -7.5 deg), real 3D island (3 levels, glass bridge, 4 Mars-Passat
octagons, tower + Fregat radar, funnel, strut mast), ski jump f 245..381 (16 vu, ~13 deg) = 24 equal-rise 0x10 boxes +
inv_skijump F0 (kmax 65, sh 1, rng 0x68000, vz 80 lip lift like ELIZ_8), lip 200 inside the F2 bbox. Take-off point 0x11
= long-run position 3 (f -135, port of centre), 0x17 heading +5 deg toward the bow. One 256x160 deck map for the whole
deck (INV-style dither, landing-area red lines, white dashed centreline, wires, 3 yellow take-off lines, spots, lifts,
JBDs, Granit hatches); hull number 063.
```
python3 kuzn_pic.py ../../../PIC/_TICON.PIC _KUZN.PIC [pic.png]
python3 kuzn_build.py ../../../SH/WASP.SH KUZN.SH
python3 kuzn_nt.py ../../../NT/KUZN.NT KUZN.NT       # stock $288331 (arresting + deck run) kept, 14 hardpoints moved onto the model
python3 kuzn_preview.py KUZN.SH _KUZN.PIC preview.png
python3 kuzn_overlay.py KUZN.SH ../../../SH/KUZN.SH drawing.png overlay.png   # old SH drawn with tools/sh_flow.js
```
The stock KUZN_A.SH wreck is kept.

## Ship view position (nt_eye.py, 2026-12-07)
FA's cockpit/rear views (camera modes 0/1/2) put the eye at the viewed object's typedef words +0x9C/+0x9E/+0xA0
(x starboard+, up, fwd; SH F2/world units = vu*4), the same field as a PT's cockpit eye. Every stock NT has 0,0,0
(inside the hull). The *_nt.py scripts now set it just above the top of each island so the forward and rear views
are clear: ELIZ (268,508,552) on the S1850M, KUZN (270,604,-268) on the main tower mast, KAGA (170,460,-12)
on the main mast, INVN (104,488,236) on the foremast. Files ELIZ_2/KUZN_2/KAGA_2.NT, INVN_5.NT.

## IJN Shokaku 1942 (SHOK.SH / _SHOK.PIC / SHOK.NT, 2026-12-09)
WWII Japanese carrier built the Essex way (WASP container, wood deck, arresting wires, ESSE.NT carrier flags). Measured from
Kuoyi's shipbucket side + plan drawing (1100x500, bow right): 257.5 m = 1032 px, K = 0.624 vu/px, uniform scale. Flight deck
z 35 f -312..292 with longitudinal planks, three white lines, 9 wires, 3 centreline lifts, stern red/white round-down, steel
bow plate, 'シ' mark; forecastle z 24 and quarterdeck z 15 open under the deck; starboard island outboard of the deck edge with
Type 21 radar; two down-turned starboard funnels; 8 twin 12.7 cm mounts; 25 mm mounts. Hull grey 0x97, red below waterline.
```
python3 shok_pic.py ../../../PIC/_TICON.PIC _SHOK.PIC [pic.png]
python3 shok_build.py ../../../SH/WASP.SH SHOK.SH                 # region must end < 32700 (rel16)
python3 ../ship_wake/wake_curve.py SHOK.SH outdir 2                # curved wake (final, standing rule), needs _WAKE.PIC
python3 shok_nt.py ../../../NT/ESSE.NT SHOK.NT                     # one primary ($8 hp0), rest $a, 15 hardpoints
python3 shok_overlay.py SHOK.SH ../../../SH/WASP.SH drawing.png overlay.png
```
SHOK_A.SH = copy of ESSE_A.SH. SH/SHOK.SH in the repo is the wake version.

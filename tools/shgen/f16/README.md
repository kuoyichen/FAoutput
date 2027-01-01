# F-16 (F16.SH) upgrade

Base = stock F16.SH (= factory FA_2; F16E/F16F/MTF2 share the same geometry). Reference = Kuoyi's F-16A/F-16B 3-view
(General Dynamics brochure page), 3.26 px per SH unit (10 units/m), side nose tip x 154 / up 0 at y 594.5, top nose x 158 centre y 293.5.

`sh build.sh IN.SH OUT.SH` (F16_1, 2026-12-27): `morph.py` moves vertices of every LOD (paint/UVs untouched):
- fin 39.1 -> 33.6 high above root 9.5, LE/TE re-fitted per height (rudder poses ride along)
- stabilator TE 146.9 -> 140.5 (LE kept), tip x 29.1 -> 27.6
- wing + strake: LE 3-5 units aft (per |x| table), TE 108.9 -> 107.1, span x0.975 outside x 12; flaperon poses (buf 8-11) and tip rails always follow
- aft body compressed so the nozzle end s 146.9 -> 142.5; flame (buf 17/20) +4.4 fwd with it; aft belly raised up to 2
- spine/canopy hump up to 1.5 lower, nose tip 0.9 higher, chin up to 2 higher, nose plan up to 20% narrower (s 15-36)
- intake lip + lower forward fuselage 3.4 forward; ventral fins 1/3 shallower
- gear C4s under the drawing's wheels: nose group +7 (0x47fb/0x484b/0x4899), mains +4 (0x427f/0x46a9/0x475e/0x47ab); LOD1 gear nose +6.5, mains +10
- then `renorm_all.cjs` (F-15 tool) and `f18_gear.shrink_reloc` (stock .reloc 3,584 B holds 110 entries -> 512 B): 37,376 -> 34,304 B.
Silhouette IoU vs the drawing (LOD0): side 0.76 -> 0.84, top 0.83 -> 0.93. Gear legs still reach ~3 units below the drawing's ground line (not changed).

## F16_2 (2026-12-28): Kuoyi's own F16.SH replaces F16_1

Kuoyi cancelled F16_1 and gave his hand-edited F16.SH (`src/F16_kuoyi.SH`, md5 5eac05a8: 193 points moved: ring at fwd 30 -> 28 + spine 11,
fin lower/aft, nozzle 2 aft, tip LE aft, ventral fins aft, nose top/chin). `sh build2.sh OUT.SH` = `f16k_fix.py`:
- check fixes: fin-root fairing point (0,-9,7) -> 9 (was under the spine), right tip LE x51 -> 50 (was inside the rail box),
  deflected rudder poses (buf 12/13) rebuilt from his neutral rudder (buf 14), AB flame 2 aft with the nozzle
- canopy sill 20% narrower, bubble 1 lower; LOD1 canopy patch narrower
- gear 6 shorter (one main wheel): wheel ends up 6, strut pictures cropped at the top via an affine fit along each face's slope,
  doors shorter, nose drag brace, LOD1 gear, F2 bbox ymin -21 -> -15
- renorm_all + shrink_reloc. Check tools (pen/allv/inter/tw/cmp) in /mnt/project-files/a6/A6_kuoyi_check (inter.py needs a lod==0 filter).

## F16_3 (twisted faces)
`TWIST=1 sh build2.sh OUT.SH` = F16_2 + `twist8.py`: splits only the 10 twisted faces that are not in the stock F16
(8 from Kuoyi's point moves: nozzle sides, stab tips; 2 main-door edge strips made thin by the shorter gear).
Result: 73 risky faces = the stock set. md5 83ffc339, 34,816 B.

## F16_4 (gear + nose back to stock)
Kuoyi 2026-12-28: gear back to the original length, nose back to stock. `f16k_fix.py` now takes GEAR_D (default 0 = stock gear,
doors, LOD1 gear, F2 ymin -21; GEAR_D=6 rebuilds F16_3) and puts his 10 nose points (fwd 62/70 chin +1, nose top -1) back.
`TWIST=1 sh build2.sh OUT.SH` -> md5 d8e01e3c, 34,816 B, 73 risky faces = stock set (8 split).

## F16_5 (Kuoyi's tweak + half-height gear doors)
Base = `src/F16_kuoyi2.SH` (his edit of F16_4: spine at fwd 28 11->10, fwd -28 8->7, fin-root ridge pt 230 9->8).
`sh build5.sh OUT.SH` -> `f16k_door.py`: main doors outer panel bottom -9 -> -5, slanted panel end -> -2 (outer panel 3 tall);
nose door 7 -> 4 tall with its picture top kept. md5 86548d57, 34,816 B, 73 risky faces = stock set.

## F16_6 (fin back to stock)
`sh build6.sh OUT.SH` = build5.sh + `f16k_fin.py`: the 31 fin / fin-root fairing points in buf0 and the 3 rudder parts (bufs 12-14)
take the stock SH/F16.SH coordinates (38 verts). md5 eb38602f, 34,816 B, 73 risky faces = stock set; fin-area face
intersections are the stock ones.

## F16_7 (speed brakes)
Kuoyi: open tail speed brakes show through the stabs / body. `sh build7.sh OUT.SH` = build6.sh + `f16_brake_order.py`:
both brake gadgets moved from the innermost A child of the nozzle-face node chain (0x370c..0x37eb) to right after the whole
chain (nozzle faces no longer painted over the panels); open panels narrowed off the stab root (hinge x 11->10, upper tip
x 7..10 -> 6..9). Brake-related painter errors (60 views): open 20,405 -> 12,924 px, closed 6,124 -> 2,602 px.
md5 see build output, 34,816 B, 73 risky faces.

## F16_8 (Kuoyi's fin edit + rudder poses)
Base = `src/F16_kuoyi3.SH` (his fin edit of F16_7: fin lower / aft, neutral rudder buf14 hinge (0,-45,11)-(0,-60,33),
TE (0,-54,11)-(0,-64,33)). `sh build8.sh OUT.SH` -> `f16k_rudder.py` rebuilds the deflected poses (bufs 12/13: TE rotated
37 deg about the hinge, UVs copied from the neutral faces). md5 26044b47, 34,816 B, 73 risky faces.

## F16_9 (moving surfaces, stage 1)
`sh build9.sh OUT.SH` = build8.sh + `f16_ctl.py` (f15_ctl / f8_ctl method, needs keystone-engine): all-moving stabilators
(new; pivot fwd -47, TE up 25 / down 15, roll differential), flaperons (stock neutral parts always drawn, TE about the
hinge with the roll channel, 20 deg; stock 1-step down poses off) and rudder (neutral part, Kuoyi's hinge, 25 deg; stock
poses off). At rest identical to F16_8. 39,936 B, 73 risky faces.

## F16_10 (3D gear)
`sh build10.sh OUT.SH OUT.PIC` = build8.sh + `f16_gear.py` (f15_gear method: stock C4s / retract F0 kept, old billboard parts
-> trampolines to new parts: slim diamond struts with half the stock strut picture per face, black tread + spinning disc
sub-part with the stock wheel picture; main hub (+-6, 3, -10) r 3, nose hub (0,0,-11) r 2; PIC: wheel discs' clean bottom
half mirrored over the strut-covered top) + `f16_ctl.py`. 44,032 B, 73 risky faces.

## F16_11 (animated afterburner) = stage 1 complete
`sh build11.sh OUT.SH OUT.PIC` = build8 + gear + `f16_flame.py` (sh_ab_flame method: 3-frame `40` switch per face, cross of a
vertical + horizontal plane, nozzle -61 -> -116 (55 long), grows 15 % -> 100 % in 3 s; frames in the old flame picture area
u210 v307/v368 + turned at u72 v145) + ctl. 45,056 B, 73 risky faces.

## F16_12 (gear 1 unit shorter)
Kuoyi: main wheel see-through, both gears 1 unit shorter. `f16_gear.py` GEAR_SHORT=1 (default): main hub/strut end up -10 -> -9,
nose strut/bar/fork/hub 1 up (hub -11 -> -10, node plane 9 -> 8), F2 ymin -21 -> -20 so the wheels still touch the ground.
`sh build11.sh OUT.SH OUT.PIC` builds it (md5 cb8463d6, 45,056 B; PIC = F16_11).

## F16_13 (stage 2: weapons from Kuoyi's F16C.PT)
`sh build13.sh OUT.SH OUT.PIC` = build8 -> `f16_stores.py` -> gear -> flame -> ctl. PT copy: `pt/F16C_kuoyi.PT` (his, unchanged).
Stations: hp4 centre (0,-14,1), hp5 (+-21,-7,9), hp6 (+-32,-7,2), hp7 (+-43,-7,-3), hp8 wingtip (+-52,1,-9) with a tip
launcher rail, hp10/11 intake pods (+-8,-10,33) on a tiny pylon. Kinds by short name (6-letter table): AIM-9; AIM-120 /
AIM-7 / AGM-88 (one outline, band yellow / blue / red: the AIM-7 / HARM parts C4-call the AIM-120 part and repaint the
band); AGM-84 Harpoon; other AGM = HARM look; GBU-3x JDAM; other GBU = GBU-12 Paveway; MK-82 / MK-83 / MK-84 (MK-2x,
CBU = Mk-83 size); LAU / "Mk 4" rocket pod; "EM A" (AEMP1) = intake pod; .GAS = tank. All low-poly (FA's own models
made the store block 28 KB); FALL_NSTATE 16 (128 = 6 KB). Store block 15.9 KB, file 60,928 B, 73 risky.

## F16_14 (pylons)
Kuoyi: wing pylons half as tall, side view a trapezoid (long bottom, short top, sloped front) like the real F-16 pylons,
1 thick. `PY_SCALE=0.5`: hp5/6/7 store tops go up by half their pylon height (hang closer to the wing than the PT point);
pylon top chord = bottom chord minus 40 % at the front. Centre pylon also tapered. md5 71e56b8e, 60,928 B.

## F16_15 (pod pylon 45 deg, FA missiles)
Kuoyi: intake pod pylons at 45 deg toward the body, pod closer: pod centre (+-9,-10,33), pylon slab from the pod's upper
inner facet to the intake chamfer. "Missiles not as nice as stock": FA's SIDEM / AMRAM are back (diamond body with 4
baked shades + dark seeker + bigger + fins vs our flat white square); AIM-7 / AGM-88 = band_part repainting AMRAM's band
faces (190/171/162). Cost +~400 B. md5 bbe1bab0, 61,440 B.

## F16_16 (gun moved to the last hardpoint)
Kuoyi: the loadout screen shows only 6 hardpoints, so `pt/F16C.PT` = his PT with the gun (hp3) moved to hp11 (labels
renumbered to positions, which fa_render --pt relies on). Store stations in `f16_stores.STN`: C 3, wing pairs 4..7,
pods 9 / 10. PTs that keep the gun at hp3 (repo F16/F16E/F16F) would draw stores one station off. md5 b3ca8577, 61,440 B.

## F16_17 (no slivers across the nozzle)
Kuoyi: "both stabs show through the engine nozzle". Light slivers across the nozzle sides = the far-side CLOSED speed
brake, which F16_7 had moved (with the open one) after the nozzle-face chain, so it was painted over the near nozzle.
`f16_brake_closed.py` (in build13.sh right after build8) puts the closed gadget back at its stock place inside the chain;
the open gadget stays after the chain (F16_7 fix kept). md5 2c78e4bc, 61,440 B, PIC unchanged. Files f16/v17.

## F16_18 (rocket pod front holes)
Kuoyi: rocket pod needs a black hole at the front. rocket_pod(): flat full-size front cap (no nose fairing) with a
2x2 unlit black square (col 160) drawn over it. md5 ee788a73, 61,440 B. Files f16/v18.

## F16_19 (store looks, Kuoyi)
Wingtip missile 5 back (PT hp7 fwd -9 -> -14, pt/F16C.PT too), intake pods 1 closer (x 9 -> 8 = his PT point), pods
dark grey, tanks black (unlit 160). Bombs = the F-14's FA MK82 / MK83 / MK84.SH; Harpoon = the S-3's (HARPN.SH, X fins,
a4_stores.xfin imported with f18_stores state restored after). AIM-54 not drawn ('AIM-5' name entry -> NONE; the AIM54
shape must stay in S.SHAPES or the kind numbering shifts and FA crashes). GBU-12 / JDAM stay low-poly (PAVE + GB27 would
push the file to 66 KB). md5 a91ca3bb, 64,000 B. Files f16/v19.

## F16_20 (no Mk-82 shape)
Kuoyi: drop Mk-82, use Mk-83: every MK-8x except MK-84 (and MK-2x / CBU) -> MK83 kind; BOMB left out of SLOT_KINDS
(the shape stays in SHAPES for the kind numbers). md5 4e58c6fb, 64,000 B. Files f16/v20.

## F16_21 (dead space)
Dead-space scan (project-files sh-deadscan check.py): the unused BOMB (Mk-82) and AIM54 kinds still built full parts ->
tiny hidden parts (a4_stores._empty). CODE 60,937 -> 59,685 B, file 64,000 -> 62,464 B, renders identical to F16_20.
Still dead (needs a CODE compaction pass, not done): old gear leg parts ~880 B (replaced by f16_gear trampolines),
original stab / flaperon / rudder faces ~630 B (drawn by the f16_ctl hooks), never-drawn flaperon-down / rudder poses
~450 B, small bits ~300 B. (The scan also lists the Mk-83 / Mk-84 parts: false alarm, kind lists >= 10 are not followed.)
md5 634f21f3.

## F16_22 (wingtip missile without launcher)
Kuoyi: no wingtip launcher, missile straight on the tip, 1 more back: tip rail parts removed, missile at (51, 1, -15)
(body side on the tip edge x 50); pt/F16C.PT hp7 x 52 -> 51, fwd -14 -> -15. md5 f8b0beb0, 61,952 B. Files f16/v22.

## F16_23 (tip rail through the missile, grey tanks)
Kuoyi: the stock wingtip rail (ridge x 51, up 1, fwd -23..5) showed through the tip missile; F16_22's x 51 put the ridge
inside the missile body -> missile back at x 52 (body 51..53, its side on the ridge); PT hp7 x 52. Tanks dark grey 157
(pods 156). md5 339072d2. Files f16/v23.

## F16_24 (no centreline pylon)
Kuoyi: no pylon under the belly. pyC removed; the centre store top (up -10) already sits on the belly. md5 f2a62657.

## F16_25 (main gear vs centre tank)
Kuoyi: the tank showed over the main gear (both sides). The store placer had put the centreline unit behind one 06 node
(plane up -10) in front of the R / L / nose gear gadgets, so from the side a little low the centre tank was painted over
the near wheel. f16_gear_store_order.py (build13, right after f16_stores: its block must be within rel16 reach of the
gear gadgets) draws eye right: L gear, centre store, R gear; eye left: R, centre, L (two 6C eye-x nodes; the R / L
gadgets' continuation pushes now end at a 1E, written AFTER insert_blocks, which shifts relocated values past the old
tail). Painter-vs-depth (store over body) 9.8k -> 1.5k px. GBU-16 (GBU10.JT) / GBU-28 draw as the GBU-12 shape on the
centre / inner / middle wing stations (not the outer AIM-9 station). md5 9a4eabbe. Files f16/v25.

## F16_26 (one symmetric pod hardpoint, heavy bombs everywhere)
Kuoyi: intake pods = ONE symmetric hardpoint (qty 1 -> one pod, 2 -> both, none -> no pod and no pylon):
pt/F16C.PT hp9 AEMP1 flags $405 qty 2 (old hp10 removed, gun now hp10, hardpoint count 11). SH: PR = station 9 rank 2,
PL = station 9 rank 1; new f18_stores.PYLON_RANK (opt-in slot list, default empty = other aircraft unchanged): the PR
pylon stub passes rank 2 and the shared routine then also needs count >= 2. Heavy bombs (Mk-83/84, GBU, JDAM) on every
store station except wingtips and pods: outer wing slot kinds + PT hp5/hp6 max weight 44 (2 x 2,085 lb + 200).
md5 49b7a9c2. Files f16/v26.

## F16_27 (pods right first, Maverick)
Kuoyi: intake pods right first (one pod = right): PR rank 1, PL rank 2 (PYLON_RANK ('PL',)). AGM-65 Maverick drawn:
kind MAV 15 = FA MAVRK.SH with X fins (a4_stores.xfin), name 'AGM-' + '6' (AGM-62 Walleye matches too), on all three
wing stations. md5 f9f2da59, 64,000 B. Files f16/v27.

## F16_28 (rocket pod tube holes)
Kuoyi: the pod front has small black tube holes (as on the A-6/A-4), not one black square. f16_lau_pic.py (build13, after
f16_flame) paints a4_pic.lau (19 LAU tube mouths) into a free FF block of _F16.PIC (u 144..175, v 188..219, no face
used it); rocket_pod's front cap is an a4_stores HOLE face -> textured cap (S.faces_bytes = a4 faces_bytes).
SH md5 ba8296d1, PIC md5 ed3bec1a (new: deliver _F16.PIC too). Files f16/v28.

## F-16 variants 1 (Kuoyi 2026-12-29: two-seat + spine, single + CFT, two-seat + CFT, two-seat + spine + CFT)
`sh build_var.sh FLAGS OUT.SH OUT.PIC` = build13 pipeline + `f16_var.py` vertex moves right after build8 (no faces added, the
stock BSP is kept; CFT heights tuned with the painter check: higher tanks crossed the shoulder node planes) + `f16_twoseat.py`
last (its 4 faces go into dead bytes of the old left gear billboard part, so every file stays 64,000 B).
- D: canopy 13 units aft (glass ring 43 -> 30, rear tip 28 -> 15, F-16B brochure), F18.SH two-pilot side picture and
  two-seat tub in new top rows of _F16.PIC (v 430-517, every old v unchanged: ONE _F16.PIC for all F-16s), bulkhead col 159.
- S: dorsal top raised to the canopy's rear end, level back to the fin fillet (x 0/3/5 edges level = flat strips).
- C: shoulder points of rings 20 / -21 up and out in pairs (6,5,3), small tapers at rings 28 / -48.
- LOD 1 gets the canopy / spine moves too.
Names: F16D = DS (F-16D Blk 52), F16CC = C (F-16C Blk 52+ CFT), F16DC = DC, F16I = DSC (F-16I Sufa). PTs from
pt/F16C.PT by `node f16_var_pt.cjs pt/F16C.PT pt/var` (weights, fuel, F100-PW-229). Files f16/var1 (+ F16VAR_1.zip).

## F-16XL 1 (Kuoyi 2026-12-29)
`sh build_xl.sh OUT.SH OUT.PIC` = build13 pipeline with `XL=1` + `f16_xl.py` after build8 (vertex moves only, stock BSP kept,
no new faces): fuselage plug 14 units (everything ahead of fwd 10 moves forward, nose gear C4s / F2 box too; length 161 =
54.2 ft), stock wing outline re-used as the cranked arrow (LEX tip = strake apex, 70 deg leading edge to the crank (33,-16),
outer edge to the tip (48,-29), trailing edge fwd -41), tip rails / caps and LOD 1 stabilators skipped, flaperons moved onto
the new trailing edge as elevons. `f16_ctl.py` XL=1 skips the stabilator faces and drives the elevons with the stabilator
channels (pitch + roll); `f16_stores.py` XL=1 puts the wing stations under the new wing (pods 14 forward). Strake / root
trailing-edge points chosen so no face gets thinner than stock (sh_crashfix.metric: 73 -> 63 risky). Painter check 9,302 px
(F16 8,244). PT: `f16_var_pt.cjs` F16XL (empty 22,000, fuel 11,300, F110-GE-100, hardpoints / gun / eye moved).
Overlay on the GD 3-view: f16/xl1/F16XL_overlay_1.png. Files f16/xl1 (+ F16XL_1.zip).

## F16_29 (Kuoyi 2026-12-29: clean F16.SH's dead space first; the four variants of PR #1275 are VOID, to be redone on this)
`sh build29.sh OUT.SH OUT.PIC` = build13.sh (F16_28) + `remove_dead/tools/shcompact.py`: 1,513 B of unreachable bytes in 42
holes removed (old gear billboards, original control-surface faces, never-drawn poses...), 64,000 -> 62,464 B. verify.py:
x86 traces of all 88 F0 blocks equal, draw lists identical; fa_render sheets pixel-identical. PIC = F16_28's (ed3bec1a).
Remaining dead bytes are x86 state tables (zeros) and the fall table: kept.
shreach.py now follows `6E 00 rel32` hook calls and f16/f18 slot tables with many kinds; shcompact walks x86 return
targets the static walk missed.

## F16D_1 (Kuoyi 2026-12-29: F-16D with the F/A-18's two-seat cockpit, not a stretched canopy)
`sh build_f16d.sh OUT.SH OUT.PIC` = build29.sh (F16_29) -> `f16d_moves.py` (LOD 0 sill points (+-3,42,7) -> (+-4,42,8) so the
straight two-seat sill has no slot under it; LOD 1 black canopy aft like f16_var D) -> apply + renorm -> `f16d_cockpit.py`:
SH/F18.SH's 36 LOD 0 cockpit faces (windscreen, glass + frames, rear glass taper, instrument deck, glare shield, two-seat
tub, rear deck) with their own flags, each F18 point moved to an F-16D point (table F18PT: windscreen base fwd 62, bow 52,
canopy top 13 at fwd 30, glass end 20, rear taper onto the spine at fwd 7; fitted to Kuoyi's F-16D side picture,
8.05 px/unit); the F18 two-pilot picture split into two seat billboards (helmets fwd 44 / 25, one affine per seat, bottom
on the sill line); mid-glass bow remapped to fwd 36. The 8 _F18.PIC blocks go into new top rows of _F16.PIC (430 -> 548
rows, old v unchanged = still right for F16.SH). The F-16's own cockpit (25 faces) + 4 spine-top faces inside the longer
canopy are skipped; one `6E` call at the old pilot billboard draws the block (82 at slot 600; far-side glass, decks,
billboards, outward glass). SH a32f4a24 (64,000 B), PIC 52c713b9. PT = pt/var/F16D.PT. Files /mnt/project-files/f16/d1.

## F16D_2 (canopy glare from F14.SH)
Kuoyi: "到 F14.SH 拿座艙罩的反光（細細的白條）貼上". `f16d_cockpit.glare()` (GLARE=1 default) resamples _F14.PIC's thin canopy
stripe (v 95-97, u 31-115) along the middle of the F18 canopy shoulder texture (u 6-70 = fwd 50..32), only into FF texels.
SH unchanged (a32f4a24), PIC 16534916. Files /mnt/project-files/f16/d2.

## F16D_3 (glare 1 unit up)
Kuoyi: stripe 1 unit higher so the side view shows the canopy outline: GLARE_V 369,377.5 (centre on the shoulder / top-face edge, up 10 at fwd 52, 12.5 at fwd 30; F16D_2 was 365,372). SH unchanged, PIC 5043d5e8. Files f16/d3.

## F16XL_4 (Kuoyi 2026-12-29: split the elevon, actuator fairing between flap and aileron)
`python3 f16xl_split.py F16XL_3.SH OUT.SH` (F16XL_3 = `f16xl_k1_fix.py src/F16XL_kuoyi1.SH OUT.SH 41,-13,1`, Kuoyi's own
file, so nothing is rebuilt). Each one-piece elevon is cut at x 24/25: inner = flap (stabR/L channel = pitch + roll/2),
outer = aileron (ailR/L, roll), same hinge (11,-34)-(36,-35), 20 deg. Between them a fixed actuator fairing 1 unit wide,
standing 1 above the upper surface and 1 below the lower one, from fwd -33 to an edge at fwd -46 (5 behind the trailing
edge), flat grey 150. One hook per side (first old elevon site `6E`, the other 3 `38` skipped): 82 table at slot 600 +
two 06 nodes on the rest elevon surface planes (above: lower half, elevons, upper half; below: the reverse). The f16_ctl
block is rewritten in place (table 54 -> 78 entries, CTL x86 re-assembled, rudder hooks copied after it); elevon hooks at
the CODE tail. Thin flat faces split into triangles (sh_crashfix.metric risky count unchanged, 30). 65,024 B.
Checks: fa_render sheets (gear up/down, PT loadout, AB) no crash, empty82 OK, test_sh_flow exact, painter 10,982 px
(F16XL_3 9,542; the extra is the fairing against the wing seen exactly edge-on, el 0). Files f16/xl4.

## F16XL_5 (wing root thickness)
Kuoyi: (19,34,1) had the upper and lower leading-edge copies on top of each other -> no thickness at the root, a step at
the body. `python3 f16xl_lept.py F16XL_4.SH OUT.SH 19,34,1 19,34,2 upper` moves the upper-surface copy (both sides) to up 2
and recomputes the fan normals. Checks as F16XL_4 (no crash, empty82, sh_flow exact, risky 30). md5 00bc732d. Files f16/xl5.

## F16XL_6 (Kuoyi 2026-12-29: A-6 style six-pack Mk-82)
`sh build_xl6.sh OUT.SH OUT.PIC`: `build_xl.sh` with `STORES=f16xl_stores.py` (f16_stores XL + MER / TER kinds 16 / 17:
FA rack JTs MK82AIR "x6" / MK82HD "x3" / Rockeye SAN11 / R440 matched by `f18_stores.MULTI` on the long name, two T groups
of three Mk-82 (one each side of the 1-unit pylon, one under it, no rack beam, like A6_4), C4 calls of the Mk-82 part
(FA MK82.SH, the BOMB kind is a real part again but no name draws a single Mk-82: still Mk-83 per F16_20), rack 8 under
the wing with its own pylon copy; inner + mid wing stations), then `f16xl_replay.py` re-applies Kuoyi's edits of F16XL_2
(src/F16XL_kuoyi1.SH: 102 byte runs, found again by their 24-byte context, 56 of them shifted by the bigger stores block),
then k1_fix / split / lept as F16XL_3..5 and `f16xl_compact.py` (shcompact + the f8_ctl entry table, which shcompact does
not know: entries are int16 from the CTL base, without the fix the elevon CTL wrote the wrong bytes - plain shcompact of
F16XL_5 shows the same 240 x86 mismatches). `SH_MAX` lets the intermediate files pass 64 KB; the result is 65,024 B
(CODE 62,153 of 62,464). `f16_gear_store_order.py` got a far form (`6E` calls) when the stores block is out of rel16 reach.
PT (f16_var_pt.cjs): hp4 / hp5 max weight 71, hp5 default MK82AIR x2, max weight 55,100.
Checks: verify.py OK (x86 0 mismatches, draw lists identical), fa_render --diff vs F16XL_5 without stores 0 px (his
edits intact), PT sheet no crash, empty82 OK. md5 e5c08ce1 (PIC unchanged 2d617853). Files f16/xl6.
## F16_30 (canopy glare on the one-seat F-16)
Kuoyi: add the F16D_3 glare to the F-16C. `sh build30.sh OUT.SH OUT.PIC` = build29 SH (unchanged 09508017) + `f16_glare.py` (F14 stripe along the side/top glass edge of the F-16 canopy picture, line (1,137)-(57,137)-(64,134)-(89,118), FF texels only). build_f16d.sh now starts from build30, so ONE _F16.PIC (0b8fc301, 548 rows) serves F16.SH, F16D.SH (and the XL). Files f16/v30.

## F16_31 (glare on the top glass)
Kuoyi: stripe higher, following the canopy curve, the two stripes close together on top: f16_glare LINE (2,141)-(57,141.5)-(64,140.5)-(88,119) (top glass near the centre edge + rear triangles). SH unchanged; shared _F16.PIC 1c2dfd23 (with the F16D glare). Files f16/v31.

## F16_32 / F16D_4 REVERTED
Kuoyi 2026-12-29: back to _31: intake pods at (8,-10,33) again (f16_stores PT[10], pt/F16C.PT and pt/var hp9). NOTE: F16XL_7 (1db3d7f1) was built with the moved pods; a rebuild now gives the pods of F16XL_6.

## F16XL_7 (Kuoyi 2026-12-29: root gap, tip missile, six-pack one bomb at a time)
`sh build_xl7.sh OUT.SH OUT.PIC` (build_xl6 now runs `XL_RACK=mer XL_TIPX=50` and still gives F16XL_6 e5c08ce1).
- Root "gap": F16XL_5 raised only the upper copy of (19,34,1); the lower root fan triangle (14,-34,0)-(19,34,1)-(18,34,0)
  stood at 45 deg, faced sideways and was drawn as a black line from the side; the root front was open between the two
  copies. `f16xl_lept.py ... 19,34,1 19,34,0 lower` flattens it, `f16xl_rootfix.py` adds 3 faces per side (root wedge +
  2 triangles to the strake LE point) in a block `6E`-called from each lower-surface site. The darker band seen from
  BELOW at grazing angles is the wing underside (FA shades faces seen edge-on dark; the stock F-16 does it too).
- Tip missile x 50 -> 49 (f16_stores XL_TIPX, PT hp7).
- `f16xl_stores.py` default mode: MK82.JT x 12 on the mid wing pair (PT hp5, max weight 66) drawn as A6_5: 6 extra slots
  a side (ranks R 12..2 / L 11..1: front outer, front inner, front lower, rear outer, rear inner, rear lower), the main
  slot draws the tall rack pylon for a Mk-82 (new generic `f18_stores.SLOT_PART`), hand-made order per side (S.GROUPS).
  MER / TER kinds dropped (MK82AIR now shows 1 bomb); MK-82 = Mk-82 shape everywhere a Mk-83 can hang; FALL_NSTATE 8.
Checks: verify OK, PT sheet + counts 12 / 9 / 4 / 1 no crash, empty82 OK. 65,024 B (CODE 62,383 of 62,464), md5 1db3d7f1.
Files f16/xl7.

## F16XL_8 (build_xl8.sh)

Kuoyi 2026-12-29: "翼端飛彈往後退三單位 / GBU-31 32 的炸彈尾翼你畫灰色 改回綠色 / 注意所有炸彈外掛的單面顯示與穿透".
- Tip missile 3 back: fwd -32 -> -35 (f16xl_stores sets `XL_TIPF=-35`; PT hp7 [49, 1, -35] via f16_var_pt.cjs).
- `BOMBFIX=1` (f16xl_stores default, f16_stores default 0 so F-16C/D builds are unchanged until Kuoyi OKs the XL):
  - Mk-82/83/84 fins: fa_weapons.load turned both faces of each FA fin pair the same way, so the horizontal fins showed
    from one side only. `f16_stores.two_sided_fins` turns the smaller faces of a same-winding fin cluster over (lone fin
    faces get a reversed copy) and drops zero-area line faces.
  - GBU-31/32 (JDAM) X tail fins green (were grey).
- SH md5 df8066a0, 65,024 B, verify OK, PIC unchanged (2d617853). build_xl6/7 still reproduce e5c08ce1 / 1db3d7f1.

## F16XL_9 (build_xl9.sh), F16_33 / F16D_5 (build33.sh)

Kuoyi 2026-12-29 09:34: "改成這種掛載 / 翼端高G白線應該從翼端後緣拉出 / 把改過的武器顏色 翼面修正提供給 C D / 把C 型的座艙反光也應用到 XL".
- pt/var/F16XL.PT = his own PT (f16_var_pt.cjs reproduces it byte for byte): centreline GBU29.JT (GBU-31), inner GBU10.JT x2,
  mid MK82.JT x12, outer AIM-9M x2, tip AIM-120, maxWt 52,800. The SH already drew all of these.
- f16xl_vapor.py: SH header CE wingtip points (FA's high-G white lines) (-+51, 1, -23) -> (-+48, 1, -41) = XL tip trailing edge.
- XL now ships the shared F-16C/D _F16.PIC (1c2dfd23, C canopy glare); fa_render sheet of XL with it vs. the old
  2d617853 + glare: 0 px different (the rows that differ are not used by the XL). XL SH md5 d18965bc.
- build33.sh: F16_31 / F16D_3 with BOMBFIX=1 -> F16.SH bd3a76da (62,464 B), F16D.SH a1c57e27 (64,000 B), PIC 1c2dfd23.

## Repo upload (Kuoyi 2026-12-29 10:01 "C D 的 PT 用這個定稿，C D XL上傳 repo")

- PT/F16C.PT + pt/F16C.PT and PT/F16D.PT + pt/var/F16D.PT = his final PTs (byte for byte); PT/F16XL.PT = pt/var/F16XL.PT.
- SH/F16.SH = F16_33 (bd3a76da), SH/F16D.SH = F16D_5 (a1c57e27), SH/F16XL.SH = F16XL_9 (d18965bc), PIC/_F16.PIC = shared 1c2dfd23.
- Note: f16_var_pt.cjs no longer reproduces F16D.PT (his loadout); copy his file instead of regenerating it.
## F16_34 (flaps + bigger fin badge; on F16_33)
Kuoyi 2026-12-29: flaps never lowered since F16_9 (stock down poses switched off) -> f8_ctl.x86 optional `flap` (obj byte +0x170 bit 0, as f14_flap): both aileron channels -256*FLAP_DEG/AIL_DEG (default 20 deg TE down), roll added on top; f16_ctl passes it (not XL). So build13/29/30/f16d now include flaps. Fin squadron badge (E0 slots 0/1, verts 303-306 / 319-322) had shrunk to 9x8 with his fin edits -> f16_badge.py: swept parallelogram up 15..28, fwd -33..-44 bottom / -45..-56 top, whole 128x128 picture on it. `sh build34.sh OUT.SH` (deliver the shared _F16.PIC 1c2dfd23 of build_f16d). F16.SH 553a602f (flaps up: fa_render sheet 0 px vs F16_33). fa_render --obj flaps=1 added. Files f16/v34.

## F16XLE (build_xle.sh, f16xle.py)

Kuoyi 2026-12-29: "製作 F16XL 新塗裝，機頭偏白（跟ATF.sh一樣） 機身改成黑色 邊緣黃色細條 稱為 F16XLE" (black F-16XL photo reference).
Same-length edit of the F16XL_9 SH (file is full):
- sh_static_faces.py: static scan of every reachable face (all node branches, 6E calls, C4 parts at rest, F0 push targets).
- Flat airframe faces: nose (centroid fwd >= 70) -> 147 (ATF.SH nose grey), rest -> 160 with flags &~0x22|1 (unlit black,
  F14W rule: lit black shows grey on sun-facing faces). Gear (F0 group below up -3), colour-0 faces (canopy, pilot,
  intake, flame) and stores untouched.
- Every textured skin face is re-pointed to ONE canvas in a free see-through spot of the PIC (u40 v184, 70 rows):
  v = sv + 2 x (distance of the vertex to the nearest edge line), row 0 yellow 164, rows below black 160; nose faces
  -> a white column. Edge lines: chine -> strake -> cranked LE -> tip -> trailing edge, spine (mirrored). Lighting bit
  0x20 cleared on black textured faces. The 4 big decal faces (wing stars, fin badge) are skipped with `38`.
- E2 names -> _f16xle.PIC; PT = F16XL.PT renamed (F-16XLE, f16xle.SH, F16XLE.PT).
F16XLE_1: SH 32ee101d, PIC 2401b11b.
## F16_35 / F16D_6 (build35.sh)
Kuoyi 10:44: F16 flaps OK -> D; badge size = his hand-edited F16.SH (4cda8f7a): f16_badge.py now writes his badge (up 15..21, fwd -45..-35 / -49..-39, plane point up 18), build34.sh reproduces his file byte for byte. F16D_6 = F16D_5 + flaps + badge (452d7596; flaps up 0 px vs F16D_5). FIX: since #1294 PIC/_F16.PIC is the shared 548-row PIC; build13/10/11/var/xl now read src/_F16_base.PIC (old 479f67de), else build_f16d repacks the cockpit rows (broken D cockpit, PIC dc6ac9f8). XL is done in the F-16XL thread. Files f16/v35.

## F16XL_10 / F16XLE_2 (2026-12-29)
Kuoyi: "F16 flap OK 套用到 D 與 XL，中隊徽大小參考我給你的 F16.SH 套用到 D XL" and on XLE_1 "黑色部分開光影".
- `build_xl10.sh OUT.SH OUT.PIC` = build_xl9 chain with `XL_FLAP=1`: flaps down = both outer ailerons 20° TE down
  (f8_ctl `flap_fixed`, held there without roll on top: the file is full, 30 B instead of 59; inner flaps keep pitch + roll),
  then `f16_badge_ref.py src/F16_kuoyi4.SH` copies his badge (verts 303-306 / 319-322 + both faces). SH 337a2144, 65,024 B.
- `build_xle.sh` now starts from build_xl10 and lights the black (`XLE_UNLIT=0` default). Lit black turns light grey on
  sun-facing faces (FA's light ramp, fa_render shows it): `XLE_FLATCOS=0.9` = F16XLE_2B, faces within ~25° of level
  (wing tops / bottoms) stay unlit black, the rest lit. `XL_BUILD=build_xl9.sh XLE_UNLIT=1` reproduces F16XLE_1's SH.
- 2026-12-29 Kuoyi "2B 好 上傳repo XL 也OK": XLE_FLATCOS default 0.9 (build_xle.sh = F16XLE_2B, SH 7771254d). Repo: SH/F16XL.SH = F16XL_10 (337a2144), SH/F16XLE.SH, PIC/_F16XLE.PIC (3262d526), PT/F16XLE.PT (+ pt/var copy).

## Repo upload F16_35 / F16D_6
Kuoyi 2026-12-29 11:16 "滿意 上傳repo 做新的 JKP": SH/F16.SH = F16_35 (4cda8f7a, his badge + flaps), SH/F16D.SH = F16D_6 (452d7596, flaps + badge). PIC/_F16.PIC and PT/F16C.PT, PT/F16D.PT unchanged.

## Spine / CFT variants with real geometry: F16D_7, F16I_2, F16CC_2 (2026-12-29)
Kuoyi: "F16D = 雙座+機背艙 (Brakeet / Singapore D+), F16I = 雙座+機背艙+CFT (Sufa, Block 52+/60/70 two-seat),
F16CC = 單座+CFT (Greece / Poland / UAE) ... 要實際增加點面", "CFT 有微妙的曲線" (var1 vertex lifts were invisible -> void).
`sh build_spine_cft.sh OUTDIR` (BASE35=dir with build35 outputs skips the 80 s rebuild) = build35 (F16_35 / F16D_6) ->
`f16_spine_cft_lod1.py` (LOD 1 ridge / shoulder lift) -> `f16_spine_cft.py FLAGS` -> remove_dead shcompact + verify.
- `f16_spine_cft.py`: new 82 table at slot 700 (the cockpit block uses 600+ and can run between), one `F6` per point,
  Gouraud faces colour 153 (= the look of the body's 156 underlay under its mostly transparent texture).
  S spine = canopy rear ring at fwd 20 (top 12) -> x +-5 / top 11 at fwd -21 -> fin LE root (+-1,-27,11) / (0,-29,12),
  bulkhead cap (col 158) at fwd 20; cockpit rear-glass taper (tip (0,7,9)) skipped, deck cut at fwd 20.
  C CFTs = loft per side, rings fwd 28 / 20 / 6 / -8 / -21 / -34 / -48, envelope 0 .55 .95 1 .85 .45 0, 5 points across
  (inner base x 5 line, crest up ~9.4, outer wall to the strake edge x 11 / wing root (10,-21,1)); end rings = body vertices.
  Old faces inside the shapes are skipped (top strips + stock fin fillet for S; shoulder / strake strips x 5..11 between
  fwd 28 and -48 for C). Quads twisting more than TWIST=1.0 are split.
- Draw order (pen check, 60 views): one `6E` call replaces the cockpit call (two-seat) / pilot billboard (one-seat); its
  block: node fwd 20 (eye in front: shapes then cockpit, else cockpit first), shapes chained on x = 0 nodes:
  L-CFT, fin-box L wall, [strips x 0..5 + spine + stock fillet + fin-box top], R wall, R-CFT (reversed for eye x < 0).
  Those old strips / fin-box faces are moved into the block (their own BSP place painted them over the new shapes).
  Painter error px: F16D_6 3,422 -> F16D 3,120 / F16I 3,252; F16_35 3,410 -> F16CC 3,195.
- Sizes after shcompact: F16D 63,488, F16CC 64,000, F16I 65,024 (CODE 143 B left). md5 F16D 84780c67, F16CC 9d78610a,
  F16I d76c3800; _F16.PIC unchanged 1c2dfd23. Crash test (fa_render, 170 random cams 40..1500 ft) = same as stock.
- PTs `f16_cft_pt.cjs`: F16CC = PT/F16C.PT, F16I = PT/F16D.PT, each + CFT (empty +900, fuel +3,000, maxWt +3,900);
  F16D keeps PT/F16D.PT. Copies in pt/var. Files /mnt/project-files/f16/sc1 (F16SC_1.zip). Not in SH/ PT/ until approved.

### Spine / CFT v2: F16D_8, F16I_3, F16CC_3 (Kuoyi 2026-12-29)
Kuoyi hand-tuned F16D_7 (src/F16D_kuoyi_sc1.SH): spine top +1 (fwd 20 ring (2,12)/(0,13), fwd -21 ring (2,12)/(0,12)),
spine base at fwd -21 on the raised body points (5,-21,8) / (-4,-21,8), cockpit rear deck top +1. Now the default
(`SPV=2`; `SPV=1` rebuilds F16D_7 / F16I_2) and used for F16I too. New in v2 (all default with SPV=2):
- `SPTEX`: spine top faces carry the stock spine strip (_F16.PIC u 186-202, v 24 at fwd -21 .. 127 at fwd 20: panel
  lines + AR door) at the stock scale (8 texels / 3 units of arc from the centre line, clamped at the strip edge).
- `CFTTEX`: CFT faces carry the stock shoulder skin (u along fwd, v by the arc fraction inner base -> outer base); the
  20..-21 part reuses the -21..-48 island (the stock one is at v > 255 = u16 UVs).
- `BODYREF`: new points that are main-buffer body points (CFT end rings, spine base) index the body slot (no copy, no
  F6) - frees ~290 B so F16I fits (81 B CODE slack). One spine side quad is now split (twist > 1).
Geometry of F16D_8 = Kuoyi's file. Painter px: F16D 3,075 (his 3,073), F16I 3,215, F16CC 3,227 (F16_35 3,410).

### Long spine + Kuoyi's pictures: F16D_9, F16I_4, F16CC_4 (Kuoyi 2026-12-29 18:24)
Polish F-16D photo: the spine runs to the tail and covers the whole fin root -> `SPV=3` (default): rings at fwd 20, -21
(his tune), -34, -48 (base on the body points 5 / -4), -56 (end face colour 154); fin root box faces and the top strips
under it skipped; rear-fuselage top faces (fwd -48..-61) drawn first from the block; the fin is drawn between the spine
halves (x chain L-CFT, spine L, fin + caps, spine R, R-CFT) so the spine walls hide the fin base.
Textures: his "F16 Spine Texture.png" / "F16 CFT Texture.png" (src/sc_tex) -> f16_sc_pic.py: unrolled strips (column = fwd,
row = arc: spine base -> top centre, CFT inner -> outer base) 178 x 15 each in _F16.PIC rows 226-255 (no face of F16 /
F16D / F16XL uses them; u8 UVs). Side view or top view chosen per row by the surface normal, fitted column by column to the
silhouette, panel lines kept, baked shading softened (CON 0.45). Textured faces 0x76c (no Gouraud -> no F6 records).
Painter px: F16D 3,625 (F16D_6 3,422; rest = speed brakes vs the spine tail), F16I 3,803, F16CC 3,227.
- 2026-12-29 19:51 Kuoyi: sampled seams were dots 1-2 texels off a line -> `CLEAN=1` (default): seams found by Hough
  (OpenCV, `pip install opencv-python-headless`) on a 4x finer sampling, nearly level / upright pieces snapped and merged
  into single rows / columns, drawn as 1-texel lines colour 156 over a smooth base (row-wise running mean). SHs unchanged;
  _F16.PIC bd82b626 (files f16/sc4).
- 2026-12-29 20:07 Kuoyi's 2nd spine tune (src/F16D_kuoyi_sc2.SH) = `SPV=4` (default): spine walls x +-3 from fwd -21 to
  -48 (body points under its base moved in to +-3), tail end x +-1; spine and CFT quads split only above twist 1.3 (as in
  his file; also saves the bytes F16I needs). Shoulder strips beside the narrow spine are drawn just before their side's
  CFT. F16D_10 / F16I_5 / F16CC_5 (files f16/sc5). Painter px D 3,599, I 4,046.

## Thin store faces split (2026-12-29, Kuoyi: F16CC external-view crash)

Dumps FA.EXE.17244 / 18004: both crashed inside FA's flat filler (0x4C6ECC, misaligned stack -> ret into data) while
drawing the MK-83 shape's fuze quad (0.45 unit wide; CBU-97 uses the MK-83 shape). Kuoyi chose "split every thin
store face": f16_stores wraps every store kind (`STSPLIT_T`, default 0.6): untextured faces with 4+ corners and a corner
closer than T to its neighbours' line become triangles (sh_crashfix fan); a corner exactly on the line is dropped
instead. X-fin face groups follow. build_spine_cft.sh exports `FALL_C4ONLY=1` (variants carry a centre tank only:
only that tank's falling effect, -512 B) so F16I fits (CODE 37 B left). Emulator crash test = stock (2 near-plane).
## F16TB (Thunderbirds livery, 2026-12-29)
`sh build_tb.sh F16TB.SH _F16TB.PIC F16TB.PT` = repo SH/F16.SH (F16_35) + `f16tb.py`: same-length edit, own `_F16TB.PIC`.
Every skin textured face gets its own copy of its old picture chart (moved to free texels; new UV = old UV + offset), painted
from the world position of each texel off Kuoyi's 3-view `ref/F16TB_3view.png` (face up -> top view, down -> bottom,
else left side; fitted by silhouette IoU), stock panel lines kept as darker seams. Faces carrying red / navy are unlit
(white 145 there, lit white 146). Flat skin faces take the majority colour. Wing star / fin badge decals skipped (38).
Left flaperon neutral faces (vertices not resolvable statically) get the mirror of the right ones.
Not yet: stabilator trailing-edge bands (stab faces are flat = one colour each).
## F16T_1 (Kuoyi 2026-12-29: ROCAF "Apollo" 太陽神 livery, F16T.SH from F16.SH)
`sh build_f16t.sh OUT.SH OUT.PIC OUT.PT` = `f16t.py` on SH/F16.SH (F16_35) + PIC/_F16.PIC, reference = his painted texture
sheet src/f16t_ref.png (3-view src/f16t_ref_3view.png). Same-length SH edit: E2 -> _f16t.PIC; both fin sides (fin quad, tip
cap, rudder at rest; L 0x3946/0x396d/0xe8f8, R 0xe8ac/0x3a7c/0x3aa3) get their own canvas (5 texels/unit, 205x140 each) in
new PIC rows 548-827, so 6677 reads right on both sides. Canvas = stock fin texel under each world point (panel lines,
see-through over the grey underlay), then the reference fin sampled by a root/tip bilinear map (sun disc, white ring, rays,
emblem, 6677 inside NUM_BOX only); plain grey stays see-through. Fin badge faces (E0 squadron art) skipped with `38`
(emblem painted). White double dot row on the fin-root fairing sides. Body / wings / national insignia unchanged.
PT F16T.PT = PT/F16C.PT renamed (F-16V / "F-16V Viper ROCAF Apollo", f16t.SH). SH bb2fdbfb, PIC 08bb92c7, PT c2da0787.
Files /mnt/project-files/f16/t1.
## F16N (F-16N US Navy aggressor livery, 2026-12-29)
`sh build_f16n.sh F16N.SH _F16N.PIC F16N.PT [preview_dir]` = `f16n.py` on the repo SH/F16.SH (F16_35) + PIC/_F16.PIC with
Kuoyi's texture sheet `ref/F16N_ref.png`. Same-length edit: every textured skin face gets a planar chart of its view
(fuselage side L/R, top, bottom, wing top/bottom, fin L/R) painted from the sheet panel (3 camo tones + fin text, clean
1-texel seams by Hough), charts packed into free texels (u8 faces in rows/cols < 256), flat skin faces take the majority
tone, level faces unlit (XLE 2B rule), stars of the sheet painted out (FA's E0 insignia stays). Left flaperon hook faces
read slots loaded on another path -> corners mirrored from the right ones. PT = PT/F16C.PT renamed.
## F16IS: Israeli F-16I Sufa desert camo (2026-12-29)
`sh build_is.sh F16I.SH _F16.PIC F16I.PT F16IS.SH _F16IS.PIC F16IS.PT [preview]` (f16is.py), on F16I_6 (stores crash fix, sc7) + F16I_7.PT.
Reference: src/is_tex/F16IS_ref.png (his 3-view; F16IS_ref_sheet.png = his texture sheet, not used).
- Same-length SH edit (F16I has ~30 B free): E2 -> `_f16is.PIC`; textured skin texels repainted from world position
  (side view for side-facing texels, top view for up-facing, grey below; canonical |x| so left/right shared texels agree);
  stock seam texels -> camo 2-3 ramp steps darker. Colours sand 86 / green 103 / brown 93 / grey 150 (IS_COLS).
- Faces sharing texels with another colour class (wing / flaperon / belly bottoms) move: u16 faces to new rows (548 -> 756),
  u8 faces into free see-through texels below row 256 (else a 2x2 grey patch). Both fin sides get their own copy at 2x
  texel density (IS_FINK) painted from a cleaned fin (clean_fin: snapped colours, "516" redrawn with a stroke font, badge
  redrawn); the right side samples the digits mirrored so "516" reads correctly.
- f16_ctl hook faces (left flaperon) mix the part buffer with slot-600 copies: fill_hook_points takes the missing points
  from the nearest covering `82` table, otherwise they keep top-camo texels on the underside.
- Untextured skin faces: majority colour, Gouraud 0x02 cleared. Stabilators are untextured (one colour each).
- Fin unit-badge decal (col 0 big UV) skipped with 38 so the scorpion shows; wing insignia (FA E0) kept.

## F16T_2 (on F16_36: MK-83 fuze / thin store faces split, PR #1313)
`F16_SRC=/mnt/project-files/f16/sc7/F16_36.SH F16_PIC=/mnt/project-files/f16/sc7/_F16.PIC sh build_f16t.sh ...` (repo SH/F16.SH is
still F16_35). Same livery; rudder faces now 0xeb47 / 0xeb93. SH 80488d60, PIC 6bb94018, PT c2da0787. Files f16/t2.

## MK-83 fuze quad fix in other SHs (fuze_fix.py, 2026-12-29)
The MK-83 store's 4-corner fuze face (0.45 units thin, F16CC crash dumps) also sits in F16XL, F16XLE and F8.
`tools/shgen/fuze_fix.py IN OUT drop|split`: drop = face becomes the triangle of its first 3 corners (same length, for full
files); split = two triangles in a block before the CODE signature (grows section VAs when needed).
build_xl10.sh (and so build_xle.sh) now sets STSPLIT_T=0 and runs `fuze_fix.py drop` last: F16XL_11 4a1f7af3, F16XLE_3 435d6b16.
F8 has no build script: F8_21 f4148734 = `fuze_fix.py SH/F8.SH (F8_20) OUT split`. Renders with MK-83 loaded: 0 px diff.

## F16TI (F-16 tiger-stripe livery, 2026-12-29)
`TI_SH=F16_36.SH TI_PIC=_F16.PIC sh build_ti.sh F16TI.SH _F16TI.PIC F16TI.PT [pic.png]` = `f16ti.py` (f16tb.py method:
each skin chart copied to free texels, stock 1-px panel lines kept as seams, texels painted from world position) with
Kuoyi's 3-view `ref/F16TI_3view.png` (silhouette-fit top/bottom/side) and his sheet `ref/F16TI_texture.png` for the fins
(left "65", right "31 TIGERS" badge, mirrored in its box so it reads right). Colours by hue onto the fire ramp 179-189,
stripes 159/158, greys 147-156; seams 2 ramp steps darker; all livery faces UNLIT (lit fire ramp washes out to pale
yellow / black to grey). Wing E0 insignia kept, fin badge decal skipped. PT = PT/F16C.PT renamed ("F-16 Tiger").

## CFT seam cracks (CFTSEAM, Kuoyi 2026-12-29 "CFT 與尾翼根部有非常細的裂痕，左右都有")
- Inner base: the body strip edge (5,20,8)-(5,-21,7) (left (-4,-48,6)-(-4,-21,7)) ran up to 0.66 above the CFT inner points
  (an open slit seen from the side). CFTSEAM=1 (default) puts the inner points at fwd 6 / ring 4 / -34 one unit inboard,
  over the strip (drawn just before its side's CFT, so the CFT covers it; no thin faces added).
- Outer base: ring 4 moved from fwd -8 to -12 (CFT_S8) so the outer base passes through the strake corner (+-11,-12,2);
  at -8 it cut inside that corner (thin open sliver at the wing root).
- Background-hole count over 16 views (yellow bg): F16CC 2,231 -> 1,240 (stock F16 1,270). F16CC_7 30aff5a6,
  F16I_7 b65f33ac (65,024 B), F16D unchanged, _F16.PIC fc2e860f (CFT rows re-unrolled). CFTSEAM=0 = F16CC_6 / F16I_6.
## F16CCV_1 (YF-16 CCV, Kuoyi 2026-12-29)
"做F-16 CCV，從 F16.SH 改 取消進氣口下方兩個夾艙的SH空間，在進氣口下方加兩片小翼，要能隨動飛機操作 ... PT機動性要增強".
`sh build_ccv.sh F16CCV.SH _F16CCV.PIC F16CCV.PT [preview]` = build34 (F16_36 chain, airframe 0 px vs F16_36) with `NOPOD=1`
(f16_stores: no intake pods / pod pylons, POD kind = empty part, "EM A" -> NONE; -1 KB) -> `f16_canard.py` -> `f16ccv.py`.
- `f16_canard.py`: two all-moving canards on the intake's lower outer chamfer, 30 deg out from vertical (root (7, fwd 38..29,
  up -7), tip (11, fwd 31..27, up -14)), flat white 146 plates (two faces). f16_ctl method (no C4): one hook per canard =
  own f8_ctl CTL (rudder channel: player pedals / AI) rewriting the 82 copies + face planes, at rest = model coordinates.
  Turn +-25 deg about the spanwise 40 % chord axis, TE opposite to the rudder. Draw order: placed in the BSP like
  f18_stores.place_units (follow the canard centre to a leaf); the leaf's parent node is rewritten in place as `6E` call
  of its copy + `38`, the copy sends that branch to a new 06 node (best of axis planes / canard plane) with `6E` trampolines.
  Block 1,409 B. Emulator crash test 150 random cams with random stick / pedals: 0.
- `f16ccv.py` = f16tb method on ref/F16CCV_3view.png (fit IoU top .82 / bottom .83 / side .81): orange 181, navy 143,
  black 159 (unlit), white 146 lit / 145 unlit (also every face facing down more than 0.7: white belly). FA E0 insignia
  kept (stars of the 3-view painted out), only the fin squadron badge skipped; small lettering dropped, "USAF" (left wing)
  and "CCV" (fin) kept; fin mapped row by row onto the 3-view fin, "CCV" mirrored for the right side; wing LE flaps / tips
  use the plan views.
- `f16ccv_pt.cjs` from PT/F16C.PT: hp9 pods emptied, side accel 7 -> 28, vert 73 -> 110, yaw +-8, roll 330 deg/s
  (543 / 905), G onset 13, AI bank 110, 2..9 G blocks low-speed side x0.88, thrust +8 %; 1 G block unchanged.
- SH c33ef846 (63,488 B), PIC 7d51b626, PT 192f2781. Files /mnt/project-files/f16/ccv1 (F16CCV_1.zip), device
  C:\Temp\FAoutput\F16CCV_1.
### F16CCV_2 (Kuoyi 2026-12-29 23:18)
"後燃氣焰有些沒去掉的色，機頭雷達罩整個改藍色，座艙前到機頭那一小塊藍色不要，都是白色，尾翼下方藍色也不要 ... 去掉主翼國徽與機尾中隊徽".
f16ccv.py: AB flame frames reserved before packing (occ[144:187, 71:134] turned 3rd frame, occ[306:430, 208:254] frames 1/2:
the op-40 flame switch is not followed by the static face scan, so _1 had a chart painted over frame 3); `rules()` after
sampling: radome (fwd > 70) navy, windscreen (56) .. radome white, navy only on the spine strip (fwd -20..24, up >= 8,
|x| <= 4.5), black only on the wing plan view ("USAF"), orange off the spine top (|x| < 6) and belly (|x| < 9); every E0
decal face skipped (wing insignia + fin badge, his ask). SH a4ac18fc, PIC 41f25169, PT unchanged 192f2781. Files f16/ccv2.
### F16CCV_3 (Kuoyi 2026-12-29 23:35: PT becomes F16X.PT)
"以後要改叫做 F16X.PT 蓋掉原JKP內的，名字也改的跟原來 F16X.PT 裡頭一樣的名字": f16ccv_pt.cjs writes the CCV PT with the AFTI
F16X.PT names ("F-16A" / "F-16A Falcon AFTI" / "F16X.PT"), shape f16ccv.SH; everything else = F16CCV_2's PT. F16X.PT
8d4607a9. SH / PIC = F16CCV_2. When packed, JKP F16X.PT = this one (fsx.SH / _FSX.PIC then unused by any PT).

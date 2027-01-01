# F6F-3 Hellcat F6F_4 generator

Builds F6F_4.SH from Kuoyi's hand-edited F6F_3.SH (main LOD rebuilt, other LODs kept):

1. 3-blade prop (black, yellow tips) that stops when unpowered (rotor_stop logic: thrust obj+0x1EE, spin up 8 s / down 15 s), stock blur frames when fast.
2. Parked nose-up: PT PLANE[65] (ground pitch) = 10, tail wheel on the ground.
3. 3D main wheels + tail wheel with turning textured hubs (u2_core wheel C4s), shared gear part.
4. Stores from F6F.PT hardpoints: centre drop tank (hp2), 500/1000 lb bombs or rockets on wing racks (hp3/4), kind picked from the station's weapon name.
5. Sto-Wing fold: whole outer wing (with aileron) rotates heading 82 deg + pitch -75 deg about the hinge (x 25) when gear down, stopped, on ground, throttle < 20 %; 4 s fold / 3 s unfold. Wing stores hidden while folded.
6. Moving ailerons (+-20 deg) and elevators (L/R halves, 25 up / 15 down): player stick or AI bank-rate / G.

Usage: `python3 f6f_build.py F6F_3.SH _F6F.PIC OUTDIR F6F_4` (needs keystone, unicorn for emu.py).
Painter tree: MyOrder (DeepOrder with a real-progress split test, balance weight F6F_BAL=3) + an occlusion graph
without unbreakable object cycles. `zcmp.py` compares the emulated painter order with a z-buffer render.
The emulator (emu.py) runs the SH bytecode and its x86 (Unicorn) for a given state; view.py draws it.

## F6F_5 (2026-12-06)
- Prop stops when parked: powered = airborne, throttle >= 20 % or rolling (idle thrust alone counted as power in F6F_4).
- C4 heading sign as seen in game: +hdg turns fwd -> -x (F6F_4 folded the tips forward, underside out). rot() and emu.rotm follow it; FOLD_HDG = -82.
- Stores from Kuoyi's new F6F.PT (PT_HP): hp3 x +-9 centre section MK-82 (body container), hp4 x +-29 outer wing MK-83 (hidden while folded); bombs are FA's own MK82.SH / MK83.SH (fa_weapons.load). Store node draws store OR rack per side (F6F_4 drew both twice).
- Fin + rudder texels repainted navy (fin_navy).
- Draw order: folded wings outside the tree (far wing, body, near wing; planes x = +-19), prop outside the tree (plane fwd 39), object-separating split planes preferred (no unresolved cycles).

## F6F_6 (2026-12-06)
- Kuoyi: F6F_4's fold direction was right; F6F_5's light panel was the FAR wing drawn over the fuselage (draw order), not a wrong rotation. Heading sign reverted (+hdg: fwd -> +x, FOLD_HDG 82); the fold wrapper draw order is kept.
- Lowered hook = stowed hook turned HOOK_DEG 20 down about (fwd -50, up -4.5), cut 0.5 above the parked ground line so the tail wheel stays on the deck.

## F6F_7
Kuoyi on F6F_6: fold direction right, but the folded panels splayed outward and stood almost vertical.
Fold is now heading 98 (span swung back and 8 deg in toward the fuselage, mirror of the old 8 deg out)
and pitch -60 (chord 30 deg off vertical, top edge leaning in toward the fuselage), like the Sto-Wing photo.
Override with env F6F_HDG / F6F_PITCH. PT = his F6F.PT (hp3/hp4 attribute bytes 30/32).

## F6F_8
Kuoyi on F6F_7: angles right, but the fold pivot should be at the lower front of the wing root, not mid-chord.
HINGE moved from (25, fwd 4, up 0) to (25, fwd 16, up -2) (near the root leading edge, bottom), so the folded
panel now stands up from the wing stub over the main gear, like the real Sto-Wing. Env F6F_HF / F6F_HU.

## F6F_9
Kuoyi: ailerons only on the fixed inner wing section, none on the folding panel.
The inner-section trailing edge of F6F_3 is the stock flap (faces conditional on leftFlap/rightFlap 0 / -1).
Ailerons are now cut from the raised-flap faces (cond 0) between |x| 15 and 22, behind the existing
upper-surface line (15,-3.4)-(22,-2.6); they keep their flap condition, so with flaps down the stock lowered
flap shows instead. Aileron C4s now sit in the main tree (level-1 parts). x 13..24 gave painter errors
(aileron box overlapping the wing-panel box / straddling), 15..22 is clean. Faces wholly ahead of the hinge
are left uncut. tjfix() inserts rounded vertices lying on face edges (tol 0.8) into main-tree faces to close
the slits that BSP splits of non-planar wing faces opened (F6F_TJ=0 disables). Env F6F_A0 / F6F_A1.
Emulator tests must set _PLleftFlap/_PLrightFlap = 0, otherwise the inner trailing edge is not drawn.

## F6F_10
F6F_9 crashed FA when the external view was rotated. Cause: tjfix() inserted vertices up to 0.8 off an edge,
which made 78 concave polygons after FA rounding (F6F_8 had 7); concave polygons crash FA's filler.
tjfix now only keeps an insertion when the rounded polygon stays convex (convex()); F6F_10 has 3 concave faces
(the same stock ones F6F_8 had). Check with concave_check.py X.SH (emu, all drawn faces, two states).
Folded-wing notch: with flaps down the folding panel's flap stub (|x| 24..35, faces cond l/rflap) dropped and
stuck out of the folded panel. On the panel only the raised flap is kept, unconditional (inner flaps unchanged).

## F6F_11
Kuoyi: all pylons half as tall, bombs hung rolled 45 deg, no gap between store and pylon.
RACK_SCALE 0.5 (F6F_RACK): rack bottom moved halfway up to the surface, stores raised so their top on the centre
plane x = 0 (body_top, not the X fins) touches it. BOMB_ROLL 45 (F6F_BROLL): MK82/MK83 shapes rolled about
their own axis (MK82.SH spans up -6..0, axis at -3).
Draw order: raising the stores broke the painter tree. Two changes fixed it (12-view z-buffer diff 5331 -> 3270):
- the outer wings are drawn by the far wing / body / near wing wrapper (x = +-19) also when spread
  (F6F_WRAPALL=1), not as objects in the main tree;
- a split plane through an object box now costs OSTW = 200 (was 30): the centreline tank straddled x = 0 and the
  belly half on the other side was drawn over it.

## F6F_12
Kuoyi: stores and pylons on the outer (folding) wing must stay visible during and after the fold.
- The fold no longer zeroes the outer-wing store kinds (env F6F_HIDEFOLD=1 restores the old hide).
- The far wing / body / near wing wrapper is now an x86 order selector (F6F_SEL, default on) reading the eye
  i16 x/up/fwd at 0x51cdaa/ac/ae: wings folded and eye above the stubs (up >= 16, 2 up >= |fwd|, up >= |x|):
  body, far panel, near panel; else |x| >= 19: far, body, near; else R, L, body. pushad/popad around it.
- Prop drawn outside each sequence on the fwd = 39 plane (eye behind it: prop first). It was drawn over the
  folded stores from the rear.
- emu.py writes the eye to 0x51cdaa for the x86. Parked folded 14-view zcmp: 12474 -> 6648 px (F6F_11 with
  hidden stores 5285), flight 12-view unchanged (2614), concave 4 (same as F6F_11). SH 255b8f98, 48,640 B.

## F6F_13
Kuoyi: outermost station (hp4) now carries B32.JT; draw it like SU30MKM.SH's rocket pod.
- ROCKET kind (JT type 7, name not MK-8x) = UV-32-57 pod as in su30_stores.py pod(): 8-sided tube r 3,
  fwd -12..10, sides col 150/152/154, dark rear 158, front textured (Rec 0x264 col 151) with the tube-mouth disc
  painted by paint_pod() at PIC POD_UV (186, 2, 16) (free block checked against all textured face UVs).
  hp4 default kind ROCKET. PT_HP[4] x via F6F_HP4X.
- Folded, LE down, the 22-long pod stood up through the inner wing (Kuoyi chose / recommended fix): the wing pod
  C4 fwd field is patched every frame = cen_fwd - POD_SLIDE * FOLDP / 1024 (POD_SLIDE 12, F6F_PODSLIDE), so the
  pod slides aft along its axis with the fold and ends above the stub (lowest point up 0.2). Store sort box
  extended by the slide.
- Checks: flight 12-view zcmp 2972, parked folded 14-view 6516, concave 4. SH 06c1a4ae, PIC c4be7a2e.

## F6F_14 (PT only)
Kuoyi: F6F.PT performance to the F6F-5, keeping his HUD (F6F.HUD) and hardpoint edits. f6f5_pt.cjs (node,
uses tools/pt_core.js): `node f6f5_pt.cjs in.PT out.PT` (write CRLF after).
- 1G envelope (fps): stall 145 at SL (flaps x0.75 = 74 mph), 484 at SL (330 mph WEP), 557 at 23,400 ft (380 mph),
  ceiling 37,300 ft. G = n: low side x sqrt(n) (negative x 1.25 sqrt|n|), high side x 0.97/0.94/0.90 at 5/6/7 G;
  usable -3..+7 (G -4 and 8 blocks unreachable).
- Vne 400 kt (587 fps), MIL thrust 5,400 (about 3,000 ft/min at 12,600 lb), empty 11,100 (9,238 + pilot, oil,
  ammo), fuel 1,500 lb (250 gal), max 15,415, roll +-90 deg/s, AI max alt 37,000.

## F6F_15
Kuoyi: cracks in the main wing; drop the moving ailerons; flap half as deep (along the fuselage axis), no cracks.
- NOAIL (F6F_NOAIL, default 1): no aileron cut / C4 (their cuts were the big slits); the x86 ail routine writes
  to 32 dead bytes ARC4/ALC4.
- half_flaps() (F6F_FLAPHALF): inner flap (|x| 8..25) cut at half chord; front half always drawn, rear half
  = raised flap (cond 0); lowered (cond -1) = rear half turned F6F_FLAPDEG 40 deg down about the upper-surface
  cut line + two-sided filler faces from the lower cut line and dark end caps (no slot). Stock lowered faces dropped.
- tjfix_tree (F6F_TJ=2, default): T-junction fix on the main AND wing-panel trees; a face whose insertion rounds
  concave becomes a triangle fan (apex keeping the winding, parent normal kept) instead of keeping its slit.
  VA grow 0x6000 (F6F_GROW). Preview shading of fan triangles looks jagged (emu uses the rounded geometry);
  FA uses the stored normal.
- Checks: flight zcmp 2695 (F6F_13 2972), flaps down 2871 (3100), parked folded 6059 (6516), concave 2 (4).
  SH 73785399, 51,200 B.

## F6F_16
Kuoyi: F6F_15 crashed once in game; check the twisted-face fix. No dump reachable from here.
Untextured risky faces: 0 (as F6F_13). Suspects removed:
- ALLFAN (F6F_ALLFAN, default 1): every T-junction fix becomes triangles (ear clipping on the rounded points,
  rounded duplicates dropped) instead of a polygon with a collinear corner: such a corner can round concave in eye
  space (FA filler crash, F6F_9 lesson). 28 sliver faces that cannot be triangulated keep their original corners.
- TRI_FLAP (F6F_TRIFLAP): every new half-flap face (fixed front, raised and lowered rear) is triangles; the
  lowered flap is rotated off the integer grid and its quads rounded non-planar.
- Parts blades/wR/wL/k1..k4 emitted before MAINBODY (F6F_PRE) to keep rel16 reach; VA grow 0x8000.
- Checks: concave 0 (F6F_15: 2), flight zcmp 2680, flaps down 3744 (edge slivers only), parked 6043.
  SH a7cab0df, 58,368 B.

## F6F_17 (PT only)
Kuoyi general rule (2026-12-06): for landing speed feel, the 1G envelope minimum at 0 ft = F14.PT's (270 fps);
apply it whenever a real envelope is tuned. `node stall270.cjs in.PT F14.PT out.PT` (LF in, write CRLF after):
1G low side raised to 270 at 0 ft, rising with altitude to the unchanged peak (F6F: 270/276/292/314/331, peak
400 @ 37,300). Other G envelopes untouched (F14.PT also has 2G low < 1G low). His thrust 7800 / max wt 17400 /
hardpoint edits kept. PT e3ce4de8.

## F6F_22 (2026-12-11): insignia fixes
`python3 f6f_us42_fix.py SH/F6F.SH PIC/_F6F.PIC OUT.SH OUT.PIC` on F6F_21. Upper-left wing star moved from the floating
decal faces (wing skin 0x8ec0/0x8ee1 was drawn over them = dark block) onto the wing skin itself (planar u16 block at PIC
row 395, spread + folded copies); upper decal faces made transparent. Light strip above the fuselage stars -> body blue 143.
F6F_23 (2026-12-11): in game the skin triangles 0x8ec0/0x8ee1 still showed as a plain block over the star even with the
new UVs (FA does not draw the block texture on them). Upper star moved to (-44.3, 8.8) r 5.0, clear of them. Script input
is F6F_21 (`f6f_us42_fix.py F6F_21.SH _F6F_21.PIC ...`).

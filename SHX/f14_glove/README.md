# F-14 wing root showing through the glove (F14_12, 2026-12-18)

Kuoyi: from above (and some views from below) the swept wing root is drawn over the wing glove.
Cause: main-LOD BSP nodes 0x105d (right) / 0x1011 (left) split body and wing+stab with a plane at x = +-19 tilted 16 deg;
the wing root sits inside the glove on the body side, so from above the body (glove) is drawn first and the wing over it.

`tools/shgen/f14_glove_order.py SH/F14.SH F14_12.SH tools/shgen/f14_glove_sel.json`
- body faces that overlap the wing (all sweeps) in plan view: glove top skin (normal up, 15 R / 13 L) and glove lower skin
  (normal down, up >= 0, 5 + 5) are skipped in place (38) and redrawn next to the wing: the wing sweep x86 now returns to a
  new block `6C up 4 [lower skin] [6C up 4 [F0 -> wing C4] [top skin]]`
- shcompact afterwards: size 64,512 (unchanged).
- check (324 views, sweeps 0/16000/32767, painter vs z-buffer, 160 px): wing-over-body pixels 20,228 -> 3,554,
  all wrong pixels 29,068 -> 13,887. Remaining: wing vs stab (old) and the deep nacelle bottoms from low rear views.
- test_sh_flow exact, sh_empty82_check OK. F14.SH only; SH/ not replaced.

## F14_13 (Kuoyi: from above the dark-grey triangle behind the glove must stay under the wing)
Top faces aft of the glove (max fwd <= -26: R 0x2c0e 0x311e 0x25c2 0x25f8, L 0x2ea6 0x2ecd 0x1b62 0x1b7b) stay in the body (drawn before the wing). f14_glove_sel.json updated. 64,512 B, test_sh_flow exact.

## F14_14 (Kuoyi on F14_13: dark-grey triangle still over the wing, glove-pylon weapons show through the glove)
- Weapons: F14_13 removed the glove skin from the body, so when the eye is on the body side of the BSP plane (wing first,
  then body) the glove-pylon stores were drawn after the moved skin and showed through it. Now the glove faces STAY in the
  body (`"keep": true` in f14_glove_sel.json) and a copy is drawn after the wing:
  wing x86 returns to `12 call [F0 -> wing C4] ; lower skin ; top skin ; 1E` (back-face culling picks the side).
  Eye outside: body, wing, copy (glove over wing root). Eye inside: wing, copy, body (= the old order, stores correct).
- Triangle: the deck faces behind the glove trailing edge (R 0x26f7 0x2709, L 0x1ac6, fwd -26..-4) are no longer copied,
  so the swept wing is drawn over them.
- 65,024 B. 324 views with AIM-54C on all stations (canonical duplicate faces): wrong px 58,889 (stock) / 55,627 (F14_13)
  -> 47,409; wing-over-body 23,659 / 16,049 -> 8,427 (now includes the triangle on purpose); store-through 5,158 / 12,581
  -> 3,353. test_sh_flow exact, sh_empty82_check OK. F14_14_compare.png (rows: top, above-left-rear, below): stock painter | z-buffer | F14_14 painter | z-buffer.

## F14_15 (Kuoyi on F14_14: top OK, straight below OK, still wrong from about 45 deg below)
- From low side views the wing (outside the BSP plane: body first, then wing) was drawn over the vertical outer intake
  walls under the glove (x = +-22, up -6..4): R 0x2bf4 0x2c3a 0x2c4c, L 0x2f7b 0x2f8e (`"wall"` in f14_glove_sel.json).
- Block per side is now `6C up 4 [walls] [12 -> F0 wing C4 ; lower ; top ; 1E]`: eye below the wing plane -> wing, then
  the wall copies; eye above -> wall copies first (the wing covers them).
- Lower-skin copies 0x2c8a / 0x2fda dropped (they covered the glove-pylon stores from below).
- Space: the 24-byte 1E fills after both main wing C4s (`1E 38 18 00 1E x24`) are dead; removed with shcompact
  RD_FORCE (`"rd_force"` in the json). 65,024 B.
- 324 views with stores: wrong px 47,409 (F14_14) -> 45,866; wing-over-body at -40 deg 1,534 -> 1,118, at -60 2,205 -> 1,876.
  test_sh_flow exact, sh_empty82_check OK. F14_15_compare.png: el -40, az 60 / 300: F14_14 painter | z | F14_15 painter | z.

## F14_16 (Kuoyi on F14_15: ~45 deg below still shows the whole wing root; small intake piece over the swept left wing from above, already in F14_14)
- Small intake piece: the lower-skin copies 0x2d54 (R) / 0x30bc (L) are slanted outward (normal x 14,700), so they are seen from
  above-side and were drawn after the wing. All lower-skin and wall copies are gone.
- Below: what hides the wing root from below is the intake bottom (up -12), not the glove skin. Instead of copying faces, the two
  BSP nodes 0x105d (R) / 0x1011 (L) now go through an x86 chooser (`"below_first"` in f14_glove_sel.json, `below_block()`):
  eye.up < -|eye.x|/2 (from below, steeper than ~27 deg) -> draw wing+stab first, then the body; otherwise the original node.
  The node site becomes an F0 trampoline; children are reached through F0 trampolines (rel16 cannot reach from the block).
  The x86 only reads the eye (0x51CDAA/AC), writes nothing.
- Glove top copies (above) unchanged. 65,024 B. 324 views with stores: wrong px 45,866 (F14_15) -> 44,690; wing-over-body
  at -60 1,876 -> 1,074, at -40 1,118 -> 750. test_sh_flow exact, sh_empty82_check OK.
  F14_16_compare.png: el -45, az 60 / 300: F14_15 painter | z | F14_16 painter | z.
- tools/shgen/sh_hdr_shrink.py (not used yet): header 0x400 -> 0x200 and drop the 23-byte $$DOSX section like the stock
  AWACS/EIFFEL/CAPTL SHs = 1 KB more room under 65,536 if a later version needs it.

## F14_17 (Kuoyi on F14_16: below OK, straight above OK; from oblique above the dark-grey triangle still covers the flap)
- When the eye is on the body side of the BSP plane (oblique above) the order is wing, then body, so the deck-triangle faces
  behind the glove (R 0x26f7 0x2709, L 0x1ac6) were drawn over the inboard flap. They are now taken out of the body (38 skip)
  and drawn in the wing block BEFORE the wing (`"pre"` in f14_glove_sel.json), so the wing always covers them.
- 65,024 B, test_sh_flow exact, sh_empty82_check OK. F14_17_compare.png: el 25 az 250 close-up: F14_16 painter | F14_17 painter | z.

## F14_18 (Kuoyi on F14_17: triangle now covered, but from that oblique-above angle the weapons show through, both sides)
- F14_17 took the deck triangle out of the body; when the eye is on the body side of the BSP plane (wing, then body) the
  glove-pylon stores were then drawn over the wing. The triangle is back in the body (no `pre`).
- The chooser now has three branches (`"above": 0`): eye.up < -|x|/2 -> wing then body (below, as F14_16);
  eye.up > |x| (above, steeper than ~45 deg sideways, any angle from straight behind/ahead) -> body then wing, so the wing
  always covers the triangle and the stores keep their body order; otherwise the original node. x86 now 32-bit (movsx/cdq).
- Space: the 5 dead bytes left at each node site are removed too (`rd_force` + `rd_min` 5). 65,024 B.
- AIM-7M on all stations, 36 above views (el 20/35/50): store-through px 602 (F14_16) / 744 (F14_17) -> 337;
  triangle drawn over the wing 1,999 / 326 -> 593. test_sh_flow exact, sh_empty82_check OK.
  F14_18_compare.png: el 35 az 200: F14_17 painter | z | F14_18 painter | z.

## F14_19 (2026-12-18): weapons through the intakes from below
Kuoyi: "從下方角度看，武器偶而會穿過進氣道". Stock geometry: the tunnel, under-intake and
glove-pylon stores sit 1-3 units INSIDE the tunnel floor / intake bottoms; FA draws a store after
the body, so the sunk half shows through the skin. `tools/shgen/f14_store_drop.py F14_18.SH F14_19.SH
tunnel=2 intake=3 glove=2` lowers the C4 `up` of every weapon-type record at those stations
(36 + 20 + 20 records, 76 bytes, same size 65,024). 60 below views (AIM-7M + AIM-54C): store-through
13,216 px -> 2,199 px; what is left is mostly the FAR glove pylon drawn after the far intake (draw order, not
geometry). md5 e94e763f14f56a4840323d35cb068253. Compare: F14_19_compare.png (yellow = weapon over skin).

## FINAL = F14_18 (2026-12-18, Kuoyi: "以 _18 作為定稿"; F14_19 store drop abandoned)
Repo SH/ F14 F14B F14J F14S F14W FIR FBC = F14_18 method. `tools/shgen/f14_glove_map.py SH/F14.SH SH/<V>.SH
tools/shgen/f14_glove_sel.json out.json` maps the face lists / BSP nodes / wing C4s (by hook rank) / rd_force spans
onto each livery (livery spans whose dead bytes are reused are skipped). F14B/F14J/F14S/F14W are 112-341 B too big:
`sh_hdr_shrink.py` first (header 0x200, no $$DOSX, like stock AWACS/EIFFEL) -> 64,512 B; F14/FIR/FBC 65,024 B normal header.
test_sh_flow 7/7 exact; 32-view painter check wing-over-body 36,524 -> 6,666 px on every variant. JKP601 v028 (_D only).

## F14_25 (2026-12-19): cockpit rear view fix
Kuoyi: in the cockpit rear view the tails sat wrong since F14_18 (F14_23 = pre-glove git copy looked right; F14_24 = F14_18 with tails back still wrong).
Cause: the "above" branch of the below_first chooser (eye.up > |eye.x|) draws body then wing/stab; the cockpit eye is x 0, so the wing+stab parts were drawn over the body. Original node draws them before the body there.
Fix: sel `above_minx` (24): ABOVE only when |eye.x| >= 24 (eye outside the body width), else the original node.
Build: `sh_hdr_shrink.py` on git 3989c79 SH/F14.SH (tails +3), then `f14_glove_order.py base F14_25.SH f14_glove_sel_F14_25.json` -> 64,512 B, md5 7cee512e.
Checks: test_sh_flow exact, empty82 OK; cockpit draw order = F14_23's; 648 external views identical to F14_18 except 12 on the centreline from front-above; wob 32 views wing-over-body 6666 -> 6367.

## FINAL 2 (2026-12-19): F14_25 method on all seven
Kuoyi "正確無誤" on F14_25. Repo SH/ F14 F14B F14J F14S F14W FIR FBC rebuilt: base = git 3989c79 SH/<V>.SH (tails +3) ->
`sh_hdr_shrink.py` (all seven now, 64,512 B) -> `f14_glove_map.py ref(3989c79 F14.SH) base sel` + `"above_minx": 24` -> `f14_glove_order.py`.
F14.SH = F14_25 (md5 7cee512e). test_sh_flow 7/7 exact, empty82 OK, cockpit order = pre-glove order on all seven,
648 external views identical to the F14_18 set except 12 on the centreline front-above. JKP601 v030 (_D only).

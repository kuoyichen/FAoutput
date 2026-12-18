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

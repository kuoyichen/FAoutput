# F-14 stabilator / swept-wing gap (F14_8, 2026-12-18)

At full flight sweep (72 deg, F14_7 final) the wing trailing edge (~33.5 deg from the centreline) and the stabilator
leading edge (~42.8 deg) left a triangular gap. Real F-14: a thin parallel gap.

`tools/shgen/f14_stab_gap.py IN OUT` moves three vertices of each stabilator C4 part (local slots 701 LE root +4 fwd,
705 LE tip, 704 tip) so the leading edge is parallel to the 72 deg trailing edge with about 1.2 units clearance.
Faces, normals, pivots, x86, wings and LOD2/3 unchanged; size unchanged (64,512). All 7 F-14 SHs:
F14, F14B, F14J, F14S, F14W, FIR, FBC (_8). test_sh_flow: 7/7 exact; sh_empty82_check OK.
Awaiting in-game test; SH/ originals not replaced.

## F14_9 (Kuoyi 2026-12-18: keep the stab shape, move the whole stab 4 units forward; F14.SH only)
`f14_stab_gap.py --shift 4 SH/F14.SH F14_9.SH`: both stab C4 positions fwd -48 -> -44 (vertices and faces untouched,
pivot moves with the stab). test_sh_flow exact, sh_empty82_check OK.

## F14_10 (Kuoyi: 3 units instead of 4)
`f14_stab_gap.py --shift 3` -> stab C4 fwd -45. test_sh_flow exact, empty82 OK.

## F14_11 (Kuoyi: 2 units)
`f14_stab_gap.py --shift 2` -> stab C4 fwd -46. test_sh_flow exact, empty82 OK.

## Final (Kuoyi 2026-12-18): +3 version chosen
SH/F14, F14B, F14J, F14S, F14W, FIR, FBC = `--shift 3` (variant copies *_10.SH here). Wrecks F14_A..D and shadow F14_S have no moving stabs, unchanged. No LIB/pack rebuilt yet (Kuoyi: not yet).

# F14_37: main wheels no longer covered by the ventral fins / intake bottoms (2026-12-23)

Kuoyi: with the gear down, the ventral fins cut through both main wheels on every F-14.
Cause: the main gear units (L 0x3366, R 0x33d6 in F14.SH) sit deep inside the body subtree of node 0x1043 (L intake-bottom
plane); that node draws the body (gear included) and then the L intake bottom + ventral fin group when the eye is below,
and node 0x1068 does the same for the R group, so the fins/bottoms were painted over the wheels.

`tools/shgen/f14_gear_order.py IN OUT` (bytecode only, standard F0 trampolines with relocations, no new x86 logic):
the gear units leave their old x-plane nodes (child -> 1E) and node 0x1043 becomes a trampoline to
NR (planeR: A = NL, B = gear R) -> NL (planeL: A = copy of node 0x1043, B = gear L).
planeR value = (x - 26) - 3 (up + 12): eye outboard on the gear's side or below -> gear after the body, else before.
Then `tools/shgen/sh_pack_tight.py` packs the sections without FileAlignment padding (FA's loader copies VirtualSize
from PointerToRawData and never reads SizeOfRawData), F14.SH 65,024 -> 64,832 B. NEW METHOD, needs the in-game test.

Checks: test_sh_flow 7/7 exact, empty82 OK; depth check 216 views (12 az x 6 el, gear down): main gear pixels covered by
body 9,559 -> 4,423 (fins/bottoms 0; the rest = strut top meeting the glove at up 3-5), all wrong pixels 75,358 -> 74,962.
Web viewer output unchanged. F14_37_before_after.png = FA's own renderer (emulated), left old, right new.

# F-14 wing sweep limits (2026-12-07)

Kuoyi: the old parked oversweep angle (75 deg) becomes the in-flight maximum sweep, parked = +5 deg (80 deg).
`tools/shgen/f14_sweep_limits.py` patches only the sweep sub added by f14_park_sweep.py / f14_shadow_sweep.py (12 bytes):
- flight heading `s/4 + s/64` (max 68 deg) -> `s * 10010 >> 15` (max 75 deg)
- parked target `55*182` -> `60*182` (80 deg)
Wing C4 pivots, faces and vertices are unchanged. Sources: SH/F14, F14B, F14J, F14S, F14W, FIR, FBC, F14_S (shadow).
F14_2 set (2026-12-07): both +2 deg more -> flight max 77 deg, parked 82 deg (tool defaults now 57/62; F14_1 = F14_MAX_DEG=55 F14_PARK_DEG=60).
F14_3 set (2026-12-07): flight max 74 deg, parked 77 deg (tool defaults now 54/57).
F14_4 set (2026-12-07): flight max 73 deg, parked 77 deg + wingtip vapor fix: CE header swing coefficient (was 48) = flight max sweep degrees beyond 20 (53), so the ribbon start follows the SH wingtip (checked: CE tip at 73 deg = mesh tip vertex). F14_1..3 still had coef 48.
F14_5 set (2026-12-07): flight max 74 deg, parked 76 deg, CE coefficient 54 (tip checked = mesh wingtip).
F14_6 set (2026-12-07): flight max 75 deg, parked 76 deg, CE coefficient 55 (tip checked = mesh wingtip).
F14_7 set (2026-12-07): flight max 72 deg, parked 76 deg, CE coefficient 52 (tip checked = mesh wingtip).
FINAL (Kuoyi 2026-12-07): F14_7 = flight max 72, parked 76, CE coef 52. Published to SH/ for all 7 F-14s + F14_S shadow + wrecks F14_A..D (wrecks carry the same sweep routine). Viewer: sh_editor_core reads the routine constants; f14_f18.html slider 20..72 + 76 parked detent.

# F-14 wing sweep limits (2026-12-07)

Kuoyi: the old parked oversweep angle (75 deg) becomes the in-flight maximum sweep, parked = +5 deg (80 deg).
`tools/shgen/f14_sweep_limits.py` patches only the sweep sub added by f14_park_sweep.py / f14_shadow_sweep.py (12 bytes):
- flight heading `s/4 + s/64` (max 68 deg) -> `s * 10010 >> 15` (max 75 deg)
- parked target `55*182` -> `60*182` (80 deg)
Wing C4 pivots, faces and vertices are unchanged. Sources: SH/F14, F14B, F14J, F14S, F14W, FIR, FBC, F14_S (shadow).
F14_2 set (2026-12-07): both +2 deg more -> flight max 77 deg, parked 82 deg (tool defaults now 57/62; F14_1 = F14_MAX_DEG=55 F14_PARK_DEG=60).
F14_3 set (2026-12-07): flight max 74 deg, parked 77 deg (tool defaults now 54/57).
Status: F14_3 awaiting in-game test (device C:\Temp\FAoutput\F14_wing).

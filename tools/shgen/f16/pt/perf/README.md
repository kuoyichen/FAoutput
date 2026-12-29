# F-16 family PT performance tune (F16PT_1, 2026-12-29)

`build.sh OUTDIR` rebuilds every F-16 PT from repo PT/ (and the pending spine/CFT PTs in ../spine_cft) using `specs.txt`:
columns = name, source PT, empty lb, internal fuel lb, MIL lbf, AB lbf, ceiling ft (`-` = keep).

- `f16_perf.cjs`: sets OBJ[35] empty, PLANE[82] fuel, PLANE[73]/[74] thrust, compresses every envelope block above
  36,000 ft so the 1G top = ceiling (shape and speeds kept), OBJ[48] AI max alt = ceiling.
- then `tools/shgen/env_land_feel.cjs` jet rule: 1G 0 ft min 287 fps (170 kt), PLANE[31] 84 (sink from 220 kt).
- Loadouts, hardpoints, names, G blocks (-4..9) unchanged. F16X (CCV) keeps its boosted thrust/agility. F31V (F-2A, PR #1337 loadout) added after the F-2 repaint.

Engines (Wikipedia): F100-PW-200 14,670/23,830; -220 14,590/23,770; -229 17,800/29,160; F110-GE-100 16,600/28,200; -129 17,155/29,500.
Ceilings: light A-airframes (A, Netz, ROCAF V, CCV) 55,000; C/D 53,000; CFT (Sufa, Blk 52+) and XL 50,000.

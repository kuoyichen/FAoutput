# 細面錯誤修正 (thin store faces): split without re-layout (2026-12-29)

Kuoyi 2026-12-30: this error is called 細面錯誤; every edited model gets 扭面錯誤修正 + 細面錯誤修正 automatically before delivery.

Kuoyi (after the F16CC MK-83 fuze crash, dumps 17244/18004 in FA's flat filler 0x4C6ECC): fix every other untextured
store face narrower than 0.6 units on the F-14, F-15, F-18, F-4, F22/ATF, F35A/B/C, S3VIK, F5EV, SU27F/SU35B, A4, A6 SHs;
"空間不夠想辦法找死空間". The F-16 family (F16/F16D/F16I/F16CC: PR #1313; F16XL/XLE/F8: PR #1321) was done separately.

```
sh tools/shgen/thinfix/batch.sh OUTDIR F15 F18E ...   # scan + fix + verify + rescan + fa_render diff per SH
```
- `thinscan.cjs SH...` (sh_flow): store faces = drawn with all 16 stations holding one of ~40 weapon names / tanks / the
  default loadout, but not with empty stations. Thin = untextured, 4+ corners, a corner < T (0.6) from its neighbours' line.
  Also records CODE bytes the x86 writes (such faces would be skipped; none were).
- `thinfix.py IN OUT scan.json [--fallmask M]`: per face, corners exactly on the line are dropped; a convex face then only
  loses its thin corners as (thin) triangles, the rest stays one polygon (cheaper than a fan); concave -> ear clip.
  New faces go in the face's own bytes as far as they fit, the rest in a block reached by `38 rel16` with a `38` back.
  Nothing moves (no rel16/x86/.reloc fix-ups, so the C4-behind-x86-gate trap of fa-ww2-twistfix cannot happen).
  Where the blocks go, cheapest first (level printed):
  0. before the CODE signature (file stays <= 65,024 B);
  1. dead factory `1E` filler runs that shreach marks dead (F-14 family: 400-1,230 B, a `38` skips them);
  2. the falling-tank state table (f18_stores fall_bytes): its x86 indexes it with `and edx, M` (aircraft index);
     halving M frees the upper half of the zero table, provably never touched (F15E/EX/I 0x7f->0x3f, F14J/S and
     F18E 0x3f->0x1f). Collisions between aircraft of that type whose indices are equal mod M+1 are guarded by the
     object pointer in the state (worst case one jettisoned tank does not play its fall animation).
- F18M (repo SH) had a real bug: mask 0x3f x 5 slots = 5,120 B of state, but only 2,048 zero bytes, live x86 at
  table+2048 -> an F18M with object index & 63 >= 26 would overwrite its own x86. `--fallmask 0x0f` (1,280 B) fixes it
  and the zero tail st+1280..st+2047 takes the blocks. falltab.py lists tables; no other repo SH overlaps.
- `verify.cjs OLD NEW scan.json`: 147 sh_flow states (3 eyes x every weapon name, no object, empty stations, plus 60
  random states: every _PL variable, stick roll/pitch, clock, mixed stores, player or AI). Every face must be identical
  except the thin ones, which must be replaced by consecutive pieces with the same colour/flags, corners from the
  original, and Newell vectors adding up to the original's (exact decomposition, also for non-planar faces).
- Result 2026-12-29: 43 SHs, all 0 differ, rescan 0 thin store faces, fa_render diff 0-3 px, empty-82 check OK.
- 2026-12-30 batch 2: A8, F100C, F101A, SHUTTLE (split, level 0); ZERO21/32/52 (full 65,024 B, no 1E runs or fall table):
  `--drop` = last resort: the thin corners are cut off (face -> triangle, the lost sliver is < 0.6 units wide; the MK-83 fuze
  quad and one MK-83 pentagon), rest of the part moves up to its 00 00, freed bytes after it. `verify.cjs --drop` checks it.

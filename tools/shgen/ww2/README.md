# tools/shgen/ww2 — shared WWII aircraft code

Kuoyi 2026-12-10: shared tools for every future WWII aircraft (rules: `skill/FA_WW2_aircraft.MD`).
Moved out of the Zero / Bf 109 builders. `a6m/a6m_build.py` + `a6m/zero_paint.py` import from here and rebuild
ZERO21_2, _3, _5, _7 byte-identically. `bf109/bf109.py` was switched and checked byte-identical too (BF109F4_19 default,
`BF_TAIL=slab`, `BF_TIP=slab`, crosses from `balkenkreuz`), but the Bf 109 thread is still editing that file (_20, _21),
so it keeps its own copies for now: switch it (replace its `fan_plate` / `fan_lens` / `slab` / `tip_slab` /
`drop_flat` / `triangulate_nonplanar` bodies with calls to `ww2_geom`, `cross` with `ww2_insignia.balkenkreuz`) when
that aircraft is final, and compare md5 before / after.

| File | What |
|---|---|
| `ww2_geom.py` | `fan_plate` (two-sided zero-thickness tail, rule 2), `fan_lens`, `slab` (even thickness), `tip_slab` (flat wing tip, rule 1), `drop_flat` (zero-area faces / back-tracking corners after hand edits), `triangulate_nonplanar` — on the shuttle/u2 `Mesh` |
| `ww2_meshfix.py` | `convex`, `tjfix`, `tjfix_tree` (T-junctions; concave results become triangle fans, F6F_9 crash rule), `open_edges`, `crackfill_tree` (thin slits between faces, ZERO21) — on painter-tree `bsp.Face` lists |
| `ww2_planar.py` | `Planar`: planar skin blocks (top / bottom / side / front / nose), `regions` (asserts PIC <= 1024 rows), `affine`, `kind_of`, `retexture`, `paint(px, R, colour)` texel by texel (rule 5, "貼圖重製") |
| `ww2_seams.py` | seam primitives: `on_line`, `on_seg`, `on_rect`, `on_circle`, `chord_line` |
| `ww2_insignia.py` | period markings as true shapes from position + size (rule 7): `hinomaru`, `balkenkreuz` early / late, `us_star` 1941 / 1942 / 1943r / 1943, `raf_roundel` A / A1 / B / C / C1, `raf_fin_flash`, `red_star`, `band` (yellow ID bands), `invasion_stripes` (D-Day). `python3 ww2_insignia.py out.png` draws the sheet (`insignia.png`) |
| `ww2_check.py` | one-command pre-delivery check (below) |
| `ww2_flow_dump.cjs` | runs the SH like FA.EXE (`tools/sh_flow.js`) in flight / player / parked states from 40 eyes, for `ww2_check.py` |

## Use in a new builder

```python
sys.path.append(os.path.join(HERE, '..', 'ww2'))
import ww2_geom as G, ww2_insignia as INS
from ww2_planar import Planar
G.fan_plate(M, outline3d, centre3d, (0, 0, 1))                  # tailplane, two-sided
PL = Planar(D=2.0, X=(-60, 60), F=(-56, 40), Z=(-18, 18), sc=dict(front=0.5, nose=0.25), nose_fwd=18)
def colour(kind, x, fw, z):
    c = skin()
    if kind in ('top', 'bottom'):
        m = INS.us_star(abs(x) - 40, fw - 5, 4.5, '1943')       # wing star (left/right by |x|)
        if m is not None: c = m
    return c
px = PL.paint(px, PL.regions(px.shape[0]), colour)
```

Markings return FA global palette indices (red 177/176, white 144, black 159, yellow 187, blue 141); pass
`C=dict(red=..., ...)` to use the aircraft's own ramp colours. Draw markings after seams.

## ww2_check.py

```
python3 tools/shgen/ww2/ww2_check.py X_N.SH _X_N.PIC X_N.PT [--orig PRE_STATIC.SH] [--png worst.png]
```

| Check | FAIL / WARN when |
|---|---|
| names | official name (without `_N`) not DOS 8.3 (FAIL); longer versioned test name (WARN) |
| sh size / sh tex | SH >= 65,536 bytes; official `_X.PIC` name not inside the SH |
| pic | more than 1024 rows (ZERO21_3 gear-down crash) |
| pt | PLANE[2]/[3] differ from the first / last envelope block (FAIL); landing feel off the rule (slow planes PLANE[31] = 0.3 Vs, jets 287 / 371 - min) or PT shape name not the official SH (WARN) |
| flow run | sh_flow can't run the shape, x86 block fails |
| slots | a face uses a vertex slot not loaded in that draw: with several aircraft of the type it draws long streaks (B17_21 FAILs, B17_22 passes) |
| concave / zero-area | concave polygons after rounding (FA filler crash, F6F_9) / zero-area faces |
| occlusion / holes | INFO: pixels per view where the painter order shows a face more than 1 unit behind the nearest one, and see-through pixels; compare with the previous version (`--png` shows the 4 worst views) |
| sh_flow | `tools/test_sh_flow.cjs`: web editors read the file like FA and save it byte-identical (WARN) |
| static | with `--orig`: `stable_part/verify.cjs`, every face of the static-at-rest build where the original draws it |

Needs node, numpy, scipy (holes), Pillow (`--png`).

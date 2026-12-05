# Bf 109F-4/Trop generator

`python3 bf109.py OUTDIR [NAME]` writes `NAME.SH` (default `BF109F4`), `_BF109F4.PIC` and `pic_preview.png` into OUTDIR.
`node bf109_pt.cjs PT/F51.PT OUT.PT` writes the PT (names, shape `bf109f4.SH`, parked pitch 12, cockpit eye).
`python3 bf109_overlay.py NEW.json OLD.json 3view.jpg OUT.png` draws the overlay check (red = new, blue = F51.SH)
from SHCore polygon dumps (`polys()` of `tools/sh_editor_core.js`, gear down).

- Container: `SH/F51.SH` (FA's "F-51D"; imports `_PLgearDown`, `_PLgearPos`, flaps, rudder). F51.SH is not changed
  (IL10 and YAK9 use it too); the whole shape is new and generated, like the U-2 (`../u2`) and the shuttle.
- Shape: measured on a Bf 109F-2 3-view; length 29.3 ft, span 32.5 ft, U = 3.06 SH units per foot (F-14 scale).
- Paint: planar projection texture (side R/L in two shades, top and bottom mirrored across the centre line),
  desert scheme: sand upper, light blue under, yellow nose / wing tips / rudder, white band, crosses, white "5".
- Cockpit (BF109F4_2, Kuoyi rule 2026-12-05): F51.SH's own transparent canopy glass, pilot, instrument panel and
  cockpit pictures, dumped by `node f51_cockpit_dump.cjs SH/F51.SH f51_cockpit.json`, mapped onto the hood and drawn
  as one object in the painter tree; the F51 PIC rows they use are copied under our texture.
- Gear: main legs hinge at the wing root and fold outward (C4 roll = `_PLgearPos` >> 2, left negated), spinning
  hubs (F-14 method), retractable tail wheel; 3-frame propeller blur disc (op 40).
- Needs numpy, Pillow, keystone-engine, capstone and the modules in `tools/shgen`, `tools/shgen/glb2sh`,
  `tools/shgen/shuttle`, `tools/shgen/u2`.

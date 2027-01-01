# Airwolf (AIRWOLF.SH / _AIRWOLF.PIC), FAshion release #51

Build scripts as used for AW-13..AW-23 (paths point at the /tmp/aw work folder of the build session).

- `aw14.py AWNN` : from Kuoyi's hand-edited AW12.SH + AW-09 PIC: planar skin (`skin.py`, from his own 3-view),
  colour overrides, rotor disc grid split, cockpit floor drop, gear hubs (`gear.py`, spinning F/A-18 hubs),
  far-main-wheel painter fix (`occl.py`), afterburner flames (`flame.py`), re-emit via `reasm.py`/`rt.py`.
- `abr.py` : runs tools/fa_render with the aircraft's afterburner flag set (obj+0x16F |= 0x20).
- `env.py`, `fields.cjs`, `sim.cjs` : first PT draft (Kuoyi later supplied his own AIRWOLF.PT).
- Film: tools/awfilm (`node render.cjs airwolf OUT 30 1920 1080 - EGY`, terrain x4) + ffmpeg with Kuoyi's MP3.

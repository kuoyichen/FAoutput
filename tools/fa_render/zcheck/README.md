# zcheck: is FA's painter order right? (z-buffer truth vs fa_render)

FA has no depth buffer. These scripts compare what FA.EXE draws (tools/fa_render, emulated) with a z-buffer
render of the same faces (from tools/sh_flow.js, the SH run like FA) to find faces painted in the wrong order.

- `chk.py SH az:el,... [out.png]` - per view: store pixels painted over skin that should hide them (magenta,
  "through") and store pixels hidden that should show (cyan, "missing"). Loadout = F14.PT default (edit ST).
- `who2.py SH az:el,... [x]` - which store slot (BRL/BFR AIM-7s, TL/TR tanks, GL/GR AIM-54, SL/SR AIM-9, pyGL/pyGR
  glove pylons; F14 stub addresses) causes the "through" pixels, and (x) under which body faces.
- `regress.py OLD.SH NEW.SH` - 254 renders (around/above/below/cockpit, with/without stores): which views changed.
- `vis.py OLD.SH NEW.SH out.png az:el,...` - old | new | changed pixels, cropped.
Pitfalls: reload the SH before each render (store x86 keeps per-aircraft state in SH bytes, e.g. dropped tanks);
sh_flow needs GAS class 8 + name at +1 (faces.cjs passes it via opts.mem); erode masks 2 px (projection differs ~1 px).
Used for F14_26 (glove pylon order, tools/shgen/f14_pylon_order.py).

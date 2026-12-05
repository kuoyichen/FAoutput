# F6F-3 Hellcat F6F_4 generator

Builds F6F_4.SH from Kuoyi's hand-edited F6F_3.SH (main LOD rebuilt, other LODs kept):

1. 3-blade prop (black, yellow tips) that stops when unpowered (rotor_stop logic: thrust obj+0x1EE, spin up 8 s / down 15 s), stock blur frames when fast.
2. Parked nose-up: PT PLANE[65] (ground pitch) = 10, tail wheel on the ground.
3. 3D main wheels + tail wheel with turning textured hubs (u2_core wheel C4s), shared gear part.
4. Stores from F6F.PT hardpoints: centre drop tank (hp2), 500/1000 lb bombs or rockets on wing racks (hp3/4), kind picked from the station's weapon name.
5. Sto-Wing fold: whole outer wing (with aileron) rotates heading 82 deg + pitch -75 deg about the hinge (x 25) when gear down, stopped, on ground, throttle < 20 %; 4 s fold / 3 s unfold. Wing stores hidden while folded.
6. Moving ailerons (+-20 deg) and elevators (L/R halves, 25 up / 15 down): player stick or AI bank-rate / G.

Usage: `python3 f6f_build.py F6F_3.SH _F6F.PIC OUTDIR F6F_4` (needs keystone, unicorn for emu.py).
Painter tree: MyOrder (DeepOrder with a real-progress split test, balance weight F6F_BAL=3) + an occlusion graph
without unbreakable object cycles. `zcmp.py` compares the emulated painter order with a z-buffer render.
The emulator (emu.py) runs the SH bytecode and its x86 (Unicorn) for a given state; view.py draws it.

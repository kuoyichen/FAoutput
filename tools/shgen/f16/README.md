# F-16 (F16.SH) upgrade

Base = stock F16.SH (= factory FA_2; F16E/F16F/MTF2 share the same geometry). Reference = Kuoyi's F-16A/F-16B 3-view
(General Dynamics brochure page), 3.26 px per SH unit (10 units/m), side nose tip x 154 / up 0 at y 594.5, top nose x 158 centre y 293.5.

`sh build.sh IN.SH OUT.SH` (F16_1, 2026-12-27): `morph.py` moves vertices of every LOD (paint/UVs untouched):
- fin 39.1 -> 33.6 high above root 9.5, LE/TE re-fitted per height (rudder poses ride along)
- stabilator TE 146.9 -> 140.5 (LE kept), tip x 29.1 -> 27.6
- wing + strake: LE 3-5 units aft (per |x| table), TE 108.9 -> 107.1, span x0.975 outside x 12; flaperon poses (buf 8-11) and tip rails always follow
- aft body compressed so the nozzle end s 146.9 -> 142.5; flame (buf 17/20) +4.4 fwd with it; aft belly raised up to 2
- spine/canopy hump up to 1.5 lower, nose tip 0.9 higher, chin up to 2 higher, nose plan up to 20% narrower (s 15-36)
- intake lip + lower forward fuselage 3.4 forward; ventral fins 1/3 shallower
- gear C4s under the drawing's wheels: nose group +7 (0x47fb/0x484b/0x4899), mains +4 (0x427f/0x46a9/0x475e/0x47ab); LOD1 gear nose +6.5, mains +10
- then `renorm_all.cjs` (F-15 tool) and `f18_gear.shrink_reloc` (stock .reloc 3,584 B holds 110 entries -> 512 B): 37,376 -> 34,304 B.
Silhouette IoU vs the drawing (LOD0): side 0.76 -> 0.84, top 0.83 -> 0.93. Gear legs still reach ~3 units below the drawing's ground line (not changed).

# F14_41: F-18 style radome on all 7 F-14s (2026-12-27, test set)

Kuoyi tested F14_40 (F14.SH) "非常滿意" -> apply to every F-14, careful with painted noses.
`tools/shgen/f14_radome_rings.py IN.SH OUT.SH [--pic IN.PIC --pic-out OUT.PIC]`: 94 radome faces -> 53 long triangles
(base loop fwd 95, rings of old vertices fwd 104-105 / 113-115, tip). Single-colour noses (F14 152, FIR 91, FBC 159)
keep their colour, lit Gouraud. Painted noses (F14B red band, F14J/S black nose, F14W red band): each new triangle is
sampled against the old radome; grey -> Gouraud face, all black -> flat black, mixed -> textured with its own planar map
baked from the old paint into free / freed PIC texels (D 4 texels/unit, F14B 3.5 for room). Black-only paint is drawn
unlit (F14W black-nose rule: flat col 160 &~0x22|1, textured &~0x20) because lit 159 reads grey on the big top panels.
Livery block bodies follow their 38-jump chains (nose paint packed into dead runs) and are rewritten in the same spans.
test_sh_flow 7/7 exact, empty82 OK, fa_render sheets: only the nose changes. File sizes unchanged.

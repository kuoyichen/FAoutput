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

# F14_42: fixes from the F14_41 test flight (2026-12-27)

Kuoyi: "FIR 雷達罩左側有一塊灰色，F14B 機頭尖端有一點點紅色，J 和 S 機頭黑色部分會有裂紋".
- FIR/FBC grey patch = the stock grey gun-vent decal (2 textured faces over the left radome side, there since 1997).
  `--drop-decals` leaves it out for the coloured noses (F14 keeps it: it is grey on grey).
- F14B red at the tip: rays that missed the old surface took the nearest face's paint (extrapolated UV, red texels).
  Now a miss = plain colour, and a textured triangle with under 12 % paint becomes a plain face (5 specks on F14B).
- F14J/S cracks: FA's texture mapper leaves each face's 1-pixel edge to the Gouraud underlay, which takes the grey
  F6 vertex colour -> light lines all over the black paint. The black/grey triangles are now CUT along the paint edge
  (cut points = 9 new vertices in unused slots of the radome 82 load; on the base loop the cut snaps to a loop vertex)
  into flat unlit black faces + grey Gouraud faces. No textured faces left on J/S, so _F14J/_F14S.PIC are unchanged.
- Margin texels of the remaining textured faces (B/W) repeat the triangle edge (2 texels); D drops 4 -> 3.5 -> 3 -> 2.5
  automatically when the PIC has no room (F14W 3.5, F14B 3).
test_sh_flow 7/7 exact, empty82 OK, sizes unchanged. Known: the F14B red band still shows faint edge lines (multi-colour
paint, can't be cut the same way); it looked the same in the old radome.

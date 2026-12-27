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

# F14_43: F14J/S black edge + spine triangle (2026-12-27)

Kuoyi (F14_42 test): black method OK, but the nose-side black edge was not one straight line and differed left/right
(lost the old tuned edge); the black spine triangle behind the cockpit should be unlit too (cracks).
- Radome (f14_radome_rings.py): the paint edge is now ONE straight side-view line up = L(fwd), least-squares fit of
  where the old black ends on both sides (old edge is straight: rms 0.29), forced through the tip vertex (old black ran
  to the tip). Cut points = exact crossings snapped to whole-unit vertices (score 10|L-up| + 8 x off-edge). The
  stitched mesh is made left/right symmetric (right half mirrored; the angle stitch broke ties one way) and left cuts are
  the right cuts mirrored.
- Spine (NEW tools/shgen/f14_spine_cut.py, run after the radome tool): the 6 lit textured spine faces (fwd 10-53) are
  cut along |x| = 0.145 (fwd - 10) (fit of the texture edge, through the apex vertex) into flat unlit black (0x651 col
  160) + grey Gouraud (0x673 col 152); cuts on the border of the 6 faces snap to a corner (no gap to the neighbours).
  New faces live in the dead 1E room after the radome block (each old face slot = `38 -> cont` + 1E; cont = 82 loads of
  the cut vertices into free slots 880+, F6 shades, faces, `38 back`). 4 new vertices, 14 faces, sizes unchanged.
  tools/shgen/sh_face_list.cjs = SHCore face list (offset, flags, colour, UV, vertices) as JSON lines.
test_sh_flow + empty82 OK. Other 5 F-14s = F14_42.

# F14_44: F14J/S spine shoulders + cockpit side band (2026-12-27)

Kuoyi (F14_43 test): nose black OK. Under the cockpit black there is a grey line with more black below it: remove that
black (both sides). Spine black good but one piece was still grey.
- Spine: the 6 triangle faces and the shoulder faces next to them all use the F14J v10 1-D canvas (texel rows 0-1,
  u 100-127, black from u 118). f14_spine_cut.py now cuts every canvas face that has black, at u = 118 of each face's
  u ramp (exact old paint), so the black runs on past the triangle corner to the canopy (10 faces -> 26, 10 new verts).
  Leading records go into the old face slot before the jump; the rest into dead 1E runs.
- Cockpit side band: black texels of the side faces under the sill (fwd 55-97, |x| >= 6) above up 2.5 -> 255
  (transparent, face grey shows); 450 texels each in _F14J/_F14S.PIC, not shared with other faces. F14S bolt outline
  (up <= 1) kept.
test_sh_flow + empty82 OK, sizes unchanged.

# F14_45: Kuoyi's hand edit of F14J_44 (2026-12-27), applied to F14J and F14S

Kuoyi moved a few cut vertices to smooth the black edges (F14J_kuoyi44.SH = his file): radome (+-6,102,2) ->
(+-5,102,3); spine right side (3,30,9)/(3,31,9) -> up 8, (6,47,8) -> (5,47,8). tools/shgen/f14_jedit44.py moves the
same vertices, sets his F6 normals, and the 17 changed faces take his normals/plane points (by vertex-index tuple).
F14J_45 = his file (except one second F6 record of vertex 889 now also has his value); F14S_45 = the same edit.
Checks: test_sh_flow / empty82 OK; spine faces all outward; the 2 radome black triangles (+-6,95,4),(+-5,105,2),
(+-5,102,3) now face inward (culled) - harmless: the black face above (fixed draw order, drawn after the grey ones)
covers the sliver, which is what makes his straight edge. Re-triangulating them instead brought back a kink (tried).
NOTE: F14S_43/_44 had been built from an older radome pass; F14S_45 is rebuilt from the current radome tool (= J).
_F14J/_F14S.PIC unchanged from _44.

# F14_46: black line on the grey radome seen from the other side (2026-12-28)

Kuoyi (F14_45 in game): from one side, some angles show a thin black bar on the grey radome. It is the far-side
folded black triangle of F14_45 (inward-facing, so FA draws it from the opposite side through the nose).
tools/shgen/f14_fold_cull.py gives both folded triangles the stored normal + plane point of the black face they
fold under -> culled from the far side; on the near side they draw black only inside that black face. Geometry,
vertices and the straight edge unchanged. F14J_46 / F14S_46 = _45 + this; PICs unchanged (_44).

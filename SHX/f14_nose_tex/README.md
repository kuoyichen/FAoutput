# F14_38: radome as plain grey texture (2026-12-27, test, F14.SH only)

Kuoyi: the radome was single-colour Gouraud (colour 152), so in sunlight it shone differently from the textured
forward fuselage. `tools/shgen/f14_nose_tex.py SH/F14.SH F14_38.SH` turns the 103 untextured faces of the radome block
and the small chin block into textured faces (flags 0x774/0x374 style, u8 UVs) on the existing 8x8 colour-152 patch
(u151 v118) of _F14.PIC; no PIC change. Their Gouraud flag and the 68 F6 shade records used only by them are dropped;
the 245 bytes that do not fit in place go before the signature through an F0 trampoline. 65,088 B (tight packed).
test_sh_flow exact, empty82 OK, fa_render sheet: only the nose changes. F14_38_before_after.png: left old, right new.

# F14_39: radome single colour, unlit (Kuoyi: F14_38 facets too visible -> "改為單色，但不反光")
`f14_nose_tex.py SH/F14.SH F14_39.SH --unlit 152`: the same 103 faces keep colour 152, flags &~0x22 | 0x01 (lighting off,
F14W black-nose rule); only flag bytes change, 64,832 B like SH/F14.SH. In fa_render the radome becomes one even grey.

# F14_40: radome rebuilt the F-18 way (Kuoyi: F14_39 no; "改 F18 的方式，維持原有外型，單色 有受光旗標")
`tools/shgen/f14_radome_rings.py SH/F14.SH F14_40.SH`: the 94 radome faces become 53 long triangles between the base
loop (fwd 95, 13 verts, unchanged), two rings of old vertices (fwd 104-105: 12, 113-115: 8) and the tip (0,124,-3);
colour 152, flags 0x673 (lit, Gouraud), the old F6 vertex normals kept. Chin block unchanged. In place, 64,832 B.

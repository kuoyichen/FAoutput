# F-15E Strike Eagle (f15e.SH) from Kuoyi's F-15

Kuoyi 2026-12-24: the stock F15E.SH is the same factory mesh as F15.SH (483 vs 563 LOD0 verts) but with a too-tall fin,
a wrong tail and the short nose, so the F-15E is built from his F-15 pipeline (`tools/shgen/f15`, source
`f15/src/F15_kuoyi.SH` = his hand-tuned F15.SH before F15_1) and takes only the E's cockpit and paint.

`sh build.sh OUT.SH OUT.PIC OUT.PT` (F15E_1):
1. `f15/build.sh` without PIC = the F-15 shape fixes (crack, gear position, wing root, renormal).
2. `f15e_look.py`: body colour 151/149 -> 157 in the faces AND in the F6 vertex records (Gouraud faces take their colour
   from F6: `F6, u16 vertex, colour, 3 x i8 normal`), panel-line texels 156 -> 160 inside body UV polygons;
   two-seat cockpit in place (UVs only): rear avionics-bay floor -> the cockpit-tub texture, bay profile billboards ->
   the pilot picture (u8 UVs: rows squeezed to <= 255), bay roof -> an empty 0xFF spot (clear canopy).
3. `sh_hdr_shrink.py` (+1 KB of CODE room).
4. `f15e_stores.py` (on f15_stores / f18_stores): stations of the stock F15E/F15E2.PT (hp4 centre, hp5 CFT x4,
   hp6 wing, hp7 AIM-9 rail, hp8 AIM-120 rail); CFTs drawn as fixed parts placed first; low-poly tank, GBU-12, AGM-65,
   GBU-39 x4 rack; GBU-31/32, GBU-28, MK-8x, CBU -> the F15_10 MK-84; AIM-7/54 -> AIM-120 shape.
   The name table is widened to 6 letters (GBU-39 vs GBU-31).
5. AB flame, 3D gear, moving surfaces (f15 tools), texture name `_f15e.PIC`.
6. `f15e_pt.py`: F15E.PT = stock F15E2.PT with these station positions and the F-15 gun position.

## F15E_9 (2026-12-24): Kuoyi's hand-blended conformal tanks

`src/F15E_kuoyi_cft.SH` = his F15E.SH (F15E_8 with the CFT front/rear tapered onto the intake wall). `node cft_blend_fix.cjs
src/F15E_kuoyi_cft.SH OUT.SH` = F15E_9 (md5 a86a846a): front tip quads untwisted (plane error 1.0 -> 0.5), rear ring flush on
the wall without duplicate points, the 4 caps (front ones now inside the wall plane, rear 1-unit slivers) skipped.
Kuoyi OK 2026-12-25 -> repo SH/F15E.SH = F15E_9 (later F15E_14). cft_blend_fix.cjs also runs on F15E_8 / F15I_6 (applies his 24 moves first): F15I_7 SH 00844003.

## F15E_13 (2026-12-25): CFT nose point

Kuoyi re-tuned the CFT front ring by hand (fwd 47, blended into the body) and asked for a nose point (x 16, fwd 54, up 2) with the
ring's outer points fanned to it. `cft()` in f15e_stores.py now holds all his ring positions (front, mid, F15E_9 rear) + TIP
(5 triangles per side, no flat front cap, no rear cap; inner walls kept: without them the body shows holes from below).
File limit: the SH must stay < 64 KB (CODE raw <= 64000), so the wing pylon tops (inside the wing) and the side rails' ends
(against the pylon) are dropped to pay for it. `sh build.sh` = F15E_13 (SH 1cdc2a27). Repo SH/F15E.SH = F15E_9 until he OKs.
F15E_14 (Kuoyi's hand edit of F15E_13: front ring pt 3 (21,-5)->(20,2), fwd-22 ring pt 3 (23,-4)->(22,0), TIP fwd 54->58):
checked clean (quads <= 0.49 off plane, all convex, no new holes, no empty 82); his file md5 21d82e19 delivered as is.
cft() updated to his values; `sh build.sh` gives the same vertices (b353e18e, 7 plane bytes rounded differently).
Kuoyi 2026-12-25 "滿意": repo SH/F15E.SH = F15E_14 (21d82e19), next JKP build. F15I_9 = `sh build_f15i.sh` with the same cft()
(SH d72841d4, PIC/PT = repo), awaiting his test.
F15I_10 (Kuoyi: odd colours beside the CFT front): Gouraud faces that core.parseModel never reaches (0x3356 on the intake side,
0x1f11, 0x32ba + LOD faces) kept flag 0x02 and blended camo colour INDEXES -> pink/blue streak. `f15i_flatfix.cjs` (now in
build_f15i.sh) clears 0x02 on them. F15I_10 SH a5e015de. Same risk on any camo F-15 (F15C camo, F15G).
F15I_11: Kuoyi repainted 1009 camo texels in _F15I.PIC himself -> src/_F15I_kuoyi.PIC (md5 1debafd1) = repo PIC/_F15I.PIC;
build_f15i.sh outputs it as the PIC (f15i_look's PIC is only an intermediate now). SH = F15I_10.
F15I_12: Kuoyi: the intake side plate in front of the CFT showed a few camo texels -> `f15i_greyside.cjs` (in build_f15i.sh)
points all UVs of faces 0x3335/0x390d (R) and 0x3299/0x1611 (L) at one 0xFF texel = plain face colour 151. Plus his 2nd
round of camo touch-ups: src/_F15I_kuoyi.PIC = PIC/_F15I.PIC md5 0c0548af. SH e83ca0bd.
F15I_13: Kuoyi's 3rd round of camo touch-ups, src/_F15I_kuoyi.PIC = PIC/_F15I.PIC md5 703b86a6. SH = F15I_12.
DONE 2026-12-25: Kuoyi OK'd F15I_13 -> repo SH/F15I.SH (e83ca0bd) + PIC/_F15I.PIC (703b86a6). Next JKP build.
- F-15EX Eagle II (F15EX_1): `sh build_f15ex.sh F15EX.SH _F15X.PIC F15EX.PT` (F-15E shape + F15E_14 CFT hand bytes f15e_hand14.py, F-15C patch pattern f15c_camo2.py in steel blue 143, nose 141, texture _f15x.PIC; f15ex_pt.py: M61, GBU-31 x3, GBU-39 SDB x16 on the CFTs, AIM-9X, AIM-120D, no tanks)
F15EX_2 (2026-12-25): body grey 146 (lighter than the F-15E 157), set by F15EX_BODY (default 157 in f15e_look.py, build_f15ex.sh defaults to 146).
F15EX_3: body 151, nose cone 157 (Kuoyi pick). Defaults in build_f15ex.sh.

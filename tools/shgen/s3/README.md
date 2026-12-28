# S-3 Viking (S3VIK.SH) from the E-2C

Kuoyi 2026-12-27: the game's S3.PT used an E-2 shape without the dome. This builds a real S-3B from the stock
E-2C with the same pipeline as our E2C (10 units / m, overlay morph on his S-3 3-view), so S3.PT (shape s3vik.SH)
gets a proper S-3.

`bash build.sh` (work dir /tmp/e2c -> $W) makes `fs.SH` = S3VIK_n.SH, md5 5c892e13 for S3VIK_1.

| step | script | what |
|---|---|---|
| scale | sh_scale2.py + shift 8 | stock E2C x2, 10 units / m |
| morph | morph.py, apply.cjs | fuselage stations (nose 76, tail cone -72), swept wing span +-105 (LE 24..1.5, TE -11..-14.6), tailplane +-40.5 swept, inner E-2 fin -> one swept S-3 fin at x 0 (top 43), nacelles -> TF34 pods r 6.5 at x +-32, z -9.5 with a 3-unit pylon; LOD1/LOD2 gear moved to the fuselage sides |
| final | final_s3.py | header, F2 bbox, CE tips, 6C eye values, gear C4 (mains x +-21 fwd -8, nose fwd 56), BSP planes refit |
| skip | skip.py | 38-jumps over rotodome + strut faces, outer fins (all LODs), left inner fin, prop discs |
| LOD1 fin | lod1fin.py | LOD1 fin faces get their own 5 vertices (slots 240..244) |
| gear | e2c_gear.py | E2C_5 3D gear + rolling wheels |
| fold | s3_fold.py + stable_part/fold_static.py | outer panels (hinge +-46) roll UP and over the fuselage: right 160 deg, left 170 deg (right lies above the left where they cross, no intersection); parked rules like E2C; both poses static (FS_LEFT = asymmetric left angles) |

Texture: stock _e2c.PIC (generic grey panels). Shadow in S3.PT: stock e2c_s.SH. PT unchanged (passes pt_envfix / pt_gun_check).
Previews: overlay.py-style `ovl.py mf.json out.png` (needs the 3-view at /tmp/s3/ref3v.png).

## v2 (S3VIK_2, Kuoyi 2026-12-27)
- `kedit.py` + `kedit.json`: Kuoyi's hand edits of S3VIK_1 (shorter nose, lower/narrower canopy edges, tail cone -7, stab +4,
  fin +7, wingtip chord) applied to the morph map; far LODs follow by inverse-distance displacement.
- `s3_engine.py`: pods replaced by the A310 (P-8A shape, no 737 SH in the repo) nacelle + pylon, A-10 4-frame fan (op 40) in each
  intake with a lip; main LOD placed by sh_order.place on the pre-fold file, applied after s3_fold (32 KB branch reach).
- `s3_pic.py`: `_S3V.PIC` = `_E2C.PIC` + 38-row band on top with the borrowed pictures; SH texture name `_s3v.PIC` (upper-case extension: with `.pic` FA loads the file but never preloads/relocates it -> crash at 0x4caf0d, S3VIK_2..4).
- `e2c_gear.py`: main legs now F-18 style (f18_gear): C4 at the fuselage lower side (x +-9, up -12), strut slanting out, wheel at x +-22.

## v6 (Kuoyi 2026-12-28: gear 1/3 shorter, pylon 1 unit thick, engines 2/3, fix see-through faces)
- `e2c_gear.py`: main legs MB/MW/MZ2 7/10/-8, nose NZ -5; `morph.GROUND` -24 -> F2 up min (rest height) in `final_s3.py`.
- `s3_engine.py`: nacelle scaled 2/3 about the cowl top/rear (S()), pylon = 1-unit box (x 32..33) with the A310 outline;
  engines now sit at the root behind tilted planes (S3_ENG_K 0.6; the old sh_order placement drew the far engine over the cockpit).
- `s3_fold.py`: stub caps drawn just before their panel; order planes upright while spread (x86 writes the lean only when folding);
  `cap_skip.py` drops the panel root caps from the spread static part.
- `tailfin.py`: fin halves (FA culls by header normal) ordered next to their own tailplane (45 deg planes through the fin root).
- Check: painter-vs-depth over 32 views (a6 pen.py with header-normal culling): 13.7k wrong px vs 30.2k for S3VIK_5.

## v7 (S3VIK_7, md5 3a0cac10) — Kuoyi 2026-12-28 "前輪起落架增長一倍；尾翼與主翼穿透機身；主翼很多透空；我改了一點機頭"
- kedit2.json: his S3VIK_edited nose/canopy points (applied after kedit.json).
- Nose gear twice as long (e2c_gear NZ -10); morph GROUND -27 = nose wheel bottom, so the mains sit 3 units up at rest.
- final_s3: BSP refit keeps each refit plane's stock sign (the root 0x1030 had flipped: wing/engines painted over the nose from ahead).
- tailfin.py (S3_FIN=H default): whole fin ordered against the whole body by one plane through the fin root
  (fwd -28 up 8 .. fwd -65 up 6); fin root point moved onto the spine (0,-40,6), spine bump (0,-51,8) -> up 6.
  Each tailplane ordered by its own plane (node 0x133e in place; left via a new node in the dead fin sub, 0x2510 copied).
- crackfill.py (new, last step -> fc.SH): fills open-edge triangles (wing root, aft fuselage, tailplane root) + EXTRA slivers
  at the inner-wing LE root; fillers drawn after an owning face via the dead old-pod runs 0x1c10 / 0x2763.
- pen check (tools/shgen/s3/pen): holes 21,051 -> 9,897 px; low-view wrong-order 14,315 -> 9,990; 32-view 8,355 -> 5,794.

## v8 (S3VIK_8, md5 d2839584, 56,320 B) — Kuoyi 2026-12-28 "前輪伸長三個單位，做外部掛架，要有派龍，要掛炸彈、魚叉飛彈、魚雷，還要有彈艙可開"
- Nose leg NZ -13 and mains MZ2 -14 (all wheels at up -30 = GROUND).
- s3_stores.py: f18_stores machinery (A-4 shapes), part slots 770+ (S.BASE AND f18g_growler.BASE: the model uses 0..761).
  Wing pair x +-42 (pylon 1 thick under the inner wing), kinds Harpoon (HARPN.SH, X fins) / Mk-82 / Mk-46 torpedo
  (new lathe, short name "Mk-46") / tank; placed beside each engine (node x = +-37 in N1 / N2's engine branch).
  Bay slots L3 / R4 built but not placed (s3_stores.json -> s3_bay.py).
- s3_bay.py: B-17 method, split bay fwd 10..36 (belly panels 0x1927 / 0x23b0), static closed / open poses on _PLbayOpen,
  doors hang from x +-6, bay store drawn in the open cavity.  Doors wrap the body call (s3_body.json).
- s3_pt.py: S3.PT from PT/S3.PT: weapons-bay object flag, hp3/hp4 bay Mk-46, hp5 wing pair AGM-84D x2, stock hp6 removed.

## v9 (S3VIK_9, md5 25b43493, 59,392 B) — moving surfaces
- s3_ctl.py: a7_ctl hook method (no C4, static at neutral), faces found by geometry: elevators = tailplane plate faces
  clipped along (0,-57)..(+-39,-66) (pitch only, 25 up / 15 down), rudder = fin faces clipped along (fwd -53 up 6)..(-72, 43)
  (20 deg), ailerons = spread outer-panel TE strips (20 deg).  Checked: elevators move with AI G in fa_render; neutral = v8.

## v10 (S3VIK_10, md5 0fe07761, 59,392 B)
- Kuoyi: all gear 2 units shorter -> e2c_gear MZ2 -12, NZ -11, morph GROUND -28.
- Harpoon fins vanished: FA's HARPN.SH fin faces come as same-winding pairs (one-sided) -> s3_stores.harpoon() turns the
  second face of each pair over, so every X fin is two-sided.

## v11 (S3VIK_11, md5 fccbe289, 59,392 B)
- Kuoyi edited S3.PT (copy S3_kuoyi.PT, now used by build.sh): hp3 = bay MK46 x2 (one station), hp4 = wing AGM84A pair.
  The SH drew the Harpoons on station 5 -> nothing showed.  Slots now R4/L4 (wing, station 4) and R3/L3 (bay, station 3,
  rank 2/1); pylon units py?4; s3_bay STORE R3/L3.  The station numbers in the SH must follow the PT's hardpoint order.

## v12 (S3VIK_12, md5 98aaf497, 58,880 B)
- Kuoyi: bay torpedoes not drawn, only the opening bay.  s3_bay DRAW_STORES = False, s3_stores BAY_STORES = False
  (bay slots R3/L3 dropped; TORP kind kept for the kind numbering).

## v13 (S3VIK_13, md5 b45c6065)
- Kuoyi: all gear 2 shorter again -> MZ2 -10, NZ -9, GROUND -26.

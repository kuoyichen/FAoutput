# 惡劣海象：航艦甲板隨風速晃動（Kuoyi 2026-12-23，試驗版，不改 FA.EXE）
- FA 碰撞 0x42CC41：船物件的俯仰 obj+0x1F 或滾轉 obj+0x21 不為 0、且 typedef+9 & 0x300（航艦 $c8331 有）時，
  降落箱用完整的航向/俯仰/滾轉矩陣轉換 → 甲板碰撞面會跟著傾斜；停在甲板上的飛機斜度取自船的姿態（skill/FA_ski_jump.MD）。
- 做法：WASP 容器 SH 開頭的 `42 "wasp.asm"` 註解換成 `F0 00 E9 rel32`，每次畫船跑 `ship_sea.c`，
  依任務風速（`wind 方向 風速`，FA 存在 0x580E30，沒寫時隨機 7..28）寫入船物件的俯仰 / 滾轉（兩個正弦波相加，物件編號錯開相位）。
- 風速 ≤ W0（10）不晃，到 W1（45）最大：俯仰 ±3°、滾轉 ±5°。原廠 517 個任務：最常見 20 / 7 / 27 / 13 / 10，最大 47。
- 用法：`python3 sea_build.py SH/CVN68.SH out/CVN68_W1.SH [W0= W1= PMAX= RMAX= T1..T4= FORCE=1]`
- 檢查：`python3 -I sea_emu.py out/CVN68_W1.SH`（Unicorn：角度 vs 風速、回到下一個位元組碼），
  `tools/fa_render/fa_render.py out.SH x.png --diff SH/CVN68.SH`（FA 自己的直譯器跑過 F0，畫面 0 px 差異）。
- v1 教訓（CVN68_X1 實機當掉）：FA 載入 SH 時把指向跳板的重定位改成 0x4D4240，再把簽章之後（含跳板）清 0 → 跳板位址一定要用 push imm32 + 重定位，不能位置無關算；sea_emu.py 已模擬這一步。
- 未確認（要實機）：_CARRIERProc 是否每幀把船的俯仰/滾轉歸零；船是否照物件姿態畫；停機/攔截索/彈射是否正常。
  升降（heave）還沒做。CVN68.SH 只剩約 0 位元組的 CODE 原始空間（65024 B）。

## v3（2026-12-23，Kuoyi 測 X2：船晃得很好、可彈射，但甲板飛機一格一格跳、小人浮空）
- 錄影 flight_20261223_183522：航艦姿態每幀保留（FA 沒歸零）；停機 AI 飛機 y 每 ~1 秒才變一次 = obj+0x27 地面快取到期（時鐘 1/256 s，每次 +256）；
  附掛物件（艦島 CVN-68 Tower、Cat Officer、Mule A/B、Meatball，obj+1 有 0x400）y 固定 200 不跟著傾斜。
- `ship_deck.c`（MODE=deck，放在艦島 CVN68T.SH，因為 CVN68.SH 已滿 65,024 B）：找最近的 _CARRIERProc 物件；
  船身範圍內、離地 < 64 的飛機 obj+0x27 = 0（每幀重掃）；附掛物件第一次看到時記本地座標（只轉航向），之後 = 航艦 + FA 矩陣 0x4D5E58(完整姿態) × 本地，俯仰/滾轉跟航艦。
- 檢查：`python3 -I deck_emu.py CVN68T_3.SH`（FA.EXE 映射、FA 載入器模擬、4 幀不漂移）、fa_render --diff SH/CVN68T.SH 0 px。
- 還沒做：彈射路徑（FA 用平的彈射點，不貼著傾斜甲板）。

## v4: catapult stroke stays on the tilting deck (CVN68T_4)

Kuoyi's recording flight_20261223_200436 (three launches, F-8E / E-2D / A-6E):
on the cat (state 7/8) and during the stroke (state 9), every plane stays at deck + gear height
(y − obj+0x2F ≈ 18–28 ft), because the per-frame ground re-sweep (v3) keeps the surface fresh,
and its pitch follows the deck. The failure is when the bow goes DOWN during the stroke: the A-6E
was taken off the ground at t 57.7 s (pitch 0, y frozen at 220 ft), flew level while the deck
dropped below it, and was 64 ft above the deck at the bow.

ship_deck.c now remembers each plane's rest height (y − surface) while in state 7/8, and in
state 9, while the surface under it is still deck (YMIN..YMAX above the carrier), presses y back to
surface + rest whenever the plane is more than 1 ft above that. It never lifts a plane. The
recorded table is 8 × {obj, idx, rest} after the attachment slots. deck_emu.py checks it.

## v5: crew / mules / island no longer flick back to level (CVN68T_5)

v4 recording flight_20261223_205722: both launches (F/A-18E AI + player) now ride the deck down
with the bow (y 244 -> 150 ft). But the attachments (island, catguy, mules, meatball) alternate
frame by frame between the tilted spot and the level spot (y exactly 200). Cause: the GV move
(0x424BCC) zeroes the carrier copy's pitch/roll (0x50CE9F/0x50CEA1), then the rider table
0x58E870 (90 x 0x18: +0 obj idx, +6/+A/+E carrier-local i32) re-places riders with 0x411D40
(full attitude of the copy = heading only) -> level. Our draw-time writes only win on frames
where that move did not run. ship_deck.c now also rewrites the rider entry's local position to
the heading-frame coordinates of the tilted spot, so FA's own placement lands on it.
deck_emu.py checks that 0x411D40 with zero attitude reproduces the tilted mule spot.

## v6: the real reason the crew jumped (CVN68T_6)

Kuoyi's task-manager dump with v3 (read via tools in /mnt/project-files/rough-sea/dump/faext.py):
the attachments ARE in the rider table (so v5's rewrite was right but not enough), and each has
the ground cache obj+0x2F = 200 ft with expiry obj+0x27 = 0x7FFF00 (never refreshed). The ground
sweep 0x4ABAB0 returns the cached value (0x4ABAD9) while it is not expired, and their GV move puts
y = that surface + the parking offset (catguy +6) -> level 200 every time it runs. ship_deck.c now
records the offset h = y - obj+0x2F at first sight and writes obj+0x2F = tilted y - h every draw.

## v7: CAT= switch

`CAT=0` turns the v4 catapult press off (A/B test: Kuoyi crashes into the sea after about half of his own launches with v6). CVN68T_7 = CAT=1 (same as v6), CVN68T_7N = CAT=0.

## v8: lift at the bow (CVN68T_8)

Kuoyi: with 7N every own launch crashed. Both recordings (same wave phase, deterministic) die at lz 1645 right at the bow edge with y 216 while level deck + rest = 222 (bow only 8 ft down): some FA collision still uses the level carrier there. ship_deck.c now raises the minimum height from tilted deck + rest to level deck (LDECK 200) + rest over BOW0..BOW1 (1100..1550), states 9/17/18, never pushes down. CVN68T_8 = CAT=1, CVN68T_8N = CAT=0.

## v9: keep the plane on the deck to the end (CVN68T_9)

v8 lift made it worse (3 of 3 crashed): the lifted plane fell back onto the deck at 300 fps, and the touchdown check 0x477140 crashes when speed - PLANE[66] > 50. So the lift is off (LIFT=0) and the press now runs in states 9, 17 and 18. PRESS=ft presses that much below the deck (FA pushes it back up) so a sinking bow never leaves a gap: CVN68T_9P = PRESS=3.

Kuoyi: 9 still crashed, 9P launched every time -> PRESS=3 is now the default (CVN68T_10 = 9P, md5 f6ea229d).

## v10: wake lies flat on the sea (CVN68_W10 / X10)

Kuoyi: the wake (wake_curve.py, flat faces in the hull SH) tilted with the ship. The hull stub's `call wake_trail(vb, slots)`
now goes to `sea_wake`: r = wake_trail(vb, slots); wake_level(vb, ZW); return r. wake_level.c replaces every wake vertex v by
M^T·H·v (H heading only, M full attitude, FA 0x4D5E58), so FA's M draws H·v = level; heights reset to ZW (-3) each draw.
CVN68.SH has no room, so the code lives in the tail of the wake slot table: NSLOT 24 -> 8 (the only NSLOT use in wake_trail is
one `lea ecx,[edx+NSLOT*232]`, patched in place; at most 8 CVN68 per mission keep their own wake trail). `WAKE_LEVEL=0` gives the
v9 hull (md5 e32a695b = W2). Test: `python3 -I wake_emu.py W10.SH W10N.SH` (FA.EXE matrix; 800 vertices within 2.2 units of the
level wake, un-levelled would be 112 off; 12 ships drawn in turn do not overwrite the code). deck_emu.py takes PRESS from env (default 3).

## v11: only the height changes (CVN68_W11 / X11)

Kuoyi on v10: about one second of wide horizontal streaks across the sky looking back mid-stroke. v10 rotated x/fwd too, and
integer rounding turned thin wake faces backwards/twisted (151 of 21,600 faces in a turning + rolling emulator run; FA's flat
filler streaks on those). wake_level now keeps x/fwd exactly as wake_trail made them (its clockwise-convex guarantee holds) and only
sets the height u = (ZW·32768 − x·M1 − fwd·M7) / M4, so FA's M puts every vertex at world height ZW; horizontal error = 1 − cos
(0.4 % at 5°). wake_emu.py now checks all 78 vertices (it read the count wrong before), world height within 1 unit, x/fwd unchanged.

## v12: on the deck the wake tilts like v9 (CVN68_W12 / X12)

Kuoyi: v11 still showed the sky streaks mid-stroke looking back; v9 (wake tilting with the ship) never did. His recording
(flight_20261223_235907) has bow up 2.4°, roll 4.8°, eye ~240 F2 above the carrier origin, so it is not a grazing-eye case, and
fa_render (FA's own renderer) shows no streaks for v9 or v11 at those poses: cause not found. Workaround: wake_level reads the eye
(0x51CDAA/AC/AE: eye - object origin, WORLD axes, model units = F2/4, measured in fa_render at the wake stub; NOT ship-local),
turns it into ship-local with M^T and keeps the v9 tilted wake while the eye is inside the deck box (|x| 140, up 110,
fwd -440..460 model units), ramping to fully level over 200 units outside it. wake_emu.py checks deck / half / level.

## v13: heave + wind version as the official file (CVN68_W13 / X13)

Kuoyi ("完美"): wind <= 10 calm, 10..45 linear, >= 45 max: pitch ±3°, roll ±5°, heave ±10 ft. Pitch/roll already followed W0/W1.
ship_sea.c now also writes obj+0x15 (ship height, 0 at sea in FA) = HMAX·amp·(0.75 sin(t/T5) + 0.25 sin(t/(0.625 T5))),
HMAX 10 ft, T5 8.3 s (HMAX=0 = no height write). wake_level subtracts the heave (obj y >> 10 model units) so the wake stays on the
sea. ship_sea grew, so its code now also lives in the freed wake slot tail (sea_build: block before the signature = wrapper +
params only, 88 B); WAKE_LEVEL=0 no longer fits CVN68.SH. sea_emu.py checks calm <= 10 and the maxima. Official CVN68.SH = W13.
Untested in game: whether FA keeps a ship's y between frames (if it resets it to 0, collisions would see the level deck).

## Final: W12 (Kuoyi 2026-12-24 "13 太激烈 我要採用W12")

Adopted: W12 hull (wind-driven pitch/roll, no heave) + CVN68T 9P island, also built for CVN-65 Enterprise (same hull/deck,
SH/CVN65.SH + SH/CVN65T.SH MODE=deck, built with the v12 tools at commit eec223c8):
CVN68.SH eaeaa2c4, CVN68T.SH f6ea229d, CVN65.SH 38cc57d7, CVN65T.SH 01c742ca (/mnt/project-files/rough-sea/ROUGHSEA_F12.zip).
sea_build default is now HMAX=0 (no heave); HMAX=10 rebuilds v13. Note: the current sea_build layout (ship_sea in the slot
tail) gives different bytes from the W12 files; to reproduce them byte for byte, use commit eec223c8.

Repo SH/CVN68.SH, CVN68T.SH, CVN65.SH, CVN65T.SH are now the rough-sea W12 files (JKP601 v043). The calm sources that
sea_build needs (with the `42 "wasp.asm"` comment) are in tools/shgen/rough_sea/src/: `python3 sea_build.py src/CVN68.SH out.SH`.
If the cvn builder (nimz_make.sh) rebuilds CVN68/CVN65, rebuild these from its new output, not from SH/.

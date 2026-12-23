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

# 潛水艇（潛航／浮航）與二戰直航魚雷（2026-12-11）

Kuoyi 決定**不改 FA.EXE**：潛航／浮航只做在外觀上，鎖定照 NT 的 sigs（同型共用）。

## 潛艇 BALAO（`tools/shgen/submarine/`）
- `python3 sub_build.py OUTDIR VER` → `BALAO_VER.SH`、`BALAO.SH`、`BALAO_A.SH`（擊沉）、`_WAKE.PIC`；`node balao_nt.cjs OUTDIR VER` → `BALAO.NT`。
- 容器：原廠 `OSCAR.SH`（沒有 .idata，E2 後接 82）。一個 82 頂點區，四個入口：SURF（艇身＋指揮塔＋潛望鏡＋甲板砲）、AWASH（陰影＋整座指揮塔）、PERI（陰影＋潛望鏡）、SUBM（只有水面陰影）。
- 狀態：F0 呼叫 `sub_state.c`（gcc -m32，沒有重定位，位置無關）：看這艘艇的 AI 狀態 **obj+0xE3 = 0x20（攻擊）→ 浮上**，其他 → 潛航；每艘艇一個 slot 記轉換時間，浮上／下潛各 6 秒分三段。F0 用 `sub esp,8` 預留兩格，最後 `popad; popfd; ret` 跳到 do_start_interp，所以不需要 .reloc。
- 尾跡：照船艦標準 `wake_curve.py`，加 `--sub`：`-DSUBSTATE`（只有 obj+0xE3 = 0x20 才畫，路線照樣記錄）＋`WDIV 40`（中間泡沫帶細）。船艦預設不變（ARLE 重建 byte-identical）。
- 檢查：`sub_test.py OUTDIR`（Unicorn 連續跑兩個 F0，印出每秒狀態、輸出各狀態的面）。
- 掛點：hp0 MK14 艏管＝唯一主武器 $8（上 8、航向範圍 ±90°、俯仰範圍 1）、hp1 MK14 艉管、hp2 KS19（5"）、hp3 M1939（40 mm）副武器 $a、hp4 VIS360.SEE。

## 魚雷（`tools/shgen/torpedo/`）
- 原廠 MK46.JT 的外形是 `stars.SH`（空的），所以發射後看不到。
- `TORP.SH`（`torp_build.py`，MK82.SH 標頭＋自己的 .idata）：六角雷身畫在水面下，`_WAKE.PIC` 中間帶做細白航跡；F0 用 obj+0xE8（發射時刻，1/4 秒）與時鐘 0x552928 算航行時間，航跡長度 = 時間 × 速度（obj+0x34），上限 1200；離水 >30 呎（魚雷機剛投下）不畫航跡。
- `torp_jt.cjs`：**MK14.JT**（潛艇）= 「砲」（PROJ0 $260C0：bit7 砲、無重力、提前量），46 節、2.4 nm、只打水面（tMaxAlt 0.01）；FA 0x4C24B0 對「砲＋掛點有旋轉範圍」會瞄準提前量點並限制在範圍內，NT 俯仰範圍 1 → 水平直跑。**MK13.JT**（魚雷機）= MK46 的投放＋8 呎巡航，轉彎 2°/s、IR 視角 ±10°（幾乎直線）。
- 相關 FA.EXE 位址：訊號強度 0x478200（typedef+0x3F+kind×2 = NT sigs）、開火 0x4C2170、瞄準 0x4C24B0、建立投射物 0x4C0A90（obj+0xE8 = 建立時刻）。

## BALAO_2 當機修正（2026-12-11）
- BALAO_1 外部視野當機（3 個 dump 都一樣）：c0000005 寫 0xF0，EIP = 載入的 BALAO CODE + 0x3360 = 簽章後 `ff 25` 跳板的位置，但記憶體裡那裡全是 0。
- 原因：潛航狀態 F0 用 `lea edx,[ebx+跳板]`（位置無關）算返回跳板。FA 載入 SH 後 CODE 裡的跳板位置不能用；只有經過 .reloc 的位址（wake F0 的 `push 跳板` imm32）才是真的。
- 修正：狀態 F0 改成 `mov edx,[ebx + (wake F0 push imm32 的位置)]`（sub_build.find_thunk_push 從 .reloc 找出）。只改 3 bytes。
- 規則：自己寫的位置無關 F0 不可用相對位址找跳板；要嘛加 .reloc 的 push imm32，要嘛讀別人已有 reloc 的 imm32。
- sub_test.py 現在模擬 FA：清掉 CODE 內跳板、把有 reloc 的 push 指到別處；舊碼在模擬裡會跑進 0 而失敗。

## SUB3 修正（2026-12-11，Kuoyi 測 BALAO_2：潛艦透明只剩幾條線、要能目視鎖定魚雷、魚雷航跡不明顯）
- 透明原因：sub_build/torp_build 把面頂點用 (x, 上, 前) 傳給 f14_nose.face_bytes / 判斷繞向，但 82 頂點與 face_bytes 都是原始 (x, 前, 上)。
  法向量全錯（多半朝內）→ FA 背面剔除掉，只剩剛好朝向眼睛的幾片（看起來像線）。test_sh_flow / 自己的 render 都不看法向量，所以沒抓到。
  修正：全部用原始座標；建置時 assert 每個面法向量朝外（陰影、航跡朝上）。原廠檢查：stored nrm = -(Newell 的 x, 上, 前)，Newell 用原始 (x,前,上)。
- 魚雷 OBJ flags $6 → $37（AIM54C 同款：可碰撞、雷達可見、可鎖定）。
- TORP 航跡半寬加倍 HW 4..16（同樣有法向量朝下的錯，從上面看被剔除）。

## SUB4（2026-12-11，Kuoyi：SUB3 船殼 OK、尾跡 OK，但點選鎖不到魚雷；AIM54/AIM23/SA-2 都可以；MK46 投下後看不到）
- OBJ 比對：$37、類別 $80、四種訊號 100 都一樣；唯一差別 OBJ hp（AIM54C 25、SA2A 35、魚雷 0，原廠 MK46 也是 0）→ MK14/MK13 hp 25（推測，待實測）。
- 原廠 MK46.JT 外型 stars.SH（特效，看不到）→ torp.SH，加 $37 + hp 25（MK46_1）。

## SUB5（2026-12-11，Kuoyi：MK46 鎖得到、看得到，但投下後沿「投放點→目標」斜線飛，接近目標才入水）
- 投射物每幀 0x4C11B0（工作副本 0x50CE80，typedef 副本 0x50D268 → PROJ flags 0x50D30E）。0x4C1170 馬達狀態：0 未點火（< ignition qs）、1 有動力、2 燃盡。bit2 重力只在非 1 時（0x4C14D4）。
- 巡航 0x4C1660（bit 0x20 且有目標）：距離>>16 < cr2Dist → 0x4C1630 直追目標物件（三維直線）；否則 cr1Dist <= 距離 ? cr1Alt : cr2Alt，高度 = 目標 Y + crAlt<<16，水平朝目標位置。
- MK46_2 / MK13_4：四個巡航值 = 0 → 高度 = 目標（海面），點火後俯衝到海面再貼海面跑。

## SUB6（2026-12-11，SUB5：落一小段後又斜飛到目標）
- 地面：移動 0x463xxx 在投射物高度 < 0 時（0x46361A → 0x4635D0）把高度設成地面高並送 0x2000 給 proc；0x4C1CC0 收到 0x2000 → 0x4C5670 爆炸（explWater/explLand）。所以重力自由落到海面一定爆，無法純 JT 做「落水後再航行」。
- 巡航 mode 2 指令是朝 (目標 X, 目標 Y+crAlt, 目標 Z) 這個點飛 → 永遠是斜線。
- MK46_3 / MK13_5：ignition 6 qs（1.5 s 重力下落），低空投放時點火已貼近海面。
- 要真正「落水→浮起直航」需要 FA.EXE 補丁（魚雷撞水不爆、改為停在海面並點火），已請 Kuoyi 決定。
- SUB7 實測（MK46_4，10 s 重力）：撞水爆炸，證實 0x2000 推論。Kuoyi 定 2 秒：SUB8 = MK46_5 / MK13_6 ignition 8 qs。
- SUB8 實測：100 ft 投 2 秒仍撞水爆炸。Kuoyi 定回 1.5 秒（= SUB6 的 MK46_3 / MK13_5），60 ft 投放。

## SUB9：TORP_3 兩段外觀（2026-12-15，Kuoyi：AI 在一兩千呎投雷，魚雷在空中慢慢斜滑向船，快到才入水）
- 不改 EXE、不改 JT：魚雷物件照舊在空中滑行（鎖定框、武器鏡頭、命中都還在物件上），只改 TORP.SH「畫在哪」。
- torp_vis.c（gcc -m32 -ffreestanding，無重定位，資料全用指標傳入）由 F0 呼叫：每個魚雷（obj + 發射時間 obj+0xE8）一個 slot（32 個），
  第一次看到時推回投放高度 h0 = 離水高 + 16 t²；畫的高度 = h0 - 16 t²（不高於物件）；到 0 → 記著水時刻，1 秒交叉水花，之後雷身在海面下 4、航跡長 = 著水後時間 × 速度。
- 偏移是「世界上下」：用 obj+0x1F 俯仰把 (水平前, 世界上) 轉成機身座標，雷身與航跡保持水平。離水高夾在 3000 呎內（檔頭半徑 3200）。
- 頂點每幀被搬上千單位 → 每個面的 i16 平面點（旗標不可有 0x200）同步改成第一個頂點（PT 表 = 相對 VB 的位移 + 頂點號）；雷身全部三角形（捨入後四邊形不共面），共線三角形略掉。
- 分支：F0 依回傳值改 J1 的 `38 rel16`：0 只畫雷身、1 + 航跡、2 + 水花。
- 測試 torpedo/torp_test.py H 俯仰（Unicorn，跳板以 reloc 假位址模擬）：印每秒畫面高度與自由落體、分支，並檢查所有平面點。

## SUB10：TORP_4 空中外型 + MK13 加速（2026-12-15，Kuoyi：TORP_3「很成功」；空中改灰色黑頭、平衡翼、會轉的小螺旋槳（像 EA-18G 莢艙），入水後維持藍色；魚雷太慢追不上船）
- 雷身面色號由 x86 每幀寫：空中 0x96 灰 / 頭 3 段 0x9e 黑，入水 0x8e 藍。平衡翼 + 槳放在 J0（`38 rel16`）後的獨立區塊，入水回傳 bit2 → J0 跳過。
- 槳頂點（p0..p0+pn）繞雷身軸轉 now×512（每秒 2 圈）。所有面的法向量由模板法向量（世界水平時）照俯仰（槳面再加自轉）重算，平面點 = 第一頂點。PT 表每面 6 個 i16：位移、頂點、法向量 x 上 前、aux（色號<<8 | bit1 色號固定 | bit0 跟槳轉）。
- MK13：33 → 60 節，fuelTime/removal 3500 → 12000。MK46 原廠 100 節不動。

## SUB11：TORP_6 入水白煙（2026-12-15，Kuoyi：十字貼圖水花不真實，要「F22 高 G 機背煙雲第一版的白煙」，不要清煙）
- = F22_7 的方法：F0 裡的 C 直接呼叫 FA 煙團產生器 0x443e80(-1, 9 白, &pos 世界 ×256, 1, r0, r1, 0)（stdcall，絕對位址，不需重定位），回傳煙團，end +0x44 = start +0x40 + 384（1.5 秒）。
- 入水後 1 秒內分 8 次（slot.np 計數，多視窗重畫不重複），位置 = 物件 X/Z + 偏移、地面高 obj+0x2F + 4..26 呎。偏移表打包成 64 位常數（static 陣列會進 .rodata 產生重定位）。
- SH 水花面拿掉（splash_tmpl 回傳空）；航跡入水後約 0.35 秒就出現。torp_test.py 攔 0x443e80 列出每團。test_sh_flow 對這種呼叫 FA 的 x86 會列 not checked（正常）。

## 魚雷機低空投雷 TB.BI（2026-12-15，Kuoyi 測試「可以了 能低空投雷」）
- AI 飛法由 PT 的 AI 程式（ctName 字串）決定：TBF/G4M1 原本 b.BI（地面攻擊至少 10,000 呎高空通過），B5N 原本 f.BI。
- BI/TB.AI（由 b.ai 改，tools/aic.py 編譯）：攻擊地面/船先 moveToAlt 100 呎，再 homePos 0 100 0 直飛到 1500 呎內；閃避留 150 呎。FA.EXE 自己的投彈時機在低空也會放雷（實測）。
- PT/B5N.PT、TBF.PT、G4M1.PT 的 ctName = "tb.BI"。ww2auto 重建 PT 時要保留（否則會回到底稿的 f.BI/b.BI）。打包 JKP / WWII 發布時要一起放 TB.BI。

## SUB13：TORP_8 拋物線（2026-12-15，Kuoyi：魚雷垂直落下，應該像炸彈有前進速度的拋物線）
- FA 0x4C0D89：建投射物時 obj+0xE2（工作副本 0x50CF62）= 發射者物件編號。第一次看到魚雷時讀發射者速度 +0x34 當水平初速 v0（沒有就用物件自己的速度）。
- 空中：雷身畫在物件前方 off = v0·t − 物件已走距離（每次畫累加 speed·dt），夾 0..2500 呎；入水時記下 offe，入水後 3 秒內線性縮回 0（雷身、航跡一起），白煙放在入水點（FA 矩陣 0x4d5e58 + 旋轉 0x4d64d8 依航向，同 F22_7）。
- 檔頭半徑 4000、前後範圍 3900。torp_test.py 模擬發射者（LAUNCH_FPS，預設 300）。

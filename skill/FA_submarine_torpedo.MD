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

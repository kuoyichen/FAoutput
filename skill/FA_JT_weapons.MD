# JT 檔名 ↔ 真實武器對照表（JT file name → real weapon）

**STANDING RULE（Kuoyi 2026-12-11）：設計任何飛機（含二戰機、現代機、直升機）的 PT 掛載前，一定先查這張表。**
Before assigning ANY weapon in a PT (hardpoint `string "XXX.JT"`), look the JT up here. **Never trust the file name.**

為什麼：repo `JT/` 是 Kuoyi 的 JKP 武器組，很多檔案沿用原廠檔名，但內容已經換成完全不同的武器
（例：`M2.JT` = BLU-107 Durandal 跑道炸彈，不是 M2 機槍；`T20_1.JT` = Kh-38M 飛彈，不是 20 mm 砲塔；
`T30_1.JT` = GAU-2B/A 7.62 mm 機槍，不是 30 mm）。二戰機自動產生時就因此掛錯武器（PR #607 `rearm.py` 修正）。
遊戲裡看到的名字是 JT 檔內的 `ot_names` 字串，所以**以 `ot_names` 為準**。

- 掃描範圍：repo `JT/` 全部 **235** 個 JT（含 2026-12-11 新增的 29 個二戰槍砲 JT，2026-12-14 第二批二戰機再加 19 個：BR303X6/8/12、SHVAKX1/2、VYA23X2、UBSX2、HO103X2/4、HO5X2、HO203X1、T992X2/4、T5_30X4、MG81X1/2、MG131X1、MGFFX1、MK103X1），加上原廠 `Lib_factory/FA_2.LIB` 的 135 個 JT（原廠版本只用來比較；遊戲用的是 repo 版）。
- 結果：**124 ✅ 名稱相符、25 ≈ 同系列但不同型號/掛架、61 ❌ 完全不同的武器**。
- 重新產生：`python3 tools/falib.py unpack Lib_factory/FA_2.LIB /tmp/fa2 && node tools/jt_weapons_table.cjs /tmp/fa2`
  （新增或修改 JT 後重跑，判定在 `tools/jt_weapons_table.cjs` 的 `V` 表，新檔記得補判定）。
- **新增或修改 JT 後也要重跑 `node tools/fa_weapons_gen.cjs /tmp/fa2`**（產生 `tools/fa_weapons.js`：武器名稱 → gun/rocket/bomb/torpedo/missile，重播頁 `fa_replay.html` 用它分辨機砲彈和飛彈；漏跑的話新槍砲可能被當成飛彈）。
- 單檔快速查：`grep -A2 ':ot_names' JT/XXX.JT`，或 JT Editor `tools/jt_editor.html?jt=XXX.JT`。

欄位說明 Columns: **Real weapon** = `ot_names` 第 2 個字串（遊戲顯示的全名）；**Kind** = FA 的 ordnance type（PROJ27）+ 導引（PROJ6），
注意很多地對空飛彈被設成 Gun/rocket 或 Air-to-ground，只代表 FA 的處理方式；**Wt** = 重量 lb（OBJ35）；**Range** = 最大射程 nm（PROJ16）；
**Shape** = 用的 SH；**Factory FA_2 original** = 同檔名原廠 JT 的武器（`same` = 相同，`-` = 原廠沒有這個檔）。

---

## 1. 依用途快速挑選（Quick pick）

### 二戰機（WWII）用：二戰槍砲 JT（Kuoyi 2026-12-11）
**二戰機的槍砲一律用下面這組 JT**（`node tools/ww2_guns.cjs` 產生，檔名 = `槍型X挺數.JT`）。不要再用 `T12_4`/`T30_1`/`20MM_4`/`ADEN`/`C_40` 當替身。
規則：**一個 JT = 同一型槍 N 挺**；每挺槍每次射擊放 1 個子彈物件（burst = N），每次用彈 = N × 每挺每次的彈數，**PT 掛點 qty = 真實總彈數**。
統一比例（以 repo `T12_4.JT` = 4 挺 .50 = DPS 600 為錨點，一挺 .50 M2 = 150）：每挺 DPS = 246 × 每秒彈重（kg/s）；
每發傷害 = 每挺 DPS ÷ 每秒射擊次數（4 / delay）；速度 = 2.25 × 真實初速 m/s（repo 飛機機砲都用這個比例）。
機槍以 `T12_4.JT` 為範本（bullet.SH、&hvygun.5K、命中表），機砲以 `20MM_4.JT` 為範本（tracer.SH、&fastgun.11K）。
要新的挺數或槍型：在 `tools/ww2_guns.cjs` 的 `GUNS` / `SETS` 加一行重跑。整體強弱只要改常數 `K`。

| JT | Guns | Year | rpm/gun | m/s | g | DPS/gun | Dmg/hit | Ammo/shot | Objects/shot | Delay ¼s | Speed | DPS total |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| MG17X2.JT | MG 17 7.92mm x2 | 1936 | 1200 | 755 | 12.8 | 63 | 16 | 10 | 2 | 1 | 1699 | 125 |
| MG17X4.JT | MG 17 7.92mm x4 | 1936 | 1200 | 755 | 12.8 | 63 | 16 | 20 | 4 | 1 | 1699 | 250 |
| MG15X1.JT | MG 15 7.92mm flexible | 1936 | 1000 | 755 | 12.8 | 52 | 13 | 4 | 1 | 1 | 1699 | 52 |
| BR303X2.JT | Browning .303 Mk II x2 | 1937 | 1150 | 745 | 11.3 | 53 | 13 | 10 | 2 | 1 | 1676 | 106 |
| BR303X4.JT | Browning .303 Mk II x4 | 1937 | 1150 | 745 | 11.3 | 53 | 13 | 20 | 4 | 1 | 1676 | 212 |
| BR303X6.JT | Browning .303 Mk II x6 | 1937 | 1150 | 745 | 11.3 | 53 | 13 | 30 | 6 | 1 | 1676 | 318 |
| BR303X8.JT | Browning .303 Mk II x8 | 1937 | 1150 | 745 | 11.3 | 53 | 13 | 40 | 8 | 1 | 1676 | 424 |
| BR3X12.JT | Browning .303 Mk II x12 | 1937 | 1150 | 745 | 11.3 | 53 | 13 | 60 | 12 | 1 | 1676 | 636 |
| M1919X1.JT | Browning .30 AN/M2 | 1939 | 1200 | 850 | 9.7 | 47 | 12 | 5 | 1 | 1 | 1913 | 47 |
| M1919X2.JT | Browning .30 AN/M2 x2 | 1939 | 1200 | 850 | 9.7 | 47 | 12 | 10 | 2 | 1 | 1913 | 95 |
| T97X2.JT | Type 97 7.7mm x2 | 1937 | 900 | 745 | 11.3 | 41 | 10 | 8 | 2 | 1 | 1676 | 83 |
| T92X1.JT | Type 92 7.7mm flexible | 1932 | 600 | 745 | 11.3 | 28 | 7 | 3 | 1 | 1 | 1676 | 28 |
| SHKASX2.JT | ShKAS 7.62mm x2 | 1934 | 1800 | 825 | 9.6 | 70 | 18 | 16 | 2 | 1 | 1856 | 141 |
| M2_50X1.JT | Browning .50 AN/M2 | 1933 | 800 | 870 | 46 | 150 | 38 | 3 | 1 | 1 | 1958 | 150 |
| M2_50X2.JT | Browning .50 AN/M2 x2 | 1933 | 800 | 870 | 46 | 150 | 38 | 6 | 2 | 1 | 1958 | 300 |
| M2_50X4.JT | Browning .50 AN/M2 x4 | 1933 | 800 | 870 | 46 | 150 | 38 | 12 | 4 | 1 | 1958 | 600 |
| M2_50X6.JT | Browning .50 AN/M2 x6 | 1933 | 800 | 870 | 46 | 150 | 38 | 18 | 6 | 1 | 1958 | 900 |
| M2_50X8.JT | Browning .50 AN/M2 x8 | 1933 | 800 | 870 | 46 | 150 | 38 | 24 | 8 | 1 | 1958 | 1200 |
| MG131X1.JT | MG 131 13mm | 1940 | 900 | 750 | 34 | 125 | 31 | 4 | 1 | 1 | 1688 | 125 |
| MG131X2.JT | MG 131 13mm x2 | 1940 | 900 | 750 | 34 | 125 | 31 | 8 | 2 | 1 | 1688 | 249 |
| UBSX1.JT | Berezin UBS 12.7mm | 1941 | 1000 | 860 | 48 | 196 | 49 | 4 | 1 | 1 | 1935 | 196 |
| MG151X1.JT | MG 151/20 20mm | 1941 | 750 | 785 | 105 | 321 | 80 | 3 | 1 | 1 | 1766 | 321 |
| MG151X2.JT | MG 151/20 20mm x2 | 1941 | 750 | 785 | 105 | 321 | 80 | 6 | 2 | 1 | 1766 | 642 |
| MG151X4.JT | MG 151/20 20mm x4 | 1941 | 750 | 785 | 105 | 321 | 80 | 12 | 4 | 1 | 1766 | 1284 |
| MGFFX1.JT | MG FF/M 20mm | 1940 | 540 | 700 | 92 | 202 | 51 | 2 | 1 | 1 | 1575 | 202 |
| MGFFX2.JT | MG FF/M 20mm x2 | 1940 | 540 | 700 | 92 | 202 | 51 | 4 | 2 | 1 | 1575 | 405 |
| HISPX1.JT | Hispano 20mm | 1940 | 600 | 880 | 130 | 318 | 79 | 3 | 1 | 1 | 1980 | 318 |
| HISPX2.JT | Hispano 20mm x2 | 1940 | 600 | 880 | 130 | 318 | 79 | 6 | 2 | 1 | 1980 | 636 |
| HISPX4.JT | Hispano 20mm x4 | 1940 | 600 | 880 | 130 | 318 | 79 | 12 | 4 | 1 | 1980 | 1272 |
| T99X1.JT | Type 99-1 20mm | 1939 | 520 | 600 | 128 | 271 | 68 | 2 | 1 | 1 | 1350 | 271 |
| T99X2.JT | Type 99-1 20mm x2 | 1939 | 520 | 600 | 128 | 271 | 68 | 4 | 2 | 1 | 1350 | 543 |
| MK108X2.JT | MK 108 30mm x2 | 1943 | 650 | 540 | 330 | 874 | 219 | 6 | 2 | 1 | 1215 | 1749 |
| MK108X4.JT | MK 108 30mm x4 | 1943 | 650 | 540 | 330 | 874 | 219 | 12 | 4 | 1 | 1215 | 3497 |
| M4_37X1.JT | M4 37mm cannon | 1941 | 150 | 610 | 608 | 372 | 186 | 1 | 1 | 2 | 1373 | 372 |
| SHVAKX1.JT | ShVAK 20mm | 1941 | 800 | 790 | 96 | 313 | 78 | 3 | 1 | 1 | 1778 | 313 |
| SHVAKX2.JT | ShVAK 20mm x2 | 1941 | 800 | 790 | 96 | 313 | 78 | 6 | 2 | 1 | 1778 | 626 |
| VYA23X2.JT | VYa-23 23mm x2 | 1941 | 600 | 905 | 200 | 489 | 122 | 6 | 2 | 1 | 2036 | 978 |
| UBSX2.JT | Berezin UBS 12.7mm x2 | 1941 | 1000 | 860 | 48 | 196 | 49 | 8 | 2 | 1 | 1935 | 391 |
| HO103X2.JT | Ho-103 12.7mm x2 | 1941 | 900 | 780 | 36 | 132 | 33 | 8 | 2 | 1 | 1755 | 264 |
| HO103X4.JT | Ho-103 12.7mm x4 | 1941 | 900 | 780 | 36 | 132 | 33 | 16 | 4 | 1 | 1755 | 528 |
| HO5X2.JT | Ho-5 20mm x2 | 1943 | 750 | 735 | 79 | 242 | 60 | 6 | 2 | 1 | 1654 | 483 |
| HO203X1.JT | Ho-203 37mm | 1944 | 130 | 570 | 475 | 252 | 126 | 1 | 1 | 2 | 1283 | 252 |
| T992X2.JT | Type 99-2 20mm x2 | 1942 | 500 | 750 | 128 | 261 | 65 | 4 | 2 | 1 | 1688 | 522 |
| T992X4.JT | Type 99-2 20mm x4 | 1942 | 500 | 750 | 128 | 261 | 65 | 8 | 4 | 1 | 1688 | 1043 |
| T5_30X4.JT | Type 5 30mm x4 | 1945 | 350 | 750 | 345 | 492 | 123 | 4 | 4 | 1 | 1688 | 1969 |
| MG81X1.JT | MG 81 7.92mm | 1940 | 1500 | 790 | 12.8 | 78 | 20 | 6 | 1 | 1 | 1778 | 78 |
| MG81X2.JT | MG 81 7.92mm x2 | 1940 | 1500 | 790 | 12.8 | 78 | 20 | 12 | 2 | 1 | 1778 | 157 |
| MK103X1.JT | MK 103 30mm | 1944 | 420 | 860 | 330 | 565 | 141 | 2 | 1 | 1 | 1935 | 565 |


注意：比起舊替身，機砲每發傷害變大很多（舊 `20MM_4` 34 → MG 151/20 80、MK 108 219），步槍口徑機槍變小（舊 `T30_1` 30 → MG 17 16）。這是照真實彈重比例；遊戲裡太強或太弱就改 `K` 或該槍的 g 值。

二戰機其他外掛（還沒有二戰專用 JT）：炸彈 `MK82`/`MK84`（美英）、`FAB250`/`FAB500`/`FAB1000`、`RBK500`（= FAB-100 x6）；火箭 `LAU10`（HVAR/RP-3 替身）、`B8`/`B13`（RS-82、R4M 替身）；
魚雷 `MK46.JT`（Mk-46 現代魚雷，STARS 外形看不到）。二戰 Mk 13（飛機投放）/ Mk 14（潛艦）由 `tools/shgen/torpedo/torp_jt.cjs` 產生（PR #608，`FA_submarine_torpedo.MD`），測試 OK 進 `JT/` 後改用 `MK13.JT`。

二戰火箭（Kuoyi 2026-12-14，`tools/ww2_rockets.cjs`）：`HVAR.JT`（140 lb）、`RP3.JT`（104 lb）、`RS82.JT`（15 lb）、`R4M.JT`（8 lb），一個 JT = 一枚火箭（podQty 1），PT 掛點 qty = 枚數；短名稱 `S-` 開頭讓 ww2auto SH 照火箭畫。不要再用 LAU10/B8/B13 當二戰火箭替身（重量是整個火箭莢，I16 會超重 5,000 lb）。裝掛畫面圖 = `$<JT 檔名>.PIC`，新 JT 沒有圖：`tools/ww2_loadout_pics.py` 借原廠圖（火箭 $LAU10、MK13 $MK46、機槍 $T12_4、機砲 $20MM_4）到 repo PIC/。

### 常被誤認的檔案（❌ 名稱完全不符，挑重點）
| 以為是 | 其實是 | 那個武器真正在哪個檔 |
|---|---|---|
| `M2.JT` M2 機槍 | BLU-107 Durandal x3 | .50 cal = `T12_4.JT` |
| `T20_1.JT` 20 mm 砲塔 | Kh-38M 空對地飛彈 | 20 mm = `20MM_4.JT` |
| `T23_1.JT` 23 mm 砲塔 | SA-20A S-300 SAM | 23 mm = `NR23.JT`、`GSH23.JT`、`ZSU23.JT` |
| `T30_1.JT` 30 mm 砲塔 | GAU-2B/A 7.62 mm | 30 mm = `ADEN.JT`、`DEFA.JT`、`GSH301.JT`、`RBK250.JT`(NR-30) |
| `GSH30.JT` GSh-30 | M61A1 Vulcan 20 mm | GSh-30-1 = `GSH301.JT` |
| `MK12.JT` 20 mm 砲 | AIM-120D | |
| `GSH6_30.JT` 30 mm 機砲 | Kh-35 反艦飛彈 | GSh-6-30 = `AAA30.JT` |
| `AA11B.JT` | AIM-120C（另一份 AIM-120C 在 `AIM120.JT`，重量不同 917 vs 346 lb） | |
| `GBU29P.JT` JDAM | AIM-132 ASRAAM | JDAM = `GBU29.JT`(GBU-31)、`GBU30.JT`(GBU-32) |
| `GBU10.JT` GBU-10 | GBU-16 1000 lb | GBU-10 = `GBU10A.JT` |
| `MK82HD.JT` Snakeye | Mk-82 x3 | 沒有 Snakeye |
| `MK82P.JT` / `MK82P3.JT` Mk-82 多聯 | SA-12A SAM / Meteor AAM | Mk-82 x2/x3/x6 = `MK82X2`/`MK82HD`/`MK82AIR` |
| `SEA_SPAR.JT` Sea Sparrow | SA-15 Gauntlet | Sea Sparrow = `ROLAND.JT` |
| `M1939.JT` 37 mm | L-60 40 mm Bofors | 37 mm = `A_M1939.JT` |
| `CBU87.JT` / `CBU89.JT` | RBK-500U PTAB / CBU-97 | Rockeye = `MK20.JT`、`R440.JT`(x3)、`SAN11.JT`(x6) |
| `SA9`/`SA15`/`SA16.JT` SAM | KAB-1500L / KAB-500S / GBU-12D x2 | |
| `~BLDR.JT` 石頭（玩笑） | **B61 核彈**（3500 傷害） | |

---

## 2. 數值查核：特性跟名稱一樣嗎？（Stats audit, 2026-12-11）

Kuoyi 問：名稱是 7.92 機槍，數值真的是嗎？結論：**名稱（ot_names）大致可信，數值不一定**。
飛彈和炸彈的重量/射程大多照真實資料設定；**機槍機砲的傷害和射速沒有統一標準**，一個 JT 代表的槍數也不同。

### 2.1 機槍 / 機砲（`node tools/jt_gun_audit.cjs`）

DPS* = 對空傷害 × 每發射出的物件數 × 4 ÷ delay（delay 以 ¼ 秒計，推定，還沒在 FA.EXE 驗證）。只用來互相比較強弱。
JT speed 欄：飛機機砲大約 = 真實初速 ft/s × 0.68（約等於「真實節數 × 1.15」），各檔一致，所以相對快慢可信；地面高砲（ZSU、M1939、KS）用了另一套比例，快約 1.7 倍。

| JT | Weapon | Caliber | Real rpm | Real m/s → kt | JT speed | Ammo/shot | Objects/shot | Delay ¼s | Dmg/hit (air) | DPS* | Note |
|---|---|---|---|---|---|---|---|---|---|---|---|
| T30_1.JT | GAU-2B/A Minigun | 7.62x51 | 4000 | 853 → 1658 | 1950 | 16 | 4 | 1 | 30 | 480 | 6-barrel minigun; WWII MG 17 7.92 = 1,200 rpm 755 m/s, M1919 .30 = 1,200 rpm 850 m/s, Type 97 7.7 = 900 rpm 750 m/s |
| BTR80.JT | M60D 7.62mm MG | 7.62x51 | 550 | 853 → 1658 | 1900 | 4 | 4 | 1 | 12 | 192 | same round as T30_1 but dmg 12 vs 30 |
| T12_4.JT | M3 .50 cal MG | 12.7x99 | 800 | 887 → 1724 | 2000 | 12 | 6 | 1 | 25 | 600 | factory = '12.7mm x4 turret': fire rate = 4 guns |
| 20MM_4.JT | Colt Mk 12 20mm | 20x110 | 1100 | 1010 → 1963 | 2260 | 9 | 4 | 1 | 34 | 544 | factory = '20mm x4' |
| AAA20.JT | M197 Mini-Vulcan | 20x102 | 1500 | 1030 → 2002 | 2300 | 5 | 6 | 1 | 21 | 504 | same round as M61, dmg 21 vs 37 |
| M61.JT | M61A1 Vulcan | 20x102 | 6000 | 1050 → 2041 | 2300 | 14 | 4 | 1 | 37 | 592 |  |
| GSH30.JT | M61A1 Vulcan | 20x102 | 6000 | 1050 → 2041 | 2350 | 14 | 4 | 1 | 37 | 592 | copy of M61.JT |
| SUU16.JT | SUU-23/A Vulcan | 20x102 | 6000 | 1050 → 2041 | 2300 | 14 | 4 | 1 | 37 | 592 | copy of M61.JT (pod) |
| GSH23.JT | UPK-23 23mm | 23x115 | 3400 | 715 → 1390 | 1700 | 7 | 4 | 1 | 30 | 480 | twin-barrel |
| GSH6_23.JT | GSh-6-23 23mm | 23x115 | 9000 | 715 → 1390 | 1600 | 20 | 4 | 1 | 53 | 848 | same round as GSh-23, dmg 53 vs 30 |
| NR23.JT | NR-23 23mm | 23x115 | 850 | 690 → 1341 | 1550 | 3 | 5 | 1 | 30 | 600 |  |
| ZSU23.JT | AZP-23 | 23x152 | 4000 | 970 → 1886 | 3666 | 4 | 9 | 1 | 29 | 1044 | x4 barrels |
| GAU12.JT | GAU-12/U Equaliser | 25x137 | 4200 | 1100 → 2138 | 2330 | 9 | 4 | 1 | 40 | 640 |  |
| C_25.JT | M230 Chain Gun | 30x113 | 625 | 805 → 1565 | 1800 | 3 | 4 | 1 | 36 | 576 | M230 is 30 mm, file says 25 |
| ADEN.JT | Aden 30mm | 30x111 | 1300 | 790 → 1536 | 1660 | 8 | 4 | 1 | 33 | 528 | 30 mm with less dmg than 20 mm Mk 12 |
| DEFA.JT | DEFA 30mm | 30x113 | 1300 | 820 → 1594 | 2000 | 9 | 4 | 1 | 40 | 640 |  |
| GSH301.JT | GSh-301 | 30x165 | 1650 | 860 → 1672 | 1930 | 5 | 4 | 1 | 41 | 656 |  |
| RBK250.JT | NR-30 30mm | 30x155 | 900 | 780 → 1516 | 1750 | 3 | 4 | 2 | 42 | 336 | NR-30 DPS < NR-23 |
| AAA30.JT | GSh-6-30 30mm | 30x165 | 5000 | 880 → 1711 | 2600 | 14 | 6 | 1 | 60 | 1440 |  |
| GAU8.JT | GAU-8/A Avenger | 30x173 | 3900 | 1070 → 2080 | 2400 | 9 | 4 | 1 | 60 | 960 |  |
| BK27.JT | Mauser BK27 | 27x145 | 1700 | 1025 → 1993 | 2300 | 12 | 4 | 1 | 48 | 768 |  |
| C_40.JT | N-37 37mm | 37x155 | 400 | 690 → 1341 | 1550 | 3 | 4 | 3 | 60 | 320 | N-37 |
| A_M1939.JT | M1939 37mm AAA Zone | 37x252 | 170 | 880 → 1711 | 3960 | 1 | 4 | 2 | 30 | 240 |  |
| M1939.JT | L-60 40mm Bofers | 40x311 | 120 | 880 → 1711 | 1466 | 1 | 6 | 1 | 85 | 2040 |  |
| ZSU57.JT | ZSU-57 | 57x348 | 240 | 1000 → 1944 | 3666 | 1 | 4 | 2 | 57 | 456 |  |
| KS12.JT | KS-12 85mm AAA | 85 mm | 15 | 792 → 1540 | 3520 | 1 | 1 | 2 | 50 | 100 |  |
| KS19.JT | KS-19 100mm AAA | 100 mm | 15 | 1000 → 1944 | 4400 | 1 | 1 | 2 | 80 | 160 |  |
| PHALANX.JT | Mk 15 Phalanx | 20x102 | 4500 | 1100 → 2138 | 4000 | 5 | 6 | 1 | 30 | 720 |  |


**發現的問題**
1. **二戰沒有 7.92 / 7.7 / .30 機槍**。`T30_1.JT` 是 GAU-2B 六管轉輪機槍（4,000 rpm），DPS 480，跟 M61 20 mm（592）差不多；
   真實 MG 17（7.92 mm，1,200 rpm，12.8 g 彈頭）一挺的火力大約只有一挺 .50 M2 的 30%。現在 Ju 87 / D3A / B5N / G4M 的 7.7/7.92 機槍強了約 **10 倍**。
2. **一個 JT 代表幾挺槍不固定**：`T12_4.JT` 原廠叫「12.7mm x4 turret」（射速 = 4 挺），`20MM_4.JT` 原廠是「20mm x4」。PT 掛點的 qty 只是彈數，
   P-51（6 挺 .50）和 B-17 單管槍位用同一個 `T12_4.JT`，火力一樣。
3. **同一種子彈，傷害不同**：7.62 mm `BTR80`=12 vs `T30_1`=30；20×102 `AAA20`=21 vs `M61`=37；23×115 `GSH23`=30 vs `GSH6_23`=53。
4. **口徑大反而弱**：`ADEN.JT` 30 mm 每發 33 < `20MM_4.JT` 20 mm 34；`RBK250.JT` NR-30 的 DPS 336 < `NR23.JT` NR-23 600。
5. `M1939.JT` L-60 40 mm Bofors 每發射出 6 個 85 傷害的物件，DPS 2040，是所有槍砲最高（真實 120 rpm）。
6. `GSH30.JT`、`SUU16.JT` = `M61.JT` 的複製；`C_25.JT` M230 其實是 30 mm。

### 2.2 飛彈 / 炸彈
重量、射程大多正確（AIM-9L 191 lb / 9.2 nm、AIM-120C 346 lb / 50 nm、R-27R 558 lb、Kh-22 13,007 lb、Mk-84 1,970 lb、GBU-28 4,637 lb……）。不符的：
| JT | 問題 |
|---|---|
| `AA11B.JT` AIM-120C | 917 lb，真實 335 lb（`AIM120.JT` 346 lb 才對） |
| `PAVEWAY.JT` GBU-12D | 611 lb，真實約 800 lb；`SA16.JT` GBU-12D x2 = 1,322 lb（= 2 × 661），兩檔不一致 |
| `PLACE4.JT` S-400 40N6 | 射程 324 nm（600 km），真實約 216 nm（400 km） |
| `MK82P3.JT` Meteor | 352 lb，真實 419 lb（190 kg） |
| `AGM62A`、`AS13`、`AS14`、`AGM65A` | 電視導引武器設成導引 0（無） |
| `GBU28/29/30.JT` | 雷射/GPS 炸彈設成 IR/TV（FA 沒有 GPS，屬替代） |
| 年份 | 很多現代武器年份是預設 1956（AGM-65D、AIM-7F、AIM-9J、KAB-500L、GBU-10A…） |
| `MK46.JT` | 外形用 STARS（看不到） |
飛彈速度欄位的單位還沒確定，這次不判定。

### 2.3 建議（✓ 2026-12-11 已做，見第 1 節二戰槍砲 JT）
二戰機要做真的武器，**另做一組二戰機槍砲 JT**（MG 17 7.92、M1919/.303、Type 97 7.7、MG 131 13 mm、M2 .50 單/雙、MG 151/20、Type 99 20 mm、Hispano、MK 108 30 mm、M4 37 mm），
用同一套比例：每個 JT = 1 挺槍，傷害依彈頭能量，射速依 rpm，PT 掛點依槍數決定火力。

---

## 3. 全表 Full table（`node tools/jt_weapons_table.cjs /tmp/fa2` 產生）

✅ = 名稱相符 / matches　≈ = 同系列不同型號或多聯掛架 / variant or multi-rack　❌ = 完全不同的武器 / different weapon

| File | Real weapon (ot_names) | Kind | Year | Wt lb | Range nm | Shape | Factory FA_2 original | | Note |
|---|---|---|---|---|---|---|---|---|---|
| 20MM_4.JT | **Colt Mk 12 20mm** | Gun/rocket | 1956 | 1 | 3.28 | TRACER | - | ✅ |  |
| 272FFAR.JT | **MK 4 Mighty Mouse** | Air-to-air | 1956 | 24 | 3.2 | SAN11 | - | ✅ |  |
| 2S6.JT | **R-37 Arrow** | Air-to-air radar | 2000 | 1320 | 216.8 | GOBLET | - | ❌ | file = 2S6 Tunguska gun; is R-37 long-range AAM |
| AA1.JT | **RS-2U Alkali** | Air-to-air radar | 1958 | 183 | 3.2 | M53 | - | ✅ |  |
| AA10.JT | **R-27R Alamo-A** | Air-to-air radar | 1980 | 558 | 43 | ALAMO | - | ✅ |  |
| AA10B.JT | **R-77M1 Adder** | Air-to-air radar | 2004 | 498 | 95 | AMSKI | - | ❌ | file = AA-10 (R-27); is R-77M1 (AA-12 family) |
| AA10C.JT | **R-27ER Alamo-C** | Air-to-air radar | 1980 | 772 | 70 | ALAMO | - | ✅ |  |
| AA10D.JT | **R-27ET Alamo-D** | Air-to-air IR/TV | 1987 | 756 | 64.8 | ALAMO | - | ✅ |  |
| AA10E.JT | **R-27EP Alamo-E** | Air-to-air anti-rad | 1980 | 772 | 70 | ALAMO | - | ✅ |  |
| AA11.JT | **R-73M1 Archer** | Air-to-air IR/TV | 1987 | 231 | 18.8 | ARCHR | - | ✅ |  |
| AA11B.JT | **AIM-120C AMRAAM** | Air-to-air radar | 1991 | 917 | 50 | AMRAM | - | ❌ | file = AA-11 (R-73); is AIM-120C |
| AA12.JT | **R-77 Adder** | Air-to-air radar | 2001 | 386 | 42.8 | AMSKI | - | ✅ |  |
| AA2.JT | **R-3S Atoll-A** | Air-to-air IR/TV | 1962 | 154 | 4 | ATOLL | - | ✅ |  |
| AA6.JT | **R-40RD Acrid-C** | Air-to-air radar | 1972 | 1047 | 38.8 | ACRID | - | ✅ |  |
| AA6A.JT | **R-40TD Acrid-D** | Air-to-air IR/TV | 1972 | 1047 | 13.2 | ACRID | - | ✅ |  |
| AA7B.JT | **R-23R Apex-A** | Air-to-air radar | 1975 | 492 | 18.8 | AM39 | - | ✅ |  |
| AA7D.JT | **R-23T Apex-B** | Air-to-air IR/TV | 1975 | 478 | 8 | AM39 | - | ✅ |  |
| AA8.JT | **R-60M Aphid-B** | Air-to-air IR/TV | 1974 | 96 | 5.2 | APHID | - | ✅ |  |
| AA9.JT | **R-33 Amos** | Air-to-air radar | 1984 | 1080 | 74 | AMOS | - | ✅ |  |
| AAA20.JT | **M197 Mini-Vulcan** | Gun/rocket | 1956 | 1 | 3.2 | TRACER | - | ≈ | 20 mm AAA -> M197 20 mm gun (visual, no radar) |
| AAA30.JT | **GSh-6-30 30mm** | Gun/rocket | 1956 | 1 | 3.2 | BULLET | - | ≈ | 30 mm AAA -> GSh-6-30 30 mm gun |
| AAA30BAD.JT | **SA-10B Grumble S-300F/PS 5V55R** | Air-to-ground radar | 1956 | 1 | 54 | KIKBK | - | ❌ | file = 30 mm visual AAA; is SA-10B S-300 SAM |
| AAML.JT | **AIM-104F Patriot** | Air-to-air radar | 1956 | 688 | 35 | RLDM | - | ❌ | file = AAM-L anti-AWACS; is PAC-3 (AIM-104F) |
| ADEN.JT | **Aden 30mm** | Gun/rocket | 1956 | 1 | 3.28 | BULLET | - | ✅ |  |
| ADENIN.JT | **Mica IR** | Air-to-air IR/TV | 2003 | 242 | 32 | MICA | - | ❌ | file = Aden 30 mm internal gun; is MICA IR AAM |
| AEMP1.JT | **Electronic Attack** | Air-to-air radar | 2000 | 0 | 78.8 | STARS | - | ≈ | EM pulse -> electronic attack, no damage |
| AGM114.JT | **AGM-114L Longbow** | Air-to-ground radar | 1992 | 441 | 8 | SWNGR | - | ✅ |  |
| AGM114A.JT | **AGM-114A Hellfire** | Air-to-ground laser | 1985 | 403 | 4.8 | SWNGR | - | ✅ |  |
| AGM12B.JT | **AGM-12B Bullpup-A** | Air-to-ground | 1959 | 571 | 5.6 | KERRY | - | ✅ |  |
| AGM130A.JT | **AGM-142D Popeye** | Air-to-ground IR/TV | 1989 | 2998 | 41.7 | GOBLET | - | ❌ | file = AGM-130; is AGM-142D Popeye |
| AGM157.JT | **AGM-158 JSSAM** | Anti-ship IR/TV | 1990 | 2250 | 162.6 | KIKBK | - | ≈ | is AGM-158 JASSM (anti-ship type) |
| AGM45.JT | **AGM-45B Shrike** | Air-to-ground anti-rad | 1956 | 390 | 24.9 | HARM | - | ✅ |  |
| AGM62A.JT | **AGM-62 Walleye II** | Air-to-ground | 1974 | 2340 | 34.8 | GB27 | - | ✅ |  |
| AGM65A.JT | **AGM-65A x3** | Air-to-ground | 1956 | 1485 | 6.6 | MAVRK | - | ≈ | AGM-65A x3 rack, unguided (guidance 0) |
| AGM65D.JT | **AGM-65D Maverick** | Air-to-ground IR/TV | 1956 | 485 | 12 | MAVRK | - | ✅ |  |
| AGM65G.JT | **AGM-65G Maverick** | Air-to-ground IR/TV | 1972 | 670 | 12 | MAVRK | - | ✅ |  |
| AGM84A.JT | **AGM-84D Harpoon** | Anti-ship radar | 1973 | 1200 | 120 | HARPN | - | ≈ | AGM-84D Harpoon |
| AGM84E.JT | **AGM-84K SLAM-ER** | Anti-ship IR/TV | 2000 | 1600 | 130 | SLAM | - | ≈ | AGM-84K SLAM-ER |
| AGM88.JT | **AGM-88C HARM IV** | Air-to-ground anti-rad | 1983 | 795 | 80 | HARM | - | ✅ |  |
| AIM120.JT | **AIM-120C AMRAAM** | Air-to-air radar | 1991 | 346 | 50 | AMRAM | - | ✅ |  |
| AIM4C.JT | **AIM-4F Falcon** | Air-to-air radar | 1956 | 150 | 6 | MAVRK | - | ≈ | AIM-4F, Maverick shape |
| AIM4D.JT | **AIM-4G Falcon** | Air-to-air IR/TV | 1956 | 145 | 6 | MAVRK | - | ≈ | AIM-4G, Maverick shape |
| AIM54C.JT | **AIM-54C Phoenix** | Air-to-air radar | 1974 | 1028 | 124.8 | PHENX | - | ✅ |  |
| AIM7.JT | **AIM-7F Sparrow** | Air-to-air radar | 1956 | 501 | 38 | SPARW | - | ≈ | AIM-7F |
| AIM7E.JT | **AIM-7E Sparrow** | Air-to-air radar | 1956 | 452 | 24 | SPAR | - | ✅ |  |
| AIM9B.JT | **AIM-9B Sidewinder** | Air-to-air IR/TV | 1956 | 155 | 2 | SIDEB | - | ✅ |  |
| AIM9D.JT | **AIM-9J Sidewinder** | Air-to-air IR/TV | 1956 | 172 | 6.4 | SIDE | - | ≈ | AIM-9J |
| AIM9M.JT | **AIM-9L Sidewinder** | Air-to-air IR/TV | 1983 | 191 | 9.2 | SIDEM | - | ≈ | AIM-9L (not M) |
| AIM9X.JT | **AIM-9X Sidewinder** | Air-to-air IR/TV | 2000 | 190 | 10.4 | SIDEP | - | ✅ |  |
| AIR2A.JT | **AIR-2A Genie** | Air-to-air | 1956 | 833 | 6 | PHENX | - | ✅ |  |
| ALARM.JT | **ALARM** | Anti-ship anti-rad | 1990 | 441 | 24 | HQ61 | - | ✅ |  |
| AM39.JT | **AM.39 Exocet** | Anti-ship radar | 1979 | 1444 | 38 | AM39 | - | ✅ |  |
| APACHE.JT | **Storm Shadow** | Air-to-ground IR/TV | 2002 | 2860 | 134.8 | KIKBK | - | ≈ | Apache dispenser -> Storm Shadow (its successor) |
| APSET95.JT | **APSET-95 40cm** | Air-to-ground IR/TV | 1956 | 545 | 5.2 | STARS | - | ✅ |  |
| AS11.JT | **Kh-58 Kilter** | Air-to-ground anti-rad | 1980 | 1411 | 74.8 | EXO | - | ✅ |  |
| AS12.JT | **Kh-25MP Kegler** | Air-to-ground anti-rad | 1975 | 706 | 24.8 | KERRY | - | ✅ |  |
| AS13.JT | **Kh-59ME Kazoo** | Air-to-ground | 1980 | 2051 | 74.4 | KEDGE | - | ≈ | Kh-59ME (AS-18 Kazoo), not AS-13 Kingbolt |
| AS14.JT | **Kh-29T Kedge** | Air-to-ground | 1980 | 1510 | 8 | KEDGE | - | ✅ |  |
| AS15.JT | **AGM-154A JSOW** | Air-to-ground IR/TV | 1991 | 1435 | 40 | DE2E | - | ❌ | file = AS-15 / AS.15TT; is AGM-154A JSOW |
| AS16.JT | **M26 MLRS** | Air-to-ground radar | 1964 | 1 | 19.6 | KIKBK | - | ❌ | file = AS-16 Kickback; is M26 MLRS rocket |
| AS30.JT | **Arm. Air-Sol Mod.** | Air-to-ground IR/TV | 1991 | 2349 | 30.8 | PAVE | - | ❌ | file = AS.30L; is AASM Hammer |
| AS5.JT | **KSR-2M Kelt** | Air-to-ground radar | 1962 | 6615 | 124.2 | F86 | - | ✅ |  |
| AS7.JT | **M75 40mm Grenade** | Gun/rocket | 1961 | 1 | 1.4 | GRAIL | - | ❌ | file = AS-7 Kerry; is M75 40 mm grenade |
| ASROC.JT | **RIM-67B SM-2 MR** | Air-to-ground radar | 1956 | 1 | 92 | AAAM | - | ❌ | file = ASROC; is RIM-67B SM-2 MR SAM |
| AT12.JT | **9K120M Spiral-2 x6** | Air-to-ground | 1956 | 645 | 5 | SWNGR | - | ❌ | file = AT-12 Swinger; is 9K120M (AT-9 Spiral-2) x6 |
| AT2.JT | **9K114 Spiral x2** | Air-to-ground | 1956 | 240 | 3.2 | SWNGR | - | ❌ | file = AT-2 Swatter; is 9K114 (AT-6 Spiral) x2 |
| A_M1939.JT | **M1939 37mm AAA Zone** | Gun/rocket | 1956 | 1 | 3.28 | TRACER | - | ✅ |  |
| B13.JT | **UB-16-57UMP HE** | Gun/rocket | 1956 | 304 | 2.1 | SAN11 | - | ❌ | file = B-13L 122 mm pod; is UB-16 S-5 57 mm pod |
| B32.JT | **UV-32-57 HE** | Gun/rocket | 1956 | 582 | 2.1 | SAN11 | - | ✅ |  |
| B8.JT | **UB-8M AP** | Gun/rocket | 1956 | 851 | 2.13 | SAN11 | - | ✅ |  |
| BK27.JT | **Mauser BK27** | Gun/rocket | 1956 | 1 | 3.2 | BULLET | - | ✅ |  |
| BM21.JT | **BM-21 MLR** | Gun/rocket | 1964 | 1 | 12 | SAN11 | - | ✅ |  |
| BMP2.JT | **MK-83 Slick** | Bomb | 1956 | 1014 | 3.28 | MK83 | - | ❌ | file = BMP-2 vehicle gun; is MK-83 bomb |
| BR3X12.JT | **Browning .303 Mk II x12** | Gun/rocket | 1937 | 0 | 3.28 | BULLET | - | ✅ |  |
| BR303X2.JT | **Browning .303 Mk II x2** | Gun/rocket | 1937 | 0 | 3.28 | BULLET | - | ✅ |  |
| BR303X4.JT | **Browning .303 Mk II x4** | Gun/rocket | 1937 | 0 | 3.28 | BULLET | - | ✅ |  |
| BR303X6.JT | **Browning .303 Mk II x6** | Gun/rocket | 1937 | 0 | 3.28 | BULLET | - | ✅ |  |
| BR303X8.JT | **Browning .303 Mk II x8** | Gun/rocket | 1937 | 0 | 3.28 | BULLET | - | ✅ |  |
| BTR80.JT | **M60D 7.62mm MG** | Gun/rocket | 1956 | 0 | 0.9 | BULLET | - | ❌ | file = BTR-80 vehicle gun; is M60D 7.62 mm MG |
| CBU87.JT | **RBK-500U-PTAB** | Air-to-ground | 1956 | 1146 | 8.1 | RBK5 | - | ❌ | file = CBU-87; is RBK-500U PTAB (Soviet) |
| CBU89.JT | **CBU-97 SFW** | Air-to-ground | 1956 | 927 | 10 | MK81 | - | ❌ | file = CBU-89 Gator; is CBU-97 SFW (factory too) |
| C_105.JT | **M-102 105mm Howitzer** | Gun/rocket IR/TV | 1956 | 55 | 10 | BULLET | - | ✅ |  |
| C_25.JT | **M230 Chain Gun** | Gun/rocket laser | 1956 | 1 | 3.28 | TRACER | - | ≈ | 25 mm -> M230 chain gun (30 mm) |
| C_40.JT | **N-37 37mm** | Gun/rocket | 1956 | 1 | 3.2 | TRACER | - | ❌ | file = 40 mm cannon; is N-37 37 mm |
| DEFA.JT | **DEFA 30mm** | Gun/rocket | 1956 | 1 | 3.28 | BULLET | - | ✅ |  |
| DERB.JT | **Derby** | Air-to-air radar | 2003 | 260 | 30.9 | SIDEP | - | ✅ |  |
| FAB1000.JT | **FAB-1000** | Bomb (Sov) | 1956 | 2272 | 10 | F1000 | - | ✅ |  |
| FAB250.JT | **FAB-250** | Bomb (Sov) | 1956 | 550 | 10 | F250 | - | ✅ |  |
| FAB2X2.JT | **FAB-250 x2** | Bomb (Sov) | 1956 | 1200 | 10 | F250 | - | ✅ |  |
| FAB500.JT | **FAB-500** | Bomb (Sov) | 1956 | 1093 | 10 | F500 | - | ✅ |  |
| FIM92.JT | **FIM-92A Stinger x2** | Gun/rocket IR/TV | 1983 | 70 | 4 | STGR | - | ✅ |  |
| GAU12.JT | **GAU-12/U Equaliser** | Gun/rocket | 1956 | 1 | 3.2 | TRACER | - | ✅ |  |
| GAU13.JT | **GBU-39/B SBD x4** | Air-to-ground IR/TV | 1991 | 1172 | 75 | RLDM | - | ❌ | file = GAU-13 30 mm pod; is GBU-39 SDB x4 |
| GAU8.JT | **GAU-8/A Avenger** | Gun/rocket | 1956 | 1 | 3.2 | TRACER | - | ✅ |  |
| GBU10.JT | **GBU-16 Paveway II** | Air-to-ground laser | 1968 | 999 | 8 | PAVE | - | ❌ | file = GBU-10 2000 lb; is GBU-16 1000 lb |
| GBU10A.JT | **GBU-10A Paveway I** | Air-to-ground laser | 1956 | 2081 | 7.2 | PAVE | - | ✅ |  |
| GBU28.JT | **GBU-28C/B** | Air-to-ground IR/TV | 1991 | 4637 | 8 | GB28 | - | ✅ |  |
| GBU29.JT | **GBU-31 JDAM** | Air-to-ground IR/TV | 1991 | 2085 | 15 | MK84 | - | ≈ | GBU-31 JDAM 2000 lb |
| GBU29P.JT | **AIM-132A ASRAAM** | Air-to-air IR/TV | 2002 | 191 | 12 | AM9X | - | ❌ | file = GBU-29/P JDAM; is AIM-132 ASRAAM AAM |
| GBU30.JT | **GBU-32 JDAM** | Air-to-ground IR/TV | 1991 | 1032 | 15 | MK83 | - | ≈ | GBU-32 JDAM 1000 lb |
| GSH23.JT | **UPK-23 23mm** | Gun/rocket | 1956 | 551 | 3.28 | BULLET | - | ≈ | UPK-23 23 mm gun pod (551 lb) |
| GSH30.JT | **M61A1 Vulcan** | Gun/rocket | 1956 | 1 | 3.2 | STARS | - | ❌ | file = GSh-30 30 mm; is M61A1 Vulcan 20 mm |
| GSH301.JT | **GSh-301** | Gun/rocket laser | 1956 | 2 | 6.5 | BULLET | - | ✅ |  |
| GSH6_23.JT | **GSh-6-23 23mm** | Gun/rocket | 1956 | 1 | 3.28 | BULLET | - | ✅ |  |
| GSH6_30.JT | **Kh-35 Kayak** | Anti-ship radar | 1983 | 1058 | 70 | HARPN | - | ❌ | file = GSh-6-30 gun; is Kh-35 anti-ship missile |
| HISPX1.JT | **Hispano 20mm** | Gun/rocket | 1940 | 1 | 3.28 | TRACER | - | ✅ |  |
| HISPX2.JT | **Hispano 20mm x2** | Gun/rocket | 1940 | 1 | 3.28 | TRACER | - | ✅ |  |
| HISPX4.JT | **Hispano 20mm x4** | Gun/rocket | 1940 | 1 | 3.28 | TRACER | - | ✅ |  |
| HO103X2.JT | **Ho-103 12.7mm x2** | Gun/rocket | 1941 | 0 | 3.28 | BULLET | - | ✅ |  |
| HO103X4.JT | **Ho-103 12.7mm x4** | Gun/rocket | 1941 | 0 | 3.28 | BULLET | - | ✅ |  |
| HO203X1.JT | **Ho-203 37mm** | Gun/rocket | 1944 | 1 | 3.28 | TRACER | - | ✅ |  |
| HO5X2.JT | **Ho-5 20mm x2** | Gun/rocket | 1943 | 1 | 3.28 | TRACER | - | ✅ |  |
| HQ2J.JT | **HQ-2J/SA-2F Guideline** | Gun/rocket radar | 1965 | 1 | 38 | HQ2J | - | ✅ |  |
| HQ61.JT | **Kh-31P Krypton** | Air-to-ground anti-rad | 1990 | 1323 | 81 | GOBLET | - | ❌ | file = HQ-61 SAM; is Kh-31P anti-radiation |
| HVAR.JT | **HVAR 5-inch rocket** | Gun/rocket | 1944 | 140 | 4 | SAN11 | - | ✅ |  |
| IRIST.JT | **IRIS-T** | Air-to-air IR/TV | 2000 | 194 | 16 | MICA | - | ✅ |  |
| KAB50.JT | **KAB-500L** | Air-to-ground laser | 1956 | 1177 | 7.6 | PAVE | - | ✅ |  |
| KS12.JT | **KS-12 85mm AAA** | Gun/rocket | 1956 | 1 | 16.4 | TRACER | - | ✅ |  |
| KS19.JT | **KS-19 100mm AAA** | Gun/rocket radar | 1956 | 1 | 16.4 | TRACER | - | ✅ |  |
| LAU10.JT | **LAU-10 Zuni** | Gun/rocket | 1956 | 503 | 4.8 | SAN11 | - | ✅ |  |
| LAU61.JT | **LAU-61 Hydra** | Gun/rocket | 1956 | 660 | 3.2 | SAN11 | - | ✅ |  |
| M1.JT | **120mm Main Gun** | Gun/rocket laser | 1956 | 55 | 4.8 | TRACER | - | ✅ |  |
| M109.JT | **155mm Howitzer** | Gun/rocket radar | 1956 | 98 | 19.6 | TRACER | - | ✅ |  |
| M113.JT | **Kh-22 Kitchen** | Air-to-ground radar | 1962 | 13007 | 248.8 | SCDM | - | ❌ | file = M113 vehicle gun; is Kh-22 Kitchen |
| M163.JT | **BLU-32 Napalm** | Air-to-ground | 1956 | 500 | 8.2 | RBK2 | - | ❌ | file = M163 VADS; is BLU-32 napalm |
| M1919X1.JT | **Browning .30 AN/M2** | Gun/rocket | 1939 | 0 | 3.28 | BULLET | - | ✅ |  |
| M1919X2.JT | **Browning .30 AN/M2 x2** | Gun/rocket | 1939 | 0 | 3.28 | BULLET | - | ✅ |  |
| M1939.JT | **L-60 40mm Bofers** | Gun/rocket laser | 1956 | 1 | 3.9 | BULLET | - | ❌ | file = M1939 37 mm; is L-60 40 mm Bofors (37 mm = A_M1939.JT) |
| M2.JT | **BLU-107 Durandal x3** | Air-to-ground | 1956 | 1323 | 10 | DURAN | - | ❌ | file = M2 (.50 / Bradley); is BLU-107 Durandal x3 |
| M2_50X1.JT | **Browning .50 AN/M2** | Gun/rocket | 1933 | 0 | 3.28 | BULLET | - | ✅ |  |
| M2_50X2.JT | **Browning .50 AN/M2 x2** | Gun/rocket | 1933 | 0 | 3.28 | BULLET | - | ✅ |  |
| M2_50X4.JT | **Browning .50 AN/M2 x4** | Gun/rocket | 1933 | 0 | 3.28 | BULLET | - | ✅ |  |
| M2_50X6.JT | **Browning .50 AN/M2 x6** | Gun/rocket | 1933 | 0 | 3.28 | BULLET | - | ✅ |  |
| M2_50X8.JT | **Browning .50 AN/M2 x8** | Gun/rocket | 1933 | 0 | 3.28 | BULLET | - | ✅ |  |
| M4_37X1.JT | **M4 37mm cannon** | Gun/rocket | 1941 | 1 | 3.28 | TRACER | - | ✅ |  |
| M61.JT | **M61A1 Vulcan** | Gun/rocket | 1956 | 1 | 3.2 | TRACER | - | ✅ |  |
| MG131X1.JT | **MG 131 13mm** | Gun/rocket | 1940 | 0 | 3.28 | BULLET | - | ✅ |  |
| MG131X2.JT | **MG 131 13mm x2** | Gun/rocket | 1940 | 0 | 3.28 | BULLET | - | ✅ |  |
| MG151X1.JT | **MG 151/20 20mm** | Gun/rocket | 1941 | 1 | 3.28 | TRACER | - | ✅ |  |
| MG151X2.JT | **MG 151/20 20mm x2** | Gun/rocket | 1941 | 1 | 3.28 | TRACER | - | ✅ |  |
| MG151X4.JT | **MG 151/20 20mm x4** | Gun/rocket | 1941 | 1 | 3.28 | TRACER | - | ✅ |  |
| MG15X1.JT | **MG 15 7.92mm flexible** | Gun/rocket | 1936 | 0 | 3.28 | BULLET | - | ✅ |  |
| MG17X2.JT | **MG 17 7.92mm x2** | Gun/rocket | 1936 | 0 | 3.28 | BULLET | - | ✅ |  |
| MG17X4.JT | **MG 17 7.92mm x4** | Gun/rocket | 1936 | 0 | 3.28 | BULLET | - | ✅ |  |
| MG81X1.JT | **MG 81 7.92mm** | Gun/rocket | 1940 | 0 | 3.28 | BULLET | - | ✅ |  |
| MG81X2.JT | **MG 81 7.92mm x2** | Gun/rocket | 1940 | 0 | 3.28 | BULLET | - | ✅ |  |
| MGFFX1.JT | **MG FF/M 20mm** | Gun/rocket | 1940 | 1 | 3.28 | TRACER | - | ✅ |  |
| MGFFX2.JT | **MG FF/M 20mm x2** | Gun/rocket | 1940 | 1 | 3.28 | TRACER | - | ✅ |  |
| MICA.JT | **Mica EM** | Air-to-air radar | 2003 | 242 | 32 | MICA | - | ✅ |  |
| MIM14B.JT | **MIM-14B Nike Hercules** | Air-to-ground radar | 1956 | 1 | 76.8 | HQ2J | - | ✅ |  |
| MIM23.JT | **AIM-23C Sedjil** | Gun/rocket radar | 1958 | 1400 | 48 | PHENX | - | ≈ | HAWK -> AIM-23C Sedjil (air-launched HAWK) |
| MIS.JT | **9K38 Grouse x2** | Air-to-air IR/TV | 1983 | 78 | 4 | MIS | - | ❌ | file = Mistral; is 9K38 Igla x2 |
| MK103X1.JT | **MK 103 30mm** | Gun/rocket | 1944 | 1 | 3.28 | TRACER | - | ✅ |  |
| MK108X2.JT | **MK 108 30mm x2** | Gun/rocket | 1943 | 1 | 3.28 | TRACER | - | ✅ |  |
| MK108X4.JT | **MK 108 30mm x4** | Gun/rocket | 1943 | 1 | 3.28 | TRACER | - | ✅ |  |
| MK12.JT | **AIM-120D AMRAAM** | Air-to-air radar | 2008 | 346 | 78 | AMRAM | - | ❌ | file = Mk 12 20 mm gun; is AIM-120D AAM |
| MK13.JT | **Mk-13 Aerial Torpedo (WWII)** | Air-to-ground IR/TV | 1935 | 2216 | 3 | TORP | - | ✅ |  |
| MK14.JT | **Mk-14 Torpedo (WWII)** | Gun/rocket | 1931 | 3280 | 2.4 | TORP | - | ✅ |  |
| MK20.JT | **Mk 20 Rockeye II** | Air-to-ground | 1968 | 490 | 8.2 | MK20 | - | ✅ |  |
| MK46.JT | **Mk-46 Torpedo** | Air-to-ground IR/TV | 1956 | 518 | 6.8 | TORP | - | ≈ | Mk-46 torpedo is right, but modern (1960s+) and STARS shape |
| MK82.JT | **Mk-82 Slick** | Bomb | 1956 | 531 | 10 | MK82 | - | ✅ |  |
| MK82AIR.JT | **Mk-82 Slick x6** | Bomb | 1956 | 3412 | 10 | MK82 | - | ≈ | Mk-82 x6 rack |
| MK82HD.JT | **Mk-82 Slick x3** | Bomb | 1956 | 1692 | 10 | MK82 | - | ❌ | file = Mk-82 Snakeye; is Mk-82 slick x3 |
| MK82P.JT | **SA-12A Gladiator** | Air-to-ground radar | 1977 | 1 | 80 | SCDM | - | ❌ | file = Mk-82HD 6-pack; is SA-12A Gladiator SAM |
| MK82P3.JT | **Meteor BVRAAM** | Air-to-air radar | 2004 | 352 | 85 | AMRAM | - | ❌ | file = Mk-82 3-pack; is Meteor AAM |
| MK82X2.JT | **Mk-82 Slick x2** | Bomb | 1956 | 1161 | 10 | MK82 | - | ✅ |  |
| MK84.JT | **Mk-84 Slick** | Bomb | 1956 | 1970 | 10 | MK84 | - | ✅ |  |
| NR23.JT | **NR-23 23mm** | Gun/rocket | 1956 | 1 | 3.28 | BULLET | - | ✅ |  |
| PAVEWA3.JT | **GBU-24A/B BLU-109** | Air-to-ground laser | 1991 | 2350 | 10.8 | GB27 | - | ≈ | GBU-24A/B Paveway III |
| PAVEWAY.JT | **GBU-12D Paveway II** | Air-to-ground laser | 1968 | 611 | 8 | PAVE | - | ✅ |  |
| PHALANX.JT | **Mk 15 Phalanx** | Gun/rocket | 1956 | 1 | 3.2 | MOON | - | ✅ |  |
| PL10.JT | **Brimstone x3** | Air-to-ground IR/TV | 1985 | 330 | 16.8 | SWNGR | - | ❌ | file = PL-10; is Brimstone x3 |
| PL12.JT | **PL-12** | Air-to-air radar | 2006 | 397 | 56 | SPARW | - | ✅ |  |
| PL7.JT | **PL-5B** | Air-to-air IR/TV | 1982 | 187 | 8.4 | SIDEB | - | ❌ | file = PL-7; is PL-5B |
| PL8.JT | **Python 3** | Air-to-air IR/TV | 1980 | 265 | 8 | PL8 | - | ≈ | Python 3 (= PL-8, same missile) |
| PLACE4.JT | **SA-21A Growler S-400 40N6** | Air-to-ground radar | 1956 | 1 | 324 | KIKBK | - | ❌ | placeholder name; is SA-21 S-400 40N6 SAM |
| PYTHON4.JT | **Python 4** | Air-to-air IR/TV | 1983 | 233 | 11.2 | SIDEP | - | ✅ |  |
| R440.JT | **Mk 20 Rockeye II x3** | Air-to-ground | 1968 | 1569 | 8.2 | MK20 | - | ❌ | file = R-440 Crotale SAM; is Mk 20 Rockeye x3 |
| R4M.JT | **R4M Orkan rocket** | Gun/rocket | 1945 | 8 | 2 | SAN11 | - | ✅ |  |
| R530.JT | **Super 530D** | Air-to-air radar | 1963 | 595 | 24.8 | M53 | - | ✅ |  |
| R550.JT | **R.550 Magic 2** | Air-to-air IR/TV | 1975 | 196 | 5.2 | M55 | - | ✅ |  |
| RBK250.JT | **NR-30 30mm** | Gun/rocket | 1956 | 1 | 3.28 | BULLET | - | ❌ | file = RBK-250 cluster; is NR-30 30 mm gun |
| RBK500.JT | **FAB-100 x6** | Bomb | 1956 | 1423 | 10 | MK81 | - | ❌ | file = RBK-500 cluster; is FAB-100 x6 |
| ROLAND.JT | **RIM-7 Sea Sparrow** | Gun/rocket radar | 1956 | 1 | 30 | SPAR | - | ❌ | file = Roland SAM; is RIM-7 Sea Sparrow |
| RP3.JT | **RP-3 60 lb rocket** | Gun/rocket | 1942 | 104 | 3 | SAN11 | - | ✅ |  |
| RS82.JT | **RS-82 rocket** | Gun/rocket | 1937 | 15 | 3 | SAN11 | - | ✅ |  |
| SA13.JT | **APKWS II** | Air-to-ground laser | 1956 | 660 | 3.4 | SAN11 | - | ❌ | file = SA-13 Gopher SAM; is APKWS II rocket |
| SA14.JT | **NCADE** | Air-to-air radar | 1991 | 318 | 64.8 | AMRAM | - | ❌ | file = SA-14 Gremlin SAM; is NCADE AAM |
| SA15.JT | **KAB-500S** | Air-to-ground IR/TV | 1956 | 1177 | 7.6 | PAVE | - | ❌ | file = SA-15 Gauntlet; is KAB-500S bomb (SA-15 = SEA_SPAR.JT) |
| SA16.JT | **GBU-12D x2** | Air-to-ground laser | 1968 | 1322 | 8 | PAVE | - | ❌ | file = SA-16 Gimlet; is GBU-12D x2 |
| SA19.JT | **9M311 Grison** | Air-to-ground radar | 1956 | 93 | 9.6 | SA19 | - | ✅ |  |
| SA2A.JT | **SA-2 Guideline** | Gun/rocket radar | 1956 | 1 | 38 | GUIDE | - | ✅ |  |
| SA3.JT | **SA-3 Goa** | Gun/rocket radar | 1965 | 1 | 22 | KERRY | - | ✅ |  |
| SA5.JT | **SA-5A Gammon** | Gun/rocket radar | 1956 | 1 | 242 | AMOS | - | ✅ |  |
| SA6.JT | **SA-6 Gainful** | Gun/rocket radar | 1967 | 1 | 16.8 | GAIN | - | ✅ |  |
| SA7.JT | **9M32M Grail x2** | Gun/rocket IR/TV | 1968 | 44 | 3.2 | GRAIL | - | ✅ |  |
| SA9.JT | **KAB-1500L** | Air-to-ground laser | 1956 | 3440 | 7.6 | PAVE | - | ❌ | file = SA-9 Gaskin; is KAB-1500L bomb |
| SAN11.JT | **Mk 20 Rockeye II x6** | Air-to-ground | 1968 | 3166 | 8.2 | MK20 | - | ❌ | file = SA-N-11; is Mk 20 Rockeye x6 |
| SAN3.JT | **Kh-25ML Karen** | Air-to-ground laser | 1975 | 661 | 12.4 | KERRY | - | ❌ | file = SA-N-3 Goblet; is Kh-25ML |
| SAN4.JT | **SA-8 Gecko** | Gun/rocket radar | 1969 | 1 | 12.9 | GECKO | - | ✅ |  |
| SAN5.JT | **Kh-31A Krypton** | Air-to-ground radar | 1990 | 1345 | 37.2 | GOBLET | - | ❌ | file = SA-N-5 Grail; is Kh-31A |
| SAN7.JT | **SA-11 Gadfly** | Gun/rocket radar | 1979 | 1 | 19 | GAD | - | ✅ |  |
| SAN8.JT | **AGM-78B Standard** | Air-to-ground anti-rad | 1968 | 1356 | 48.8 | GAIN | - | ❌ | file = SA-N-8 Gremlin; is AGM-78B Standard ARM |
| SAN9.JT | **YJ-82K Saccade** | Anti-ship radar | 1983 | 1345 | 64.8 | SLAM | - | ❌ | file = SA-N-9 Klinok; is YJ-82K |
| SEA_SPAR.JT | **SA-15 Gauntlet** | Air-to-ground radar | 1988 | 1 | 14 | GAUNT | - | ❌ | file = Sea Sparrow; is SA-15 Gauntlet (Sea Sparrow = ROLAND.JT) |
| SHKASX2.JT | **ShKAS 7.62mm x2** | Gun/rocket | 1934 | 0 | 3.28 | BULLET | - | ✅ |  |
| SHVAKX1.JT | **ShVAK 20mm** | Gun/rocket | 1941 | 1 | 3.28 | TRACER | - | ✅ |  |
| SHVAKX2.JT | **ShVAK 20mm x2** | Gun/rocket | 1941 | 1 | 3.28 | TRACER | - | ✅ |  |
| SMLARMS.JT | **AGM-71A TOW x4** | Air-to-ground | 1970 | 430 | 1.7 | SWATR | - | ❌ | file = small-arms fire; is AGM-71A TOW x4 |
| SSN9.JT | **AGM-86C CALCM** | Air-to-ground radar | 1958 | 3250 | 600 | KIKBK | - | ❌ | file = SS-N-9; is AGM-86C CALCM |
| SUU130.JT | **SUU-130 Smoke** | Bomb | 1956 | 255 | 3.2 | SMOKE | - | ✅ |  |
| SUU130G.JT | **SUU-130 Grey** | Bomb | 1956 | 255 | 3.2 | SMOKE | - | ✅ |  |
| SUU16.JT | **SUU-23/A Vulcan** | Gun/rocket | 1956 | 1720 | 3.2 | TRACER | - | ≈ | SUU-23/A 20 mm gun pod |
| T12_4.JT | **M3 .50 cal MG** | Gun/rocket | 1956 | 0 | 3.28 | BULLET | - | ✅ |  |
| T20_1.JT | **Kh-38M** | Air-to-ground IR/TV | 2008 | 728 | 35 | HARPN | - | ❌ | file = 20 mm turret; is Kh-38M missile |
| T23_1.JT | **SA-20A Triumf S-300PMU-2 48N6D** | Air-to-ground radar | 1956 | 1 | 114 | KIKBK | - | ❌ | file = 23 mm turret; is SA-20A S-300PMU-2 SAM |
| T30_1.JT | **GAU-2B/A Minigun** | Gun/rocket | 1956 | 0 | 3.28 | TRACER | - | ❌ | file = 30 mm turret; is GAU-2B/A 7.62 mm Minigun (use as .30 cal MG) |
| T5_30X4.JT | **Type 5 30mm x4** | Gun/rocket | 1945 | 1 | 3.28 | TRACER | - | ✅ |  |
| T72.JT | **Kh-61 Yakhont** | Air-to-ground radar | 1978 | 5513 | 180 | KIKBK | - | ❌ | file = T-72 tank gun; is Kh-61 Yakhont |
| T92X1.JT | **Type 92 7.7mm flexible** | Gun/rocket | 1932 | 0 | 3.28 | BULLET | - | ✅ |  |
| T97X2.JT | **Type 97 7.7mm x2** | Gun/rocket | 1937 | 0 | 3.28 | BULLET | - | ✅ |  |
| T992X2.JT | **Type 99-2 20mm x2** | Gun/rocket | 1942 | 1 | 3.28 | TRACER | - | ✅ |  |
| T992X4.JT | **Type 99-2 20mm x4** | Gun/rocket | 1942 | 1 | 3.28 | TRACER | - | ✅ |  |
| T99X1.JT | **Type 99-1 20mm** | Gun/rocket | 1939 | 1 | 3.28 | TRACER | - | ✅ |  |
| T99X2.JT | **Type 99-1 20mm x2** | Gun/rocket | 1939 | 1 | 3.28 | TRACER | - | ✅ |  |
| UBSX1.JT | **Berezin UBS 12.7mm** | Gun/rocket | 1941 | 0 | 3.28 | BULLET | - | ✅ |  |
| UBSX2.JT | **Berezin UBS 12.7mm x2** | Gun/rocket | 1941 | 0 | 3.28 | BULLET | - | ✅ |  |
| VYA23X2.JT | **VYa-23 23mm x2** | Gun/rocket | 1941 | 1 | 3.28 | TRACER | - | ✅ |  |
| YJ6.JT | **YJ-6 Kraken** | Air-to-ground radar | 1962 | 6589 | 74.8 | SCDM | - | ✅ |  |
| ZSU23.JT | **AZP-23** | Gun/rocket radar | 1956 | 1 | 9.6 | TRACER | - | ≈ | AZP-23 23 mm (Shilka gun) |
| ZSU57.JT | **ZSU-57** | Gun/rocket | 1956 | 1 | 9.84 | TRACER | - | ✅ |  |
| \~BLDR.JT | **B61 Mod-10** | Bomb | 1956 | 719 | 3.28 | MK82A | - | ❌ | joke Boulder; is B61 nuclear bomb |
| \~MOOSE.JT | **Kh-20M Kangaroo** | Air-to-ground | 1986 | 24250 | 204 | SU7 | - | ❌ | joke Moose; is Kh-20M Kangaroo |
| \~MOTHB.JT | **Moth Balls** | Air-to-air | 1956 | 6 | 8.2 | MOTHB | - | ✅ |  |
| \~VOMIT.JT | **Vomit** | Gun/rocket | 1956 | 1 | 3.28 | VOM | - | ✅ |  |


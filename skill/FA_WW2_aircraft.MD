# 二戰飛機製作規則（WWII aircraft build rules）

Kuoyi 2026-12-10 定的標準規則：**以後每一架二戰機都照這份做**。
來源：氣冷 A6M2b 零戰 21 型（ZERO21）、F6F-3/5 Hellcat（F6F）、液冷 Bf 109F-4/Trop（BF109F4）、四發轟炸機 B-17G（B17）。
其他通用規則在 `SH_edit_note.MD`、`FA_skin_retexture.MD`、`FA_flight_model.MD` 第 10 節，這裡只整理二戰機會碰到的部分並給出入口。

---

## 1. Kuoyi 的七條心得（2026-12-10，原話整理）

| # | 規則 | 範例 / 做法 |
|---|---|---|
| 1 | **主翼尖端不能凹凸不平**。直線收尾的翼尖（F6F）收成一個平面；橢圓收尾的翼尖（很多機型）也要保持表面平順，尤其是尖端。 | F6F 平面翼尖；BF109F4_13 用 Kuoyi 手調的 _11 翼尖 loft（`bf109.py` BF_TIP=k11）。**零戰尾翼的改法不能用在主翼尖端**（BF109F4_12 被退回）。 |
| 2 | **水平尾翼用兩面一片（零厚度雙面板）**，像 F6F、B-17。零戰那樣做出厚度反而呆笨。 | 雙面板：`bf109.py` `fan_plate()`（BF109F4_3）。等厚 slab 只在 Kuoyi 要求時用（`slab()`、BF_TAIL=slab）。 |
| 3 | **曲線疊不上、出現凹凸時，把環狀結構（機身環或主翼環）往前或往後移一些**，調整兩環之間的連線，讓它盡量貼合真機外形曲線。 | 先移環，不要先加點。BF109F4_10 機身環 s 27.0/27.6 對齊鉸鏈面；B-17 機背/垂尾曲線用 5～6 點以上（`b17_fin.py` 17 點）。 |
| 4 | 以上 1～3 的問題來源：**二戰機小，能用的座標空間少**（10 單位/公尺時，一個零戰翼尖只有十幾個整數點）。 | 規劃點時以整數單位思考；小東西（半徑 < 1）會被四捨五入消失（`poly()` 取整數）。 |
| 5 | **貼圖貼滿 + 依 Kuoyi 給的線圖放上部分蒙皮線**，這樣即使完全重畫的新機也不會像一團黏土。 | 平面投影重貼（「貼圖重製」）見 `FA_skin_retexture.MD`；程式 `tools/shgen/a6m/zero_paint.py`（ZERO21_2/_3/_5）。 |
| 6 | **所有可動翼面在平飛（靜止姿態）時都用固定畫法**（機身座標、共用頂點、不經 C4）。 | `SH_edit_note.MD`「可動零件一定要靜止時固定畫」；`tools/shgen/stable_part/stable_part.py`、`fold_static.py`。 |
| 7 | **加上時代特色標誌**：日本日之丸紅圓、黃色識別帶（如 RC5 的黃條）等。**拿掉 FA 的通用國徽貼圖（E0 insignia 面）**，直接畫那個時代的國家徽誌，例如德國鐵十字（Balkenkreuz）。 | 零戰：`hino.py` 日之丸（真圓、畫在平面 UV 區塊上），KIN 的 E0 國徽面拿掉；Bf 109：黃機鼻/翼尖/方向舵、白帶、鐵十字。 |

---

## 2. 一定要一起遵守的既有規則（二戰機相關）

### 2.1 形狀
- **疊圖法**（overlay）：把 SH 的俯視/側視縮放到 Kuoyi 的三面圖，紅線 = 新、藍線 = 舊，交件時附 overlay 圖。比例 **10 SH 單位 / 公尺**（F-14 基準）。
  工具：`tools/shgen/bf109/bf109_overlay.py`、`tools/shgen/b17/b17_overlay.py`、`tools/shgen/a6m/base/ovl_a6m.py`。
- **選基底**：外形相近就 morph 原廠 SH（ALZ/KIN → F6F/零戰，A47 → B-17）；差太多就整個產生（F51 → Bf 109，產生器 `bf109.py` 用 U-2/太空梭管線）。
  B-17 的經驗：**一次只改一件事**（先加兩具引擎，再改外形……），每版都讓 Kuoyi 進遊戲看。
- **Kuoyi 手改過的檔就是新基底**：把他的頂點移動收進產生器（`EDITS_N` / `PART_EDITS_N`，用四捨五入後的位置比對），再清理（`drop_flat` 去掉零面積面和折返角）。
- 翼根、機腹、座艙罩與機身接縫**從下方看**要封好（Bf 109 `belly panel`、零戰 `root_fill()`、B-17 翼根落在機身截面上）。

### 2.2 可動零件
- **靜止時固定畫**（規則 6）：中立的副翼/升降舵/方向舵、展開和折起的折翼、收好的尾鉤，每個停住的姿態都固定畫；只有動作中才走 C4。一開始就做進產生器。
- **舵面邊緣蓋板**（cap rule）：舵面邊緣接到機身輪廓的地方（方向舵頂、升降舵尖），加 2 單位寬的固定雙面薄板，舵面邊緣縮進蓋板 1 單位（`tools/shgen/m33/m33.py` fin_cap；BF109F4_10）。
- **副翼/襟翼照真機分**：B-17 內側是開縫/分裂式襟翼、外側是副翼（襟翼放下時副翼不能跟著垂，`b17_flap.py`）；F6F 折疊段沒有副翼、襟翼只放後半弦（`half_flaps()`）。
- 方向檢查：玩家搖桿 + AI 依 G / 滾轉率（F22_33 規則）；用 `tools/shgen/f6f/emu.py` 驗證。

### 2.3 螺旋槳、起落架、座艙
- **真的槳葉**，槳葉數照真機，沒動力時停住，轉快才換回模糊圓盤（`tools/shgen/rotor_stop.py`，`SH_edit_note.MD` 第 22 節）。
  螺旋槳機的「有動力」= 在空中、或活著且（油門 ≥ 20 % 或在滑行），不是 3 %（F6F_5：慢車推力 ≥ 3 %，槳永遠不停）。
- 3D 起落架 + 會轉的輪子；後三點機要確認**主輪和尾輪都著地**（PT PLANE[65] 停機仰角，B-17 TAIL_SINK、F6F 尾鉤放下 20°）。
- **座艙**：沿用原模型（donor）的透明座艙罩 + 飛行員面和貼圖；原模型沒有就借 F-104 的（KITE_2 法）。單座機要刪掉後座飛行員/地板/天線柱（F6F、Bf 109）。

### 2.4 貼圖
- 「貼圖重製」= `FA_skin_retexture.MD` 的方法。**PIC 高度 ≤ 1024 列**（FA.EXE 0x55C070 只有 1024 個列指標；ZERO21_3 的 1043 列放下起落架時當機）。
  區塊在第 255 列以下要用 u16 UV；機身日之丸區塊要放在 v < 256（u8 UV 時）。
- 紅色用 177/176（179 在遊戲裡偏橘）。FA 用**全域調色盤**，不是 PIC 內嵌的（B-17 橄欖綠 0x69、灰 0x97）。
- 沒有指定就不加尾翼文字。

### 2.5 飛行模型（PT）
- **降落感 = 低速機規則**：保留真實失速速度，PLANE[31] = 0.3 × Vs（1.3 Vs 開始下沉）。`node tools/shgen/env_land_feel.cjs in.PT out.PT slow`（`FA_flight_model.MD` 10.3）。不要套高速機的 287 fps，否則彈射器（上限 293 fps）帶不起來。
- PLANE[2]/[3] 必須等於第一/最後一個包線區塊的 G。
- 機型個性用包線做：零戰「低速靈活、高速笨重」= 高速段 G 上限壓低（`zero21_fm.cjs`）；Bf 109「俯衝-爬升（B&Z）」= 1G 包線最大值設成俯衝極速，阻力 Cd 決定平飛極速（`bf109_fm.cjs`）。F6F 參考 `f6f5_pt.cjs`。FA 的滾轉率不能隨速度變。

### 2.6 外掛
- **STANDING RULE（Kuoyi 2026-12-11）：PT 掛任何武器前先查 [`FA_JT_weapons.MD`](FA_JT_weapons.MD)（JT 檔名 → 真實武器對照表）**，以 JT 內的 `ot_names` 為準，不要看檔名猜。二戰機可用的 JT 在該檔第 1 節。
- 掛點以 **Kuoyi 自己改的 PT 為準**，SH 照 PT 掛點畫（F6F_13、ZERO21_6、BF109F4_18）。
- 外掛要**貼齊機身/機翼**：派龍架只要半高或不要（`RACK_SCALE 0.5`），炸彈繞軸轉 45°（`BOMB_ROLL`），外掛頂 = 機身頂，不能有縫。
- 折翼上的外掛折起時也要畫，不能穿過內翼（F6F_12/13，火箭莢隨折翼往後滑）。
- 放下起落架時檢查翼下外掛有沒有撞到主輪（Bf 109 x 15 的掛點就在主輪旁）。

### 2.7 檔案與交件
- 檔名 DOS 8.3（含 `_N`、`_S` 後綴，基底名要短）。
- 每版加 `_N`（ZERO21_5.SH、_ZERO21_5.PIC、ZERO21_5.PT），同資料夾放一份正式名稱的最新版；檔案內部的名稱一律用正式名稱。
- **扭面當機修正（sh_crashfix）預設關閉**，只有 Kuoyi 要求才套。
- 交到裝置 `C:\Temp\FAoutput\<機型>`，md5 核對。

---

## 3. 交件前檢查清單

**一鍵檢查（2026-12-10）**：`python3 tools/shgen/ww2/ww2_check.py X_N.SH _X_N.PIC X_N.PT [--orig 固定畫之前的.SH] [--png 最差視角.png]`
一次跑完下表大部分項目（8.3 檔名、SH 大小與貼圖名、PIC 列數、PT G 值範圍 / 降落感 / shape 名、FA 解譯器執行、
共用頂點槽、凹面 / 零面積、遮擋、破洞、網頁編輯器讀檔、靜止零件），有 FAIL 時結束碼 1。交件訊息附上結果。
說明在 `tools/shgen/ww2/README.md`。B17_21 的多機長條問題會被「slots」抓到（B17_22 通過）。

| 檢查 | 工具 | 標準 |
|---|---|---|
| 凹多邊形（FA 填色器會當機） | `tools/shgen/a6m/concave_check.py`（或 `f6f/`） | 0（或不多於原廠） |
| 透光破洞 | `tools/shgen/a6m/holes3d.py SH STATE_JSON` | 只剩誤判 |
| 畫面順序（FA 沒有 z-buffer） | `tools/shgen/a6m/zcmp.py`（畫家演算法 vs z-buffer，多視角） | 不比前一版差 |
| 靜止零件沒跑掉 | `tools/shgen/stable_part/verify.cjs`、`verify_fold.cjs` | 0 bad |
| 多架同型機 | 遊戲/模擬器裡放好幾架 | 沒有長條面（見建議 2） |
| PIC 列數 / SH 大小 / 頂點數 | — | ≤ 1024 列、< 65536 B、頂點 ≤ 880（安全值） |
| 起落架放下狀態 | emu：`_PLgearDown 1` 且 `_PLgearPos 0` | 輪子著地、外掛不撞輪 |

---

## 4. 建議（從零戰 / F6F / Bf 109 / B-17 的過程整理）

1. **手改後一定重跑畫面順序和破洞檢查**。Kuoyi 手改頂點後常出現扭面（BF109F4_5：12 個四邊形扭 25～45°）、零面積三角形、玻璃穿過機身。把手改收進產生器時：扭面拆兩個三角形、零面積和折返角刪掉（`drop_flat`）、再跑 zcmp。
2. **共用頂點槽要每個區塊自己載入**（B17_21 教訓）：某個畫面區塊用到只在另一個區塊載入的頂點，單機看正常，**多架同型機就變長條**。規則：每個區塊用到的頂點都要在該區塊自己（或必經的上層）載入；SH x86 寫進共用位元組的值要在本次繪製第一次使用前寫好；測試一定放兩架以上。
3. **不要用插入共線點的方式補 T 接縫**（F6F_9 當機）：插點會讓四捨五入後的多邊形變凹 → FA 當機。改用三角扇（`tjfix_tree` 三角化、`crackfill_tree` 補三角縫）；凹面數要維持 0。
4. **一律先檢查遮擋**（B17_21）：新加零件（引擎艙、砲塔、外掛）畫在原廠子樹前面，會被原廠零件蓋掉；需要用分割面（06 節點）決定前後，並跑 36 視角 zcmp。
5. **座標空間不夠時的優先順序**：先移環（規則 3）→ 再加點；小於 1 單位的東西別做（會消失）；翼尖、尾翼尖的輪廓用整數單位的凸多邊形（`STAB_OUT`、`TIP_OUT`）。
6. **大小預算一開始就算**：SH < 64 KB 會卡住大型機（B-17 因為 64 KB 上限沒辦法做完整平面重貼，A47 原貼圖的暗線還在），CODE > 32 KB、頂點 880、PIC 1024 列。四發轟炸機建議先規劃每個 LOD 用多少，或改用較小的原廠容器。
7. **共用的二戰機工具模組**（✓ 2026-12-10 完成）：`tools/shgen/ww2/` = `ww2_geom`（fan_plate、fan_lens、slab、tip_slab、drop_flat、triangulate_nonplanar）、`ww2_meshfix`（tjfix_tree、crackfill_tree、convex）、`ww2_planar`（平面貼圖區塊、≤ 1024 列檢查）、`ww2_seams`（蒙皮線基本圖形）。零戰、Bf 109 產生器已改用，輸出 byte-identical。下一架（P-51、Spitfire、Fw 190…）直接用。
8. **時代標誌庫**（✓ 2026-12-10 完成）：`tools/shgen/ww2/ww2_insignia.py`：日之丸、鐵十字（早期 / 後期外框）、美軍星（1941 紅心 / 1942 / 1943 紅邊 / 1943 後藍邊）、英國圓標 A / A1 / B / C / C1 與尾翼旗、蘇聯紅星、黃色識別帶、D-Day 黑白條；給位置和尺寸就畫成真圓 / 真線。樣張 `tools/shgen/ww2/insignia.png`。零戰的日之丸、Bf 109 的鐵十字已改用。
9. **一鍵檢查腳本**（✓ 2026-12-10 完成）：`tools/shgen/ww2/ww2_check.py`（第 3 節）。交件前跑一次，結果附在交件訊息。
10. **掛載用那個年代的武器**：槍砲一律用二戰槍砲 JT（`FA_JT_weapons.MD` 第 1 節，`tools/ww2_guns.cjs`）：一個 JT = 同型槍 N 挺（`M2_50X6.JT`、`MG17X2.JT`、`MG151X4.JT`、`T92X1.JT`…），PT qty = 真實總彈數；缺的槍型/挺數就加進產生器。炸彈 MK-82/FAB、火箭莢當替身；不要掛 AIM-9 之類的現代武器。**先查 `FA_JT_weapons.MD`**：舊 JT 檔名常常不是內容（`M2.JT` = Durandal、`T20_1.JT` = Kh-38M、`T30_1.JT` = 轉輪機槍）。
11. **PT 先定再畫外掛**：外掛位置跟著 PT 掛點，PT 先讓 Kuoyi 改好再畫 SH，可以少一輪。
12. **流程固定**：①選基底 + 疊圖調外形 → ②封破洞、可動零件（靜止固定畫 + 蓋板）、槳葉、起落架、座艙 → ③Kuoyi 進遊戲調點 → ④「貼圖重製」+ 蒙皮線 + 時代標誌 → ⑤PT（性能、降落感、掛點）→ ⑥外掛 → ⑦定稿：OK 資料夾檔案進 repo SH/PIC/PT。

---

## 5. 參考實作

| 機型 | 產生器 / 管線 | 定稿 |
|---|---|---|
| F6F | `tools/shgen/f6f/f6f_build.py`、`f6f5_pt.cjs`、`stall270.cjs` | F6F_15.SH + _F6F_13.PIC + F6F_19.PT |
| 零戰 21 | `tools/shgen/a6m/base/build.sh`、`a6m_build.py`、`zero_paint.py`、`zero21_fm.cjs`、`base/static.sh` | ZERO21（Kuoyi OK 資料夾版本，_6 SH + _7 PT + HUD v3） |
| Bf 109F-4 | `tools/shgen/bf109/bf109.py`、`bf109_fm.cjs`、`bf109_pt.cjs` | 進行中（BF109F4_18） |
| B-17G | `tools/shgen/b17/run_b17.sh`（a47_4eng、b17_morph、b17_paint、b17_fin、b17_nose、b17_ctl、b17_gear、b17_bay、b17_deck、b17_guns、b17_fix18/19、b17_nacfix、b17_flap） | B17_22.SH + _B17_15.PIC + B17.PT（PR #583） |
| 二戰機共用 | `tools/shgen/ww2/`（ww2_geom、ww2_meshfix、ww2_planar、ww2_seams、ww2_insignia、ww2_check） | — |
| 共用 | `tools/shgen/rotor_stop.py`、`stable_part/`、`env_land_feel.cjs`、`sh_crashfix.py`（只在要求時） | — |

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
- **加可動面不能改到靜止外型**（Kuoyi 2026-12-17，F86F_9 加襟翼後主翼變形、開裂：「之後做副翼都要檢查有沒有跟沒做副翼之前保持完全相同，不要開裂」）：新的襟翼 / 副翼 / 任何切出來的可動面，靜止時整架要和切之前完全一樣。做法：可動面兩端落在原本的翼站上（不插新翼站，新翼站會被四捨五入離開原表面，port_edits 也追不到）、不內縮、原本封住缺口的面要留著；static 零件被 stable_part 四捨五入時要有身體頂點讓它吸附。檢查：`python3 tools/shgen/ww2auto/editcheck/rest_same.py 切之前.SH 切之後.SH`（高度圖比對：missing = 裂縫、extra = 凸出、diff = 變形，TOTAL 應為 0，只容許機尾 BSP 分割點那種 < 1 單位的點）；ww2auto spec `FLAP = dict(x0, x1, deg)` 時 make.sh 會自動拿 `WW2_NOFLAP=1` 的版本比。改 Kuoyi 手調過的 SH 時，舊版（他的 master）就是「切之前」。
  - 韓戰機批次（2026-12-17）：新的 FLAP 群組平面會改變 BSP 樹，在機身多出四捨五入的分割點（< 1 單位凹痕）。**不要用 ORDER_EPS 2.0**（MIG15_6 / F84_6 遮擋錯誤變 3 倍：MIG15 遠側油箱畫到機尾上、F84 機頭下方穿透）。改用 spec `ORDER_CONORMAL = 0.95`（bsp.CO_NORMAL：落在平面 EPS 帶內、但法向不平行的薄側面不算共平面；MIG15 油箱錯誤 0、整體比原版少）；CODE 放不下時用 0.99 + `ORDER_EPS = 1.5`（F84）。驗收：`painter_check` 掛滿副油箱（FD_STATIONS）總錯誤 ≤ 原版，且 surfcmp 新點離面 < 1 單位。已手調的機型用 `editcheck/flap_port.sh NAME N BASE.SH MASTER.SH`；rest_same 的 side 圖對貼近水平的翼面有假 diff，以頂點離面 / 新開邊為準。預覽：`flowdump.cjs ... flaps`。
  - **二戰機 flap 全部放棄（Kuoyi 2026-12-17 18:05「所有二戰機都放棄加入 flap 回到前一版」）**：重建 + port_edits 會改變 BSP 繪圖順序（FW200 / HE111 / DO335 穿透、DO335 輪軸沒搬到），直接在原檔切面（flap_inplace.py）邊緣不齊會穿透，B-17 式掛板（flap_plate.py）也不要。29 架 SH 與 spec 都回到 PR #736 之前；以下是當時的紀錄。
  - 二戰機批次（2026-12-17，Kuoyi「依據同樣的原則，為二戰機製作 Flap」，第一批 26 架舊產生器機型不做）：第二批 28 架 + TBD + B26M 中 29 架完成（BF109G 的 verify 模擬器 op ea 錯誤，未做）。流程：BASE = 原 spec `CRASHFIX=1 make.sh`（大小 = 他手改檔）→ spec 加 `FLAP = dict(x0=翼根站, deg=40；轟炸機/運輸機 35)` + `ORDER_EPS 2.0`（YAK9 2.5 + `SP_FAR_MARGIN=2000`）→ `CRASHFIX=1 make.sh` → `PORT_MAXMOVE=12 port_edits.py BASE HIS FLAP`（他的檔比後來的 spec 舊時，超過 12 單位的「移動」= 版面錯位，跳過）→ sh_renormal → zero_area_fix → `editcheck/port_deleted.py ORIG HIS NEW TARGET OUT`（他刪掉的面＝改成 38 跳躍的 FC 記錄，照搬）→ `editcheck/surfcmp.py MASTER.SH NEW.SH`（10 個視角聯集，新點離舊面 / 舊點離新面距離，SC_TOL 0.6；≤ 1 單位 = BSP 四捨五入，DC3 1.95 是內部隔牆）。大飛機以 surfcmp 為準（rest_same 網格已改自動大小，但假 diff 多）。stable_part 的 exit 模式 C4 離包裝太遠時 `SP_FAR_MARGIN` 調大。

### 2.3 螺旋槳、起落架、座艙
- **真的槳葉**，槳葉數照真機，沒動力時停住，轉快才換回模糊圓盤（`tools/shgen/rotor_stop.py`，`SH_edit_note.MD` 第 22 節）。
  螺旋槳機的「有動力」= 在空中、或活著且（油門 ≥ 20 % 或在滑行），不是 3 %（F6F_5：慢車推力 ≥ 3 %，槳永遠不停）。
- 3D 起落架 + 會轉的輪子；後三點機要確認**主輪和尾輪都著地**（PT PLANE[65] 停機仰角，B-17 TAIL_SINK、F6F 尾鉤放下 20°）。
- **座艙**：沿用原模型（donor）的透明座艙罩 + 飛行員面和貼圖；原模型沒有就借 F-104 的（KITE_2 法）。單座機要刪掉後座飛行員/地板/天線柱（F6F、Bf 109）。
- **座艙段接合要滑順**（Kuoyi 2026-12-16，F86F，所有新飛機）：座艙罩那段機身和前面機鼻、後面背脊的接合要盡量滑順，側視、頂視輪廓不能有台階或折角。交件前用 overlay 和側/頂視預覽檢查。
- **韓戰噴射機的座艙罩**（Kuoyi 2026-12-16）：用 MiG-17（原廠 M17.SH）的座艙罩，不用野馬的：ww2auto `CK donor='M17'` + `floor_skin=True`（不然 M17 座艙地板/飛行員板會從側面機身透出一條黑縫，SH Editor 看不到）。
- **噴射機翼端白線**：FA 在大約 4 G 以上從 SH 標頭 CE 區的兩個點拉出白線（CODE+0x14 的 +0x0E/+0x1A，int32 x,up,fwd ×256）。ww2auto 用的 F51 容器把它留在機翼中段，新機要用 `editcheck/ce_tips.py` 移到真的翼尖（F86F：±57, −2, −31）。
  **只有翼端點還不夠**（Kuoyi 2026-12-16，F86F 拉 5.2 G 沒白線）：FA 只在 SH 繪圖碼執行到 `D0 00 00 00` / `D0 00 01 00`（左／右）時才畫白線（0x4D47B8 → 0x49FD90；濃度 (|G−1|−3)/3，7 G 最濃）。原廠噴射機和 F51 都有，ww2auto（u2_core）產生的機身碼沒有。`editcheck/vapor_ops.py` 把標頭 CE 後面的名稱指令 `42 00 "f51.asm" 00`（每次繪圖都會執行，FA 不讀這個名稱）拿來放兩個 D0，檔案大小不變；make.sh 已自動做 ce_tips + vapor_ops。**D0 的位置會造成當機**（Kuoyi 2026-12-17，dump FA.EXE.11280 / 12832，BF109F4、KI45 畫小貼圖面時 c0000005）：第一版（PR #717）把 D0 放在 CE 後面、標頭 C8 LOD 指令之前，白線多邊形用到前一個物件留下的狀態，2,064 列的掃描線表從 0x556D68 寫爆到貼圖描述 0x55BDE2，後面的貼圖面就讀錯列。拿掉 D0 就不當（vapor_off 對照測試）。第二版（vapor_ops.py v2）：標頭 `7A 78 C8 C8 A6` 往前移到名稱指令的位置，D0 兩個放在 A6 之後、E2（貼圖）之前，和原廠噴射機一樣在 LOD 判斷之後執行；C8 原本跳到 E2 的目標剛好變成 D0；A6 的跳躍距離 +L；補位用 op 70（2 bytes 空指令，不能用 B2：B2 會改細節等級 [0x515EEE]）。Kuoyi 測過不當、白線正常。KIN/ALZ 容器（F6F、零戰）沒有 CE 區塊，**也沒有 D0**（F6F 裡找到的 `d0 00 00 00` 是 x86 的 jne 位元組）：`editcheck/ce_insert.py` 在 CODE+0x12 插入 0x28 bytes（要有空間；零戰檔案已滿 65,024 B 做不到）。
- **座艙最前緣常有三角鏤空**（Kuoyi 2026-12-16，F86F）：風擋前緣和機身接合處每架都要檢查。
- **風擋最前端不能拉高**（Kuoyi 2026-12-22，EX300 手修，所有新飛機）：F51 座艙罩風擋前緣中線點 (0, 14, 4) 比兩側角 (±3, 14, 2) 高 3 個 F51 單位（P-51 機鼻頂在那裡隆起），照比例搬過來會比我們的機身頂高（EX300 高 3 單位），座艙罩前端變成一個**往前的三角形截面**。規則：風擋前緣中線點（玻璃和黑色遮光罩面都算）**放在機身頂中線上**，取它自己站位和前方 0.5 ft 機身頂的較高者（不往下沉 0.3），和機鼻頂線齊平；機鼻頂線本身也不能在風擋前掉下去（spec FUS 風擋站位的 zt 要接得上，EX300 6.9 ft 站位 0.80→0.98 ft）。產生器 ww2auto `_cockpit_faces_one` 預設做（`CK ws_tip=False` 才關）。M17 / F22 座艙罩 donor 也要用同樣的眼光檢查。
- **單座小飛機的泡泡罩肩部收窄**（Kuoyi 2026-12-22，EX300）：F51 玻璃 up 5、|x| 4～5 的肩點讓泡泡罩像箱子，他把 x ±4 → ±2。spec `CK shoulder=0.55`（跟 up ≥ 6 的頂軌一樣往中線收）。
- **可動翼面的外緣要直**（Kuoyi 2026-12-22，EX300 副翼後緣 9 ft 站位凹 1 單位）：中間站位的前後緣不要手打數值，用翼根→翼尖直線內插（直梯形翼），不然四捨五入後 C4 零件邊緣會有凹點。手修只改 C4 零件、沒改靜止繪製那份 → ww2_check `static` FAIL（靜止和轉動時形狀不同），要在 spec 改再重建。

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

---

## 6. 殘骸 A～D 與陰影（2026-12-12，Kuoyi）

- **FA 用 PT 裡的陰影名字找殘骸**：`<名>_s.SH` → `<名>_A.SH`～`<名>_D.SH`。PT 改用自己的陰影（`ww2auto/shadow_sh.py`）就一定要一起附自己的 A～D，不然進任務就 `LoadFile: can't load "MOSQ_C.SH"`。
- **組成照原廠（ALPHA / F26 / MIG29）**：A = 整機斷左翼、B = 斷下來那片翼（以自己中心為原點）、C = 機身前 2/3（尾段斷掉）、D = 斷掉的後 1/3（以自己中心為原點）。FA 是 A+B、C+D 成對出現，所以 C、D 是同一個斷口的兩半。
- **斷裂感**（照原廠 F26_C 的做法）：斷面蓋燒焦圓盤貼圖、斷口伸出兩面的破碎鋸齒帶（原廠撕裂金屬 / 電線條貼圖，255 透明 → 邊緣參差）、機身本身蒙皮的碎齒（外面原塗裝、裡面暗色）、下半部垂落幾束電線。
- **產生器**：`tools/shgen/ww2auto/wreck.py SPEC OUTDIR`（現有模型、控制面靜止合併、槳停、起落架收起、沒有 x86）；四個共用一張 `_<名>W.PIC` = 自己的 PIC，槳盤 64 列換成原廠殘骸貼圖塊。批次 `wreck_all.sh NAME...`（太大自動降 KFUS、跑模擬器扭面修正、出預覽）。
- 坑：FA 頂點是整數，切出來的點會疊在一起 → 先合併再去掉重複點，**UV 要跟著刪**（u2_core 只刪點不刪 UV，面會多讀 UV，等於亂碼）。
- **任何飛機的 SH 都能做殘骸**：`wreck_sh.py PLANE.SH _PLANE.PIC BASE OUTDIR --wing XC FWD0 FWD1 --cut FWD`（不需要 ww2auto 規格；ZERO21 / BF109F4 / F6F / B17 用這個）。ww2auto 的飛機改過 SH 之後用 `wreck_spec.py specs/NAME.py 改好的.SH OUTDIR ABCD 原PIC`：切點照規格算，幾何照改好的 SH。
- **以後每一架二戰機自動做陰影 + 殘骸**（Kuoyi 2026-12-12）：`make.sh` 最後自動跑 `shadow_sh.py` 和 `wreck_all.sh`，同一個資料夾就有 `NAME_S.SH`、`NAME_A..D.SH`、`_NAMEW.PIC`（`NOWRECK=1` 才跳過）。

## 7. Kuoyi 的外型喜好（2026-12-12，從他親手修的 25 架歸納）

他把 26 架裡的 25 架（G4M1 沒動）用編輯器小改，檔案大小不變、只有點移動。歸納出來的趨勢，以後新機一開始就照做：

1. **起落架比圖面短**：主輪連腳柱往上 1～5 單位（多數 1，F4F 5、B25 / B5N 3、MOSQ / SPIT / A5M4 2），尾輪 2～3 單位。照圖是對的，但在遊戲裡短一點好看。產生器 `GEAR_SHORT = 0.12`（腳長的 12 %、至少 1 單位；尾輪 15 %、至少 2 單位），地面線 `GZ` 跟著升。**手改時 F2 底線（trailer 的 up-min）也要跟著升**，不然整架浮在地上；**停機仰角 PT PLANE[65] 也要重算**，主輪和尾輪（或鼻輪）都要貼地（Kuoyi 2026-12-12）：`ground_pitch.py specs/NAME.py NAME.SH IN.PT OUT.PT`（atan(輪底高度差 / 輪距)，後三點機無條件進位，寧可尾輪略陷也不要懸空），`make.sh` 已自動跑。
2. **方向舵頂要跟垂直尾翼頂齊**：舊的「方向舵頂縮 1 單位」(M33 蓋板規則) 在沒有蓋板、又已經靜止繪製時就是一個缺口；他每架都往上補 1。產生器 `RUDDER_INSET = 0`。
3. **座艙罩前後要接到機身**：風擋底、座艙罩尾端的點上下移 1～2 單位貼齊機身線；座艙罩兩側軌道往內 1 單位（窄一點）、頂往下 1 單位（矮一點）。
4. **主翼外形微調**：翼尖圓弧修順（D3A、P40、P47、SPIT 這類橢圓翼尖往前收 1～5）、翼根後緣拉直（B5N）、B25 外翼上反加大；水平尾翼後緣 / 翼尖往後 1～4（FW190、MOSQ、P51D、SPIT、I16）讓平尾輪廓圓一點。
5. **個別**：B24 機鼻兩側加寬 2、機背翼上橋接點收回中線；TBF 機腹往上 3；HE162 / ME262 機鼻下壓 1。
6. **檢查他手改的 SH 時**：編輯器框選常常只選到一半（輪胎環、腳柱一側沒動 → 輪子歪掉、腳柱比輪子還低），比對原檔，同一個零件 buffer 位移一致的，把同高度帶的剩下點補齊，再 `sh_renormal.py` 重算法向量。
7. **著艦勾 = 一條紅線，像 F14**（Kuoyi 2026-12-14；之前的細交叉板、實心刀形在遊戲裡都畫成外框或兩條線，他說「很糟」）：照 F14.SH 的做法，勾零件 3 個點（鉸鏈兩點重疊 + 勾尖），兩面各一個退化三角形，flags 0x671、顏色 161 紅，FA 就畫成一條線。產生器建完後 make.sh 自動跑 `editcheck/wheel_hook_fix.py SH SH --hook-only` 換成線；已出廠的 SH 同一支工具。
8. **他把輪子往上拉時，轉動軸心要跟著搬**（Kuoyi 2026-12-13「輪子我都只是往上拉而已」）：輪子是 C4 零件，繞 C4 的位置轉；他在編輯器把整個輪子 buffer 往上拉 dz，軸心沒動 → 遊戲裡輪子繞舊軸公轉（掛在腳柱下、貼圖不繞圓心轉）。修法：輪子頂點 −dz、擺它的每個 C4 的 up +dz，停機外形不變。`editcheck/wheel_hook_fix.py ORIG HIS IN OUT`；他每次手改後都要跑。
9. **停機仰角只改有動到起落架的飛機**：沒改輪子的照舊（ground_pitch 對沒改的飛機會算出不同的值，例如 I16 14→18，不要順手改）；前三點式（P39 HE162 ME262 B24 B25 P38）維持 0。
10. **畫面順序（機翼、機身蓋過座艙罩）要用圖檢查**（Kuoyi 2026-12-14，B5N、P38）：FA 沒有深度緩衝，靠 SH 的 BSP 排序樹。
    - 零件方框（尾鉤、外掛、起落架）放進主樹會跟機身形成循環；尾鉤現在跟尾輪一樣畫在樹外（B5N 從加尾鉤的 v8 起座艙罩被蓋）。
    - u2_core `DeepOrder` 以前把「只碰到方框邊」的切面算成有進展，40 層用完後整群面只能照平面距離亂排（P38 從 v1 起 358 個面）。ww2auto 開 `core.STRICT_PROGRESS`；建置記錄出現 `WARNING: draw-order cycle` 就是排序失敗。
    - 正確的樹要多切面：P38 改成 6 點尾桁 + `ORDER_EPS = 2.5`（spec 選項；環境變數 `WW2_EPS`）才放得下扭面修補。
    - 檢查：FA 的畫面順序 vs 深度緩衝，同一個 `view.cam` 相機算錯誤像素（舊的 occlusion 數字有鏡像問題，不準），看 -110/25、-70/25、110/50 的圖。`U2_ORDER_DUMP=檔案` 可存下主樹輸入離線重跑。
    - 要在他手改的版本上重建：`WW2_LEGACY=1`（舊起落架長度、方向舵縮 1）重建 → `editcheck/port_edits.py ORIG HIS NEW OUT` 把他動過的頂點搬過去（外形沒變照編號，改過網格照位置）→ edit_check --fix → wheel_hook_fix → 扭面修補。
11. **外掛種類：預設炸彈**（Kuoyi 2026-12-14「很多外掛是炸彈卻畫成火箭筒」）：SH 外掛槽 x86 以前只把短名開頭 `MK-8` 的 JT 當炸彈，FAB-250/500 都畫成火箭莢。現在：短名 `LAU-`（LAU-10/61）或 `S-`（B8/B13/B32 的 S-8/S-5）= 火箭莢，`Mk-1x` = 魚雷，其他 JT 全是炸彈。已出廠的 SH 用 `ww2auto/store_kind_fix.py IN OUT` 原地改（兩種舊版區塊都認得，長度不變）。
12. **火箭掛點**（Kuoyi 2026-12-14）：PT 第二個機翼掛點（火箭 JT）用 STORES `'R2'/'L2'` 畫出（最多 6 個外掛槽）。有空間的飛機畫二戰一根一根的火箭（spec `ROCKETS = dict(n, dx, L, r, sides, post)`：I16 RS-82、P47 HVAR、ME262 R4M），其他的畫火箭莢（P51D、F4U）；MOSQ、P38 放不下不畫。**AI 副翼狀態表（`ROLL_N`）不要縮**（Kuoyi 不要）。WW2_flat 壓縮檔裡的 PT 一律先過 `tools/pt_envfix.py`（除以零當機）。
13. **起飛推力**（Kuoyi 2026-12-14「飛不起來」）：FA 要到 Vs + min(Vs,146) fps（約 2 倍失速）才給滿 1G 升力（0x47C980），推力又隨速度線性下降，所以用真實爬升率反推的推力讓重型低馬力機（B24、LANCA、B25、B5N、SBD…）滿油滿彈衝不起來。**不減油**（油只佔 B24 重量 24%，減半也飛不起來）；改在 pt json 加 `thrK` 放大推力（FA 平飛極速 = r × Vmax，跟推力無關，極速不變）。標準：滿油 + 預設外掛 `node tools/shgen/ww2auto/takeoff_sim.cjs X.PT` 離地 ≤ 30 s、90 s 時 ≥ 2500 ft。目前 thrK：B24 4、LANCA 4、B25 3、SBD 2.2、B5N 1.8、G4M1 2.0、D3A/F4U/JU87/ME262/MOSQ/P47 1.6、FW190A/P40/P51D 1.4、FW190D/ME110 1.2。代價：爬升比真機快（像 Kuoyi 的 B17 推力 32000）。

## 8. PT 與裝掛規則（2026-12-14 早上的經驗，Kuoyi：「寫入之後設計新機的規則」）

每架新做或修改的二戰機，PT 交件前**全部**要過這 9 條。ww2auto 的 pt json 已經照這些寫好，新機照抄。

1. **包線不可有平線段**（除以零當機，0x49D472，回簡報時當）：`python3 tools/pt_envfix.py check`，有問題用 `fix`。每個 WW2_flat 壓縮檔裡的 PT 都要過。（`FA_flight_model.MD` 11）
2. **要飛得起來**：FA 要到 Vs + min(Vs,146) fps（約 2 倍失速）才給滿 1G 升力，推力又隨速度線性下降，所以用真實爬升率反推的推力不夠。**不要減油，加推力**：pt json `thrK`（只影響加速與爬升，FA 平飛極速 = r × Vmax 跟推力無關，極速不變）。標準：滿油 + 預設外掛 `node tools/shgen/ww2auto/takeoff_sim.cjs X.PT` 離地 ≤ 30 s、90 s 時 ≥ 2500 ft。重型低馬力機要很大的倍數（B24/LANCA ×4、B25 ×3，Kuoyi 的 B17 推力 32000）。
3. **預設重量 ≤ 最大起飛重量**：空重 + 滿油 + Σ（JT 的 OBJ 重量 × 掛點 qty）。FA 是用 JT 重量 × qty 算，**原廠火箭莢 JT（LAU10 503 lb、B8 851 lb、B13 304 lb）的 qty 是「莢數」**，拿來當一枚一枚的二戰火箭會超重好幾千磅（I16 超 5,296 lb）。
4. **二戰火箭用自己的 JT**：`tools/ww2_rockets.cjs` → HVAR（140 lb）、RP3（104 lb）、RS82（15 lb）、R4M（8 lb），一個 JT = 一枚，qty = 枚數。短名稱一律 `S-` 開頭（`S-HVAR`），ww2auto 的 SH 才會畫成火箭（`LAU-`/`S-` = 火箭，`Mk-1x` = 魚雷，其他 = 炸彈）。新的二戰火箭照這個工具加。
5. **掛點最大重量**（PT 掛點的 byte，單位 100 lb）要放得下預設外掛：照 PT Editor「Auto weight」規則 = 外掛重量 × 數量 + 100（對稱掛點 + 200，數量至少 2）、空掛點 1000、SEE/ECM 0，最大重量拉到 空重 + 油 + 所有掛點上限。範本留下的 1600 lb 讓 MK13（2,216 lb）和轟炸機的預設炸彈都掛不上。最後用 PT Editor 開一次看「✓」最保險。
6. **預設掛載照真機合理的組合**：魚雷**或**炸彈二選一（B5N 只掛魚雷），**可以不滿油起飛**（Kuoyi：B5N 油 1000 lb）。不掛的掛點**絕對不要設 qty 0**（Kuoyi 2026-12-14）：FA 的可掛數量 = min(承重 ×100 / 武器重, 掛點 qty)，qty 0 = 這個掛點什麼都拉不上去（空掛點）。要「預設空著、玩家可以加」就把掛載物設成空、qty 設成可掛數量（對稱翼下 2，中線 1，P51D 火箭 6）。例如 I16 不掛 FAB-250、P51D 掛副油箱不掛火箭、LANCA 5 顆 Mk84。
7. **裝掛畫面的圖 = `$<JT 檔名>.PIC`**，新 JT 沒有圖會空白。Kuoyi 選**借圖**：`python3 tools/ww2_loadout_pics.py`（火箭借 $LAU10、MK13 借 JKP 的 $MK46、機槍借 $T12_4、機砲借 $20MM_4；JKP601 有自己版本的圖就用 JKP 版）。新 JT 要加進這個表，`$` + 檔名也要 ≤ 8 字。
8. **外掛的 SH 畫法跟 JT 短名稱走**（第 7 節 11、12 條）：換 JT 時檢查短名稱前綴，不然炸彈會畫成火箭莢、火箭會畫成炸彈。
9. **中線 / 第一個翼下掛點一定能改掛副油箱**（Kuoyi 2026-12-14）：旗標含 0x200（Allow Load - Fuel Tank），最大重量 ≥ F150（714 lb，對稱掛點 × 2 + 200）。P51D 預設掛 2 個副油箱、火箭 0。
   裝掛畫面能選的武器清單上限 **250 個檔案**（FA.EXE 0x4197D0：依序找 `*.JT`、`*.SEE`、`*.GAS`、`*.ECM`，再找 `types\` 下同樣四種，緩衝區 250 × 13 bytes，滿了就不再加）。JKP601 + 原廠已經有 238 個 JT/SEE，再加二戰槍砲/火箭 JT 34 個 = 272，**`.GAS` 副油箱和 `.ECM` 永遠排不進清單**，掛點設對了也拉不上去。加新 JT 前先算總數。 解法（Kuoyi 2026-12-14 選）：FA_LD2_2.EXE（`FA_BIG/fa_loadout_list.py`，FA_LD1 + 清單上限 500；第一版 FA_LD2 把陣列放在投射物池上，飛行中當機）。
10. **交件順序**：改 pt json → 產 PT → `pt_envfix.py check` → 重量 / 掛點上限檢查 → `takeoff_sim.cjs` → 新版本資料夾 + WW2_flat 壓縮檔（新 JT 和 `$xxx.PIC` 一起放）。
11. **檔名不能撞到 JKP 既有的檔**（2026-12-14）：二戰 F4F 野貓的 PT 叫 `F4F4.PT`，因為 JKP 的 `F4F.PT` 是 F-4F Phantom ICE（SH/PIC 沒撞名，照用 F4F）。新機名稱先對 `lib_release/JKP601_*.LIB` 和原廠 `FA_2.LIB` 查一次。
12. **飛行員自己打的槍砲一律是主武器**（Kuoyi 2026-12-16，ZERO52 的 20 mm 會自己開火）：FA.EXE r10（MT8）起，掛點旗標有 Secondary（0x2）的槍砲會像槍手一樣自己找目標開火。所以飛行員操作的固定槍砲（單座機全部、多座機機頭固定槍）= 主武器（如 `$c`）；只有槍手位置（砲塔、活動機槍）才用 Secondary + Automatic Slewing（如 `$80a` 加轉動角度）。檢查 / 修正：`python3 tools/pt_gun_check.py [--fix] PT/`（槍砲 JT 名單取自 skill/FA_JT_weapons.MD 有口徑的那幾列）。

## 9. 第二批 29 架的經驗（2026-12-14，大飛機 / 怪飛機）

1. **大飛機的原點 S0**：靜止零件（stable_part）要求每個 C4 零件的平面點在 int8 內（±127 單位 ≈ 41.7 ft）。尾翼鉸鏈離 S0 超過約 41 ft 就無法做靜止版本 → 把 S0 往後放（FW200 S0 33.5）。但座艙物件也要在 S0 前約 40 ft 內，否則座艙法向量變 NaN（B29：S0 43 是折衷，尾翼留 C4）。翼展 100 ft 以上的翼尖副翼一定跳過（LANCA 也是）。`stable_part.py` 現在在「沒有任何零件可做靜止」時直接複製原檔，不會中斷 make.sh。
2. **NACELLES 方框**：框內的面一律用側面投影上色；發動機艙壓在機翼上（HALI）時，機翼上表面也被塗成側面色（黑色大方塊）→ 這種情況 `NACELLES = []`，讓發動機艙按法向量取上/下貼圖（上迷彩、下黑）。
3. **螺旋槳整流罩上色規則不要只用 s/z 範圍**：側面貼圖機身和發動機艙共用，`s < x and |z| < y` 會把機身側面也塗黑（B29）。
4. **CODE 太大**：四發大飛機先減翼站（5 站）、機身環，再加 `ORDER_EPS = 2.5`（B29）；nacelle K=4。
5. **前翼（J7W1）**：TP 可以放在機頭當前翼；`wreck.py` 只把位於機翼後方的 TP 當尾翼（canard 不參與切割）。無尾翼（GO229）用 `FINS = []`、`TP = None`。推進式螺旋槳直接把 PROPS 的 s 放在機尾。
6. **起飛**：重型轟炸機 / 運輸機的 thrK 要 4～5.5（HALI 4.6、HE177 5.5、FW200 5.5、B29 4），慢飛機的 stall 也照真實降低（HALI 143、FW200 130）。基礎 PT：轟炸機 / 運輸機 B17.PT、噴射機 F80.PT、其他 BF109F4.PT。
7. 新的二戰槍 JT 用 `tools/ww2_guns.cjs` 的 SETS 加（這批加了 19 個），裝掛畫面圖用 `tools/ww2_loadout_pics.py` 借。
8. project-files 剛寫完的檔案偶爾讀不到（verify ENOENT，make.sh 靜默中止）→ 重跑即可。
9. **垂直尾翼前端（Kuoyi 2026-12-14，DC3 截圖）**：中央垂尾外形的最前點如果在機身蒙皮上或上方，FA 把頂點取整數單位後會看到一條縫。`ww2auto.fin_sink()`（`FIN_SINK = 0.5` ft，預設開）把前端點拉到蒙皮下 0.5 ft，根部那條線在鉸鏈前還露出蒙皮時再加一個壓低的點（B29 / HE177 / AR234）。雙垂尾（端板式，穿過水平尾翼）不動。
10. **扭面修正（外部視角當機）**：第二批第一版沒有跑，HO229 在外部視角當機。`make.sh` 之後一律再跑 `tools/shgen/sh_crashfix_emu.py IN.SH OUT.SH --e2`（每架 5～15 分鐘），再複製成正式檔名（`CRASHFIX=1 ./make.sh ...` 會自動做）。修完 ww2_check 的 static FAIL 是預期的（面被拆開）。
11. **起落架前傾**：FW200 的主輪在支柱下端「往前」斜（支點在後上、輪軸在前下），一樣向前收（fold 'fwd'）。收起時是轉 90°，所以前傾 θ 的支柱收起後會往上翹 θ：支點要放在發動機艙底部附近，讓收起後輪子中心約在發動機艙中心。
12. GO229 改名 **HO229**（Kuoyi 2026-12-14）。
13. **大型客機 / 轟炸機的駕駛艙 = 機窗**（Kuoyi 2026-12-15 DC-3）：像 B-17 一樣不放透明座艙罩，spec `CK = None`（不放 F51 座艙罩與飛行員），機鼻環用圓滑 superellipse（nu ≈ 2.2），駕駛艙窗戶畫在機身貼圖上（深色玻璃 158 + 金屬窗框，側面 `_cockpit(s, z)` + 上方 V 形擋風玻璃）。 機鼻上緣要低、在擋風玻璃底部做轉折（Kuoyi 2026-12-15：「跟太空梭或 B17 一樣有一個轉折」；DC3 機鼻 0.3 斜率 → 擋風玻璃 1.3），不要整個橢圓機頭。
14. 二戰德機尾端不要畫黑紅黃帶（Kuoyi 2026-12-15 HO229：「奇怪的機尾塗裝」），機尾跟機身同色迷彩。
15. **包絡線最多 20 點**（Kuoyi 2026-12-15 HO229 飛不起來）：基礎 PT 的每個 G 區塊只有 20 點的位置，升限 ≥ 46,500 ft 會算出 21 點，第 21 點（0 ft 的最高速）被丟掉變成 0，FA 以為海平面極速 0。ww2_pt.cjs 已限制 2×高度數+1 ≤ 20；檢查 `node tools/shgen/ww2auto/env_short_check.cjs PT/*.PT`。
16. **JT 主檔名最多 7 字元**（Kuoyi 2026-12-15 Typhoon「can't load BR303X2.JT」）：掛載畫面把 `$<JT 主檔名>.PIC` 放進 13 位元組的名稱欄（含結尾 0），8 字元的 BR303X12 → `$BR303X12.PIC` 13 字元溢位，蓋壞清單下一筆（BR303X2）。改名 BR3X12.JT；`tools/ww2_guns.cjs` 現在擋 > 7 字元。遊戲資料夾裡只要有 8 字元主檔名的 JT + $ 圖，任何飛機開掛載畫面都可能出事。
17. **flat zip 要附上 PT 用到的所有非原廠 JT 與 $ 圖**（BR303X2 曾漏掉）。

## 10. Kuoyi 第二批的手修習慣（2026-12-15，minor fix 3 for b2，26 架）

他用編輯器只移點（檔案大小不變），每架 2～132 個點，幾乎都在**座艙罩**。比對工具：`editcheck/edit_check.py ORIG HIS`（每個 buffer 的位移）+ `editcheck/moved.cjs ORIG HIS OUT.json`（每個點前後座標）。歸納：

1. **單座座艙罩收窄**：座艙罩兩側軌道（x ±4/±3 單位）往內 1～2，變成 ±2（KI100 KI43 KI44 KI61 MIG3 TYPH YAK9 BF109G J2M N1K J7W1 DO335 KI45）。之前 `rail 0.55` 還是太寬。
2. **座艙罩壓低、前後接到機身**：風擋前端中線點往下 1～3，座艙罩頂往下 1（N1K J2M HE219 JU88 KI45 HALI HURR 整排 −1），尾端中線點往下 1（KI100 TYPH N1K）。座艙罩要「貼」在機身上，不要高高凸起。
3. **多座機駕駛艙也收窄**：DO217 FW200 HE111 HE177 B29 WELL 的駕駛艙兩側（x ±4～±13）各往內 1。
4. **風擋前傾**：HE219、JU88 的駕駛艙前緣中線點往前 3～9、往下 1～3（擋風玻璃斜一點，接機鼻）。
5. **垂直尾翼 / 方向舵頂**：KI43 KI44 KI45 YAK9 的尾翼頂點 +1（跟第一批的「方向舵頂要齊」一樣）；JU88 WELL AR234 則是頂點往下或往後 1～3（頂端修圓）。F8F 背鰭前緣往前 2～4。
6. **前三點高腳的起落架縮短**：DO335 全部起落架零件往上 5、J7W1 主輪 +3 / 鼻輪 +5（跟第一批「起落架比圖面短」一樣）。F2 地面線跟著升（edit_check --fix），輪子軸心要搬（`wheel_hook_fix.py`，2026-12-15 起也處理前後位移，DO335 鼻輪 (0,−2,+5)）。
7. 個別：IL2 機鼻環上下各加 1（胖一點）、翼尖往後 1；WELL 機鼻兩側加寬 2；KI61 水平尾翼尖往後 1。

**以後新機直接照做**：單座座艙罩寬度 ±2 單位、頂比現在低 1、風擋前端和座艙罩尾端貼齊機身線；多座機駕駛艙每側再窄 1；前三點機的起落架照圖再短 3～5 單位。

**外掛別卡起落架**（Kuoyi 2026-12-15 KI100 副油箱、N1K 炸彈）：機翼外掛的 x 要離主輪（輪寬 + 外掛半徑 3）至少 2 單位以上；KI100 / N1K 主輪在 x ≈ 24，外掛從 25 移到 31。已出廠的 SH 直接改外掛槽的 C4 位置（每槽 4 個 C4，x/up 一起改），pt json 的掛點 x 同步。

## Twin-fuselage planes (F-82 Twin Mustang, 2026-12-18)
- ww2auto spec `FUS_X = ft`: two fuselages at |x| = FUS_X, one wing through both; cockpit built once and copied to each side (own BSP object each), one tail wheel per fuselage. `fdx(x)` = distance from the nearest fuselage centreline (use it in PAINT/seam code).
- `FLAP = dict(bays=[(x0, x1 or None=tip), ...], deg)`: several flap bays per side; every bay end must be a WING station (F-82: centre bay 0..X_IN, outer bay X_OUT..aileron).
- Second prop: `PROPS[k]['blades_of'] = 0` reuses prop 0's blade part (saves ~2 KB). `TANK_SIDES`, `TANK_PROF`, `BOMB_LATHE=(L, r)` = lighter stores. `PARTS_FIRST_MAX` (default 7) lets more parts move in front of the tree.
- Space: twin = double fuselage faces. F-82 needed K_FUS 8, 14 rings, GROW 0xA800, no main-gear doors -> 64,000 B after stable_part (+1 KB). The SH file (CODE + ~6 KB of other sections) must stay <= 65,024.
- rest_same can show cells inside the fuselages (hidden internal faces); judge with editcheck/surfcmp.py (F82_1: SURF 0).

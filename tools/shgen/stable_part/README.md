# stable_part：可動零件「靜止時固定畫」空隙解法（任何 SH 的後處理）

Kuoyi 的固定規則（2026-12-07，F35B_5 / PR #400 首次做，F35A_64 / F35C_10 / PR #404 跟進）：每個 C4 可動零件
（水平尾翼、副翼、方向舵、鴨翼、向量噴嘴、折疊翼端……）在靜止（±1°）時要用機身座標直接畫，和機身共用頂點，
只有在動的時候才走 C4。F-35 是在產生器裡做（`tools/shgen/f35/f35_ctl.py` STATIC0）；這裡是給**已經做好的 SH**
套用的通用工具。

## 為什麼會有縫

FA.EXE 的 C4 處理（0x4D3194）把眼睛位置換到零件座標（減掉 pos、轉角度、依 range header 選 shift），零件的頂點是
相對這個眼睛算的，所以 C4 零件永遠不會和機身頂點完全重合，靜止時就看得到細縫或台階。直接用機身座標畫就完全重合。

## 做法（就地改，不需要多存一份頂點，所以 F/A-18 這種貼近 65,536 上限的檔也放得下）

1. 零件本身改成「父座標」：82 頂點、FC 法向量與平面點、F6 法向量、06/0C/0E/10/6C 節點偏移、內層 C4 位置，
   都依靜止角度的 C4 變換換過去。改完後零件本身就是靜止時的畫法。
2. 動的時候：原本的 C4 記錄（樞軸位置 + 即時角度）改指向一個小外殼 `HDR + C4(t, -靜止角) -> 零件 + 00 00`，
   內層 C4 把父座標的零件搬回樞軸座標（t = -R⁻¹·pos），兩層合起來等於原本的 C4。
3. 閘門（x86）：三個角度欄位都在靜止角 ±182（1°）以內 → 直接畫零件（不經 C4）；否則走 C4。
   - exit 模式：C4 是由 F0 x86 結尾 `push C4; push do_start_interp; ret` 進入的，把第二個 push 改成共用閘門
     （原有 .reloc 不變）。
   - exitfar：C4 離檔尾太遠（rel16 到不了外殼），閘門把即時角度複製到檔尾的 C4 副本。
   - overwrite 模式：C4 由位元組碼進入（call、節點、直接接續），C4 記錄前 7 bytes 改成 `F0 00 E8 rel32` 到專屬閘門。
4. `SP_AT=a-b`：新程式放進死資料區而不加長檔案（F/A-18 系列：f18_ctlsurf 留下的舊機翼零件約 1 KB，
   用 `remove_dead/tools/shreach.py` 找到；前 128 bytes 是折翼 x86 的狀態表，要避開）。區內舊的 .reloc 會刪掉。

靜止角度由模擬器（`tools/sh_flow.js`，AI 平飛 1 G）取得；有靜止航向角的零件（後掠副翼）頂點會四捨五入並吸附到
1.2 單位內的機身頂點。

## 用法

```
node survey_json.cjs IN.SH T.json                 # 找出會動的 C4（13 種狀態）與機身頂點
python3 stable_part.py IN.SH OUT.SH T.json [c4hex ...]   # 不給 c4 = 所有操縱面；只在停放時動的零件要指名
SP_AT=e21b-e625 python3 stable_part.py ...         # 放進死資料區
node verify.cjs IN.SH OUT.SH x c4hex,c4hex         # 13 種狀態 × 4 視角，每個面的位置都要和原檔一樣（≤1.3 單位），
                                                   # 並列出每個零件走靜止或 C4
```

## 2026-12-07 第一批（C:\Temp\FAoutput\stable_part）

來源：`C:\Program Files\Fighters Anthology\OK`（F14/F35 系列除外）＋ OK 裡沒有 SH 的 M33_6、A6M2B_1、F5EV_10。
ATF、F22、BF109F4、F18/C/E/F/G/M/T/U、F6F（升降舵）、SU27F、SU30MKM（先用 shcompact 清死資料）、SU35B、
A6M2B、F5EV、M33 全部通過 verify.cjs（0 個面跑掉）、.reloc 檢查與 `tools/test_sh_flow.cjs`。
沒做：F/A-18 折翼（零件裡有外掛與副翼的 x86），F6F 折翼（零件裡有會寫 C4 位置的起落架 x86）。

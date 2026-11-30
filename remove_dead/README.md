# remove_dead：清掉 SH 裡的死資料

`NAME.SH` 是原檔（未改），`NAME_RD1.SH` 是清掉死資料後的版本。測試時把 `_RD1` 拿掉改回原名（F35A_RD1 → 依 PT 用的名字，AIRWOLF / F18M 同理）。
外形、貼圖、零件、外掛、x86 行為都沒變，只是檔案變小。沒有套扭面修正。

| 檔案 | 來源 | 原大小 | 新大小 | 省下 |
|---|---|---|---|---|
| AIRWOLF_RD1.SH | AW-09_AIRWOLF.SH | 40,448 | 33,280 | 7,168 |
| F18C_RD1.SH | SH/F18C.SH | 64,000 | 59,904 | 4,096 |
| F18T_RD1.SH | SH/F18T.SH | 64,000 | 59,904 | 4,096 |
| F18E_RD1.SH | SH/F18E.SH | 64,512 | 61,440 | 3,072 |
| F18F_RD1.SH | SH/F18F.SH | 64,512 | 61,440 | 3,072 |
| F18M_RD1.SH | F18M_1.SH | 64,512 | 61,440 | 3,072 |
| F18U_RD1.SH | SH/F18U.SH | 61,440 | 58,368 | 3,072 |
| F35A_RD1.SH | F35A_34.SH | 47,616 | 43,008 | 4,608 |
| KC10_RD1.SH | SH/KC10.SH | 45,568 | 41,984 | 3,584 |

## 做法（tools/）

- `shreach.py`：照 FA.EXE 指令表（0x5183A0）從 CODE+0x0E 走每個分支，F0 x86 用 capstone 走，找出 FA 讀得到的位元組；其餘是死資料。
  x86 指到的全 0 區（掉落油箱、輪子轉速等狀態表）保留。
- `shcompact.py`：把 ≥ 8 B、不靠著 x86、模擬時沒被碰到的死資料洞「關掉」：後面的位元組往前移，並修正
  所有 rel16（06/0C/0E/10/6C/12/38/48/C4/C8/A6/F2/40、外掛 stub 表）、x86 rel8/rel32 跳躍、x86 call/pop 相對位移、
  .reloc 絕對位址與 .reloc 表本身、簽章後面的跳板和變數區。
- `verify.py`：原檔和新檔對照
  1. 每個 F0 x86 區塊在兩個檔案用同樣的 60 組隨機遊戲狀態跑（unicorn、載入 FA.EXE、SH 套用重定位放在 0x10000000），
     記憶體讀寫與回到位元組碼的位址要完全一樣；
  2. 用 FA 的畫法（沒有 z-buffer）從 36 個方向 × 16 組零件/LOD/動畫狀態畫，畫出的面清單要完全一樣；
  3. 重新分析新檔：指令數一樣、沒有新的未知指令。

結果在 `verify_RD1.txt`：9 個檔全部 OK。

重做：`python3 tools/shcompact.py F18C.SH F18C_RD1.SH`、`python3 tools/verify.py F18C.SH F18C_RD1.SH`（需要 capstone、unicorn）。

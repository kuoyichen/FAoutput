# F14_RS1：F-14 全動水平尾翼（測試）

來源 `SH/F14.SH`（原檔沒動）。先用 `../tools/shcompact.py` 清掉死資料（65,024 → 64,000，關掉 44 個洞共 1,081 B，`verify_compact.txt` 全部 OK），
再用 `tools/f14_stabmove.py` 加上會動的水平尾翼（F-22 F22_28 的做法），結果 64,512 B。

- 主 LOD 左右尾翼（各 2 個 6 邊面）改成 C4 零件，轉軸：x 0、up -1、fwd -48。LOD 2/3 尾翼不動。
- 玩家：俯仰桿（0x5451EC）全拉 = 後緣上 25°、全推 = 後緣下 15°；滾轉桿（0x5451E8）差動 ±12.5°（往哪邊滾，那邊後緣上）。
- AI：依 G 值（obj+0x19B）。
- 沒有副翼、沒有套扭面修正。
- `emu_RS1.txt`：unicorn 跑兩段 x86 的結果；`tools/chk.py`：尾翼角度 0 時面集合和清理後的檔完全一樣；`F14_RS1_tail.png`：預覽。

## 其他 F-14（2026-12-01，Kuoyi：所有 F-14 系列都加）

同樣流程（`../tools/shcompact.py` → `tools/f14_stabmove.py`），每個都驗證 OK（`verify_compact_*.txt`、`emu_*_RS1.txt`、尾翼 0° 時面集合一樣）。

| 檔案 | 來源 | 用到的 PT | 清理後 | 加尾翼後 |
|---|---|---|---|---|
| F14_RS1.SH | SH/F14.SH | F14.PT、F14D.PT | 64,000 | 64,512 |
| F14B_RS1.SH | SH/F14B.SH | F14B.PT | 64,512 | 65,024 |
| F14J_RS1.SH | SH/F14J.SH | F14J.PT | 64,512 | 65,024 |
| F14S_RS1.SH | SH/F14S.SH | F14S.PT | 64,512 | 65,024 |
| F14W_RS1.SH | SH/F14W.SH | F14W.PT | 64,000 | 65,024 |
| FIR_RS1.SH | SH/FIR.SH | F14I.PT | 64,000 | 64,512 |
| FBC_RS1.SH | SH/FBC.SH | F14X.PT | 64,000 | 64,512 |

F14B 的尾翼面是有貼圖的版本，被 38 跳到別處畫，所以 f14_stabmove 現在在整個 CODE 裡找尾翼面。
F14_A..D（殘骸）沒有改。

## F14_RS2：F14_RS1 + 高 G 翼根煙霧（2026-12-01）

`python3 tools/f14_stabmove.py F14_rd.SH F14_RS2.SH --smoke`：右尾翼那段 x86 順便做 F-22（F22_17）的翼根煙，精簡版：
透明 Sidewinder 煙（type 10），4.5 G 起半徑 5→18、6.5 G 起 5→30，壽命 0x60/256 s，往兩側散開，
噴煙且從上方看時把 CODE+2 設 384（繪製順序，只在主畫面），兩側共用一個迴圈，位置在翼套和機身交接處上方 (±20, 7, 25)。
不需要新的 .reloc（資料用 call/pop 的基底定址）。檔案 65,024 B（上限）。
驗證：`smoke_emu_RS2.txt`（FA 呼叫參數、煙速度、CODE+2）、`emu_RS2.txt`（尾翼角度和 RS1 一樣）、尾翼 0° 面集合一樣、.reloc 都指到真位址。

## 其他 F-14 的 RS2（煙霧 + 全動尾翼，2026-12-01）

| 檔案 | 改名為 | 做法 |
|---|---|---|
| F14B_RS2.SH | F14B.SH | 清理 RD_MIN=2 → 尾翼+煙（--big）→ 再清一次（RD_MIN=2） |
| F14J_RS2.SH | F14J.SH | 原 RD1 清理 → 尾翼+煙 |
| F14S_RS2.SH | F14S.SH | 同 F14B（兩次清理） |
| F14W_RS2.SH | F14W.SH | 原清理 → 尾翼+煙 |
| FIR_RS2.SH | FIR.SH | 原清理 → 尾翼+煙 |
| FBC_RS2.SH | FBC.SH | 原清理 → 尾翼+煙 |

全部 65,024 B（上限）。F14B/F14S 多了約 110 / 46 B，所以清理時也拿掉 2–7 B 的小洞，並讓 shcompact 可以拿掉 `push; push; ret` 跳板後面的洞（ret 不會往下執行）。
檢查在 `rs2_checks/`：尾翼角度、煙的 FA 呼叫和 F14_RS2 完全一樣，兩次清理都 verify OK，尾翼 0° 面集合一樣，.reloc 都正確。

## RS3：電腦機的差動尾翼（F22_33 的做法，2026-12-01）

7 架都重做：`RD_MIN=2 shcompact` → `f14_stabmove.py --ai --big` → 再 `RD_MIN=2 shcompact`。
- 左右尾翼共用一段程式（`tools/f14_ai_x86.py`，放在右尾翼那段裡、跳過去），左邊那段只呼叫它，省下空間。
- 玩家：和 RS1/RS2 一樣（拉桿 + 滾轉桿差動）。
- 電腦機：俯仰照舊看 G 值；差動用坡度角（obj+0x21）每次畫面的變化率，45°/s = 全差動 12.5°，(舊+新)/2 平滑，超過 64/256 秒沒畫就歸零，同一個時間點第二次畫沿用。
  坡度角增加 = 往左滾（F22_32B 確認），往左滾時右尾翼後緣下、左尾翼後緣上。
- 每架飛機的狀態：32 筆 × 4 B 表（物件編號 & 31）。
- 煙霧和 RS2 一樣。
- shcompact 現在可以拿掉任何「push imm32; push imm32; ret」後面的非 0 死資料洞（舊起落架零件的面，約 380 B）。
檢查在 `rs3_checks/`：兩次清理 verify OK、尾翼 0° 面集合一樣、玩家尾翼角度和煙與 RS2 一樣、`ai_*_RS3.txt` 電腦機差動逐格模擬、.reloc 都正確。全部 65,024 B，CODE 還剩 196–495 B。

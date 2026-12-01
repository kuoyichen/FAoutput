# F14Wing：全動尾翼（含電腦機差動）、沒有翼根煙霧

Kuoyi 2026-12-01：RS3 很成功，另做一版沒有煙霧、只有尾翼動作的，檔名用原名。
做法和 RS3 一樣（`RD_MIN=2 shcompact` → `f14_stabmove.py --ai --nosmoke --big` → 再 `RD_MIN=2 shcompact`），只是右尾翼那段不含煙霧和繪製順序的程式，CODE+2 保持 0。
每個 64,512 B。檢查：第二次清理 verify OK、尾翼 0° 面集合一樣、玩家和電腦機尾翼角度和 RS3 一樣、沒有呼叫 FA 的冒煙函式、.reloc 正確。

| 檔案 | 來源 | PT |
|---|---|---|
| F14.SH | SH/F14.SH | F14.PT、F14D.PT |
| F14B.SH | SH/F14B.SH | F14B.PT |
| F14J.SH | SH/F14J.SH | F14J.PT |
| F14S.SH | SH/F14S.SH | F14S.PT |
| F14W.SH | SH/F14W.SH | F14W.PT |
| FIR.SH | SH/FIR.SH | F14I.PT |
| FBC.SH | SH/FBC.SH | F14X.PT |

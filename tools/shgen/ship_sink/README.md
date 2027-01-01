# 擊沉的船慢慢下沉（Kuoyi 2026-12-15）
不改 FA.EXE，只改殘骸 `NAME_A.SH`：
- FA 在 HP = 0 時改畫 typedef 的殘骸形狀（0x4A7B31：obj+0xE == 0 且 obj+1 & 0x100000 → typedef+0x17），物件留著，沒有死亡時刻欄位。
  殘骸 SH 自己記：每艘第一次被畫成殘骸的時鐘 = 開始時間（看不到時擊沉的船，從第一次看到才開始沉）。
- 每個 LOD 入口 → F0 → `ship_sink.c` → 原 LOD（爆炸中 DELAY 秒）/ C4 零件（整艘船，下沉 + 隨機側傾 + 一端翹起）/ 不畫（全部沒入）。
- FA 沒有 z-buffer（海先畫）：世界高度在水線以下的頂點沿世界上方向推回水線，整個面都在水下的改成 `38 rel16` 跳過；每次畫都從範本重寫（共用位元組規則）。
- C4 = Rr(roll)·Rp(pitch)·v + pos（軸 x, 上, 前；正俯仰 = 船頭抬高，正滾轉 = 右舷抬高），用 Unicorn 跑 FA 的 0x4D3194 確認。
用法：`python3 sink_build.py SH/ESSEX_A.SH outdir 1 [TTOT=100 DELAY=4 RMIN=5 RMAX=25 PMIN=8 PMAX=28 TVAR=0.25]`
檢查 + 預覽：`python3 sink_test.py outdir/ESSEX_A1.SH PIC/_ESSEX_A.PIC outdir SH/ESSEX_A.SH`（三艘同型交錯）。
甲板上的飛機（CLEAR=1，預設）：開始下沉後，停在船上的非玩家飛機（離地 < 40 呎、在船身範圍內）清掉 obj+1 bit 0（FA 讓物件消失用的位元）。
目前支援 WASP 容器的殘骸（ESSEX/SHOK/KAGA/INVINC/ELIZ/KUZN/二戰航艦）；E2+82 型（ARLE/TICON 舊殘骸）還沒做。

## 2026-12-15 全部我們自己做的船（Kuoyi：「太完美了」→ 只做我們做的新船）
repo `SH/` 的 21 個殘骸已換成下沉版：ESSEX_A（=ESSEX_A2）、SHOK KAGA INVINC ELIZ KUZN、二戰航艦 YORK ENTE SARA RANG INDE AKAG SORY HIRY RYUJ SHOH TAIH SHIN、ARLE TICON BALAO（E2+82 型也支援了）。
重建要從加下沉之前的檔案開始：`git show 59563644:SH/<NAME>_A.SH > src.SH`（已經是下沉版的檔案 sink_build 會拒絕）。
以後新做的船：ship_wreck.py / ww2cv CV_WRECK 做出殘骸後，再跑一次 sink_build.py。

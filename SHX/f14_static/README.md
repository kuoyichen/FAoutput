# F14_SP1：F-14 水平尾翼靜止時固定畫（2026-12-31）

來源 SH/F14.SH（md5 a38434ba）。`node tools/shgen/stable_part/survey_json.cjs SH/F14.SH T.json` →
`python3 tools/shgen/stable_part/stable_part.py SH/F14.SH F14_SP1.SH T.json`（兩片尾翼 C4 0xefbc / 0xef13，exit 模式）。
尾翼 pitch 在 ±1° 內直接用機身座標畫（不經 C4），動的時候才走 C4。64,832 → 65,264 bytes（< 65,536），md5 e198d8cd。
檢查：verify.cjs 22,799 面 0 跑掉（13 狀態，靜止 = static、拉桿/滾轉/高 G = C4），test_sh_flow 一致，.reloc 225 個全在映像內，
sh_empty82_check OK。變後掠翼仍是 C4（連續後掠）。SH/ 尚未替換，等 Kuoyi 遊戲測試。

2026-12-31：F14_SP1 Kuoyi 遊戲測試正常 → 同法做 F14B/F14J/F14S/F14W/FIR/FBC_SP1，全部 verify.cjs 0 跑掉、test_sh_flow 一致、
.reloc 全在映像內、< 65,536 bytes，七個檔都換進 SH/。後掠翼 Kuoyi 選「先不做」（仍走 C4）。

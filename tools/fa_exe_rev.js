// fa_exe_rev.js: FA.EXE revision history shown by the homepage "FA.exe Rev" button (newest first).
// Every build is cumulative: it holds all the patches listed below it. Zips are release/fa_exe/FA_EXE_rNN_*.zip
// (one FA.EXE each, CRC32 always 7EE82875). Patch scripts: FA_BIG/*.py.
// Only builds Kuoyi has confirmed in game are listed (test builds such as MTxx are left out until he OKs them).
// To add a build: put its zip in release/fa_exe/, add an entry at the top, and set LATEST to it.
window.FA_EXE_REV = {
  LATEST: "r12",   // build behind "FA.EXE Latest Download" (newest confirmed build = top entry)
  BASE: "https://raw.githubusercontent.com/kuoyichen/FAoutput/main/release/fa_exe/",
  revs: [
    { id: "r12", date: "2026-12-14 08:56", zip: "FA_EXE_r12_LD1.zip", md5: "191dbcb8", pr: 643,
      en: "Loadout screen holds at most 6 hardpoints: big bombers (B-17, B-24) no longer lose their fuel or crash there; extra turret guns are left out, bomb bays always shown",
      zh: "武器裝備畫面最多放 6 個掛點：大型轟炸機（B-17、B-24）進裝備畫面不再油量歸零或當機；多出的機槍塔不列出，炸彈艙一定顯示" },
    { id: "r11", date: "2026-12-11 22:10", zip: "FA_EXE_r11_MT9.zip", md5: "143dfaba", page: "tools/ship_ai.html#bullets", rel: 28, pr: 604,
      en: "No more vanishing bullets: 350 projectile slots, 150 per side with 20 kept for the player, stock slot-leak bug fixed",
      zh: "子彈不再消失：350 個彈藥槽位，每方 150 個並保留 20 個給玩家，修好原廠漏算槽位的 bug" },
    { id: "r10", date: "2026-12-11 00:17", zip: "FA_EXE_r10_MT8.zip", md5: "d91f4cb8", page: "tools/ship_ai.html#gunners", rel: 28, pr: 595,
      en: "Aircraft gunners: each secondary hardpoint of an AI plane (e.g. B-17 guns) picks its own target",
      zh: "飛機槍手：AI 飛機的每個副武器掛點（例如 B-17 機槍）各自選目標" },
    { id: "r09", date: "2026-12-09 18:35", zip: "FA_EXE_r09_MT7.zip", md5: "f35f1de1", page: "tools/ship_ai.html", rel: 28, pr: 526,
      en: "Ship secondary weapons pick their own targets in range, spread over several aircraft or ships",
      zh: "船艦副武器各自選射程內的目標，分散攻擊多架飛機或多艘船" },
    { id: "r08", date: "2026-12-09 10:16", zip: "FA_EXE_r08_ZZ1.zip", md5: "8648f309", page: "tools/ship_ai.html", rel: 28, pr: 511,
      en: "Ships zigzag about 27° left and right in 32 s legs while attacking",
      zh: "船艦攻擊時以約 27° 左右蛇行，每段約 32 秒" },
    { id: "r07", date: "2026-12-09 08:21", zip: "FA_EXE_r07_GV1.zip", md5: "ca8e4b3f", page: "tools/ship_ai.html", rel: 28, pr: 510,
      en: "Ships and ground vehicles keep following their route while attacking",
      zh: "船艦和地面車輛攻擊時不再停下，繼續沿航路前進" },
    { id: "r06", date: "2026-12-07 23:46", zip: "FA_EXE_r06_VIEW.zip", md5: "ce389db4", page: "tools/view_eye.html", rel: 26, pr: 440,
      en: "Forward view hides only your own aircraft; the ship you ride is drawn",
      zh: "前視只隱藏你自己的飛機，你所在的船艦會畫出來" },
    { id: "r05", date: "2026-12-07 21:35", zip: "FA_EXE_r05_TAXI.zip", md5: "d38ff2ad", page: "tools/autotaxi.html", rel: 25, pr: 429,
      en: "Carrier auto-taxi: no slide off the deck, each ship's own spots, taxi straight",
      zh: "航艦自動滑行：不再滑出甲板，依每艘船的停機位，直接滑到定位" },
    { id: "r04", date: "2026-12-07 16:59", zip: "FA_EXE_r04_VTOL.zip", md5: "025bbd9f", page: "tools/vtol_fix.html", rel: 24, pr: 424,
      en: "VTOL fix: every F-35B / V-22 shows its own nozzle and lift-fan angle",
      zh: "VTOL 修正：每架 F-35B / V-22 都顯示自己的噴口和升力風扇角度" },
    { id: "r03", date: "2026-12-06 01:08", zip: "FA_EXE_r03_CAT1S.zip", md5: "27e5ee75", page: "tools/catapult.html", rel: 22, pr: 346,
      en: "Catapult lets go after 1 s instead of 4 s, so you get the stick back sooner",
      zh: "彈射器 1 秒就放手（原本 4 秒），彈射後更快拿回操控" },
    { id: "r02", date: "2026-11-21 12:35", zip: "FA_EXE_r02_HITBOX.zip", md5: "366eac22", page: "tools/gun_hitbox.html", rel: 7,
      en: "Realistic gun hit box: bullets hit the shape's box, not a box 70 units bigger",
      zh: "真實機砲判定框：子彈打外形的框，不再是大 70 單位的框" },
    { id: "r01", date: "2026-11-16 11:36", zip: "FA_EXE_r01_FA_BIG.zip", md5: "571a4315", page: "tools/fa_big.html", rel: 3, pr: 104,
      en: "FA_BIG: 256 LIBs, 100,000 files, 4,096 cached resources, bigger object pool",
      zh: "FA_BIG：256 個 LIB、100,000 個檔、4,096 個快取資源、更大的物件池" },
  ],
};

// fa_checks.js: the project's file rules as checks for the web PT / NT / JT / SH editors (also runs in Node for tests).
// Each rule is a JS port of the repo's Python checker, so the editors and the command line agree:
//   PT  envelope divide-by-zero (FA.EXE 0x49D472 debrief crash)   tools/pt_envfix.py        (Kuoyi 2026-12-14)
//   PT  pilot's fixed guns marked Secondary auto-fire under MT8     tools/pt_gun_check.py     (Kuoyi 2026-12-16)
//   PT  PLANE[2]/[3] gMin/gMax = G of the first / last envelope block                         (Kuoyi 2026-12-06)
//   NT  at least one PRIMARY weapon hardpoint (flag bit 0x2 clear)  tools/nt_check.py rule 1  (Kuoyi 2026-12-09, Essex)
//   NT  ship: exactly one primary weapon, and that JT has PROJ flags bit16 "Can damage planes" AND bit17 "Can damage ground"
//       (the AI picks targets by its primary weapon: KS19 = planes only, M109 = ships/ground only, C_105 = both)
//                                                                   tools/nt_check.py rule 2  (Kuoyi 2026-12-09 / 2026-12-16)
//   all DOS 8.3 file names (max 8 characters before the dot, 3 after), suffixes like _S / _A.._D included (Kuoyi 2026-12-07)
// A check result: { sev: "fail" | "warn" | "info", en, zh, fix?: { en, zh, run() } }.  fix.run() edits the parsed file in place.
(function (root) {
  "use strict";

  // ---------- DOS 8.3 names ----------
  const FILE_EXT = /\.(SH|PIC|PT|NT|JT|SEE|ECM|GAS|BI|AI|HUD|LIB|5K|8K|11K|XMI|MUS|LAY|MM|T2|PAL|FNT)$/i;
  function name83(name) {
    const n = String(name || "").trim(); if (!n) return null;
    const m = /^([^.]*)(?:\.([^.]*))?$/.exec(n);
    if (!m) return { en: `"${n}" has more than one dot`, zh: `「${n}」有不只一個點` };
    if (m[1].length > 8) return { en: `"${n}": ${m[1].length} characters before the dot (DOS 8.3 allows 8)`, zh: `「${n}」：點前面 ${m[1].length} 個字元（DOS 8.3 最多 8 個）` };
    if ((m[2] || "").length > 3) return { en: `"${n}": extension longer than 3 characters`, zh: `「${n}」：副檔名超過 3 個字元` };
    if (/[^A-Za-z0-9_~&$!#%\-@^(){}'`]/.test(m[1] + (m[2] || ""))) return { en: `"${n}" has characters DOS names cannot use`, zh: `「${n}」含有 DOS 檔名不能用的字元` };
    return null;
  }
  // every file name a parsed PT / NT / JT points at (shape, sounds, AI profile, stores ...) plus its own name
  function fileNames(doc, own) {
    const out = new Set(); if (own) out.add(String(own).toUpperCase());
    for (const l of Object.values(doc.labels || {})) for (const e of l.strings) { const s = e.raw.replace(/^"|"$/g, "").trim(); if (FILE_EXT.test(s) && !/\s/.test(s)) out.add(s.toUpperCase()); }
    for (const h of doc.hp || []) if (h.type) out.add(String(h.type).toUpperCase());
    return [...out];
  }
  function namesCheck(doc, own) {
    const out = [];
    for (const n of fileNames(doc, own)) { const p = name83(n); if (p) out.push({ sev: "fail", en: "8.3 name: " + p.en + " (FA / LIB packing break on long names)", zh: "8.3 檔名：" + p.zh + "（檔名太長 FA／LIB 打包會出錯）" }); }
    return out;
  }

  // ---------- PT envelope divide by zero (port of tools/pt_envfix.py) ----------
  // env = { g, n, altIdx, spdIdx, pts: [[kts, ft] x 20] } as pt_core.envList returns it
  function flatHits(n, pts) {
    const p = i => pts[i] || [0, 0];
    let pk = -1, best = -1;
    for (let i = n - 1; i >= 0; i--) if (best < p(i)[1]) { best = p(i)[1]; pk = i; }
    const out = []; if (pk < 0) return out;
    const alts = [...new Set(Array.from({ length: n + 1 }, (_, i) => p(i)[1]))].sort((a, b) => a - b);
    for (const A of alts) {
      if (A < 0 || best < A) continue;
      for (let i = 0; i < n; i++) if (p(i)[1] <= A && A <= p(i + 1)[1]) { if (p(i)[1] === p(i + 1)[1]) out.push(["min", i, A]); break; }
      for (let i = pk; i < n; i++) if (p(i)[1] >= A && A >= p(i + 1)[1]) { if (p(i)[1] === p(i + 1)[1]) out.push(["max", i, A]); break; }
    }
    return out;
  }
  const envRisky = e => [...new Set(flatHits(e.n, e.pts).map(h => h[2]))].sort((a, b) => a - b);
  function envFix(e) {
    const x = { ...e, pts: e.pts.map(p => p.slice()) }, n = x.n;
    if (!envRisky(x).length) return x;
    if (n >= 2 && x.pts.slice(0, n).every(p => p[1] === 0)) {
      for (let k = 1; k < n; k++) x.pts[k][1] = (k === n - 1 && n >= 3) ? 0 : 1;   // dummy block -> 0, 1, 1, ..., 0
    } else {
      for (let r = 0; r < 8; r++) {
        const hits = flatHits(x.n, x.pts); if (!hits.length) break;
        for (const [side, i, A] of hits) { const k = side === "min" ? i + 1 : i; if (k < x.n && x.pts[k]) x.pts[k][1] = A + 1; }
      }
    }
    return x;
  }

  // ---------- gun JTs (same rule as tools/pt_gun_check.py) ----------
  // rows of skill/FA_JT_weapons.MD whose real-weapon column names a calibre (e.g. "NR-30 30mm")
  function gunsFromTable(md) {
    const g = new Set();
    for (const l of String(md || "").split(/\r?\n/)) { const m = /^\|\s*([A-Z0-9_$]+\.JT)\s*\|\s*([^|]*)\|/.exec(l);
      if (m && /\d(\.\d+)?\s*mm|\.50|\.303|\.30\b/.test(m[2])) g.add(m[1].toUpperCase()); }
    return g;
  }
  // JT name -> real weapon (2nd column) + verdict from the same table
  function weaponTable(md) {
    const t = new Map();
    for (const l of String(md || "").split(/\r?\n/)) { const c = l.split("|").map(s => s.trim());
      if (c.length > 4 && /^[A-Z0-9_$~&]+\.JT$/i.test(c[1]) && !t.has(c[1].toUpperCase())) t.set(c[1].toUpperCase(), { real: c[2], row: c.slice(1, -1) }); }
    return t;
  }

  // ---------- PT ----------
  // ctx: { name, P (pt_core), guns: Set of gun JT names }
  function ptChecks(pt, ctx) {
    const P = ctx.P, out = [], envs = P.envList(pt);
    // 1. envelope div0
    envs.forEach((e, gi) => {
      const bad = envRisky(e); if (!bad.length) return;
      out.push({ sev: "fail", en: `Envelope G ${e.g}: flat segment at ${bad.join(", ")} ft -> FA.EXE divides by zero (crash on return to debrief, 0x49D472)`,
        zh: `G ${e.g} 包線：${bad.join("、")} 呎有水平線段 → FA.EXE 除以零（回到任務簡報時當機，0x49D472）`,
        fix: { en: "Lift the flat points by 1 ft (pt_envfix.py fix)", zh: "把水平的點抬高 1 呎（同 pt_envfix.py fix）", run: () => P.setEnv(pt, gi, envFix(e)) } });
    });
    // 2. gMin / gMax = first / last envelope block
    if (envs.length) {
      const g0 = envs[0].g, g1 = envs[envs.length - 1].g, a = P.getF(pt, "gMin"), b = P.getF(pt, "gMax");
      if (a !== g0 || b !== g1) out.push({ sev: "warn", en: `G Loading Min/Max (PLANE[2]/[3]) = ${a} / ${b}, but the envelope blocks run G ${g0} .. ${g1}; they must match`,
        zh: `G 值最小／最大（PLANE[2]/[3]）= ${a} / ${b}，但包線是 G ${g0} .. ${g1}；兩者必須一致`,
        fix: { en: `Set Min/Max to ${g0} / ${g1}`, zh: `改成 ${g0} / ${g1}`, run: () => { P.setF(pt, "gMin", g0); P.setF(pt, "gMax", g1); } } });
    }
    // 3. pilot guns Secondary without Automatic Slewing
    const guns = ctx.guns || new Set();
    pt.hp.forEach((h, k) => {
      const t = String(h.type || "").toUpperCase(); if (!/\.JT$/.test(t)) return;
      if (!(h.loc === 2 || guns.has(t))) return;
      if ((h.flags & 2) && !(h.flags & 0x800)) out.push({ sev: "fail",
        en: `Hardpoint #${k} ${t}: a fixed gun marked Secondary (no Automatic Slewing). Under FA.EXE MT8 it fires by itself; the pilot's guns must be Primary (Secondary only for auto-slewing gunner positions)`,
        zh: `掛點 #${k} ${t}：固定機砲被設成「副武器」（沒有自動旋轉）。FA.EXE MT8 下它會自己開火；駕駛員的機砲必須是主武器（只有會自動旋轉的機槍手位置才用副武器）`,
        fix: { en: "Make it Primary (pt_gun_check.py --fix)", zh: "改成主武器（同 pt_gun_check.py --fix）", run: () => { h.flags &= ~2; } } });
    });
    out.push(...namesCheck(pt, ctx.name));
    return out;
  }

  // ---------- NT ----------
  // ctx: { name, P, cls (OBJ class word), projFlags(type) -> number | null | undefined }
  // same lists as tools/nt_check.py: ships we built (the ship rules are hard FAILs there) and old third-party NTs (warn only)
  const OUR_SHIPS = new Set(["IOWA.NT", "YAMATO.NT", "ESSE.NT", "SHOK.NT", "KAGA.NT", "KUZN.NT", "ELIZ.NT", "ARLE.NT", "TICON.NT", "YORK.NT", "ENTE.NT", "SARA.NT",
    "RANG.NT", "INDE.NT", "AKAG.NT", "SORY.NT", "HIRY.NT", "RYUJ.NT", "SHOH.NT", "TAIH.NT", "SHIN.NT"]);
  const LEGACY = new Set(["AUST.NT", "A_KS12.NT", "CIM.NT", "CLEM.NT", "HUMVEE.NT", "SA2F.NT", "SA5.NT", "SACRAM.NT", "TROOPS.NT"]);
  const baseNT = n => { const u = String(n || "").toUpperCase(); return u.split("_")[0].split(".")[0] + ".NT"; };
  const DUAL = ["C_105.JT", "M1939.JT", "20MM_4.JT", "PHALANX.JT", "AAA30.JT", "T30_1.JT", "GAU8.JT"];
  const role = f => f == null ? null : ((f >>> 16) & 1 ? "air" : "") + ((f >>> 17) & 1 ? "ground" : "");
  function roleText(f) {
    const r = role(f);
    return r === "airground" ? { en: "planes AND ground/ships", zh: "飛機和地面／船艦都打" } : r === "air" ? { en: "planes only", zh: "只打飛機" }
      : r === "ground" ? { en: "ground/ships only", zh: "只打地面／船艦" } : r === "" ? { en: "neither (cannot damage planes or ground)", zh: "都不能打（不能傷害飛機也不能傷害地面）" } : { en: "unknown (JT not found)", zh: "未知（找不到 JT）" };
  }
  function ntChecks(nt, ctx) {
    const out = [], pf = ctx.projFlags || (() => null);
    const w = nt.hp.map((h, k) => ({ h, k, t: String(h.type || "").toUpperCase() })).filter(x => /\.JT$/.test(x.t));
    const prim = w.filter(x => !(x.h.flags & 2));
    const isShip = !!((ctx.cls >>> 0) & 0x2000), nm = String(ctx.name || "").toUpperCase();
    const ours = OUR_SHIPS.has(nm) || OUR_SHIPS.has(baseNT(nm)), shipSev = ours ? "fail" : "warn";
    if (w.length && !prim.length) out.push({ sev: LEGACY.has(nm) ? "warn" : "fail",
      en: `All ${w.length} weapon hardpoints are Secondary (flag bit 0x2): the AI never fires. Make one weapon Primary`,
      zh: `${w.length} 個武器掛點全部是「副武器」（flag bit 0x2）：AI 完全不會開火。至少要有一個主武器`,
      fix: { en: `Make #${(pickPrimary(w, pf) || w[0]).k} ${(pickPrimary(w, pf) || w[0]).t} the primary`, zh: `把 #${(pickPrimary(w, pf) || w[0]).k} ${(pickPrimary(w, pf) || w[0]).t} 設為主武器`,
        run: () => { (pickPrimary(w, pf) || w[0]).h.flags &= ~2; } } });
    if (isShip && prim.length) {
      const sub = w.every(x => /TORP|MK14|MK13|MK48|53_/i.test(x.t));   // submarines (torpedoes only) are the exception
      const best = pickPrimary(w, pf);
      const onlyOne = { en: best ? `Keep #${best.k} ${best.t} as the only primary, all other weapons Secondary` : "", zh: best ? `只留 #${best.k} ${best.t} 當主武器，其他武器全部改成副武器` : "",
        run: () => { for (const x of w) x.h.flags = x === best ? x.h.flags & ~2 : x.h.flags | 2; } };
      if (prim.length > 1) out.push({ sev: shipSev,
        en: `Ship has ${prim.length} primary weapons (${prim.map(x => "#" + x.k + " " + x.t).join(", ")}). Rule: exactly ONE primary, all others Secondary (the secondaries pick their own targets under FA_MT)`,
        zh: `船有 ${prim.length} 個主武器（${prim.map(x => "#" + x.k + " " + x.t).join("、")}）。規則：只能有一個主武器，其他全部副武器（FA_MT 下副武器會自己選目標）`,
        fix: best ? onlyOne : undefined });
      if (!sub) for (const x of prim) {
        const f = pf(x.t); if (f == null) continue;
        const r = role(f); if (r === "airground") continue;
        const rt = roleText(f);
        out.push({ sev: shipSev,
          en: `Ship primary #${x.k} ${x.t} can hit ${rt.en}: the AI picks its targets by the primary weapon, so this ship will only attack ${r === "air" ? "aircraft" : r === "ground" ? "ships/ground" : "nothing"}. Use a JT with both "Can damage planes" and "Can damage ground targets" (e.g. ${DUAL.slice(0, 4).join(", ")})`,
          zh: `船的主武器 #${x.k} ${x.t}：${rt.zh}。AI 依主武器決定攻擊目標，所以這艘船只會打${r === "air" ? "飛機" : r === "ground" ? "船／地面" : "（什麼都不打）"}。請用同時勾「可傷害飛機」和「可傷害地面目標」的 JT（例如 ${DUAL.slice(0, 4).join("、")}）`,
          fix: best && best !== x && role(pf(best.t)) === "airground" ? onlyOne : undefined });
      }
    }
    out.push(...namesCheck(nt, ctx.name));
    return out;
  }
  // the weapon that should be the primary: first dual-purpose one, else the first one
  function pickPrimary(w, pf) { return w.find(x => role(pf(x.t)) === "airground") || null; }

  // ---------- JT ----------
  function jtChecks(jt, ctx) {
    const P = ctx.P, out = [], f = P.get(jt, "PROJ", 0) >>> 0, rt = roleText(f);
    out.push({ sev: "info",
      en: `Target role: ${rt.en}. When this JT is the PRIMARY weapon of an AI ship or vehicle, the AI only attacks what it can damage; a ship's single primary must hit planes AND ground (rule 2026-12-16)`,
      zh: `目標種類：${rt.zh}。這個 JT 當 AI 船艦／車輛的「主武器」時，AI 只會攻擊它能傷害的目標；船唯一的主武器必須飛機和地面都能打（2026-12-16 規則）` });
    const real = ctx.table && ctx.table.get(String(ctx.name || "").toUpperCase());
    if (real) out.push({ sev: "info", en: `Weapon table (skill/FA_JT_weapons.MD): ${ctx.name} = ${real.real}. File names are not trusted; the game shows ot_names`,
      zh: `武器對照表（skill/FA_JT_weapons.MD）：${ctx.name} = ${real.real}。不要相信檔名，遊戲顯示的是 ot_names` });
    if (f & 0x80) out.push({ sev: "info", en: `Gun: on aircraft the pilot's fixed guns with this JT must be Primary; Secondary + Automatic Slewing only for gunner turrets (MT8). Range for MT secondaries = Max range (PROJ22)`,
      zh: `機砲：裝在飛機上時，駕駛員的固定機砲必須是主武器；只有機槍手砲塔才用「副武器 + 自動旋轉」（MT8）。MT 副武器的射程 = 最大射程（PROJ22）` });
    out.push(...namesCheck(jt, ctx.name));
    return out;
  }

  // ---------- small HTML panel shared by the editors ----------
  // host: element; list: results; L(en, zh): language picker; onFix(): called after a fix ran
  function render(host, list, L, onFix, title) {
    if (!host) return;
    const esc = s => String(s).replace(/[&<>"]/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
    const icon = { fail: "✖", warn: "⚠", info: "ℹ" }, col = { fail: "#ff6b6b", warn: "#ffb347", info: "#8fb8ff" };
    const nf = list.filter(x => x.sev === "fail").length, nw = list.filter(x => x.sev === "warn").length;
    const head = nf + nw ? L(`${nf} problem(s), ${nw} warning(s)`, `${nf} 個問題、${nw} 個警告`) : L("All rules pass ✓", "全部規則通過 ✓");
    host.innerHTML = `<div class="fachk"><div class="fachk-h" style="font-weight:600;margin-bottom:6px;color:${nf ? col.fail : nw ? col.warn : "#7fd67f"}">${esc(title || L("Checks", "檢查"))}${L(": ", "：")}${esc(head)}</div>`
      + list.map((x, i) => `<div class="fachk-i" style="display:flex;gap:8px;align-items:flex-start;margin:4px 0;line-height:1.4"><span style="color:${col[x.sev]};min-width:1em">${icon[x.sev]}</span><span style="flex:1">${esc(L(x.en, x.zh))}</span>`
        + (x.fix ? `<button data-fix="${i}" style="white-space:nowrap">${esc(L("Fix: ", "修正：") + L(x.fix.en, x.fix.zh))}</button>` : "") + `</div>`).join("")
      + (list.some(x => x.fix && x.sev !== "info") ? `<button data-fixall style="margin-top:6px">${esc(L("Fix all", "全部修正"))}</button>` : "") + `</div>`;
    host.querySelectorAll("[data-fix]").forEach(b => b.onclick = () => { list[+b.dataset.fix].fix.run(); onFix && onFix(); });
    const all = host.querySelector("[data-fixall]"); if (all) all.onclick = () => { fixAll(list); onFix && onFix(); };
  }
  function fixAll(list) { let n = 0; for (const x of list) if (x.fix && x.sev !== "info") { x.fix.run(); n++; } return n; }
  // the short text for a confirm() before Save / Commit; "" when nothing fails
  function saveWarning(list, L) {
    const bad = list.filter(x => x.sev === "fail"); if (!bad.length) return "";
    return L("This file breaks project rules:\n\n", "這個檔案不符合專案規則：\n\n") + bad.map(x => "• " + L(x.en, x.zh)).join("\n\n");
  }

  const api = { name83, fileNames, namesCheck, flatHits, envRisky, envFix, gunsFromTable, weaponTable, ptChecks, ntChecks, jtChecks, roleText, OUR_SHIPS, LEGACY, render, fixAll, saveWarning, DUAL };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.FAChecks = api;
})(typeof window !== "undefined" ? window : globalThis);

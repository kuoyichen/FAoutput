// AI Editor: flight-logic mind map.
// Reads the .AI source in the editor, splits it into label blocks, follows goto / if / switch / fall-through
// and works out how likely each branch is (percent, chance, switch random, %v = random N cascades).
// Drawn as a left-to-right tree: boxes describe what the block does, the lines carry the probability.
// Uses globals of ai_editor.html: A (FAAI), L, tx, esc, CMD, LAB, Parser, ed, explain, baseName.
"use strict";
const MM = (() => {
  const COLW = 236, GAPX = 150, GAPY = 12;
  const HUES = [205, 140, 32, 280, 350, 175, 55, 250, 15, 100];
  let open = new Set(["#root"]), scale = 1, graph = null, lastSig = "", fresh = true;

  // ------------------------------------------------------------ words
  const NAMES = {
    do_nothing: ["nothing to do", "無事"], do_ir_launch: ["IR missile inbound", "紅外線飛彈來襲"], do_radar_launch: ["radar missile inbound", "雷達飛彈來襲"],
    do_hit: ["hit", "被擊中"], do_evade: ["evade", "要閃避"], do_attack: ["attack", "要攻擊"],
    tgt: ["have target", "有目標"], tgtisplane: ["target is a plane", "目標是飛機"], tgtisfighter: ["target is a fighter", "目標是戰鬥機"], tgtisship: ["target is a ship", "目標是船"],
    tgtahead: ["target ahead", "目標在前方"], tgtfacing: ["target facing me", "目標面向我"], tgthumancontrol: ["target is the player", "目標是玩家"],
    betterspeed: ["I'm faster", "我比較快"], bettertwr: ["I climb better", "我爬升較好"], canclimb: ["can climb", "能爬升"],
    wingcombat: ["wingman fighting", "僚機交戰中"], wingapproach: ["wingman approach", "僚機接近距離"], wm_hspacing_is: ["wingman spacing", "僚機間距"], speed: ["speed", "速度"],
    htotgt: ["target bearing", "目標方向"], h: ["heading", "航向"], p: ["pitch", "俯仰"], b: ["bank", "滾轉"], engagep: ["engage pitch", "交戰俯仰"],
    alt: ["alt", "高度"], hrzdisttotgt: ["ground dist", "水平距離"], disttotgt: ["dist", "距離"], turnradius: ["turn radius", "轉彎半徑"],
    hdiff: ["hdg diff", "航向差"], pdiff: ["pitch diff", "俯仰差"], altdiff: ["alt diff", "高度差"], speeddiff: ["speed diff", "速度差"], tgtoffbeam: ["target off nose", "目標偏離機頭角"],
  };
  const nm = v => { const n = NAMES[v.toLowerCase()]; return n ? L(n[0], n[1]) : v; };
  const OPW = { "&&": [" and ", " 且 "], "||": [" or ", " 或 "] };
  function txt(toks) {
    const out = [];
    for (let i = 0; i < toks.length; i++) {
      const t = toks[i], lv = t.v.toLowerCase();
      if (t.k === "op" && OPW[t.v]) out.push(L(...OPW[t.v]).trim());
      else if (t.k === "id" && lv === "not") out.push(L("not", "非"));
      else if (t.k === "id") out.push(nm(t.v));
      else if (t.k === "num" && t.v === "2147483647") out.push("any");
      else out.push(t.v);
    }
    return out.join(" ").replace(/非 /g, "非");
  }
  const short = (s, n = 40) => s.length > n ? s.slice(0, n - 1) + "…" : s;
  const speedTxt = a => { const lv = a.map(t => t.v.toLowerCase()).join(" ");
    return lv === "corner" ? L("corner speed", "最佳轉彎速度") : lv === "maxspeed" ? L("full speed", "全速") : lv === "minspeed" ? L("slowest", "最低速") : lv ? L("speed ", "速度 ") + txt(a) : ""; };
  const timeTxt = a => { const s = txt(a); return !s || s === "0" ? "" : L(`${s} s`, `${s} 秒`); };
  const isAny = a => a.length === 1 && (a[0].v.toLowerCase() === "any" || a[0].v === "2147483647");
  const join = parts => parts.filter(Boolean).join(L(", ", "，"));
  function splitArgs(toks) {
    const t = toks.slice(), out = [];
    while (t.length) { const n0 = t.length; const first = t[0]; try { new Parser().expr(t); } catch (e) { out.push(t.splice(0)); break; } out.push(toks.slice(toks.indexOf(first), toks.indexOf(first) + n0 - t.length)); }
    return out;
  }
  function hdgTxt(a) {
    const lv = a.map(t => t.v.toLowerCase());
    if (lv.length === 1 && lv[0] === "h") return L("keep heading", "保持航向");
    if (lv.length === 3 && lv[0] === "h" && (lv[1] === "+" || lv[1] === "-") && a[2].k === "num") { const d = +a[2].v * (lv[1] === "-" ? -1 : 1); return d >= 0 ? L(`turn ${d}° right`, `右轉 ${d}°`) : L(`turn ${-d}° left`, `左轉 ${-d}°`); }
    if (lv.length === 1 && lv[0] === "htotgt") return L("turn to the target", "轉向目標");
    if (lv.length === 3 && lv[0] === "htotgt" && lv[2] === "180") return L("turn away from the target", "背向目標");
    if (lv[0] === "h" && lv.length > 1) return L(`heading ${txt(a)}`, `目前航向 ${txt(a.slice(1))}`);
    return L(`heading ${txt(a)}`, `航向 ${txt(a)}`);
  }
  const degTxt = a => a.length === 1 && a[0].k === "num" ? a[0].v + "°" : txt(a);
  function describe(cmd, args) {
    const a = splitArgs(args), lv = cmd.toLowerCase(), g = i => a[i] || [], s = i => txt(g(i));
    switch (lv) {
      case "move": {
        const pv = s(1); const pitch = pv === "0" ? L("level", "平飛") : pv === "90" ? L("straight up", "垂直爬升") : pv === "-90" ? L("straight down", "垂直俯衝") : L(`pitch ${degTxt(g(1))}`, `俯仰 ${degTxt(g(1))}`);
        return join([hdgTxt(g(0)), pitch, isAny(g(2)) ? "" : (s(2) === "180" ? L("inverted", "背飛") : L(`roll ${s(2)}°`, `滾轉 ${s(2)}°`)), speedTxt(g(3)), timeTxt(g(4))]);
      }
      case "movetoalt": return join([hdgTxt(g(0)), L(`climb/descend to ${s(1)} ft`, `爬升／下降到 ${s(1)} ft`), speedTxt(g(2)), timeTxt(g(3))]);
      case "homepos": {
        const x = s(0), y = s(1), z = s(2);
        if (x === "0" && y === "0" && z === "0") return join([L("fly straight at the target", "直接飛向目標"), speedTxt(g(3)), timeTxt(g(4))]);
        return join([L("fly to a point near the target", "飛到目標附近的點"), y !== "0" ? L(`${y} ft above`, `上方 ${y} ft`) : "", x !== "0" ? L(`${x} ft to the side`, `側面 ${x} ft`) : "", z !== "0" ? L(`${z} ft fore/aft`, `前後 ${z} ft`) : "", speedTxt(g(3)), timeTxt(g(4))]);
      }
      case "homeangle": return join([L(`fly at the target, offset ${s(0)}°, pitch ${s(1)}°`, `朝目標飛，偏 ${s(0)}°、俯仰 ${s(1)}°`), timeTxt(g(4))]);
      case "jink": return join([L("jink (weave)", "蛇行閃避"), hdgTxt(g(0)), L(`pitch ${degTxt(g(1))}`, `俯仰 ${degTxt(g(1))}`), L(`±${degTxt(g(2))} / ±${degTxt(g(3))}`, `水平 ±${degTxt(g(2))}、垂直 ±${degTxt(g(3))}`), speedTxt(g(6)), timeTxt(g(7))]);
      case "yoyo": return join([L(`high yo-yo ${s(0)}°`, `高 yo-yo ${s(0)}°`), speedTxt(g(1)), timeTxt(g(2))]);
      case "immelman": return L("Immelmann (half loop up, roll out)", "殷麥曼翻轉（向上半筋斗後改平）");
      case "invert": return L("roll inverted", "翻成背飛");
      case "btoh": return L("roll wings level", "改平機翼");
      case "circle": return L("orbit", "繞圈盤旋");
      case "wm_break": return L(`wingman: break to heading ${s(0)}, pitch ${s(1)}`, `命令僚機脫離：航向 ${s(0)}、俯仰 ${s(1)}`);
      case "wm_approach": return L(`wingman: approach offset ${s(0)}°, pitch ${s(1)}`, `命令僚機接近：偏 ${s(0)}°、俯仰 ${s(1)}`);
      case "wm_hspacing": return L(`wingman: keep ${s(0)} ft apart`, `命令僚機保持 ${s(0)} ft 間距`);
    }
    const c = CMD[lv]; const d = c ? tx(c[1]).split(/[.。]/)[0] : "";
    return cmd + (args.length ? " " + txt(args) : "") + (d ? " — " + d : "");
  }

  // ------------------------------------------------------------ probabilities
  // a probability is a 4-vector (skill 0..3) so that chance AABBCCDD fits
  const V = x => [x, x, x, x], mul = (a, b) => a.map((x, i) => x * b[i]), sub1 = a => a.map(x => 1 - x), add = (a, b) => a.map((x, i) => x + b[i]);
  const zero = a => a.every(x => x < 1e-9), one = a => a.every(x => x > 1 - 1e-9);
  function pct(v) {
    const r = v.map(x => Math.round(x * 1000) / 10), f = x => (Math.abs(x - Math.round(x)) < 0.05 ? Math.round(x) : x.toFixed(1)) + "";
    return r.every(x => x === r[0]) ? f(r[0]) + "%" : r.map(f).join("/") + "%";
  }
  // split a condition into a random part (vector) and a text part
  function cond(toks, vars) {
    const res = { p: V(1), text: [], rnd: false, varCut: null };
    if (!toks.length) return res;
    if (toks.some(t => t.k === "op" && t.v === "||")) { res.text.push(txt(toks)); return res; }
    const terms = [[]]; for (const t of toks) { if (t.k === "op" && t.v === "&&") terms.push([]); else terms[terms.length - 1].push(t); }
    for (const tm of terms) {
      const lv = tm.map(t => t.k === "id" ? t.v.toLowerCase() : t.v);
      if (lv.length === 2 && lv[0] === "percent" && tm[1].k === "num") { res.p = mul(res.p, V(+tm[1].v / 100)); res.rnd = true; continue; }
      if (lv.length === 2 && lv[0] === "chance" && tm[1].k === "num") { const s = String(tm[1].v).padStart(8, "0"); res.p = mul(res.p, [0, 2, 4, 6].map(i => +s.substr(i, 2) / 100)); res.rnd = true; continue; }
      if (lv.length === 4 && lv[0] === "random" && tm[1].k === "num" && tm[3].k === "num") {
        const N = +tm[1].v, k = +tm[3].v, op = lv[2];
        const n = op === "<" ? k : op === "<=" ? k + 1 : op === ">" ? N - 1 - k : op === ">=" ? N - k : op === "==" ? 1 : NaN;
        if (!isNaN(n)) { res.p = mul(res.p, V(Math.max(0, Math.min(N, n)) / N)); res.rnd = true; continue; }
      }
      if (lv.length === 3 && tm[0].k === "var" && (lv[1] === "<" || lv[1] === "<=") && tm[2].k === "num" && vars[tm[0].v.toLowerCase()]) {
        const r = vars[tm[0].v.toLowerCase()], k = +tm[2].v + (lv[1] === "<=" ? 1 : 0);
        res.p = mul(res.p, V(Math.max(0, Math.min(r.N, k) - r.lo) / Math.max(1, r.N - r.lo))); res.rnd = true;
        if (terms.length === 1) res.varCut = [tm[0].v.toLowerCase(), k];
        continue;
      }
      res.text.push(txt(tm));
    }
    return res;
  }

  // ------------------------------------------------------------ source → graph
  function build(text) {
    const lines = text.replace(/\r/g, "").split("\n");
    const nodes = [], byName = {};
    let n = null;
    const newNode = (name, li) => { n = { name, key: name == null ? "#root" : name.toLowerCase(), line: li, man: "", acts: [], edges: [], end: null, cmt: "" }; nodes.push(n); if (name != null) byName[n.key] = n; };
    newNode(null, 0);
    let st = { rem: V(1), fz: false, dead: false, branched: false }, ifs = [], vars = {}, pending = [];
    const edge = (to, c, eff, local, kind) => n.edges.push({ to: to.toLowerCase(), label: to, c, eff, local, kind, after: st.branched });
    const ctxText = () => ifs.flatMap(f => f.inElse ? (f.c.text.length ? [L("not ", "非") + "(" + f.c.text.join(L(" and ", " 且 ")) + ")"] : []) : f.c.text);
    const addEdge = (to, c, kind) => {
      const pc = c ? c.p : V(1), texts = [...ctxText(), ...(c ? c.text : [])];
      const eff = mul(st.rem, pc), fuzzy = st.fz || texts.length > 0;
      const local = !st.fz ? (one(eff) ? null : eff) : (c && c.rnd ? pc : null);
      edge(to, { text: texts, rnd: (c && c.rnd) || ifs.some(f => f.c.rnd) }, fuzzy ? null : eff, local, kind);
      return { eff, fuzzy, hasText: c && c.text.length > 0 };
    };
    lines.forEach((raw, li) => {
      const t0 = raw.trim(), low = t0.toLowerCase();
      if (t0.startsWith(";")) { pending.push(t0.replace(/^;+\s?/, "").replace(/^[-*]{3,}\s*/, "").replace(/\s*[-*]{3,}$/, "")); return; }
      if (!t0) { return; }
      if (/^\s*#/.test(raw)) return;
      // directives
      if (low.startsWith(".if") || low.startsWith(".else") || low.startsWith(".endif")) {
        let toks = []; try { toks = low.startsWith(".if") ? [0, ...A.tokenize(t0.slice(3), false)] : []; } catch (e) { toks = [0]; }
        if (st.dead && !ifs.length) return;
        if (low.startsWith(".if")) {
          const c = cond(toks.slice(1), vars); const f = { c, saved: { ...st, rem: st.rem.slice() }, then: null };
          ifs.push(f); st = { ...st, rem: mul(st.rem, c.p), fz: st.fz || c.text.length > 0 };
        } else if (low.startsWith(".else")) {
          const f = ifs[ifs.length - 1]; if (!f) return; f.then = { ...st };
          st = { ...f.saved, rem: mul(f.saved.rem, sub1(f.c.p)), fz: f.saved.fz || f.c.text.length > 0, dead: f.saved.dead };
          f.inElse = true;
        } else {
          const f = ifs.pop(); if (!f) return;
          const thenSt = f.inElse ? f.then : st, elseSt = f.inElse ? st : { ...f.saved, rem: mul(f.saved.rem, sub1(f.c.p)), fz: f.saved.fz || f.c.text.length > 0 };
          const td = thenSt.dead, edd = elseSt.dead;
          if (td && edd) st = { ...st, dead: true };
          else if (td) st = { ...elseSt, dead: false };
          else if (edd) st = { ...thenSt, dead: false };
          else st = { rem: add(thenSt.rem, elseSt.rem), fz: thenSt.fz || elseSt.fz, dead: false, branched: true };
          st.branched = true;
          if (td && !f.inElse && f.c.varCut && vars[f.c.varCut[0]]) vars[f.c.varCut[0]].lo = Math.max(vars[f.c.varCut[0]].lo, f.c.varCut[1]);
        }
        return;
      }
      let toks; try { toks = A.tokenize(raw, false); } catch (e) { return; }
      let i = 0;
      while (toks.length - i >= 2 && toks[i].k === "id" && toks[i + 1].k === "op" && toks[i + 1].v === ":") {
        const name = toks[i].v;
        if (!st.dead && !ifs.length) addEdge(name, null, "next");
        else if (!st.dead) addEdge(name, null, "next");
        newNode(name, li); n.cmt = pending.filter(s => s.trim() && !/^code for /i.test(s.trim())).join("\n"); pending = [];
        st = { rem: V(1), fz: false, dead: false, branched: false }; ifs = []; i += 2;
      }
      pending = [];
      if (i >= toks.length || st.dead) return;
      // if-chains
      const conds = [];
      while (i < toks.length && toks[i].k === "id" && toks[i].v.toLowerCase() === "if") {
        const rest = toks.slice(i + 1), n0 = rest.length; try { new Parser().expr(rest); } catch (e) { return; }
        conds.push(...(conds.length ? [{ k: "op", v: "&&" }] : []), ...toks.slice(i + 1, i + 1 + n0 - rest.length)); i += 1 + n0 - rest.length;
      }
      if (i >= toks.length) return;
      const c = conds.length ? cond(conds, vars) : null, s = toks.slice(i), w = s[0].v.toLowerCase();
      const after = r => {           // a conditional jump that was not taken
        if (!c) { st.dead = true; return; }
        st.branched = true;
        if (r.hasText || st.fz) st.fz = true; else st.rem = mul(st.rem, sub1(c.p));
        if (c.varCut && vars[c.varCut[0]] && !c.text.length) vars[c.varCut[0]].lo = Math.max(vars[c.varCut[0]].lo, c.varCut[1]);
      };
      if (w === "goto" && s[1]) { const r = addEdge(s[1].v, c, "goto"); if (!c && !ifs.length) st.dead = true; else if (!c && ifs.length) st.dead = true; else after(r); return; }
      if (w === "switch") {
        const rest = s.slice(1), n0 = rest.length; try { new Parser().expr(rest); } catch (e) { return; }
        const ex = s.slice(1, 1 + n0 - rest.length), labs = rest.filter(z => z.k === "id").map(z => z.v);
        const isRnd = ex.length === 2 && ex[0].v.toLowerCase() === "random" && ex[1].k === "num";
        const N = isRnd ? +ex[1].v : labs.length, cp = c ? c.p : V(1), extra = c ? c.text : [];
        const seen = {};
        labs.forEach((lb, k) => {
          const key = lb.toLowerCase();
          if (isRnd) {
            if (seen[key]) { seen[key].eff && (seen[key].eff = add(seen[key].eff, mul(mul(st.rem, cp), V(1 / N)))); seen[key].local = add(seen[key].local, V(1 / N)); return; }
            const e = addEdge(lb, { p: mul(cp, V(1 / N)), text: extra, rnd: true }, "switch"); seen[key] = n.edges[n.edges.length - 1];
          } else edge(lb, { text: [...ctxText(), ...extra, txt(ex) + " = " + k] }, null, null, "switch");
        });
        if (isRnd) { const left = Math.max(0, N - labs.length) / N; st.branched = true; if (c && !st.fz && !c.text.length) st.rem = mul(st.rem, sub1(mul(cp, V(1 - left)))); else if (!c && !st.fz) st.rem = mul(st.rem, V(left)); else st.fz = true; if (!c && left === 0) st.dead = true; }
        else { st.fz = true; st.branched = true; }
        return;
      }
      if (w === "restart" || w === "exit") {
        const lab = w === "restart" ? L("↻ restart (next round from the top)", "↻ restart（下一輪從頭判斷）") : L("⏹ exit (hand back to the game)", "⏹ exit（交還給遊戲）");
        if (!c && !ifs.length) { n.end = lab; st.dead = true; return; }
        const r = { hasText: c && c.text.length > 0 };
        const parts = [...ctxText(), ...(c ? c.text : [])], pp = c && c.rnd ? pct(c.p) : "";
        n.acts.push({ cond: [pp, ...parts].filter(Boolean).join(L(" and ", " 且 ")), text: w === "restart" ? L("↻ restart", "↻ restart") : L("⏹ exit", "⏹ exit") });
        if (!c) { st.dead = true; } else after(r);
        return;
      }
      if (s[0].k === "var") {
        const v = s[0].v.toLowerCase(), e = s.slice(2);
        if (e.length === 2 && e[0].v.toLowerCase() === "random" && e[1].k === "num") vars[v] = { N: +e[1].v, lo: 0 };
        else if (vars[v] && !(e.length >= 1 && e[0].v.toLowerCase() === v)) delete vars[v];
        return;
      }
      if (w === "maneuver") { const str = s.find(z => z.k === "str"); if (str) n.man = n.man || str.v.slice(1, -1).split(";")[0]; return; }
      const parts = [...ctxText(), ...(c ? c.text : [])], pp = c && c.rnd ? pct(c.p) : "";
      n.acts.push({ cond: [pp, ...parts].filter(Boolean).join(L(" and ", " 且 ")), text: describe(s[0].v, s.slice(1)) });
    });
    // merge edges to the same target with known probabilities
    for (const nd of nodes) {
      const out = [];
      for (const e of nd.edges) {
        const o = out.find(x => x.to === e.to);
        if (!o) { out.push({ ...e, c: { ...e.c, text: e.c.text.slice() } }); continue; }
        if (o.eff && e.eff) { o.eff = add(o.eff, e.eff); continue; }
        // several ways to the same box: "a or b or …"
        const ta = o.c.text.length ? o.c.text.join(L(" and ", " 且 ")) : (o.eff || o.local ? pct(o.eff || o.local) : L("otherwise", "否則"));
        const tb = e.c.text.length ? e.c.text.join(L(" and ", " 且 ")) : (e.eff || e.local ? pct(e.eff || e.local) : L("otherwise", "否則"));
        const sep = L(" | ", "｜"); o.c.text = [[...new Set([...ta.split(sep), ...tb.split(sep)])].join(sep)]; o.eff = null; o.local = null; o.after = o.after && e.after;
      }
      nd.edges = out.filter(e => !(e.eff && zero(e.eff)));
    }
    // the label notes in the editor describe the stock fighter program
    const fighter = /fighter/i.test(lines.slice(0, 12).join("\n")) || /^(F|F117|MOTH)$/i.test(baseName());
    return { nodes, byName, fighter };
  }

  // ------------------------------------------------------------ tree + layout
  function tree(g) {
    // breadth-first: a box is drawn in full under the parent nearest the start; elsewhere it is a ↪ reference
    const owner = {}, q = [];
    const claim = (nd, from) => { if (!(nd.key in owner)) { owner[nd.key] = from; q.push(nd); } };
    claim(g.nodes[0], null);
    const flood = () => { while (q.length) { const nd = q.shift(); for (const e of nd.edges) { const to = g.byName[e.to]; if (to) claim(to, nd.key); } } };
    flood();
    const rest = g.nodes.filter(nd => !(nd.key in owner));
    for (const nd of rest) if (!(nd.key in owner)) { claim(nd, "#unreached"); flood(); }
    const done = new Set();
    const mk = (nd, via, depth, path, parentKey) => {
      const t = { nd, via, depth, kids: [], ref: false, id: path };
      if (done.has(nd.key) || owner[nd.key] !== parentKey) { t.ref = true; return t; }
      done.add(nd.key);
      nd.edges.forEach(e => {
        const to = g.byName[e.to];
        if (!to) { t.kids.push({ nd: { key: "?" + e.to, name: e.label, missing: true, edges: [], acts: [] }, via: e, depth: depth + 1, kids: [], ref: true, id: path + "/" + e.to }); return; }
        t.kids.push(mk(to, e, depth + 1, path + "/" + to.key, nd.key));
      });
      return t;
    };
    const root = mk(g.nodes[0], null, 0, "#root", null);
    const lost = rest.filter(nd => owner[nd.key] === "#unreached");
    if (lost.length) {
      const grp = { nd: { key: "#unreached", name: null, group: true, edges: [], acts: [] }, via: { c: { text: [] }, eff: null, kind: "none" }, depth: 1, kids: [], ref: false, id: "#root/#unreached" };
      for (const nd of lost) grp.kids.push(mk(nd, { c: { text: [] }, eff: null, kind: "none" }, 2, grp.id + "/" + nd.key, "#unreached"));
      root.kids.push(grp);
    }
    return root;
  }
  function edgeLabel(e) {
    if (!e) return "";
    const c = e.c || { text: [] }; let p = "";
    if (e.eff && !one(e.eff)) p = pct(e.eff);
    else if (!e.eff && e.local) p = pct(e.local);
    const t = c.text.join(L(" and ", " 且 "));
    let h = p ? '<b>' + esc(p) + "</b>" : "";
    if (t) h += (h ? " " : "") + '<span>' + esc(short(t, 46)) + "</span>";
    else if (!p && e.kind === "next") h = '<span class="mm-other">' + esc(e.after ? L("otherwise", "否則") : L("then", "接著")) + "</span>";
    else if (!p && e.kind === "goto" && e.after) h = '<span class="mm-other">' + esc(L("otherwise", "否則")) + "</span>";
    return h;
  }
  function nodeHtml(t, hue) {
    const nd = t.nd;
    if (nd.group) return '<div class="mm-t">' + esc(L("Not reached", "不會執行到")) + '</div><div class="mm-d">' + esc(L("Blocks no jump leads to (left-over code).", "沒有任何跳轉會到這些區塊（殘留的程式）。")) + "</div>";
    if (t.ref) return nd.missing ? '<div class="mm-t bad">⚠ ' + esc(nd.name) + '</div><div class="mm-d">' + esc(L("label not defined", "標籤不存在")) + "</div>" : '<div class="mm-t">↪ ' + esc(nd.name) + "</div>";
    const lv = nd.key, title = nd.name == null ? baseName() + ".AI" : nd.name;
    let h = '<div class="mm-t">' + esc(title) + (nd.man ? ' <span class="mm-man">' + esc(nd.man) + "</span>" : "") + "</div>";
    let d = nd.name == null ? L("Start of every round: checks the current mode and jumps to its section.", "每一輪從這裡開始：判斷目前狀態，跳到對應的段落。") : (graph.fighter && LAB[lv] && LAB[lv].en ? tx(LAB[lv]) : "");
    if (!d && nd.cmt) d = nd.cmt.split("\n").slice(0, 2).join(" ");
    if (d) h += '<div class="mm-d">' + esc(short(d, 150)) + "</div>";
    const acts = nd.acts.slice(0, 6);
    if (acts.length) h += '<ul class="mm-a">' + acts.map(a => "<li>" + (a.cond ? '<i>' + esc(L("if ", "若 ") + short(a.cond, 40)) + L(": ", "：") + "</i>" : "") + esc(a.text) + "</li>").join("") + (nd.acts.length > 6 ? '<li class="mm-more">' + esc(L(`… ${nd.acts.length - 6} more`, `…還有 ${nd.acts.length - 6} 項`)) + "</li>" : "") + "</ul>";
    if (nd.end) h += '<div class="mm-end">' + esc(nd.end) + "</div>";
    return h;
  }

  function draw(anchor) {
    const host = document.getElementById("mmCanvas"); if (!host) return;
    if (!graph) { host.innerHTML = ""; return; }
    const root = tree(graph);
    // mark "otherwise" edges: an edge after another branch of the same node
    const vis = [];
    const walk = (t, hue) => {
      vis.push(t); t.hue = hue;
      if (!t.ref && open.has(t.id)) t.kids.forEach((k, i) => walk(k, t.depth === 0 ? HUES[i % HUES.length] : hue));
    };
    walk(root, 205);
    host.innerHTML = "";
    const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg"); svg.classList.add("mm-svg"); host.appendChild(svg);
    for (const t of vis) {
      const el = document.createElement("div");
      el.className = "mm-n" + (t.ref ? " mm-ref" : "") + (t.depth === 0 ? " mm-root" : "") + (t.nd.group ? " mm-grp" : "");
      el.style.setProperty("--h", t.hue); el.dataset.id = t.id;
      el.innerHTML = nodeHtml(t);
      if (!t.ref && t.kids.length) {
        const b = document.createElement("button"); b.className = "mm-tg"; const isOpen = open.has(t.id);
        b.textContent = isOpen ? "‹" : "› " + t.kids.length; b.title = isOpen ? L("Collapse", "收合") : L("Expand", "展開");
        b.onclick = ev => { ev.stopPropagation(); const wrap = document.getElementById("mmWrap"); const sy = t.y * scale - wrap.scrollTop, sx = t.x * scale - wrap.scrollLeft;
          if (isOpen) open.delete(t.id); else open.add(t.id); draw({ id: t.id, sy, sx }); };
        el.appendChild(b);
      }
      el.onclick = () => jump(t);
      host.appendChild(el); t.el = el;
      if (t.via && t.depth > 0) { const lb = document.createElement("div"); lb.className = "mm-l"; lb.innerHTML = edgeLabel(t.via); host.appendChild(lb); t.lb = lb; }
    }
    // layout
    for (const t of vis) { t.w = t.el.offsetWidth; t.h = t.el.offsetHeight; }
    let y = 8;
    const place = t => {
      t.x = 10 + t.depth * (COLW + GAPX);
      const kids = !t.ref && open.has(t.id) ? t.kids : [];
      if (!kids.length) { t.y = y; y += t.h + GAPY; return; }
      const y0 = y; kids.forEach(place);
      const top = kids[0].y + kids[0].h / 2, bot = kids[kids.length - 1].y + kids[kids.length - 1].h / 2;
      t.y = Math.max(y0, (top + bot) / 2 - t.h / 2);
      if (t.y + t.h + GAPY > y) { const dy = t.y + t.h + GAPY - y; y += dy; }
    };
    place(root);
    let W = 0, H = 0, paths = "";
    for (const t of vis) {
      t.el.style.left = t.x + "px"; t.el.style.top = t.y + "px"; W = Math.max(W, t.x + t.w + 20); H = Math.max(H, t.y + t.h + 10);
      const kids = !t.ref && open.has(t.id) ? t.kids : [];
      for (const k of kids) {
        const x1 = t.x + t.w, y1 = t.y + t.h / 2, x2 = k.x, y2 = k.y + Math.min(k.h / 2, 18), mx = (x1 + x2) / 2;
        paths += `<path d="M${x1},${y1} C${mx},${y1} ${mx},${y2} ${x2},${y2}" stroke="hsl(${k.hue} 55% 60% / .75)"${k.ref ? ' stroke-dasharray="4 4"' : ""}/>`;
        if (k.lb) { k.lb.style.left = (x2 - 66) + "px"; k.lb.style.top = y2 + "px"; }
      }
    }
    svg.setAttribute("width", W); svg.setAttribute("height", H); svg.innerHTML = paths;
    host.style.width = W + "px"; host.style.height = H + "px";
    host.style.transform = `scale(${scale})`;
    const sz = document.getElementById("mmSize"); if (sz) { sz.style.width = W * scale + "px"; sz.style.height = H * scale + "px"; }
    const wrap = document.getElementById("mmWrap");
    if (anchor) {
      const a = vis.find(t => t.id === (anchor.id || "#root")) || root;
      if (anchor.sy != null) {
        wrap.scrollTop = a.y * scale - anchor.sy; wrap.scrollLeft = a.x * scale - anchor.sx;
        const need = (a.x + 2 * COLW + GAPX + 20) * scale - wrap.clientWidth;   // show the new column too
        if (open.has(a.id) && wrap.scrollLeft < need) wrap.scrollLeft = Math.min(need, Math.max(0, a.x * scale - 20));
      }
      else { wrap.scrollTop = (a.y + a.h / 2) * scale - wrap.clientHeight / 2; wrap.scrollLeft = Math.max(0, a.x * scale - 40); }
    }
  }
  function jump(t) {
    const nd = t.nd; if (nd.group || nd.missing) return;
    const target = t.ref ? graph.byName[nd.key] : nd; if (!target) return;
    if (t.ref) { // show the original box instead
      const path = findPath(tree(graph), target.key); if (!path) return;
      path.forEach(id => open.add(id)); draw({ id: path[path.length - 1] });
      const el = document.querySelector('.mm-n[data-id="' + CSS.escape(path[path.length - 1]) + '"]');
      if (el) { el.classList.add("mm-flash"); setTimeout(() => el.classList.remove("mm-flash"), 1600); }
      return;
    }
    const li = target.line, pos = ed.value.split("\n").slice(0, li).join("\n").length + (li ? 1 : 0);
    ed.focus({ preventScroll: true }); ed.setSelectionRange(pos, pos); ed.scrollTop = Math.max(0, li * 19 - 60); ed.dispatchEvent(new Event("scroll"));
    explain(li, 0);
    document.getElementById("edBox").scrollIntoView({ behavior: "smooth", block: "nearest" });
  }
  function findPath(root, key) {
    const st = [];
    const rec = t => { if (t.nd.key === key && !t.ref) { st.push(t.id); return true; } for (const k of t.kids) { st.push(t.id); if (rec(k)) return true; st.pop(); } return false; };
    return rec(root) ? st : null;
  }
  function update() {
    const sig = ed.value + "|" + FAI18N.lang;
    if (sig === lastSig) return; lastSig = sig;
    const first = !graph || fresh; fresh = false;
    try { graph = build(ed.value); } catch (e) { console.error(e); graph = null; }
    draw(first ? { id: "#root" } : null);
  }
  function setAll(on) {
    if (!graph) return;
    open = new Set(["#root"]);
    if (on) { const rec = t => { if (!t.ref && t.kids.length) { open.add(t.id); t.kids.forEach(rec); } }; rec(tree(graph)); }
    draw({ id: "#root" });
  }
  function zoom(f) { const w = document.getElementById("mmWrap"), cx = (w.scrollLeft + w.clientWidth / 2) / scale, cy = (w.scrollTop + w.clientHeight / 2) / scale; scale = f ? Math.max(0.3, Math.min(1.6, scale * f)) : 1; draw(); w.scrollLeft = cx * scale - w.clientWidth / 2; w.scrollTop = cy * scale - w.clientHeight / 2; }
  function reset() { open = new Set(["#root"]); lastSig = ""; fresh = true; }
  return { update, draw, setAll, zoom, reset, build, pct };
})();

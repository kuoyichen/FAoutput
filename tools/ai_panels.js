// AI Editor: show / hide / reorder / resize the three panels (map, explanation, source).
// Toolbar chips: tick to show, drag sideways to change the order; a layout picker; drag the gutters to resize.
// Saved per browser in localStorage. Under 1000 px wide the visible panels just stack in the chosen order.
"use strict";
(() => {
  const P = {
    map: { el: document.getElementById("mmSec"), en: "Map", zh: "心智圖" },
    side: { el: document.querySelector("main > aside"), en: "Explain", zh: "說明" },
    ed: { el: document.getElementById("edBox"), en: "Source", zh: "原始碼" },
  };
  const main = document.querySelector("main"), header = document.querySelector("header");
  const LAYOUTS = [["main-left", "1 big left + rest right", "左一大、右邊其餘"], ["main-top", "1 big top + rest below", "上一大、下面其餘"], ["cols", "Side by side", "並排（直欄）"], ["rows", "Stacked", "上下堆疊"]];
  const DEF = { order: ["map", "side", "ed"], vis: { map: true, side: true, ed: true }, layout: "main-left", a: 0.5, b: 0.5, c1: 1 / 3, c2: 2 / 3 };
  let S = JSON.parse(JSON.stringify(DEF));
  try { const t = JSON.parse(localStorage.getItem("aiEditorPanels") || "null"); if (t && Array.isArray(t.order) && t.order.length === 3) S = Object.assign(S, t); } catch (e) {}
  const save = () => { try { localStorage.setItem("aiEditorPanels", JSON.stringify(S)); } catch (e) {} };
  const L = (en, zh) => FAI18N.L(en, zh), GAP = 12, clamp = (v, lo, hi) => Math.max(lo, Math.min(hi, v));

  // ---------------------------------------------------------------- toolbar
  const bar = document.createElement("span"); bar.id = "panelBar";
  document.getElementById("langSlot").before(bar);
  function buildBar() {
    bar.innerHTML = "";
    const lab = document.createElement("span"); lab.className = "pbl"; lab.textContent = L("Panels", "面板"); bar.append(lab);
    for (const k of S.order) {
      const c = document.createElement("label"); c.className = "pchip" + (S.vis[k] ? " on" : ""); c.dataset.k = k;
      c.title = L("Tick to show or hide. Drag sideways to change the order.", "勾選顯示或隱藏，左右拖曳改變順序。");
      const cb = document.createElement("input"); cb.type = "checkbox"; cb.checked = !!S.vis[k];
      cb.onchange = () => {
        if (!cb.checked && Object.values(S.vis).filter(Boolean).length === 1) { cb.checked = true; return; }   // keep one
        S.vis[k] = cb.checked; save(); buildBar(); layout();
      };
      const grip = document.createElement("span"); grip.className = "grip"; grip.textContent = "⠿";
      c.append(grip, cb, document.createTextNode(" " + L(P[k].en, P[k].zh)));
      dragChip(c); bar.append(c);
    }
    const sel = document.createElement("select"); sel.title = L("Arrangement", "排列方式");
    for (const [v, en, zh] of LAYOUTS) { const o = document.createElement("option"); o.value = v; o.textContent = L(en, zh); sel.append(o); }
    sel.value = S.layout; sel.onchange = () => { S.layout = sel.value; save(); layout(); };
    const rs = document.createElement("button"); rs.textContent = "↺"; rs.title = L("Reset the panels", "面板恢復預設");
    rs.onclick = () => { S = JSON.parse(JSON.stringify(DEF)); save(); buildBar(); layout(); };
    bar.append(sel, rs);
  }
  // drag a chip left/right to reorder (mouse and touch)
  function dragChip(c) {
    c.addEventListener("pointerdown", e => {
      if (e.target.tagName === "INPUT") return;
      const x0 = e.clientX; let moved = false;
      const mv = ev => {
        if (!moved && Math.abs(ev.clientX - x0) < 6) return;
        if (!moved) { moved = true; c.classList.add("drag"); }
        ev.preventDefault();
        const chips = [...bar.querySelectorAll(".pchip")];
        const others = chips.filter(z => z !== c);
        let idx = others.findIndex(z => { const r = z.getBoundingClientRect(); return ev.clientX < r.left + r.width / 2; });
        if (idx < 0) idx = others.length;
        const order = others.map(z => z.dataset.k); order.splice(idx, 0, c.dataset.k);
        if (order.join() !== S.order.join()) { S.order = order; const ref = others[idx] || null; if (ref) bar.insertBefore(c, ref); else others[others.length - 1].after(c); layout(); }
      };
      const up = () => { window.removeEventListener("pointermove", mv); window.removeEventListener("pointerup", up); window.removeEventListener("pointercancel", up); if (moved) { c.classList.remove("drag"); save(); c.addEventListener("click", ev => ev.preventDefault(), { once: true, capture: true }); } };
      window.addEventListener("pointermove", mv); window.addEventListener("pointerup", up); window.addEventListener("pointercancel", up);
    });
  }

  // ---------------------------------------------------------------- layout
  const gutters = []; let dragging = null;
  function gutter(dir, key, toFrac) {
    const g = document.createElement("div"); g.className = "pgut " + dir + (dragging === key ? " act" : ""); main.append(g); gutters.push(g);
    g.addEventListener("pointerdown", e => {
      e.preventDefault(); document.body.style.userSelect = "none"; dragging = key;
      const mv = ev => { ev.preventDefault(); const r = main.getBoundingClientRect(); const f = toFrac(ev, r); if (f != null) { S[key] = f; if (key === "c1" && S.c2 - f < 0.12) S.c2 = Math.min(0.88, f + 0.12); if (key === "c2" && f - S.c1 < 0.12) S.c1 = Math.max(0.12, f - 0.12); layout(); } };
      const up = () => { window.removeEventListener("pointermove", mv); window.removeEventListener("pointerup", up); window.removeEventListener("pointercancel", up); document.body.style.userSelect = ""; dragging = null; layout(); save(); };
      window.addEventListener("pointermove", mv); window.addEventListener("pointerup", up); window.addEventListener("pointercancel", up);
    });
    return g;
  }
  const narrow = () => window.innerWidth <= 1000;
  function layout() {
    gutters.splice(0).forEach(g => g.remove());
    const vis = S.order.filter(k => S.vis[k]);
    for (const k in P) P[k].el.style.display = S.vis[k] ? "" : "none";
    if (narrow()) {
      main.classList.remove("free"); main.style.height = "";
      for (const k in P) { const s = P[k].el.style; s.left = s.top = s.width = s.height = ""; s.order = String(S.order.indexOf(k)); }
      return;
    }
    main.classList.add("free");
    main.style.height = Math.max(620, window.innerHeight - header.offsetHeight) + "px";
    const pad = { l: 16, t: 10, r: 16, b: 16 };
    const W = main.clientWidth - pad.l - pad.r, H = main.clientHeight - pad.t - pad.b;
    const put = (k, x, y, w, h) => { const s = P[k].el.style; s.left = pad.l + x + "px"; s.top = pad.t + y + "px"; s.width = Math.max(40, w) + "px"; s.height = Math.max(40, h) + "px"; };
    const gv = (x, y, h, key, from, span) => { const g = gutter("v", key, (ev, r) => clamp((ev.clientX - r.left - pad.l - from) / span, 0.12, 0.88)); Object.assign(g.style, { left: pad.l + x - GAP / 2 - 3 + "px", top: pad.t + y + "px", height: h + "px" }); };
    const gh = (x, y, w, key, from, span) => { const g = gutter("h", key, (ev, r) => clamp((ev.clientY - r.top - pad.t - from) / span, 0.12, 0.88)); Object.assign(g.style, { left: pad.l + x + "px", top: pad.t + y - GAP / 2 - 3 + "px", width: w + "px" }); };
    const n = vis.length, lay = S.layout;
    if (n === 1) { put(vis[0], 0, 0, W, H); return; }
    if (n === 2) {
      if (lay === "main-left" || lay === "cols") { const x = Math.round((W - GAP) * S.a); put(vis[0], 0, 0, x, H); put(vis[1], x + GAP, 0, W - x - GAP, H); gv(x + GAP / 2, 0, H, "a", 0, W); }
      else { const y = Math.round((H - GAP) * S.a); put(vis[0], 0, 0, W, y); put(vis[1], 0, y + GAP, W, H - y - GAP); gh(0, y + GAP / 2, W, "a", 0, H); }
      return;
    }
    if (lay === "main-left") {
      const x = Math.round((W - GAP) * S.a), rw = W - x - GAP, y = Math.round((H - GAP) * S.b);
      put(vis[0], 0, 0, x, H); put(vis[1], x + GAP, 0, rw, y); put(vis[2], x + GAP, y + GAP, rw, H - y - GAP);
      gv(x + GAP / 2, 0, H, "a", 0, W); gh(x + GAP, y + GAP / 2, rw, "b", 0, H);
    } else if (lay === "main-top") {
      const y = Math.round((H - GAP) * S.a), bh = H - y - GAP, x = Math.round((W - GAP) * S.b);
      put(vis[0], 0, 0, W, y); put(vis[1], 0, y + GAP, x, bh); put(vis[2], x + GAP, y + GAP, W - x - GAP, bh);
      gh(0, y + GAP / 2, W, "a", 0, H); gv(x + GAP / 2, y + GAP, bh, "b", 0, W);
    } else if (lay === "cols") {
      if (S.c2 - S.c1 < 0.12) S.c2 = Math.min(0.88, S.c1 + 0.12);
      const x1 = Math.round((W - 2 * GAP) * S.c1), x2 = Math.round((W - 2 * GAP) * S.c2) + GAP;
      put(vis[0], 0, 0, x1, H); put(vis[1], x1 + GAP, 0, x2 - x1 - GAP, H); put(vis[2], x2 + GAP, 0, W - x2 - GAP, H);
      gv(x1 + GAP / 2, 0, H, "c1", 0, W); gv(x2 + GAP / 2, 0, H, "c2", 0, W);
    } else {
      if (S.c2 - S.c1 < 0.12) S.c2 = Math.min(0.88, S.c1 + 0.12);
      const y1 = Math.round((H - 2 * GAP) * S.c1), y2 = Math.round((H - 2 * GAP) * S.c2) + GAP;
      put(vis[0], 0, 0, W, y1); put(vis[1], 0, y1 + GAP, W, y2 - y1 - GAP); put(vis[2], 0, y2 + GAP, W, H - y2 - GAP);
      gh(0, y1 + GAP / 2, W, "c1", 0, H); gh(0, y2 + GAP / 2, W, "c2", 0, H);
    }
  }
  buildBar(); layout();
  let rt = 0; window.addEventListener("resize", () => { clearTimeout(rt); rt = setTimeout(layout, 60); });
  FAI18N.onChange(() => { buildBar(); layout(); });
  window.AIPanels = { layout, get state() { return S; } };
})();

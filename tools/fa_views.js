// fa_views.js: release page view counts (api/views.js).
// On a release page (tools/<name>.html): counts one view per browser per 12 h and shows "N views" after the
// "Release #N · date" kicker line (or a small corner badge on pages without one).
// On the homepage: shows each release card's count under its number.
// Works on the Vercel site and on the GitHub Pages copy (which has no /api, so it calls the Vercel API).
(function () {
  "use strict";
  const API = /vercel\.app$/.test(location.hostname) ? "/api/views" : "https://fashion-hawke.vercel.app/api/views";
  const HOLD = 12 * 3600 * 1000;
  const fmt = n => Number(n || 0).toLocaleString("en-US");
  const label = n => '<span data-lang="en">' + fmt(n) + (n == 1 ? " view" : " views") + '</span><span data-lang="zh">' + fmt(n) + " 次閱覽</span>";
  const css = document.createElement("style");
  css.textContent = ".fa-views{color:var(--muted,#8b95a1);font-size:13px;white-space:nowrap}" +
    ".fa-views::before{content:'\\1F441\\FE0E';margin-right:5px;opacity:.8}" +
    ".rel .fa-views{display:block;margin-top:6px}" +
    ".fa-views.corner{position:fixed;right:10px;bottom:8px;z-index:50;background:#0d1117cc;border:1px solid #2a3440;border-radius:12px;padding:3px 10px;pointer-events:none}";
  document.head.appendChild(css);

  function homepage() {
    const cards = document.querySelectorAll("a.rel[href^='tools/']");
    if (!cards.length) return;
    fetch(API, { cache: "no-store" }).then(r => r.json()).then(d => {
      const v = d && d.views || {};
      for (const a of cards) {
        const page = (a.getAttribute("href").match(/^tools\/([a-z0-9_]+)\.html/) || [])[1];
        if (!page || a.querySelector(".fa-views")) continue;
        const s = document.createElement("span"); s.className = "fa-views"; s.innerHTML = label(v[page] || 0);
        (a.firstElementChild || a).appendChild(s);
      }
    }).catch(() => {});
  }

  function releasePage(page) {
    let key = "fashion_viewed_" + page, last = 0;
    try { last = +localStorage.getItem(key) || 0; } catch (e) {}
    const fresh = Date.now() - last > HOLD;
    const req = fresh
      ? fetch(API, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ page }) })
      : fetch(API, { cache: "no-store" });
    req.then(r => r.json()).then(d => {
      const n = fresh ? d.views : d.views && d.views[page];
      if (n == null) return;
      if (fresh) try { localStorage.setItem(key, String(Date.now())); } catch (e) {}
      const s = document.createElement("span"); s.className = "fa-views"; s.innerHTML = label(n);
      const k = document.querySelector(".kicker");
      if (k) { s.style.marginLeft = "10px"; k.appendChild(s); }
      else { s.classList.add("corner"); document.body.appendChild(s); }
    }).catch(() => {});
  }

  function start() {
    const page = (location.pathname.match(/\/tools\/([a-z0-9_]+)\.html$/) || [])[1];
    if (page) releasePage(page); else homepage();
  }
  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start); else start();
})();

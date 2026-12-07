// fa_eye.js: the "Viewpoint" panel of the PT and NT editors. Sets the eye FA puts the camera at for an object (the three
// OBJ_TYPE words before `ptr hudName`, OBJ values 60..62 = x, up, fwd) and shows, live, what that eye sees.
//
// FA.EXE: cockpit / rear / padlock views put the camera at object position + rot(x, up, fwd) (0x40e0ed, 0x40d962, 0x40d9c8;
// type record words +0x9c/+0x9e/+0xa0, shifted << 8 like world coordinates), so the words are in SH vertex units x the SH scale
// (2^(shift-8): fighters 1, WASP-size ships 4). The rear view and some cockpit modes add 5 to the height.
// View zoom: FA keeps Z (8 steps at 0x4ec420: 1712 4784 7856 11952 16048 20144 28336 36528 = zoom 100 70 40 0 -17 -34 -67 -100,
// the % shown by 0x40f270) and the projection (0x4d5bcc -> 0x4ce12e) makes tan(half the view width) = Z / 32768:
// -100 = about 96 deg wide, 0 = about 40 deg. Between the steps the slider goes on linearly in the same two pieces.
//
// Use: const eye = FAEye.mount(sectionElement, { get: () => [x, up, fwd], set: ([x, up, fwd]) => { ...write the file...; },
//        pal: () => Uint8Array(768), kind: "PT" | "NT" });
//      eye.setModel(shBytes, picOrNull)   // SHCore.parsePIC result or { w, h, px }
//      eye.refresh()                       // after the file changed (new file, undo, raw edit)
// Needs sh_editor_core.js (SHCore) and fashion_i18n.js (FAI18N). No other libraries.
(function (root) {
  "use strict";
  const L = (en, zh) => root.FAI18N ? root.FAI18N.L(en, zh) : en;
  const ZSTEPS = [-100, -67, -34, -17, 0, 40, 70, 100];
  const zoomZ = pct => pct >= 0 ? 11952 - pct * 102.4 : 11952 - pct * 245.76;
  const deg = r => r * 180 / Math.PI, rad = d => d * Math.PI / 180;

  const VS = `attribute vec3 aP; attribute vec2 aUV; attribute vec3 aC;
uniform vec3 uE, uR, uU, uD; uniform vec2 uF; uniform vec2 uNF; varying vec2 vUV; varying vec3 vC;
void main(){ vUV = aUV; vC = aC; vec3 d = aP - uE; float x = dot(d, uR), y = dot(d, uU), z = dot(d, uD);
  float n = uNF.x, f = uNF.y; gl_Position = vec4(x * uF.x, y * uF.y, (z * (f + n) - 2.0 * f * n) / (f - n), z); }`;
  const FS = `precision mediump float; varying vec2 vUV; varying vec3 vC;
uniform sampler2D uPic; uniform sampler2D uPal; uniform vec2 uSize; uniform float uTex;
void main(){
  float idx = vC.x; bool own = true;
  if (vC.y > 0.5 && uTex > 0.5){ float t = floor(texture2D(uPic, (floor(vUV) + 0.5) / uSize).r * 255.0 + 0.5);
    if (t > 254.5){ if (vC.x < 0.5) discard; } else { idx = t; own = false; } }
  float d = vC.z;
  if (own && idx >= 144.0 && idx <= 155.0) idx = clamp(idx + floor((0.75 - d) * 8.0 + 0.5), 144.0, 155.0);
  vec3 c = texture2D(uPal, vec2((idx + 0.5) / 256.0, 0.5)).rgb;
  if (!(own && idx >= 144.0 && idx <= 155.0)) c *= 0.7 + 0.4 * d;
  gl_FragColor = vec4(c, 1.0);
}`;

  function mount(host, opt) {
    const S = { yaw: 0, pitch: 0, zoom: -100, plus5: false, snap: false, model: null, polys: [], lo: [-50, -50, -50], hi: [50, 50, 50] };
    host.innerHTML = "";
    const css = document.createElement("style");
    css.textContent = `.fae{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(240px,1fr);gap:12px;align-items:start}
.fae canvas{display:block;width:100%;border-radius:8px;border:1px solid var(--line,#333);touch-action:none}
.fae .pv{aspect-ratio:4/3;cursor:grab;background:#7f9fc4}.fae .ov{aspect-ratio:4/3;background:#151a20;cursor:crosshair}
.fae .row{display:flex;align-items:center;gap:6px;margin:5px 0;flex-wrap:wrap}.fae .row>b{min-width:5.5em;font-weight:500}
.fae input[type=number]{width:70px}.fae input[type=range]{flex:1;min-width:100px}.fae output{min-width:3.4em;text-align:right;font-variant-numeric:tabular-nums}
.fae .note{font-size:12px;color:var(--muted,#8b96a5);line-height:1.45}.fae .cap{font-size:12px;color:var(--muted,#8b96a5);margin:3px 0 0}
@media (max-width:900px){.fae{grid-template-columns:1fr}}`;
    host.appendChild(css);
    const wrap = document.createElement("div"); wrap.className = "fae"; host.appendChild(wrap);
    const q = sel => wrap.querySelector(sel);

    function html() {
      wrap.innerHTML = `<div><canvas class="pv"></canvas><p class="cap" data-k="cap"></p></div>
<div>
  <div class="row"><b>${L("Eye", "視點")}</b><input type="number" step="1" data-e="0" title="x (${L("right", "右")})"><input type="number" step="1" data-e="1" title="${L("up", "上")}"><input type="number" step="1" data-e="2" title="${L("forward", "前")}"></div>
  <p class="note">${L(`x = right, up, forward: the three ${opt.kind || "PT"} words before ptr hudName (OBJ values 60–62), in SH units × the SH scale. Drag the yellow eye below: side view moves forward / up, top view moves right / forward.`, `x = 右、上、前：${opt.kind || "PT"} 裡 ptr hudName 前面的三個數值（OBJ 第 60–62 個），單位是 SH 單位 × SH 比例。在下面拖曳黃色的眼睛：側視圖改前後／上下，上視圖改左右／前後。`)}</p>
  <canvas class="ov"></canvas>
  <label class="row" title="${L("FA adds 5 to the height in the rear view and in some cockpit modes", "FA 在後視和部分座艙模式會把高度再加 5")}"><input type="checkbox" data-k="plus5">${L("Add FA's +5 up", "加上 FA 的 +5 高度")}</label>
  <div class="row"><b>${L("Zoom", "縮放")}</b><input type="range" min="-100" max="100" step="1" data-k="zoom" list="faeTicks"><output data-o="zoom"></output></div>
  <datalist id="faeTicks">${ZSTEPS.map(v => `<option value="${v}">`).join("")}</datalist>
  <label class="row" title="${L("FA's zoom keys only step through 100, 70, 40, 0, -17, -34, -67, -100", "FA 的縮放鍵只有 100、70、40、0、-17、-34、-67、-100 這幾段")}"><input type="checkbox" data-k="snap">${L("FA steps only", "只用 FA 的段數")}</label>
  <div class="row"><b>${L("Look ↔", "左右看")}</b><input type="range" min="-180" max="180" step="1" data-k="yaw"><output data-o="yaw"></output></div>
  <div class="row"><b>${L("Look ↕", "上下看")}</b><input type="range" min="-89" max="89" step="1" data-k="pitch"><output data-o="pitch"></output></div>
  <div class="row"><button type="button" data-k="ahead">${L("Look ahead", "看正前方")}</button><button type="button" data-k="reset" title="${L("Back to the value in the file when it was opened", "回到檔案開啟時的數值")}">${L("Reset eye", "還原視點")}</button></div>
  <p class="note">${L("Drag in the big window to turn the head, wheel to zoom, double-click to look ahead. Zoom is FA's view zoom: 0 ≈ 40° wide, -100 ≈ 96° (read from FA.EXE). The window is 4:3 like FA's screen.", "在大視窗拖曳可以轉頭，滾輪縮放，雙擊回到看正前方。縮放就是 FA 的 view zoom：0 約寬 40°，-100 約 96°（從 FA.EXE 讀出）。視窗是 4:3，跟 FA 的畫面一樣。")}</p>
</div>`;
      bind();
    }
    let gl = null, prog = null, vbo = null, picTex = null, palTex = null, nVert = 0, orig = null;
    const eye = () => { const e = opt.get() || [0, 0, 0]; return e.map(v => Math.round(+v) || 0); };
    const eyePos = () => { const [x, up, fwd] = eye(); return [x, fwd, up + (S.plus5 ? 5 : 0)]; };
    const tanH = () => zoomZ(S.zoom) / 32768;
    function basis() {
      const y = rad(S.yaw), p = rad(S.pitch);
      return { d: [Math.sin(y) * Math.cos(p), Math.cos(y) * Math.cos(p), Math.sin(p)], u: [-Math.sin(y) * Math.sin(p), -Math.cos(y) * Math.sin(p), Math.cos(p)], r: [Math.cos(y), -Math.sin(y), 0] };
    }
    function initGL() {
      const cv = q(".pv"); gl = cv.getContext("webgl", { antialias: true }); if (!gl) return;
      const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
      prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
      vbo = gl.createBuffer(); picTex = gl.createTexture(); palTex = gl.createTexture();
      tex(picTex, 1, 1, gl.LUMINANCE, new Uint8Array([0])); tex(palTex, 256, 1, gl.RGB, opt.pal ? opt.pal() : grey());
      upload(); if (S.pic) tex(picTex, S.pic.w, S.pic.h, gl.LUMINANCE, S.pic.px);
    }
    const grey = () => { const g = new Uint8Array(768); for (let i = 0; i < 256; i++) g[3 * i] = g[3 * i + 1] = g[3 * i + 2] = i; return g; };
    function tex(t, w, h, fmt, data) { gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, fmt, w, h, 0, fmt, gl.UNSIGNED_BYTE, data);
      for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); }
    // triangles: pos(3) uv(2) col(3: palette index, textured, light)
    function upload() {
      if (!gl) return; const a = [], Ld = [0.35, 0.4, 0.85], ll = Math.hypot(...Ld);
      for (const p of S.polys) {
        const P = p.pts; if (P.length < 3) continue;
        const u = [P[1][0] - P[0][0], P[1][1] - P[0][1], P[1][2] - P[0][2]], v = [P[2][0] - P[0][0], P[2][1] - P[0][1], P[2][2] - P[0][2]];
        const n = [u[1] * v[2] - u[2] * v[1], u[2] * v[0] - u[0] * v[2], u[0] * v[1] - u[1] * v[0]], nl = Math.hypot(...n) || 1;
        const lit = Math.abs((n[0] * Ld[0] + n[1] * Ld[1] + n[2] * Ld[2]) / nl / ll), tx = p.uv ? 1 : 0, col = (p.col ?? 0) & 255;
        for (let k = 1; k + 1 < P.length; k++) for (const j of [0, k, k + 1]) { const w = P[j], t = p.uv ? p.uv[j] : [0, 0]; a.push(w[0], w[1], w[2], t[0], t[1], col, tx, lit); }
      }
      nVert = a.length / 8; gl.bindBuffer(gl.ARRAY_BUFFER, vbo); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.STATIC_DRAW);
    }
    function render() {
      const cv = q(".pv"); if (!cv) return; if (!gl) { try { initGL(); } catch (e) { console.warn(e); } } if (!gl) return;
      const dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr); if (!w || !h) return;
      if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
      gl.viewport(0, 0, w, h); gl.clearColor(0.5, 0.62, 0.77, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (!nVert) return;
      gl.useProgram(prog); gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
      const E = eyePos(), B = basis(), th = tanH(), tv = th * h / w;
      const U = n => gl.getUniformLocation(prog, n);
      gl.uniform3fv(U("uE"), E); gl.uniform3fv(U("uR"), B.r); gl.uniform3fv(U("uU"), B.u); gl.uniform3fv(U("uD"), B.d);
      gl.uniform2f(U("uF"), 1 / th, 1 / tv); const R = Math.max(...S.hi.map((x, k) => Math.abs(x - S.lo[k]))) || 100; gl.uniform2f(U("uNF"), Math.max(0.05, R / 4000), R * 400);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, picTex); gl.uniform1i(U("uPic"), 0);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, palTex); gl.uniform1i(U("uPal"), 1);
      gl.uniform2f(U("uSize"), S.pic ? S.pic.w : 1, S.pic ? S.pic.h : 1); gl.uniform1f(U("uTex"), S.pic ? 1 : 0);
      gl.bindBuffer(gl.ARRAY_BUFFER, vbo);
      const at = (n, k, o) => { const l = gl.getAttribLocation(prog, n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, k, gl.FLOAT, false, 32, o); };
      at("aP", 3, 0); at("aUV", 2, 12); at("aC", 3, 20);
      gl.drawArrays(gl.TRIANGLES, 0, nVert);
    }
    // overview: side view (forward right, up) on the left, top view (right, forward up) on the right; the eye is draggable
    let ovMap = null;
    function overview() {
      const cv = q(".ov"); if (!cv) return; const dpr = Math.min(2, devicePixelRatio || 1), W = Math.round(cv.clientWidth * dpr), H = Math.round(cv.clientHeight * dpr); if (!W || !H) return;
      if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
      const c = cv.getContext("2d"); c.clearRect(0, 0, W, H);
      const E = eyePos(), lo = S.lo.map((v, k) => Math.min(v, E[k])), hi = S.hi.map((v, k) => Math.max(v, E[k]));
      const pad = 12 * dpr, half = W / 2, sz = [hi[0] - lo[0] || 1, hi[1] - lo[1] || 1, hi[2] - lo[2] || 1];
      const s = Math.min((half - 2 * pad) / sz[1], (H - 2 * pad) / sz[2], (half - 2 * pad) / sz[0], (H - 2 * pad) / sz[1]);
      const side = p => [pad + (half - 2 * pad - sz[1] * s) / 2 + (p[1] - lo[1]) * s, H - pad - (H - 2 * pad - sz[2] * s) / 2 - (p[2] - lo[2]) * s];
      const top = p => [half + pad + (half - 2 * pad - sz[0] * s) / 2 + (p[0] - lo[0]) * s, H - pad - (H - 2 * pad - sz[1] * s) / 2 - (p[1] - lo[1]) * s];
      ovMap = { s, side, top, half };
      c.strokeStyle = "#2e3742"; c.beginPath(); c.moveTo(half, 0); c.lineTo(half, H); c.stroke();
      c.fillStyle = "rgba(190,200,215,.16)"; c.strokeStyle = "rgba(190,200,215,.28)"; c.lineWidth = 1;
      for (const f of [side, top]) for (const p of S.polys) { c.beginPath(); p.pts.forEach((w, k) => { const q2 = f(w); k ? c.lineTo(q2[0], q2[1]) : c.moveTo(q2[0], q2[1]); }); c.closePath(); c.fill(); }
      c.font = `${11 * dpr}px system-ui,sans-serif`; c.fillStyle = "#8b96a5"; c.fillText(L("Side", "側視"), 6 * dpr, 14 * dpr); c.fillText(L("Top", "上視"), half + 6 * dpr, 14 * dpr);
      const B = basis(), th = tanH(), Ln = Math.max(...sz) * 0.35;
      const ray = (a) => [E[0] + Ln * (B.d[0] + a * th * B.r[0]), E[1] + Ln * (B.d[1] + a * th * B.r[1]), E[2] + Ln * (B.d[2] + a * th * B.u[2] * 0.75)];
      const rayV = (b) => [E[0] + Ln * (B.d[0] + b * th * 0.75 * B.u[0]), E[1] + Ln * (B.d[1] + b * th * 0.75 * B.u[1]), E[2] + Ln * (B.d[2] + b * th * 0.75 * B.u[2])];
      c.strokeStyle = "rgba(255,213,74,.8)"; c.lineWidth = 1.2 * dpr;
      for (const [f, g] of [[side, rayV], [top, ray]]) { const e0 = f(E); for (const a of [-1, 1]) { const q2 = f(g(a)); c.beginPath(); c.moveTo(e0[0], e0[1]); c.lineTo(q2[0], q2[1]); c.stroke(); } }
      for (const f of [side, top]) { const q2 = f(E); c.beginPath(); c.arc(q2[0], q2[1], 5 * dpr, 0, 7); c.fillStyle = "#ffd54a"; c.fill(); c.strokeStyle = "#14181d"; c.lineWidth = 1.5 * dpr; c.stroke(); }
    }
    function ui() {
      const e = eye(); wrap.querySelectorAll("[data-e]").forEach(i => { if (document.activeElement !== i) i.value = e[+i.dataset.e]; });
      q("[data-k=zoom]").value = S.zoom; q("[data-k=yaw]").value = S.yaw; q("[data-k=pitch]").value = S.pitch; q("[data-k=plus5]").checked = S.plus5; q("[data-k=snap]").checked = S.snap;
      const wd = Math.round(deg(2 * Math.atan(tanH())));
      q("[data-o=zoom]").textContent = S.zoom; q("[data-o=yaw]").textContent = S.yaw + "°"; q("[data-o=pitch]").textContent = S.pitch + "°";
      q("[data-k=cap]").textContent = S.model ? L(`${S.model}: eye ${e.join(", ")} · zoom ${S.zoom} (${wd}° wide)${orig ? ` · in the file: ${orig.join(", ")}` : ""}`, `${S.model}：視點 ${e.join(", ")} · 縮放 ${S.zoom}（寬 ${wd}°）${orig ? ` · 檔案原本：${orig.join(", ")}` : ""}`) : L("No 3D shape loaded.", "沒有載入 3D 模型。");
    }
    let pend = false;
    function redraw() { ui(); if (pend) return; pend = true; requestAnimationFrame(() => { pend = false; render(); overview(); }); }
    const setEye = v => { opt.set(v.map(x => Math.max(-32768, Math.min(32767, Math.round(x))))); redraw(); };
    const snapZoom = v => S.snap ? ZSTEPS.reduce((a, b) => Math.abs(b - v) < Math.abs(a - v) ? b : a) : v;
    function bind() {
      wrap.querySelectorAll("[data-e]").forEach(i => i.addEventListener("input", () => { const v = Math.round(+i.value); if (!Number.isFinite(v)) return; const e = eye(); e[+i.dataset.e] = v; setEye(e); }));
      q("[data-k=zoom]").oninput = e => { S.zoom = snapZoom(+e.target.value); redraw(); };
      q("[data-k=snap]").onchange = e => { S.snap = e.target.checked; S.zoom = snapZoom(S.zoom); redraw(); };
      q("[data-k=yaw]").oninput = e => { S.yaw = +e.target.value; redraw(); };
      q("[data-k=pitch]").oninput = e => { S.pitch = +e.target.value; redraw(); };
      q("[data-k=plus5]").onchange = e => { S.plus5 = e.target.checked; redraw(); };
      q("[data-k=ahead]").onclick = () => { S.yaw = 0; S.pitch = 0; redraw(); };
      q("[data-k=reset]").onclick = () => { if (orig) setEye(orig.slice()); };
      const pv = q(".pv"); let dr = null;
      pv.addEventListener("pointerdown", e => { dr = { x: e.clientX, y: e.clientY, yaw: S.yaw, pitch: S.pitch }; pv.setPointerCapture(e.pointerId); pv.style.cursor = "grabbing"; });
      pv.addEventListener("pointermove", e => { if (!dr) return; const k = 0.3 * deg(2 * Math.atan(tanH())) / 96;
        S.yaw = ((Math.round(dr.yaw + (e.clientX - dr.x) * k) + 540) % 360) - 180; S.pitch = Math.max(-89, Math.min(89, Math.round(dr.pitch - (e.clientY - dr.y) * k))); redraw(); });
      const up = () => { dr = null; pv.style.cursor = ""; }; pv.addEventListener("pointerup", up); pv.addEventListener("pointercancel", up);
      pv.addEventListener("dblclick", () => { S.yaw = 0; S.pitch = 0; redraw(); });
      pv.addEventListener("wheel", e => { e.preventDefault(); const i = ZSTEPS.indexOf(S.zoom);
        S.zoom = S.snap && i >= 0 ? ZSTEPS[Math.max(0, Math.min(7, i + (e.deltaY < 0 ? 1 : -1)))] : Math.max(-100, Math.min(100, S.zoom + (e.deltaY < 0 ? 5 : -5))); redraw(); }, { passive: false });
      const ov = q(".ov"); let od = null;
      const at = e => { const r = ov.getBoundingClientRect(), d = ov.width / r.width; return [(e.clientX - r.left) * d, (e.clientY - r.top) * d]; };
      ov.addEventListener("pointerdown", e => { if (!ovMap) return; const p = at(e), E = eyePos(), vw = p[0] < ovMap.half ? "side" : "top";
        od = { vw, p0: p, e0: eye() }; ov.setPointerCapture(e.pointerId); move(e); });
      const move = e => { if (!od) return; const p = at(e), dx = (p[0] - od.p0[0]) / ovMap.s, dy = -(p[1] - od.p0[1]) / ovMap.s, v = od.e0.slice();
        const E0 = eyePos(), here = od.vw === "side" ? ovMap.side(E0) : ovMap.top(E0);
        if (!od.started) { od.started = true; od.grab = Math.hypot(od.p0[0] - here[0], od.p0[1] - here[1]) < 14 * (ov.width / ov.getBoundingClientRect().width); }
        if (!od.grab) { // click elsewhere: jump the eye there
          const W = od.vw === "side" ? [null, 1, 2] : [0, 1, null]; const f = od.vw === "side" ? ovMap.side : ovMap.top;
          const c0 = f([0, 0, 0]); const wx = (p[0] - c0[0]) / ovMap.s, wy = -(p[1] - c0[1]) / ovMap.s;
          if (od.vw === "side") { v[2] = wx; v[1] = wy - (S.plus5 ? 5 : 0); } else { v[0] = wx; v[2] = wy; }
        } else if (od.vw === "side") { v[2] = od.e0[2] + dx; v[1] = od.e0[1] + dy; } else { v[0] = od.e0[0] + dx; v[2] = od.e0[2] + dy; }
        setEye(v); };
      ov.addEventListener("pointermove", move); const upo = () => { od = null; }; ov.addEventListener("pointerup", upo); ov.addEventListener("pointercancel", upo);
      new ResizeObserver(() => redraw()).observe(wrap);
    }
    html();
    if (root.FAI18N) root.FAI18N.onChange(() => { const g = gl; html(); gl = null; if (g) { const ext = g.getExtension("WEBGL_lose_context"); if (ext) ext.loseContext(); } redraw(); });
    return {
      setModel(u8, pic, name) {
        S.polys = []; S.model = null; S.pic = null;
        if (u8) try {
          const M = root.SHCore.parseModel(u8); S.polys = root.SHCore.polys(M, { on: { _PLgearDown: 1 }, scale: true }); S.model = (name || "SH").toUpperCase();
          let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const p of S.polys) for (const w of p.pts) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], w[k]); hi[k] = Math.max(hi[k], w[k]); }
          if (S.polys.length) { S.lo = lo; S.hi = hi; }
          S.pic = pic && pic.w ? pic : null;
        } catch (e) { console.warn(e); }
        if (gl) { upload(); if (S.pic) tex(picTex, S.pic.w, S.pic.h, gl.LUMINANCE, S.pic.px); if (opt.pal) tex(palTex, 256, 1, gl.RGB, opt.pal()); }
        redraw();
      },
      refresh(fileOpened) { if (fileOpened) { orig = eye(); S.yaw = 0; S.pitch = 0; } if (gl && opt.pal) tex(palTex, 256, 1, gl.RGB, opt.pal()); redraw(); },
      redraw
    };
  }
  root.FAEye = { mount, zoomZ, ZSTEPS };
})(typeof window !== "undefined" ? window : globalThis);

// fa_eye.js: the viewpoint tabs of the PT and NT editors. Sets the eye FA puts the camera at for an object (the three
// OBJ_TYPE words before `ptr hudName`, OBJ values 60..62 = x, up, fwd) and shows, live, what that eye sees.
//   FAEye.mount(el, opt)  "Viewpoint": big live eye view + side / top overview + sliders
//   FAEye.mountPano(el)   "Viewpoint panorama": orbit 3D view of the whole shape with the eye and its view frustum
//                          (drag the eye, lock an axis) and a small live eye window in the corner
// Both tabs share one state (eye in the file, head turn, zoom, +5), so a change in one shows in the other.
//
// FA.EXE: cockpit / rear / padlock views put the camera at object position + rot(x, up, fwd) (0x40e0ed, 0x40d962, 0x40d9c8;
// type record words +0x9c/+0x9e/+0xa0, shifted << 8 like world coordinates), so the words are in SH vertex units x the SH scale
// (2^(shift-8): fighters 1, WASP-size ships 4). The rear view always adds 5 to the height, the cockpit view only with a flag set.
// View zoom: FA keeps Z (8 steps at 0x4ec420: 1712 4784 7856 11952 16048 20144 28336 36528 = zoom 100 70 40 0 -17 -34 -67 -100,
// the % shown by 0x40f270) and the projection (0x4d5bcc -> 0x4ce12e) makes tan(half the view width) = Z / 32768:
// -100 = about 96 deg wide, 0 = about 40 deg. Between the steps the slider goes on linearly in the same two pieces.
//
// Use: const eye = FAEye.mount(sectionElement, { get: () => [x, up, fwd], set: ([x, up, fwd]) => { ...write the file...; },
//        pal: () => Uint8Array(768), kind: "PT" | "NT" });
//      const pano = FAEye.mountPano(otherSectionElement);
//      eye.setModel(shBytes, picOrNull, name)   // SHCore.parsePIC result or { w, h, px }
//      eye.refresh(true)                         // a file was opened (true) or changed elsewhere
//      eye.redraw() / pano.redraw()              // when its tab is shown
// Needs sh_editor_core.js (SHCore) and fashion_i18n.js (FAI18N). No other libraries.
(function (root) {
  "use strict";
  const L = (en, zh) => root.FAI18N ? root.FAI18N.L(en, zh) : en;
  const ZSTEPS = [-100, -67, -34, -17, 0, 40, 70, 100];
  const zoomZ = pct => pct >= 0 ? 11952 - pct * 102.4 : 11952 - pct * 245.76;
  const deg = r => r * 180 / Math.PI, rad = d => d * Math.PI / 180;
  const add = (a, b, k = 1) => [a[0] + b[0] * k, a[1] + b[1] * k, a[2] + b[2] * k], sub = (a, b) => [a[0] - b[0], a[1] - b[1], a[2] - b[2]];
  const dot = (a, b) => a[0] * b[0] + a[1] * b[1] + a[2] * b[2], cross = (a, b) => [a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0]];
  const norm = a => { const l = Math.hypot(...a) || 1; return [a[0] / l, a[1] / l, a[2] / l]; };

  // ---------- shared state (one per page) ----------
  const G = { opt: null, yaw: 0, pitch: 0, zoom: -100, plus5: false, snap: false, model: null, polys: [], pic: null, lo: [-50, -50, -50], hi: [50, 50, 50], ver: 0, orig: null, views: [] };
  const eye = () => { const e = (G.opt && G.opt.get()) || [0, 0, 0]; return e.map(v => Math.round(+v) || 0); };
  const eyePos = () => { const [x, up, fwd] = eye(); return [x, fwd, up + (G.plus5 ? 5 : 0)]; };   // SH axes: x right, y fwd, z up
  const tanH = () => zoomZ(G.zoom) / 32768;
  const widthDeg = () => Math.round(deg(2 * Math.atan(tanH())));
  function eyeBasis() {
    const y = rad(G.yaw), p = rad(G.pitch);
    return { d: [Math.sin(y) * Math.cos(p), Math.cos(y) * Math.cos(p), Math.sin(p)], u: [-Math.sin(y) * Math.sin(p), -Math.cos(y) * Math.sin(p), Math.cos(p)], r: [Math.cos(y), -Math.sin(y), 0] };
  }
  const eyeCam = () => { const B = eyeBasis(); return { e: eyePos(), d: B.d, u: B.u, r: B.r, th: tanH() }; };
  const setEye = v => { if (G.opt) G.opt.set(v.map(x => Math.max(-32768, Math.min(32767, Math.round(x))))); redrawAll(); };
  const snapZoom = v => G.snap ? ZSTEPS.reduce((a, b) => Math.abs(b - v) < Math.abs(a - v) ? b : a) : v;
  const radius = () => Math.max(...G.hi.map((x, k) => Math.abs(x - G.lo[k]))) / 2 || 50;
  function redrawAll() { for (const v of G.views) v.redraw(); }
  // corners of the eye's view (4:3) at distance Ln, for the frustum drawings
  function frustum(Ln) { const C = eyeCam(), tv = C.th * 3 / 4, at = (a, b) => add(C.e, add(add(C.d, C.r, a * C.th), C.u, b * tv), Ln);
    return { e: C.e, c: [at(-1, -1), at(1, -1), at(1, 1), at(-1, 1)], m: at(0, 0) }; }

  // ---------- one WebGL view of the shape ----------
  const VS = `attribute vec3 aP; attribute vec2 aUV; attribute vec3 aC;
uniform vec3 uE, uR, uU, uD; uniform vec2 uF; uniform vec2 uNF; uniform float uPt; varying vec2 vUV; varying vec3 vC;
void main(){ vUV = aUV; vC = aC; vec3 d = aP - uE; float x = dot(d, uR), y = dot(d, uU), z = dot(d, uD);
  float n = uNF.x, f = uNF.y; gl_Position = vec4(x * uF.x, y * uF.y, (z * (f + n) - 2.0 * f * n) / (f - n), z); gl_PointSize = uPt; }`;
  const FS = `precision mediump float; varying vec2 vUV; varying vec3 vC;
uniform sampler2D uPic; uniform sampler2D uPal; uniform vec2 uSize; uniform float uTex; uniform vec4 uCol;
void main(){
  if (uCol.a > 0.0){ gl_FragColor = uCol; return; }
  float idx = vC.x; bool own = true;
  if (vC.y > 0.5 && uTex > 0.5){ float t = floor(texture2D(uPic, (floor(vUV) + 0.5) / uSize).r * 255.0 + 0.5);
    if (t > 254.5){ if (vC.x < 0.5) discard; } else { idx = t; own = false; } }
  float d = vC.z;
  if (own && idx >= 144.0 && idx <= 155.0) idx = clamp(idx + floor((0.75 - d) * 8.0 + 0.5), 144.0, 155.0);
  vec3 c = texture2D(uPal, vec2((idx + 0.5) / 256.0, 0.5)).rgb;
  if (!(own && idx >= 144.0 && idx <= 155.0)) c *= 0.7 + 0.4 * d;
  gl_FragColor = vec4(c, 1.0);
}`;
  const GREY = (() => { const g = new Uint8Array(768); for (let i = 0; i < 256; i++) g[3 * i] = g[3 * i + 1] = g[3 * i + 2] = i; return g; })();
  function glView(cv) {
    let gl = null, prog = null, vbo = null, lbo = null, picTex = null, palTex = null, nVert = 0, ver = -1;
    const tex = (t, w, h, fmt, data) => { gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, fmt, w, h, 0, fmt, gl.UNSIGNED_BYTE, data);
      for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); };
    function init() {
      gl = cv.getContext("webgl", { antialias: true }); if (!gl) return false;
      const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) throw new Error(gl.getShaderInfoLog(o)); return o; };
      prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
      vbo = gl.createBuffer(); lbo = gl.createBuffer(); picTex = gl.createTexture(); palTex = gl.createTexture(); return true;
    }
    // triangles: pos(3) uv(2) col(3: palette index, textured, light)
    function upload() {
      const a = [], Ld = [0.35, 0.4, 0.85], ll = Math.hypot(...Ld);
      for (const p of G.polys) {
        const P = p.pts; if (P.length < 3) continue;
        const n = cross(sub(P[1], P[0]), sub(P[2], P[0])), nl = Math.hypot(...n) || 1;
        const lit = Math.abs(dot(n, Ld) / nl / ll), tx = p.uv ? 1 : 0, col = (p.col ?? 0) & 255;
        for (let k = 1; k + 1 < P.length; k++) for (const j of [0, k, k + 1]) { const w = P[j], t = p.uv ? p.uv[j] : [0, 0]; a.push(w[0], w[1], w[2], t[0], t[1], col, tx, lit); }
      }
      nVert = a.length / 8; gl.bindBuffer(gl.ARRAY_BUFFER, vbo); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.STATIC_DRAW);
      if (G.pic) tex(picTex, G.pic.w, G.pic.h, gl.LUMINANCE, G.pic.px); else tex(picTex, 1, 1, gl.LUMINANCE, new Uint8Array([0]));
      ver = G.ver;
    }
    // cam: { e, r, u, d, th (tan half width), near }; extra: [{ pts, mode: "lines" | "points", col: [r, g, b, a], size }]
    function draw(cam, bg, extra) {
      if (!gl) { try { if (!init()) return; } catch (e) { console.warn(e); return; } }
      const dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr); if (!w || !h) return;
      if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
      if (ver !== G.ver) upload();
      tex(palTex, 256, 1, gl.RGB, (G.opt && G.opt.pal && G.opt.pal()) || GREY);
      gl.viewport(0, 0, w, h); gl.clearColor(bg[0], bg[1], bg[2], 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      gl.useProgram(prog); gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
      const U = n => gl.getUniformLocation(prog, n), R = radius();
      gl.uniform3fv(U("uE"), cam.e); gl.uniform3fv(U("uR"), cam.r); gl.uniform3fv(U("uU"), cam.u); gl.uniform3fv(U("uD"), cam.d);
      const th = cam.th, tv = th * h / w; gl.uniform2f(U("uF"), 1 / th, 1 / tv); gl.uniform2f(U("uNF"), cam.near || Math.max(0.05, R / 2000), R * 800);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, picTex); gl.uniform1i(U("uPic"), 0);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, palTex); gl.uniform1i(U("uPal"), 1);
      gl.uniform2f(U("uSize"), G.pic ? G.pic.w : 1, G.pic ? G.pic.h : 1); gl.uniform1f(U("uTex"), G.pic ? 1 : 0); gl.uniform4f(U("uCol"), 0, 0, 0, 0); gl.uniform1f(U("uPt"), 1);
      const at = (n, k, o) => { const l = gl.getAttribLocation(prog, n); if (l < 0) return; gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, k, gl.FLOAT, false, 32, o); };
      if (nVert) { gl.bindBuffer(gl.ARRAY_BUFFER, vbo); at("aP", 3, 0); at("aUV", 2, 12); at("aC", 3, 20); gl.drawArrays(gl.TRIANGLES, 0, nVert); }
      if (extra) { gl.disable(gl.DEPTH_TEST);
        for (const x of extra) { const a = []; for (const p of x.pts) a.push(p[0], p[1], p[2], 0, 0, 0, 0, 0);
          gl.bindBuffer(gl.ARRAY_BUFFER, lbo); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(a), gl.DYNAMIC_DRAW); at("aP", 3, 0); at("aUV", 2, 12); at("aC", 3, 20);
          gl.uniform4f(U("uCol"), ...x.col); gl.uniform1f(U("uPt"), (x.size || 1) * dpr); gl.drawArrays(x.mode === "points" ? gl.POINTS : gl.LINES, 0, x.pts.length); } }
    }
    return { draw, drop() { if (gl) { const x = gl.getExtension("WEBGL_lose_context"); if (x) x.loseContext(); } gl = null; } };
  }
  const SKY = [0.5, 0.62, 0.77];

  let cssDone = false;
  function css() {
    if (cssDone) return; cssDone = true; const s = document.createElement("style");
    s.textContent = `.fae{display:grid;grid-template-columns:minmax(0,1.6fr) minmax(240px,1fr);gap:12px;align-items:start}
.fae canvas{display:block;width:100%;border-radius:8px;border:1px solid var(--line,#333);touch-action:none}
.fae .pv{aspect-ratio:4/3;cursor:grab;background:#7f9fc4}.fae .ov{aspect-ratio:4/3;background:#151a20;cursor:crosshair}
.fae .row{display:flex;align-items:center;gap:6px;margin:5px 0;flex-wrap:wrap}.fae .row>b{min-width:5.5em;font-weight:500}
.fae input[type=number]{width:70px}.fae input[type=range]{flex:1;min-width:100px}.fae output,.faep output{min-width:3.4em;text-align:right;font-variant-numeric:tabular-nums}
.fae .note,.faep .note{font-size:12px;color:var(--muted,#8b96a5);line-height:1.45}.fae .cap{font-size:12px;color:var(--muted,#8b96a5);margin:3px 0 0}
.faep .bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 12px;margin-bottom:6px}.faep .bar input[type=number]{width:66px}.faep .bar input[type=range]{width:140px;vertical-align:middle}
.faep .grp{display:inline-flex}.faep .grp button{border-radius:0;margin:0}.faep .grp button:first-child{border-radius:6px 0 0 6px}.faep .grp button:last-child{border-radius:0 6px 6px 0}
.faep .grp button.on{outline:1px solid var(--accent,#ffd54a);color:var(--accent,#ffd54a)}
.faep .stage{position:relative;height:min(72vh,760px);min-height:380px;border:1px solid var(--line,#333);border-radius:8px;overflow:hidden;background:#1a1f26}
.faep .main{position:absolute;inset:0;width:100%;height:100%;display:block;cursor:grab;touch-action:none}
.faep .win{position:absolute;top:10px;right:10px;width:38%;min-width:200px;max-width:92%;background:#000;border:1px solid var(--line,#333);border-radius:6px;overflow:hidden;resize:horizontal;box-shadow:0 4px 18px #000a}
.faep .win canvas{display:block;width:100%;aspect-ratio:4/3;cursor:grab;touch-action:none}
.faep .wcap{position:absolute;left:6px;top:4px;font-size:11px;color:#fff;text-shadow:0 1px 2px #000;pointer-events:none}
.faep .hint{position:absolute;left:10px;bottom:8px;font-size:12px;color:var(--muted,#8b96a5);text-shadow:0 1px 2px #000;pointer-events:none}
@media (max-width:900px){.fae{grid-template-columns:1fr}}`;
    document.head.appendChild(s);
  }
  // an eye window (both tabs): drag turns the head, wheel zooms, double-click looks ahead
  function headControls(cv) {
    let dr = null;
    cv.addEventListener("pointerdown", e => { dr = { x: e.clientX, y: e.clientY, yaw: G.yaw, pitch: G.pitch }; cv.setPointerCapture(e.pointerId); cv.style.cursor = "grabbing"; e.stopPropagation(); });
    cv.addEventListener("pointermove", e => { if (!dr) return; const k = 0.3 * widthDeg() / 96;
      G.yaw = ((Math.round(dr.yaw + (e.clientX - dr.x) * k) + 540) % 360) - 180; G.pitch = Math.max(-89, Math.min(89, Math.round(dr.pitch - (e.clientY - dr.y) * k))); redrawAll(); });
    const up = () => { dr = null; cv.style.cursor = ""; }; cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
    cv.addEventListener("dblclick", e => { e.stopPropagation(); G.yaw = 0; G.pitch = 0; redrawAll(); });
    cv.addEventListener("wheel", e => { e.preventDefault(); e.stopPropagation(); const i = ZSTEPS.indexOf(G.zoom);
      G.zoom = G.snap && i >= 0 ? ZSTEPS[Math.max(0, Math.min(7, i + (e.deltaY < 0 ? 1 : -1)))] : Math.max(-100, Math.min(100, G.zoom + (e.deltaY < 0 ? 5 : -5))); redrawAll(); }, { passive: false });
  }
  const capText = () => { const e = eye(); return G.model ? L(`${G.model}: eye ${e.join(", ")} · zoom ${G.zoom} (${widthDeg()}° wide)${G.orig ? ` · in the file: ${G.orig.join(", ")}` : ""}`, `${G.model}：視點 ${e.join(", ")} · 縮放 ${G.zoom}（寬 ${widthDeg()}°）${G.orig ? ` · 檔案原本：${G.orig.join(", ")}` : ""}`) : L("No 3D shape loaded.", "沒有載入 3D 模型。"); };
  const PLUS5_TIP = () => L("FA adds 5 to the height in the rear view, and in the cockpit view when one game flag is set. Only the preview moves: the file keeps the three values.", "FA 在後視一定會把高度再加 5，座艙視角只有某個遊戲旗標打開時才加。只影響預覽，檔案裡的三個數值不變。");
  const bindEyeInputs = wrap => wrap.querySelectorAll("[data-e]").forEach(i => i.addEventListener("input", () => { const v = Math.round(+i.value); if (!Number.isFinite(v)) return; const e = eye(); e[+i.dataset.e] = v; setEye(e); }));
  const eyeInputsUI = wrap => { const e = eye(); wrap.querySelectorAll("[data-e]").forEach(i => { if (document.activeElement !== i) i.value = e[+i.dataset.e]; }); };
  const eyeInputs = () => `<input type="number" step="1" data-e="0" title="x (${L("right", "右")})"> <input type="number" step="1" data-e="1" title="${L("up", "上")}"> <input type="number" step="1" data-e="2" title="${L("forward", "前")}">`;

  // ---------- tab 1: Viewpoint ----------
  function mount(host, opt) {
    G.opt = opt; css();
    host.innerHTML = ""; const wrap = document.createElement("div"); wrap.className = "fae"; host.appendChild(wrap);
    const q = sel => wrap.querySelector(sel);
    let view = null, ovMap = null, pend = false;
    function html() {
      wrap.innerHTML = `<div><canvas class="pv"></canvas><p class="cap" data-k="cap"></p></div>
<div>
  <div class="row"><b>${L("Eye", "視點")}</b>${eyeInputs()}</div>
  <p class="note">${L(`x = right, up, forward: the three ${opt.kind || "PT"} words before ptr hudName (OBJ values 60–62), in SH units × the SH scale. Drag the yellow eye below: side view moves forward / up, top view moves right / forward.`, `x = 右、上、前：${opt.kind || "PT"} 裡 ptr hudName 前面的三個數值（OBJ 第 60–62 個），單位是 SH 單位 × SH 比例。在下面拖曳黃色的眼睛：側視圖改前後／上下，上視圖改左右／前後。`)}</p>
  <canvas class="ov"></canvas>
  <label class="row" title="${PLUS5_TIP()}"><input type="checkbox" data-k="plus5">${L("Add FA's +5 up", "加上 FA 的 +5 高度")}</label>
  <div class="row"><b>${L("Zoom", "縮放")}</b><input type="range" min="-100" max="100" step="1" data-k="zoom" list="faeTicks"><output data-o="zoom"></output></div>
  <datalist id="faeTicks">${ZSTEPS.map(v => `<option value="${v}">`).join("")}</datalist>
  <label class="row" title="${L("FA's zoom keys only step through 100, 70, 40, 0, -17, -34, -67, -100", "FA 的縮放鍵只有 100、70、40、0、-17、-34、-67、-100 這幾段")}"><input type="checkbox" data-k="snap">${L("FA steps only", "只用 FA 的段數")}</label>
  <div class="row"><b>${L("Look ↔", "左右看")}</b><input type="range" min="-180" max="180" step="1" data-k="yaw"><output data-o="yaw"></output></div>
  <div class="row"><b>${L("Look ↕", "上下看")}</b><input type="range" min="-89" max="89" step="1" data-k="pitch"><output data-o="pitch"></output></div>
  <div class="row"><button type="button" data-k="ahead">${L("Look ahead", "看正前方")}</button><button type="button" data-k="behind" title="${L("FA's rear view: head turned 180° and +5 up", "FA 的後視：頭轉 180° 並加 +5 高度")}">${L("Look behind", "看正後方")}</button><button type="button" data-k="reset" title="${L("Back to the value in the file when it was opened", "回到檔案開啟時的數值")}">${L("Reset eye", "還原視點")}</button></div>
  <p class="note">${L("Drag in the big window to turn the head, wheel to zoom, double-click to look ahead. Zoom is FA's view zoom: 0 ≈ 40° wide, -100 ≈ 96° (read from FA.EXE). The window is 4:3 like FA's screen. The Viewpoint panorama tab shows the same eye in a 3D view of the whole shape.", "在大視窗拖曳可以轉頭，滾輪縮放，雙擊回到看正前方。縮放就是 FA 的 view zoom：0 約寬 40°，-100 約 96°（從 FA.EXE 讀出）。視窗是 4:3，跟 FA 的畫面一樣。「視點全景」分頁用整架模型的 3D 畫面顯示同一個視點。")}</p>
</div>`;
      if (view) view.drop(); view = glView(q(".pv")); bind();
    }
    function overview() {
      const cv = q(".ov"); if (!cv) return; const dpr = Math.min(2, devicePixelRatio || 1), W = Math.round(cv.clientWidth * dpr), H = Math.round(cv.clientHeight * dpr); if (!W || !H) return;
      if (cv.width !== W || cv.height !== H) { cv.width = W; cv.height = H; }
      const c = cv.getContext("2d"); c.clearRect(0, 0, W, H);
      const E = eyePos(), lo = G.lo.map((v, k) => Math.min(v, E[k])), hi = G.hi.map((v, k) => Math.max(v, E[k]));
      const pad = 12 * dpr, half = W / 2, sz = [hi[0] - lo[0] || 1, hi[1] - lo[1] || 1, hi[2] - lo[2] || 1];
      const s = Math.min((half - 2 * pad) / sz[1], (H - 2 * pad) / sz[2], (half - 2 * pad) / sz[0], (H - 2 * pad) / sz[1]);
      const side = p => [pad + (half - 2 * pad - sz[1] * s) / 2 + (p[1] - lo[1]) * s, H - pad - (H - 2 * pad - sz[2] * s) / 2 - (p[2] - lo[2]) * s];
      const top = p => [half + pad + (half - 2 * pad - sz[0] * s) / 2 + (p[0] - lo[0]) * s, H - pad - (H - 2 * pad - sz[1] * s) / 2 - (p[1] - lo[1]) * s];
      ovMap = { s, side, top, half };
      c.strokeStyle = "#2e3742"; c.beginPath(); c.moveTo(half, 0); c.lineTo(half, H); c.stroke();
      c.fillStyle = "rgba(190,200,215,.16)";
      for (const f of [side, top]) for (const p of G.polys) { c.beginPath(); p.pts.forEach((w, k) => { const q2 = f(w); k ? c.lineTo(q2[0], q2[1]) : c.moveTo(q2[0], q2[1]); }); c.closePath(); c.fill(); }
      c.font = `${11 * dpr}px system-ui,sans-serif`; c.fillStyle = "#8b96a5"; c.fillText(L("Side", "側視"), 6 * dpr, 14 * dpr); c.fillText(L("Top", "上視"), half + 6 * dpr, 14 * dpr);
      const F = frustum(Math.max(...sz) * 0.35);
      c.strokeStyle = "rgba(255,213,74,.8)"; c.lineWidth = 1.2 * dpr;
      for (const f of [side, top]) { const e0 = f(F.e); for (const q3 of F.c) { const q2 = f(q3); c.beginPath(); c.moveTo(e0[0], e0[1]); c.lineTo(q2[0], q2[1]); c.stroke(); } }
      for (const f of [side, top]) { const q2 = f(F.e); c.beginPath(); c.arc(q2[0], q2[1], 5 * dpr, 0, 7); c.fillStyle = "#ffd54a"; c.fill(); c.strokeStyle = "#14181d"; c.lineWidth = 1.5 * dpr; c.stroke(); }
    }
    function ui() {
      eyeInputsUI(wrap);
      q("[data-k=zoom]").value = G.zoom; q("[data-k=yaw]").value = G.yaw; q("[data-k=pitch]").value = G.pitch; q("[data-k=plus5]").checked = G.plus5; q("[data-k=snap]").checked = G.snap;
      q("[data-o=zoom]").textContent = G.zoom; q("[data-o=yaw]").textContent = G.yaw + "°"; q("[data-o=pitch]").textContent = G.pitch + "°";
      q("[data-k=cap]").textContent = capText();
    }
    function redraw() { ui(); if (pend || !host.offsetParent) return; pend = true; requestAnimationFrame(() => { pend = false; view.draw(eyeCam(), SKY); overview(); }); }
    function bind() {
      bindEyeInputs(wrap);
      q("[data-k=zoom]").oninput = e => { G.zoom = snapZoom(+e.target.value); redrawAll(); };
      q("[data-k=snap]").onchange = e => { G.snap = e.target.checked; G.zoom = snapZoom(G.zoom); redrawAll(); };
      q("[data-k=yaw]").oninput = e => { G.yaw = +e.target.value; redrawAll(); };
      q("[data-k=pitch]").oninput = e => { G.pitch = +e.target.value; redrawAll(); };
      q("[data-k=plus5]").onchange = e => { G.plus5 = e.target.checked; redrawAll(); };
      q("[data-k=ahead]").onclick = () => { G.yaw = 0; G.pitch = 0; redrawAll(); };
      q("[data-k=behind]").onclick = () => { G.yaw = 180; G.pitch = 0; G.plus5 = true; redrawAll(); };
      q("[data-k=reset]").onclick = () => { if (G.orig) setEye(G.orig.slice()); };
      headControls(q(".pv"));
      const ov = q(".ov"); let od = null;
      const at = e => { const r = ov.getBoundingClientRect(), d = ov.width / r.width; return [(e.clientX - r.left) * d, (e.clientY - r.top) * d]; };
      const move = e => { if (!od || !ovMap) return; const p = at(e), v = od.e0.slice(), f = od.vw === "side" ? ovMap.side : ovMap.top;
        if (!od.started) { od.started = true; const h = f(eyePos()); od.grab = Math.hypot(od.p0[0] - h[0], od.p0[1] - h[1]) < 14 * (ov.width / ov.getBoundingClientRect().width); }
        if (!od.grab) { const c0 = f([0, 0, 0]), wx = (p[0] - c0[0]) / ovMap.s, wy = -(p[1] - c0[1]) / ovMap.s;   // click elsewhere: the eye jumps there
          if (od.vw === "side") { v[2] = wx; v[1] = wy - (G.plus5 ? 5 : 0); } else { v[0] = wx; v[2] = wy; } }
        else { const dx = (p[0] - od.p0[0]) / ovMap.s, dy = -(p[1] - od.p0[1]) / ovMap.s; if (od.vw === "side") { v[2] = od.e0[2] + dx; v[1] = od.e0[1] + dy; } else { v[0] = od.e0[0] + dx; v[2] = od.e0[2] + dy; } }
        setEye(v); };
      ov.addEventListener("pointerdown", e => { if (!ovMap) return; const p = at(e); od = { vw: p[0] < ovMap.half ? "side" : "top", p0: p, e0: eye() }; ov.setPointerCapture(e.pointerId); move(e); });
      ov.addEventListener("pointermove", move); const upo = () => { od = null; }; ov.addEventListener("pointerup", upo); ov.addEventListener("pointercancel", upo);
    }
    html(); new ResizeObserver(() => redraw()).observe(wrap);
    if (root.FAI18N) root.FAI18N.onChange(() => { html(); redraw(); });
    const me = { redraw }; G.views.push(me);
    return {
      setModel(u8, pic, name) {
        G.polys = []; G.model = null; G.pic = null;
        if (u8) try {
          const M = root.SHCore.parseModel(u8); G.polys = root.SHCore.polys(M, { on: { _PLgearDown: 1 }, scale: true }); G.model = (name || "SH").toUpperCase();
          let lo = [1e9, 1e9, 1e9], hi = [-1e9, -1e9, -1e9]; for (const p of G.polys) for (const w of p.pts) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], w[k]); hi[k] = Math.max(hi[k], w[k]); }
          if (G.polys.length) { G.lo = lo; G.hi = hi; }
          G.pic = pic && pic.w ? pic : null;
        } catch (e) { console.warn(e); }
        G.ver++; for (const v of G.views) if (v.fit) v.fit(); redrawAll();
      },
      refresh(fileOpened) { if (fileOpened) { G.orig = eye(); G.yaw = 0; G.pitch = 0; } redrawAll(); },
      redraw
    };
  }

  // ---------- tab 2: Viewpoint panorama (3D view of the whole shape with the eye, and the eye window in the corner) ----------
  function mountPano(host) {
    css(); host.innerHTML = ""; const wrap = document.createElement("div"); wrap.className = "faep"; host.appendChild(wrap);
    const q = sel => wrap.querySelector(sel);
    const O = { yaw: rad(-35), pitch: rad(22), dist: 0, t: [0, 0, 0] };   // orbit camera around target t (SH axes)
    let view = null, win = null, pend = false, axis = "";
    function winShift() { const w = q(".main").clientWidth || 1, ww = q(".win").offsetWidth || 0; return ww && ww < w * 0.8 ? ww + 10 : 0; }   // css px covered on the right
    function fit() { const w = q(".main").clientWidth || 1, free = Math.max(w * 0.3, w - winShift());
      O.t = G.lo.map((v, k) => (v + G.hi[k]) / 2); O.dist = radius() * 2.6 * Math.max(1, 0.8 * w / free); }
    function orbitCam() {
      const cv = q(".main"), w = cv.clientWidth || 1, h = cv.clientHeight || 1, th = Math.tan(rad(22)) * Math.max(1, w / h);
      const P = add(O.t, [Math.cos(O.pitch) * Math.sin(O.yaw), -Math.cos(O.pitch) * Math.cos(O.yaw), Math.sin(O.pitch)], O.dist);
      const d = norm(sub(O.t, P)), r = norm(cross(d, [0, 0, 1])), u = cross(r, d);
      // keep the model centred in the free space left of the eye window: slide the camera right by half the window
      const sh = winShift() * th * O.dist / w, E = add(P, r, sh);
      return { e: E, d, r, u, th, near: Math.max(0.05, O.dist / 500) };
    }
    function html() {
      wrap.innerHTML = `<div class="bar">
  <span><b>${L("Eye", "視點")}</b> ${eyeInputs()}</span>
  <span class="grp" title="${L("Dragging the eye follows this axis only", "拖曳眼睛時只沿這個軸移動")}"><button type="button" data-a="">${L("Free", "自由")}</button><button type="button" data-a="0">${L("Right", "左右")}</button><button type="button" data-a="1">${L("Up", "上下")}</button><button type="button" data-a="2">${L("Forward", "前後")}</button></span>
  <span class="grp"><button type="button" data-v="front">${L("Front", "前視")}</button><button type="button" data-v="side">${L("Side", "側視")}</button><button type="button" data-v="top">${L("Top", "上視")}</button><button type="button" data-v="iso">3D</button></span>
  <span>${L("Zoom", "縮放")} <input type="range" min="-100" max="100" step="1" data-k="zoom" list="faeTicks2"> <output data-o="zoom"></output></span>
  <datalist id="faeTicks2">${ZSTEPS.map(v => `<option value="${v}">`).join("")}</datalist>
  <label title="${PLUS5_TIP()}"><input type="checkbox" data-k="plus5"> ${L("+5 up", "+5 高度")}</label>
  <button type="button" data-k="ahead">${L("Look ahead", "看正前方")}</button>
  <button type="button" data-k="behind" title="${L("FA's rear view: head turned 180° and +5 up", "FA 的後視：頭轉 180° 並加 +5 高度")}">${L("Look behind", "看正後方")}</button>
</div>
<div class="stage"><canvas class="main"></canvas>
  <div class="win"><canvas></canvas><div class="wcap"></div></div>
  <div class="hint">${L("Drag the yellow eye to move it · drag elsewhere to turn the model · right-drag or Shift+drag to pan · wheel to zoom · drag the small window to turn the head", "拖曳黃色眼睛移動視點 · 拖曳其他地方旋轉模型 · 右鍵或 Shift+拖曳平移 · 滾輪縮放 · 在小視窗拖曳可以轉頭")}</div></div>
<p class="note">${L("Same eye as the Viewpoint tab: a change here shows there too, and goes into the file like any other field.", "跟「視點」分頁是同一個視點：這裡改了那邊也會跟著變，並且像其他欄位一樣寫進檔案。")}</p>`;
      if (view) view.drop(); if (win) win.drop();
      view = glView(q(".main")); win = glView(q(".win canvas")); bind();
    }
    function ui() {
      eyeInputsUI(wrap); const e = eye();
      q("[data-k=zoom]").value = G.zoom; q("[data-o=zoom]").textContent = G.zoom; q("[data-k=plus5]").checked = G.plus5;
      wrap.querySelectorAll("[data-a]").forEach(b => b.classList.toggle("on", b.dataset.a === axis));
      q(".wcap").textContent = L(`Eye ${e.join(", ")} · zoom ${G.zoom} (${widthDeg()}°)`, `視點 ${e.join(", ")} · 縮放 ${G.zoom}（${widthDeg()}°）`);
    }
    function marks() {
      const F = frustum(radius() * 0.6), l = [];
      for (const c of F.c) l.push(F.e, c); for (let i = 0; i < 4; i++) l.push(F.c[i], F.c[(i + 1) % 4]); l.push(F.e, F.m);
      return [{ pts: l, mode: "lines", col: [1, 0.84, 0.29, 0.9] }, { pts: [F.e], mode: "points", col: [0.08, 0.09, 0.11, 1], size: 15 }, { pts: [F.e], mode: "points", col: [1, 0.84, 0.29, 1], size: 11 }];
    }
    function redraw() { ui(); if (pend || !host.offsetParent) return; pend = true; requestAnimationFrame(() => { pend = false; if (!O.dist) fit(); view.draw(orbitCam(), [0.1, 0.12, 0.15], marks()); win.draw(eyeCam(), SKY); }); }
    function screenOf(p, cam) {   // SH point -> css px in the main canvas
      const cv = q(".main"), w = cv.clientWidth, h = cv.clientHeight, d = sub(p, cam.e), z = dot(d, cam.d); if (z <= 0) return null;
      return [w / 2 + dot(d, cam.r) / z / cam.th * w / 2, h / 2 - dot(d, cam.u) / z / (cam.th * h / w) * h / 2];
    }
    function rayOf(e, cam) { const r = q(".main").getBoundingClientRect(), w = r.width, h = r.height;
      const nx = (e.clientX - r.left) / w * 2 - 1, ny = 1 - (e.clientY - r.top) / h * 2; return norm(add(add(cam.d, cam.r, nx * cam.th), cam.u, ny * cam.th * h / w)); }
    function setView(v) {
      const a = { front: [rad(180), 0], side: [rad(-90), 0], top: [0, rad(89.9)], iso: [rad(-35), rad(22)] }[v]; if (!a) return;
      O.yaw = a[0]; O.pitch = a[1]; fit(); redraw();
    }
    function bind() {
      bindEyeInputs(wrap);
      wrap.querySelectorAll("[data-a]").forEach(b => b.onclick = () => { axis = b.dataset.a; ui(); });
      wrap.querySelectorAll("[data-v]").forEach(b => b.onclick = () => setView(b.dataset.v));
      q("[data-k=zoom]").oninput = e => { G.zoom = snapZoom(+e.target.value); redrawAll(); };
      q("[data-k=plus5]").onchange = e => { G.plus5 = e.target.checked; redrawAll(); };
      q("[data-k=ahead]").onclick = () => { G.yaw = 0; G.pitch = 0; redrawAll(); };
      q("[data-k=behind]").onclick = () => { G.yaw = 180; G.pitch = 0; G.plus5 = true; redrawAll(); };
      headControls(q(".win canvas"));
      const cv = q(".main"); let dr = null;
      const nearEye = e => { const s = screenOf(eyePos(), orbitCam()), r = cv.getBoundingClientRect(); return s && Math.hypot(e.clientX - r.left - s[0], e.clientY - r.top - s[1]) < 14; };
      cv.addEventListener("contextmenu", e => e.preventDefault());
      cv.addEventListener("pointerdown", e => {
        const cam = orbitCam();
        if (e.button === 0 && !e.shiftKey && nearEye(e)) {   // move the eye on the plane through it facing the camera
          const E = eyePos(), ray = rayOf(e, cam), t = dot(sub(E, cam.e), cam.d) / dot(ray, cam.d);
          dr = { kind: "eye", cam, E, h0: add(cam.e, ray, t), e0: eye() };
        } else dr = { kind: e.button === 2 || e.shiftKey ? "pan" : "orbit", x: e.clientX, y: e.clientY, yaw: O.yaw, pitch: O.pitch, t: O.t.slice(), cam };
        cv.setPointerCapture(e.pointerId); cv.style.cursor = "grabbing";
      });
      cv.addEventListener("pointermove", e => {
        if (!dr) { cv.style.cursor = nearEye(e) ? "move" : "grab"; return; }
        if (dr.kind === "eye") {
          const ray = rayOf(e, dr.cam), t = dot(sub(dr.E, dr.cam.e), dr.cam.d) / dot(ray, dr.cam.d), hit = add(dr.cam.e, ray, t);
          const d = sub(hit, dr.h0), w = [d[0], d[2], d[1]];   // SH (x, fwd, up) -> words (x, up, fwd)
          setEye(dr.e0.map((x, k) => axis === "" || +axis === k ? x + w[k] : x)); return;
        }
        const dx = e.clientX - dr.x, dy = e.clientY - dr.y;
        if (dr.kind === "orbit") { O.yaw = dr.yaw + dx * 0.008; O.pitch = Math.max(rad(-89.9), Math.min(rad(89.9), dr.pitch + dy * 0.008)); }
        else { const k = O.dist * dr.cam.th * 2 / (cv.clientWidth || 1); O.t = add(add(dr.t, dr.cam.r, -dx * k), dr.cam.u, dy * k); }
        redraw();
      });
      const up = () => { dr = null; cv.style.cursor = "grab"; }; cv.addEventListener("pointerup", up); cv.addEventListener("pointercancel", up);
      cv.addEventListener("wheel", e => { e.preventDefault(); O.dist = Math.max(radius() * 0.05, Math.min(radius() * 40, O.dist * Math.exp(e.deltaY * 0.0012))); redraw(); }, { passive: false });
      new ResizeObserver(() => redraw()).observe(q(".stage")); new ResizeObserver(() => redraw()).observe(q(".win"));
    }
    html();
    if (root.FAI18N) root.FAI18N.onChange(() => { html(); redraw(); });
    const me = { redraw, fit }; G.views.push(me);
    return { redraw };
  }
  root.FAEye = { mount, mountPano, zoomZ, ZSTEPS };
})(typeof window !== "undefined" ? window : globalThis);

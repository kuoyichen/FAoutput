// fa_hp3d.js: 3D hardpoint editor (the PT Editor's Hardpoints view) for pages that edit a PT-style :hards list.
// Used by tools/nt_editor.html. The shape is drawn with SHCore (sh_editor_core.js) in world units (vertex units x the SH
// scale), which is the unit the hardpoint x / up / fwd words use (ships: scale 4). Every hardpoint shows its store (the
// store's own SH from its .JT, or a stand-in) plus a yellow handle; click to select, drag to move (Shift or Rotate mode =
// turn: default heading / pitch), arrow keys / PgUp PgDn nudge, symmetrical hardpoints are mirrored to -x.
//
//   const hp3d = FAHp3D.mount(hostElement, {
//     doc: () => nt,                       // object with .hp (pt_core hardpoint records)
//     sel: () => selHp, onSelect: k => …,  // selection shared with the page's list
//     onEdit: final => …,                  // a hardpoint moved / turned (final = mouse released / key)
//     pal: () => PAL, fetchAny, active: () => curTab === "hards" });
//   hp3d.setModel(shBytes, pic)   hp3d.refresh()   hp3d.redraw()
(function (root) {
  const L = (en, zh) => (root.FAI18N ? root.FAI18N.L(en, zh) : en);
  const CSS = `.fah{display:flex;flex-direction:column;gap:6px;min-width:0}
.fah .stage{position:relative;height:min(62vh,620px);min-height:300px;border:1px solid var(--line,#2e3742);border-radius:8px;overflow:hidden;background:radial-gradient(#2a333e,#151a20)}
.fah canvas{position:absolute;inset:0;width:100%;height:100%;display:block;touch-action:none;cursor:grab}
.fah canvas.move{cursor:grabbing}
.fah .bar{display:flex;flex-wrap:wrap;align-items:center;gap:6px 10px;font-size:13px}
.fah .grp{display:inline-flex}.fah .grp button{border-radius:0;margin-left:-1px}.fah .grp button:first-child{border-radius:6px 0 0 6px}.fah .grp button:last-child{border-radius:0 6px 6px 0}
.fah .grp button.on{border-color:var(--accent,#ffd54a);color:var(--accent,#ffd54a)}
.fah .hint{font-size:12px;color:var(--muted,#8b96a5);white-space:normal}
.fah .src{position:absolute;left:10px;bottom:8px;font-size:12px;color:var(--muted,#8b96a5);pointer-events:none;text-shadow:0 1px 2px #000}`;

  // ---------- stores: kind, shape (same rules as the PT Editor) ----------
  const SHAPE_PREFIX = [["AIM9B","SIDEB"],["AIM9D","SIDEB"],["AIM9","SIDEM"],["AIM120","AMRAM"],["AIM54","PHENX"],["AIM7","SPAR"],["AIM4","SIDEB"],["AGM88","HARM"],["ALARM","HARM"],
    ["AGM65","MAVRK"],["AGM84E","SLAM"],["AGM84","HARPN"],["GBU10","PAVE"],["GBU28","PAVE"],["PAVEWA","PAVE"],["KAB","PAVE"],["GBU29","GB27"],["GBU30","GB27"],["MK82","MK82"],["MK84","MK84"],
    ["MK83","MK83"],["MK81","MK81"],["FAB250","MK82"],["FAB2X2","MK82"],["FAB500","MK83"],["FAB1000","MK84"],["RBK","MK83"],["CBU","MK20"],["M117","M117"],["AA11","ARCHR"],["AA10","ALAMO"],["AA9","ALAMO"],
    ["AA8","APHID"],["AA2","ATOLL"],["AA12","AAML"],["AAML","AAML"],["MICA","MICA"],["R550","SIDEM"],["PYTHON","SIDEM"],["PL8","SIDEM"],["PL7","SIDEM"],["PL12","AMRAM"],["R530","SPAR"],
    ["AA7","SPAR"],["AA6","SPAR"],["AS30","AS30"],["AS12","AS12"],["AS14","KEDGE"],["AS7","KIKBK"],["AS11","KIKBK"],["AS5","KLINOK"],["AGM45","SIDEB"],["AGM114","MAVRK"]];
  const bytesToStr = u8 => { let s = ""; for (let i = 0; i < u8.length; i += 8192) s += String.fromCharCode.apply(null, u8.subarray(i, i + 8192)); return s; };
  const s16 = v => (v << 16) >> 16;

  function mount(host, cfg) {
    if (!document.getElementById("fahCss")) { const st = document.createElement("style"); st.id = "fahCss"; st.textContent = CSS; document.head.appendChild(st); }
    host.classList.add("fah");
    host.innerHTML = `<div class="stage"><canvas></canvas><div class="src"></div></div><div class="ctl"></div>`;
    const ctlHtml = () => `<div class="bar">
        <span class="grp" data-g="v"><button data-v="iso">3/4</button><button data-v="top">${L("Top", "上視")}</button><button data-v="bottom">${L("Bottom", "下視")}</button><button data-v="side">${L("Side", "側視")}</button><button data-v="front">${L("Front", "前視")}</button><button data-v="rear">${L("Rear", "後視")}</button></span>
        <b>${L("Drag:", "拖曳：")}</b><span class="grp"><button data-m="move" class="on">✥ ${L("Move", "移動")}</button><button data-m="rot">⟳ ${L("Rotate", "旋轉")}</button></span>
        <b>${L("Axis:", "軸：")}</b><span class="grp"><button data-ax="" class="on">${L("Free", "自由")}</button><button data-ax="0">X</button><button data-ax="1">Y</button><button data-ax="2">Z</button></span>
        <label class="chk"><input type="checkbox" data-k="sens"> ${L("Sensors / ECM", "感測器／電戰")}</label>
        <label class="chk"><input type="checkbox" data-k="wire"> ${L("Wireframe", "線框")}</label>
        <label class="chk">${L("Attach", "掛載點")} <select data-k="attach"><option value="c">${L("store centre", "外掛中心")}</option><option value="t">${L("store top", "外掛頂端")}</option></select></label>
      </div>
      <div class="hint">${L("Drag empty space to orbit · scroll to zoom · click a store or its yellow handle to select it, drag it to move (Shift = rotate) · arrow keys / PgUp PgDn nudge the selected hardpoint by 1 (Shift ×10) · X = right (Y on the axis buttons = up, Z = forward)",
        "拖曳空白處旋轉 · 滾輪縮放 · 點外掛或它的黃色把手選取，拖曳移動（Shift = 旋轉） · 方向鍵 / PgUp PgDn 把選取的掛點移 1（Shift ×10） · X = 左右（軸按鈕 Y = 上下、Z = 前後）")}</div>`;
    const q = s => host.querySelector(s), cv = q("canvas"), gl = cv.getContext("webgl", { antialias: true });
    let PAL = cfg.pal ? cfg.pal() : new Uint8Array(768), ac = null, scene = null, dragMode = "move", axisLock = "";
    const view = { yaw: -2.3, pitch: 0.45, zoom: 1.2 };
    const palNear = (r, g, b) => { let best = 0, bd = 1e9; for (let i = 1; i < 255; i++) { const d = (PAL[3*i]-r)**2 + (PAL[3*i+1]-g)**2 + (PAL[3*i+2]-b)**2; if (d < bd) { bd = d; best = i; } } return best; };
    let COL = {};
    const pickColours = () => { PAL = cfg.pal ? cfg.pal() : PAL; COL = { store: palNear(200, 204, 208), tank: palNear(160, 165, 170), sensor: palNear(80, 200, 255), gun: palNear(255, 120, 60), pod: palNear(120, 130, 120), handle: palNear(255, 213, 74), hsel: palNear(255, 120, 40) }; };
    pickColours();

    // ---- store shapes (axes [x, up, fwd], world units) ----
    const JT = new Map(), jtDone = new Map();
    function jtInfo(type) {
      const t = String(type || "").toUpperCase(); if (!/\.JT$/.test(t) || !root.PTCore) return Promise.resolve(null);
      if (!JT.has(t)) JT.set(t, (async () => { const u8 = await cfg.fetchAny(["JT/" + t]); if (!u8) return null;
        try { const P = root.PTCore, j = P.parse(bytesToStr(u8)); return { shape: P.str(j, "shape").toUpperCase().replace(/\.SH$/, ""), desc: P.str(j, "ot_names", 1) }; } catch (e) { return null; } })());
      return JT.get(t).then(i => { if (i) jtDone.set(t, i); return i; });
    }
    function storeKind(type, loc) {
      const t = String(type || "").toUpperCase();
      if (!t) return "none";
      if (/\.GAS$/.test(t)) return "tank";
      if (/\.(SEE|ECM)$/.test(t)) return "sensor";
      if (loc === 2 || /^(TRACER|BULLET)$/.test(jtDone.get(t)?.shape || "")) return "gun";
      if (/^(LAU|B8|B13|B32|272FFAR|C_|SUU|MIS\.)/.test(t)) return "pod";
      return "jt";
    }
    function lathe(prof, col, fins) {
      const n = 12, faces = [], ring = (f, r) => Array.from({ length: n }, (_, k) => [r * Math.cos(2*Math.PI*k/n), r * Math.sin(2*Math.PI*k/n), f]);
      const R = prof.map(([f, r]) => ring(f, r));
      for (let i = 0; i < R.length - 1; i++) for (let k = 0; k < n; k++) { const a = R[i][k], b = R[i][(k+1)%n], c = R[i+1][(k+1)%n], d = R[i+1][k];
        faces.push({ pts: prof[i][1] < 0.01 ? [a, c, d] : prof[i+1][1] < 0.01 ? [a, b, c] : [a, b, c, d], col }); }
      if (prof[prof.length-1][1] > 0.01) faces.push({ pts: R[R.length-1].slice().reverse(), col });
      if (fins) { const [f0, f1, h] = fins; for (let k = 0; k < 4; k++) { const ang = Math.PI/4 + k*Math.PI/2, c = Math.cos(ang), s = Math.sin(ang), r0 = prof[prof.length-1][1];
        faces.push({ pts: [[c*r0, s*r0, f0], [c*(r0+h), s*(r0+h), f1 + (f0-f1)*0.3], [c*(r0+h), s*(r0+h), f1], [c*r0, s*r0, f1]], col }); } }
      return { faces };
    }
    const scaled = (o, s) => ({ faces: o.faces.map(f => ({ pts: f.pts.map(p => p.map(x => x * s)), col: f.col })) });
    const marker = (col, r) => { const v = [[r,0,0],[-r,0,0],[0,r,0],[0,-r,0],[0,0,r],[0,0,-r]], F = [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]];
      return { faces: F.map(f => ({ pts: f.map(i => v[i]), col })) }; };
    const SH = new Map();
    function loadSH(name) {
      name = name.toUpperCase().replace(/\.SH$/, "");
      if (!SH.has(name)) SH.set(name, (async () => { const u8 = await cfg.fetchAny(["SH/" + name + ".SH"]); if (!u8) return null;
        try { const M = root.SHCore.parseModel(u8); return root.SHCore.polys(M, { on: {}, scale: true }); } catch (e) { return null; } })());
      return SH.get(name);
    }
    const WC = new Map();
    async function weaponModel(type, loc, sz) {
      const key = String(type).toUpperCase() + "|" + loc + "|" + sz;
      if (WC.has(key)) return WC.get(key);
      await jtInfo(type);
      const kind = storeKind(type, loc); let out = null;
      if (kind === "tank") out = { ...lathe([[18, 0], [14, 1.6], [8, 3], [-10, 3], [-17, 1.2], [-18, 0]], COL.tank), src: L("drop tank (stand-in)", "副油箱（示意形狀）") };
      else if (kind === "sensor") out = { ...marker(COL.sensor, 2.5 * sz), src: L("sensor / ECM marker", "感測器／電戰標記") };
      else if (kind === "gun") out = { faces: [...scaled(lathe([[6, 0.6], [-6, 0.6]], COL.gun), sz).faces, ...marker(COL.gun, 1.8 * sz).faces], src: L("gun marker", "機砲位置標記") };
      else if (kind === "pod") out = { ...lathe([[10, 0], [8, 2.6], [-9, 2.6], [-10, 1.8]], COL.pod), src: L("rocket pod (stand-in)", "火箭莢艙（示意形狀）") };
      else {
        const t = String(type).toUpperCase(), base = t.replace(/\.\w+$/, ""), cands = [], ji = jtDone.get(t);
        if (ji && ji.shape) cands.push(ji.shape); for (const [p, s] of SHAPE_PREFIX) if (base.startsWith(p)) { cands.push(s); break; } cands.push(base);
        for (const s of cands) {
          const ps = await loadSH(s); if (!ps || !ps.length) continue;
          const faces = []; for (const p of ps) { if (p.uv && !(p.col & 255)) continue; faces.push({ pts: p.pts.map(v => [v[0], v[2], v[1]]), col: (p.col & 255) || COL.store }); }
          if (!faces.length) continue;
          let lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9]; for (const f of faces) for (const p of f.pts) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]); }
          if (hi[2] - lo[2] > 160 || hi[0] - lo[0] > 80) continue;   // not store-sized (a vehicle SH)
          out = { faces, src: s + ".SH" }; break;
        }
        if (!out) out = { ...lathe([[16, 0], [12, 1.2], [-16, 1.2]], COL.store, [-10, -16, 3]), src: L("generic missile (no SH found)", "一般飛彈（找不到 SH）") };
      }
      let lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9]; for (const f of out.faces) for (const p of f.pts) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]); }
      out.lo = lo; out.hi = hi; out.kind = kind; WC.set(key, out); return out;
    }

    // ---- WebGL ----
    const VS = `attribute vec3 aP; attribute vec2 aUV; attribute vec3 aN; attribute vec2 aC;
uniform mat4 uM; uniform float uZB; varying vec2 vUV; varying vec3 vN; varying vec2 vC;
void main(){ vUV = aUV; vN = aN; vC = aC; gl_Position = uM * vec4(aP, 1.0); gl_Position.z -= uZB * gl_Position.w; }`;
    const FS = `precision mediump float; varying vec2 vUV; varying vec3 vN; varying vec2 vC;
uniform sampler2D uPic; uniform sampler2D uPal; uniform vec2 uSize; uniform float uTex; uniform float uSel; uniform float uFlat;
void main(){
  float idx; bool own = true;
  float d = abs(dot(normalize(vN), normalize(vec3(0.35, 0.85, 0.4))));
  if (vC.y > 0.5 && uTex > 0.5){
    idx = floor(texture2D(uPic, (floor(vUV) + 0.5) / uSize).r * 255.0 + 0.5); own = false;
    if (idx > 254.5){ if (vC.x < 0.5) discard; idx = vC.x; own = true; }
  } else idx = vC.x;
  if (uFlat < 0.5 && own && idx >= 144.0 && idx <= 155.0) idx = clamp(idx + floor((0.75 - d) * 8.0 + 0.5), 144.0, 155.0);
  vec3 c = texture2D(uPal, vec2((idx + 0.5) / 256.0, 0.5)).rgb;
  if (uFlat > 0.5) c = vec3(1.0, 0.85, 0.2);
  else if (!(own && idx >= 144.0 && idx <= 155.0)) c *= 0.7 + 0.4 * d;
  if (uSel > 0.5) c = mix(c, vec3(1.0, 0.82, 0.15), 0.5);
  gl_FragColor = vec4(c, 1.0);
}`;
    let prog = null, U, A, vbo, selVbo, edgeVbo, picTex, palTex;
    if (gl) {
      const sh = (t, s) => { const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o); return o; };
      prog = gl.createProgram(); gl.attachShader(prog, sh(gl.VERTEX_SHADER, VS)); gl.attachShader(prog, sh(gl.FRAGMENT_SHADER, FS)); gl.linkProgram(prog);
      U = n => gl.getUniformLocation(prog, n); A = n => gl.getAttribLocation(prog, n);
      vbo = gl.createBuffer(); selVbo = gl.createBuffer(); edgeVbo = gl.createBuffer(); picTex = gl.createTexture(); palTex = gl.createTexture();
    }
    const setTex = (t, w, h, fmt, data) => { gl.bindTexture(gl.TEXTURE_2D, t); gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1); gl.texImage2D(gl.TEXTURE_2D, 0, fmt, w, h, 0, fmt, gl.UNSIGNED_BYTE, data);
      for (const [k, v] of [[gl.TEXTURE_MIN_FILTER, gl.NEAREST], [gl.TEXTURE_MAG_FILTER, gl.NEAREST], [gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE], [gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE]]) gl.texParameteri(gl.TEXTURE_2D, k, v); };
    if (gl) setTex(picTex, 1, 1, gl.LUMINANCE, new Uint8Array([0]));

    function setModel(u8, pic) {
      ac = null; scene = null;
      if (u8) try {
        const M = root.SHCore.parseModel(u8), faces = [];
        for (const p of root.SHCore.polys(M, { on: { _PLgearDown: 1 }, scale: true })) faces.push({ pts: p.pts.map(v => [v[0], v[2], v[1]]), uv: p.uv, col: p.col, hp: -1 });
        ac = { faces, pic: pic || null };
        if (pic && gl) setTex(picTex, pic.w, pic.h, gl.LUMINANCE, pic.px);
      } catch (e) { console.warn(e); }
      return build(true);
    }
    const doc = () => cfg.doc ? cfg.doc() : null, selK = () => (cfg.sel ? cfg.sel() : -1);
    const rot = (p, hdg, pitch) => { const h = hdg * Math.PI / 180, qq = pitch * Math.PI / 180; let [x, y, z] = p; [y, z] = [y*Math.cos(qq) + z*Math.sin(qq), -y*Math.sin(qq) + z*Math.cos(qq)];
      return [x*Math.cos(h) + z*Math.sin(h), y, -x*Math.sin(h) + z*Math.cos(h)]; };
    const radius0 = () => { if (!ac || !ac.faces.length) return 50; let lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9]; for (const f of ac.faces) for (const p of f.pts) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], p[k]); hi[k] = Math.max(hi[k], p[k]); } return Math.max(10, Math.hypot(hi[0]-lo[0], hi[1]-lo[1], hi[2]-lo[2]) / 2); };
    async function storeFaces() {
      const out = [], d = doc(); if (!d) return out;
      const top = q("[data-k=attach]").value === "t", R = scene && scene.radius || radius0(), sz = Math.max(1, R / 60), hr = Math.max(1.5, R / 50), sk = selK();
      for (let k = 0; k < d.hp.length; k++) {
        const h = d.hp[k], kind = storeKind(h.type, h.loc), x = s16(h.x), up = s16(h.up), fwd = s16(h.fwd);
        const sides = h.flags & 4 && x !== 0 ? [1, -1] : [1];
        const show = !(kind === "sensor" && !q("[data-k=sens]").checked) && !(kind === "none" && h.loc !== 2);
        const w = show ? (kind === "none" ? await weaponModel("", 2, sz) : await weaponModel(h.type, h.loc, sz)) : null;
        for (const s of sides) {
          // the yellow handle: always there, so small stores on a big ship can be clicked
          for (const f of marker(k === sk ? COL.hsel : COL.handle, hr * (k === sk ? 1.5 : 1)).faces) out.push({ pts: f.pts.map(p => [p[0] + s*x, p[1] + up, p[2] + fwd]), col: f.col, hp: k, side: s, handle: 1 });
          if (!w) continue;
          const off = [-(w.lo[0] + w.hi[0]) / 2, top && w.kind !== "sensor" && w.kind !== "gun" ? -w.hi[1] : -(w.lo[1] + w.hi[1]) / 2, -(w.lo[2] + w.hi[2]) / 2];
          const hd = s * s16(h.slewH) / 182, pc = s16(h.slewP) / 182;
          for (const f of w.faces) out.push({ pts: f.pts.map(p => { const r = rot([p[0] + off[0], p[1] + off[1], p[2] + off[2]], hd, pc); return [r[0] + s*x, r[1] + up, r[2] + fwd]; }), col: f.col, hp: k, side: s });
        }
      }
      return out;
    }
    let seq = 0;
    async function build(refit) {
      const my = ++seq; if (refit || !scene) { scene = scene || {}; scene.radius = radius0(); }
      const st = await storeFaces(); if (my !== seq) return;
      const faces = [...(ac ? ac.faces : []), ...st], data = [], ed = [];
      for (const f of faces) {
        const p = f.pts; let nx = 0, ny = 0, nz = 0;
        for (let k = 0; k < p.length; k++) { const a = p[k], b = p[(k+1) % p.length]; nx += (a[1]-b[1])*(a[2]+b[2]); ny += (a[2]-b[2])*(a[0]+b[0]); nz += (a[0]-b[0])*(a[1]+b[1]); }
        f.n = [nx, ny, nz]; f.first = data.length / 10;
        for (let k = 1; k < p.length - 1; k++) for (const j of [0, k, k+1]) { const a = p[j], uv = f.uv ? f.uv[j] : [0, 0]; data.push(a[0], a[1], a[2], uv[0], uv[1], nx, ny, nz, f.col & 255, f.uv ? 1 : 0); }
        f.cnt = data.length / 10 - f.first;
        for (let k = 0; k < p.length; k++) { const a = p[k], b = p[(k+1) % p.length]; ed.push(...a, 0,0, 0,0,0, 0,0, ...b, 0,0, 0,0,0, 0,0); }
      }
      scene.faces = faces; scene.n = data.length / 10; scene.en = ed.length / 10;
      if (gl) { gl.bindBuffer(gl.ARRAY_BUFFER, vbo); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.DYNAMIC_DRAW);
        gl.bindBuffer(gl.ARRAY_BUFFER, edgeVbo); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(ed), gl.DYNAMIC_DRAW); }
      if (refit || !scene.center) {
        let lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9]; for (const f of (ac && ac.faces.length ? ac.faces : faces)) for (const a of f.pts) for (let k = 0; k < 3; k++) { lo[k] = Math.min(lo[k], a[k]); hi[k] = Math.max(hi[k], a[k]); }
        if (lo[0] > hi[0]) { lo = [-50,-50,-50]; hi = [50,50,50]; }
        scene.center = lo.map((x, k) => (x + hi[k]) / 2); scene.radius = Math.max(10, Math.hypot(hi[0]-lo[0], hi[1]-lo[1], hi[2]-lo[2]) / 2);
      }
      buildSel(); draw(); srcInfo();
    }
    function buildSel() {
      if (!gl || !scene || !scene.faces) return; const d = [], sk = selK();
      for (const f of scene.faces) if (f.hp === sk && sk >= 0 && !f.handle) { const p = f.pts; for (let k = 1; k < p.length - 1; k++) for (const j of [0, k, k+1]) d.push(...p[j], 0, 0, ...f.n, f.col & 255, 0); }
      gl.bindBuffer(gl.ARRAY_BUFFER, selVbo); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(d), gl.DYNAMIC_DRAW); scene.selN = d.length / 10;
    }
    async function srcInfo() {
      const d = doc(), h = d && d.hp[selK()], el = q(".src"); if (!h) { el.textContent = ""; return; }
      const k = storeKind(h.type, h.loc), x = s16(h.x), up = s16(h.up), fwd = s16(h.fwd);
      const w = k === "none" && h.loc !== 2 ? null : await weaponModel(h.type, h.loc, Math.max(1, (scene && scene.radius || 60) / 60));
      el.textContent = `#${selK()} ${h.type || L("(empty)", "（空）")} · x ${x}, up ${up}, fwd ${fwd} · ${L("heading", "方位")} ${Math.round(s16(h.slewH) / 182 * 10) / 10}° ${L("pitch", "俯仰")} ${Math.round(s16(h.slewP) / 182 * 10) / 10}°` + (w ? " · " + L("drawn with ", "顯示：") + w.src : "");
    }
    const mul = (a, b) => { const o = new Array(16); for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { let s = 0; for (let k = 0; k < 4; k++) s += a[k*4+j] * b[i*4+k]; o[i*4+j] = s; } return o; };
    function camera() {
      const w = cv.width || 1, h = cv.height || 1, r = scene.radius, dist = r * 2.6 / view.zoom, f = 1 / Math.tan(0.5 * 0.7), near = Math.max(dist - r * 3, dist * 0.02), far = dist + r * 3;
      const P = [f * h / w,0,0,0, 0,f,0,0, 0,0,(far+near)/(near-far),-1, 0,0,2*far*near/(near-far),0];
      const cy = Math.cos(view.yaw), sy = Math.sin(view.yaw), cp = Math.cos(view.pitch), sp = Math.sin(view.pitch);
      const R = [cy, sy*sp, -sy*cp, 0,  0, cp, sp, 0,  sy, -cy*sp, cy*cp, 0,  0, 0, 0, 1];
      const T = [1,0,0,0, 0,1,0,0, 0,0,1,0, -scene.center[0], -scene.center[1], -scene.center[2], 1];
      const V = [1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,-dist,1];
      const S = [-1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1];   // SH x is right but GL +z faces the viewer: negate x or the shape is drawn mirrored
      return { M: mul(P, mul(V, mul(R, mul(S, T)))), R, dist, f };
    }
    const bindAttrs = buf => { gl.bindBuffer(gl.ARRAY_BUFFER, buf); for (const [n, sz, off] of [["aP",3,0],["aUV",2,12],["aN",3,20],["aC",2,32]]) { const l = A(n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, sz, gl.FLOAT, false, 40, off); } };
    function draw() {
      if (!gl || !host.offsetParent) return;
      const dpr = Math.min(2, devicePixelRatio || 1), w = Math.round(cv.clientWidth * dpr), h = Math.round(cv.clientHeight * dpr); if (cv.width !== w || cv.height !== h) { cv.width = w; cv.height = h; }
      gl.viewport(0, 0, cv.width, cv.height); gl.clearColor(0, 0, 0, 0); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
      if (!scene || !scene.n) return;
      const rgb = new Uint8Array(768); rgb.set(PAL.subarray ? PAL.subarray(0, 768) : PAL); setTex(palTex, 256, 1, gl.RGB, rgb);
      gl.useProgram(prog); gl.enable(gl.DEPTH_TEST); gl.disable(gl.CULL_FACE);
      gl.uniformMatrix4fv(U("uM"), false, camera().M); gl.uniform1f(U("uZB"), 0);
      gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, picTex); gl.uniform1i(U("uPic"), 0);
      gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, palTex); gl.uniform1i(U("uPal"), 1);
      gl.uniform2f(U("uSize"), ac && ac.pic ? ac.pic.w : 1, ac && ac.pic ? ac.pic.h : 1); gl.uniform1f(U("uTex"), ac && ac.pic ? 1 : 0); gl.uniform1f(U("uFlat"), 0); gl.uniform1f(U("uSel"), 0);
      gl.enable(gl.POLYGON_OFFSET_FILL); bindAttrs(vbo);
      scene.faces.forEach((f, i) => { if (!f.cnt) return; gl.polygonOffset(f.hp >= 0 ? 0 : -i * 0.004, f.hp >= 0 ? 0 : -i * 0.5);
        if (f.handle) { gl.disable(gl.DEPTH_TEST); gl.drawArrays(gl.TRIANGLES, f.first, f.cnt); gl.enable(gl.DEPTH_TEST); } else gl.drawArrays(gl.TRIANGLES, f.first, f.cnt); });
      if (scene.selN) { gl.polygonOffset(-2, -400); bindAttrs(selVbo); gl.uniform1f(U("uSel"), 1); gl.uniform1f(U("uTex"), 0); gl.drawArrays(gl.TRIANGLES, 0, scene.selN); }
      gl.disable(gl.POLYGON_OFFSET_FILL);
      if (q("[data-k=wire]").checked && scene.en) { bindAttrs(edgeVbo); gl.uniform1f(U("uFlat"), 1); gl.uniform1f(U("uSel"), 0); gl.uniform1f(U("uZB"), 0.0008); gl.drawArrays(gl.LINES, 0, scene.en); gl.uniform1f(U("uZB"), 0); }
    }
    const project = (M, a, w, h) => { const x = M[0]*a[0]+M[4]*a[1]+M[8]*a[2]+M[12], y = M[1]*a[0]+M[5]*a[1]+M[9]*a[2]+M[13], z = M[2]*a[0]+M[6]*a[1]+M[10]*a[2]+M[14], ww = M[3]*a[0]+M[7]*a[1]+M[11]*a[2]+M[15];
      return [(x/ww*0.5+0.5)*w, (0.5-y/ww*0.5)*h, z/ww]; };
    function pick(mx, my) {   // store / handle under the pointer first (handles are drawn on top), then the nearest face
      if (!scene || !scene.faces) return null; const { M } = camera(), w = cv.clientWidth, h = cv.clientHeight; let best = null, bz = Infinity;
      scene.faces.forEach(f => { if (!f.cnt) return; const p = f.pts.map(a => project(M, a, w, h));
        for (let k = 1; k < p.length - 1; k++) { const [a, b, c] = [p[0], p[k], p[k+1]], dd = (b[1]-c[1])*(a[0]-c[0]) + (c[0]-b[0])*(a[1]-c[1]); if (Math.abs(dd) < 1e-9) continue;
          const l1 = ((b[1]-c[1])*(mx-c[0]) + (c[0]-b[0])*(my-c[1])) / dd, l2 = ((c[1]-a[1])*(mx-c[0]) + (a[0]-c[0])*(my-c[1])) / dd, l3 = 1 - l1 - l2;
          if (l1 < 0 || l2 < 0 || l3 < 0) continue; const z = (f.handle ? -10 : 0) + l1*a[2] + l2*b[2] + l3*c[2] - (f.hp >= 0 ? 1e-4 : 0); if (z < bz) { bz = z; best = f; } } });
      return best;
    }
    let dragS = null;
    cv.addEventListener("pointerdown", e => {
      cv.setPointerCapture(e.pointerId);
      const r = cv.getBoundingClientRect(), f = pick(e.clientX - r.left, e.clientY - r.top), d = doc();
      if (f && f.hp >= 0 && d) {
        if (selK() !== f.hp && cfg.onSelect) cfg.onSelect(f.hp);
        const h = d.hp[f.hp];
        dragS = { kind: e.shiftKey || dragMode === "rot" ? "rot" : "move", x: e.clientX, y: e.clientY, side: f.side || 1, k: f.hp, start: { x: s16(h.x), up: s16(h.up), fwd: s16(h.fwd), slewH: s16(h.slewH), slewP: s16(h.slewP) }, acc: [0, 0, 0], moved: 0 };
        cv.classList.add("move");
      } else dragS = { kind: "orbit", x: e.clientX, y: e.clientY, moved: 0 };
    });
    cv.addEventListener("pointermove", e => {
      if (!dragS) return; const dx = e.clientX - dragS.x, dy = e.clientY - dragS.y; dragS.moved += Math.abs(dx) + Math.abs(dy); dragS.x = e.clientX; dragS.y = e.clientY;
      if (dragS.kind === "orbit") { view.yaw += dx * 0.01; view.pitch = Math.max(-1.55, Math.min(1.55, view.pitch + dy * 0.01)); draw(); return; }
      const d = doc(), h = d && d.hp[dragS.k]; if (!h) return;
      if (dragS.kind === "move") {
        const { R, dist, f } = camera(), upp = 2 * dist / f / cv.clientHeight, right = [-R[0], R[4], R[8]], up = [-R[1], R[5], R[9]];
        for (let k = 0; k < 3; k++) dragS.acc[k] += (dx * right[k] - dy * up[k]) * upp;
        const dd = dragS.acc.map(v => Math.round(v)); if (axisLock !== "") for (let k = 0; k < 3; k++) if (String(k) !== axisLock) dd[k] = 0;
        h.x = dragS.start.x + dd[0] * dragS.side; h.up = dragS.start.up + dd[1]; h.fwd = dragS.start.fwd + dd[2];
      } else {
        dragS.acc[0] += dx * 0.5; dragS.acc[1] -= dy * 0.5;
        h.slewH = Math.round(dragS.start.slewH + Math.round(dragS.acc[0]) * 182 * dragS.side); h.slewP = Math.round(dragS.start.slewP + Math.round(dragS.acc[1]) * 182);
      }
      if (cfg.onEdit) cfg.onEdit(false); build(false);
    });
    const up = () => { if (dragS && dragS.kind !== "orbit" && dragS.moved > 0 && cfg.onEdit) cfg.onEdit(true); dragS = null; cv.classList.remove("move"); };
    cv.addEventListener("pointerup", () => { if (dragS && dragS.kind === "orbit" && dragS.moved < 4 && cfg.onSelect) cfg.onSelect(-1); up(); });
    cv.addEventListener("pointercancel", up);
    cv.addEventListener("wheel", e => { e.preventDefault(); view.zoom = Math.max(0.3, Math.min(40, view.zoom * Math.exp(-e.deltaY * 0.0015))); draw(); }, { passive: false });
    addEventListener("keydown", e => {
      const d = doc(), k0 = selK(); if (!d || k0 < 0 || (cfg.active && !cfg.active()) || /INPUT|SELECT|TEXTAREA/.test(document.activeElement && document.activeElement.tagName)) return;
      const h = d.hp[k0], s = e.shiftKey ? 10 : 1, rm = dragMode === "rot";
      const k = { ArrowLeft: rm ? ["slewH", -182] : ["x", -1], ArrowRight: rm ? ["slewH", 182] : ["x", 1], ArrowUp: rm ? ["slewP", 182] : ["fwd", 1], ArrowDown: rm ? ["slewP", -182] : ["fwd", -1], PageUp: ["up", 1], PageDown: ["up", -1] }[e.key];
      if (!k || !h) return; e.preventDefault(); h[k[0]] = s16(h[k[0]]) + k[1] * s; if (cfg.onEdit) cfg.onEdit(true); build(false);
    });
    new ResizeObserver(() => draw()).observe(q(".stage"));
    const VIEWS = { iso: [-2.3, 0.45], top: [Math.PI, 1.55], bottom: [Math.PI, -1.55], side: [-Math.PI/2, 0], front: [0, 0], rear: [Math.PI, 0] };
    function ui() {
      const st = { sens: q("[data-k=sens]") && q("[data-k=sens]").checked, wire: q("[data-k=wire]") && q("[data-k=wire]").checked, attach: q("[data-k=attach]") ? q("[data-k=attach]").value : "c" };
      q(".ctl").innerHTML = ctlHtml();
      q("[data-k=sens]").checked = st.sens; q("[data-k=wire]").checked = st.wire; q("[data-k=attach]").value = st.attach;
      host.querySelectorAll("[data-m]").forEach(x => x.classList.toggle("on", x.dataset.m === dragMode));
      host.querySelectorAll("[data-ax]").forEach(x => x.classList.toggle("on", x.dataset.ax === axisLock));
    host.querySelectorAll("[data-v]").forEach(b => b.onclick = () => { [view.yaw, view.pitch] = VIEWS[b.dataset.v]; draw(); });
    host.querySelectorAll("[data-m]").forEach(b => b.onclick = () => { dragMode = b.dataset.m; host.querySelectorAll("[data-m]").forEach(x => x.classList.toggle("on", x === b)); });
    host.querySelectorAll("[data-ax]").forEach(b => b.onclick = () => { axisLock = b.dataset.ax; host.querySelectorAll("[data-ax]").forEach(x => x.classList.toggle("on", x === b)); });
    q("[data-k=sens]").onchange = q("[data-k=attach]").onchange = () => build(false);
    q("[data-k=wire]").onchange = draw;
    }
    ui(); if (root.FAI18N) root.FAI18N.onChange(() => { ui(); srcInfo(); });
    return {
      setModel, refresh: () => { pickColours(); WC.clear(); return build(false); }, redraw: () => { buildSel(); draw(); srcInfo(); },
      select: () => { build(false); }, jtInfo, get view() { return view; }
    };
  }
  root.FAHp3D = { mount };
})(typeof self !== "undefined" ? self : globalThis);

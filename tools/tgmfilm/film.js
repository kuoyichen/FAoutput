// Top Gun Maverick (F-14 vs 2 Su-57) film renderer: fork of tools/ww2film/film.js with a detailed snowy mountain terrain.
// WW2 pack trailer renderer. Injected into tools/fa_flight_map.html (after it has loaded a theater) by render.cjs.
// Uses the page's WebGL programs, SH loader (loadShape/getMesh), terrain and sea. Everything here is a pure function of the
// scene clock, so any frame can be rendered on its own (deterministic, frame by frame, no real-time limit).
(() => {
const F = window.FILM = {};
F.K = 3.05;            // FA world units per real foot (FA shapes are ~3x real size: F-14 = 191 units)
F.G = 32.2 * F.K;
const D2R = Math.PI / 180;
const lerp = (a, b, k) => a + (b - a) * k;
const smooth = k => k <= 0 ? 0 : k >= 1 ? 1 : k * k * (3 - 2 * k);
const vlerp = (a, b, k) => [lerp(a[0], b[0], k), lerp(a[1], b[1], k), lerp(a[2], b[2], k)];
F.lerp = lerp; F.smooth = smooth; F.vlerp = vlerp;
// cheap deterministic noise for camera shake
const nz = (t, s) => Math.sin(t * 1.7 + s) * 0.5 + Math.sin(t * 3.1 + s * 2.3) * 0.3 + Math.sin(t * 7.3 + s * 4.1) * 0.2;
F.shake = (t, amp) => [nz(t, 1) * amp, nz(t, 7) * amp, nz(t, 13) * amp];

// ---------- attitude ----------
// FA world: x east, y north, z up. Model forward = +y. hdg (deg) compass: 0 north, 90 east (clockwise). pitch + nose up. roll + right wing down.
F.att = (hdg, pitch, roll) => qMul(qMul(qAxis([0,0,1], -hdg * D2R), qAxis([1,0,0], pitch * D2R)), qAxis([0,1,0], roll * D2R));
F.dirOf = (hdg, pitch) => [Math.sin(hdg * D2R) * Math.cos(pitch * D2R), Math.cos(hdg * D2R) * Math.cos(pitch * D2R), Math.sin(pitch * D2R)];

// Flight program: keys [{t, hdg, pitch, roll, spd}], values eased between keys; position integrated from p0 at t0.
// returns { pos(t), q(t), vel(t), at(t) } ; shift(dp) moves the whole path.
F.program = (keys, p0, opt = {}) => {
  const k0 = keys[0].t, k1 = keys[keys.length - 1].t + (opt.tail || 30), dt = 1 / 120;
  const val = t => { let i = 0; while (i < keys.length - 1 && t > keys[i + 1].t) i++;
    const a = keys[i], b = keys[Math.min(i + 1, keys.length - 1)], k = b.t > a.t ? smooth((t - a.t) / (b.t - a.t)) : 0;
    let dh = ((b.hdg - a.hdg + 540) % 360) - 180; if (b.hdgRaw) dh = b.hdg - a.hdg;
    return { hdg: a.hdg + dh * k, pitch: lerp(a.pitch, b.pitch, k), roll: lerp(a.roll, b.roll, k), spd: lerp(a.spd, b.spd, k) }; };
  const N = Math.ceil((k1 - k0) / dt) + 2, P = new Float64Array(N * 3); let p = p0.slice();
  for (let i = 0; i < N; i++){ P.set(p, i * 3); const v = val(k0 + i * dt), d = F.dirOf(v.hdg, v.pitch); p = vadd(p, vmul(d, v.spd * dt)); }
  const o = { off: [0, 0, 0] };
  o.pos = t => { const x = clamp((t - k0) / dt, 0, N - 1.001), i = Math.floor(x), f = x - i;
    return [lerp(P[i*3], P[i*3+3], f) + o.off[0], lerp(P[i*3+1], P[i*3+4], f) + o.off[1], lerp(P[i*3+2], P[i*3+5], f) + o.off[2]]; };
  o.at = val; o.q = t => { const v = val(t); return F.att(v.hdg, v.pitch, v.roll); };
  o.vel = t => { const v = val(t); return vmul(F.dirOf(v.hdg, v.pitch), v.spd); };
  o.shift = d => { o.off = vadd(o.off, d); return o; };
  return o;
};
// a copy of a program, later in time and offset in space (wingmen)
F.follow = (lead, dt, off) => ({ pos: t => vadd(lead.pos(t - dt), off), q: t => lead.q(t - dt), vel: t => lead.vel(t - dt), at: t => lead.at(t - dt) });
// ballistic store dropped from a program at tr
F.drop = (src, tr, opt = {}) => { const p0 = src.pos(tr), v0 = src.vel(tr), drag = opt.drag ?? 0.08;
  const pos = t => { const s = Math.max(0, t - tr), e = (1 - Math.exp(-drag * s)) / drag; return [p0[0] + v0[0] * e, p0[1] + v0[1] * e, p0[2] + v0[2] * e - F.G / 2 * s * s]; };
  const vel = t => vsub(pos(t + 0.01), pos(t)).map(x => x * 100);
  const q = t => { const v = vel(t), h = Math.atan2(v[0], v[1]) / D2R, p = Math.atan2(v[2], Math.hypot(v[0], v[1])) / D2R; return F.att(h, p, 0); };
  // time it reaches height z
  const tAt = z => { let lo = tr, hi = tr + 60; for (let i = 0; i < 60; i++){ const m = (lo + hi) / 2; if (pos(m)[2] > z) lo = m; else hi = m; } return lo; };
  return { pos, vel, q, tAt, tr };
};

// ---------- shapes ----------
const meshes = {};
async function loadAny(name){
  try { return await loadShape(name); } catch(e){}
  // the page's small parser gives up on some new shapes: read them with SHCore only
  const u8 = await fetchAny(["SH/" + name + ".SH"]); const M = SHCore.parseModel(u8);
  const pn = shTexName(u8) || "_" + name + ".PIC"; let pic = null; const pu8 = await fetchAny(["PIC/" + pn, "PIC/" + pn.toLowerCase()]); if (pu8) try { pic = parsePIC(pu8); } catch(e){}
  const s = { name, m: { scale: 1, imp: M.imp || {}, f: [], v: [], ctl: { vars: [] }, subs: [] }, M, pic, picTex: pic ? mkTex(pic.w, pic.h, gl.LUMINANCE, pic.px) : blankTex, meshes: {}, isShip: SHIPS.has(name) };
  shapes[name] = s; return s;
}
// FA runs each aircraft SH with its object: powered (thrust, speed, airborne), so the prop x86 shows the spinning disc
// (op 40 flipbook) instead of the parked blades. Wrap SHFlow.run so every run here sees such an object.
if (!SHFlow._film){ const run0 = SHFlow.run; SHFlow.run = (u8, o = {}) => run0(u8, Object.assign({}, o, o.obj === false ? { obj: { thrust: 100, speed: 400, alt: 9000, agl: 9000, hp: 100 }, clock: 500000 } : {})); SHFlow._film = true; }
function bufOf(polys){   // same vertex layout as the page's getMesh
  const data = [], faces = []; let lo = [1e9,1e9,1e9], hi = [-1e9,-1e9,-1e9];
  for (const f of polys){ const p = f.pts; let n = [0, 0, 0];
    for (let q = 0; q < p.length; q++){ const a = p[q], b = p[(q+1) % p.length]; n = vadd(n, [(a[1]-b[1])*(a[2]+b[2]), (a[2]-b[2])*(a[0]+b[0]), (a[0]-b[0])*(a[1]+b[1])]); }
    n = vnorm(n); for (const q of p) for (let c = 0; c < 3; c++){ lo[c] = Math.min(lo[c], q[c]); hi[c] = Math.max(hi[c], q[c]); }
    const first = data.length / 10;
    for (let t = 1; t < p.length - 1; t++) for (const j of [0, t, t+1]){ const q = p[j], uv = f.uv ? f.uv[j] : [0, 0]; data.push(q[0], q[1], q[2], uv[0], uv[1], n[0], n[1], n[2], f.col, f.uv ? 1 : 0); }
    faces.push(first, data.length / 10 - first); }
  const buf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, buf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(data), gl.STATIC_DRAW);
  return { buf, faces, n: data.length / 10, lo, hi, radius: Math.max(20, Math.hypot(hi[0]-lo[0], hi[1]-lo[1], hi[2]-lo[2]) / 2) };
}
F.load = async names => { for (const n of names){ delete shapes[n]; const s = await loadAny(n);
  const e = { s, m: getMesh(s, { gear: false }), mg: getMesh(s, { gear: true }) };
  // prop disc: faces that change between animation frames are drawn see-through (motion blur), the rest is the airframe
  if (s.M && s.isPlane !== false){ const on = { _PLgearDown: 0, _PLleftFlap: 0, _PLrightFlap: 0, _PLbrake: 0, _PLafterBurner: 0, _PLswingWing: 0 };
    const fr = [0, 1, 2, 3].map(f => SHCore.polys(s.M, { scale: true, on, abFrame: f }));
    const key = f => (f.face ? f.face.o : "") + ":" + f.pts.map(q => q.map(Math.round).join(",")).join(";");
    const cnt = new Map(); for (const P of fr) for (const k of new Set(P.map(key))) cnt.set(k, (cnt.get(k) || 0) + 1);
    const animK = k => cnt.get(k) < fr.length;
    if (fr.some(P => P.some(f => animK(key(f))))){ e.m = bufOf(fr[0].filter(f => !animK(key(f)))); e.fr = fr.map(P => bufOf(P.filter(f => animK(key(f))))); } }
  meshes[n] = e; } };
F.mesh = n => meshes[n];
F.deckZ = n => { const m = meshes[n].m; let best = null, ba = 0; for (const f of m.flat || []){ let a = 0; const p = f.pts; for (let i = 0; i < p.length; i++){ const q = p[(i + 1) % p.length]; a += p[i][0] * q[1] - q[0] * p[i][1]; } a = Math.abs(a / 2); if (a > ba){ ba = a; best = f; } }
  return (best ? best.z : m.hi[2] * 0.5) + F.shipZ(n); };
F.gearH = n => -meshes[n].mg.lo[2];
F.shipZ = n => waterZ(meshes[n].m);

// ---------- renderer ----------
F.sky = [0.55, 0.70, 0.86]; F.fog = null; F.letterbox = 0.12; F.grade = null;
let objs = [], puffs = [], lines = [];
F.obj = (name, pos, q, o = {}) => objs.push(Object.assign({ name, pos, q }, o));
// puff: pos, r (ft), col [r,g,b], a (alpha), add (additive), flat (wake)
F.puff = (pos, r, col, a, add, flat, seed) => puffs.push({ pos, r, col, a, add, flat, seed: seed ?? ((pos[0] * 0.013 + pos[1] * 0.007) % 1) });
F.line = (a, b, col) => lines.push({ a, b, col });
// stateless particle emitter: births every 1/rate s from t0 to t1, each lives `life` s
F.emit = (T, e) => {
  const step = 1 / e.rate, i0 = Math.max(0, Math.ceil((T - e.life - e.t0) / step)), i1 = Math.floor((Math.min(T, e.t1 ?? 1e9) - e.t0) / step);
  for (let i = i0; i <= i1; i++){ const tb = e.t0 + i * step, age = T - tb; if (age < 0 || age > e.life) continue;
    const k = age / e.life, h = Math.sin(i * 12.9898 + (e.seed || 0) * 78.233) * 43758.5453, rr = h - Math.floor(h);
    const base = e.pos(tb, i, rr); if (!base) continue;
    const jit = e.jit ? [(rr - 0.5) * e.jit, (((rr * 7.13) % 1) - 0.5) * e.jit, 0] : [0, 0, 0];
    const p = vadd(vadd(base, jit), [(e.wind || [0,0])[0] * age, (e.wind || [0,0])[1] * age, (e.rise || 0) * age - (e.fall || 0) * age * age]);
    const r = e.r0 + (e.r1 - e.r0) * Math.pow(k, e.growPow || 0.6);
    const col = e.colF ? e.colF(k, rr) : e.col, a = e.aF ? e.aF(k, rr) : e.a * (1 - k);
    if (a > 0.003) F.puff(p, r * (0.8 + 0.4 * rr), col, a, e.add, e.flat, rr + i * 0.618);
  }
};
// explosion: fireball + smoke, starting at t0 at pos (fn of time for moving ships)
F.blast = (T, t0, posF, size, opt = {}) => {
  const age = T - t0; if (age < 0) return;
  if (age < 1.4){ const k = age / 1.4;
    F.puff(posF(t0), size * (0.35 + 1.1 * Math.sqrt(k)), [1, 0.85 - 0.5 * k, 0.45 - 0.35 * k], (1 - k) * 0.95, true);
    F.puff(vadd(posF(t0), [0, 0, size * 0.3 * k]), size * (0.5 + 1.4 * Math.sqrt(k)), [1, 0.45, 0.1], (1 - k) * 0.6, true); }
  F.emit(T, { t0, t1: t0 + 0.6, rate: 40, life: 5, pos: (tb, i, r) => vadd(posF(tb), [(r - 0.5) * size, ((r * 9.7) % 1 - 0.5) * size, size * 0.2]),
    r0: size * 0.4, r1: size * 1.6, rise: size * 0.25, col: [0.12, 0.10, 0.09], a: 0.75, seed: t0 });
  if (opt.debris) for (let i = 0; i < 24; i++){ const h = Math.sin(i * 91.7 + t0) * 4375.5, r = h - Math.floor(h), th = r * 6.283, v = size * (2 + 4 * ((r * 13.1) % 1));
    const pd = t => { const s = t; return vadd(posF(t0), [Math.cos(th) * v * s * 0.6, Math.sin(th) * v * s * 0.6, v * s - 16 * s * s]); };
    if (age < 2.5 && pd(age)[2] > posF(t0)[2] - 20) F.line(pd(Math.max(0, age - 0.08)), pd(age), [1, 0.7, 0.3]); }
};
// cumulus field: n clouds scattered in a box around c, base alt z, seeded
F.clouds = (c, n, spread, z, size, seed = 1, col = [0.97, 0.97, 0.98], a = 0.85) => {
  for (let k = 0; k < n; k++){ const h = i => { const x = Math.sin((k * 17.3 + i * 3.7 + seed) * 12.9898) * 43758.5453; return x - Math.floor(x); };
    const cc = [c[0] + (h(1) - 0.5) * spread, c[1] + (h(2) - 0.5) * spread, z + h(3) * size * 0.4], m = 5 + Math.floor(h(4) * 6);
    for (let j = 0; j < m; j++){ const g = i => h(10 + j * 5 + i);
      const p = vadd(cc, [(g(1) - 0.5) * size * 2.2, (g(2) - 0.5) * size * 1.6, g(3) * size * 0.7]);
      F.puff(p, size * (0.5 + 0.6 * g(4)), [col[0] * (0.88 + 0.12 * g(3)), col[1] * (0.88 + 0.12 * g(3)), col[2] * (0.9 + 0.1 * g(3))], a, false, false, g(5)); } }
};
// tall water column from a bomb / torpedo hit or a near miss
F.splash = (T, t0, pos, h) => { const age = T - t0; if (age < 0 || age > 6) return;
  F.emit(T, { t0, t1: t0 + 0.5, rate: 60, life: 4.5, pos: (tb, i, r) => vadd(pos, [(r - 0.5) * h * 0.25, ((r * 5.3) % 1 - 0.5) * h * 0.25, 0]),
    rise: h * 0.9, fall: h * 0.13, r0: h * 0.08, r1: h * 0.3, col: [0.92, 0.95, 0.98], a: 0.7, seed: t0 * 3 });
};
// ship wake: flattened white puffs left behind the stern + bow wave
F.wake = (T, shipPos, len, beam, spd) => {
  F.emit(T, { t0: -120, rate: 6, life: 40, pos: tb => vadd(shipPos(tb), [0, 0, 0]).map((x, j) => j === 2 ? 1.2 : x), r0: beam * 0.4, r1: beam * 2.6, growPow: 0.5, col: [0.9, 0.94, 0.97], a: 0.1, aF: k => 0.1 * (1 - k) * (1 - k), jit: beam * 0.4, flat: true, seed: 5 });
};


// ---------- soft particles (camera-facing quads) and a gradient sky ----------
const BVS = `attribute vec2 aQ; uniform mat4 uPV; uniform vec3 uC, uR, uU; uniform float uS, uRot; varying vec2 vQ;
void main(){ float c = cos(uRot), s = sin(uRot); vec2 q = vec2(c * aQ.x - s * aQ.y, s * aQ.x + c * aQ.y); vQ = aQ; gl_Position = uPV * vec4(uC + (q.x * uR + q.y * uU) * uS, 1.0); }`;
const BFS = `precision highp float; varying vec2 vQ; uniform vec3 uCol; uniform float uA, uSoft, uSeed, uFlat; uniform vec3 uFogC; uniform vec2 uFog; uniform float uD;
void main(){ float r = length(vQ); if (r > 1.0) discard;
  float n = 0.5 + 0.3 * sin(vQ.x * 3.1 + uSeed) * sin(vQ.y * 2.7 + uSeed * 1.7) + 0.2 * sin(vQ.x * 5.3 - uSeed * 2.1) * sin(vQ.y * 4.9 + uSeed);
  float a = smoothstep(1.0, uSoft, r + (n - 0.5) * 0.35) * uA;
  vec3 c = uCol * (1.0 + uFlat * 0.25 * (vQ.y + 0.3) - 0.12 * r);
  gl_FragColor = vec4(mix(c, uFogC, smoothstep(uFog.x, uFog.y, uD)), a); }`;
const SVS = `attribute vec2 aQ; varying vec2 vQ; void main(){ vQ = aQ; gl_Position = vec4(aQ, 0.999, 1.0); }`;
const SFS = `precision highp float; varying vec2 vQ; uniform vec3 uF, uR, uU, uSunD, uHor, uZen, uSunC; uniform vec2 uTan;
void main(){ vec3 d = normalize(uF + vQ.x * uTan.x * uR + vQ.y * uTan.y * uU); float el = d.z;
  vec3 c = mix(uHor, uZen, pow(clamp(el, 0.0, 1.0), 0.55)); if (el < 0.0) c = uHor;
  float sd = max(dot(d, uSunD), 0.0); c += uSunC * (pow(sd, 400.0) * 1.2 + pow(sd, 12.0) * 0.25);
  gl_FragColor = vec4(c, 1.0); }`;
const bProg = mkProg(BVS, BFS), sProg = mkProg(SVS, SFS);
const quadBuf = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1,-1, 1,-1, 1,1, -1,-1, 1,1, -1,1]), gl.STATIC_DRAW);
F.zenith = [0.30, 0.45, 0.68]; F.sunCol = [1, 0.92, 0.75];
function drawSky(){
  const c = F._cb; gl.useProgram(sProg); gl.disable(gl.DEPTH_TEST); gl.depthMask(false);
  gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf); const l = sProg.A("aQ"); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 8, 0);
  gl.uniform3fv(sProg.U("uF"), c.f); gl.uniform3fv(sProg.U("uR"), c.r); gl.uniform3fv(sProg.U("uU"), c.u); gl.uniform3fv(sProg.U("uSunD"), SUN);
  gl.uniform3fv(sProg.U("uHor"), F.sky); gl.uniform3fv(sProg.U("uZen"), F.zenith); gl.uniform3fv(sProg.U("uSunC"), F.sunCol);
  gl.uniform2f(sProg.U("uTan"), Math.tan(F._fov / 2) * cv.width / cv.height, Math.tan(F._fov / 2));
  gl.drawArrays(gl.TRIANGLES, 0, 6); gl.disableVertexAttribArray(l); gl.enable(gl.DEPTH_TEST); gl.depthMask(true);
}
function drawPuffs(eye){
  const c = F._cb; gl.useProgram(bProg); gl.enable(gl.BLEND); gl.depthMask(false);
  gl.bindBuffer(gl.ARRAY_BUFFER, quadBuf); const l = bProg.A("aQ"); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 2, gl.FLOAT, false, 8, 0);
  gl.uniformMatrix4fv(bProg.U("uPV"), false, F._PV); gl.uniform3fv(bProg.U("uR"), c.r); gl.uniform3fv(bProg.U("uU"), c.u);
  gl.uniform3fv(bProg.U("uFogC"), F.sky); gl.uniform2fv(bProg.U("uFog"), FOG);
  for (const p of puffs){ const rel = vsub(p.pos, eye), d = vlen(rel); if (d > FOG[1] * 1.3) continue;
    gl.blendFunc(gl.SRC_ALPHA, p.add ? gl.ONE : gl.ONE_MINUS_SRC_ALPHA);
    gl.uniform3fv(bProg.U("uC"), rel); gl.uniform1f(bProg.U("uS"), p.r); gl.uniform1f(bProg.U("uRot"), ((p.seed || 0) % 1) * 6.28);
    gl.uniform3fv(bProg.U("uCol"), p.col); gl.uniform1f(bProg.U("uA"), p.a); gl.uniform1f(bProg.U("uSoft"), p.add ? 0.0 : p.soft ?? 0.15);
    gl.uniform1f(bProg.U("uSeed"), ((p.seed || 0) % 1) * 20); gl.uniform1f(bProg.U("uFlat"), p.add ? 0 : 1); gl.uniform1f(bProg.U("uD"), p.add ? 0 : d);
    gl.drawArrays(gl.TRIANGLES, 0, 6); }
  gl.disableVertexAttribArray(l); gl.depthMask(true); gl.disable(gl.BLEND);
}

function setCam(eye, target, fov, up){
  const asp = cv.width / cv.height, dist = vlen(vsub(target, eye));
  const near = F.near || 6, far = 400000;
  const f = vnorm(vsub(target, eye)), r = vnorm(vcross(f, up || [0, 0, 1])), u = vcross(r, f); F._cb = { f, r, u };
  F._eye = eye; F._PV = mul4(perspective(fov, asp, near, far), lookAt0(vsub(target, eye), up || [0, 0, 1])); F._fov = fov;
}

const WVS = `attribute vec3 aP; uniform mat4 uPV; uniform vec3 uOff; varying vec3 vW; void main(){ vec3 w = aP + uOff; vW = w; gl_Position = uPV * vec4(w, 1.0); }`;
const WFS = `precision highp float; varying vec3 vW; uniform vec3 uEye, uSunD, uSky, uZen, uDeep, uFogC; uniform vec2 uFog; uniform float uTime;
float h(vec2 p, float t){ return sin(dot(p, vec2(0.0021, 0.0013)) + t * 0.5) * 0.5 + sin(dot(p, vec2(-0.0017, 0.0026)) + t * 0.4) * 0.4
  + sin(dot(p, vec2(0.0061, -0.0043)) + t * 0.9) * 0.22 + sin(dot(p, vec2(0.0093, 0.0071)) - t * 1.1) * 0.15 + sin(dot(p, vec2(-0.017, 0.012)) + t * 1.6) * 0.08; }
void main(){ vec2 p = vW.xy + uEye.xy; float d = length(vW);
  float e = 6.0, a = h(p, uTime), fade = 1.0 - smoothstep(4000.0, 60000.0, d);
  vec3 n = normalize(vec3(-(h(p + vec2(e, 0.0), uTime) - a) / e * 140.0 * fade, -(h(p + vec2(0.0, e), uTime) - a) / e * 140.0 * fade, 1.0) + vec3(0.0, 0.0, 1.5));
  vec3 v = normalize(-vW); float fr = pow(1.0 - max(dot(n, v), 0.0), 4.0);
  vec3 r = reflect(-v, n); vec3 sky = mix(uSky, uZen, pow(clamp(r.z, 0.0, 1.0), 0.5));
  vec3 c = mix(uDeep * (0.85 + 0.15 * a), sky, 0.08 + 0.75 * fr);
  c += vec3(1.0, 0.95, 0.85) * pow(max(dot(r, uSunD), 0.0), 120.0) * 0.8 * fade;
  gl_FragColor = vec4(mix(c, uFogC, smoothstep(uFog.x, uFog.y, d)), 1.0); }`;
const wProg = mkProg(WVS, WFS); F.deep = [0.07, 0.20, 0.30];
function drawSea(eye, PV, T){
  gl.useProgram(wProg); gl.uniformMatrix4fv(wProg.U("uPV"), false, PV); gl.uniform3fv(wProg.U("uOff"), vmul(eye, -1)); gl.uniform3fv(wProg.U("uEye"), eye);
  gl.uniform3fv(wProg.U("uSunD"), SUN); gl.uniform3fv(wProg.U("uSky"), F.sky); gl.uniform3fv(wProg.U("uZen"), F.zenith); gl.uniform3fv(wProg.U("uDeep"), F.deep);
  gl.uniform3fv(wProg.U("uFogC"), F.sky); gl.uniform2fv(wProg.U("uFog"), FOG); gl.uniform1f(wProg.U("uTime"), T);
  gl.bindBuffer(gl.ARRAY_BUFFER, waterBuf); const l = wProg.A("aP"); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, 3, gl.FLOAT, false, 36, 0);
  gl.depthMask(false); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.depthMask(true); gl.disableVertexAttribArray(l);
}

// ---------- detailed snowy terrain (film region) ----------
// heights: the theater's T2 grid (Catmull-Rom) x HM, plus ridged fractal detail so low-level flying looks right
const hsh = (x, y) => { let h = Math.imul(x | 0, 374761393) + Math.imul(y | 0, 668265263); h = Math.imul(h ^ (h >>> 13), 1274126177); return ((h ^ (h >>> 16)) >>> 0) / 4294967296; };
const vnoise = (x, y) => { const i = Math.floor(x), j = Math.floor(y), fx = x - i, fy = y - j, u = fx * fx * (3 - 2 * fx), v = fy * fy * (3 - 2 * fy);
  return lerp(lerp(hsh(i, j), hsh(i + 1, j), u), lerp(hsh(i, j + 1), hsh(i + 1, j + 1), u), v); };
const ridged = (x, y) => { let a = 0, w = 0.5, pr = 1; const wx = x + 0.8 * vnoise(x * 0.37 + 5.2, y * 0.37), wy = y + 0.8 * vnoise(x * 0.37, y * 0.37 + 9.1);
  let px = wx, py = wy; for (let o = 0; o < 5; o++){ let n = 1 - Math.abs(vnoise(px, py) * 2 - 1); n *= n; a += n * w * Math.min(1, pr * 1.6); pr = n;
    const qx = px * 1.6 - py * 1.2, qy = px * 1.2 + py * 1.6; px = qx + 17.3; py = qy - 4.7; w *= 0.5; } return a; };
const cr = (p0, p1, p2, p3, t) => 0.5 * (2 * p1 + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (-p0 + 3 * p1 - 3 * p2 + p3) * t * t * t);
F.HM = 3.0; F.RIDGE = 5200; F.RSCALE = 1 / 9000;
F.baseH = (x, y) => { const T = TMAP, gx = x / CELL, gy = y / CELL, i = Math.floor(gx), j = Math.floor(gy), fx = gx - i, fy = gy - j;
  const g = (a, b) => { a = clamp(a, 0, T.w - 1); b = clamp(b, 0, T.h - 1); const k = b * T.w + a; return T.col[k] === 255 ? -60 : (T.H[k] / HMUL) ; };
  const row = b => cr(g(i - 1, b), g(i, b), g(i + 1, b), g(i + 2, b), fx);
  return cr(row(j - 1), row(j), row(j + 1), row(j + 2), fy) * F.HM; };
F.terrN = (x, y) => { const b = F.baseH(x, y); if (b < 0) return b; const m = clamp(b / 9000, 0.15, 1);
  return b + F.RIDGE * m * (ridged(x * F.RSCALE, y * F.RSCALE) - 0.25) + 500 * (vnoise(x / 1700 + 3.3, y / 1700) - 0.5); };
// canyon carved along a polyline F.canyon = { pts: [[x,y,floorZ]...], W (half floor width), slope }
F.terrH = (x, y) => { const h = F.terrN(x, y), C = F.canyon; if (!C) return h;
  let best = h; const P = C.pts, R = C.reach;
  for (let i = 0; i < P.length - 1; i++){ const a = P[i], b = P[i + 1];
    if (x < Math.min(a[0], b[0]) - R || x > Math.max(a[0], b[0]) + R || y < Math.min(a[1], b[1]) - R || y > Math.max(a[1], b[1]) + R) continue;
    const dx = b[0] - a[0], dy = b[1] - a[1], L = dx * dx + dy * dy || 1;
    const t = clamp(((x - a[0]) * dx + (y - a[1]) * dy) / L, 0, 1), ex = a[0] + dx * t - x, ey = a[1] + dy * t - y, d = Math.sqrt(ex * ex + ey * ey);
    const fz = a[2] + (b[2] - a[2]) * t; if (fz >= best) continue;
    const w = C.Ws ? C.Ws[i] + (C.Ws[i + 1] - C.Ws[i]) * t : C.W;
    const wall = fz + Math.pow(Math.max(0, d - w) / 1100, 1.25) * 1100 * C.slope;
    if (wall < best) best = wall; }
  return best + (best < h ? 120 * (vnoise(x / 400, y / 400) - 0.5) : 0); };
const DVS = `attribute vec3 aP; attribute vec3 aN; uniform mat4 uPV; uniform vec3 uOff; uniform vec4 uG; varying vec2 vG; varying vec3 vW; varying vec3 vN; varying vec3 vA;
void main(){ vec3 w = aP + uOff; vW = w; vA = aP; vN = aN; vG = (aP.xy - uG.xy) / uG.zw; gl_Position = uPV * vec4(w, 1.0); }`;
const DFS = `precision highp float; varying vec2 vG; varying vec3 vW; varying vec3 vN; varying vec3 vA; uniform sampler2D uTG; uniform vec3 uFogC, uSun, uSnow, uRock; uniform vec2 uFog; uniform float uSnowLine;
float hs(vec2 p){ return fract(sin(dot(p, vec2(127.1, 311.7))) * 43758.5453); }
float vn(vec2 p){ vec2 i = floor(p), f = fract(p); f = f * f * (3.0 - 2.0 * f); return mix(mix(hs(i), hs(i + vec2(1, 0)), f.x), mix(hs(i + vec2(0, 1)), hs(i + vec2(1, 1)), f.x), f.y); }
float fbm(vec2 p){ float a = 0.0, w = 0.5; for (int i = 0; i < 4; i++){ a += vn(p) * w; p *= 2.07; w *= 0.5; } return a; }
void main(){ vec3 n = normalize(vN); float d = length(vW);
  vec3 tex = texture2D(uTG, vec2(vG.x, 1.0 - vG.y)).rgb;
  float nz = fbm(vA.xy / 700.0), nz2 = fbm(vA.xy / 90.0);
  float gul = fbm(vec2(vA.x / 260.0, vA.y / 260.0) + vec2(vA.z / 900.0)); float flat_ = smoothstep(0.50, 0.74, n.z + (nz - 0.5) * 0.45 + (gul - 0.5) * 0.25);
  float snow = clamp(flat_ * smoothstep(uSnowLine - 1500.0, uSnowLine + 800.0, vA.z + (nz - 0.5) * 3000.0) + 0.0, 0.0, 1.0);
  vec3 rock = uRock * (0.6 + 0.6 * nz2) * mix(vec3(1.0), tex * 1.6, 0.35);
  // dark conifer patches in the low valleys
  float forest = smoothstep(0.55, 0.7, fbm(vA.xy / 2500.0)) * (1.0 - smoothstep(uSnowLine - 2500.0, uSnowLine + 1500.0, vA.z)) * flat_;
  vec3 sn = uSnow * (0.93 + 0.1 * nz2);
  vec3 c = mix(rock, sn, snow); c = mix(c, vec3(0.13, 0.17, 0.15) * (0.8 + 0.4 * nz2), forest * 0.75);
  float li = 0.45 + 0.75 * max(dot(n, uSun), 0.0);
  c *= li; c += vec3(0.05, 0.07, 0.10) * (1.0 - li);
  gl_FragColor = vec4(mix(c, uFogC, smoothstep(uFog.x, uFog.y, d)), 1.0); }`;
const dProg = mkProg(DVS, DFS); F.snow = [0.93, 0.95, 1.0]; F.rock = [0.30, 0.30, 0.33]; F.snowLine = 3000;
// build a detailed mesh: square centred on (cx, cy), half size R, grid step st; plus a coarser outer ring
F.buildDetail = (cx, cy, R, st) => { const n = Math.round(2 * R / st) + 1, x0 = cx - R, y0 = cy - R, H = new Float32Array(n * n), hole = F.detail && F.detail[0];
  for (let j = 0; j < n; j++) for (let i = 0; i < n; i++){ const x = x0 + i * st, y = y0 + j * st;
    const inH = hole && x - st > hole.x0 && x + st < hole.x1 && y - st > hole.y0 && y + st < hole.y1;
    H[j * n + i] = inH ? F.terrN(x, y) - 6000 : F.terrH(x, y); }
  const chunks = [], rows = Math.floor(65000 / n) - 1;
  for (let j0 = 0; j0 < n - 1; j0 += rows){ const j1 = Math.min(n - 1, j0 + rows), data = new Float32Array((j1 - j0 + 1) * n * 6), idx = [];
    for (let r = j0; r <= j1; r++) for (let c = 0; c < n; c++){ const h = (a, b) => H[clamp(b, 0, n - 1) * n + clamp(a, 0, n - 1)];
      const nr = vnorm([(h(c - 1, r) - h(c + 1, r)) / (2 * st), (h(c, r - 1) - h(c, r + 1)) / (2 * st), 1]);
      data.set([x0 + c * st, y0 + r * st, H[r * n + c], ...nr], ((r - j0) * n + c) * 6); }
    for (let r = j0; r < j1; r++) for (let c = 0; c < n - 1; c++){ const a = (r - j0) * n + c, b = a + 1, d = a + n, e = d + 1; idx.push(a, b, e, a, e, d); }
    const vb = gl.createBuffer(), ib = gl.createBuffer(); gl.bindBuffer(gl.ARRAY_BUFFER, vb); gl.bufferData(gl.ARRAY_BUFFER, data, gl.STATIC_DRAW);
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, ib); gl.bufferData(gl.ELEMENT_ARRAY_BUFFER, new Uint16Array(idx), gl.STATIC_DRAW); chunks.push({ vb, ib, count: idx.length }); }
  (F.detail = F.detail || []).push({ chunks, x0, y0, x1: x0 + (n - 1) * st, y1: y0 + (n - 1) * st }); };
function drawDetail(eye, PV){
  gl.useProgram(dProg); gl.uniformMatrix4fv(dProg.U("uPV"), false, PV); gl.uniform3fv(dProg.U("uSun"), SUN); gl.uniform3fv(dProg.U("uFogC"), F.sky); gl.uniform2fv(dProg.U("uFog"), FOG);
  gl.uniform3fv(dProg.U("uSnow"), F.snow); gl.uniform3fv(dProg.U("uRock"), F.rock); gl.uniform1f(dProg.U("uSnowLine"), F.snowLine);
  gl.uniform4f(dProg.U("uG"), 0, 0, TMAP.w * CELL, TMAP.h * CELL); gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, TMAP.atlasG); gl.uniform1i(dProg.U("uTG"), 0);
  for (const D of [...F.detail].reverse()){ const outer = D !== F.detail[0]; gl.uniform3fv(dProg.U("uOff"), vadd(vmul(eye, -1), [0, 0, outer ? -250 : 0]));
    if (outer){ gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(6, 600); } else gl.disable(gl.POLYGON_OFFSET_FILL);
    for (const c of D.chunks){ gl.bindBuffer(gl.ARRAY_BUFFER, c.vb); for (const [nm, sz, off] of [["aP",3,0],["aN",3,12]]){ const l = dProg.A(nm); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, sz, gl.FLOAT, false, 24, off); }
      gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, c.ib); gl.drawElements(gl.TRIANGLES, c.count, gl.UNSIGNED_SHORT, 0); } }
  gl.disable(gl.POLYGON_OFFSET_FILL); for (const nm of ["aP", "aN"]) gl.disableVertexAttribArray(dProg.A(nm));
}
function drawTerrain(eye, PV, T){
  const fog = F.fog || [30000 + Math.max(0, eye[2]) * 1.5, 85000 + Math.max(0, eye[2]) * 4]; FOG[0] = fog[0]; FOG[1] = fog[1];
  gl.useProgram(tProg);
  gl.uniformMatrix4fv(tProg.U("uPV"), false, PV); gl.uniform3fv(tProg.U("uSun"), SUN); gl.uniform3fv(tProg.U("uFogC"), F.sky); gl.uniform2fv(tProg.U("uFog"), FOG);
  gl.uniform3fv(tProg.U("uOff"), vmul(eye, -1));
  const tA = buf => { gl.bindBuffer(gl.ARRAY_BUFFER, buf); for (const [n, sz, off] of [["aP",3,0],["aCol",3,12],["aN",3,24]]){ const l = tProg.A(n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, sz, gl.FLOAT, false, 36, off); } };
  gl.uniform3fv(tProg.U("uEye"), eye); gl.uniform1f(tProg.U("uTime"), T); gl.uniform1f(tProg.U("uWave"), 1);
  gl.uniform1f(tProg.U("uWave"), 0); drawSea(eye, PV, T);
  if (F.detail){ drawDetail(eye, PV); } else {
  gl.useProgram(gProg);
  gl.uniformMatrix4fv(gProg.U("uPV"), false, PV); gl.uniform3fv(gProg.U("uSun"), SUN); gl.uniform3fv(gProg.U("uFogC"), F.sky); gl.uniform2fv(gProg.U("uFog"), FOG);
  gl.uniform3fv(gProg.U("uOff"), vmul(eye, -1));
  gl.uniform4f(gProg.U("uG"), 0, 0, TMAP.w * CELL, TMAP.h * CELL);
  if (F.localAtlas) updLocalAtlas(F.localAtlas[0], F.localAtlas[1], false);
  const lc = TMAP.loc; gl.uniform4f(gProg.U("uL"), lc ? lc.x0 * CELL : 0, lc ? lc.y0 * CELL : 0, lc ? lc.n * CELL : 1, lc ? lc.n * CELL : 1); gl.uniform1f(gProg.U("uHasL"), lc && TMAP.atlasL ? 1 : 0);
  gl.activeTexture(gl.TEXTURE0); gl.bindTexture(gl.TEXTURE_2D, TMAP.atlasG); gl.uniform1i(gProg.U("uTG"), 0);
  gl.activeTexture(gl.TEXTURE2); gl.bindTexture(gl.TEXTURE_2D, TMAP.atlasL || TMAP.atlasG); gl.uniform1i(gProg.U("uTL"), 2);
  gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(1, 2);
  for (const c of TMAP.chunks){ gl.bindBuffer(gl.ARRAY_BUFFER, c.vb); for (const [n, sz, off] of [["aP",3,0],["aN",3,12]]){ const l = gProg.A(n); gl.enableVertexAttribArray(l); gl.vertexAttribPointer(l, sz, gl.FLOAT, false, 24, off); }
    gl.bindBuffer(gl.ELEMENT_ARRAY_BUFFER, c.ib); gl.drawElements(gl.TRIANGLES, c.count, gl.UNSIGNED_SHORT, 0); }
  gl.disable(gl.POLYGON_OFFSET_FILL); for (const n of ["aP", "aN"]) gl.disableVertexAttribArray(gProg.A(n)); }
  // sea again, depth only: hulls below the waterline stay hidden
  gl.useProgram(tProg); gl.colorMask(false, false, false, false); gl.enable(gl.POLYGON_OFFSET_FILL); gl.polygonOffset(2, 8); tA(waterBuf); gl.drawArrays(gl.TRIANGLES, 0, 6); gl.disable(gl.POLYGON_OFFSET_FILL); gl.colorMask(true, true, true, true);
  for (const n of ["aP", "aCol", "aN"]) gl.disableVertexAttribArray(tProg.A(n));
}
function flatPuffs(eye){   // wakes: flattened spheres lying on the sea
  const fl = puffs.filter(p => p.flat); if (!fl.length) return; puffs = puffs.filter(p => !p.flat);
  gl.useProgram(mProg); gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false);
  for (const p of fl){ gl.uniform4f(mProg.U("uTint"), p.col[0], p.col[1], p.col[2], 1); gl.uniform1f(mProg.U("uAlpha"), p.a);
    const M = modelMat([0,0,0,1], vsub(p.pos, eye), p.r); M[10] *= 0.02; drawModel({ picTex: blankTex, pic: null }, sphere, M, false, true); }
  gl.uniform4f(mProg.U("uTint"), 0, 0, 0, 0); gl.uniform1f(mProg.U("uAlpha"), 1); gl.depthMask(true); gl.disable(gl.BLEND);
}
function drawAll(T){
  const eye = F._eye, PV = F._PV;
  gl.viewport(0, 0, cv.width, cv.height);
  gl.clearColor(...F.sky, 1); gl.clear(gl.COLOR_BUFFER_BIT | gl.DEPTH_BUFFER_BIT);
  gl.disable(gl.CULL_FACE); drawSky(); gl.enable(gl.DEPTH_TEST);
  drawTerrain(eye, PV, T);
  gl.activeTexture(gl.TEXTURE0);
  gl.useProgram(mProg);
  gl.uniformMatrix4fv(mProg.U("uPV"), false, PV); gl.uniform3fv(mProg.U("uSun"), SUN); gl.uniform3fv(mProg.U("uFogC"), F.sky); gl.uniform2fv(mProg.U("uFog"), FOG);
  gl.uniform4f(mProg.U("uTint"), 0, 0, 0, 0); gl.uniform1f(mProg.U("uShadow"), 0); gl.uniform1f(mProg.U("uAlpha"), 1);
  gl.activeTexture(gl.TEXTURE1); gl.bindTexture(gl.TEXTURE_2D, palTex); gl.uniform1i(mProg.U("uPal"), 1); gl.uniform1i(mProg.U("uPic"), 0);
  for (const o of objs){ const M0 = meshes[o.name]; if (!M0) continue; const mesh = o.st ? getMesh(M0.s, o.st) : o.gear ? M0.mg : M0.m, dd = vlen(vsub(o.pos, eye));
    if (dd > FOG[1] + mesh.radius) continue;
    if (o.tint) gl.uniform4f(mProg.U("uTint"), ...o.tint);
    drawModel(M0.s, mesh, modelMat(o.q, vsub(o.pos, eye), o.scale || 1), false, dd > mesh.radius * 40);
    if (o.tint) gl.uniform4f(mProg.U("uTint"), 0, 0, 0, 0); }
  // spinning prop discs last, see-through
  gl.enable(gl.BLEND); gl.blendFunc(gl.SRC_ALPHA, gl.ONE_MINUS_SRC_ALPHA); gl.depthMask(false); gl.uniform1f(mProg.U("uAlpha"), F.propAlpha || 0.32);
  for (const o of objs){ const M0 = meshes[o.name]; if (!M0 || !M0.fr || o.gear) continue; const m = M0.fr[(o.prop || 0) % M0.fr.length];
    if (m.n && vlen(vsub(o.pos, eye)) < FOG[1]) drawModel(M0.s, m, modelMat(o.q, vsub(o.pos, eye), o.scale || 1), false); }
  gl.uniform1f(mProg.U("uAlpha"), 1); gl.depthMask(true); gl.disable(gl.BLEND);
  if (F.drawWorld) for (const o of world.objs){ if (o.s.isPlane || o.s.isShip) continue; const dd = vlen(vsub(o.pos, eye)); if (dd > FOG[1] + o.mesh.radius) continue; drawModel(o.s, o.mesh, modelMat(o.q, vsub(o.pos, eye)), false, dd > o.mesh.radius * 25); }
  // lines (tracers, debris)
  if (lines.length){ const L2 = []; for (const l of lines){ for (const q of [l.a, l.b]) L2.push(q[0] - eye[0], q[1] - eye[1], q[2] - eye[2], 0, 0, SUN[0], SUN[1], SUN[2], COL.tracer, 0); }
    gl.bindBuffer(gl.ARRAY_BUFFER, lineBuf); gl.bufferData(gl.ARRAY_BUFFER, new Float32Array(L2), gl.DYNAMIC_DRAW);
    gl.uniformMatrix4fv(mProg.U("uM"), false, new Float32Array([1,0,0,0, 0,1,0,0, 0,0,1,0, 0,0,0,1])); gl.uniform1f(mProg.U("uTex"), 0);
    bindModelAttrs(lineBuf); for (let i = 0; i < lines.length; i++){ const c = lines[i].col || [1, 0.85, 0.4]; gl.uniform4f(mProg.U("uTint"), c[0], c[1], c[2], 1); gl.drawArrays(gl.LINES, i * 2, 2); } gl.uniform4f(mProg.U("uTint"), 0, 0, 0, 0); }
  // puffs, far to near
  puffs.sort((a, b) => vlen(vsub(b.pos, eye)) - vlen(vsub(a.pos, eye)));
  flatPuffs(eye); drawPuffs(eye);
}
// 2D overlay: letterbox, titles, grade, fades
F.title = null;   // { main, sub, a, pos: "bl"|"c" }
function overlay(fade){
  const W = ov.width, H = ov.height; ox.setTransform(1, 0, 0, 1, 0, 0); ox.clearRect(0, 0, W, H);
  if (F.grade){ ox.fillStyle = F.grade; ox.fillRect(0, 0, W, H); }
  // vignette
  const g = ox.createRadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, H * 0.95); g.addColorStop(0, "rgba(0,0,0,0)"); g.addColorStop(1, "rgba(0,0,0,0.45)"); ox.fillStyle = g; ox.fillRect(0, 0, W, H);
  if (fade > 0){ ox.fillStyle = `rgba(0,0,0,${fade})`; ox.fillRect(0, 0, W, H); }
  const lb = Math.round(H * F.letterbox); ox.fillStyle = "#000"; ox.fillRect(0, 0, W, lb); ox.fillRect(0, H - lb, W, lb);
  const cd = F.card; if (cd){ ox.fillStyle = `rgba(0,0,0,${cd.bg ?? 1})`; ox.fillRect(0, 0, W, H); ox.textAlign = "center"; ox.fillStyle = "#fff"; ox.globalAlpha = cd.a;
    ox.font = `600 ${Math.round(H * (cd.size || 0.07))}px "Noto Serif","Noto Serif CJK TC",Georgia,serif`; ox.fillText(cd.main, W / 2, H * (cd.sub ? 0.48 : 0.52));
    if (cd.sub){ ox.font = `400 ${Math.round(H * 0.036)}px "Noto Serif",Georgia,serif`; ox.fillStyle = "#e4ddcf"; ox.fillText(cd.sub, W / 2, H * 0.58); }
    if (cd.sub2){ ox.font = `400 ${Math.round(H * 0.03)}px "Noto Sans",Arial,sans-serif`; ox.fillStyle = "#c9c3b6"; ox.fillText(cd.sub2, W / 2, H * 0.65); }
    ox.globalAlpha = 1; }
  const t = F.title; if (t && t.a > 0){ ox.globalAlpha = t.a; ox.fillStyle = "#f2ead8"; ox.shadowColor = "rgba(0,0,0,0.8)"; ox.shadowBlur = H * 0.01;
    if (t.pos === "c"){ ox.textAlign = "center"; ox.font = `600 ${Math.round(H * 0.075)}px "Noto Serif CJK TC","Noto Serif",Georgia,serif`; ox.fillText(t.main, W / 2, H * 0.5);
      if (t.sub){ ox.font = `400 ${Math.round(H * 0.032)}px "Noto Serif CJK TC","Noto Serif",Georgia,serif`; ox.fillText(t.sub, W / 2, H * 0.58); } }
    else { ox.textAlign = "left"; const x = W * 0.06, y = H - lb - H * 0.07;
      ox.font = `600 ${Math.round(H * 0.042)}px "Noto Serif CJK TC","Noto Serif",Georgia,serif`; ox.fillText(t.main, x, y);
      if (t.sub){ ox.font = `400 ${Math.round(H * 0.026)}px "Noto Serif CJK TC","Noto Serif",Georgia,serif`; ox.fillText(t.sub, x, y + H * 0.045); } }
    ox.globalAlpha = 1; ox.shadowBlur = 0; }
}
// ---------- film ----------
F.scenes = {};
F.cut = [];      // [{ scene, t0, t1 (scene clock), dur (film seconds), cam(T, k) }]
F.setup = async name => { const S = F.scenes[name]; await S.setup(); F.cur = S;
  for (const id of ["hud","thr","sub","msg","stL","stR","wpn","btns","btnsR","mapPanel","panel","load"]){ const e = document.getElementById(id); if (e) e.style.display = "none"; }
  document.querySelectorAll("body > *").forEach(e => { if (e.id !== "cv" && e.id !== "ov" && e.tagName !== "SCRIPT") e.style.display = "none"; });
  frame = () => {};   // stop the game loop
  const d = 1; ov.width = cv.width = innerWidth * d; ov.height = cv.height = innerHeight * d;
  return S.shots.reduce((a, s) => a + s.dur, 0); };
// film time ft inside the current scene -> render
F.frame = ft => { F.fidx = Math.round(ft * 30);
  const S = F.cur; let acc = 0, shot = S.shots[S.shots.length - 1], k = 1;
  for (const s of S.shots){ if (ft < acc + s.dur){ shot = s; k = (ft - acc) / s.dur; break; } acc += s.dur; }
  const T = lerp(shot.t0, shot.t1, shot.ease ? shot.ease(k) : k);
  objs = []; puffs = []; lines = []; F.title = null; F.card = shot.card ? shot.card(k) : null; F.grade = S.grade || null; if (S.sky) F.sky = S.sky;
  S.world(T, shot);
  const c = shot.cam(T, k); if (F.detail){ const g = F.terrH(c.eye[0], c.eye[1]) + 90; if (c.eye[2] < g) c.eye = [c.eye[0], c.eye[1], g]; } F.near = c.near; setCam(c.eye, c.target, c.fov, c.up);
  if (shot.title) F.title = shot.title(k);
  drawAll(T); overlay(shot.fade ? shot.fade(k) : 0);
  return { T, shot: S.shots.indexOf(shot) };
};
// ---------- set-piece helpers ----------
// a ship steaming on heading hdg (deg) at spd (units/s); pos at T=0 = p0; z = float height
F.ship = (name, p0, hdg, spd, opt = {}) => { const d = F.dirOf(hdg, 0), m = meshes[name].m, len = m.hi[1] - m.lo[1], beam = m.hi[0] - m.lo[0];
  const turn = opt.turn || 0;   // deg/s: circle
  const pos = T => { if (!turn) return [p0[0] + d[0] * spd * T, p0[1] + d[1] * spd * T, p0[2] ?? F.shipZ(name)];
    const R = spd / (turn * D2R), a0 = hdg * D2R, a = a0 + turn * D2R * T; return [p0[0] + R * (Math.cos(a0) - Math.cos(a)), p0[1] + R * (Math.sin(a) - Math.sin(a0)), p0[2] ?? F.shipZ(name)]; };
  const hd = T => hdg + turn * T;
  return { name, pos, hd, q: T => F.att(hd(T), 0, 0), len, beam, stern: T => vadd(pos(T), vmul(F.dirOf(hd(T), 0), -len * 0.47)), at: (T, l) => vadd(pos(T), qRot(F.att(hd(T), 0, 0), l)) };
};
F.drawShip = (T, sh, opt = {}) => { F.obj(sh.name, vadd(sh.pos(T), [0, 0, opt.dz || 0]), opt.q || sh.q(T), opt);
  if (!opt.noWake) F.wake(T, t => sh.stern(t), 0, sh.beam * 0.5); };
// machine-gun burst: tracer lines from gun (fn of time) along aim direction (fn), every 1/rate s, each flies `range` units
F.guns = (T, t0, t1, gun, dir, opt = {}) => { const rate = opt.rate || 18, v = opt.v || 2800 * F.K, life = opt.life || 0.6;
  for (let i = Math.max(0, Math.ceil((T - life - t0) * rate)); t0 + i / rate <= Math.min(T, t1); i++){ const tb = t0 + i / rate, age = T - tb; if (age < 0 || age > life) continue;
    const g = gun(tb), d = vnorm(dir(tb)), a = vadd(g, vmul(d, v * age)), b = vadd(g, vmul(d, v * Math.max(0, age - 0.025)));
    F.line(b, a, opt.col || [1, 0.8, 0.35]); }
  if (T >= t0 && T <= t1 && (Math.floor(T * 30) % 2 === 0)) F.puff(gun(T), opt.flash || 10, [1, 0.8, 0.4], 0.9, true); };
// smoke trail from something moving (pos fn), from t0
F.trail = (T, t0, pos, opt = {}) => F.emit(T, { t0, t1: opt.t1, rate: opt.rate || 25, life: opt.life || 4, seed: opt.seed || t0, pos: tb => pos(tb),
  r0: opt.r0 || 15, r1: opt.r1 || 60, rise: opt.rise || 5, col: opt.col || [0.12, 0.11, 0.1], a: opt.a || 0.7,
  colF: opt.fire ? (k => k < 0.07 ? [1, 0.55, 0.15] : opt.col || [0.12, 0.11, 0.1]) : null, aF: opt.fire ? (k => k < 0.07 ? 0.95 : (opt.a || 0.7) * (1 - k)) : null });
// torpedo track: thin white wake line on the sea from p0 to p1 between t0 and t1 (reaches p1 at t1)
F.torpTrack = (T, t0, t1, p0, p1, w) => { if (T < t0) return; const k = Math.min(1, (T - t0) / (t1 - t0)), n = Math.max(40, Math.round(vlen(vsub(p1, p0)) / w * 1.2));
  for (let i = 0; i <= n * k; i++){ const kk = i / n, age = (k - kk) * (t1 - t0), p = vlerp(p0, p1, kk); p[2] = 1.5;
    p[2] = 4; F.puff(p, w * (1.6 + age * 0.25), [0.9, 0.94, 0.97], 0.22 * Math.max(0, 1 - age / 14), false, false, i * 0.37); } };
// attitude from a position function: nose along the velocity, bank from the turn (or given)
F.pathQ = (pos, T, bank) => { const a = pos(T - 0.05), b = pos(T + 0.05), v = vsub(b, a), h = Math.atan2(v[0], v[1]) / D2R, p = Math.atan2(v[2], Math.hypot(v[0], v[1])) / D2R;
  let r = bank; if (r == null){ const c = pos(T + 0.3), d = vsub(c, b), h2 = Math.atan2(d[0], d[1]) / D2R; let dh = ((h2 - h + 540) % 360) - 180; r = clamp(dh * 6, -70, 70); }
  return F.att(h, p, r); };
// ship AA: random tracer streams up from the hull and black bursts above it
F.shipAA = (T, sh, opt = {}) => { const n = opt.n || 6;
  for (let g = 0; g < n; g++){ const h = x => { const v = Math.sin((g * 13.1 + x) * 91.7) * 43758.5; return v - Math.floor(v); };
    const t0 = (opt.t0 || 0) + h(1) * 0.8, on = (Math.floor((T - t0) / 0.9) % 2) === 0; if (!on || T < t0) continue;
    const lp = [(h(2) - 0.5) * sh.beam * 0.8, (h(3) - 0.5) * sh.len * 0.7, sh.beam * 0.25];
    F.guns(T, t0, 1e9, t => sh.at(t, lp), t => [Math.cos(h(4) * 6.28 + t * 0.3) * 0.6, Math.sin(h(4) * 6.28 + t * 0.3) * 0.6, 0.8], { rate: 7, v: 2600 * F.K, life: 1.4, flash: 25, col: [1, 0.65, 0.3] }); }
  F.emit(T, { t0: opt.t0 || 0, rate: opt.flak || 4, life: 6, seed: opt.seed || 3, pos: (tb, i, r) => vadd(sh.pos(tb), [(r - 0.5) * 9000, ((r * 7.7) % 1 - 0.5) * 9000, 1200 + ((r * 3.3) % 1) * 4000]),
    r0: 60, r1: 220, col: [0.08, 0.07, 0.07], a: 0.8, aF: k => k < 0.03 ? 1 : 0.8 * (1 - k), colF: k => k < 0.03 ? [1, 0.7, 0.3] : [0.08, 0.07, 0.07] }); };
// helper cameras
F.chase = (prog, T, off, look, fov) => { const p = prog.pos(T), q = prog.q(T); return { eye: vadd(p, qRot(q, off)), target: vadd(p, qRot(q, look)), up: qRot(q, [0, 0, 1]), fov }; };
})();

#!/usr/bin/env python3
"""扭面修正（sh_crashfix）的「模擬器版」：給有 x86 零件樹的新 SH（F6F、ZERO21…）用。

sh_crashfix.py 用 walk() 走位元組碼找面，但 F6F/ZERO21 這類 SH 一開頭就是 F0 x86，零件都由 x86 叫進來，
walk() 一個面都看不到（2026-12-10 檢查：兩架都回報 0 個有風險的面，實際上 ZERO21 有 81 個沒貼圖的細長/凹面）。
這支用 tools/shgen/f6f/emu.py 真的把 SH 跑起來（多種狀態 × 多個視角），收集「真的會畫出來」的每一個面，
再挑出有風險的面拆成三角形：
  - 4 點以上，且有頂點離前後兩點連線 < T（預設 2 個模型單位），或本身就是凹多邊形；
  - 沒貼圖的面先修（FA 單色畫線程式 0x4C6ECC 負寬度會漏堆疊 → 當機），再修貼圖面
    （F6F_9 的經驗：貼圖面變凹也會在外部視角當機；遠距離/低細節時貼圖面也走單色程式）；
  - x86 執行時會改寫位元組的面不動（改了會把跳躍蓋掉）。
三角化用耳切法（不產生面積 0 的三角形，凹多邊形也對），貼圖面的三角形帶原本頂點的 UV。
檔案上限 65,024 位元組（FA 已知能載入的最大 SH）：放不下時從最不危險的面開始放棄。

用法：
  python3 sh_crashfix_emu.py IN.SH            只列出有風險的面
  python3 sh_crashfix_emu.py IN.SH OUT.SH     修正
選項：--t 2（門檻）、--flat（只修沒貼圖的面）、--fast（少一點視角）、--e2（從 E2 指令開始跑：ww2auto / u2_core 產生的 SH）
"""
import os, sys, math, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [os.path.join(HERE, 'f6f'), HERE]
import emu
from unicorn import UC_HOOK_MEM_WRITE
from sh_crashfix import metric, find_thunk, SIG, MAX_FILE
from sh_subdivide import pe_sections, insert_blocks, parse_face

if '--e2' in sys.argv:                  # generated SHs (ww2auto / u2_core): run from the E2 op, not 0x48
    sys.path.insert(0, os.path.join(HERE, 'shuttle')); import hdr
    _E2 = {}
    def _go_e2(s, eye, frame):
        s.eye = np.array([eye[0], eye[2], eye[1]], float); s.slots = {}; s.frame = frame
        for k_, v_ in enumerate(s.eye): s.w(0x51cdaa + 2 * k_, '<h', int(max(-32768, min(32767, round(v_)))))
        s.exec(_E2[s.path], (np.zeros(3), np.eye(3)))
    _init0 = emu.SH.__init__
    def _init_e2(s, path, *a, **k):
        _init0(s, path, *a, **k); s.path = path; _E2[path] = hdr.parse(path)[0]['e2']
    emu.SH.__init__ = _init_e2; emu.SH._go = _go_e2

STATES = [
    dict(vars={'_PLgearDown': 0, '_PLgearPos': 0, '_PLleftFlap': 0, '_PLrightFlap': 0}, speed=300, thrust=80, player=1,
         stations={3: ('TANK', 1), 4: ('MK-82', 1)}),
    dict(vars={'_PLgearDown': 1, '_PLgearPos': 0, '_PLleftFlap': -1, '_PLrightFlap': -1}, speed=0, thrust=0, alt=3328,
         stations={3: ('MK-82', 1), 4: ('MK-82', 1)}),
    dict(vars={'_PLgearDown': 1, '_PLgearPos': 0, '_PLleftFlap': -1, '_PLrightFlap': -1}, speed=100, thrust=50),
]


def eye(az, el, dist=400):
    a, e = math.radians(az), math.radians(el)
    return np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)]) * dist


def scan(path, fast=False):
    """回傳 (畫出來的面 {CODE 位移: poly}, x86 寫過的 CODE 位移集合)"""
    sh = emu.SH(path); W = set(); cva, cvs = sh.code['va'], sh.code['vs']

    def hk(mu, acc, addr, size, val, ud):
        if cva <= addr < cva + cvs: W.update(addr - cva + k for k in range(size))
    sh.mu.hook_add(UC_HOOK_MEM_WRITE, hk)
    seen = {}
    azs = range(0, 360, 45 if fast else 30); els = (-60, 0, 60) if fast else (-70, -30, 0, 30, 70)
    for st in STATES:
        for az in azs:
            for el in els:
                for p in sh.run(eye(az, el), dict(st), runs=40 if st['speed'] == 0 else 3): seen.setdefault(p['o'], p)
    return seen, W


def newell(P):
    N = np.zeros(3)
    for i in range(len(P)): N += np.cross(P[i], P[(i + 1) % len(P)])
    return N


def concave(P):
    N = newell(P); L = np.linalg.norm(N)
    if L < 1e-9: return True
    N /= L; n = len(P)
    return min(np.dot(np.cross(P[i] - P[i - 1], P[(i + 1) % n] - P[i]), N) for i in range(n)) < -0.05


def earclip(P):
    """耳切三角化：每一步切掉「同方向、裡面沒有其他頂點、品質最好」的耳朵；面積 0 的耳朵不切。"""
    N = newell(P); N /= np.linalg.norm(N); idx = list(range(len(P))); tris = []

    def area(a, b, c): return np.dot(np.cross(P[b] - P[a], P[c] - P[a]), N) / 2

    def q(a, b, c):
        s = sum(((P[x] - P[y]) ** 2).sum() for x, y in ((a, b), (b, c), (c, a)))
        return 4 * math.sqrt(3) * area(a, b, c) / s if s else 0

    def inside(p, a, b, c):
        return all(np.dot(np.cross(P[v] - P[u], P[p] - P[u]), N) >= -1e-9 for u, v in ((a, b), (b, c), (c, a)))
    while len(idx) > 3:
        best = None
        for k in range(len(idx)):
            a, b, c = idx[k - 1], idx[k], idx[(k + 1) % len(idx)]
            if area(a, b, c) <= 1e-6: continue
            if any(inside(p, a, b, c) for p in idx
                   if p not in (a, b, c) and not any(np.allclose(P[p], P[x]) for x in (a, b, c))): continue
            if best is None or q(a, b, c) > best[0]: best = (q(a, b, c), k)
        if best is None:
            # 卡住：有重複頂點或尖刺（三點共線、面積 0）→ 拿掉一個面積 0 的角（形狀不變），再繼續
            z = [k for k in range(len(idx)) if abs(area(idx[k - 1], idx[k], idx[(k + 1) % len(idx)])) <= 1e-6]
            if not z: return None
            idx.pop(z[0]); continue
        k = best[1]; tris.append((idx[k - 1], idx[k], idx[(k + 1) % len(idx)])); idx.pop(k)
    if area(*idx) > 1e-6: tris.append(tuple(idx))   # 最後剩的三角形面積 0（重複頂點／尖刺）就不要
    return tris or None


def risky(path, T=2.0, flat_only=False, fast=False):
    seen, W = scan(path, fast)
    d = open(path, 'rb').read(); pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = d[code['ro']:code['ro'] + code['vs']]
    out = []; skipped = 0
    for o, p in seen.items():
        P = np.array(p['P'], float); f = parse_face(c, o)
        if f is None or f['n'] < 4 or f['n'] != len(P): continue
        tex = bool(f['fl'] & 4)
        if flat_only and tex: continue
        m = metric(P); cv = concave(P)
        if not (m < T or cv): continue
        if any(o <= w < f['end'] for w in W): skipped += 1; continue
        tris = earclip(P)
        if tris is None: continue
        out.append(dict(p=o, f=f, tris=tris, m=m, cv=cv, tex=tex))
    # 優先：沒貼圖 > 凹 > 距離小
    out.sort(key=lambda r: (r['tex'], not r['cv'], r['m']))
    return out, skipped, len(seen)


def build(d, todo):
    d = bytearray(d); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')

    def tri_bytes(f, t):
        wide = f['fl'] & 0x400
        b = b'\xfc' + f['head'] + b'\x03' + b''.join(struct.pack('<H', f['idx'][i]) if wide else bytes([f['idx'][i]]) for i in t)
        if f['fl'] & 4:
            b += b''.join(bytes(f['uv'][i]) if f['fl'] & 0x100 else struct.pack('<HH', *f['uv'][i]) for i in t)
        return b
    need = sum(sum(len(tri_bytes(r['f'], t)) for t in r['tris']) + 16 for r in todo) + 256
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - code['vs']
    if room < need:                                     # 先移後面的區段，再讀 CODE（v5 教訓）
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(bytes(d), (need - room + 0xFFF) // 0x1000 * 0x1000))
        pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = bytes(c).find(SIG)
    th = find_thunk(d, pe, secs, c, tail)
    blob = bytearray(); inner = []; outer = []; thf = []
    VA = lambda off: code['va'] + off
    for r in todo:
        p, f = r['p'], r['f']
        at = tail + len(blob)
        for t in r['tris']: blob += tri_bytes(f, t)
        j = tail + len(blob); back = f['end'] - (j + 3)
        if -32768 <= back < 32768: blob += b'\x38' + struct.pack('<h', back)
        else:
            assert th is not None, '找不到 do_start_interp'
            k = len(blob); inner += [k + 3, k + 8]; thf.append(('b', k + 8))
            blob += b'\xf0\x00\x68' + struct.pack('<I', VA(f['end'])) + b'\x68\0\0\0\0\xc3'
        go = at - (p + 3)
        if -32768 <= go < 32768: c[p:p + 3] = b'\x38' + struct.pack('<h', go)
        else:
            assert f['end'] - p >= 13 and th is not None, f'面 {p:#x} 太短放不下 F0 跳板'
            c[p:p + 13] = b'\xf0\x00\x68' + struct.pack('<I', VA(at)) + b'\x68\0\0\0\0\xc3'
            outer += [p + 3, p + 8]; thf.append(('c', p + 8))
    while len(blob) % 2: blob += b'\x1e'
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert len(blob) < nxt - code['va'] - len(c), 'CODE 空間不夠'
    for w, o in thf:
        struct.pack_into('<I', blob if w == 'b' else c, o, VA(th + len(blob)))
    return insert_blocks(d, pe, secs, code, c, tail, bytes(blob), extra_relocs=inner, extra_abs=outer)


def fix(d, todo):
    """放得下（≤ MAX_FILE）就全修，不然從清單尾巴（最不危險）開始拿掉。"""
    lo, hi, best = 0, len(todo), None
    while lo <= hi:                                     # 二分找最多能放幾個
        mid = (lo + hi) // 2
        out = build(d, todo[:mid]) if mid else bytes(d)
        if len(out) <= MAX_FILE: best = (out, mid); lo = mid + 1
        else: hi = mid - 1
    return best


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    T = 2.0
    if '--t' in sys.argv: T = float(sys.argv[sys.argv.index('--t') + 1]); a.remove(sys.argv[sys.argv.index('--t') + 1])
    todo, skipped, nseen = risky(a[0], T, '--flat' in sys.argv, '--fast' in sys.argv)
    nf = sum(not r['tex'] for r in todo)
    print(f'{a[0]}: 畫出 {nseen} 個面；有風險 {len(todo)} 個（沒貼圖 {nf}、貼圖 {len(todo) - nf}、凹 {sum(r["cv"] for r in todo)}）；'
          f'x86 會改寫所以跳過 {skipped} 個')
    if len(a) > 1:
        d = open(a[0], 'rb').read()
        out, n = fix(d, todo)
        open(a[1], 'wb').write(out)
        left = todo[n:]
        print(f'{a[1]}: 拆了 {n} 個面（沒貼圖 {sum(not r["tex"] for r in todo[:n])}），{len(out)} 位元組；'
              f'放不下沒修 {len(left)} 個（沒貼圖 {sum(not r["tex"] for r in left)}）')


if __name__ == '__main__': main()

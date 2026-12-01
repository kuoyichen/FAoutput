#!/usr/bin/env python3
"""找出並修正會讓 FA.EXE 當機的「細長、頂點幾乎共線」多邊形（Su-27 系列當機的原因，2026-11-30 用當機傾印檔查到）。

FA.EXE 的單色多邊形畫線程式 0x4C6ECC 每一條掃描線先 push eax/ecx/edx/edi（0x4C728F），
如果這條線的寬度是負的（右邊 < 左邊 - 1）就在 0x4C72DA 直接 jl 回迴圈，沒有 pop → 堆疊少 16 位元組，
最後 popal/ret 會返回到存起來的 ebx（= 最後一個頂點在頂點表 0x515F90 的位址），CPU 去執行頂點資料而當機
（WER：c0000005，位址 FA.EXE+0x1161xx 或 StackHash）。
多邊形在螢幕上變凹或翻面才會有負寬度。FA 把頂點轉到眼睛座標時會量化（中距離約 2 個模型單位一格），
所以 4 點以上、某個頂點離前後兩點連線很近的面（細長條）在某些角度會被扭成凹形 → 當機。
貼圖面（0x4B8820）和平滑著色面（0x4C77D0）的畫線程式沒有這個問題，但遊戲把材質細節調低時貼圖面也會走單色程式。
在 FA 設定（[0x515EF4] 第 1 位元關掉平滑著色）下，所有沒貼圖的面都走單色程式。

修法：把有風險的面（沒貼圖、4 點以上、有頂點離前後兩點連線 < 門檻）拆成三角形（三角形不會變凹）。
原面的開頭改成跳躍到插在簽章前的新區塊：`38 rel16`（距離 ±32 KB 內）或 F0 跳板 `F0 00 68 <區塊> 68 <do_start_interp> C3`，
新區塊裡是三角形（沿用原面的旗標、色號、法向量、平面點、頂點），最後跳回原面結尾。
CODE 放不下時先 grow_vas（一定要在讀取/修改 CODE 之前做，否則 CODE 裡指到 .idata 的位址會被舊內容蓋回去，
v5 就是這樣一畫外部視角就當）。

用法：
  python3 sh_crashfix.py X.SH                 只檢查，列出有風險的面
  python3 sh_crashfix.py X.SH out.SH [--t 2]  修正（門檻預設 2 個模型單位；--all = 所有 4 點以上沒貼圖的面）
SH Editor（tools/sh_editor.html）開檔時做同樣的檢查，有風險會跳出視窗問要不要修正。
模擬檢查（FA 量化 + 畫線邏輯，隨機視角）：tools/shgen/sh_crashsim.py。"""
import os, struct, sys
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections, insert_blocks, parse_face
from sh_scale import walk

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])


def metric(V):
    """多邊形每個頂點到前後兩點連線的距離，取最小值（越小越容易被量化扭成凹形）。"""
    n = len(V); m = 1e9
    for i in range(n):
        a, b, c = V[i-1], V[(i) % n], V[(i+1) % n]
        ac = c - a; L = np.linalg.norm(ac)
        m = min(m, np.linalg.norm(np.cross(b - a, ac)) / L if L else 0.0)
    return m


def quality(a, b, c):
    ar = np.linalg.norm(np.cross(b - a, c - a)) / 2
    s = ((b - a)**2).sum() + ((c - b)**2).sum() + ((a - c)**2).sum()
    return 4 * np.sqrt(3) * ar / s if s else 0.0


def triangulate(V):
    """扇形三角化：試每個頂點當扇心，所有三角形都要和多邊形同方向，取最小三角形品質最高的。"""
    n = len(V); N = np.zeros(3)
    for i in range(n): N += np.cross(V[i], V[(i+1) % n])           # Newell 法向量
    best = None
    for a in range(n):
        tris = [(a, (a+k) % n, (a+k+1) % n) for k in range(1, n-1)]
        q = 1e9; ok = True
        for t in tris:
            cr = np.cross(V[t[1]] - V[t[0]], V[t[2]] - V[t[0]])
            if cr @ N < 0: ok = False; break
            q = min(q, quality(*(V[i] for i in t)))
        if ok and (best is None or q > best[0]): best = (q, tris)
    return best[1] if best else [(0, k, k+1) for k in range(1, n-1)]


MAX_FILE = 65024   # FA 已知能載入的最大 SH（F14.SH、F18.SH）

def risky_faces(c, T=2.0, all_quads=False):
    ops = walk(c)[0]; slots = {}; out = []
    for p in sorted(ops):
        if ops[p] == '82':
            n, t = struct.unpack_from('<HH', c, p+2)
            for i in range(n): slots[t//8+i] = struct.unpack_from('<hhh', c, p+6+6*i)
        elif ops[p] == 'FC':
            f = parse_face(c, p)
            if not f or f['n'] < 4 or f['fl'] & 4 or not f['fl'] & 0x60: continue
            V = np.array([slots.get(i, (0, 0, 0)) for i in f['idx']], float)
            m = metric(V)
            if all_quads or m < T: out.append((p, f, V, m))
    return out


def fix(d, T=2.0, all_quads=False):
    d = bytearray(d); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytes(d[code['ro']:code['ro']+code['vs']])
    todo = risky_faces(c, T, all_quads)
    if not todo: return None, 0
    # 檔案要留在 FA 能載入的大小內（MAX_FILE）：最危險的面先修，放得下幾個修幾個
    todo.sort(key=lambda t: t[3])
    size = lambda f, V: len(triangulate(V)) * (1 + len(f['head']) + 1 + 3 * (2 if f['fl'] & 0x400 else 1)) + 13
    budget = MAX_FILE - len(d) + (-code['vs'] % 512) - 1024; keep = []
    for t in todo:
        n = size(t[1], t[2])
        if n <= budget: keep.append(t); budget -= n
    if len(keep) < len(todo): print(f'  檔案大小上限 {MAX_FILE}：{len(todo) - len(keep)} 個面放不下，沒修')
    todo = keep
    if not todo: return None, 0
    need = sum(len(triangulate(V)) * 30 + 16 for _, f, V, _ in todo) + 256
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    room = nxt - code['va'] - code['vs']
    if room < need:                                     # 先移後面的區段，再讀 CODE
        from f18g_growler import grow_vas
        d = bytearray(grow_vas(bytes(d), (need - room + 0xFFF) // 0x1000 * 0x1000))
        pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro']+code['vs']])
    tail = bytes(c).find(SIG)
    th = find_thunk(d, pe, secs, c, tail)             # do_start_interp 跳板（F0 跳板要用）：簽章後面的 ff 25 <IAT>
    blob = bytearray(); inner = []; outer = []; thf = []
    VA = lambda off: code['va'] + off
    for p, f, V, m in todo:
        at = tail + len(blob)
        wide = f['fl'] & 0x400
        for t in triangulate(V):
            blob += b'\xfc' + f['head'] + b'\x03' + b''.join(struct.pack('<H', f['idx'][i]) if wide else bytes([f['idx'][i]]) for i in t)
        j = tail + len(blob); back = f['end'] - (j + 3)
        if -32768 <= back < 32768: blob += b'\x38' + struct.pack('<h', back)
        else:                                           # 跳不回去：F0 跳板 push 原面結尾; push do_start_interp; ret
            assert th is not None, '找不到 do_start_interp'
            k = len(blob); inner += [k + 3, k + 8]; thf.append(('b', k + 8))
            blob += b'\xf0\x00\x68' + struct.pack('<I', VA(f['end'])) + b'\x68\0\0\0\0\xc3'
        go = at - (p + 3)
        if -32768 <= go < 32768: c[p:p+3] = b'\x38' + struct.pack('<h', go)
        else:
            assert f['end'] - p >= 13 and th is not None
            c[p:p+13] = b'\xf0\x00\x68' + struct.pack('<I', VA(at)) + b'\x68\0\0\0\0\xc3'
            outer += [p + 3, p + 8]; thf.append(('c', p + 8))
    while len(blob) % 2: blob += b'\x1e'
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    assert len(blob) < nxt - code['va'] - len(c), 'CODE 空間不夠'
    for w, o in thf:                                    # 跳板在簽章後面，插入後往後移 len(blob)
        struct.pack_into('<I', blob if w == 'b' else c, o, VA(th + len(blob)))
    out = insert_blocks(d, pe, secs, code, c, tail, bytes(blob), extra_relocs=inner, extra_abs=outer)
    return out, len(todo)


def find_thunk(d, pe, secs, c, tail):
    def r2o(rva):
        for x in secs:
            if x['va'] <= rva < x['va'] + max(x['vs'], x['rs']): return x['ro'] + rva - x['va']
    imp = struct.unpack_from('<I', d, pe+24+96+8)[0]
    if not imp: return None
    q = r2o(imp)
    while struct.unpack_from('<I', d, q+12)[0]:
        oft, _, _, _, ft = struct.unpack_from('<5I', d, q); k = 0
        while True:
            e = struct.unpack_from('<I', d, r2o(oft or ft) + 4*k)[0]
            if not e: break
            if not e & 0x80000000 and d[r2o(e)+2:r2o(e)+2+15] == b'do_start_interp':
                iat = ft + 4*k; pat = b'\xff\x25' + struct.pack('<I', iat)
                i = bytes(c).find(pat, tail)
                return i if i >= 0 else None
            k += 1
        q += 20
    return None


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    T = float(sys.argv[sys.argv.index('--t') + 1]) if '--t' in sys.argv else 2.0
    if '--t' in sys.argv: a.remove(sys.argv[sys.argv.index('--t') + 1])
    allq = '--all' in sys.argv
    d = open(a[0], 'rb').read()
    pe, opt, secs = pe_sections(d); code = next(s for s in secs if s['name'] == 'CODE')
    todo = risky_faces(d[code['ro']:code['ro']+code['vs']], T, allq)
    print(f'{a[0]}: {len(todo)} 個有風險的面（沒貼圖、4 點以上、頂點離連線 < {T}）')
    for p, f, V, m in todo[:30]: print(f'  {p:#06x} n={f["n"]} 色號 {f["col"]} 距離 {m:.2f}')
    if len(a) > 1:
        out, n = fix(d, T, allq)
        if out is None: print('沒有修改（沒有危險的面，或檔案放不下）'); return
        open(a[1], 'wb').write(out); print(f'{a[1]}: 拆了 {n} 個面，{len(out)} 位元組')


if __name__ == '__main__': main()

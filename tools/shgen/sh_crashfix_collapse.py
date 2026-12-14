#!/usr/bin/env python3
"""扭面修正「原地收合版」：給已經滿到 65,024 位元組、sh_crashfix_emu.py 放不下的 SH（Kuoyi 2026-12-15，F6F.SH
0x33cc 的貼圖四邊形在 HO229 任務裡當機，dump FA.EXE.19768）。

不加任何位元組：有風險的面（4 點以上，某個角離前後兩點連線 < T，或是凹多邊形）把最危險的那個角「收合」到前一個角
（頂點索引和 UV 都改成前一個角的），重複到剩下的不同點都安全或只剩 3 點。收合後 FA 畫的是三角形
（重複頂點 = 長度 0 的邊，F14.SH 的鉤子線也是這種退化面），不可能再被取整數扭成凹形。
代價：被收合的角離連線本來就 < T（2 單位），少掉的只是一條很細的三角形。

用法：
  python3 sh_crashfix_collapse.py IN.SH OUT.SH [--t 2] [--e2] [--fast]
  （--e2：ww2auto / u2_core 產生的 SH，同 sh_crashfix_emu.py）
"""
import os, sys, struct
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sh_crashfix_emu as E          # 也處理 --e2
from sh_crashfix import metric
from sh_subdivide import pe_sections, parse_face


MAXLOSS = float(os.environ.get('COLLAPSE_MAXLOSS', '0.25'))   # 少掉的面積比例上限
MAXAREA = float(os.environ.get('COLLAPSE_MAXAREA', '4'))      # 少掉的面積上限（平方單位，2x2 = 20 cm 見方）


def area(Q):
    return 0.5 * np.linalg.norm(E.newell(np.asarray(Q, float)))


def plan(P, T):
    """回傳 [(k, src)]：角 k 收合到 src（都是原本的位置編號）。"""
    keep = list(range(len(P))); out = []
    while len(keep) > 3:
        Q = np.array([P[i] for i in keep], float); n = len(Q)
        if not E.concave(Q) and metric(Q) >= T: break
        if E.concave(Q):                     # 凹：收合轉向最反的角
            N = E.newell(Q); N /= max(np.linalg.norm(N), 1e-9)
            s = [np.dot(np.cross(Q[i] - Q[i - 1], Q[(i + 1) % n] - Q[i]), N) for i in range(n)]
            j = int(np.argmin(s))
        else:                                # 細：收合離前後連線最近的角
            def dist(i):
                a, b, c = Q[i - 1], Q[i], Q[(i + 1) % n]; ac = c - a; L = np.linalg.norm(ac)
                return np.linalg.norm(np.cross(b - a, ac)) / L if L else 0.0
            j = min(range(n), key=dist)
        out.append((keep[j], keep[j - 1])); keep.pop(j)
    return out


def main():
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    T = 2.0
    if '--t' in sys.argv: T = float(sys.argv[sys.argv.index('--t') + 1]); a.remove(sys.argv[sys.argv.index('--t') + 1])
    src, dst = a[0], a[1]
    seen, W = E.scan(src, '--fast' in sys.argv)
    d = bytearray(open(src, 'rb').read()); pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE'); ro = code['ro']
    c = bytes(d[ro:ro + code['vs']])
    n_face = n_corner = skipped = n_cv = n_big = 0
    for o, p in sorted(seen.items()):
        P = np.array(p['P'], float); f = parse_face(c, o)
        if f is None or f['n'] < 4 or f['n'] != len(P): continue
        if not (metric(P) < T or E.concave(P)): continue
        if E.concave(P) and '--concave' not in sys.argv: n_cv += 1; continue   # 凹面收合會把凹口補滿、貼圖外插（MOSQ 白斑）
        if any(o <= w < f['end'] for w in W): skipped += 1; continue
        moves = plan(P, T)
        if not moves: continue
        keep = sorted(set(range(len(P))) - {k for k, _ in moves})
        A0, A1 = area(P), area(P[keep])
        if A0 <= 0 or (A0 - A1) / A0 > MAXLOSS or A0 - A1 > MAXAREA: n_big += 1; continue   # 整條細長面：收合會少掉一大塊（MOSQ 白斑）
        wide = f['fl'] & 0x400; tex = f['fl'] & 4; small_uv = f['fl'] & 0x100
        idx, uv = list(f['idx']), list(f['uv'] or [])
        for k, s in moves:                   # 依序收合（s 可能本身已被收合過，取它現在的值）
            idx[k] = idx[s]
            if tex: uv[k] = uv[s]
        q = f['end'] - (f['n'] * ((2 if wide else 1) + ((2 if small_uv else 4) if tex else 0)))  # 索引開始處
        b = b''.join(struct.pack('<H', i) if wide else bytes([i]) for i in idx)
        if tex: b += b''.join(bytes(u) if small_uv else struct.pack('<HH', *u) for u in uv)
        assert q + len(b) == f['end'] and c[q - 1] == f['n']
        d[ro + q:ro + f['end']] = b
        n_face += 1; n_corner += len(moves)
    open(dst, 'wb').write(bytes(d))
    print(f'{src}: 畫出 {len(seen)} 個面；原地收合 {n_face} 個面 / {n_corner} 個角；x86 改寫跳過 {skipped}；'
          f'凹面沒動 {n_cv}；少掉面積 >{MAXLOSS:.0%} 或 >{MAXAREA:g} 平方單位沒動 {n_big}；{len(d)} 位元組（不變）')


if __name__ == '__main__': main()

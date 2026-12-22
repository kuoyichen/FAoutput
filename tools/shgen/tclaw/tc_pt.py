#!/usr/bin/env python3
"""TCLAW.PT (Tiger's Claw CV-07 flying carrier) from the factory KC135.PT flight model (runway take-off, flies like a
heavy jet): python3 tc_pt.py KC135.PT TCLAW.PT
- names: "TCS Tiger's Claw" / "TCS Tiger's Claw CV-07" / TCLAW.PT; shape tclaw.SH, shadow tclaw_s.SH
- object flags $2bf3 -> $cebf3: + 0x4000 flyable (player can pick it), + 0x8000 landable (planes land on it; FA_FC1
  makes a PT with this bit a flying carrier), + 0x40000 catapult, + 0x80000 arresting wires (as NIMZ/KITT $c8331)
- PLANE[32] low-speed alpha 15 -> 0: FA pitches the nose up to 15 deg above the flight path when V - Vs1G < PLANE[31]
  (0x476DAF); a carrier should stay deck-level in level flight (Kuoyi 2026-12-22: "平飛但有翹頭角度")
- envelopes: low-speed edge (points before the top point) x VS_K: FA lift L = V/(Vs+min(Vs,146)) < 1 below ~260 kt with
  the KC-135 Vs 287 fps; the sink 64(1-L) fps is held off by a climbing flight path = nose up while flying level
- cockpit eye on the bridge: words (x, up, fwd) = vertex units x 4 (WASP container) = tc_geom.EYE"""
import sys, os, re
_HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _HERE)
import tc_geom as G

VS_K = 0.42          # 1G Vs 287 -> 120 fps at sea level: full lift from ~240 fps (142 kt)
FLAGS = 0x2bf3 | 0x4000 | 0x8000 | 0x40000 | 0x80000


def make(src):
    t = open(src, newline='').read()
    nl = '\r\n' if '\r\n' in t else '\n'
    def sub(pat, rep, n=1):
        nonlocal t
        t2, k = re.subn(pat, rep, t, count=n, flags=re.M)
        assert k == n, (pat, k)
        t = t2
    sub(r'(ptr ot_names\s*\n\s*dword )\$2bf3', r'\g<1>$%x' % FLAGS)
    ex, ef, ez = G.EYE
    sub(r'word 0(\s*\n\s*)word -20(\s*\n\s*)word -108(\s*\n\s*ptr hudName)',
        r'word %d\g<1>word %d\g<2>word %d\g<3>' % (ex * 4, ez * 4, ef * 4))
    sub(r'(word 20\s*\n\s*word 84\s*\n\s*word )15(\s*\n\s*word 140)', r'\g<1>0\g<2>')   # PLANE[31] 84, [32] alpha 0
    sub(r'string "KC-135"', 'string "Tiger\'s Claw"')
    sub(r'string "KC-135 Stratotanker"', 'string "TCS Tiger\'s Claw CV-07"')
    sub(r'string "KC135.PT"', 'string "TCLAW.PT"')
    sub(r'string "kc135.SH"', 'string "tclaw.SH"')
    sub(r'string "kc135_s.SH"', 'string "tclaw_s.SH"')
    sub(r'^;-+ KC-135(?=\r?$)', ';-------------------------------- TCS Tiger\'s Claw CV-07 (flying carrier, needs FA_FC1.EXE)')
    sub(r'^; 0 = rating for KC-135(?=\r?$)', '; 0 = rating for TCLAW')
    t = slow_env(t)
    return t


def slow_env(t):
    i = t.index(':env')
    head, body = t[:i], t[i:]
    out, pos = [], 0
    for m in re.finditer(r';--- envelope for G = -?\d+', body):
        out.append(body[pos:m.start()])
        j = body.find(';---', m.end()); j = len(body) if j < 0 else j
        blk = body[m.start():j]
        w = [int(x) for x in re.findall(r'word (-?\d+)', blk)[:4]]
        top = w[2]
        k = [0]
        def rep(mm):
            n = k[0]; k[0] += 1
            v = int(mm.group(2))
            return mm.group(1) + str(max(60, round(v * VS_K)) if n < top else v)
        # points: word speed / dword alt pairs after the 4 header words
        hdr = re.match(r'(.*?word -?\d+\s*\n\s*word -?\d+\s*\n\s*word -?\d+\s*\n\s*word -?\d+)', blk, re.S)
        rest = re.sub(r'(word )(-?\d+)(?=\s*\n\s*dword)', rep, blk[hdr.end():])
        out.append(blk[:hdr.end()] + rest)
        pos = j
    out.append(body[pos:])
    return head + ''.join(out)


if __name__ == '__main__':
    if len(sys.argv) != 3: sys.exit(__doc__)
    open(sys.argv[2], 'w', newline='').write(make(sys.argv[1]))
    print('ok', sys.argv[2], 'flags $%x' % FLAGS)

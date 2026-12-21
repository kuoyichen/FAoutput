#!/usr/bin/env python3
"""NIMZ.NT for the new NIMZ.SH: hardpoints moved onto the modelled sponsons (same 9 hardpoints, so the NT size words
stay valid). Weapons: RIM-7 Sea Sparrow = ROLAND.JT (see skill/FA_JT_weapons.MD; there is no RAM JT, ROLAND stands in),
Mk 15 Phalanx = PHALANX.JT. Exactly ONE primary ($8): the forward starboard Sea Sparrow.
usage: python3 nimz_nt.py IN.NT OUT.NT"""
import sys, re, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nimz_geom as G
from nimz_build import spon_x

def spot(i, dx=0, df=0, dz=7):
    kind, f, X, r = G.SPONSONS[i]
    x, s = spon_x(f, X, r)
    return int(round((x + dx) * 4)), int(round((G.ZD - 5 + dz) * 4)), int(round((f + df) * 4))

STB, AFT, PORT, FWD = 16380, 32760, 49140, 0
# (flag, pos, centre heading, arc, elev arc, JT, qty)
HP = [(0xa, spot(1), PORT, 21840, 16380, 'PHALANX.JT', 1500),          # fwd port CIWS
      (0xa, spot(4), 40950, 21840, 16380, 'PHALANX.JT', 1500),         # aft port CIWS (port quarter)
      (0x8, spot(0), STB, 21840, 16380, 'ROLAND.JT', 8),               # fwd stbd Mk 29 Sea Sparrow = PRIMARY
      (0xa, spot(2), PORT, 21840, 16380, 'ROLAND.JT', 8),              # aft port Mk 29 Sea Sparrow
      (0xa, spot(3), STB, 21840, 16380, 'ROLAND.JT', 21),              # aft stbd Mk 49 RAM (stand-in)
      (0xa, spot(0, df=-6, dz=4), STB, 21840, 16380, 'PHALANX.JT', 1500),   # fwd stbd sponson CIWS
      (0xa, spot(3, df=6, dz=4), 24570, 21840, 16380, 'PHALANX.JT', 1500)]  # aft stbd sponson CIWS

def main(src, dst):
    t = open(src, encoding='latin-1', newline='').read()
    crlf = '\r\n' in t; t = t.replace('\r\n', '\n')
    blocks = re.split(r'(;-------- hardpoint \d+\n)', t)
    out = blocks[0]
    for k in range(1, len(blocks), 2):
        n = int(re.search(r'\d+', blocks[k]).group()); body = blocks[k + 1]
        if n < len(HP):
            fl, (x, u, f), h, arc, el, jt, q = HP[n]
            lines = body.split('\n')
            w = [i for i, l in enumerate(lines) if l.strip().startswith('word')]
            vals = [f'${fl:x}', x, u, f, h, 0, arc, el]
            for i, v in zip(w[:8], vals): lines[i] = f'    word {v}'
            lines[w[8]] = f'    word {q}'
            body = '\n'.join(lines)
            out += blocks[k] + body
            continue
        out += blocks[k] + body
    for n, hp in enumerate(HP):
        out = re.sub(rf'(:defaultTypeName{n}\n\tstring ")[^"]*"', rf'\g<1>{hp[5]}"', out)
    # NIMZ_36: renamed CVN68 (Kuoyi keeps the stock NIMZ; FA_HJ16 CV1 spawns the island ~CVN68T.OT for it)
    if G.CVN == '65':    # USS Enterprise CVN-65 (2026-12-21): same ship systems, own names, commissioned 1961
        out = out.replace('string "Nimitz"', 'string "CVN-65 Enterprise"').replace('string "Nimitz Class CVN"', 'string "Enterprise Class CVN-65"')
        assert '    dword 1975\n' in out
        out = out.replace('    dword 1975\n', '    dword 1961\n', 1)
    else:
        out = out.replace('string "Nimitz"', 'string "CVN-68 Nimitz"').replace('string "Nimitz Class CVN"', 'string "Nimitz Class CVN-68"')
    out = out.replace('string "NIMZ.NT"', f'string "CVN{G.CVN}.NT"').replace('string "nimz.SH"', f'string "cvn{G.CVN}.SH"')
    if crlf: out = out.replace('\n', '\r\n')
    open(dst, 'w', encoding='latin-1', newline='').write(out)
    print(dst)

if __name__ == '__main__':
    main(*sys.argv[1:3])

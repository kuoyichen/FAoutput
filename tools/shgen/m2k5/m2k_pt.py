#!/usr/bin/env python3
"""M2K5.PT stations for the m2k_stores.py loadout (Mirage 2000-5 real stations; x, up, fwd = weapon centre):
hp4 centre tank (0,-10,0) F350.GAS, hp5 front fuselage MICA EM pair (6,-8,24), hp6 rear fuselage MICA IR pair
(6,-8,-16) ADENIN.JT, hp7 inner wing tank pair (26,-10,-8) F500.GAS, hp8 outer wing Magic 2 pair (33,-6,-15) R550.JT.
usage: m2k_pt.py IN.PT OUT.PT [D]   (keeps CRLF; D = the two-seat M2K5D names)"""
import re, sys
ST = {4: ((0, -10, 0), 'F350.GAS', 1), 5: ((6, -8, 24), 'MICA.JT', 2), 6: ((6, -8, -16), 'ADENIN.JT', 2),
      7: ((26, -10, -8), 'F500.GAS', 2), 8: ((33, -6, -15), 'R550.JT', 2)}


def main():
    src, dst = sys.argv[1:3]
    L = open(src, 'rb').read().decode('latin-1').split('\r\n')
    for hp, ((x, u, f), name, n) in ST.items():
        i = L.index(';-------- hardpoint %d' % hp)
        for k, v in zip((2, 3, 4), (x, u, f)): L[i + k] = re.sub(r'word -?\d+', 'word %d' % v, L[i + k])
        j = next(k for k in range(i, i + 14) if L[k].strip() == 'ptr defaultTypeName%d' % hp)
        assert L[j + 2].strip().startswith('word '); L[j + 2] = re.sub(r'word \d+', 'word %d' % n, L[j + 2])
        t = L.index(':defaultTypeName%d' % hp); L[t + 1] = re.sub(r'"[^"]*"', '"%s"' % name, L[t + 1])
    if sys.argv[3:4] == ['D']:          # two-seat Mirage 2000-5DI (m2k_twoseat.py): own names + shape
        for a, b in (('"M2000-5EI"', '"M2000-5DI"'), ('"Mirage 2000-5EI ROCAF"', '"Mirage 2000-5DI ROCAF"'),
                     ('"M2K5.PT"', '"M2K5D.PT"'), ('"m2k5.SH"', '"m2k5d.SH"')):
            k = next(k for k, l in enumerate(L) if a in l); L[k] = L[k].replace(a, b)
    open(dst, 'wb').write('\r\n'.join(L).encode('latin-1'))


if __name__ == '__main__':
    main()

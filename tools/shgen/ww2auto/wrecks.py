#!/usr/bin/env python3
"""FA loads a plane's wrecks from its PT shadow string: "<base>_s.SH" -> BASE_A..D.SH.
With our own NAME_S.SH the wrecks must exist as NAME_A..D.SH.  Stop-gap (2026-12-11): copy the donor's stock
wrecks.  Superseded 2026-12-12 by wreck.py (real wrecks cut from the current model, Kuoyi asked).
Usage: wrecks.py NAME OUTDIR [DONOR]   (DONOR default from WRECK below)"""
import sys, os, shutil
REPO = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../..')
WRECK = dict(G4M1='ATL', LANCA='ATL', B25='ATL', B24='ATL', TBF='ATL', SBD='ATL',
             ME262='BAST', ME163='BAST', HE162='BAST')
def wrecks(name, out, donor=None):
    donor = donor or WRECK.get(name, 'F26')
    os.makedirs(out, exist_ok=True)
    res = []
    for c in 'ABCD':
        dst = os.path.join(out, f'{name}_{c}.SH')
        assert len(f'{name}_{c}') <= 8, dst
        shutil.copyfile(os.path.join(REPO, 'SH', f'{donor}_{c}.SH'), dst); res.append(dst)
    return res
if __name__ == '__main__':
    print('\n'.join(wrecks(sys.argv[1], sys.argv[2], sys.argv[3] if len(sys.argv) > 3 else None)))

#!/usr/bin/env python3
"""PT envelope divide-by-zero check / fix (FA.EXE 0x49D472 crash, 2026-12-14).

FA.EXE looks up the speed range of an envelope block at the aircraft's altitude in 0x49D2D0:
  min side: first segment i (from point 0)    with alt[i] <= A <= alt[i+1]
  max side: first segment i (from the peak)   with alt[i] >= A >= alt[i+1]
and interpolates in 0x49D440:  spd = spd[i] + (A - alt[i]) * (spd[i+1] - spd[i]) / (alt[i+1] - alt[i]).
If that first segment is flat (alt[i] == alt[i+1] == A) it divides by zero -> c0000094 at 0x49D472.
The G-limit routine 0x452140 looks up EVERY block from gMin to gMax, so a "dummy" block whose points are
all at altitude 0 (n=2, altIdx/spdIdx -1, all zero: written by ww2auto/ww2_pt.cjs for G values the plane
cannot pull) crashes as soon as an aircraft of that type is processed at exactly 0 ft (A = alt >> 8 == 0),
e.g. when objects are created at 0 ft. No factory PT has such a block; the dump of 2026-12-14 (A5M4) did.

Fix (same game behaviour, no zero divisor): in an all-zero-altitude block, interior points / the 2nd point
get altitude 1 ft; any other flat segment the lookup can hit first gets one end lifted by 1 ft, so every
segment the lookup can hit has a non-zero height.
  python3 pt_envfix.py check FILE_OR_DIR...        list risky blocks (exit 1 if any)
  python3 pt_envfix.py fix OUTDIR FILE_OR_DIR...   write fixed copies (same names) to OUTDIR
  python3 pt_envfix.py fix --inplace FILE_OR_DIR...
"""
import os, re, sys

HDR = re.compile(r'^;--- envelope for G\s*=\s*(-?\d+)')
VAL = re.compile(r'^(\s*)(word|dword)\s+(\S+)(.*)$')


def num(s):
    s = s.strip()
    neg = s.startswith('-')
    if neg: s = s[1:]
    v = int(s[1:], 16) if s.startswith('$') else int(s[2:], 16) if s.lower().startswith('0x') else int(s)
    return -v if neg else v


def blocks(lines):
    """yield (g, [line index of each value]) for every envelope block"""
    i = 0
    while i < len(lines):
        m = HDR.match(lines[i])
        if not m:
            i += 1; continue
        idx = []; j = i + 1
        while j < len(lines) and not HDR.match(lines[j]) and not lines[j].startswith(':'):
            if VAL.match(lines[j]): idx.append(j)
            elif lines[j].strip() and not lines[j].strip().startswith(';'): break
            j += 1
        yield int(m.group(1)), idx
        i = j


def decode(lines, idx):
    v = [num(VAL.match(lines[k]).group(3)) for k in idx]
    n = v[1]
    pts = [(v[4 + 2 * k], v[5 + 2 * k]) for k in range((len(v) - 4) // 2)]
    return n, pts


def set_alt(lines, idx, k, alt):
    li = idx[5 + 2 * k]
    m = VAL.match(lines[li])
    lines[li] = '%s%s %d%s' % (m.group(1), m.group(2), alt, m.group(4))


def flat_hits(n, pts):
    """(side, segment, altitude) for every flat segment the lookup hits first"""
    p = lambda i: pts[i] if i < len(pts) else (0, 0)
    pk, best = -1, -1
    for i in range(n - 1, -1, -1):
        if best < p(i)[1]: best, pk = p(i)[1], i
    out = []
    if pk < 0: return out
    for A in sorted({p(i)[1] for i in range(n + 1)}):
        if A < 0 or best < A: continue
        for i in range(n):
            if p(i)[1] <= A <= p(i + 1)[1]:
                if p(i)[1] == p(i + 1)[1]: out.append(('min', i, A))
                break
        for i in range(pk, n):
            if p(i)[1] >= A >= p(i + 1)[1]:
                if p(i)[1] == p(i + 1)[1]: out.append(('max', i, A))
                break
    return out


def risky(n, pts):
    """altitudes A (ft) at which FA.EXE would divide by zero for this block"""
    return sorted({A for _, _, A in flat_hits(n, pts)})


def fix_lines(lines):
    report = []
    for g, idx in blocks(lines):
        if len(idx) < 6: continue
        n, pts = decode(lines, idx)
        bad = risky(n, pts)
        if not bad: continue
        if all(pts[k][1] == 0 for k in range(n)) and n >= 2:
            # dummy block (all points at 0 ft): 0, 1, 1, ..., 0 (n >= 3) or 0, 1 (n = 2)
            for k in range(1, n):
                set_alt(lines, idx, k, 0 if (k == n - 1 and n >= 3) else 1)
        else:
            # other flat segments the lookup can hit first: lift one end of each by 1 ft, re-check, repeat
            for _ in range(8):
                n2, pts2 = decode(lines, idx)
                hits = flat_hits(n2, pts2)
                if not hits: break
                for side, i, A in hits:
                    k = i + 1 if side == 'min' else i
                    if k < n2: set_alt(lines, idx, k, A + 1)
        n2, pts2 = decode(lines, idx)
        report.append((g, n, bad, 'fixed' if not risky(n2, pts2) else 'STILL RISKY, check by hand'))
    return report


def files(args):
    for a in args:
        if os.path.isdir(a):
            for f in sorted(os.listdir(a)):
                if f.upper().endswith('.PT'): yield os.path.join(a, f)
        else:
            yield a


def main():
    if len(sys.argv) < 3 or sys.argv[1] not in ('check', 'fix'):
        print(__doc__); sys.exit(2)
    mode, rest = sys.argv[1], sys.argv[2:]
    inplace = outdir = None
    if mode == 'fix':
        if rest[0] == '--inplace': inplace = True; rest = rest[1:]
        else: outdir = rest[0]; rest = rest[1:]; os.makedirs(outdir, exist_ok=True)
    total = 0
    for f in files(rest):
        raw = open(f, 'rb').read()
        eol = '\r\n' if b'\r\n' in raw else '\n'
        lines = raw.decode('latin1').split(eol)
        rep = fix_lines(lines)
        if not rep: continue
        total += 1
        print(os.path.basename(f) + ': ' + '; '.join('G%d n%d div0 at %s ft -> %s' % (g, n, b, s) if mode == 'fix'
                                                     else 'G%d n%d div0 at %s ft' % (g, n, b) for g, n, b, s in rep))
        if mode == 'fix':
            out = f if inplace else os.path.join(outdir, os.path.basename(f))
            open(out, 'wb').write(eol.join(lines).encode('latin1'))
    print('%d PT file(s) with risky envelope blocks' % total)
    sys.exit(1 if (mode == 'check' and total) else 0)


if __name__ == '__main__':
    main()

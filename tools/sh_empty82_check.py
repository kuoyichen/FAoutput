"""Kuoyi RULE (2026-12-16, FLETCH/TAKAO crash): no SH may hold a vertex block `82 00 <count 0>`.
FA.EXE loads vertices with decrement-then-test (0x4D1EB3), so count 0 loops 65,536 times and reads/writes
past the shape -> crash as soon as that part is drawn (ww2bb thin barrels rounded to nothing left an empty C4 part).

Walks every reachable bytecode path like tools/sh_flow.js reach() (node branches, C4/C8/A6 parts, jumps,
anim lists, F0 hand-backs found by push imm32) and reports reachable 82 blocks with count 0.
usage: python3 tools/sh_empty82_check.py FILE_OR_DIR ...   (exit 1 if any FAIL)
"""
import os, struct, sys

SIG = bytes([0xFF, 0x25])


def code_section(d):
    if len(d) < 0x40 or d[:2] != b'MZ': return None
    pe = struct.unpack_from('<I', d, 0x3c)[0]
    ns = struct.unpack_from('<H', d, pe + 6)[0]
    so = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
    secs = []
    for i in range(ns):
        n, vs, va, rs, rp = struct.unpack_from('<8sIIII', d, so + 40 * i)
        secs.append((n.rstrip(b'\0').decode('latin1'), vs, va, rs, rp))
    c = next((s for s in secs if s[0] == 'CODE'), secs[0] if secs else None)
    if not c: return None
    _, vs, va, rs, rp = c
    return d[rp:rp + min(vs, rs)], 0x400000 + va, va, rp


def empty82(d):
    cs = code_section(d)
    if not cs: return None
    c, _, va, RAW = cs
    L = len(c)
    h = lambda a: struct.unpack_from('<h', c, a)[0] if a + 2 <= L else 0
    H = lambda a: struct.unpack_from('<H', c, a)[0] if a + 2 <= L else 0
    D = lambda a: struct.unpack_from('<I', c, a)[0] if a + 4 <= L else 0
    # thunk area (FF 25 jmp [imm32]) after the last 9-byte signature is not bytecode
    sig = L
    ok = lambda t: 0 <= t < sig
    seen, x86seen, stack, bad = set(), set(), [0x0E], []

    def scan_x86(s, depth):
        if s in x86seen or depth > 3: return
        x86seen.add(s)
        for k in range(s, min(s + 0x400, L - 5)):
            if c[k] == 0x68:
                for base in (0x400000 + va, va):          # push of a bytecode VA (FA image or file VA)
                    X = D(k + 1) - base
                    if ok(X): stack.append(X)
            elif c[k] == 0xC7 and c[k + 1] == 0x04 and c[k + 2] == 0x24:     # mov [esp], imm32
                for base in (0x400000 + va, va):
                    X = D(k + 3) - base
                    if ok(X): stack.append(X)
            elif c[k] in (0xE8, 0xE9):
                X = k + 5 + struct.unpack_from('<i', c, k + 1)[0]
                if 0 < X < L: scan_x86(X, depth + 1)

    while stack:
        p = stack.pop()
        for _ in range(200000):
            if not ok(p) or p in seen or p + 2 > L: break
            seen.add(p)
            op = c[p]
            if op == 0x1E: break
            if op == 0xBC: p += 2; continue
            if op == 0x38: p = p + 3 + h(p + 1); continue
            if op not in (0xFC, 0xF6) and c[p + 1] != 0: break
            if op == 0: break
            if op == 0x82:
                n = H(p + 2)
                if n == 0: bad.append(p + RAW)     # file offset
                p += 6 + 6 * n; continue
            if op == 0xFC:
                fl = H(p + 1); q = p + 5
                if fl & 0x60: q += 6 + (3 if fl & 0x200 else 6)
                if q >= L: break
                k = c[q]; q += 1 + (2 * k if fl & 0x400 else k)
                if fl & 4: q += k * (2 if fl & 0x100 else 4)
                p = q; continue
            if op == 0xF6: p += 7; continue
            if op in (0x06, 0x0C, 0x0E, 0x10, 0x6C):
                Lr = 18 if op == 0x06 else 10 if op == 0x6C else 14
                stack += [p + Lr - 2 + h(p + Lr - 4), p + Lr + h(p + Lr - 2)]; p += Lr; continue
            if op == 0x12: stack.append(p + 4 + h(p + 2)); p += 4; continue
            if op == 0x48: p = p + 4 + h(p + 2); continue
            if op == 0x40:
                n = H(p + 2)
                if n <= 64: stack += [p + 4 + 2 * j + h(p + 4 + 2 * j) for j in range(n)]
                break
            if op == 0xC4: stack.append(p + 16 + h(p + 14)); p += 16; continue
            if op == 0xC8: stack.append(p + 8 + h(p + 6)); p += 8; continue
            if op == 0xA6: stack.append(p + 6 + h(p + 2)); p += 6; continue
            skip = {0x96: 6, 0x72: 4, 0xAC: 4, 0xB8: 4, 0xCA: 4, 0xDA: 4, 0xB2: 2, 0x70: 2, 0x66: 10, 0xD0: 4, 0xE0: 4,
                    0x7A: 10, 0x78: 12, 0xE2: 16, 0xCE: 0x28, 0xF2: 4}.get(op)
            if skip: p += skip; continue
            if op == 0x42:
                q = p + 2
                while q < L and c[q]: q += 1
                p = q + 1; continue
            if op == 0xF0: scan_x86(p + 2, 0); break
            break
    # parts handed out by x86 (turret / wake F0 code computes the address at run time): also take every
    # C4 / C8 / A6 op pattern anywhere whose target is an empty 82 block
    for p in range(0, sig - 16):
        if c[p + 1] != 0: continue
        t = {0xC4: lambda: p + 16 + h(p + 14), 0xC8: lambda: p + 8 + h(p + 6), 0xA6: lambda: p + 6 + h(p + 2)}.get(c[p])
        if t is None: continue
        t = t()
        if 0 <= t < L - 4 and c[t] == 0x82 and c[t + 1] == 0 and H(t + 2) == 0 and t + RAW not in bad: bad.append(t + RAW)
    empty82.seen = seen
    return sorted(bad)


def check_file(path):
    d = open(path, 'rb').read()
    r = empty82(d)
    if r is None: return None
    return r


def main(args):
    files = []
    for a in args:
        if os.path.isdir(a):
            files += [os.path.join(a, f) for f in sorted(os.listdir(a)) if f.upper().endswith('.SH')]
        else: files.append(a)
    nfail = 0
    for f in files:
        r = check_file(f)
        if r:
            nfail += 1
            print(f'FAIL {os.path.basename(f)}: empty 82 vertex block at file offset ' + ', '.join(hex(x) for x in r))
    print(f'{len(files)} SH checked, {nfail} FAIL')
    return 1 if nfail else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))

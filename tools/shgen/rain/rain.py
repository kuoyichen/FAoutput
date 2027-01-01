#!/usr/bin/env python3
"""Rain streaks (雨絲) for FA without patching FA.EXE.

Why a sky SH: in the cockpit view FA does not draw the player's own aircraft, so rain hung on an aircraft SH is only
seen from outside. The sky objects (STARS.SH / MOON.SH, scene op F8 at the camera) are drawn in every view, but only
when the weather layer has flag 0x10 (stars). So:
  * FOG1*.LAY / CLOUD1*.LAY: the low layer (in fog / under the overcast) gets flag 0x10 -> FA draws STARS + MOON there.
  * STARS.SH: F0 x86 (rain.c). Rain weather = layer flags & 0x50 == 0x10 (a clear night has 0x40 too, so real stars
    stay). In rain weather the sky pass inserts this same shape into FA's depth-sorted object list at the camera
    (0x4D057C), so the rain is drawn after the ground and the objects; then the object pass draws N thin triangles
    (streaks) that stay fixed in the world, fall at 30 ft/s and stretch with the camera's speed.
  * MOON.SH: F0 guard, draws nothing in rain weather (else the normal moon).
Usage: python3 rain.py OUTDIR [version]   (stock files come from Lib_factory/FA_2.LIB)
"""
import os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.abspath(os.path.join(HERE, '..', '..', '..'))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(REPO, 'tools'))
from rotor_stop import build_pe, idata_one, asm, SIG

N = int(os.environ.get("RAIN_N", 240))      # streaks (3 vertices each, <= 300 for the 900-vertex table)
SHIFT = int(os.environ.get('RAIN_SHIFT', 0))     # SH shift: model unit = 1/256 ft << SHIFT
FLAGS = int(os.environ.get('RAIN_FLAGS', '0x0001'), 16)   # 0x01 = flat colour, no normal: unlit, never culled
COLOUR = int(os.environ.get('RAIN_COL', '0x80'), 16)
CDEFS = dict(kv.split('=') for kv in os.environ.get('RAIN_CDEFS', '').split(',') if kv)


def lib_file(name):
    """read one file from the factory FA_2.LIB via falib"""
    import falib
    cache = os.path.join(tempfile.gettempdir(), 'fa2_unpacked')
    p = os.path.join(cache, name)
    if not os.path.exists(p):
        os.makedirs(cache, exist_ok=True)
        subprocess.run([sys.executable, os.path.join(REPO, 'tools', 'falib.py'), 'unpack',
                        os.path.join(REPO, 'Lib_factory', 'FA_2.LIB'), cache], check=True, capture_output=True)
    return open(p, 'rb').read()


def sections(d):
    pe = struct.unpack_from('<I', d, 0x3C)[0]
    ns = struct.unpack_from('<H', d, pe + 6)[0]
    so = pe + 24 + struct.unpack_from('<H', d, pe + 20)[0]
    out = []
    for i in range(ns):
        n, vs, va, rs, ro = struct.unpack_from('<8sIIII', d, so + 40 * i)
        out.append(dict(name=n.rstrip(b'\0').decode(), vs=vs, va=va, rs=rs, ro=ro))
    return out


def compile_rain():
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, 'r.o'); b = os.path.join(td, 'r.bin')
        subprocess.run(['gcc', '-m32', '-O2', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector',
                        '-fno-asynchronous-unwind-tables', '-mno-sse', '-fno-jump-tables', '-fno-builtin', '-c',
                        os.path.join(HERE, 'rain.c'), '-o', o, f'-DN={N}'] + [f'-D{k}={v}' for k, v in CDEFS.items()],
                       check=True)
        rel = subprocess.run(['objdump', '-r', o], capture_output=True, text=True).stdout
        assert 'R_386' not in rel, rel
        sym = subprocess.run(['nm', o], capture_output=True, text=True).stdout
        off = int(next(l.split()[0] for l in sym.splitlines() if l.endswith(' rain')), 16)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
        return off, open(b, 'rb').read()


def st_size():
    return 4 * (13 + 3 * N)


def patch_sky(d, kind):
    """kind 'stars' (rain host) or 'moon' (guard). Returns the new SH bytes."""
    secs = sections(d)
    cs = secs[0]; assert cs['name'] == 'CODE' and cs['va'] == 0x1000
    assert not any(s['name'] == '.idata' for s in secs), 'expects the stock file (no .idata)'
    c = bytearray(d[cs['ro']:cs['ro'] + cs['vs']])
    sig = c.rfind(SIG); assert sig + 9 == len(c)
    head = bytes(c[0x0E:0x18]); assert head[0] == 0x7A, head.hex()      # 7A 00 vertex op (10 bytes)
    at = sig                                                         # new blocks go before the signature
    VA = lambda off: 0x1000 + off
    L = {}
    blob = bytearray()

    def put(name, b):
        L[name] = at + len(blob); blob.extend(b)

    # the original first op, then back to the stock code
    def orig():
        b = bytearray(head)
        b += b'\x48\x00' + struct.pack('<h', 0x18 - (at + len(blob) + len(b) + 4))
        return b
    F0LEN = 2 + 1 + 1 + 5 + 1 + 1 + 6 + 5 + 1
    put('F0', bytes(F0LEN))
    put('ORIG', orig())
    put('NONE', b'\x00\x00')
    relocs = []
    if kind == 'stars':
        cfn, cbin = compile_rain()
        # rain block: 82 load + faces
        V = 3 * N
        rb = bytearray(struct.pack('<HHH', 0x82, V, 0)); L['VB_rel'] = len(rb); rb += bytes(6 * V)
        for i in range(N):
            idx = [3 * i + 1, 3 * i, 3 * i + 2]
            fl = FLAGS | 0x400                  # u16 indices on every face: 12-byte faces, rain.c sets the colour at +3
            for ix in ([idx, idx[::-1]] if os.environ.get('RAIN_BOTH') else [idx]):
                rb += struct.pack('<BHH', 0xFC, fl, COLOUR) + bytes([3])
                rb += b''.join(struct.pack('<H', k) for k in ix) if fl & 0x400 else bytes(ix)
        rb += b'\x00\x00'
        put('RAIN', rb)
        L['VB'] = L['RAIN'] + 6                 # vertex data after the 6-byte 82 header
        put('UPD', bytes(64))
        put('CFN', cbin)
        blob.extend(bytes((-len(blob)) % 4))
        put('ST', bytes(st_size()))
        put('EVAR', bytes(4))
        put('ETBL', bytes(6))
        here = L['UPD'] + 5
        src = f"""
            call here
        here:
            pop ebx
            lea eax, [ebx - {here}]
            push eax
            lea eax, [ebx + {L['ST'] - here}]
            push eax
            lea eax, [ebx + {L['VB'] - here}]
            push eax
            call {VA(L['CFN'] + cfn)}
            add esp, 12
            movsx edx, word ptr [ebx + eax*2 + {L['ETBL'] - here}]
            add edx, ebx
            mov dword ptr [ebx + {L['EVAR'] - here}], edx
            ret
        """
        upd = asm(src, VA(L['UPD'])); assert len(upd) <= 64, len(upd)
        etbl = struct.pack('<hhh', L['ORIG'] - here, L['NONE'] - here, L['RAIN'] - here)
    else:
        put('UPD', bytes(48))
        blob.extend(bytes((-len(blob)) % 4))
        put('EVAR', bytes(4))
        here = L['UPD'] + 5
        src = f"""
            call here
        here:
            pop ebx
            lea edx, [ebx + {L['ORIG'] - here}]
            mov al, byte ptr [0x583940]
            and al, 0x50
            cmp al, 0x10
            jne store
            lea edx, [ebx + {L['NONE'] - here}]
        store:
            mov dword ptr [ebx + {L['EVAR'] - here}], edx
            ret
        """
        upd = asm(src, VA(L['UPD'])); assert len(upd) <= 48, len(upd)
        etbl = None
    blob[L['UPD'] - at:L['UPD'] - at + len(upd)] = upd
    if etbl: blob[L['ETBL'] - at:L['ETBL'] - at + 6] = etbl
    new = bytearray(c[:at]) + blob + SIG
    end = len(new)
    thunk = end + ((-end) % 16)
    new += bytes(thunk - end)
    # F0 block
    f0 = bytearray(b'\xF0\x00\x9C\x60\xE8') + struct.pack('<i', L['UPD'] - (L['F0'] + 9)) + b'\x61\x9D'
    f0 += b'\xFF\x35'; relocs.append(L['F0'] + len(f0)); f0 += struct.pack('<I', VA(L['EVAR']))
    f0 += b'\x68'; relocs.append(L['F0'] + len(f0)); f0 += struct.pack('<I', VA(thunk))
    f0 += b'\xC3'; assert len(f0) == F0LEN
    new[L['F0']:L['F0'] + F0LEN] = f0
    # entry: jump to the F0 block
    new[0x0E:0x18] = b'\x48\x00' + struct.pack('<h', L['F0'] - (0x0E + 4)) + b'\x1E' * 6
    if kind == 'stars':
        struct.pack_into('<H', new, 6, SHIFT)                 # stock stars are shift 0 too
    idfn, iat_off = idata_one()
    code_len = thunk + 6
    al = lambda x, a: (x + a - 1) // a * a
    idata_va = al(0x1000 + code_len, 0x1000)
    new += b'\xff\x25' + struct.pack('<I', idata_va + iat_off)
    relocs.append(thunk + 2)
    dosx = next(s for s in secs if s['name'] == '$$DOSX')
    out = bytearray(build_pe(d[:0x200], bytes(new), idfn, [VA(r) for r in relocs], d[dosx['ro']:dosx['ro'] + dosx['vs']]))
    pe = struct.unpack_from('<I', out, 0x3C)[0]
    struct.pack_into('<I', out, pe + 24 + 4, len(new))       # SizeOfCode = CODE virtual size, like stock
    assert len(out) < 65536
    return bytes(out), L


def patch_lay(d):
    """low weather layer (record 0, from 0 ft) gets flag 0x10 so FA draws the sky objects there"""
    secs = sections(d); cs = secs[0]
    code = bytearray(d)
    rec_va = struct.unpack_from('<I', d, cs['ro'] + 0x74)[0]
    o = cs['ro'] + rec_va - cs['va']
    assert code[o] in (0xA6, 0x26), hex(code[o])
    code[o] |= 0x10
    return bytes(code)


def main():
    out = sys.argv[1]; ver = sys.argv[2] if len(sys.argv) > 2 else None
    os.makedirs(out, exist_ok=True)
    files = {}
    files['STARS.SH'], L = patch_sky(lib_file('STARS.SH'), 'stars')
    files['MOON.SH'], _ = patch_sky(lib_file('MOON.SH'), 'moon')
    for w in ('FOG1', 'CLOUD1'):
        for t in ('', 'B', 'E', 'F', 'T', 'V'):
            files[f'{w}{t}.LAY'] = patch_lay(lib_file(f'{w}{t}.LAY'))
    for n, b in files.items():
        open(os.path.join(out, n), 'wb').write(b)
    print('wrote', len(files), 'files to', out, ' STARS.SH', len(files['STARS.SH']), 'B; layout',
          {k: hex(v) for k, v in L.items() if not k.endswith('_rel')})


if __name__ == '__main__':
    main()

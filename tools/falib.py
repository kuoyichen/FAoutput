#!/usr/bin/env python3
"""falib.py - unpack, check and build Fighters Anthology .LIB files.

Needs only Python 3.8+ (no extra packages). See skill/FA_LIB_build.MD.

  python tools/falib.py list    JKPFA6_D.LIB
  python tools/falib.py unpack  JKPFA6_D.LIB out_folder [--by-ext]
  python tools/falib.py verify  build_or_game_folder_or_LIBs [--set LIB/JKPFA6.txt --src .]
  python tools/falib.py check   LIB/JKPFA6.txt --src . [--src EXTRA] [--game GAME_FOLDER]
  python tools/falib.py import  JKPFA6/JKPFA6C --set LIB/JKPFA6.txt --to . [--src EXTRA] [--dry-run]
  python tools/falib.py bump    LIB/JKP600.txt        (next build number: JKP601.txt, LIBs JKP601_*)
  python tools/falib.py build   LIB/JKPFA6.txt --src . [--src EXTRA] --out JKPFA6 [--toolkit] [--only D] [--store]

build always ends with verify; ship a LIB only after "RESULT: PASSED".

A .LIB ("EALIB") is: "EALIB", uint16 count, count+1 entries of 18 bytes
(13-byte zero-padded name, 1-byte flag, uint32 offset; the last entry has an
empty name and offset = file size), then the entry data. Flag 0 = stored,
flag 4 = uint32 unpacked size + PKWare DCL "implode" stream (binary literals,
4K dictionary), the same library FA.EXE links in.
"""
import argparse
import concurrent.futures
import fnmatch
import hashlib
import io
import os
import re
import struct
import sys
import time
import urllib.request
import zipfile

# ---------------------------------------------------------------- PKWare DCL
# Huffman tables and decoder logic follow Mark Adler's blast.c (zlib contrib).
_LITLEN = bytes([
    11, 124, 8, 7, 28, 7, 188, 13, 76, 4, 10, 8, 12, 10, 12, 10, 8, 23, 8,
    9, 7, 6, 7, 8, 7, 6, 55, 8, 23, 24, 12, 11, 7, 9, 11, 12, 6, 7, 22, 5,
    7, 24, 6, 11, 9, 6, 7, 22, 7, 11, 38, 7, 9, 8, 25, 11, 8, 11, 9, 12,
    8, 12, 5, 38, 5, 38, 5, 11, 7, 5, 6, 21, 6, 10, 53, 8, 7, 24, 10, 27,
    44, 253, 253, 253, 252, 252, 252, 13, 12, 45, 12, 45, 12, 61, 12, 45,
    44, 173])
_LENLEN = bytes([2, 35, 36, 53, 38, 23])
_DISTLEN = bytes([2, 20, 53, 230, 247, 151, 248])
_BASE = (3, 2, 4, 5, 6, 7, 8, 9, 10, 12, 16, 24, 40, 72, 136, 264)
_EXTRA = (0, 0, 0, 0, 0, 0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 8)


def _code_lengths(rep):
    out = []
    for b in rep:
        out += [b & 15] * ((b >> 4) + 1)
    return out


def _canonical(lengths):
    order = sorted((n, s) for s, n in enumerate(lengths) if n)
    enc, dec = {}, {}
    code, prev = 0, order[0][0]
    for n, s in order:
        code <<= n - prev
        prev = n
        enc[s] = (code, n)
        dec[(n, code)] = s
        code += 1
    return enc, dec


_LIT_ENC, _LIT_DEC = _canonical(_code_lengths(_LITLEN))
_LEN_ENC, _LEN_DEC = _canonical(_code_lengths(_LENLEN))
_DIST_ENC, _DIST_DEC = _canonical(_code_lengths(_DISTLEN))
_LEN_SYM = {}
for _s in range(16):
    for _e in range(1 << _EXTRA[_s]):
        _LEN_SYM[_BASE[_s] + _e] = (_s, _e)


class FALibError(Exception):
    pass


def explode(src, expected_size=None, report_used=False, strict=False):
    """Decompress one PKWare DCL stream (with report_used: also return bytes read)."""
    pos, bitbuf, bitcnt, n = 0, 0, 0, len(src)

    def bits(k):
        nonlocal pos, bitbuf, bitcnt
        while bitcnt < k:
            if pos >= n:
                raise FALibError('compressed data ended early')
            bitbuf |= src[pos] << bitcnt
            pos += 1
            bitcnt += 8
        v = bitbuf & ((1 << k) - 1)
        bitbuf >>= k
        bitcnt -= k
        return v

    def decode(table):
        code = 0
        for length in range(1, 14):
            code = (code << 1) | (bits(1) ^ 1)   # codes are stored inverted
            s = table.get((length, code))
            if s is not None:
                return s
        raise FALibError('bad Huffman code')

    lit, dic = bits(8), bits(8)
    if lit > 1 or not 4 <= dic <= 6:
        raise FALibError('not a PKWare DCL stream')
    out = bytearray()
    zero_pad = 0
    while True:
        if bits(1):
            sym = decode(_LEN_DEC)
            length = _BASE[sym] + bits(_EXTRA[sym])
            if length == 519:            # end of stream
                break
            sh = 2 if length == 2 else dic
            dist = (decode(_DIST_DEC) << sh) + bits(sh) + 1
            if strict and (dist < 2 or dist > (64 << dic) - 1 or length > 516):
                raise FALibError(f'uses distance {dist} / length {length}: never produced by the real PKWare '
                                 'encoder (distance 2-4095, length up to 516), the game may not read it')
            if dist > len(out):
                # The PKWare window starts zero-filled and EA's / the ToolKit's
                # encoder does refer back into it (seen in SCDN_B.SH, AIR109.11K).
                pad = dist - len(out)
                out[0:0] = bytes(pad)
                zero_pad += pad
            start = len(out) - dist
            if dist >= length:
                out += out[start:start + length]
            else:
                for i in range(length):
                    out.append(out[start + i])
        else:
            out.append(decode(_LIT_DEC) if lit else bits(8))
    if zero_pad:
        del out[:zero_pad]
    if expected_size is not None and len(out) != expected_size:
        raise FALibError(f'unpacked size {len(out)}, header says {expected_size}')
    if report_used:
        return bytes(out), pos
    return bytes(out)


_LEN_BITS = {l: _LEN_ENC[s][1] + _EXTRA[s] for l, (s, e) in _LEN_SYM.items()}
_DIST_BITS = [_DIST_ENC[i][1] for i in range(64)]


def _match_bits(length, dist, dict_bits):
    sh = 2 if length == 2 else dict_bits
    return 1 + _LEN_BITS[length] + _DIST_BITS[(dist - 1) >> sh] + sh


def implode(data, dict_bits=6, max_chain=48, lazy=True):
    """Compress with PKWare DCL (binary literals, 4K dictionary by default)."""
    out = bytearray()
    buf = cnt = 0

    def put(value, k):
        nonlocal buf, cnt
        buf |= value << cnt
        cnt += k
        while cnt >= 8:
            out.append(buf & 0xFF)
            buf >>= 8
            cnt -= 8

    def put_code(code_len):
        code, k = code_len
        v = 0
        for i in range(k):  # most significant bit first, each bit inverted
            v |= (((code >> (k - 1 - i)) & 1) ^ 1) << i
        put(v, k)

    put(0, 8)
    put(dict_bits, 8)
    # Stay inside what the real PKWare encoder produces, which FA.EXE's decoder relies on:
    # distance 2..4095 (never 1, never 4096, although the format can express both) and
    # length at most 516. Every ToolKit/EA stream on Kuoyi's PC stays inside these; falib
    # streams outside them crashed the quick-mission editor when it loaded objects (2026-11-26).
    window = (64 << dict_bits) - 1
    max_len = 516
    n = len(data)
    head, prev = {}, [0] * n
    ins = 0                      # next position to add to the hash chains

    def insert_to(end):
        nonlocal ins
        while ins < end:
            if ins + 3 <= n:
                key = data[ins:ins + 3]
                prev[ins] = head.get(key, -1)
                head[key] = ins
            ins += 1

    def find(i):
        """Longest match at i (positions before i are in the chains): (length, dist) or None."""
        best_len = best_dist = 0
        if i + 3 <= n:
            cand, chain, limit = head.get(data[i:i + 3], -1), 0, min(max_len, n - i)
            while cand >= 0 and i - cand <= window and chain < max_chain:
                if i - cand >= 2 and best_len < limit and data[cand + best_len] == data[i + best_len]:
                    k = 3
                    while k < limit and data[cand + k] == data[i + k]:
                        k += 1
                    if k > best_len:
                        best_len, best_dist = k, i - cand
                        if k == limit:
                            break
                cand = prev[cand]
                chain += 1
        if best_len < 3 and i + 2 <= n:
            j = data.rfind(data[i:i + 2], max(0, i - 256), i)   # occurrences ending before i: distance >= 2
            if 0 <= j <= i - 2:
                return 2, i - j
        return (best_len, best_dist) if best_len >= 3 else None

    def literal(i):
        put(0, 1)
        put(data[i], 8)

    i = 0
    while i < n:
        insert_to(i)
        m = find(i)
        # lazy matching: if the match starting one byte later is cheaper per byte,
        # send this byte as a literal and take that one instead (like PKWare's own encoder)
        while lazy and m and m[0] < 64 and i + 1 < n:
            insert_to(i + 1)
            m2 = find(i + 1)
            if m2 and m2[0] > m[0] and (9 + _match_bits(*m2, dict_bits)) * m[0] < _match_bits(*m, dict_bits) * (1 + m2[0]):
                literal(i)
                i += 1
                m = m2
            else:
                break
        if m:
            length, dist = m
            sym, ext = _LEN_SYM[length]
            put(1, 1)
            put_code(_LEN_ENC[sym])
            put(ext, _EXTRA[sym])
            d = dist - 1
            sh = 2 if length == 2 else dict_bits
            put_code(_DIST_ENC[d >> sh])
            put(d & ((1 << sh) - 1), sh)
            i += length
        else:
            literal(i)
            i += 1
    sym, ext = _LEN_SYM[519]
    put(1, 1)
    put_code(_LEN_ENC[sym])
    put(ext, _EXTRA[sym])
    if cnt:
        out.append(buf & 0xFF)
    return bytes(out)


# ---------------------------------------------------------------- EALIB
FLAG_STORED, FLAG_PKWARE = 0, 4
FACTORY_LIBS = ('FA_1.LIB', 'FA_2.LIB', 'FA_4B.LIB', 'FA_4D.LIB')
INFO_NAME = '$FALIB.INF'          # checksum list that falib puts in every LIB it builds
TOOL_ENTRIES = (INFO_NAME, '$TOOLKIT.INF')


def make_info(lib, files):
    """files: [(name, data)] -> text of $FALIB.INF (no dates, so builds stay identical)."""
    lines = ['falib checksum list. The game ignores this entry.',
             f'lib {lib}', f'files {len(files)}', 'name size sha1']
    lines += [f'{n} {len(d)} {hashlib.sha1(d).hexdigest()}' for n, d in files]
    return ('\r\n'.join(lines) + '\r\n').encode('ascii')


def parse_info(data):
    """-> {NAME: (size, sha1)} or raise."""
    out = {}
    for line in data.decode('ascii').splitlines()[4:]:
        n, size, digest = line.split()
        out[n] = (int(size), digest)
    return out


def read_lib(path):
    """Return (blob, [(name, flag, start, end), ...])."""
    with open(path, 'rb') as f:
        blob = f.read()
    if blob[:5] != b'EALIB':
        raise FALibError(f'{path}: not an EALIB file')
    count = struct.unpack_from('<H', blob, 5)[0]
    raw = []
    for i in range(count + 1):
        o = 7 + i * 18
        raw.append((blob[o:o + 13].split(b'\0')[0].decode('latin1'),
                    blob[o + 13], struct.unpack_from('<I', blob, o + 14)[0]))
    return blob, [(raw[i][0], raw[i][1], raw[i][2], raw[i + 1][2]) for i in range(count)]


def entry_data(blob, flag, start, end):
    chunk = blob[start:end]
    if flag == FLAG_STORED:
        return chunk
    if flag == FLAG_PKWARE:
        return explode(chunk[4:], struct.unpack_from('<I', chunk, 0)[0])
    raise FALibError(f'unknown compression flag {flag}')


def check_structure(blob):
    """Check the LIB header and index without unpacking. Returns a list of problems."""
    p = []
    if len(blob) < 25 or blob[:5] != b'EALIB':
        return ['not an EALIB file (must start with "EALIB")']
    count = struct.unpack_from('<H', blob, 5)[0]
    head_end = 7 + (count + 1) * 18
    if head_end > len(blob):
        return [f'index of {count} entries is longer than the file']
    seen = set()
    prev = head_end
    for i in range(count + 1):
        o = 7 + i * 18
        rawname = blob[o:o + 13]
        name = rawname.split(b'\0')[0].decode('latin1')
        flag = blob[o + 13]
        off = struct.unpack_from('<I', blob, o + 14)[0]
        last = i == count
        label = 'end entry' if last else f'entry {i + 1} "{name}"'
        if last:
            if name:
                p.append(f'end entry has a name "{name}" (count field is wrong?)')
            if off > len(blob):
                p.append(f'end entry offset {off} is past the file size {len(blob)}')
            elif off < len(blob) and any(blob[off:]):
                p.append(f'{len(blob) - off} bytes after the end entry offset {off} are not zero padding')
        else:
            if b'\0' not in rawname:
                p.append(f'{label}: name not zero-terminated')
            if not name:
                p.append(f'{label}: empty name')
            elif not valid_name(name):
                p.append(f'{label}: not an upper-case 8.3 name')
            if name.upper() in seen:
                p.append(f'{label}: name appears twice in this LIB')
            seen.add(name.upper())
            if flag not in (FLAG_STORED, FLAG_PKWARE):
                p.append(f'{label}: unknown flag {flag}')
        if i == 0 and off != head_end:
            p.append(f'{label}: data starts at {off}, expected {head_end} (right after the index)')
        if off < prev:
            p.append(f'{label}: offset {off} goes backwards (previous {prev})')
        if off > len(blob):
            p.append(f'{label}: offset {off} is past the end of the file')
        prev = max(prev, off)
    return p


def check_entry(args):
    """(name, flag, chunk) -> (name, sha1 of unpacked data or None, problem or None)."""
    name, flag, chunk = args
    try:
        if flag == FLAG_STORED:
            data = chunk
        else:
            if len(chunk) < 6:
                return name, None, 'compressed entry shorter than 6 bytes'
            size = struct.unpack_from('<I', chunk, 0)[0]
            data, used = explode(chunk[4:], size, report_used=True, strict=True)
            if len(chunk) - 4 - used > 1:
                return name, None, f'{len(chunk) - 4 - used} unused bytes after the compressed data'
        if name.upper() == INFO_NAME:
            return name, (len(data), hashlib.sha1(data).hexdigest(), data), None
        return name, (len(data), hashlib.sha1(data).hexdigest()), None
    except FALibError as ex:
        return name, None, str(ex)


def write_lib(path, items):
    """items: [(name, flag, payload)] -> writes the .LIB, returns its size."""
    if len(items) > 0xFFFF:
        raise FALibError('more than 65535 entries')
    off = 7 + (len(items) + 1) * 18
    head = bytearray(b'EALIB' + struct.pack('<H', len(items)))
    for name, flag, payload in items:
        head += name.encode('latin1').ljust(13, b'\0') + bytes([flag]) + struct.pack('<I', off)
        off += len(payload)
    head += bytes(14) + struct.pack('<I', off)
    tmp = path + '.tmp'
    with open(tmp, 'wb') as f:
        f.write(head)
        for _, _, payload in items:
            f.write(payload)
        f.write(bytes(TAIL_PAD))
    os.replace(tmp, path)
    return off + TAIL_PAD


# FA.EXE memory-maps each LIB and feeds the PKWare decoder through a callback that always
# copies a full 0x800-byte chunk (FA.EXE 0x47a010), even past the end of the entry. For an
# entry near the end of the LIB that read can run off the end of the mapping and crash the
# game, e.g. when the mission builder loads objects. Zero bytes after the data keep every
# read inside the file. (Found 2026-11-26 by disassembling FA.EXE; matches every crash test.)
GAME_READ_CHUNK = 0x800
TAIL_PAD = 4096


def overrun_entries(blob, ents):
    """Compressed entries whose 0x800-byte reads would run past the mapped file."""
    page_end = (len(blob) + 4095) // 4096 * 4096
    out = []
    for name, flag, s, e in ents:
        if flag == FLAG_PKWARE:
            n = (e - s - 4 + GAME_READ_CHUNK - 1) // GAME_READ_CHUNK
            reach = s + 4 + n * GAME_READ_CHUNK
            if reach > page_end:
                out.append((name, reach - page_end))
    return out


def toolkit_order(name):
    """Sort key the FA ToolKit uses for a LIB index: symbols < digits < letters, case-insensitive
    (every ToolKit LIB on Kuoyi's PC is in exactly this order, after $TOOLKIT.INF)."""
    return [(0 if not c.isalnum() else 1 if c.isdigit() else 2, c.lower()) for c in name]


def valid_name(name):
    base, dot, ext = name.partition('.')
    return 1 <= len(base) <= 8 and len(ext) <= 3 and '.' not in ext and name == name.upper()


# ---------------------------------------------------------------- set file
class SetFile:
    """LIB/<set>.txt: [rules] (LIB name + patterns, first match wins) and [files]."""

    def __init__(self, path):
        self.path = path
        self.rules, self.files, self.desc, self.desc_of = [], [], {}, {}
        section = None
        seen = set()
        with open(path, encoding='utf-8') as f:
            for lineno, line in enumerate(f, 1):
                text = line.split('#', 1)[0].strip()
                if not text:
                    continue
                where = f'{path}:{lineno}'
                if text.startswith('[') and text.endswith(']'):
                    section = text[1:-1].strip().lower()
                    continue
                if section == 'rules':
                    parts = text.split()
                    lib = parts[0].upper()
                    if not lib.endswith('.LIB') or len(parts) < 2:
                        raise FALibError(f'{where}: rule must be "NAME.LIB pattern [pattern ...]"')
                    if not valid_name(lib):
                        raise FALibError(f'{where}: {lib} is not a DOS 8.3 name (at most 8 characters before .LIB); '
                                         'FA.EXE keeps LIB names in 14-byte slots')
                    self.rules.append((lib, [p.upper() for p in parts[1:]]))
                    self.desc.setdefault(lib, line.split('#', 1)[1].strip() if '#' in line else '')
                elif section == 'files':
                    # NAME [description shown in the FA ToolKit; default = the name]
                    parts = text.split(None, 1)
                    name = parts[0].upper()
                    desc = parts[1].strip() if len(parts) > 1 else name
                    if not valid_name(name):
                        raise FALibError(f'{where}: "{parts[0]}" is not an 8.3 file name')
                    if '"' in desc:
                        raise FALibError(f'{where}: a description cannot contain "')
                    self.desc_of[name] = desc
                    if name in TOOL_ENTRIES:
                        raise FALibError(f'{where}: {name} is reserved for the tool')
                    if name in seen:
                        raise FALibError(f'{where}: {name} is listed twice')
                    seen.add(name)
                    self.files.append(name)
                else:
                    raise FALibError(f'{where}: line outside [rules] / [files]')

    def lib_for(self, name):
        for lib, pats in self.rules:
            if any(fnmatch.fnmatchcase(name, p) for p in pats):
                return lib
        return None

    def plan(self):
        """{lib: [names]} in rule order; raises if a file matches no rule."""
        out = {lib: [] for lib, _ in self.rules}
        bad = [n for n in self.files if self.lib_for(n) is None]
        if bad:
            raise FALibError('no [rules] line matches: ' + ', '.join(bad[:20]))
        for n in self.files:
            out[self.lib_for(n)].append(n)
        return {k: sorted(v, key=toolkit_order) for k, v in out.items() if v}


# ---------------------------------------------------------------- sources
class Sources:
    """Each file NAME.EXT is looked up as <root>/<EXT>/NAME.EXT in every --src root.

    A root is a folder, a .zip of the repo, or github:owner/repo[@branch].
    If two roots hold different bytes for the same file, that is an error:
    there is never a guess about which copy is newest.
    """

    def __init__(self, roots):
        self.index = {}      # NAME -> [(root label, reader)]
        for root in roots:
            self._add(root)

    def _add(self, root):
        if root.startswith('github:'):
            root = _download_github(root[7:])
        if os.path.isfile(root) and root.lower().endswith('.zip'):
            z = zipfile.ZipFile(root)
            for info in z.infolist():
                parts = info.filename.split('/')
                if info.is_dir() or len(parts) < 3:
                    continue
                folder, name = parts[-2].upper(), parts[-1].upper()
                if len(parts) == 3 and name.endswith('.' + folder):
                    self.index.setdefault(name, []).append(
                        (f'{os.path.basename(root)}:{folder}/{parts[-1]}',
                         (lambda z=z, fn=info.filename: z.read(fn))))
            return
        if not os.path.isdir(root):
            raise FALibError(f'--src {root}: no such folder or zip')
        for folder in os.listdir(root):
            fp = os.path.join(root, folder)
            if not os.path.isdir(fp):
                continue
            for fn in os.listdir(fp):
                name = fn.upper()
                if name.endswith('.' + folder.upper()) and os.path.isfile(os.path.join(fp, fn)):
                    p = os.path.join(fp, fn)
                    self.index.setdefault(name, []).append((p, (lambda p=p: _read(p))))

    def get(self, name):
        """Return (bytes, label) or raise with a clear reason."""
        hits = self.index.get(name)
        if not hits:
            ext = name.rsplit('.', 1)[-1]
            raise FALibError(f'{name}: not found (expected in a {ext}/ folder of a --src root)')
        datas = [(r(), label) for label, r in hits]
        first = datas[0][0]
        for d, label in datas[1:]:
            if d != first:
                raise FALibError(f'{name}: different copies in {datas[0][1]} and {label}; '
                                 'keep only the newest one')
        return first, datas[0][1]


def _read(p):
    with open(p, 'rb') as f:
        return f.read()


def _download_github(spec):
    repo, _, branch = spec.partition('@')
    branch = branch or 'main'
    cache = os.path.join(_cache_dir(), 'github')
    os.makedirs(cache, exist_ok=True)
    dest = os.path.join(cache, repo.replace('/', '_') + '_' + branch.replace('/', '_') + '.zip')
    url = f'https://codeload.github.com/{repo}/zip/refs/heads/{branch}'
    print(f'downloading {url} ...', flush=True)
    req = urllib.request.Request(url, headers={'User-Agent': 'falib'})
    with urllib.request.urlopen(req) as r, open(dest + '.tmp', 'wb') as f:
        f.write(r.read())
    os.replace(dest + '.tmp', dest)
    return dest


def _cache_dir():
    base = os.environ.get('LOCALAPPDATA') or os.path.join(os.path.expanduser('~'), '.cache')
    return os.path.join(base, 'falib')


# ---------------------------------------------------------------- compression cache
ENCODER_VERSION = 'v4' # change when implode() output changes, so old cache entries are not reused
STORE_RATIO = 0.90       # a file that compresses to 90% or more of its size is stored, as EA did


def _cache_path(digest, lazy=True):
    return os.path.join(_cache_dir(), 'pk-' + (ENCODER_VERSION if lazy else ENCODER_VERSION + 'greedy'),
                        digest[:2], digest + '.pk')


def _compress_job(args):
    digest, data, lazy = args
    payload = struct.pack('<I', len(data)) + implode(data, lazy=lazy)
    if explode(payload[4:], len(data), strict=True) != data:      # never ship a bad entry
        raise FALibError('self-check failed')
    p = _cache_path(digest, lazy)
    os.makedirs(os.path.dirname(p), exist_ok=True)
    with open(p + '.tmp', 'wb') as f:
        f.write(payload)
    os.replace(p + '.tmp', p)
    return digest


def pack_all(datas, store=False, jobs=None, store_ratio=STORE_RATIO, lazy=True):
    """datas: {name: bytes} -> {name: (flag, payload)} using the cache.

    Files whose compressed form is store_ratio or more of their size are stored (flag 0):
    the LIB grows by at most 10% of those files and the game skips unpacking them.
    """
    if store:
        return {n: (FLAG_STORED, d) for n, d in datas.items()}
    digests = {n: hashlib.sha1(d).hexdigest() for n, d in datas.items()}
    todo = {}
    for n, dg in digests.items():
        if not os.path.exists(_cache_path(dg, lazy)):
            todo[dg] = datas[n]
    if todo:
        print(f'  compressing {len(todo)} new or changed files ...', flush=True)
        jobs_in = [(dg, d, lazy) for dg, d in sorted(todo.items(), key=lambda kv: -len(kv[1]))]
        if len(todo) == 1 or jobs == 1:
            for item in jobs_in:
                _compress_job(item)
        else:
            with concurrent.futures.ProcessPoolExecutor(max_workers=jobs) as ex:
                for _ in ex.map(_compress_job, jobs_in, chunksize=1):
                    pass
    out = {}
    for n, dg in digests.items():
        payload = _read(_cache_path(dg, lazy))
        if len(payload) >= store_ratio * len(datas[n]):
            out[n] = (FLAG_STORED, datas[n])
        else:
            out[n] = (FLAG_PKWARE, payload)
    return out


# ---------------------------------------------------------------- commands
def cmd_list(a):
    blob, ents = read_lib(a.lib)
    for name, flag, s, e in ents:
        size = struct.unpack_from('<I', blob, s)[0] if flag == FLAG_PKWARE else e - s
        print(f'{name:13} flag={flag} packed={e - s:9} size={size:9}')
    print(f'{len(ents)} entries, {len(blob)} bytes')


def cmd_unpack(a):
    blob, ents = read_lib(a.lib)
    for name, flag, s, e in ents:
        sub = name.rsplit('.', 1)[-1] if a.by_ext else ''
        d = os.path.join(a.out, sub)
        os.makedirs(d, exist_ok=True)
        with open(os.path.join(d, name), 'wb') as f:
            f.write(entry_data(blob, flag, s, e))
    print(f'unpacked {len(ents)} files to {a.out}')


def verify_libs(paths, expected=None, against=None, jobs=None):
    """Full check of built LIBs. Prints a report, returns the number of problems.

    1. structure: header, index, offsets, names, flags (check_structure)
    2. every entry unpacks, its size matches, no stray bytes (check_entry)
    3. expected = {LIBNAME: {NAME: sha1}}: the LIB holds exactly these files,
       each byte-identical to its source
    4. against = folder: each entry equals the file there (flat or <EXT>/)
    5. no file name is in two of the checked LIBs
    """
    total = 0
    owner = {}
    jobs_list, where = [], {}
    for path in paths:
        lib = os.path.basename(path).upper()
        with open(path, 'rb') as f:
            blob = f.read()
        probs = check_structure(blob)
        if probs:
            for x in probs:
                print(f'FAIL  {lib}: {x}')
            total += len(probs)
            continue
        _, ents = read_lib(path)
        where[lib] = ents
        for n, over in overrun_entries(blob, ents):
            if lib in FACTORY_LIBS:
                print(f'NOTE  {lib}: {n} is read {over} bytes past the end of the file by FA.EXE (factory LIB, left as is)')
            else:
                print(f'FAIL  {lib}: FA.EXE reads {n} {over} bytes past the end of the LIB and can crash '
                      f'when it loads it; rebuild with falib (it pads the end)')
                total += 1
        for name, flag, s, e in ents:
            jobs_list.append((lib, name, flag, blob[s:e]))
            # factory LIBs are meant to be overridden, so only mod LIBs count here
            if name.upper() not in TOOL_ENTRIES and lib not in FACTORY_LIBS:
                owner.setdefault(name.upper(), []).append(lib)
    # unpack every entry, on all cores
    results = {}   # (lib, NAME) -> (size, sha1)
    infos = {}     # lib -> parsed $FALIB.INF
    if jobs_list:
        if jobs == 1 or len(jobs_list) < 50:
            out = map(check_entry, [j[1:] for j in jobs_list])
        else:
            ex = concurrent.futures.ProcessPoolExecutor(max_workers=jobs)
            order = sorted(range(len(jobs_list)), key=lambda i: -len(jobs_list[i][3]))
            done = dict(zip(order, ex.map(check_entry, [jobs_list[i][1:] for i in order], chunksize=4)))
            ex.shutdown()
            out = [done[i] for i in range(len(jobs_list))]
        for (lib, *_), (name, res, prob) in zip(jobs_list, out):
            if prob:
                print(f'FAIL  {lib}: {name} does not unpack: {prob}')
                total += 1
                continue
            if name.upper() == INFO_NAME:
                try:
                    infos[lib] = parse_info(res[2])
                except Exception:
                    print(f'FAIL  {lib}: {INFO_NAME} is damaged')
                    total += 1
                res = res[:2]
            results[(lib, name.upper())] = res
    no_info = []
    for lib, ents in where.items():
        names = {e[0].upper() for e in ents} - set(TOOL_ENTRIES)
        # the checksum list written at build time: catches any damage, even without sources
        info = infos.get(lib)
        if info is None:
            no_info.append(lib)
        else:
            for n in sorted(set(info) - names):
                print(f'FAIL  {lib}: {n} is in the checksum list but not in the LIB')
                total += 1
            for n in sorted(names - set(info)):
                print(f'FAIL  {lib}: {n} is in the LIB but not in the checksum list')
                total += 1
            for n in sorted(names & set(info)):
                if (lib, n) in results and results[(lib, n)] != info[n]:
                    print(f'FAIL  {lib}: {n} is damaged (size/checksum differ from build time)')
                    total += 1
        if expected is not None:
            want = expected.get(lib)
            if want is None:
                print(f'FAIL  {lib}: this LIB is not in the set file')
                total += 1
            else:
                for n in sorted(set(want) - names):
                    print(f'FAIL  {lib}: {n} is missing')
                    total += 1
                for n in sorted(names - set(want)):
                    print(f'FAIL  {lib}: {n} should not be in this LIB')
                    total += 1
                for n in sorted(names & set(want)):
                    if (lib, n) in results and results[(lib, n)][1] != want[n]:
                        print(f'FAIL  {lib}: {n} differs from its source file')
                        total += 1
        if against:
            for n in sorted(names):
                p = os.path.join(against, n)
                if not os.path.exists(p):
                    p = os.path.join(against, n.rsplit('.', 1)[-1], n)
                if not os.path.exists(p):
                    print(f'FAIL  {lib}: {n} is not in {against}')
                    total += 1
                elif (lib, n) in results and hashlib.sha1(_read(p)).hexdigest() != results[(lib, n)][1]:
                    print(f'FAIL  {lib}: {n} differs from {p}')
                    total += 1
    for n, libs in sorted(owner.items()):
        if len(libs) > 1:
            print(f'FAIL  {n} is in more than one LIB: {", ".join(libs)}')
            total += 1
    n_ent = sum(len(e) for e in where.values())
    if no_info:
        print(f'NOTE  no checksum list (not built by falib), contents not provable without sources: '
              + ', '.join(no_info))
    if total:
        print(f'RESULT: FAILED, {total} problems in {len(paths)} LIBs ({n_ent} entries)')
    else:
        done = ['structure OK', 'every entry unpacks']
        if infos:
            done.append('checksums OK')
        if expected is not None or against:
            done.append('contents match the sources')
        print(f'RESULT: PASSED, {len(paths)} LIBs, {n_ent} entries: ' + ', '.join(done))
    return total


def _expand(paths):
    out = []
    for p in paths:
        if os.path.isdir(p):
            out += sorted(os.path.join(p, f) for f in os.listdir(p) if f.upper().endswith('.LIB'))
        else:
            out.append(p)
    return out


def cmd_verify(a):
    expected = None
    if a.set:
        s, plan, datas, labels, errors = _load(a)
        if errors:
            for e in errors:
                print('ERROR', e)
            return 1
        expected = {lib: {n: hashlib.sha1(datas[n]).hexdigest() for n in names} for lib, names in plan.items()}
    return 1 if verify_libs(_expand(a.lib), expected, a.against, a.jobs) else 0


def _load(a):
    s = SetFile(a.set)
    plan = s.plan()
    src = Sources(a.src)
    datas, labels, errors = {}, {}, []
    for lib, names in plan.items():
        for n in names:
            try:
                datas[n], labels[n] = src.get(n)
            except FALibError as ex:
                errors.append(str(ex))
    errors += game_limit_problems(plan)
    errors += nt_primary_problems(datas)
    errors += sh_empty82_problems(datas)
    errors += short_name_problems(datas)
    return s, plan, datas, labels, errors


def nt_primary_problems(datas):
    """Kuoyi rule 2026-12-09 (ESSE.NT lesson): every .NT with weapons needs at least one PRIMARY weapon
    hardpoint (flag bit 0x2 clear), else the AI never fires. Same rule as tools/nt_check.py."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import nt_check
    except ImportError:
        return []
    out = []
    for n, d in datas.items():
        if n.upper().endswith('.NT'):
            pr = nt_check.problem(n.upper(), d)
            if pr and n.upper() not in nt_check.LEGACY:
                out.append(pr)
    return out



def sh_empty82_problems(datas):
    """Kuoyi rule 2026-12-16 (FLETCH/TAKAO crash): no .SH may hold an 82 vertex block with count 0
    (FA loops 65,536 times and runs off the shape). Same check as tools/sh_empty82_check.py."""
    try:
        sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
        import sh_empty82_check
    except ImportError:
        return []
    out = []
    for n, d in datas.items():
        if n.upper().endswith('.SH'):
            r = sh_empty82_check.empty82(d)
            if r: out.append(f'{n}: empty 82 vertex block at ' + ', '.join(hex(x) for x in r) + ' (crashes FA)')
    return out

SHORT_NAME_MAX = 14       # FA.EXE 0x48E190: radio call strcpy's the short name (+ plural "s") into 16 bytes


def short_name_problems(datas):
    """Kuoyi rule 2027-01-01 (YAMATO1 crash, dump FA.EXE.16452): a .PT/.NT short name (first ot_names string)
    longer than 14 characters overflows a 16-byte stack buffer when a radio call names the type ("bandit ...
    He's at your", plural adds "s") and overwrites the return address."""
    out = []
    for n, d in datas.items():
        if n.upper().endswith(('.PT', '.NT')):
            m = re.search(rb'^:ot_names\s*\r?\n\s*string\s+"([^"]*)"', d, re.M)
            if m and len(m.group(1)) > SHORT_NAME_MAX:
                out.append(f'{n}: short name "{m.group(1).decode("latin1")}" has {len(m.group(1))} characters, '
                           f'at most {SHORT_NAME_MAX} (longer crashes FA.EXE on a radio call)')
    return out

# Limits of FA.EXE that a LIB set must respect (measured on Kuoyi's PC, 2026-11-26)
MAX_LIBS_STOCK = 20       # LIB files the original FA.EXE opens (FA_BIG: 256); 4 are factory
FILE_INDEX_STOCK = 9950   # entries in all LIBs together, original FA.EXE (FA_BIG: 100,000)
FACTORY_ENTRIES = 7505    # FA_1 + FA_2 + FA_4B + FA_4D


def game_limit_problems(plan):
    """Errors for limits the game crashes on; warnings are printed."""
    errs = []
    n_libs = len(plan) + 4
    if n_libs + 1 > MAX_LIBS_STOCK:
        print(f'WARNING {len(plan)} LIBs + 4 factory + _HUD.LIB = {n_libs + 1}: the original FA.EXE opens only '
              f'{MAX_LIBS_STOCK} LIB files (FA_BIG: 256)')
    total = FACTORY_ENTRIES + sum(len(v) for v in plan.values())
    if total > FILE_INDEX_STOCK - 300:
        print(f'WARNING {total} files in all LIBs (factory + this set): the original FA.EXE indexes at most '
              f'{FILE_INDEX_STOCK} (FA_BIG: 100,000); _HUD.LIB and loose files count too')
    return errs


def cmd_check(a):
    s, plan, datas, labels, errors = _load(a)
    for lib, names in plan.items():
        size = sum(len(datas.get(n, b'')) for n in names)
        print(f'{lib:22} {len(names):5} files {size / 1e6:7.2f} MB  {s.desc.get(lib, "")}')
    if a.game:
        # 1) compare with the LIBs installed in the game folder
        installed = {}
        for fn in sorted(os.listdir(a.game)):
            if fn.upper().endswith('.LIB'):
                blob, ents = read_lib(os.path.join(a.game, fn))
                for name, flag, st, en in ents:
                    installed.setdefault(name.upper(), []).append((fn, blob, flag, st, en))
        factory = ('FA_1.LIB', 'FA_2.LIB', 'FA_4B.LIB', 'FA_4D.LIB')
        changed, new, twice = [], [], []
        for n in sorted(datas):
            mine = [x for x in installed.get(n, []) if x[0].upper() not in factory]
            if len(mine) > 1:
                twice.append(f'{n} ({", ".join(x[0] for x in mine)})')
            if not mine:
                new.append(n)
            elif any(entry_data(*x[1:]) != datas[n] for x in mine):
                changed.append(f'{n} (installed copy in {", ".join(x[0] for x in mine)})')
        print(f'\nCompared with the mod LIBs installed in {a.game}:')
        print(f'  {len(changed)} files will change:')
        for c in changed:
            print('     ', c)
        print(f'  {len(new)} files are not in any installed mod LIB yet:', ' '.join(new[:40]))
        if twice:
            print(f'  {len(twice)} files are installed in more than one mod LIB now (the build fixes this):')
            for c in twice:
                print('     ', c)
        # 2) loose files: FA.EXE keeps, for each name, the copy whose container (LIB file or
        #    loose file) has the NEWEST modification time (to the minute; FA.EXE 0x4797e0).
        #    A freshly built LIB therefore beats older loose files of the same name.
        loose = []
        for fn in os.listdir(a.game):
            n = fn.upper()
            if n in datas and _read(os.path.join(a.game, fn)) != datas[n]:
                when = time.strftime('%Y-%m-%d %H:%M', time.localtime(os.path.getmtime(os.path.join(a.game, fn))))
                loose.append(f'{n} (loose file dated {when})')
        print(f'\n{len(loose)} loose files in the game folder differ from the source. The game uses whichever is '
              'newer, the loose file or the LIB that holds the name; a LIB built now wins:')
        for n in sorted(loose):
            print('   ', n)
    if errors:
        print(f'\n{len(errors)} PROBLEMS:')
        for e in errors:
            print('   ', e)
        return 1
    print('\nOK: every file has exactly one source.')
    return 0


# ---------------------------------------------------------------- FA ToolKit project folders
TOOLKIT_FILES = ('ITEM.DAT', 'PROJECT.DAT', 'README.TXT', 'SHORTCUT.DAT', 'FA_0.LIB')


def project_name(lib):
    """JKP600_A.LIB -> JKP600_A (the ToolKit project / folder name = the LIB name without .LIB;
    a longer old-style name such as FA_JKPFA6_A.LIB becomes JKPFA6A)."""
    base = lib.rsplit('.', 1)[0]
    name = base
    if len(name) > 8:
        name = (base[3:] if base.startswith('FA_') else base).replace('_', '')
    if not 1 <= len(name) <= 8:
        raise FALibError(f'{lib}: ToolKit project name "{name}" must be 1-8 characters')
    return name


def toolkit_texts(project, names, desc=None):
    """ITEM.DAT, PROJECT.DAT and README.TXT exactly as FA ToolKit 1.0 writes them.

    ITEM.DAT columns: "name","description","D" (= data file),"name","","1.0".
    """
    crlf = '\r\n'
    desc = desc or {}
    item = ''.join(f'"{n}","{desc.get(n, n)}","D","{n}","","1.0"' + crlf for n in names)
    proj = project + crlf + project + crlf + crlf
    readme = ('FIGHTERS Anthology ToolKit 1.0  (C) Copyright 1998 David C. Maschino' + crlf
              + '-' * 68 + crlf
              + f'Project File: {project}  ' + crlf
              + 'FIGHTERS Anthology Version : 1.0' + crlf + crlf
              + ''.join(n.ljust(14) + desc.get(n, n) + crlf for n in names))
    return {'ITEM.DAT': item.encode('latin1'), 'PROJECT.DAT': proj.encode('latin1'),
            'README.TXT': readme.encode('latin1')}


def toolkit_conflicts(folder, names, datas):
    """Files in an existing project folder that the build would overwrite or leave behind."""
    out = []
    if not os.path.isdir(folder):
        return out
    want = set(names)
    # what falib wrote last time (FA_0.LIB's checksum list): a file still equal to it was not
    # edited in the ToolKit, it is only older than the source, so it may be replaced
    last = {}
    p0 = os.path.join(folder, 'FA_0.LIB')
    if os.path.exists(p0):
        try:
            blob, ents = read_lib(p0)
            for n, f, st, en in ents:
                if n.upper() == INFO_NAME:
                    last = parse_info(entry_data(blob, f, st, en))
        except Exception:
            last = {}
    for fn in sorted(os.listdir(folder)):
        n = fn.upper()
        if n in TOOLKIT_FILES or not os.path.isfile(os.path.join(folder, fn)):
            continue
        if n not in want:
            # fine if it is in the set (another LIB) with the same bytes: it just moved
            if n not in datas or _read(os.path.join(folder, fn)) != datas[n]:
                out.append(f'{fn}: in the ToolKit folder but not in this LIB of the set file')
        else:
            d = _read(os.path.join(folder, fn))
            if d != datas[n] and last.get(n) != (len(d), hashlib.sha1(d).hexdigest()):
                out.append(f'{fn}: changed in the ToolKit folder')
    return out


def write_toolkit(folder, project, names, datas, lib_path, desc=None):
    os.makedirs(folder, exist_ok=True)
    for fn in os.listdir(folder):   # drop files no longer in the set (checked beforehand)
        if fn.upper() not in TOOLKIT_FILES and fn.upper() not in names:
            os.remove(os.path.join(folder, fn))
    for n in names:
        p = os.path.join(folder, n)
        if not os.path.exists(p) or _read(p) != datas[n]:
            with open(p, 'wb') as f:
                f.write(datas[n])
    for fn, data in toolkit_texts(project, names, desc).items():
        with open(os.path.join(folder, fn), 'wb') as f:
            f.write(data)
    with open(lib_path, 'rb') as src, open(os.path.join(folder, 'FA_0.LIB'), 'wb') as dst:
        dst.write(src.read())


def read_item_dat(folder):
    """ToolKit ITEM.DAT -> [(NAME, description)] in file order."""
    p = os.path.join(folder, 'ITEM.DAT')
    if not os.path.exists(p):
        raise FALibError(f'{folder}: no ITEM.DAT, not a ToolKit project folder')
    out = []
    for line in _read(p).decode('latin1').splitlines():
        if line.strip():
            cols = line.strip().strip('"').split('","')
            out.append((cols[0].upper(), cols[1] if len(cols) > 1 else cols[0]))
    return out


def _edit_set_file(path, changes):
    """changes: {NAME: new description, or None to delete the line}; names not in the file are appended."""
    with open(path, encoding='utf-8') as f:
        lines = f.read().split('\n')
    section, done = None, set()
    out = []
    for line in lines:
        text = line.split('#', 1)[0].strip()
        if text.startswith('[') and text.endswith(']'):
            section = text[1:-1].strip().lower()
        elif section == 'files' and text:
            name = text.split(None, 1)[0].upper()
            if name in changes:
                done.add(name)
                d = changes[name]
                if d is None:
                    continue
                comment = ('  #' + line.split('#', 1)[1]) if '#' in line else ''
                line = (name if d == name else f'{name:14}{d}') + comment
        out.append(line)
    while out and out[-1] == '':
        out.pop()
    for name in sorted(set(changes) - done):
        if changes[name] is not None:
            d = changes[name]
            out.append(name if d == name else f'{name:14}{d}')
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        f.write('\n'.join(out) + '\n')


def cmd_import(a):
    """Bring changes made in an FA ToolKit project folder back into the source folders.

    Three-way, so nothing is guessed: for each file, compare the ToolKit copy, the source copy
    and the copy that was released (the $FALIB.INF checksum list in the LIB built from the set).
      ToolKit changed, source unchanged  -> copy the ToolKit file into the source folder
      source changed, ToolKit unchanged  -> keep the source (it is newer), report it
      both changed differently           -> CONFLICT: nothing is written until you choose
    """
    folder = a.folder.rstrip('\\/')
    s = SetFile(a.set)
    plan = s.plan()
    proj = os.path.basename(folder).upper()
    libs = [lib for lib in plan if project_name(lib) == proj] or \
           [lib for lib, _ in s.rules if project_name(lib) == proj]
    if not libs:
        raise FALibError(f'{folder}: no LIB in {a.set} has the ToolKit project name {proj}')
    lib = libs[0]
    # the released checksum list
    base = None
    for cand in ([a.base] if a.base else []) + [os.path.join(os.path.dirname(folder), lib),
                                                 os.path.join(folder, 'FA_0.LIB')]:
        if cand and os.path.exists(cand):
            blob, ents = read_lib(cand)
            for n, f, st, en in ents:
                if n.upper() == INFO_NAME:
                    base = parse_info(entry_data(blob, f, st, en))
                    print(f'released version: {cand}')
                    break
            if base is not None:
                break
    if base is None:
        print('NOTE  no released checksum list found (use --base FA_..LIB): every difference counts as a conflict')
        base = {}
    roots = [a.to] + (a.src or [])
    src = Sources(roots)
    items = read_item_dat(folder)
    in_toolkit = {n for n, _ in items}
    take_tk = {x.upper() for x in (a.take_toolkit or [])}
    take_src = {x.upper() for x in (a.take_source or [])}
    writes, set_changes, notes, conflicts = [], {}, [], []
    for name, desc in items:
        p = os.path.join(folder, name)
        if not os.path.exists(p):
            notes.append(f'MISSING   {name}: in ITEM.DAT but the file is not in the folder (skipped)')
            continue
        tk = _read(p)
        tk_sig = (len(tk), hashlib.sha1(tk).hexdigest())
        if name not in s.desc_of:                         # a new file
            hits = src.index.get(name)
            if hits:
                cur, label = src.get(name)
                if cur != tk and name not in take_tk:
                    conflicts.append(f'CONFLICT  {name}: new in the set, but a different {label} already exists '
                                     '(--take-toolkit / --take-source)')
                    continue
            target_lib = s.lib_for(name)
            where = f'goes into {target_lib}' if target_lib else 'matches NO [rules] line: add one'
            if target_lib and target_lib != lib:
                where += f' (not {lib}: the [rules] decide)'
            writes.append((name, tk, None))
            set_changes[name] = desc
            notes.append(f'NEW       {name}: added to {os.path.basename(a.set)}, {where}')
            continue
        if desc != s.desc_of[name]:
            set_changes[name] = desc
            notes.append(f'DESC      {name}: description "{s.desc_of[name]}" -> "{desc}"')
        try:
            cur, label = src.get(name)
        except FALibError as ex:
            writes.append((name, tk, None))
            notes.append(f'RESTORED  {name}: {ex}; the ToolKit copy is used')
            continue
        if cur == tk:
            continue
        cur_sig = (len(cur), hashlib.sha1(cur).hexdigest())
        rel = base.get(name)
        if name in take_tk or (rel == cur_sig and rel != tk_sig):
            writes.append((name, tk, label))
            notes.append(f'IMPORT    {name}: changed in the ToolKit -> {label}')
        elif name in take_src or (rel == tk_sig and rel != cur_sig):
            notes.append(f'KEEP      {name}: the source is newer than the ToolKit copy (not changed)')
        else:
            conflicts.append(f'CONFLICT  {name}: ToolKit copy and {label} both differ'
                             + (' from the release' if rel else ' (no release record)')
                             + ' (--take-toolkit / --take-source)')
    # files of this LIB that the ToolKit project no longer lists
    for name in plan.get(lib, []):
        if name not in in_toolkit:
            if a.remove_missing:
                set_changes[name] = None
                notes.append(f'REMOVE    {name}: not in the ToolKit project, line removed from the set file')
            else:
                notes.append(f'GONE?     {name}: not in the ToolKit project any more (kept; --remove-missing drops it)')
    for fn in sorted(os.listdir(folder)):
        n = fn.upper()
        if (n not in in_toolkit and n not in TOOLKIT_FILES and n not in plan.get(lib, [])
                and os.path.isfile(os.path.join(folder, fn))):
            notes.append(f'IGNORED   {fn}: in the folder but not in ITEM.DAT')
    for line in notes + conflicts:
        print(line)
    if conflicts:
        print(f'RESULT: {len(conflicts)} conflicts, nothing was written. Decide per file with '
              '--take-toolkit NAME or --take-source NAME and run again.')
        return 1
    if not writes and not set_changes:
        print('RESULT: nothing to import, the ToolKit project matches the source')
        return 0
    if a.dry_run:
        print(f'RESULT: dry run, would write {len(writes)} files and change {len(set_changes)} set-file lines')
        return 0
    for name, data, label in writes:
        dest = label if label and os.path.isfile(label) else os.path.join(a.to, name.rsplit('.', 1)[-1], name)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        with open(dest, 'wb') as f:
            f.write(data)
    if set_changes:
        _edit_set_file(a.set, set_changes)
    print(f'RESULT: wrote {len(writes)} files, changed {len(set_changes)} set-file lines. '
          'Now run build (and commit the repo changes).')
    return 0


def cmd_bump(a):
    """Next build number: JKP600.txt -> JKP601.txt with every LIB renamed JKP600_X -> JKP601_X."""
    import re
    base = os.path.basename(a.set)
    m = re.match(r'^(.*?)(\d+)(\.txt)$', base, re.I)
    if not m:
        raise FALibError(f'{base}: the set file name must end in a number, e.g. JKP600.txt')
    old = m.group(1) + m.group(2)
    new = m.group(1) + str(int(m.group(2)) + 1).zfill(len(m.group(2)))
    dest = os.path.join(os.path.dirname(a.set), new + m.group(3))
    if os.path.exists(dest):
        raise FALibError(f'{dest} already exists')
    with open(a.set, encoding='utf-8') as f:
        text = f.read()
    text = re.sub(r'\b' + re.escape(old) + r'(_[A-Z0-9]+\.LIB)\b', new + r'\1', text, flags=re.I)
    text = text.replace(old + '.txt', new + '.txt')
    with open(dest, 'w', encoding='utf-8', newline='\n') as f:
        f.write(text)
    s = SetFile(dest)                       # make sure it is still valid
    print(f'wrote {dest}: LIBs {", ".join(lib for lib, _ in s.rules)}')
    print(f'next: python falib.py build {os.path.basename(dest)} --src src --out ..\\{new} --toolkit')
    return 0


def cmd_build(a):
    t0 = time.time()
    s, plan, datas, labels, errors = _load(a)
    if errors:
        for e in errors:
            print('ERROR', e)
        print('nothing was built')
        return 1
    if a.only:
        want = {x.upper() for x in a.only}
        plan = {lib: v for lib, v in plan.items()
                if lib in want or lib.rsplit('.', 1)[0].rsplit('_', 1)[-1] in want}
        if not plan:
            raise FALibError(f'--only {a.only}: no such LIB in {a.set}')
    if a.toolkit and not a.overwrite_toolkit:
        # never silently lose work done in the ToolKit: stop if its folders hold changes
        conflicts = []
        for lib, names in plan.items():
            folder = os.path.join(a.out, project_name(lib))
            conflicts += [f'{project_name(lib)}\\{c}' for c in toolkit_conflicts(folder, names, datas)]
        if conflicts:
            for c in conflicts:
                print('ERROR', c)
            print('nothing was built: bring these changes into the repo first with\n'
                  '  python tools/falib.py import <ToolKit folder> --set <set file> --to <repo>\n'
                  'or add --overwrite-toolkit to throw them away.')
            return 1
    os.makedirs(a.out, exist_ok=True)
    wanted = {n: datas[n] for names in plan.values() for n in names}
    packed = pack_all(wanted, store=a.store, jobs=a.jobs,    # one pool for all LIBs
                      store_ratio=a.store_ratio, lazy=not a.greedy)
    for lib, names in plan.items():
        items = [(n, *packed[n]) for n in names]
        if not a.no_checksum_list:
            items = [(INFO_NAME, FLAG_STORED, make_info(lib, [(n, datas[n]) for n in names]))] + items
        size = write_lib(os.path.join(a.out, lib), items)
        # read the index back: same names, same order, same payloads
        blob, ents = read_lib(os.path.join(a.out, lib))
        if [(e[0], e[1], blob[e[2]:e[3]]) for e in ents] != items:
            raise FALibError(f'{lib}: index does not read back correctly')
        print(f'built {lib:22} {len(names):5} files {size:10} bytes'
              + ('' if a.no_checksum_list else f' (+ {INFO_NAME} checksum list)'))
        if a.toolkit:
            proj = project_name(lib)
            write_toolkit(os.path.join(a.out, proj), proj, names, datas, os.path.join(a.out, lib), s.desc_of)
            print(f'      ToolKit project {proj}\\ (ITEM.DAT, PROJECT.DAT, README.TXT, FA_0.LIB)')
    print(f'built in {time.time() - t0:.1f}s -> {a.out}')
    if a.no_verify:
        print('NOT VERIFIED (--no-verify). Run: python tools/falib.py verify ...')
        return 0
    print('verifying the new LIBs ...', flush=True)
    t1 = time.time()
    expected = {lib: {n: hashlib.sha1(datas[n]).hexdigest() for n in names} for lib, names in plan.items()}
    bad = verify_libs([os.path.join(a.out, lib) for lib in plan], expected, jobs=a.jobs)
    print(f'verified in {time.time() - t1:.1f}s')
    return 1 if bad else 0


def main(argv=None):
    p = argparse.ArgumentParser(description='Fighters Anthology .LIB tool')
    sub = p.add_subparsers(dest='cmd', required=True)
    x = sub.add_parser('list', help='list entries of a LIB')
    x.add_argument('lib')
    x = sub.add_parser('unpack', help='extract every entry of a LIB')
    x.add_argument('lib')
    x.add_argument('out')
    x.add_argument('--by-ext', action='store_true', help='put each file in an <EXT>/ subfolder (repo layout)')
    x = sub.add_parser('verify', help='full check of LIB files: structure, every entry unpacks, '
                                         'optionally contents vs the set file / a folder')
    x.add_argument('lib', nargs='+', help='LIB files or folders of LIBs')
    x.add_argument('--set', help='set file: the LIBs must hold exactly its files, byte-identical')
    x.add_argument('--src', action='append', help='source roots for --set (as in build)')
    x.add_argument('--against', help='folder holding the source files (flat or <EXT>/ subfolders)')
    x.add_argument('--jobs', type=int, default=None, help='parallel workers (default: all cores)')
    for name in ('check', 'build'):
        x = sub.add_parser(name, help='check sources of a set' if name == 'check' else 'build the LIBs of a set')
        x.add_argument('set', help='set file, e.g. LIB/JKPFA6.txt')
        x.add_argument('--src', action='append', required=True,
                       help='source root (folder, repo .zip or github:owner/repo[@branch]); repeatable')
        if name == 'check':
            x.add_argument('--game', help='game folder, to compare with the installed LIBs and loose files')
        else:
            x.add_argument('--out', default='build', help='output folder (default: build)')
            x.add_argument('--only', nargs='+', help='build only these LIBs, e.g. --only D or FA_JKPFA54_D.LIB')
            x.add_argument('--store', action='store_true', help='no compression (fast test builds)')
            x.add_argument('--toolkit', action='store_true',
                           help='also write an FA ToolKit project folder per LIB (e.g. JKPFA6A\\) in --out')
            x.add_argument('--overwrite-toolkit', action='store_true',
                           help='with --toolkit: replace ToolKit folders even if they hold changes')
            x.add_argument('--store-ratio', type=float, default=STORE_RATIO,
                           help='store a file uncompressed when compression leaves this share or more '
                                '(default 0.9; 2 = always compress)')
            x.add_argument('--greedy', action='store_true', help='first (greedy) encoder, no lazy matching')
            x.add_argument('--no-checksum-list', action='store_true', help=f'do not add {INFO_NAME}')
            x.add_argument('--no-verify', action='store_true',
                           help='skip the full check after building (not recommended)')
            x.add_argument('--jobs', type=int, default=None, help='parallel compressors (default: all cores)')
    x = sub.add_parser('import', help='bring changes made in an FA ToolKit project folder back into the sources')
    x.add_argument('folder', help='ToolKit project folder, e.g. JKPFA6\\JKPFA6C')
    x.add_argument('--set', required=True, help='set file, e.g. LIB/JKPFA6.txt (updated in place)')
    x.add_argument('--to', required=True, help='source root to write into (the repo); new files go to <EXT>/')
    x.add_argument('--src', action='append', help='more source roots, as in build (files there are updated in place)')
    x.add_argument('--base', help='released LIB whose checksum list is the common ancestor '
                                  '(default: the LIB next to the folder, then its FA_0.LIB)')
    x.add_argument('--take-toolkit', nargs='+', metavar='NAME', help='resolve conflicts: use the ToolKit copy')
    x.add_argument('--take-source', nargs='+', metavar='NAME', help='resolve conflicts: keep the source copy')
    x.add_argument('--remove-missing', action='store_true',
                   help='drop set-file lines for files the ToolKit project no longer lists')
    x.add_argument('--dry-run', action='store_true', help='only show what would change')
    x = sub.add_parser('bump', help='next build: copy JKP600.txt to JKP601.txt with the LIBs renamed JKP601_*')
    x.add_argument('set', help='current set file, e.g. JKP600.txt')
    a = p.parse_args(argv)
    try:
        return {'list': cmd_list, 'unpack': cmd_unpack, 'verify': cmd_verify,
                'check': cmd_check, 'build': cmd_build, 'import': cmd_import, 'bump': cmd_bump}[a.cmd](a) or 0
    except FALibError as ex:
        print('ERROR', ex)
        return 1


if __name__ == '__main__':
    sys.exit(main())

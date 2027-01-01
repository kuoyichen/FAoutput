#!/usr/bin/env python3
"""Terrain height tables for the mission generator skill (section 6.1): how high the ground is under every
placement and waypoint, so missions do not start inside a mountain or fly their formations into one.

usage (repo root):  python3 tools/mission_heights.py

Writes mission/maps/<MAP>.HT.txt (ASCII, CRLF) for every mission/maps/<MAP>.MM.txt and refreshes
mission/FA_mission_generator_pack.zip. Sources (Kuoyi 2026-12-18: "repo MAP"): Default section = repo MAP/<T2> (same bytes
as the factory FA_2.LIB maps); JKP section = repo MAP/my_work/<T2> when it exists (these are the T2 files the JKP
_M.LIB packs, up to 20,480 ft), else MAP/<T2>.

T2 facts (skill/FA_map.MD): cell = 8192 ft, row 0 = south, height byte x 256 ft at the cell corners, colour 255 = sea.
One character per block of 4 x 4 cells (32,768 ft, about 5.4 nm, the ground texture tile size):
  the highest ground in the block (corners included) in thousands of feet, rounded UP: 0-9 then A=10 ... Z=35;
  '~' = the whole block is open sea at 0 ft.
"""
import glob, io, os, re, struct, subprocess, sys, tempfile, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAPS = os.path.join(ROOT, "mission", "maps")
PACK = os.path.join(ROOT, "mission", "FA_mission_generator_pack.zip")
B = 4                      # cells per block
DIG = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"


def grid(path):
    d = open(path, "rb").read()
    w, h = struct.unpack_from("<II", d, 0x89)
    g = d[149:149 + w * h * 3]
    name = d[4:0x54].split(b"\0")[0].decode("latin1")
    return name, w, h, g


def table(path):
    name, w, h, g = grid(path)
    H = lambda c, r: g[(min(r, h - 1) * w + min(c, w - 1)) * 3 + 2]
    SEA = lambda c, r: g[(r * w + c) * 3] == 255
    bw, bh = (w + B - 1) // B, (h + B - 1) // B
    rows = []
    for br in range(bh - 1, -1, -1):          # north first
        s = ""
        for bc in range(bw):
            cs, rs = range(bc * B, min(w, bc * B + B)), range(br * B, min(h, br * B + B))
            mx = max(H(c + dc, r + dr) for c in cs for r in rs for dc in (0, 1) for dr in (0, 1))
            if mx == 0 and all(SEA(c, r) for c in cs for r in rs): s += "~"
            else: s += DIG[min(35, -(-mx * 256 // 1000))]
        rows.append((br, s))
    return name, w, h, rows


def section(title, path):
    name, w, h, rows = table(path)
    out = [title, f"  {name}: {w} x {h} cells, {len(rows[0][1])} x {len(rows)} blocks; top line = north edge"]
    tens = "".join(str(c // 10 % 10) if c % 10 == 0 else " " for c in range(len(rows[0][1])))
    ones = "".join(str(c % 10) for c in range(len(rows[0][1])))
    out += ["  bz   Z from    bx " + tens, "                     " + ones]
    for br, s in rows: out.append(f"  {br:2d} {br * B * 8192:9d}  |  {s}")
    return out + [""]


def main():
    MAPDIR = os.path.join(ROOT, "MAP")
    files = {}
    if True:   # one pass over the maps
        for mm in sorted(glob.glob(os.path.join(MAPS, "*.MM.txt"))):
            code = os.path.basename(mm).split(".")[0].upper()
            t2 = re.search(r"^map\s+(\S+)", open(mm, encoding="latin1").read(), re.M).group(1).upper()
            f, j = os.path.join(MAPDIR, t2), os.path.join(MAPDIR, "my_work", t2)
            head = [f"Terrain heights for {code} ({t2}) for the mission generator (tools/mission_heights.py; skill section 6.1).",
                    "One character per block of 4 x 4 T2 cells = 32,768 ft square (about 5.4 nm):",
                    "  the HIGHEST ground in the block in thousands of feet, rounded up: 0-9, then A=10 B=11 ... K=20 ... Z=35;",
                    "  ~ = the whole block is open sea at 0 ft.  Altitudes in the .M (pos Y, w_pos2 Y) are feet above sea level.",
                    "Block of a point: bx = floor(X / 32768) (west to east), bz = floor(Z / 32768) (south to north).",
                    "Use the Default section with DEFAULT_ONLY items and the JKP section with JKP items.", "", ""]
            body = []
            if os.path.isfile(f): body += section("Heights (Default, repo MAP/" + t2 + ")", f)
            src = j if os.path.isfile(j) else f
            if os.path.isfile(src):
                body += section("Heights (JKP, repo MAP/" + ("my_work/" if src == j else "") + t2 + ")", src)
            if not body: continue
            out = os.path.join(MAPS, code + ".HT.txt")
            open(out, "wb").write("\r\n".join(head + body).encode("ascii"))
            files["maps/" + code + ".HT.txt"] = open(out, "rb").read()
    # the download pack: add or replace maps/<MAP>.HT.txt
    buf = io.BytesIO()
    with zipfile.ZipFile(PACK) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        have = set(zin.namelist())
        for it in zin.infolist():
            if it.filename in files: continue
            zi = zipfile.ZipInfo(it.filename, it.date_time); zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, zin.read(it.filename))
        for name, data in files.items():
            old = zin.read(name) if name in have else None
            zi = zipfile.ZipInfo(name, time.localtime()[:6] if old != data else zin.getinfo(name).date_time); zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, data)
    open(PACK, "wb").write(buf.getvalue())
    print(f"{len(files)} height tables; pack updated")


main()

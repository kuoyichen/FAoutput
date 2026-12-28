#!/usr/bin/env python3
"""Object footprints for the mission generator skill (Kuoyi 2026-12-28: ships and airfields are not points;
placed too close they overlap, e.g. the BOBDOV1 convoy).

usage (repo root):  python3 tools/mission_sizes.py
Writes mission/items/FA_object_sizes.txt (ASCII, CRLF) and refreshes mission/FA_mission_generator_pack.zip.
For every repo NT/ and OT/ file whose shape (repo SH/) is at least 100 units long or wide: the SH F2 collision box
(the header box FA uses for the object) in .M position units, measured in the object's own frame:
  L = length along its heading (fwd f0..f1), W = width (x0..x1), H = height. The object's `pos` is its origin, so the
  bow is f1 ahead of pos and the stern f0 behind it (f0 < 0).
"""
import glob, io, os, re, struct, sys, time, zipfile
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools", "shgen"))
import sh_scale
from sh_shift import pe_sections
OUT = os.path.join(ROOT, "mission", "items", "FA_object_sizes.txt")
PACK = os.path.join(ROOT, "mission", "FA_mission_generator_pack.zip")
SH = {os.path.basename(f).upper(): f for f in glob.glob(os.path.join(ROOT, "SH", "*.SH"))}


def f2box(shape):
    f = SH.get(shape.upper())
    if not f: return None
    d = open(f, "rb").read()
    pe, opt, secs = pe_sections(d); code = next(x for x in secs if x["name"] == "CODE")
    c = d[code["ro"]:code["ro"] + code["vs"]]
    ops, unk, _ = sh_scale.walk(c, follow_jcc=True)
    f2s = [p for p, t in ops.items() if t == "F2"]
    if not f2s: return None
    p = min(f2s)
    o = p + 4 + struct.unpack_from("<H", c, p + 2)[0]
    return struct.unpack_from("<6h", c, o + 4)


def main():
    rows = []
    for kind in ("NT", "OT"):
        for f in sorted(glob.glob(os.path.join(ROOT, kind, "*." + kind))):
            t = open(f, encoding="latin1").read()
            m = re.search(r":shape\s*\n\s*string \"([^\"]+)\"", t) or re.search(r"string \"([^\"]+\.SH)\"", t, re.I)
            if not m: continue
            try: b = f2box(m.group(1))
            except Exception: b = None
            if not b: continue
            x0, x1, y0, y1, f0, f1 = b
            if max(f1 - f0, x1 - x0) < 100: continue
            rows.append((os.path.basename(f).upper(), m.group(1).upper(), f1 - f0, x1 - x0, y1 - y0, f0, f1))
    L = ["Object footprints for the mission generator (tools/mission_sizes.py; skill section 7.5).",
         "Units = .M pos units. L = length along the object's heading, W = width, H = height (SH F2 box).",
         "pos is the object origin: bow/front = pos + f1 along the heading, stern/back = pos + f0 (f0 is negative).",
         "Objects not listed: read their SH the same way; if unknown, assume a ship is 2,500 long and 350 wide.",
         "", "%-14s %-13s %6s %6s %5s %6s %6s" % ("type", "shape", "L", "W", "H", "f0", "f1")]
    for r in rows: L.append("%-14s %-13s %6d %6d %5d %6d %6d" % r)
    open(OUT, "wb").write(("\r\n".join(L) + "\r\n").encode("ascii"))
    buf = io.BytesIO(); name = "items/FA_object_sizes.txt"; data = open(OUT, "rb").read()
    with zipfile.ZipFile(PACK) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        for it in zin.infolist():
            if it.filename != name: zout.writestr(it, zin.read(it.filename))
        zi = zipfile.ZipInfo(name, time.localtime()[:6]); zi.compress_type = zipfile.ZIP_DEFLATED; zout.writestr(zi, data)
    open(PACK, "wb").write(buf.getvalue())
    print(OUT, len(rows), "objects; pack updated")


if __name__ == "__main__":
    main()

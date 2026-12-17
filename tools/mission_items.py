#!/usr/bin/env python3
"""Refresh the JKP part of the mission generator's asset list from a JKP pack build.

usage (repo root):  python3 tools/mission_items.py JKP601.v023 [LIB_DIR]
  JKP601.v023  the pack build (set name + rebuild tag, as in lib_release/JKP601.v023.zip); it becomes the row tag
               "(JKP601.v023 Lib)" and the section headers "(when JKP601.v023 Lib installed)"
  LIB_DIR      folder with <SET>_A/_B/_C.LIB (default lib_release)

Run it on every JKP pack build (Kuoyi, 2026-12-17). It rewrites the four JKP sections (PT from _A, JT from _C, NT and
OT from _B) of mission/items/FA_items(default+JKP600).txt with every file in the LIBs and its long name (second
string of :ot_names), keeps the Default sections and everything else as they are, writes UTF-16LE + CRLF like the
original, then rebuilds mission/FA_mission_generator_pack.zip. The file name stays the same so links keep working.
"""
import io, os, re, time, subprocess, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ITEMS = os.path.join(ROOT, "mission", "items", "FA_items(default+JKP600).txt")
PACK = os.path.join(ROOT, "mission", "FA_mission_generator_pack.zip")
build = sys.argv[1]
setname = build.split(".")[0]
libdir = sys.argv[2] if len(sys.argv) > 2 else os.path.join(ROOT, "lib_release")
SECTIONS = [("PT", "A", "Aircraft:(*.PT)"), ("JT", "C", "Ordnance:(*.JT)"), ("NT", "B", "Vehicles: (*.NT)"), ("OT", "B", "Scenery: (*.OT)")]


def long_name(text):
    m = re.search(r':ot_names\s*\n\s*string\s+"([^"]*)"\s*\n\s*string\s+"([^"]*)"', text)
    return (m.group(2) or m.group(1)).strip() if m else ""


rows = {}
with tempfile.TemporaryDirectory() as tmp:
    for ext, lib, _ in SECTIONS:
        out = os.path.join(tmp, lib)
        if not os.path.isdir(out):
            subprocess.run([sys.executable, os.path.join(ROOT, "tools", "falib.py"), "unpack", os.path.join(libdir, f"{setname}_{lib}.LIB"), out],
                           check=True, capture_output=True)
        r = []
        for f in os.listdir(out):
            if f.upper().endswith("." + ext):
                r.append((f.upper(), long_name(open(os.path.join(out, f), "rb").read().decode("latin1")) or f.upper()))
        rows[ext] = sorted(r)

src = open(ITEMS, "rb").read().decode("utf-16").replace("\r\n", "\n")
lines = src.split("\n")
tag = f"({build} Lib)"
out, i, done = [], 0, set()
while i < len(lines):
    ln = lines[i]
    sec = next((s for s in SECTIONS if ln.startswith(s[2]) and re.search(r"\(when \S+ Lib installed\)", ln)), None)
    if not sec:
        out.append(ln); i += 1; continue
    ext = sec[0]; done.add(ext)
    out.append(f"{sec[2]}{' ' if ext in ('PT', 'JT') else ''}(when {build} Lib installed)")
    out.append(lines[i + 1])                                   # the dashed line under the header
    i += 2
    while i < len(lines) and not lines[i].startswith("-----"): i += 1   # drop the old rows
    for name, desc in rows[ext]:
        out.append(f"{name:<16}{desc:<36}{tag}")
assert done == {s[0] for s in SECTIONS}, f"JKP sections not found: {done}"
open(ITEMS, "wb").write("\r\n".join(out).encode("utf-16"))   # utf-16 = BOM + little-endian

# the download pack: same members, the new items file
buf = io.BytesIO()
with zipfile.ZipFile(PACK) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        name = it.filename
        data = zin.read(name)
        local = os.path.join(ROOT, "mission", name)             # the pack holds mission/ as it is in the repo
        if not name.endswith("/") and os.path.isfile(local) and open(local, "rb").read() != data:
            data = open(local, "rb").read(); it = zipfile.ZipInfo(name, time.localtime()[:6]); it.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(it, data)
open(PACK, "wb").write(buf.getvalue())
print(f"{ITEMS}: " + ", ".join(f"{len(rows[e])} {e}" for e, _, _ in SECTIONS) + f" tagged {tag}; pack rebuilt")

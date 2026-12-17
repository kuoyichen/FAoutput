#!/usr/bin/env python3
"""Refresh the JKP part of the mission generator's asset list from a JKP pack build.

usage (repo root):  python3 tools/mission_items.py JKP601.v023 [LIB_DIR]
  JKP601.v023  the pack build (set name + rebuild tag, as in lib_release/JKP601.v023.zip); it becomes the row tag
               "(JKP601.v023 Lib)" and the section headers "(when JKP601.v023 Lib installed)"
  LIB_DIR      folder with <SET>_A/_B/_C.LIB (default lib_release)

Run it on every JKP pack build (Kuoyi, 2026-12-17). It rewrites the four JKP sections (PT from _A, JT from _C, NT and
OT from _B) of the current mission/items/FA_items(default+JKP...).txt with every file in the LIBs and its long name
(second string of :ot_names), keeps the Default sections and everything else as they are, writes UTF-16LE + CRLF like
the original, under the build's name mission/items/FA_items(default+JKP601.v023).txt (the old file is removed), then
points every page / README / doc at the new name and build (SYNC below) and rebuilds
mission/FA_mission_generator_pack.zip. The generator skill needs no change: it reads the profile from the file's
contents ("(JKP601.v023 Lib)" tags), not from its name.
"""
import glob, io, os, re, time, subprocess, sys, tempfile, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IDIR = os.path.join(ROOT, "mission", "items")
old = [f for f in glob.glob(os.path.join(IDIR, "FA_items(default+JKP*).txt"))]
assert len(old) == 1, f"expected one FA_items(default+JKP...).txt in mission/items, found {old}"
ITEMS = old[0]
# files that name the items file, the JKP build or the JKP set number
SYNC = ["mission/README.md", "tools/mission_gen.html", "tools/mission_ai_prompt.mjs", "tools/mission_builder.html"]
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
NEW = os.path.join(IDIR, f"FA_items(default+{build}).txt")
open(NEW, "wb").write("\r\n".join(out).encode("utf-16"))   # utf-16 = BOM + little-endian
if os.path.abspath(NEW) != os.path.abspath(ITEMS): os.remove(ITEMS)
oldname, newname = os.path.basename(ITEMS), os.path.basename(NEW)
setnum = re.match(r"JKP(\d+)", build).group(1)
for rel in SYNC:
    p = os.path.join(ROOT, rel); t = open(p, encoding="utf-8").read(); t0 = t
    t = re.sub(r"FA_items\(default\+JKP[\w.]*\)\.txt", newname, t)
    t = re.sub(r"FA_items\(default%2BJKP[\w.]*\)\.txt", newname.replace("+", "%2B"), t)
    if True:
        t = re.sub(r"JKP\d{3}\.v\d{3}", build, t)                      # "now JKP601.v023"
        t = re.sub(r"FA \+ JKP \d{3}", "FA + JKP " + setnum, t)          # option labels
    if t != t0: open(p, "w", encoding="utf-8").write(t)

# the download pack: same members, the new items file
buf = io.BytesIO()
with zipfile.ZipFile(PACK) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
    for it in zin.infolist():
        name = it.filename
        data = zin.read(name)
        if re.search(r"FA_items\(default\+JKP[\w.]*\)\.txt$", name): name = re.sub(r"FA_items\(default\+JKP[\w.]*\)\.txt$", newname, name); it = zipfile.ZipInfo(name, it.date_time); it.compress_type = zipfile.ZIP_DEFLATED
        local = os.path.join(ROOT, "mission", name)             # the pack holds mission/ as it is in the repo
        if not name.endswith("/") and os.path.isfile(local) and open(local, "rb").read() != data:
            data = open(local, "rb").read(); it = zipfile.ZipInfo(name, time.localtime()[:6]); it.compress_type = zipfile.ZIP_DEFLATED
        zout.writestr(it, data)
open(PACK, "wb").write(buf.getvalue())
print(f"{newname} (was {oldname}): " + ", ".join(f"{len(rows[e])} {e}" for e, _, _ in SECTIONS) + f" tagged {tag}; pack rebuilt")
# the hardpoint table (skill section 8) follows the repo PT/ and JT/ folders; it also refreshes the pack
subprocess.run([sys.executable, os.path.join(ROOT, "tools", "mission_hardpoints.py")], check=True)
# the terrain height tables (skill section 6.1) follow repo MAP/ and MAP/my_work/
subprocess.run([sys.executable, os.path.join(ROOT, "tools", "mission_heights.py")], check=True)

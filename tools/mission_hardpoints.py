#!/usr/bin/env python3
"""Hardpoint table for the mission generator skill: which stations each aircraft really has and what fits on them.

usage (repo root):  python3 tools/mission_hardpoints.py [FACTORY_DIR]
  FACTORY_DIR  unpacked Lib_factory/FA_2.LIB (default: unpacks it into a temporary folder)

Writes mission/items/FA_hardpoints.txt (ASCII, CRLF) and refreshes mission/FA_mission_generator_pack.zip.
Sources: the repo PT/ and JT/ folders (= the JKP files, Kuoyi 2026-12-18: "look at repo PT") and the factory PT/JT in
FA_2.LIB. Old skills loaded stations blindly (they could not see the PT), so many missions had empty loadouts.

Per PT line: every loadable station (index = the number used in the .M `hardpoint <station> ...` line), its default
store and quantity, the maximum quantity, the maximum weight, symmetric or not, and what the station accepts
(PT hardpoint flag bits: 4 Phoenix, 5 active radar, 6 semi-active radar, 7 IR, 8 other missile, 9 fuel tank,
10 other store, 12 no air-to-air). Sensor (.SEE), required ECM and internal gun stations are left out: never change them.
Per JT / GAS line: its kind, the station flag it needs, and its weight.
"""
import glob, io, os, re, subprocess, sys, tempfile, time, zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "mission", "items", "FA_hardpoints.txt")
PACK = os.path.join(ROOT, "mission", "FA_mission_generator_pack.zip")
ALLOW = [(4, "Phoenix"), (5, "ARH"), (6, "SARH"), (7, "IR"), (8, "OtherMsl"), (9, "Tank"), (10, "Store"), (12, "NoA2A")]
LOC = ["centerline", "fuselage", "gun", "bay", "wing", "wingtip"]


def num(s):
    s = s.strip()
    v = int(s[1:], 16) if s.startswith("$") else int(s)
    return v


def pstr(t, label, k=0):
    m = re.search(r"^:" + re.escape(label) + r"\s*\n((?:\s*string\s+\"[^\"]*\"\s*\n?)+)", t, re.M)
    if not m: return ""
    s = re.findall(r'string\s+"([^"]*)"', m.group(1))
    return s[k] if k < len(s) else ""


def sec(t, name):
    """the numbers of a ';---- START OF NAME ----' section, in order"""
    m = re.search(r"START OF " + name + r"\b.*?\n(.*?)END OF " + name, t, re.S)
    return re.findall(r"^\s*(byte|word|dword|ptr|symbol)\s+(\S+)", m.group(1), re.M) if m else []


def pt_hards(path):
    t = open(path, encoding="latin1").read().replace("\r", "")
    if "\n:hards" not in t: return None
    body = t.split("\n:hards", 1)[1]
    recs = re.findall(r";-+ hardpoint (\d+)\s*\n((?:\s*(?:word|byte|ptr|dword)\s+\S+\s*\n)+)", body)
    out = []
    for i, r in recs:
        v = re.findall(r"(word|byte|ptr|dword)\s+(\S+)", r)
        if len(v) < 12: continue
        fl, wt, qty, loc = num(v[0][1]) & 0xFFFF, num(v[9][1]), num(v[10][1]), num(v[11][1])
        ptr = v[8][1]; m = re.search(r"^:" + re.escape(ptr) + r'\s*\n\s*string\s+"([^"]*)"', t, re.M)
        out.append((int(i), fl, wt * 100, qty, loc, (m.group(1) if m else "").upper()))
    return out


def jt_kind(path):
    t = open(path, encoding="latin1").read().replace("\r", "")
    o, p = sec(t, "OBJ_TYPE"), sec(t, "PROJ_TYPE")
    try:
        wt = num(o[35][1]); flags = num(p[0][1]); guid = num(p[6][1]); typ = num(p[27][1])
    except (IndexError, ValueError):
        return None
    if not flags & 2: return None                                  # not "Loadable to hardpoint"
    if typ == 12:
        if flags & (1 << 9): need, k = "SARH", "air-to-air semi-active radar"
        elif guid == 3: need, k = "ARH|Phoenix", "air-to-air active radar"
        elif guid == 2: need, k = "IR", "air-to-air IR"
        else: need, k = "OtherMsl", "air-to-air"
    else:
        k = {0: "bomb", 8: "bomb", 4: "gun pod / rockets", 20: "air-to-ground", 40: "anti-ship"}.get(typ, "store")
        k += {1: " laser", 2: " IR/TV", 3: " radar", 4: " anti-radiation"}.get(guid, "")
        need = "OtherMsl|Store" if flags & 1 else "Store"            # guided -> other missile, else other store
    return k, need, wt, pstr(t, "ot_names", 1)


def gas(path):
    t = open(path, encoding="latin1").read().replace("\r", "")
    return pstr(t, "ot_names", 1)


def section(title, ptdir, jtdir, gasdir, only=None):
    L = [title, "-" * 59]
    for f in sorted(glob.glob(os.path.join(ptdir, "*.PT"))):
        n = os.path.basename(f).upper()
        if only is not None and n not in only: continue
        h = pt_hards(f)
        if h is None: continue
        st = []
        for i, fl, wt, qty, loc, d in h:
            if loc == 2 or d.endswith(".SEE") or (d.endswith(".ECM") and fl & 8) or not fl & 1 and loc != 3:
                continue                                           # gun, sensor, required ECM, internal non-bay: not loadable
            acc = "|".join(nm for b, nm in ALLOW if fl >> b & 1) or "-"
            dflt = f"{d} x{qty}" if d and d != "0" else "empty"
            st.append(f"{i}:{dflt} max{qty} {wt}lb{' sym' if fl & 4 else ''} {LOC[loc] if loc < 6 else loc} [{acc}]")
        L.append(f"{n:<13} " + (" | ".join(st) if st else "(no loadable stations)"))
    L += ["-" * 59, ""]
    J = []
    for f in sorted(glob.glob(os.path.join(jtdir, "*.JT"))):
        k = jt_kind(f)
        if k: J.append(f"{os.path.basename(f).upper():<13} {k[1]:<15} {k[2]:>5}lb  {k[0]}  ({k[3]})".rstrip())
    for f in sorted(glob.glob(os.path.join(gasdir, "*.GAS"))):
        J.append(f"{os.path.basename(f).upper():<13} {'Tank':<15}         fuel tank" + (f"  ({gas(f)})" if gas(f) else ""))
    return L + [title.replace("PT hardpoints", "Stores (JT / GAS)") + "  name, station flag it needs, weight, kind", "-" * 59] + J + ["-" * 59, "", ""]


def main():
    fdir = sys.argv[1] if len(sys.argv) > 1 else None
    tmp = None
    if not fdir:
        tmp = tempfile.TemporaryDirectory(); fdir = tmp.name
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "falib.py"), "unpack", os.path.join(ROOT, "Lib_factory", "FA_2.LIB"), fdir], check=True, capture_output=True)
    head = [
        "FA hardpoint table for the mission generator (tools/mission_hardpoints.py; read skill section 8).",
        "PT line: NAME.PT  station:default xQTY maxN WEIGHTlb [sym] location [accepts] | ...",
        "  station = the number of the .M line `hardpoint <station> <qty> <item>`; only the stations listed can be loaded",
        "  (sensors, required ECM and internal guns are left out: never write them). maxN = the most rounds the station",
        "  takes; WEIGHT = its maximum load; accepts = Phoenix / ARH (active radar AAM) / SARH (semi-active AAM) / IR /",
        "  OtherMsl / Tank (.GAS) / Store (bombs, rockets, pods) / NoA2A (no air-to-air at all).",
        "Store line: NAME.JT  needs (one of these must be in the station's accepts)  weight per round  kind  (real name).",
        "JKP sections = repo PT/ and JT/ (https://github.com/kuoyichen/FAoutput/tree/main/PT); Default = factory FA_2.LIB.",
        "With JKP installed a JKP line replaces the Default line of the same name.",
        "", ""]
    body = section("PT hardpoints (JKP, repo PT/)", os.path.join(ROOT, "PT"), os.path.join(ROOT, "JT"), os.path.join(ROOT, "GAS"))
    body += section("PT hardpoints (Default, factory FA_2.LIB)", fdir, fdir, fdir)
    open(OUT, "wb").write("\r\n".join(head + body).encode("ascii", "replace"))
    # the download pack: add or replace items/FA_hardpoints.txt
    buf = io.BytesIO(); name = "items/FA_hardpoints.txt"; data = open(OUT, "rb").read()
    with zipfile.ZipFile(PACK) as zin, zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zout:
        done = name in zin.namelist()
        for it in zin.infolist():
            d = zin.read(it.filename)
            local = os.path.join(ROOT, "mission", it.filename)
            if it.filename == name: d = data
            elif not it.filename.endswith("/") and os.path.isfile(local): d = open(local, "rb").read()
            zi = zipfile.ZipInfo(it.filename, it.date_time if d == zin.read(it.filename) else time.localtime()[:6]); zi.compress_type = zipfile.ZIP_DEFLATED
            zout.writestr(zi, d)
            if it.filename == "items/FA_items(default).txt" and not done:
                zi = zipfile.ZipInfo(name, time.localtime()[:6]); zi.compress_type = zipfile.ZIP_DEFLATED; zout.writestr(zi, data); done = True
    open(PACK, "wb").write(buf.getvalue())
    print(f"{OUT}: {len(data)} bytes; pack updated")


main()

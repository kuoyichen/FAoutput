#!/usr/bin/env python3
"""Regenerate the SH / PIC lists that the web pages embed or read, from the repo's SH/ and PIC/ folders.

Run from the repo root (the GitHub workflow .github/workflows/sh_index.yml runs it on every push to main that touches
SH/ or PIC/, so new shapes appear in the replay viewer and the SH gallery by themselves):

    python3 tools/update_indexes.py          # rewrite what changed
    python3 tools/update_indexes.py --check  # exit 1 if anything is out of date

Updates:
  tools/mb_assets/types.json  OT/NT/PT -> SH and deck / runway spots (tools/mb_build/build_types.py)
  tools/pt_names.json      SH -> aircraft name (tools/make_pt_names.cjs, needs node)
  tools/mission_index.json OT/NT/PT/JT -> [short name, long name, class, kind, year]; entries are added or refreshed from the
                           repo files, entries for files no longer in the repo are kept (old missions still name them)
  tools/fa_flight.html, tools/fa_flight_map.html   SH_NAMES (every main shape) and SHIPS (+ the shape of every ship NT)
  tools/sh_index.json      every SH name (no .SH), sorted          (SH Editor)
  tools/pic_index.json     {PIC name: [w, h, 1 if own palette]}    (PIC Editor)
  tools/fa_replay.html     SH_INDEX, PIC_INDEX and IDB_VER (hash of every SH file, so changed shapes are fetched again)
  tools/sh_gallery.html    SH_GROUPS (main / wreck / shadow) and PIC_INDEX
"""
import hashlib, json, os, re, struct, subprocess, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# ship-class NTs (class 8192) whose shape is not a ship you can sail: submerged submarine (STARS), oil rig
NOT_SHIP = {"STARS", "RIG2"}
# _A.._D shapes that are not wreckage of another shape (star field frames)
NOT_WRECK = {"STARS_A", "STARS_B", "STARS_C", "STARS_D"}


def sh_names():
    return sorted(f[:-3] for f in os.listdir(os.path.join(ROOT, "SH")) if f.upper().endswith(".SH") and f[:-3] == f[:-3].upper())


def pic_info():
    out = {}
    d = os.path.join(ROOT, "PIC")
    for f in sorted(os.listdir(d)):
        if not f.upper().endswith(".PIC"):
            continue
        b = open(os.path.join(d, f), "rb").read(40)
        if len(b) < 26:
            continue
        w, h = struct.unpack_from("<II", b, 2)
        pal_o, pal_s = struct.unpack_from("<II", b, 18)
        out[f] = [w, h, 1] if pal_o and pal_s >= 768 else [w, h]
    return out


def sh_hash(names):
    m = hashlib.sha1()
    for n in names:
        m.update(n.encode() + b"\0" + hashlib.sha1(open(os.path.join(ROOT, "SH", n + ".SH"), "rb").read()).digest())
    return m.hexdigest()[:10]


def group(k):
    if k.endswith("_S"):
        return "shadow"
    if re.search(r"_[A-D]$", k) and k not in NOT_WRECK:
        return "wreck"
    return "main"


def num(s):
    s = s.strip()
    return int(s[1:], 16) if s.startswith("$") else int(s)


def type_entry(path):
    """[short name, long name, class, kind, year] from the general-info block of an OT/NT/PT/JT text file"""
    t = open(path, "rb").read().decode("latin1")
    n = re.search(r':ot_names\s*\n\s*string\s+"([^"]*)"\s*\n\s*string\s+"([^"]*)"', t)
    g = re.search(r"general info -+\s*\n\s*byte\s+(\S+)\s*\n\s*word\s+\S+\s*\n\s*word\s+\S+\s*\n\s*ptr ot_names\s*\n\s*dword\s+\S+"
                  r"\s*\n\s*word\s+(\S+)((?:\s*\n\s*(?:ptr|dword|word|byte)\s+\S+)*)", t)
    if not n or not g:
        return None
    rest = re.findall(r"(ptr|dword|word|byte)\s+(\S+)", g.group(3))
    year = num(rest[13][1]) if len(rest) >= 14 and rest[13][0] == "dword" else None
    return [n.group(1), n.group(2), num(g.group(2)) & 0xFFFF, num(g.group(1)), year]


def mission_index():
    fp = os.path.join(ROOT, "tools", "mission_index.json")
    out = json.load(open(fp)) if os.path.exists(fp) else {}
    for d in ("PT", "NT", "OT", "JT"):
        p = os.path.join(ROOT, d)
        for f in sorted(os.listdir(p)) if os.path.isdir(p) else []:
            if f.upper().endswith("." + d):
                try:
                    e = type_entry(os.path.join(p, f))
                except Exception:
                    e = None
                if e:
                    out[f.upper()] = e
    return out


def sub(text, pattern, repl, what):
    new, n = re.subn(pattern, lambda m: repl, text, count=1)
    if n != 1:
        raise SystemExit("pattern for %s not found" % what)
    return new


def main():
    check = "--check" in sys.argv
    names, pics = sh_names(), pic_info()
    pic_sorted = sorted(pics, key=lambda s: s.upper())
    files = {}

    # helpers that write their own files
    subprocess.run([sys.executable, os.path.join(ROOT, "tools", "mb_build", "build_types.py")], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    try:
        subprocess.run(["node", os.path.join(ROOT, "tools", "make_pt_names.cjs")], cwd=ROOT, check=True, stdout=subprocess.DEVNULL)
    except FileNotFoundError:
        print("node not found: tools/pt_names.json not refreshed")
    mi = mission_index()
    files["tools/mission_index.json"] = json.dumps(mi, separators=(",", ":"))
    types = json.load(open(os.path.join(ROOT, "tools", "mb_assets", "types.json")))["types"]
    ship_sh = sorted({types[k] for k, v in mi.items() if v[2] == 8192 and k in types} - NOT_SHIP)

    files["tools/sh_index.json"] = json.dumps(names, separators=(",", ":"))
    files["tools/pic_index.json"] = json.dumps(pics, separators=(",", ":"))

    p = "tools/fa_replay.html"
    t = open(os.path.join(ROOT, p), encoding="utf-8").read()
    t = sub(t, r'const SH_INDEX = "[^"]*"', 'const SH_INDEX = "%s"' % " ".join(names), "SH_INDEX")
    t = sub(t, r'const PIC_INDEX = "[^"]*"', 'const PIC_INDEX = "%s"' % " ".join(pic_sorted), "PIC_INDEX")
    t = sub(t, r'const IDB_VER = "[^"]*"', 'const IDB_VER = "%s/"' % sh_hash(names), "IDB_VER")
    files[p] = t

    p = "tools/sh_gallery.html"
    t = open(os.path.join(ROOT, p), encoding="utf-8").read()
    groups = {g: " ".join(k for k in names if group(k) == g) for g in ("main", "wreck", "shadow")}
    t = sub(t, r"const SH_GROUPS = \{.*?\};", "const SH_GROUPS = %s;" % json.dumps(groups, ensure_ascii=False), "SH_GROUPS")
    t = sub(t, r'const PIC_INDEX = "[^"]*"', 'const PIC_INDEX = "%s"' % " ".join(pic_sorted), "gallery PIC_INDEX")
    files[p] = t

    main_sh = [k for k in names if group(k) == "main"]
    for p in ("tools/fa_flight.html", "tools/fa_flight_map.html"):
        t = open(os.path.join(ROOT, p), encoding="utf-8").read()
        t = sub(t, r'const SH_NAMES = "[^"]*"', 'const SH_NAMES = "%s"' % " ".join(main_sh), p + " SH_NAMES")
        m = re.search(r'const SHIPS = new Set\("([^"]*)"', t)
        ships = m.group(1).split()
        ships += [k for k in ship_sh if k not in ships and k in names]
        t = sub(t, r'const SHIPS = new Set\("[^"]*"', 'const SHIPS = new Set("%s"' % " ".join(ships), p + " SHIPS")
        files[p] = t

    changed = []
    for p, t in files.items():
        fp = os.path.join(ROOT, p)
        old = open(fp, encoding="utf-8").read() if os.path.exists(fp) else None
        if old != t:
            changed.append(p)
            if not check:
                open(fp, "w", encoding="utf-8", newline="").write(t)
    print(("out of date: " if check else "updated: ") + (", ".join(changed) or "nothing"),
          "(%d SH, %d PIC)" % (len(names), len(pics)))
    if check and changed:
        sys.exit(1)


if __name__ == "__main__":
    main()

"""Build the one-click FAshion download pack (FA_JKP.vNNN.zip).

Run by .github/workflows/fa_pack.yml whenever one of the inputs changes:
  - newest JKP LIB set in lib_release/  (highest JKPnnn_*.LIB + its README)
  - current FA.EXE                       (FA_BIG/FA_BIG.ZIP, the build every page offers)
  - FAex.exe                             (built from download/FAex.py by PyInstaller first)
  - download/FAex_Config.txt             (1920x1080 defaults for most players)
  - falogger.exe                         (flight recorder, built from tools/falogger.py by PyInstaller)

  - FAexLog.exe                          (falogger + FAex in one click, built from download/FAexLog.py)
  - FAex.py, falogger.py, FAexLog.py     (the Python sources of the three exes; Kuoyi 2026-12-25: ship them too)

Usage: python download/build_pack.py <FAex.exe> <out_dir> [falogger.exe] [FAexLog.exe]
Writes <out_dir>/FA_JKP.vNNN.zip and updates download/latest.json (version
bumped by one on every rebuild, Kuoyi's .vNNN rule).
"""
import datetime
import hashlib
import io
import json
import os
import re
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = "kuoyichen/FAoutput"
LATEST = os.path.join(ROOT, "download", "latest.json")


def md5(b):
    return hashlib.md5(b).hexdigest()


def newest_jkp():
    lib_dir = os.path.join(ROOT, "lib_release")
    names = os.listdir(lib_dir)
    vers = sorted({int(m.group(1)) for n in names
                   if (m := re.fullmatch(r"JKP(\d+)_[A-Z]\.LIB", n, re.I))})
    if not vers:
        sys.exit("no JKPnnn_*.LIB in lib_release/")
    v = vers[-1]
    libs = sorted(n for n in names if re.fullmatch(rf"JKP{v}_[A-Z]\.LIB", n, re.I))
    readmes = sorted(n for n in names if re.fullmatch(rf"README_JKP{v}(\..*)?\.txt", n, re.I))
    return v, [os.path.join(lib_dir, n) for n in libs + readmes[-1:]]


def fa_exe():
    with zipfile.ZipFile(os.path.join(ROOT, "FA_BIG", "FA_BIG.ZIP")) as z:
        return z.read("FA.EXE")


def main():
    faex_exe, out_dir = sys.argv[1], sys.argv[2]
    logger_exe = sys.argv[3] if len(sys.argv) > 3 else None
    faexlog_exe = sys.argv[4] if len(sys.argv) > 4 else None
    os.makedirs(out_dir, exist_ok=True)
    try:
        prev = json.load(open(LATEST, encoding="utf-8"))
    except (OSError, ValueError):
        prev = {}
    ver = int(prev.get("version", 0)) + 1
    # Kuoyi 2026-12-09: one number for the pack and the JKP build mark.
    # The JKP README build mark (README_JKPnnn.vMMM.txt) is chosen as the next
    # pack number, so the pack never lags behind it.
    try:
        marks = [int(m.group(1)) for n in os.listdir(os.path.join(ROOT, "lib_release"))
                 for m in [re.fullmatch(r"README_JKP\d+\.v(\d+)\.txt", n, re.I)] if m]
        if marks:
            ver = max(ver, max(marks))
    except OSError:
        pass
    tag = f"v{ver:03d}"
    name = f"FA_JKP.{tag}.zip"

    jkp, jkp_files = newest_jkp()
    exe = fa_exe()
    faex = open(faex_exe, "rb").read()
    cfg = open(os.path.join(ROOT, "download", "FAex_Config.txt"), "rb").read()
    faex_py = open(os.path.join(ROOT, "download", "FAex.py"), "rb").read()
    logger = open(logger_exe, "rb").read() if logger_exe else None
    faexlog = open(faexlog_exe, "rb").read() if faexlog_exe else None
    logger_py = open(os.path.join(ROOT, "tools", "falogger.py"), "rb").read()
    faexlog_py = open(os.path.join(ROOT, "download", "FAexLog.py"), "rb").read()
    today = datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%d")

    lib_names = [os.path.basename(p) for p in jkp_files]
    readme = f"""FAshion download pack {tag}  ({today})
==================================================

  {chr(10).join('  ' + n for n in lib_names).strip()}
  FA.EXE            current FAshion build (md5 {md5(exe)})
  FAex.exe          launcher: high resolution, centered large HUD, hit box scale
  FAex_Config.txt   launcher settings, set for 1920x1080
  falogger.exe      flight recorder: one flight_*.bin per mission,
                    play it back at https://kuoyichen.github.io/FAoutput/tools/fa_replay.html
  FAexLog.exe       one click: starts falogger.exe's recorder first, then the game through FAex
  FAex.py, falogger.py, FAexLog.py
                    Python sources of the three exes (python FAexLog.py runs the same thing)

INSTALL
1. Remove older JKP / JKPFA LIBs from the FA folder (see README_JKP{jkp}).
2. Copy everything in this zip into the Fighters Anthology folder
   (back up your old FA.EXE first).
3. In FA's sim options pick 1024x768, then start the game with FAex.exe
   (or FAexLog.exe to record the flight at the same time).
   Another screen size: edit resolutionWidth / resolutionHeight in
   FAex_Config.txt (e.g. 1280 x 1024).

https://fashion-hawke.vercel.app/

FAshion 下載包 {tag}
安裝：先移除舊的 JKP / JKPFA LIB，把本 ZIP 內所有檔案複製到 FA 資料夾
（先備份舊的 FA.EXE），在 FA 模擬選項選 1024x768，再用 FAex.exe 啟動遊戲。
其他解析度：修改 FAex_Config.txt 的 resolutionWidth / resolutionHeight。
要同時錄飛行記錄：改用 FAexLog.exe 啟動（先開記錄器再開遊戲）；每場任務存一個 flight_*.bin，
到 https://kuoyichen.github.io/FAoutput/tools/fa_replay.html 重播。
FAex.py、falogger.py、FAexLog.py 是這三個 exe 的 Python 原始檔。
"""
    path = os.path.join(out_dir, name)
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as z:
        for p in jkp_files:
            z.write(p, os.path.basename(p))
        z.writestr("FA.EXE", exe)
        z.writestr("FAex.exe", faex)
        z.writestr("FAex_Config.txt", cfg)
        if logger:
            z.writestr("falogger.exe", logger)
        if faexlog:
            z.writestr("FAexLog.exe", faexlog)
        z.writestr("FAex.py", faex_py)
        z.writestr("falogger.py", logger_py)
        z.writestr("FAexLog.py", faexlog_py)
        z.writestr(f"README_FA_JKP.{tag}.txt", readme.replace("\n", "\r\n"))

    info = {
        "version": ver,
        "tag": tag,
        "file": name,
        "url": f"https://github.com/{REPO}/releases/download/fa-pack-{tag}/{name}",
        "built": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "size": os.path.getsize(path),
        "jkp": f"JKP{jkp}",
        "jkp_files": lib_names,
        "fa_exe_md5": md5(exe),
        "faex_py_md5": md5(faex_py),
        "config_md5": md5(cfg),
        "falogger_py_md5": md5(logger_py) if logger else None,
        "faexlog_py_md5": md5(open(os.path.join(ROOT, "download", "FAexLog.py"), "rb").read()) if faexlog else None,
    }
    with open(LATEST, "w", encoding="utf-8", newline="\n") as f:
        json.dump(info, f, indent=1)
        f.write("\n")
    print(json.dumps(info, indent=1))
    gh_out = os.environ.get("GITHUB_OUTPUT")
    if gh_out:
        with open(gh_out, "a") as f:
            f.write(f"tag={tag}\nfile={name}\npath={path}\n")


if __name__ == "__main__":
    main()

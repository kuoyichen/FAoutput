"""FAexLog: start the FAlogger flight recorder, then launch FA.EXE through FAex.

Double-click FAexLog.exe (or run `python FAexLog.py`) in the Fighters Anthology folder instead of
starting falogger.exe and FAex.exe one after the other. It
  1. starts the recorder first, in its own window (this program again with --logger = tools/falogger.py
     flight mode: one flight_DATE_TIME.bin per mission) and waits until it is waiting for FA.EXE,
  2. then runs FAex (download/FAex.py): checks FA.EXE, applies the FAex_Config.txt patches and starts
     the game; this window then closes,
  3. the recorder window closes by itself when the game exits.

Needs FAex.py and falogger.py next to this file (or in ../tools for the repo layout). The
download pack's FAexLog.exe has both built in:
  pyinstaller --onefile --console --name FAexLog --paths download --paths tools download/FAexLog.py
"""
import os
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(sys.argv[0]))
for p in (HERE, os.path.dirname(os.path.abspath(__file__)),
          os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")):
    if p not in sys.path:
        sys.path.append(p)

CREATE_NEW_CONSOLE = 0x00000010
READY = "FAexLog_logger.ready"      # the logger writes this once it is running and waiting for FA.EXE


def run_logger():
    """Child mode (FAexLog --logger): the recorder in its own window, exactly like falogger.exe."""
    import falogger
    os.chdir(HERE)
    try:
        open(READY, "w").close()
    except OSError:
        pass
    sys.argv = [sys.argv[0], "flight"]
    try:
        falogger.main()
    except KeyboardInterrupt:
        pass


def main():
    os.chdir(HERE)                     # recordings and FA.EXE live in the game folder
    if getattr(sys, "frozen", False):
        cmd = [sys.executable, "--logger"]
    else:
        cmd = [sys.executable, os.path.abspath(__file__), "--logger"]
    try:
        os.remove(READY)
    except OSError:
        pass
    print("[*] FAexLog: 1/2 starting FAlogger (own window, waits for FA.EXE)")
    subprocess.Popen(cmd, creationflags=CREATE_NEW_CONSOLE, cwd=HERE)
    t0 = time.time()
    while not os.path.exists(READY) and time.time() - t0 < 15:
        time.sleep(0.2)
    time.sleep(1.0)                    # let it reach "Waiting for FA.EXE to start..."
    try:
        os.remove(READY)
    except OSError:
        pass
    print("[*] FAexLog: 2/2 launching FA.EXE through FAex")
    import FAex
    FAex.main()                        # exits (with a message box) if FA.EXE / config / CRC is wrong


if __name__ == "__main__":
    if "--logger" in sys.argv[1:]:
        run_logger()
    else:
        main()

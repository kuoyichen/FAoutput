"""FAexLog: start the FAlogger flight recorder, then launch FA.EXE through FAex.

Double-click FAexLog.exe (or run `python FAexLog.py`) in the Fighters Anthology folder instead of
starting falogger.exe and FAex.exe one after the other. It
  1. starts the recorder (tools/falogger.py, flight mode: one flight_DATE_TIME.bin per mission),
     which waits for FA.EXE,
  2. runs FAex (download/FAex.py): checks FA.EXE, applies the FAex_Config.txt patches and starts
     the game,
  3. keeps recording until the game closes, then exits by itself (no window left open).

Needs FAex.py and falogger.py next to this file (or in ../tools for the repo layout). The
download pack's FAexLog.exe has both built in:
  pyinstaller --onefile --console --name FAexLog --paths download --paths tools download/FAexLog.py
"""
import os
import sys
import threading
import time

HERE = os.path.dirname(os.path.abspath(sys.argv[0]))
for p in (HERE, os.path.dirname(os.path.abspath(__file__)),
          os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "tools")):
    if p not in sys.path:
        sys.path.append(p)

import falogger  # noqa: E402
import FAex      # noqa: E402

HZ = 10


def logger():
    try:
        h = falogger.attach()          # waits until FA.EXE is running
        falogger.cmd_flight(h, HZ, None)
    except SystemExit as e:
        print(f"[logger] stopped: {e}")
    except Exception as e:             # never take the game down with the recorder
        print(f"[logger] error: {e!r}")


def main():
    os.chdir(HERE)                     # recordings and FA.EXE live in the game folder
    print("[*] FAexLog: starting the flight recorder")
    t = threading.Thread(target=logger, name="falogger", daemon=True)
    t.start()
    time.sleep(0.3)
    print("[*] FAexLog: launching FA.EXE through FAex")
    FAex.main()                        # exits (with a message box) if FA.EXE / config / CRC is wrong
    try:
        while t.is_alive():            # recorder ends when FA.EXE exits
            t.join(0.5)
    except KeyboardInterrupt:
        pass
    print("[*] FAexLog: game closed, recordings saved")


if __name__ == "__main__":
    main()

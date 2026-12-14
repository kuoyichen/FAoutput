#!/usr/bin/env python3
"""ww2_loadout_pics.py [outDir=PIC]: loadout-screen pictures for the WWII JTs (Kuoyi 2026-12-14).

FA's weapon loadout screen shows $<JT file base>.PIC (factory FA_1.LIB: $LAU10.PIC, $T12_4.PIC, ...). New JTs have
none, so the screen shows no picture.  Kuoyi chose to BORROW factory pictures:
  rockets (tools/ww2_rockets.cjs)  -> $LAU10.PIC
  MK13 torpedo                     -> $MK46.PIC   (Kuoyi 2026-12-14; not factory: from lib_release/JKP601_E.LIB)
  machine-gun JTs (ww2_guns.cjs)   -> $T12_4.PIC
  cannon JTs                       -> $20MM_4.PIC
The JKP601 set (lib_release/JKP601_E.LIB) is unpacked after FA_1, so where JKP has its own version of a picture
($LAU10, $T12_4) that one is borrowed: it is what the game shows with JKP installed.
"""
import os, subprocess, sys, tempfile, shutil
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, 'PIC'))
MG = ['MG17X2', 'MG17X4', 'MG15X1', 'BR303X2', 'BR303X4', 'M1919X1', 'M1919X2', 'T97X2', 'T92X1', 'SHKASX2',
      'M2_50X1', 'M2_50X2', 'M2_50X4', 'M2_50X6', 'M2_50X8', 'MG131X2', 'UBSX1',
      'BR303X6', 'BR303X8', 'BR303X12', 'UBSX2', 'HO103X2', 'HO103X4', 'MG81X1', 'MG81X2', 'MG131X1']  # + batch 2
CANNON = ['MG151X1', 'MG151X2', 'MG151X4', 'MGFFX2', 'HISPX1', 'HISPX2', 'HISPX4', 'T99X1', 'T99X2', 'MK108X2',
          'MK108X4', 'M4_37X1',
          'SHVAKX1', 'SHVAKX2', 'VYA23X2', 'HO5X2', 'HO203X1', 'T992X2', 'T992X4', 'T5_30X4', 'MGFFX1', 'MK103X1']  # + batch 2
MAP = {**{n: 'LAU10' for n in ['HVAR', 'RP3', 'RS82', 'R4M']}, 'MK13': 'MK46',
       **{n: 'T12_4' for n in MG}, **{n: '20MM_4' for n in CANNON}}
tmp = tempfile.mkdtemp()
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'falib.py'), 'unpack',
                os.path.join(ROOT, 'Lib_factory', 'FA_1.LIB'), tmp], check=True, stdout=subprocess.DEVNULL)
subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'falib.py'), 'unpack',
                os.path.join(ROOT, 'lib_release', 'JKP601_E.LIB'), tmp], check=True, stdout=subprocess.DEVNULL)
os.makedirs(out, exist_ok=True)
for new, src in MAP.items():
    shutil.copyfile(os.path.join(tmp, '$%s.PIC' % src), os.path.join(out, '$%s.PIC' % new))
shutil.rmtree(tmp)
print('%d loadout pictures -> %s' % (len(MAP), out))

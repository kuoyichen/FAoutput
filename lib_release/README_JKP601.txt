JKP 601  -  library for Jane's Fighters Anthology            (2026-12-08)
=========================================================================

JKP continues JKPFA, the library created by Zephyr (jkpete106@yahoo.com),
versions 4.55 to 5.3 beta. JKP keeps his name and grows from there.
Thank you, Zephyr.

Page with what is new, the new shapes in 3D, and the download:
  https://fashion-hawke.vercel.app/tools/jkp601.html


INSTALL
-------
1. Keep the factory LIBs in your FA folder: FA_1.LIB, FA_2.LIB, FA_4B.LIB,
   FA_4D.LIB (and _HUD.LIB if you have it).
2. Remove every older JKPFA / JKP LIB, for example JKP600_*.LIB,
   FA_JKPFA54_*.LIB, FA_JKPFA_B.LIB, _MAP.LIB, _MUSIC.LIB.
   Old and new copies must not be loaded together.
3. Copy the 9 JKP601_*.LIB files into the FA folder.


WHAT IS IN EACH LIB
-------------------
JKP601_A.LIB  aircraft: flight data (PT), ECM, seekers (SEE), HUD   433 files
JKP601_B.LIB  ground units and ships (NT), objects (OT)              296 files
JKP601_C.LIB  weapons (JT) and fuel tanks (GAS)                      180 files
JKP601_D.LIB  3D shapes (SH)                                         216 files
JKP601_E.LIB  pictures and textures (PIC), nose art                  382 files
JKP601_F.LIB  sound effects                                           30 files
JKP601_H.LIB  HUD: F6F Hellcat cockpit (F6F.HUD, ~F6FS.PIC)  NEW       2 files
JKP601_M.LIB  maps (MM, T2)                                           20 files
JKP601_S.LIB  music                                                   24 files
                                                               1,583 files


NEW IN JKP 601 (compared with JKP 600): 67 new files, 56 updated files, 5 removed
-----------------------------------------------------------------------
New aircraft
  F-22A Raptor (production shape F22.SH), YF-23, F-35A / F-35B (STOVL) /
  F-35C, F/A-18E "Maverick" livery (F18M), F6F-5 Hellcat with its own HUD,
  KC-10 Extender tanker, SR-71 Blackbird, Space Shuttle, Su-30MKM,
  Su-57 camo (SU57A), Su-35 / Su-35B shapes, E-2C Hawkeye (real size),
  new F-14 wrecks (F14_A..D).
Updated aircraft
  F-14 family (F14, F14B, F14J, F14S, F14W, FIR, FBC): 72/76 deg sweep,
  moving tails; F/A-18 family (F18, C, E, F, G, T, U) and their PTs;
  ATF, F-5E (F5EV), Su-27F/G, Su-35C/G, PAKFA, U-2, AC-47, KC-130 / KC-135 PT.
New ships
  Arleigh Burke Flight III (ARLE.NT / ARLE.SH), HMS Queen Elizabeth, HMS Invincible, JS Kaga,
  USS Essex (CV-9).
Updated ships
  Admiral Kuznetsov (angled deck, ski jump).
Removed
  ASTOVL.PT, ASTOVLF.PT, ASTOVLV.PT and F22N.PT (an old F-35C stand-in):
  use F35A.PT, F35B.PT, F35C.PT; the game falls back to its own factory files. ARLEIGHB.NT (old Arleigh
  Burke; the new one is ARLE.NT).
Other
  NOSE18.PIC nose art with a clean background, AA-10C (AA10C.JT).

Full list of new and updated files: see the page above.


VERSION NUMBERS
---------------
Every build gets the next number: JKP600, JKP601, JKP602 ... JKP699, JKP700.
A higher number is always newer. Install only one JKP version at a time.


IF A FILE OF YOURS DOES NOT SHOW UP
-----------------------------------
For a file that exists in several places, FA uses the copy whose file
(LIB or loose file in the FA folder) has the newest date. A loose file
you edited after installing JKP wins over the copy in JKP.


FOR LIB MAKERS
--------------
Rules every LIB must follow, and a LIB checker:
  https://fashion-hawke.vercel.app/tools/lib_release.html
Built with falib: https://github.com/kuoyichen/FAoutput (tools/falib.py)


Fighters Anthology is a trademark of Electronic Arts. Fan project by hawke.

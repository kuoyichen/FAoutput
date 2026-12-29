# F16D / F16I / F16CC loadouts (2026-12-29, sc6)

Kuoyi asked for a centreline tank only (the station still allows heavy bombs up to 2,700 lb), no wing tanks, AIM-9X and
AIM-120D (MK12.JT) air-to-air, and a different ground-attack role on each aircraft. Hardpoint max weight = 2 x store + 200.

| PT | inner wing hp4 | mid wing hp5 | outer hp6 | tip hp7 | centre hp3 | pod hp9 |
|---|---|---|---|---|---|---|
| F16D (strike + SEAD) | GBU-31 JDAM (GBU29.JT) | AGM-88C HARM | AIM-9X | AIM-120D | F350 tank | EM Attack |
| F16I (laser deep strike) | GBU-24 Paveway III (PAVEWA3.JT) | AGM-65G Maverick | AIM-9X | AIM-120D | F350 tank | EM Attack |
| F16CC (anti-ship + cluster) | AGM-84D Harpoon | CBU-97 SFW (CBU89.JT) | AIM-9X | AIM-120D | F350 tank | EM Attack |

Hardpoints 3, 4 and 5 (the ones that can carry bombs) sit 3 units lower in the PT than where the SH draws them (up -17 / -10 / -10), so released stores clear the fuselage (Kuoyi 2026-12-29). maxWt raised by the hardpoint weight increase. All pass `tools/pt_envfix.py check`.

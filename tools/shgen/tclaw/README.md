# TCS Tiger's Claw CV-07 (flying carrier)

Kuoyi 2026-12-22: Wing Commander's Tiger's Claw as an aircraft (PT) that takes off from a runway, flies, and lets
other planes land on it, ride it and launch from it. All-new model; wires/JBD/carrier F2 boxes borrowed from CVN68.

`sh tc_make.sh OUTDIR` builds everything:

| file | from |
|---|---|
| `_TCLAW.PIC`, `_TCLAW_A.PIC` (burnt) | `tc_pic.py` |
| `TCLAW.SH` | `tc_build.py` (WASP container, 3 LODs, F2 carrier table) + `tc_wires.py` (ship_wires + `tc_jbd.py`) |
| `TCLAW_A..D.SH` | `TC_WRECK=A..D tc_build.py` (A+B / C+D pieces) |
| `TCLAW_S.SH` | `ww2auto/shadow_sh.py --shift 10` |
| `TCLAW.PT` | `tc_pt.py` from KC135.PT (flags $cebf3, bridge eye) |

Needs the test EXE `FA_BIG/fa_flying_carrier.py` (FC1, on FA_HJ21): a PT with type flag 0x8000 becomes a carrier
(registry, riders carried every frame, deck-relative speed, own ship drawn in the bridge view).
Checks: `tc_jbd_emu.py TCLAW.SH [hdg pitch roll] FA.EXE`, `FA_BIG/fa_flying_carrier_emu.py FA_FC1.EXE`.

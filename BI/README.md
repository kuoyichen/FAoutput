# BI/ — Fighters Anthology AI programs

Copied from `SH\AI` on Kuoyi's PC (2026-11-26).

- `*.AI` — AI program source (plain text script, CRLF): `if do_attack goto attack`, labels, `exit`, etc.
- `*.BI` — the compiled form of the same program (32-bit PE / DOSX module with `.idata` and `.reloc`, maneuver names in English/German/French). This is what FA loads.

| Pair | Used for (from header comments) |
|------|----------------------------------|
| F | generic fighter |
| F117 | fighter program for the F-117; ground attack is a straight high pass instead of pop-up/dive-bomb (header still says f.ai) |
| MOTH | giant moth (the monster in the Fighters Anthology bonus missions) |
| B | bomber |
| AC130 | AC-130 gunship |
| H | helicopter |
| HYDRO | hydrofoil boat |
| LARGE | large non-bomber planes: transport, AWACS |
| LINER | airliner |
| FWW2BZ | boom & zoom AI for German WWII jets (2026-12-19/20, v15, MK 108 30 mm lead): vs bombers dive 45°+ with gun lead (head-on 550 ft ahead, from behind d²/38000 ft above), extend out of the bomber's guns, zoom climb (`%e` = phase); vs fighters 100% stock f.ai. Used by PT/ME262.PT and PT/ME163.PT |
| FWW2BZF | FWW2BZ for fast guns (MG 151/20 etc., 1575-1778 ft/s): same boom & zoom vs bombers, lead head-on 320 ft ahead, from behind d²/80000 ft above (cap 600), from `tools/bz_lead.py` (lead from muzzle speed, fitted to the MK 108 and MG 151 in-game calibrations). vs fighters 100% stock f.ai. Used by BF109F4 BF109G FW190A FW190D HE162 ME110 DO335 KI44 J2M KI45 J7W1 TYPH |
| FWW2BZU | FWW2BZ for US .50 cal / Hispano (1958-1980 ft/s): head-on lead 170 ft (replay-calibrated), from behind d²/99000 ft above (cap 500). vs fighters 100% stock f.ai. Used by P47 P38 F4U F6F P51D |
| FWW2BZK | FWW2BZF for the MiG-15bis vs B-29 (N-37/NR-23 1550 ft/s, fire from far): lead grows with range, d/6 ft ahead (min 320, cap 1500) on all aspects, from behind also d²/80000 above (cap 600). vs fighters 100% stock f.ai. Used by MIG15BIS. Goes with JT/C_40.JT (N-37) tMax 0.8 nm so it holds fire until ~4,900 ft. |

`.gitattributes` marks `BI/**` as binary so the CRLF text and compiled files are stored byte-for-byte.

## Compiling

`python3 tools/aic.py BI/F.AI` rebuilds `BI/F.BI`. All 9 sources compile to the shipped .BI files byte-for-byte (only the build timestamp differs). The format and the language are described in `skill/FA_AI_BI.MD`.

# HMS Invincible R05 (INVINC.SH) generator

WASP.SH container, same pipeline as the Essex CV-9 build (essex_build.py, essex_pic.py copied here).

```
python3 inv_pic.py ../../../PIC/_TICON.PIC _INVINC.PIC [pic.png]      # any 256x256 FA PIC as header template
python3 inv_build.py ../../../SH/WASP.SH INVINC.SH
python3 inv_nt.py ../../../NT/INVN.NT INVN.NT                          # shape -> invinc.SH, gun hardpoints moved
python3 inv_preview.py INVINC.SH _INVINC.PIC preview.png
python3 inv_overlay.py INVINC.SH ../../../SH/INVN.SH reference_3view.png overlay.png
```

Scale: 209 m long, vu = 0.4 m, 1.204 vu per 3-view pixel (shipbucket 514 px image). Waterline = top of the
red anti-fouling. Ski-jump ramp and why FA lifts but does not pitch the aircraft: skill/FA_ski_jump.MD.
Ski-jump kick x86 (INVINC_2+): inv_skijump.py, unicorn check emu_ski.py. Wreck: INVINC_A.SH = copy of SH/INVN_A.SH.

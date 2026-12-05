# FA.EXE catapult launch and "Cat failure, EJECT!"

Static analysis of FA.EXE (base 0x400000), 2026-12-02. Read-only, no patch.

## The message

- String `Cat failure, EJECT!` at VA 0x4FD56C, sound `^CATFAIL` at 0x4FD560.
- Both sit in the carrier radio table entry at 0x4FF880 (pairs text, sound; table starts 0x4FF580).
  Neighbours: 0x4FF878 `Cat one!` / `^CATONE`, 0x4FF870 `Stand by`, 0x4FF868 `Ready on the cat`.
- Spoken by the carrier radio function 0x48F8xx, jump table on aircraft state byte 0x50CF63
  (obj+0xE3). State 9 (catapult stroke) at 0x48F9FA, once per launch (obj+0x12E bit 8):

```
48fa11 mov ecx,[0x50cfef]      ; aircraft flags (obj+0x16F)
48fa17 test ch,0x40            ; bit 0x4000 = cat failure
48fa1a mov ecx,0x4ff880        ; "Cat failure, EJECT!"
48fa1f jne 48fa26
48fa21 mov ecx,0x4ff878        ; "Cat one!"
48fa26 call 0x48d420           ; radio say
```

## When it fails (decided at the start of the stroke)

Carrier take-off script 0x4BADB0 registers 0x4BC120 as the callback that starts the stroke
(at 0x4BBAD0). 0x4BC120:

```
4bc14c call 0x433680           ; play &CATPULT.5K
4bc151 mov al,[0x50ce90]       ; obj+0x10
4bc156 test al,0x80            ; human-flown aircraft only
4bc15a mov ecx,1
4bc15f call 0x4561a0           ; random(100) < 1
4bc168 or  [0x50cfef],0x4000   ; set cat-failure flag   (else: clear it, 4bc181)
4bc17c state = 9
```

- Chance: **1 % per catapult launch** (0x4561A0 = `rand(100) < n`, n = 1; RNG 0x4561D0 is
  the Park-Miller minimal standard generator).
- Only aircraft with obj+0x10 bit 0x80 (flown by a human; low 7 bits = machine id 0x4EB608).
  AI aircraft never get a cat failure.
- No other condition: weight, throttle, afterburner, damage, carrier type, difficulty do not matter.
- The flag is re-rolled on every launch (cleared at 0x4BC181 when the roll passes).

## What a failure does

- Stroke end callback 0x4BC1A0: if flag set, play `&GRIND.11K` (0x4F3D50), then state 0x12.
- 0x49F840 (per-frame, own aircraft): normal stroke in state 9 adds carrier accel
  (+0xFF = 150 ft/s^2) to speed 0x50CEB4, kept between +0xFB = 50 ft/s and +0x103 = 293 ft/s
  (carrier struct 0x50CA98 defaults). With the failure flag:
  - out of state 9 and still on deck (0x571420 = 0x411910 on-ground) → speed forced to
    0x4900 = 73 ft/s (~43 kt);
  - in states 0x11/0x12 → speed capped at +0xFB = 50 ft/s (~30 kt).
- 0x4165C8: on ground with the flag → physics accumulators 0x5451E8/EC/200 zeroed.
- 0x4166C2: in states 0x11/0x12 with the flag → speed capped again at carrier +0xFB.
- Result: the jet dribbles off the bow at ~30-40 kt and goes into the sea. Eject.

Related: carrier state machine notes in project memory (fa-carrier-autoland), player flags
0x50CFEF (gear 0x40, brake 0x80, flaps 0x100, hook 0x400).

## Why a jet with a high stall speed flies straight after the shot (2026-12-05)

Question from Kuoyi: stock F/A-18 (PT 1G envelope min 110) can be flown right after
leaving the deck; the modified F-14 (1G envelope min raised to 270) flies straight
ahead for a while before the stick works.

During the launch the player's jet is flown by the carrier autopilot (flag 0x1000 +
0x2000 in 0x50CFEF, states 1..0x12 cannot be cancelled: 0x49F7E0 returns 0, and
0x416653 skips the normal flight model 0x47B020). Control comes back only when the
take-off script's last callback 0x4BC1A0 runs 0x416490 (clears 0x2000, autopilot off)
and sets state 0x12.

State 9 (catapult) handler 0x4BBADF queues two autopilot commands:

```
4bbb12 call 0x477d10        ; Vs = 1G envelope min at current altitude (obj+0x23F, set in 0x452140; x0.75 with flaps)
4bbb17 add  eax,0x64        ; Vs + 100 fps
cmd 1: hold carrier heading, wings level; end when speed >= Vs+100 (cond type 3)
       OR after 4 s (cond type 8, set at 4bbb54)
cmd 2: hold heading, level, 3 s (type 8, value 3)
callback 0x4BC1A0 -> autopilot off, state 0x12
```

End-condition evaluator 0x4382D7: type 3 = speed 0x50CEB4 (fps), type 7/8 = clock
0x5528C8 (1/4 s; type 8 value is seconds, x4). Cond 0x10 = "value <= current".

In state 9 0x49F840 adds the carrier accel (+0xFF = 150 ft/s^2) and clamps speed to
[+0xFB = 50, +0x103 = 293 fps]. These carrier values are static EXE data
(0x50CA98 + offset), not from any NT/PT file.

So the stroke can only end on speed if **Vs + 100 <= 293, i.e. Vs <= 193 fps**.
- F/A-18: Vs 110 -> target 210 fps, reached ~1.1 s into the stroke (~140 ft), then the
  3 s hold. Hand-over ~4 s after the shot.
- F-14 with Vs 270: target 370 fps can never be reached (capped at 293), so the stroke
  runs the full 4 s timeout (~950 ft), then the 3 s hold: ~7 s locked, ~3 s and ~900 ft
  more straight flight than the F/A-18.

PT units: envelope speeds are fps (270 = ~160 kt).

PT-only fixes (no EXE patch):
- 1G envelope sea-level min <= 193 fps: stroke ends on speed (but landing feel is gone,
  the deck is at sea level too).
- 1G envelope sea-level min <= 256 and launch with flaps down: flaps make Vs x0.75
  (<= 192), so the stroke ends on speed; clean Vs stays ~256 fps (~152 kt). Needs an in-game test.
EXE-only levers (not applied, ask Kuoyi first): `add eax,0x64` at 0x4BBB17 (margin),
`push 4` at 0x4BBB54 (timeout), `push 3` in cmd 2 at 0x4BBB6E (hold), cap at 0x50CB9B.

Release #22 (2026-12-06, tools/catapult.html): Kuoyi chose the EXE timer patch, 1 s
(`FA_BIG/fa_cat_timeout.py`, file offset 0xBAF55 04 -> 01, CRC 7EE82875 kept). The
catapult keeps accelerating through the 3 s hold, so the F-14 is still released at
293 fps; hand-over ~4 s after the shot, same as the F/A-18. The same FA.EXE
(FA_BIG + realistic gun hit box + 1 s timer) is in FA_BIG/FA_BIG.ZIP,
release/catapult/FA_catapult.zip and release/hitbox_scale/FAex_hitbox.zip.

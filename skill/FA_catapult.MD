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

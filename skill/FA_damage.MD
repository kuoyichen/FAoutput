# FA.EXE player damage, engine power loss and carried-over airframe damage

Static analysis of FA.EXE (base 0x400000), 2026-12-03. Read-only, no patch.
See also skill/FA_catapult.MD (the 1 % random catapult failure).

## Max throttle cap

0x451A60 (called whenever throttle 0x50D072 is set, e.g. 0x451B13 and 0x47A7FC):

```
451a61 mov al,[0x50ce90]      ; obj+0x10, bit 0x80 = human-flown
451a6b test al,0x80
451a71 mov al,[0x52254a]      ; engine power loss %
451a76 esi = 100 - al          ; max throttle
451ac1..451acc if throttle > esi -> throttle = esi
```

So **max throttle = 100 - byte 0x52254A**. 0x52254A = 50 gives the "throttle stuck at 50 %" effect.
Also forced to 0 when out of fuel, and while 0x5528E0 (seconds) < 0x522506 (engine cut timer,
0x410F7B).

## Player damage state block 0x5224C8 (0x8B bytes)

Selected fields (byte unless noted):
- 0x5224D5 compressor damaged, 0x5224D9/0x5224DA/0x5224DD other engine damage flags
- 0x522500 engine temperature 0..100, 0x522501 temperature rise per second
- 0x522502 afterburner disabled flag (set when any engine damage flag or temp >= 90)
- 0x522506 word: engine cut until this second (throttle forced 0)
- 0x522536 hydraulic fluid, 0x522537 oil, 0x522538/39 their loss per second
- 0x52254A engine power loss % (max throttle = 100 - this)
- Message table 0x4ECA60 (index*4 -> text), shown by 0x4113A0.

## What raises 0x52254A

Helper 0x4106C0: `min(cur + add, 100)`.
- Engine hit cases in the hit handler 0x40FE..0x4105:
  - 0x40FEC5: +100 (engine destroyed).
  - 0x40FF17: +10..29 (rand 20 + 10); halved with 50 % chance if the plane has more than one
    engine (0x50D3B4 > 1).
  - 0x40FF7F: +100, or +50 with 50 % chance on a multi-engine plane.
- Per-second engine update 0x4108B0 (player only, runs when the second counter changes):
  - Compressor damaged and throttle > 25 %: **2 % chance per second** (0x410A2E rand(100) < 2)
    of "COMPRESSOR FAILURE", +100.
  - Temperature: +0x522501 per second while throttle > 0 (oil pump hit = 4, out of oil = 8),
    or +4 when 0x5224DA and throttle > 25 %, else -1. At 50 "ENGINE OVERHEATING";
    at 100 -> power loss +100, 0x411330(10..19) (looks like an engine-cut timer, not verified), "ENGINE ON FIRE".

No spontaneous failure was found in this code: every engine failure starts from a hit.
The catapult roll (0x4BC120) is the only unprovoked random failure found so far.

## Damage carried over between missions (airframe records)

- Records at 0x4F9968, stride 0xBC; current airframe index 0x4F6A08 (-1 = none).
- Mission start 0x40F7DA: if 0x4FB1B8 is set (looks like campaign / squadron mode) and
  0x4F6A08 != -1, copy record +0x36 (0x2D bytes) into 0x5224CE.. and set:
  record +0xB2 -> 0x52254A (engine power loss), +0xA0/+0xA1 -> hydraulic/oil loss rates,
  +0x6A -> afterburner disabled, +0xB0 -> 0x522548, words +0x7E.. -> control limits.
- Mission end 0x481531: if the airframe was lost (0x54E538) the record is zeroed; otherwise
  the whole damage block 0x5224C8 (0x8B bytes) is saved to record +0x30, and record word +0x2E
  gets a damage % (capped 100).
- So a damaged jet flown home keeps its damage: the next mission in the same airframe can start
  with a throttle cap (e.g. 50 %), no afterburner, leaking oil, etc.
- Chosen at aircraft selection 0x455875 (from a per-airframe list) when 0x4FB1B8 is set.

The .M mission text has no damage or throttle command (command list near file 0xFA54B:
historicalera ... fuel, hardpoint, npcflags, code, ...). Found ways to get a throttle cap: the
carried-over airframe record, or engine damage in flight. The `code` command (.MC mission script)
was not checked.

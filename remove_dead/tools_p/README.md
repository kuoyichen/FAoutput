# remove_dead/tools_p: dead-byte removal for ww2auto SHs (2026-12-23)

Copy of `remove_dead/tools` patched for the ww2auto WWII SHs (twisted-face fix on full 65,024 B files):

- `shreach.py`: knows op `70 00` (2-byte pad before E2).
- `shcompact.py`: bytes that only the emulator walk reaches (x86 returning into code) are kept live instead of asserting.
- `bis_flowdump.py IN.SH OUT.SH`: compacts, then bisects the holes and drops every hole whose removal changes the
  flowdump draw lists in parked / flight / flaps / player x 6 views. Needed because `verify.py`'s emulator never sets
  the flap variables: on MOSQ, P38, HE219 and LANCA the "dead" spans were flap faces. `KEEP=hex,hex` keeps the holes
  at those CODE offsets (e.g. an x86 return target that verify.py reports as `HOLE`).

Then `tools/shgen/sh_crashfix_emu.py OUT.SH FIXED.SH --e2` uses the freed room.

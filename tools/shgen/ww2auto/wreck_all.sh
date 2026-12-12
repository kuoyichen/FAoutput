#!/bin/bash
# wreck_all.sh NAME...: wreck.py (A..D + _NAMEW.PIC) with KFUS fallback, emulator crash fix, previews
H=/home/user/FAoutput/tools/shgen/ww2auto; O=${WOUT:-/mnt/project-files/ww2auto/wreck}
for N in "$@"; do
  [ -f $O/$N/p_D.png ] && { echo "$N done before"; continue; }
  T=/tmp/wr/$N; mkdir -p $T $O/$N; ok=0
  for d in 0 2 4 6 L; do
    if [ $d = L ]; then export WW2_KFUS=6 WW2_WRECK_LITE=1; elif [ $d = 0 ]; then unset WW2_KFUS; else export WW2_KFUS=$d; fi
    python3 $H/wreck.py $H/specs/$N.py $T > $T/build.log 2>&1 && { ok=1; break; }
  done
  unset WW2_KFUS WW2_WRECK_LITE
  [ $ok = 1 ] || { echo "$N WRECK FAIL $(tail -1 $T/build.log)"; continue; }
  cp $T/_${N}W.PIC $O/$N/
  for k in A B C D; do
    python3 $H/../sh_crashfix_emu.py $T/${N}_$k.SH $O/$N/${N}_$k.SH --e2 --fast > $T/fix_$k.log 2>&1 || cp $T/${N}_$k.SH $O/$N/${N}_$k.SH
    python3 $H/preview.py $O/$N/${N}_$k.SH $O/$N/_${N}W.PIC $O/$N/p_$k.png flight > /dev/null 2>&1
  done
  echo "$N KFUS-$d $(grep -E "^$N [ABCD]" $T/build.log | cut -c1-90 | tr '\n' ';') sizes $(stat -c %s $O/$N/${N}_?.SH | tr '\n' ' ') fix: $(for k in A B C D; do tail -1 $T/fix_$k.log | cut -c1-60; done | tr '\n' '|')"
done

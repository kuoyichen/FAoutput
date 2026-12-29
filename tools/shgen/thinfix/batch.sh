# usage: sh batch.sh OUTDIR NAME...   (run from anywhere; reads repo SH/<NAME>.SH, PT/<NAME>.PT)
set -u
H=$(cd "$(dirname "$0")" && pwd); R=$(cd "$H/../../.." && pwd); O=$1; shift; mkdir -p "$O"
for n in "$@"; do
  extra=""; [ "$n" = F18M ] && extra="--fallmask 0x0f"     # F18M: fall table overlapped live x86 (see README)
  OUT=$O/$n.json node "$H/thinscan.cjs" "$R/SH/$n.SH" > /dev/null
  python3 "$H/thinfix.py" "$R/SH/$n.SH" "$O/${n}_T1.SH" "$O/$n.json" $extra 2>&1 | tail -1
  [ -f "$O/${n}_T1.SH" ] || { echo "$n FAILED"; continue; }
  node "$H/verify.cjs" "$R/SH/$n.SH" "$O/${n}_T1.SH" "$O/$n.json" | tail -1
  OUT=$O/$n.after.json node "$H/thinscan.cjs" "$O/${n}_T1.SH" | sed 's/^/  after: /'
  pt=$R/PT/$n.PT; [ -f "$pt" ] && P="--pt $pt" || P=""
  python3 "$R/tools/fa_render/fa_render.py" "$O/${n}_T1.SH" "$O/${n}_diff.png" --diff "$R/SH/$n.SH" $P --sheet > "$O/$n.render.txt" 2>&1
  echo "  fa_render exit $?"
done

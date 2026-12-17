#!/bin/bash
# render every scene of the Korean War trailer to /tmp/kfilm/<scene>/ at 1080p30 (needs: python3 -m http.server 8765 in the repo root)
cd "$(dirname "$0")"
for sc in ${SCENES:-title invasion inchon tf77 mig alley f84 finale}; do
  rm -rf /tmp/kfilm/$sc; timeout 3000 node render.cjs $sc /tmp/kfilm/$sc 30 1920 1080 2>&1 | grep -v "^    at\|SBD.SH" | tail -1 | sed "s/^/$sc: /"
done
echo ALLDONE

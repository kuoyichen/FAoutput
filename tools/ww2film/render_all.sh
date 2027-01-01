#!/bin/bash
# render every scene of the trailer to /tmp/film/<scene>/ at 1080p30
cd "$(dirname "$0")"
for sc in title dawn tbf b5n midway_dive sink coral shinano marianas europe britain finale; do
  rm -rf /tmp/film/$sc; timeout 3000 node render.cjs $sc /tmp/film/$sc 30 1920 1080 2>&1 | grep -v "^    at\|SBD.SH" | tail -1 | sed "s/^/$sc: /"
done
echo ALLDONE

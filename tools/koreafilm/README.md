# Korean War pack ~1 min trailer

Same engine as the WW2 trailer (`../ww2film/film.js`, injected into `tools/fa_flight_map.html`), on FA's Korea theater (NSK).
`kfilm.js` adds Korea helpers (contrails, wingtip vapour, ground hits, ship salvos).

Scenes (64.4 s, v2 cut to Paul Sawtell's THE HUNTERS (1958) main title 0-28.8 s + finale 7:47.6-end, Kuoyi's own mp3, not in the repo; v1 used FA's `XFI310CA.11K`): `title` · `invasion` (Yak-9s, F-80 kill) · `inchon` (Iowa, destroyers,
landing craft, F4U) · `tf77` (Essex, F9F launch) · `mig` (MiG-15 vs B-29s, Black Thursday) · `alley` (F-86F vs MiG-15) ·
`f84` (dive bombing a river bridge) · `finale` (Sabres land at Kimpo, end card).

```
python3 -m http.server 8765            # in the repo root
bash tools/koreafilm/render_all.sh      # -> /tmp/kfilm/<scene>/ (SCENES="alley f84" to pick)
python3 tools/koreafilm/mix_audio.py . <THE_HUNTERS.mp3> /tmp/korea_audio.wav   # cut times hard-coded: update if scene lengths change
# concat the frames (30 fps) + audio with ffmpeg (eq/colorbalance/noise grade), see the WW2 trailer
```
Test single frames: `node tools/koreafilm/render.cjs alley /tmp/x 30 960 540 4.6,8.6`.

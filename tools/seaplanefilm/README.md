# Seaplane film (Release #44, tools/seaplanes.html)

62 s video: title, Macchi M.33 spin, Curtiss R3C spin, a 30 s simulated dogfight in five 6 s shots
(ground camera, chase camera, gun sight, air camera, top camera), end card with the Vercel URL.

- `core.py`: the aircraft are drawn by FA.EXE's own renderer (`tools/fa_render`, Unicorn). The sky, clouds and
  sea are ray-cast here at half size. Camera maths matches FA: f = (W/2) * 32768 / zoom (smaller zoom = telephoto),
  angles = FA (heading clockwise from north, pitch up, **roll + = left bank**, for objects and the camera).
- Facts found while building it:
  - FA's object pass works camera-relative: the object is always drawn at the origin; place the camera relative to it.
  - The SH must be reloaded before every frame (`load_sh`): its x86 keeps state in the SH bytes, and without a reload the
    object's attitude sticks at an earlier frame's value.
  - These shapes draw at about 3.1 FA world units per real foot (`SCALE`); the sim works in real feet.
  - Rendering the M.33 from its own pilot eye faults in FA's near clip (0x4D4BC2) at some attitudes, so the gun-sight
    shot has no own-plane foreground.
- `film.py`: flight paths (R3C on a turn-rate schedule, M.33 in pursuit with a victory roll), bank from the lift vector,
  tracers, hit sparks, blurred smoke, captions (English only). Every frame is a function of time.
- `mix.py`: FA factory music AIR040 -> AIR021, `&PROP` drone by camera distance, `&SLWGUN2` bursts, `&AIRPASS`.

```
pip install unicorn capstone numpy pillow
python3 tools/seaplanefilm/film.py frames /tmp/sf/frames --jobs 4      # 1550 JPEG frames
python3 tools/seaplanefilm/film.py still 40.5 /tmp/x.png              # one frame at T = 40.5 s
python3 tools/seaplanefilm/mix.py /tmp/sf/audio.wav
ffmpeg -framerate 25 -i /tmp/sf/frames/%05d.jpg -i /tmp/sf/audio.wav -c:v libx264 -preset slow -crf 23 \
  -pix_fmt yuv420p -c:a aac -b:a 160k -movflags +faststart -shortest tools/img/seaplanes/seaplanes.mp4
```

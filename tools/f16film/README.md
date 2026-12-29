# F-16 family film (Release #50, tools/f16.html)

110 s video: title, five old/new pairs side by side (factory F16, F16E, F16F, FSX and old JKP MTF2 against the new shapes),
the 16 shapes of the family on a turntable with each PT's default loadout, end card. Every aircraft is drawn by
FA.EXE's own renderer (`tools/fa_render`); captions in English and Traditional Chinese.

```
# factory shapes: python3 tools/falib.py unpack Lib_factory/FA_2.LIB /tmp/fac ; old JKP MTF2: git show 7025117:SH/MTF2.SH > /tmp/old/MTF2.SH (and PIC/_MTF2.PIC)
python3 tools/f16film/film.py still 20 /tmp/x.png
python3 tools/f16film/film.py frames /tmp/f16f --jobs 4      # 2762 JPEG frames
python3 tools/f16film/mix.py /tmp/f16a.wav                   # factory music AIR040 -> AIR022
ffmpeg -framerate 25 -i /tmp/f16f/%05d.jpg -i /tmp/f16a.wav -c:v libx264 -preset slow -crf 29 -pix_fmt yuv420p \
  -c:a aac -b:a 128k -movflags +faststart -shortest tools/img/f16/f16.mp4
```
Env `F16_OLD` / `F16_JKPOLD` override the factory and old-JKP folders.

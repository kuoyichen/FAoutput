# Korean War trailer soundtrack: FA menu theme XFI310CA + FA factory sound effects at the cut times
# usage: python3 mix_audio.py <repo root> <out.wav>   (reads the raw factory sounds in factory_sound/ directly)
import sys, wave, numpy as np
R, OUT = sys.argv[1], sys.argv[2]; SR = 44100; LEN = 65.0
RATE = {"11K": 11025, "8K": 8000, "5K": 5512}
def load(n):
    import glob
    f = (glob.glob(f"{R}/factory_sound/sounds/&{n}.*") + glob.glob(f"{R}/factory_sound/music_digital/{n}.*"))[0]
    a = np.fromfile(f, np.uint8).astype(np.float32) / 128 - 1; a -= a.mean(); sr = RATE[f.rsplit(".", 1)[1]]
    return np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a).astype(np.float32)
mix = np.zeros(int(SR * (LEN + 4)), np.float32)
def put(n, t, g=1.0, dur=None, fade=0.15):
    a = load(n)
    if dur:   # loop to dur
        a = np.tile(a, int(np.ceil(dur * SR / len(a))))[:int(dur * SR)]
        f = int(fade * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
    i = int(t * SR); mix[i:i + len(a)] += g * a[:len(mix) - i]
music = load("XFI310CA")[:int(LEN * SR)]
f = int(1.8 * SR); music[-f:] *= np.linspace(1, 0, f) ** 0.7
mix[:len(music)] += 0.85 * music
# invasion: Yak-9s, F-80 guns and the kill
put("PROP", 2.3, 0.3, 4.2, 0.6); put("AIRPASS", 5.6, 0.3); put("JET1A", 6.6, 0.25, 2.8, 0.3)
for t in (8.0, 8.4): put("SLWGUN2", t, 0.35)
put("AIREXP1", 8.45, 0.45)
# Inchon: battleship salvos, shore hits, Corsairs
for t in (9.7, 11.7): put("HVYGUN", t, 0.5)
for t in (10.7, 11.55, 12.4, 15.0, 15.85, 16.7): put("BIGEXP1", t, 0.35)
put("HVYGUN", 13.05, 0.8); put("BIGEXP2", 13.1, 0.6); put("SHIP1", 14.7, 0.25, 3.3); put("PROP12", 14.9, 0.3, 2.6, 0.4); put("AIRPASS", 15.9, 0.45)
# TF77: catapult launch of the Panthers
put("SHIP1", 18.0, 0.2, 2.6, 0.5); put("JET1A", 20.6, 0.3, 4.4, 0.3); put("CATPULT", 21.5, 0.5); put("AIRPASS", 22.6, 0.5)
# MiG-15s vs B-29s
put("JET2A", 25.0, 0.22, 2.8, 0.5); put("PROP12", 27.8, 0.25, 5.0, 0.4)
for t in (28.2, 28.9, 29.6, 30.6): put("SLWGUN2", t, 0.3)
put("CANNON1", 29.0, 0.45); put("CANNON1", 30.4, 0.45); put("AIREXP2", 29.8, 0.5); put("AIRPASS", 30.8, 0.45)
# MiG Alley
put("JET2A", 32.8, 0.22, 5.4, 0.6); put("WIND", 35.8, 0.3, 2.4, 0.3); put("JET1A", 38.2, 0.25, 3.2, 0.3)
for t in (39.6, 40.05, 40.5): put("FASTGUN", t, 0.4)
put("AIREXP1", 40.4, 0.4); put("AIREXP2", 41.2, 0.55); put("FALLWND", 41.6, 0.3); put("AIRPASS", 44.2, 0.5)
# F-84 dive bombing
put("JET2A", 45.6, 0.2, 2.4, 0.4); put("WIND", 48.0, 0.35, 2.2, 0.3); put("BOMB", 49.6, 0.35)
for t in (50.8, 51.0, 52.2, 52.4): put("BIGEXP1", t, 0.5)
put("MEDEXP1", 51.6, 0.4)
# finale: Sabres land at Kimpo
put("JET1N", 52.8, 0.15, 6.0, 0.8); put("TIRES", 57.4, 0.35); put("TIRES", 58.5, 0.3)
mix = mix[:int(LEN * SR)]
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
with wave.open(OUT, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok", len(mix) / SR)

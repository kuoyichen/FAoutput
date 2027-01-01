# Mix the trailer soundtrack: FINAL6 (Memphis Belle score) + FA factory sound effects at the cut times
# usage: python3 mix_audio.py <wav dir> <out.wav>   (wav dir = factory sounds converted to 44.1 kHz mono wav)
import sys, wave, numpy as np
D, OUT = sys.argv[1], sys.argv[2]; SR = 44100; LEN = 64.8
def load(n):
    with wave.open(f"{D}/{n}.wav") as w: a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a - a.mean()
mix = np.zeros(int(SR * (LEN + 1)), np.float32)
def put(n, t, g=1.0, dur=None, fade=0.15):
    a = load(n)
    if dur:   # loop to dur
        reps = int(np.ceil(dur * SR / len(a))); a = np.tile(a, reps)[:int(dur * SR)]
        f = int(fade * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
    i = int(t * SR); mix[i:i + len(a)] += g * a[:len(mix) - i]
music = load("final6"); music = music[:int(LEN * SR)]
f = int(1.5 * SR); music[-f:] *= np.linspace(1, 0, f) ** 0.7
mix[:len(music)] += 0.95 * music
# dawn / Zero launch
put("WIND", 2.0, 0.18, 4.6, 0.8); put("PROP", 4.6, 0.35, 2.4, 0.4); put("AIRPASS", 6.3, 0.35)
# TBF / Zero
put("PROP", 7.0, 0.3, 2.0); put("AAA", 7.4, 0.2); put("AAA", 8.3, 0.2); put("HVYGUN", 9.1, 0.35); put("WTREXP1", 11.05, 0.5)
# B5N on Yorktown
put("BIGAAA", 11.3, 0.25); put("AAA", 12.4, 0.2); put("PROP", 13.0, 0.3, 1.6); put("SPLASH3", 14.35, 0.4); put("WTREXP2", 15.6, 0.6); put("BIGEXP1", 15.75, 0.6)
# SBD dive on Akagi
put("PROP", 16.8, 0.3, 2.6); put("WIND", 19.4, 0.45, 2.8, 0.3); put("AAA", 19.8, 0.25); put("AAA", 20.9, 0.25); put("BOMB", 21.6, 0.35); put("BIGEXP1", 22.9, 0.85); put("MEDEXP1", 23.9, 0.4)
# Akagi sinking
put("FIRE", 24.8, 0.3, 4.3, 0.4); put("EXPL10", 26.4, 0.5)
# Coral Sea
for t in (29.2, 29.9, 30.4): put("WTREXP1", t, 0.35)
put("BIGEXP2", 30.88, 0.55); put("MEDEXP1", 31.77, 0.5); put("BIGEXP1", 32.43, 0.5); put("AIRPASS", 32.3, 0.4)
# Shinano
for i, t in enumerate((35.27, 35.5, 35.74, 35.97)): put("WTREXP2" if i % 2 else "BIGEXP2", t, 0.4)
# Marianas
put("PROP", 36.7, 0.3, 2.1); put("HVYGUN", 37.4, 0.45); put("BULLTS1", 37.9, 0.35); put("MEDEXP1", 38.05, 0.5); put("WIND", 38.8, 0.25, 2.0)
# Europe
put("PROP12", 40.8, 0.25, 10.2, 0.6)
for t in (41.6, 42.5, 43.9, 44.4, 45.1, 45.7): put("AAA", t, 0.3)
put("BIGAAA", 44.0, 0.3); put("HVYGUN", 46.5, 0.4); put("BULLTS1", 47.2, 0.35); put("AIRPASS", 47.9, 0.5); put("HVYGUN", 49.27, 0.4); put("MEDEXP1", 50.1, 0.4)
# Battle of Britain
put("BULLTS1", 51.2, 0.4); put("PROP", 51.0, 0.25, 3.2); put("HVYGUN", 52.85, 0.4); put("AIRPASS", 53.4, 0.4)
# finale
put("PROP12", 54.2, 0.22, 6.0, 1.0); put("TIRES", 58.45, 0.4)
mix = mix[:int(LEN * SR)]
mix = np.tanh(mix * 1.1) / np.tanh(1.1)   # soft limit
with wave.open(OUT, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok", len(mix) / SR)

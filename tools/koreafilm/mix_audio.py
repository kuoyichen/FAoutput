# Korean War trailer soundtrack: Paul Sawtell's THE HUNTERS (Kuoyi's mp3) cut to 64.4 s + FA factory sound effects at the cut times
# usage: python3 mix_audio.py <repo root> <music.mp3> <out.wav>
# Music edit: main title 0.00-28.80 s, then a hard splice (40 ms crossfade, chroma-matched) into the finale 467.61 s - end (503.2 s).
# The scene/shot lengths in sc_*.js are cut to this music: scene starts 0, 2.4, 9.967, 17.8, 23.367, 31.7, 44.433, 51.033;
# 28.77 (MiG attack), 35.06 / 37.13 (MiG Alley), 57.9 (end card) are music accents.
import sys, wave, glob, subprocess, numpy as np
R, MUS, OUT = sys.argv[1], sys.argv[2], sys.argv[3]; SR = 44100; LEN = 64.4
RATE = {"11K": 11025, "8K": 8000, "5K": 5512}
def load(n):
    f = glob.glob(f"{R}/factory_sound/sounds/&{n}.*")[0]
    a = np.fromfile(f, np.uint8).astype(np.float32) / 128 - 1; a -= a.mean(); sr = RATE[f.rsplit(".", 1)[1]]
    return np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a).astype(np.float32)
mix = np.zeros(int(SR * (LEN + 4)), np.float32)
def put(n, t, g=1.0, dur=None, fade=0.15):
    a = load(n)
    if dur:
        a = np.tile(a, int(np.ceil(dur * SR / len(a))))[:int(dur * SR)]
        f = int(fade * SR); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
    i = int(t * SR); mix[i:i + len(a)] += g * a[:len(mix) - i]
raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", MUS, "-ac", "1", "-ar", str(SR), "-f", "s16le", "-"], capture_output=True, check=True).stdout
m = np.frombuffer(raw, np.int16).astype(np.float32) / 32768
A = m[:int(28.80 * SR)].copy(); B = m[int(467.61 * SR):int(503.2 * SR)].copy(); x = int(0.04 * SR)
A[-x:] *= np.linspace(1, 0, x); B[:x] *= np.linspace(0, 1, x)
music = np.concatenate([A, B])[:int(LEN * SR)]
mix[:len(music)] += 0.9 * music
S = dict(inv=2.4, inc=9.967, tf=17.8, mig=23.367, al=31.7, f84=44.433, fin=51.033)
# invasion: Yak-9s, F-80 guns and the kill
put("PROP", S["inv"] + 0.3, 0.25, 4.2, 0.6); put("AIRPASS", S["inv"] + 3.6, 0.25); put("JET1A", S["inv"] + 4.7, 0.2, 2.8, 0.3)
for t in (6.1, 6.5): put("SLWGUN2", S["inv"] + t, 0.3)
put("AIREXP1", S["inv"] + 6.55, 0.4)
# Inchon
for t in (0.3, 2.3): put("HVYGUN", S["inc"] + t, 0.45)
for t in (1.3, 2.15, 3.0, 5.6, 6.45, 7.3): put("BIGEXP1", S["inc"] + t, 0.3)
put("HVYGUN", S["inc"] + 3.65, 0.7); put("BIGEXP2", S["inc"] + 3.7, 0.5); put("SHIP1", S["inc"] + 5.3, 0.2, 2.5); put("PROP12", S["inc"] + 5.5, 0.25, 2.3, 0.4); put("AIRPASS", S["inc"] + 6.5, 0.4)
# TF77
put("SHIP1", S["tf"], 0.18, 1.9, 0.5); put("JET1A", S["tf"] + 1.9, 0.25, 3.6, 0.3); put("CATPULT", S["tf"] + 2.8, 0.45); put("AIRPASS", S["tf"] + 3.9, 0.45)
# MiG-15s vs B-29s
put("JET2A", S["mig"], 0.18, 2.8, 0.5); put("PROP12", S["mig"] + 2.8, 0.22, 5.5, 0.4)
for t in (3.2, 3.9, 4.6, 5.8): put("SLWGUN2", S["mig"] + t, 0.28)
put("CANNON1", S["mig"] + 4.0, 0.4); put("CANNON1", S["mig"] + 5.45, 0.45); put("AIREXP2", S["mig"] + 4.8, 0.45); put("AIRPASS", S["mig"] + 5.9, 0.4)
# MiG Alley
put("JET2A", S["al"], 0.18, 5.4, 0.6); put("WIND", S["al"] + 3.37, 0.25, 2.1, 0.3); put("JET1A", S["al"] + 5.43, 0.2, 3.2, 0.3)
for t in (6.83, 7.28, 7.73): put("FASTGUN", S["al"] + t, 0.35)
put("AIREXP1", S["al"] + 7.63, 0.35); put("AIREXP2", S["al"] + 8.43, 0.5); put("FALLWND", S["al"] + 8.8, 0.25); put("AIRPASS", S["al"] + 11.3, 0.45)
# F-84 dive bombing
put("JET2A", S["f84"], 0.16, 2.2, 0.4); put("WIND", S["f84"] + 2.2, 0.3, 2.0, 0.3); put("BOMB", S["f84"] + 3.65, 0.3)
for t in (4.57, 4.62, 5.43, 5.48): put("BIGEXP1", S["f84"] + t, 0.45)
put("MEDEXP1", S["f84"] + 6.0, 0.35)
# finale: Sabres land at Kimpo
put("JET1N", S["fin"], 0.12, 6.8, 0.8); put("TIRES", S["fin"] + 4.71, 0.3); put("TIRES", S["fin"] + 5.8, 0.25)
mix = mix[:int(LEN * SR)]
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
with wave.open(OUT, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok", len(mix) / SR)

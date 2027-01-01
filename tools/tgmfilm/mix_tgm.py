# Soundtrack for the Top Gun Maverick film: FA music AIR122 + FA factory sound effects placed on the story events.
# usage: python3 mix_tgm.py <wav dir> <meta.json from render.cjs> <out.wav>
import sys, json, wave, numpy as np
D, META, OUT = sys.argv[1:4]; SR = 44100
meta = json.load(open(META)); shots = meta["shots"]; ev = meta["ev"]
start = {}; t = 0
for s in shots: start[s["n"]] = t; s["f0"] = t; t += s["dur"]
LEN = t
def film(T, only=None):   # first shot whose world window holds T -> film time
    for s in shots:
        if only and s["n"] not in only: continue
        if s["t1"] > s["t0"] and s["t0"] <= T <= s["t1"]: return s["f0"] + (T - s["t0"]) / (s["t1"] - s["t0"]) * s["dur"]
    return None
def load(n):
    with wave.open(f"{D}/{n}.wav") as w: a = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return a - a.mean()
mix = np.zeros(int(SR * (LEN + 2)), np.float32)
def put(n, t, g=1.0, dur=None, fade=0.15, rate=1.0):
    if t is None or t < 0 or t >= LEN: return
    a = load(n)
    if rate != 1.0: a = np.interp(np.arange(0, len(a), rate), np.arange(len(a)), a).astype(np.float32)
    if dur:
        a = np.tile(a, int(np.ceil(dur * SR / len(a))))[:int(dur * SR)]
        f = min(int(fade * SR), len(a) // 2); a[:f] *= np.linspace(0, 1, f); a[-f:] *= np.linspace(1, 0, f)
    i = int(t * SR); mix[i:i + len(a)] += g * a[:len(mix) - i]
music = load("AIR122")[:int(LEN * SR)]
f = int(1.5 * SR); music[-f:] *= np.linspace(1, 0, f) ** 0.7
mix[:len(music)] += 0.9 * music
# per shot engine beds
bed = {"vista": ("JET5V", 0.15), "side": ("AFTBURN", 0.35), "reveal": ("JET7F", 0.25), "su57close": ("AFTBURN", 0.3), "launch": ("JET1A", 0.25),
       "flares": ("AFTBURN", 0.3), "pullup": ("AFTBURN", 0.4), "wideBreak": ("JET5V", 0.2), "overshoot": ("JET1A", 0.3), "guns": ("AFTBURN", 0.3),
       "six": ("AFTBURN", 0.3), "brake": ("JET7F", 0.25), "fox2": ("JET1A", 0.25), "through": ("AFTBURN", 0.3), "finale": ("JET5V", 0.2)}
for s in shots:
    if s["n"] in bed: n, g = bed[s["n"]]; put(n, s["f0"], g, s["dur"], 0.25)
P = lambda n: start.get(n)
put("AIRPASS", film(-0.6, ["side"]), 0.5)
put("BANDIT6", (P("reveal") or -1) + 0.4, 0.55)
put("RWRLOCK", (P("su57close") or -1) + 0.6, 0.35)
put("SALMIS", film(ev["TM"], ["launch"]), 0.6); put("RWRMISS", film(ev["TM"] + 0.3, ["launch"]), 0.4)
put("BREAK", film(ev["TF"] - 0.25, ["flares"]), 0.6)
for k in range(5): put("CHAFF", film(ev["TF"] + k * 0.3, ["flares"]), 0.4)
put("FLARE", film(ev["TF"], ["flares"]), 0.35)
put("AIREXP2", film(ev["M1"], ["decoy"]), 0.75); put("AIREXP3", film(ev["M1"] + 0.2, ["decoy"]), 0.4)
put("AIRPASS", film(8.6, ["pullup"]), 0.6); put("SNCBOOM", film(8.7, ["pullup"]), 0.25)
put("AIRPASS", film(14.9, ["overshoot"]), 0.55)
put("TALLYHO", (P("guns") or -1) + 0.1, 0.5)
g0 = film(16.9, ["guns"])
if g0: put("F22GUN", g0, 0.6, (film(18.3, ["guns"]) or g0 + 2) - g0, 0.05)
put("AIREXP1", film(ev["TK1"], ["boom"]), 0.8); put("BIGEXP1", film(ev["TK1"] + 0.1, ["boom"]), 0.5)
put("SU33GUN", film(21.6, ["six"]), 0.45); put("RWRLOCK", (P("six") or -1) + 0.3, 0.3)
put("FALLWND", (P("brake") or -1) + 0.4, 0.3)
put("FOXTWO", film(ev["TA"] - 0.6, ["fox2"]), 0.6); put("MISSILE", film(ev["TA"], ["fox2"]), 0.6)
put("AIREXP3", film(ev["TK2"], ["kill2"]), 0.85); put("BIGEXP1", film(ev["TK2"] + 0.15, ["kill2"]), 0.5)
put("OHYEAH", (P("through") or -1) + 0.8, 0.55)
mix = mix[:int(LEN * SR)]
mix = np.tanh(mix * 1.1) / np.tanh(1.1)
with wave.open(OUT, "w") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.clip(mix, -1, 1) * 32767).astype(np.int16).tobytes())
print("ok", LEN)

"""Soundtrack for the seaplane film: FA factory music + factory sound effects placed from the film's own timeline.
usage: python3 tools/seaplanefilm/mix.py OUT.wav
Music: AIR040 (title + spins, FA's 'home' mood) -> AIR021 (dogfight + end card, FA's air-combat mood).
Effects: &PROP.11K engine drone (louder the closer the camera is to a plane), &SLWGUN2.11K for each M33 burst,
&AIRPASS on the ground-camera fly-by."""
import os, sys, wave, glob
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film  # noqa: E402

REPO = film.REPO if hasattr(film, 'REPO') else os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SR = 44100
RATE = {'11K': 11025, '8K': 8000, '5K': 5512}


def load(path):
    a = np.fromfile(path, np.uint8).astype(np.float32) / 128 - 1; a -= a.mean()
    sr = RATE[path.rsplit('.', 1)[1].upper()]
    return np.interp(np.arange(int(len(a) * SR / sr)) * sr / SR, np.arange(len(a)), a).astype(np.float32)


def sfx(n): return load(glob.glob(os.path.join(REPO, 'factory_sound', 'sounds', '&' + n + '.*'))[0])
def music(n): return load(os.path.join(REPO, 'factory_sound', 'music_digital', n + '.11K'))


def env(n, a, b, fi, fo):
    e = np.ones(n, np.float32); i = np.arange(n) / SR
    e *= np.clip((i - a) / fi, 0, 1) if fi else (i >= a)
    e *= np.clip((b - i) / fo, 0, 1) if fo else (i < b)
    return e


def main(out):
    L = film.T_TOTAL; n = int(SR * L)
    mix = np.zeros(n, np.float32)
    A = music('AIR040'); seg = A[:int(SR * (film.T_FIGHT + 0.8))]
    mix[:len(seg)] += 0.85 * seg * env(len(seg), 0, film.T_FIGHT + 0.6, 1.0, 1.4)
    B = music('AIR021'); s0 = int(SR * (film.T_FIGHT - 0.3)); seg = B[:n - s0]
    mix[s0:s0 + len(seg)] += 0.85 * seg * env(len(seg), 0, L - film.T_FIGHT + 0.3, 0.4, 3.0)
    # engine drone
    prop = sfx('PROP'); drone = np.tile(prop, int(np.ceil(n / len(prop))) + 1)[:n]
    ts = np.arange(0, L, 0.05); g = np.zeros_like(ts)
    fg = film.fight()
    for j, T in enumerate(ts):
        if film.T_SPIN1 <= T < film.T_FIGHT: g[j] = 0.10
        elif film.T_FIGHT <= T < film.T_END:
            t = T - film.T_FIGHT; cam, ang, z, k = film.camera_fight(t)
            d = min(np.linalg.norm(fg.plane(nm, t)[0] - cam) for nm in ('M33', 'R3C'))
            g[j] = 0.42 if k == 2 else float(np.clip(70 / max(d, 1) ** 0.75, 0.06, 0.45))
    gi = np.interp(np.arange(n) / SR, ts, g).astype(np.float32)
    mix += drone * gi
    # guns
    gun = sfx('SLWGUN2')
    for a, b in fg.bursts:
        T0 = film.T_FIGHT + a; dur = b - a
        k = min(4, int(a // film.SHOT)); vol = 0.55 if k == 2 else 0.3
        x = np.tile(gun, int(np.ceil(dur * SR / len(gun))) + 1)[:int(dur * SR)]
        f = int(0.04 * SR); x[-f:] *= np.linspace(1, 0, f)
        i = int(T0 * SR); mix[i:i + len(x)] += vol * x
    try:
        ap = sfx('AIRPASS'); i = int((film.T_FIGHT + 2.6) * SR); mix[i:i + len(ap)] += 0.35 * ap[:n - i]
    except IndexError:
        pass
    mix *= env(n, 0, L, 0.5, 0.8)
    pk = np.abs(mix).max(); mix = mix / max(pk, 1e-6) * 0.89
    st = np.repeat((mix * 32767).astype(np.int16)[:, None], 2, 1)
    with wave.open(out, 'wb') as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(st.tobytes())
    print(out, L, 's')


if __name__ == '__main__':
    main(sys.argv[1])

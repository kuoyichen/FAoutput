"""Soundtrack for the F-16 film: FA factory music AIR040 (title + old/new) -> AIR022 (the family + end card).
usage: python3 tools/f16film/mix.py OUT.wav"""
import os, sys, wave
import numpy as np
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import film  # noqa: E402
SR = 44100


def music(n):
    a = np.fromfile(os.path.join(film.REPO, 'factory_sound', 'music_digital', n + '.11K'), np.uint8).astype(np.float32) / 128 - 1
    a -= a.mean()
    return np.interp(np.arange(int(len(a) * SR / 11025)) * 11025 / SR, np.arange(len(a)), a).astype(np.float32)


def main(out):
    n = int(SR * film.DUR); mix = np.zeros(n, np.float32); i = np.arange(n) / SR
    x = film.T_FAM0 - 1.5                     # crossfade at the "Meet the family" card
    A = music('AIR040'); A = np.resize(A, n) if len(A) < n else A[:n]
    mix += A * np.clip((x + 1.5 - i) / 1.5, 0, 1)
    B = music('AIR022'); s0 = int(SR * x); seg = B[:n - s0]
    mix[s0:s0 + len(seg)] += seg * np.clip((i[s0:s0 + len(seg)] - x) / 1.0, 0, 1)
    mix *= np.clip(i / 0.8, 0, 1) * np.clip((film.DUR - i) / 2.5, 0, 1)
    mix = mix / max(1e-6, np.abs(mix).max()) * 0.85
    with wave.open(out, 'wb') as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype('<i2').tobytes())


if __name__ == '__main__':
    main(sys.argv[1])

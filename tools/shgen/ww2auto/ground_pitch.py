#!/usr/bin/env python3
"""ground_pitch.py specs/NAME.py NAME.SH [IN.PT OUT.PT]: parked pitch PLANE[65] that puts the main AND the tail / nose
wheel on the ground (Kuoyi 2026-12-12, after shortening the gear).  Wheel bottoms come from the SH as FA draws it parked
(flowdump), the tail / nose wheel station from the spec; angle = atan(height difference / wheel base), rounded up so
the tail wheel sinks a hair rather than floats (B17_13 lesson).  With IN/OUT PT: writes the value (pt_core)."""
import sys, os, json, math, subprocess, tempfile, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import ww2auto as W


def pitch(spec, sh):
    with contextlib.redirect_stdout(io.StringIO()): W.load_spec(spec)
    G = W.GEAR or {}
    if G.get('tail'): fw = (W.S0 - G['tail']['pivot'][0]) * W.U
    elif G.get('nose'): fw = (W.S0 - G['nose']['axle'][0]) * W.U
    else: return None
    tf = tempfile.mktemp(suffix='.json')
    subprocess.run(['node', os.path.join(HERE, 'flowdump.cjs'), sh, tf, 'parked', '-60', '20', '300'], check=True)
    F = json.load(open(tf))['faces']; os.remove(tf)
    P = [p for f in F if f['P'] for p in f['P'] if p]
    zm = min(p[2] for p in P); main = [p for p in P if p[2] < zm + 0.5]; fm = sum(p[1] for p in main) / len(main)
    xo = getattr(W, 'FUS_X', 0) * W.U          # twin fuselage (F-82): tail wheels under each fuselage, not the centreline
    zo = min(p[2] for p in P if abs(abs(p[0]) - xo) < 3 and abs(p[1] - fw) < 5)
    g = math.degrees(math.atan(-(zo - zm) / (fw - fm)))
    return math.ceil(g - 0.2) if G.get('tail') else round(g)


if __name__ == '__main__':
    v = pitch(sys.argv[1], sys.argv[2]); print('parked pitch', v)
    if v is not None and len(sys.argv) > 4:
        subprocess.run(['node', os.path.join(HERE, 'set_pitch.cjs'), sys.argv[3], sys.argv[4], str(v)], check=True)

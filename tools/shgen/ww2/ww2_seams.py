"""Skin seam-line primitives for planar skins (skill/FA_skin_retexture.MD: SOME seam lines from Kuoyi's line drawing).
Each returns True when the texel at (p, q) lies on the line; h = half line width in the same units (0.26 = one texel at
D 2 texels per unit, ZERO21_3).  Compose them in the aircraft's seam function and return a seam colour:
LINE 152 for control-surface outlines / hinges / trim tabs, FAINT 151 for spars / hatches / longerons, 157 on black.
Draw markings (ww2_insignia) after the seams so roundels cover them; no seams across a coloured band.

    from ww2_seams import on_line, on_seg, on_rect, on_circle, chord_line
    if chord_line(fw, le(ax), te(ax), 0.28, h): return FAINT          # main spar at 28 % chord
    if on_rect(ax, fw, 36, 41, te, te + 0.12 * ch, h): return LINE   # trim tab outline
Reference: tools/shgen/a6m/zero_paint.py seam_plan / seam_side (ZERO21_3), bf109.py seam_wing / seam_side."""
import math

H = 0.26


def on_line(v, at, h=H):
    """1D: v within h of `at` (a frame, hinge or spar position)"""
    return abs(v - at) < h


def on_seg(p, q, a, b, h=H):
    """texel (p, q) within h of the segment a-b (2D points in the block's plane)"""
    ax, ay = a; bx, by = b; dx, dy = bx - ax, by - ay; L2 = dx * dx + dy * dy
    t = 0.0 if L2 < 1e-12 else max(0.0, min(1.0, ((p - ax) * dx + (q - ay) * dy) / L2))
    return math.hypot(p - (ax + t * dx), q - (ay + t * dy)) < h


def on_rect(p, q, p0, p1, q0, q1, h=H):
    """outline of the rectangle p0..p1 x q0..q1 (hatches, trim tabs, gun bays)"""
    if not (min(p0, p1) - h < p < max(p0, p1) + h and min(q0, q1) - h < q < max(q0, q1) + h): return False
    return abs(p - p0) < h or abs(p - p1) < h or abs(q - q0) < h or abs(q - q1) < h


def on_circle(p, q, cp, cq, r, h=H):
    """circle outline (filler caps, inspection plates)"""
    return abs(math.hypot(p - cp, q - cq) - r) < h


def chord_line(fw, le, te, frac, h=H):
    """line at `frac` of the local chord measured from the leading edge (spars: ~0.28, hinge lines: aileron / flap)"""
    return te - 1 < fw < le + 1 and abs(fw - (le - frac * (le - te))) < h

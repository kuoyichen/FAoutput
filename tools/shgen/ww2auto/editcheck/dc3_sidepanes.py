"""dc3_sidepanes.py IN.PIC OUT.PIC END_COL: DC3_5 (Kuoyi 2026-12-15) cockpit side panes moved up to the raised windscreen level (old side-projected panes -> metal, two panes on the up-facing upper sides). Run with PYTHONPATH=tools/shgen/ww2auto."""
import sys; a=sys.argv[1:]; sys.argv=[sys.argv[0]]
import ww2auto as W
img=W.readpic(a[0]).copy()
for r0 in (27,143):                                  # old side panes (now below the raised windscreen) -> metal
    blk=img[r0:r0+5,0:30]; blk[blk==158]=150
for rows in ((372,376),(357,361)):                   # side panes on the upper sides, level with the windscreen
    for r in range(*rows):
        img[r,13:19]=158; img[r,19]=150; img[r,20:int(a[2])]=158
W.write_pic(a[1], img)

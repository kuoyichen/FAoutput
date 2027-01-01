"""Apply Kuoyi's hand edits (ref/cvn68_pic_kuoyi.txt) to a generated _CVN68.PIC in place.
Other hull numbers (CVN=65 ...): his edits are kept everywhere except inside the bow number box (he repainted the 68
there), so the generated number (65 ...) stays."""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import nimz_geom as G
p = sys.argv[1]
b = bytearray(open(p, 'rb').read())
skip = lambda o: False
if G.CVN != '68':
    from nimz_pic import NUM_BOX
    r0, r1, c0, c1 = NUM_BOX                              # deck map rows (top-down) / cols; PIC pixels at 0x40, rows bottom-up
    def skip(o):
        r, c = divmod(o - 0x40, 256)
        return 1023 - r1 <= r <= 1023 - r0 and c0 <= c < c1 + 4      # he also painted a 4 px white edge right of the 8
for line in open(os.path.join(HERE, 'ref', 'cvn68_pic_kuoyi.txt')):
    if line.startswith('#'): continue
    for t in line.split():
        o, h = t.split(':'); o = int(o, 16); d = bytes.fromhex(h)
        for k, v in enumerate(d):
            if not skip(o + k): b[o + k] = v
open(p, 'wb').write(b)

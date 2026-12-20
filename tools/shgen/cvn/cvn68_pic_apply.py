"""Apply Kuoyi's hand edits (ref/cvn68_pic_kuoyi.txt) to a generated _CVN68.PIC in place."""
import os, sys
p = sys.argv[1]
b = bytearray(open(p, 'rb').read())
for line in open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'ref', 'cvn68_pic_kuoyi.txt')):
    if line.startswith('#'): continue
    for t in line.split():
        o, h = t.split(':'); o = int(o, 16); d = bytes.fromhex(h); b[o:o + len(d)] = d
open(p, 'wb').write(b)

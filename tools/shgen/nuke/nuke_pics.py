# Loadout icons for the nuke set: copy the radiation trefoil (top-left 11x10 of $B43.PIC) onto icons,
# fix stray palette 1/10 (magenta) pixels, write FA format-1 span PICs.
# python3 nuke_pics.py <NUKE6 unpacked dir> <$SSN9.PIC> <out dir>
import sys, os, struct
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', '..'))
from fa_pic2png import load1

def read(path):
    pal = bytes(768)
    im, idx = load1(path, pal)
    return im.size[0], im.size[1], bytearray(idx)

def write(path, w, h, idx):
    pix = bytearray(); spans = []
    for y in range(h):
        x = 0
        while x < w:
            if idx[y*w+x] == 255: x += 1; continue
            x0 = x
            while x < w and idx[y*w+x] != 255: x += 1
            spans.append((y, x0, x-1, len(pix))); pix += idx[y*w+x0:y*w+x]
    po = 64; to = (po + len(pix) + 15) // 16 * 16
    st = b''.join(struct.pack('<HHHI', *s) for s in spans) + struct.pack('<HHHI', 0xffff, 0, 0, 0)
    hdr = struct.pack('<HIIIIIIII', 1, w, h, po, len(pix), 0, 0, to, len(st)).ljust(64, b'\0')
    open(path, 'wb').write(hdr + bytes(pix) + bytes(to - po - len(pix)) + st)

def trefoil(src):
    w, h, idx = read(os.path.join(src, '$B43.PIC'))
    return {(x, y): idx[y*w+x] for y in range(10) for x in range(11) if idx[y*w+x] != 255}

def main(src, ssn9, out):
    os.makedirs(out, exist_ok=True)
    T = trefoil(src)
    jobs = [('$B43', '$B43'), ('$B6120', '$B6120'), ('$MK53', '$MK53'), ('$ASMP', '$ASMP'),
            ('$BSTEEL', '$BSTEEL'), ('$2s6', '$SRAM')]
    for a, b in jobs:
        w, h, idx = read(os.path.join(src, a + '.PIC'))
        for i, v in enumerate(idx):
            if v in (1, 10): idx[i] = 0x59          # magenta (unused palette slot) -> tan stripe
        for (x, y), v in T.items(): idx[y*w+x] = v
        write(os.path.join(out, b + '.PIC'), w, h, idx)
    w, h, idx = read(ssn9)                          # AGM-86 icon from JKP $SSN9.PIC (AGM-86C)
    for (x, y), v in T.items(): idx[y*w+x] = v
    write(os.path.join(out, '$ALCM.PIC'), w, h, idx)

if __name__ == '__main__':
    main(*sys.argv[1:4])

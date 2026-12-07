#!/usr/bin/env python3
"""船的視角（眼睛）位置：OBJ typedef +0x9C/+0x9E/+0xA0 = x（右舷+）, up, fwd，單位 = SH F2/world（vu*4）。
FA.EXE 視角模式 0（座艙）/1（後視，再 +5 up、航向反轉）/2 用 0x411D10 把這三個字從物件原點轉到世界座標，
飛機（PT）和船（NT）都一樣；原版 NT 全部是 0,0,0（船的原點，在船身裡面）。
用法：python3 nt_eye.py 輸入.NT 輸出.NT x up fwd   或在 *_nt.py 裡 import set_eye"""
import sys

SZ = {'byte': 1, 'word': 2, 'dword': 4, 'ptr': 4, 'symbol': 4}

def set_eye(t, x, up, fwd):
    want = {0x9C: x, 0x9E: up, 0xA0: fwd}
    lines = t.split('\r\n'); off = 0; done = 0
    for i, ln in enumerate(lines):
        tok = ln.split(';')[0].split()
        if not tok: continue
        if tok[0].startswith(':'): break
        sz = SZ.get(tok[0])
        if sz is None: continue
        if off in want:
            assert tok[0] == 'word', (hex(off), ln)
            lines[i] = '    word %d' % want[off]; done += 1
        off += sz
    assert done == 3, done
    return '\r\n'.join(lines)

if __name__ == '__main__':
    t = open(sys.argv[1], 'rb').read().decode('latin-1')
    t = set_eye(t, *map(int, sys.argv[3:6]))
    open(sys.argv[2], 'wb').write(t.encode('latin-1'))

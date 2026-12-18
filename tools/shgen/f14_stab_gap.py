#!/usr/bin/env python3
"""F-14 全後掠時主翼後緣與水平尾翼前緣的縫隙（Kuoyi 2026-12-18）。

飛行最大後掠 72°（F14_7 定案）時，主翼後緣（襟翼外緣 (11.3,-1.4)->(39.6,-44.1)，約 33.5°）和平尾前緣
（(22,-24)->(47,-51)，約 42.8°）差 9°，中間露出一個內寬外窄的三角形縫隙。真機是一條平行的細縫。
這裡只改兩片平尾 C4 零件的頂點（82 00 06 00 e0 15 區塊，局部座標 x, fwd+48, up+1）：
  前緣根部 701 往前、前緣外端 705 往後、翼尖 704 跟著往後，讓前緣和 72° 時的主翼後緣平行，垂直間距約 1.2 單位。
面、法線、C4 軸心、x86 都不動；檔案大小不變。主翼、其他 LOD 不動。
用法：python3 f14_stab_gap.py 輸入.SH 輸出.SH          （F14_8：改前緣形狀）
      python3 f14_stab_gap.py --shift 4 輸入.SH 輸出.SH （F14_9，Kuoyi 2026-12-18：平尾形狀不變，整片連 C4 轉軸往前 4 單位）
"""
import struct, sys

# 右平尾局部座標（slot 700..705），左平尾 = x 取負、同一槽位
OLD_R = [(21, -1, 0), (22, 24, 0), (25, -11, 0), (46, -14, 0), (49, -8, 0), (47, -3, 0)]
NEW_R = [(21, -1, 0), (22, 28, 0), (25, -11, 0), (46, -14, 0), (49, -12, 0), (46, -8, 0)]
# 左平尾（檔案內順序 700, 703, 702, 701, 705, 704；原檔左右差 1 單位，照原樣各自位移）
OLD_L = [(-21, -1, 0), (-46, -14, 0), (-25, -11, 0), (-22, 24, 0), (-46, -3, 0), (-48, -8, 0)]
NEW_L = [(-21, -1, 0), (-46, -14, 0), (-25, -11, 0), (-22, 28, 0), (-45, -8, 0), (-48, -12, 0)]
HDR = bytes.fromhex('82000600e015')


def blk(vs):
    return HDR + b''.join(struct.pack('<hhh', *v) for v in vs)


def patch(d):
    d = bytearray(d)
    n = 0
    for old, new in ((OLD_R, NEW_R), (OLD_L, NEW_L)):
        a, b = blk(old), blk(new)
        i = d.find(a)
        assert i > 0 and d.find(a, i + 1) < 0, '找不到唯一的平尾頂點區塊'
        d[i:i + len(a)] = b
        n += 1
    return bytes(d)


def shift(d, n):
    """整片平尾（頂點局部座標不動）連 C4 轉軸 fwd -48 -> -48+n。"""
    d = bytearray(d)
    pat = bytes.fromhex('c4000000ffffd0ff')    # C4: pos x 0, up -1, fwd -48
    idx = [i for i in range(len(d) - 18) if d[i:i + 8] == pat and d[i + 14:i + 18] == bytes.fromhex('1300f000')]
    assert len(idx) == 2, idx
    for i in idx:
        d[i + 6:i + 8] = struct.pack('<h', -48 + n)
    return bytes(d)


if __name__ == '__main__':
    a = sys.argv[1:]
    if a[0] == '--shift':
        n, src, dst = int(a[1]), a[2], a[3]
        open(dst, 'wb').write(shift(open(src, 'rb').read(), n))
    else:
        src, dst = a[:2]
        open(dst, 'wb').write(patch(open(src, 'rb').read()))
    print('wrote', dst)

#!/usr/bin/env python3
"""縮短 SH 的 PE 檔頭，多出 1 KB 給 CODE（檔案仍 < 65,536）。

FA 的 SH 檔頭通常是 0x400（CODE 從 0x400 開始）再加一個只有 23 bytes 'DX' 標記的 $$DOSX 區段。
原廠／第三方 SH 裡已有不帶 $$DOSX、檔頭 0x200 的檔案（AWACS、EIFFEL、CAPTL、TKY_TW…，CODE 也有 1,169 個從 0x200 開始），
所以：拿掉 $$DOSX（只有它是最後一個區段、沒有資料目錄指向它時），SizeOfHeaders = 0x200，所有區段的檔案位置往前 0x200。
各區段的 VA 不變，CODE 內容一個 byte 都不動。
用法：python3 sh_hdr_shrink.py IN.SH OUT.SH
"""
import struct, sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections


def shrink(d):
    d = bytearray(d)
    pe, opt, secs = pe_sections(d)
    soh = struct.unpack_from('<I', d, pe + 24 + 60)[0]
    if secs[-1]['name'] == '$$DOSX':
        dd = [struct.unpack_from('<II', d, pe + 24 + 96 + 8 * i) for i in range(16)]
        last = secs[-1]
        assert not any(last['va'] <= a < last['va'] + max(last['vs'], 1) for a, n in dd if n), 'data directory points into $$DOSX'
        assert last['ro'] + last['rs'] == len(d), '$$DOSX is not at the end of the file'
        del d[last['ro']:]
        d[last['hdr']:last['hdr'] + 40] = bytes(40)
        struct.pack_into('<H', d, pe + 6, len(secs) - 1)
        struct.pack_into('<I', d, pe + 24 + 56, last['va'])          # SizeOfImage
        secs = secs[:-1]
    end = pe + 24 + opt + 40 * len(secs)
    assert end <= 0x200, hex(end)
    if soh == 0x200 and secs[0]['ro'] == 0x200:
        return bytes(d)
    assert soh == 0x400 and min(s['ro'] for s in secs) == 0x400 and not any(d[end:0x400]), 'unexpected header layout'
    struct.pack_into('<I', d, pe + 24 + 60, 0x200)
    for s in secs:
        struct.pack_into('<I', d, s['hdr'] + 20, s['ro'] - 0x200)
    return bytes(d[:0x200] + d[0x400:])


if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    a = open(src, 'rb').read(); b = shrink(a)
    open(dst, 'wb').write(b); print(dst, len(a), '->', len(b))

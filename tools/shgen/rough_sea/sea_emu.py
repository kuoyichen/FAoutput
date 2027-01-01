#!/usr/bin/env python3
"""Unicorn 檢查 sea_build 輸出：從 SH 開頭的 F0（CODE+0x14）跑 x86，假的 FA 全域（物件表、風速、時鐘），
確認 1) 寫入 obj+0x1F/+0x21 的角度隨風速/時間合理 2) 最後 ret 到 do_start_interp 跳板、堆疊上的下一個位元組碼 = CODE+0x1D。
用法：python3 sea_emu.py X.SH"""
import struct, sys, math, os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from sh_subdivide import pe_sections
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP, UC_X86_REG_EIP

d = open(sys.argv[1], 'rb').read()
pe, opt, secs = pe_sections(d)
STOP = 0x00EE0000


def run(wind, now, idx=3):
    mu = Uc(UC_ARCH_X86, UC_MODE_32)
    mu.mem_map(0, 0x100000)                                    # SH 映像（ImageBase 0）
    for s in secs:
        mu.mem_write(s['va'], d[s['ro']:s['ro'] + min(s['rs'], max(s['vs'], 1))])
    mu.mem_map(0x500000, 0x100000)                             # FA 全域
    mu.mem_map(0x700000, 0x10000)                              # 物件
    mu.mem_map(0x800000, 0x10000)                              # 堆疊
    mu.mem_map(STOP & ~0xFFF, 0x1000)
    obj = 0x700100
    mu.mem_write(0x580BEC, struct.pack('<H', idx)); mu.mem_write(0x553838, struct.pack('<H', 50))
    mu.mem_write(0x553848 + idx * 4, struct.pack('<I', obj))
    mu.mem_write(0x580E30, struct.pack('<i', wind)); mu.mem_write(0x552928, struct.pack('<i', now))
    # 所有 IAT 項目指到 STOP
    idata = next(s for s in secs if s['name'] == '.idata')
    for a in range(idata['va'], idata['va'] + idata['vs'], 4):
        if struct.unpack('<I', bytes(mu.mem_read(a, 4)))[0]: pass
    code = secs[0]
    c = d[code['ro']:code['ro'] + code['vs']]
    assert c[0x12:0x14] == b'\xF0\x00'
    # 照 FA 的載入器做（CVN68_X1 實機 dump）：重定位指到跳板（ff25 [IAT]）的 dword 改成 FA 的 do_start_interp（這裡 = STOP），
    # 然後把簽章之後（含跳板）全部清 0。所以只靠位置無關算出的跳板位址會跳進 0。
    thunks = {0x1000 + t for t in range(len(c) - 5) if c[t:t + 2] == b'\xff\x25'}
    rel = next(s_ for s_ in secs if s_['name'] == '.reloc')
    rva, rsz = struct.unpack_from('<II', d, pe + 24 + 96 + 40)
    q = rel['ro'] + rva - rel['va']
    while q < rel['ro'] + rva - rel['va'] + rsz:
        pg, sz = struct.unpack_from('<II', d, q)
        if sz < 8: break
        for k in range((sz - 8) // 2):
            e = struct.unpack_from('<H', d, q + 8 + 2 * k)[0]
            a = pg + (e & 0xFFF)
            if e >> 12 and struct.unpack('<I', bytes(mu.mem_read(a, 4)))[0] in thunks:
                mu.mem_write(a, struct.pack('<I', STOP))
        q += sz
    sig = c.rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1]))
    mu.mem_write(0x1000 + sig, bytes(len(c) - sig))
    esp = 0x808000
    mu.reg_write(UC_X86_REG_ESP, esp)
    last = []
    mu.hook_add(UC_HOOK_CODE, lambda u, a, s, ud: last.append(a))
    try:
        mu.emu_start(0x1000 + 0x14, STOP, count=20000)
    except Exception:
        k = next(i for i, x in enumerate(last) if i and not 0xfdbb <= x < 0x10000); print([hex(x) for x in last[k-12:k+3]]); raise
    assert mu.reg_read(UC_X86_REG_EIP) == STOP
    sp = mu.reg_read(UC_X86_REG_ESP)
    nxt = struct.unpack('<I', bytes(mu.mem_read(sp, 4)))[0]
    assert sp == esp - 4 and nxt == 0x1000 + 0x1D, (hex(sp), hex(nxt))
    p, r = struct.unpack('<hh', bytes(mu.mem_read(obj + 0x1F, 4)))
    y = struct.unpack('<i', bytes(mu.mem_read(obj + 0x15, 4)))[0]
    return p * 360 / 65536, r * 360 / 65536, y / 256


for wind in (7, 10, 20, 27, 35, 47):
    vals = [run(wind, t * 64) for t in range(0, 256 * 30 // 64)]      # 30 秒，每 1/4 秒
    pm = max(abs(v[0]) for v in vals); rm = max(abs(v[1]) for v in vals); hm = max(abs(v[2]) for v in vals)
    print(f'wind {wind:2d}: max pitch {pm:4.2f} deg, max roll {rm:4.2f} deg, max heave {hm:5.2f} ft')
    if wind <= 10 and os.environ.get('FORCE') != '1': assert pm == rm == hm == 0   # FORCE=1 的 X 版不看風速
    assert pm <= 3.01 and rm <= 5.01 and hm <= 10.01
a = run(47, 1000, 3); b = run(47, 1000, 4)
print('two ships same time differ:', a, b)
assert a != b
print('OK: F0 returns to next op 0x1D via the relocated do_start_interp (FA loader emulated)')

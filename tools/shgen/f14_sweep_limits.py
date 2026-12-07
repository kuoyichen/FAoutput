#!/usr/bin/env python3
"""F-14 後掠角上限調整（Kuoyi 2026-12-07）：原本的停機角度（75°）改成飛行中的最大後掠，停機改為再 +5°（80°）。

只改 f14_park_sweep.py（主體 SH）/ f14_shadow_sweep.py（影子 F14_S.SH）放進去的後掠子程式的兩個數值：
  * 飛行後掠：原本 hdg = s/4 + s/64（s = _PLswingWing 0..32767，最大 47.8° + 機翼本身 20° = 68°）
              改成 hdg = s * MAXHDG >> 15（s 滿時 = 舊停機的 55*182，即 75°）
  * 停機目標：mov ecx, 55*182 -> 60*182（80°）
機翼 C4 的軸心座標、面、頂點都不動。CE 標頭的可變翼係數改成 MAX_DEG，讓翼尖白線跟著翼尖。
用法：python3 f14_sweep_limits.py 輸入.SH 輸出.SH（環境變數 F14_MAX_DEG / F14_PARK_DEG，預設 52 / 56）
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

OLD_PARK = 55 * 182          # f14_park_sweep.py 放的停機值
# F14_1：飛行最大 75°（MAX_DEG 55 + 20）、停機 80°；F14_2（Kuoyi 2026-12-07）：兩者再 +2° -> 77° / 82°；F14_3：飛行最大 74°、停機 77°；F14_4：73° / 77° + 翼尖白線；F14_5：74° / 76°；F14_6：75° / 76°；F14_7：72° / 76°
MAX_DEG = float(os.environ.get('F14_MAX_DEG', 52))     # 不含機翼本身的 20°
PARK_DEG = float(os.environ.get('F14_PARK_DEG', 56))
MAXHDG = round(MAX_DEG * 182)
NEW_PARK = round(PARK_DEG * 182)
OLD_CALC = bytes.fromhex('89e8c1f802c1fd0601c5')          # mov eax,ebp; sar eax,2; sar ebp,6; add ebp,eax
NEW_CALC = b'\x69\xed' + struct.pack('<i', MAXHDG) + bytes.fromhex('c1fd0f') + b'\x90'   # imul ebp,ebp,MAXHDG; sar ebp,15; nop
assert len(NEW_CALC) == len(OLD_CALC)

def patch(d):
    d = bytearray(d)
    mov = b'\xb9' + struct.pack('<I', OLD_PARK)
    i = d.find(mov); assert i > 0 and d.find(mov, i + 1) < 0, '找不到唯一的停機後掠 mov ecx'
    j = d.rfind(OLD_CALC, 0, i); assert 0 < i - j < 0x120, '找不到後掠子程式的 s/4+s/64'
    assert d.count(OLD_CALC) == 1
    d[j:j + len(OLD_CALC)] = NEW_CALC
    d[i + 1:i + 5] = struct.pack('<I', NEW_PARK)
    # 翼尖白線（高 G 凝結尾）：CE 標頭的可變翼係數 = 飛行最大後掠的度數（FA 0x4A0196：角度 = 係數 × s × 182 / 32767，
    # 和上面 s * MAXHDG >> 15 同一條線），翼尖點才會跟著 SH 機翼的翼尖跑。原廠 48 對應舊的 s/4+s/64。
    from sh_subdivide import pe_sections
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    p = code['ro'] + 0xe
    if d[p:p + 2] == b'\xf2\x00': p += 4
    if d[p:p + 2] == b'\xce\x00':
        assert MAX_DEG == int(MAX_DEG), '係數只能是整數度'
        struct.pack_into('<h', d, p + 2 + 12, int(MAX_DEG))
    return bytes(d), j, i

if __name__ == '__main__':
    src, dst = sys.argv[1:3]
    out, j, i = patch(open(src, 'rb').read())
    open(dst, 'wb').write(out)
    print(f'{dst}: calc @{j:#x}, park @{i:#x}, max {MAXHDG/182.04:.1f}+20 deg, park {NEW_PARK/182.04:.1f}+20 deg')

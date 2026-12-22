#!/usr/bin/env python3
"""F-14 彈射時前輪縮短（Kuoyi 2026-12-22）：FA 在航艦起飛流程掛上彈射器（狀態 8）和彈射衝程（狀態 9）時讓機身
前傾，前輪會插進甲板。這兩個狀態時把前起落架零件（和牽引桿零件）的 C4 位置往上移 KNEEL 單位，看起來支柱變短；
離開狀態 9 就恢復。

  * 狀態 = 物件 +0xE3（FA.EXE 0x4BADB0 起飛流程，見 skill/FA_catapult.MD），物件 = [0x553848 + word[0x580BEC]*4]
  * v2（Kuoyi：支柱頂端露出機身很突兀）：前輪 C4 往上 KNEEL，但筒身頂端那圈點往下 KNEEL，頂端留在機身下；
    牽引桿 C4 不動，只把接支柱的前端兩點往上 KNEEL。
  * 前輪 F0（C4 (0,-6,69)）：`sar ax,1; mov [ebx+8],ax` 換成 call 子程式 + nop；牽引桿 F0（C4 (0,-5,50)）：
    `sar ax,3; mov [ebx+8],ax` 同樣換掉（那裡 ebx = C4+2）。子程式先做原本的收放角度，再依狀態寫 C4+4 的「上」座標。
    每畫一架都寫一次（共用位元組規則），所以甲板上多架 F-14 互不影響。
  * 子程式用 insert_blocks 放在簽章前（F14 CODE 原始大小還有 0x1AD 位元組空位，檔案大小不變，仍 < 65536）。
用法：python3 f14_cat_kneel.py 輸入.SH 輸出.SH [KNEEL]
"""
import os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections, insert_blocks
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])
# v3（Kuoyi：彈出去時要馬上恢復，原本到艦首才恢復）：只在狀態 8（掛上彈射器等待）縮短，狀態 9 衝程一開始就恢復
# (F0 裡要換掉的位元組, C4 的原始位置)
SITES = {'nose': (bytes.fromhex('66d1f8') + bytes.fromhex('66894308'), (0, -6, 69)),
         'bar': (bytes.fromhex('66c1f803') + bytes.fromhex('66894308'), (0, -5, 50))}


def find_c4(c, pos):
    hits = [i for i in range(len(c) - 16) if c[i] == 0xC4 and c[i + 1] == 0 and struct.unpack_from('<3h', c, i + 2) == pos]
    assert len(hits) == 1, (pos, hits)
    return hits[0]


def sub(sar, writes, kneel):
    """writes = [(相對 ebx 的位移, 原值, 狀態 8/9 時加的倍數)]"""
    body = "\n".join(f"""
        mov ax, {base}
        test dl, dl
        jz s_{i}
        add ax, {mul * kneel}
    s_{i}:
        mov word ptr [ebx + {off}], ax""" for i, (off, base, mul) in enumerate(writes))
    return f"""
        {sar}
        mov word ptr [ebx + 8], ax
        push ecx
        push edx
        movzx ecx, word ptr [0x580bec]
        mov ecx, dword ptr [ecx*4 + 0x553848]
        mov cl, byte ptr [ecx + 0xe3]
        cmp cl, 8
        sete dl
        {body}
        pop edx
        pop ecx
        ret
    """


def part_82(c, c4):
    """C4 目標零件的 82：直接是 82，或是 F0（輪子轉動）裡 push 的位址"""
    t = c4 + 16 + struct.unpack_from('<h', c, c4 + 14)[0]
    if c[t] == 0x82: return t
    assert c[t] == 0xF0
    k = c.index(bytes.fromhex('68'), c.index(bytes.fromhex('61 9d'), t)) 
    return struct.unpack_from('<I', c, k + 1)[0] - 0x1000


def main():
    src, dst = sys.argv[1], sys.argv[2]
    kneel = int(sys.argv[3]) if len(sys.argv) > 3 else 3
    d = bytearray(open(src, 'rb').read())
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    tail = c.rfind(SIG); assert tail > 0
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    blk, calls = bytearray(), []
    for name, (old, pos) in SITES.items():
        at = find_c4(c, pos)
        # F0 在 C4 前面：push C4 位址的地方之前找要換的位元组
        k = c.rfind(old, at - 0x40, at)
        assert k > 0 and c[at - 11] == 0x68 and struct.unpack_from('<I', c, at - 10)[0] == code['va'] + at, (name, hex(at))
        sar = 'sar ax, 1' if name == 'nose' else 'sar ax, 3'
        # ebx = F0 的 `call $+5; pop ebx; add ebx, imm32` → ebx 相對 C4 的位移（牽引桿是 C4+2）
        q = c.rfind(bytes.fromhex('e8000000005b81c3'), at - 0x40, k); assert q > 0
        ebx = q + 5 + struct.unpack_from('<i', c, q + 8)[0]
        v = part_82(c, at); assert c[v] == 0x82
        n = struct.unpack_from('<H', c, v + 2)[0]
        V = [struct.unpack_from('<3h', c, v + 6 + 6 * i) for i in range(n)]
        up = lambda i: v + 6 + 6 * i + 4 - ebx
        if name == 'nose':
            # C4 往上 KNEEL；筒身頂端（up -1 那圈）往下 KNEEL → 頂端留在機身下，只縮短下半段
            top = [i for i in range(n) if V[i][2] == -1]; assert len(top) == 4, top
            writes = [(at + 4 - ebx, pos[1], 1)] + [(up(i), -1, -1) for i in top]
        else:
            # 牽引桿 C4 不動：只把接在支柱上的前端兩點往上 KNEEL（後端接機身不動）
            front = [i for i in range(n) if V[i][1] >= 20]; assert len(front) == 2, V
            writes = [(up(i), V[i][2], 1) for i in front]
        enc, _ = ks.asm(sub(sar, writes, kneel), 0)
        calls.append((k, len(old), tail + len(blk)))
        blk += bytes(enc)
    assert len(blk) <= 0x1AD - 16, len(blk)
    for k, n, target in calls:
        rel = target - (k + 5)
        c[k:k + n] = b'\xe8' + struct.pack('<i', rel) + b'\x90' * (n - 5)
    d[code['ro']:code['ro'] + code['vs']] = c
    out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk))
    assert len(out) == len(d) and len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(dst, len(out), 'block', len(blk), 'kneel', kneel)


if __name__ == '__main__':
    main()

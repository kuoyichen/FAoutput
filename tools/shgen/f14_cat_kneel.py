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
# v4（Kuoyi：立即恢復有點突兀）：離開狀態 8 後用 1 秒線性恢復（每架飛機一格進度表）
# (F0 裡要換掉的位元組, C4 的原始位置)
SITES = {'nose': (bytes.fromhex('66d1f8') + bytes.fromhex('66894308'), [(0, -6, 69), (0, -6, 57), (0, -6, 54), (0, -14, 63)]),  # F-14、F/A-18、E-2
         'bar': (bytes.fromhex('66c1f803') + bytes.fromhex('66894308'), [(0, -5, 50), (0, -6, 48)])}
# 收放角度的原始指令（照原樣在子程式裡重做）：F-14/F-18 `sar ax,1`，E-2 `sar ax,1; neg ax`
VARIANTS = {'nose': [(bytes.fromhex('66d1f866894308'), 'sar ax, 1'), (bytes.fromhex('66d1f866f7d866894308'), 'sar ax, 1\n        neg ax')],
            'bar': [(bytes.fromhex('66c1f80366894308'), 'sar ax, 3')]}


def find_c4(c, poss, optional=False):
    hits = [(i, p) for p in poss for i in range(len(c) - 16) if c[i] == 0xC4 and c[i + 1] == 0 and struct.unpack_from('<3h', c, i + 2) == p]
    if optional and not hits: return None, None
    assert len(hits) == 1, (poss, hits)
    return hits[0]


RESTORE_TICKS = 256          # 遊戲時鐘 [0x552928]（256 = 1 秒）：彈射後 1 秒內慢慢恢復原長（Kuoyi v4）
TBL_N = 16                   # 每架飛機一格（物件編號 & 15）：編號、進度 0..256、上次時間


def amt(tbl_rel, kneel):
    """回傳 edx = 目前縮短量（0..KNEEL）。狀態 8 → 直接 KNEEL；離開後 RESTORE_TICKS 內線性回到 0。
    tbl_rel = 表相對 call 回到點的位移"""
    return f"""
        push eax
        push ecx
        push esi
        push edi
        call an
    an:
        pop edi
        movzx ecx, word ptr [0x580bec]
        mov esi, dword ptr [ecx*4 + 0x553848]
        xor edx, edx
        cmp byte ptr [esi + 0xe3], 8
        sete dl
        shl edx, 8
        mov eax, ecx
        and eax, {TBL_N - 1}
        lea edi, [edi + eax*8 + {tbl_rel}]
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne asnap
        mov esi, eax
        sub esi, dword ptr [edi + 4]
        cmp esi, 256
        ja asnap
        mov dword ptr [edi + 4], eax
        movzx eax, word ptr [edi + 2]
        cmp edx, eax
        jae aset
        imul esi, esi, {256 * 256 // RESTORE_TICKS}
        shr esi, 8
        sub eax, esi
        cmp eax, edx
        jge ast
    aset:
        mov eax, edx
        jmp ast
    asnap:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov eax, edx
    ast:
        mov word ptr [edi + 2], ax
        imul eax, eax, {kneel}
        add eax, 128
        shr eax, 8
        mov edx, eax
        pop edi
        pop esi
        pop ecx
        pop eax
        ret
    """


def sub(sar, writes, amt_rel):
    """writes = [(相對 ebx 的位移, 原值, ±1)]；amt_rel = 縮短量程式相對 call 結尾的位移"""
    body = "\n".join(f"""
        mov ax, {base}
        {'add' if mul > 0 else 'sub'} ax, dx
        mov word ptr [ebx + {off}], ax""" for i, (off, base, mul) in enumerate(writes))
    return f"""
        {sar}
        mov word ptr [ebx + 8], ax
        push edx
        call amt_call
    amt_call:
        {body}
        pop edx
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
    # 區塊：縮短量程式 | 表 | 前輪子程式 | 牽引桿子程式
    A = bytes(ks.asm(amt(0, kneel), 0)[0])
    for _ in range(4):
        an = A.find(bytes.fromhex('e8000000005f')) + 5        # call 的回到點
        A2 = bytes(ks.asm(amt(len(A) - an, kneel), 0)[0])
        if len(A2) == len(A): A = A2; break
        A = A2
    assert A.find(bytes.fromhex('e8000000005f')) + 5 == an
    blk = bytearray(A + bytes(8 * TBL_N)); calls = []
    for name, (old, pos) in SITES.items():
        at, pos = find_c4(c, pos, optional=(name == 'bar'))
        if at is None: continue                       # E-2 沒有牽引桿零件
        # F0 在 C4 前面：push C4 位址的地方之前找要換的位元组
        for old, sar in VARIANTS[name]:
            k = c.rfind(old, at - 0x40, at)
            if k > 0: break
        assert k > 0 and c[at - 11] == 0x68 and struct.unpack_from('<I', c, at - 10)[0] == code['va'] + at, (name, hex(at))
        # ebx = F0 的 `call $+5; pop ebx; add ebx, imm32` → ebx 相對 C4 的位移（牽引桿是 C4+2）
        q = c.rfind(bytes.fromhex('e8000000005b81c3'), at - 0x40, k); assert q > 0
        ebx = q + 5 + struct.unpack_from('<i', c, q + 8)[0]
        v = part_82(c, at); assert c[v] == 0x82
        n = struct.unpack_from('<H', c, v + 2)[0]
        V = [struct.unpack_from('<3h', c, v + 6 + 6 * i) for i in range(n)]
        up = lambda i: v + 6 + 6 * i + 4 - ebx
        if name == 'nose':
            # C4 往上 KNEEL；筒身頂端（up -1 那圈）往下 KNEEL → 頂端留在機身下，只縮短下半段
            tz = max(v_[2] for v_ in V)
            top = [i for i in range(n) if V[i][2] == tz]                                  # 筒身頂端那圈（F-14 up -1、F/A-18 up 2）
            if len(top) != 4:                          # E-2：支柱頂端 + 斜撐上端點都在頂端 6 單位內，一起留在機身
                top = [i for i in range(n) if V[i][2] >= tz - 6]
            assert len(top) >= 4, top
            writes = [(at + 4 - ebx, pos[1], 1)] + [(up(i), V[i][2], -1) for i in top]
        else:
            # 牽引桿 C4 不動：只把接在支柱上的前端兩點往上 KNEEL（後端接機身不動）
            fmax = max(v_[1] for v_ in V)
            front = [i for i in range(n) if V[i][1] >= fmax - 1]; assert len(front) == 2, V
            writes = [(up(i), V[i][2], 1) for i in front]
        S0 = bytes(ks.asm(sub(sar, writes, 0), 0)[0])
        ca = S0.find(bytes.fromhex('e8')); at_sub = len(blk)
        enc = bytearray(S0)
        enc[ca + 1:ca + 5] = struct.pack('<i', 0 - (at_sub + ca + 5))      # call 縮短量程式（區塊開頭）
        calls.append((k, len(old), at_sub))
        blk += bytes(enc)
    # 放哪裡：CODE 原始大小還有空位就插在簽章前；不夠（F14B/J/S/W）就把副油箱狀態表從 128 架砍成 64 架
    # （`and edx,0x7f` → 0x3f，同 F18 的做法），放在空出來的表尾 2 KB
    insert = code['rs'] - code['vs'] >= len(blk) + 16 or len(d) + 0x200 < 65536     # F18（62,464 B）可以多一個 0x200
    if insert: base = tail
    else:
        q = c.find(bytes.fromhex('e8000000005e81c6')); assert q > 0 and c[q + 12:q + 14] == bytes.fromhex('83e2') and c[q + 14] in (0x7f, 0x3f), 'fall-tank table not found'
        tbl = q + 5 + struct.unpack_from('<i', c, q + 8)[0]
        base = tbl + 0x800
        assert c[tbl:tbl + 0x1000] == bytes(0x1000) and len(blk) <= 0x800
        c[q + 14] = 0x3f
    for k, n, target in calls:
        rel = base + target - (k + 5)
        c[k:k + n] = b'\xe8' + struct.pack('<i', rel) + b'\x90' * (n - 5)
    if insert:
        d[code['ro']:code['ro'] + code['vs']] = c
        out = insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blk))
    else:
        c[base:base + len(blk)] = blk
        d[code['ro']:code['ro'] + code['vs']] = c
        out = bytes(d)
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out)
    print(dst, len(out), 'block', len(blk), 'kneel', kneel, 'insert' if insert else 'tank-table tail %#x' % base)


if __name__ == '__main__':
    main()

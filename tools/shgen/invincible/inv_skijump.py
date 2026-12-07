#!/usr/bin/env python3
"""INVINC.SH 滑跳甲板 x86（不改 FA.EXE）：船的高 LOD 一開頭的 F0 區塊，每次畫船時檢查玩家飛機：
  在本船 1280 呎內、離地 < 40 呎、腳下的面（obj+0x2F）比甲板高 1..31 單位（= 踩在滑跳甲板的階梯上）
  → 把飛機的俯仰角 obj+0x193（deg<<8，= FA 工作區 0x50D013）拉到該處坡度（0..11.6 度）。
FA 的地面程式在高速時不會把機頭往下拉（0x477444），位置用 俯仰−攻角 的方向前進（0x476E7C），
所以飛機會順著坡度抬頭、爬升，離開唇口時帶著約 12 度的爬升角飛出去。只作用在玩家飛機。
FA 位址：物件表 0x553848，正在畫的物件 word[0x580BEC]，玩家 word[0x520A1C]；物件 +0x11/+0x15/+0x19 位置 <<8。"""
import math, struct
from keystone import Ks, KS_ARCH_X86, KS_MODE_32

def table(deck_h=148, H=33.6, L=308.0, kmax=31, sh=0):
    """k = 腳下高度 − 甲板（世界單位）→ 坡度角 *16（byte）；sh>0 時表格索引 = k>>sh（ELIZ 坡高 67 單位）"""
    out = []
    for i in range((kmax >> sh) + 1):
        k = (i << sh) + ((1 << sh) >> 1)
        t = math.sqrt(min(1.0, k / H)) if k > 0 else 0.0
        out.append(min(255, int(round(math.degrees(math.atan(2 * H * t / L)) * 16))))
    return bytes(out)

def f0_block(base_off, code_va, thunk_va, deck_h=148, kmax=31, H=33.6, L=308.0, sh=0, rng=0x50000, vz=0, lipk=0):
    """base_off = 本區塊（F0 00）在 CODE 裡的位移。回傳 (bytes, reloc 位移清單, 下一個位元組碼位移)
    vz>0（ELIZ_8 起）：腳下高度 k >= lipk（唇口前最後幾階）時，把飛機的垂直速度 obj+0x17B（= 0x50CFFB，fps<<8，
    正 = 往下；FA 用它積分升力不足的下沉，限 PLANE[14]/[15]）設成至少往上 vz fps，模擬滑跳出唇的拋物線。"""
    ks = Ks(KS_ARCH_X86, KS_MODE_32)
    def asm(next_va):
        src = f"""
        pushfd
        pushad
        movzx eax, word ptr [0x580BEC]
        mov esi, dword ptr [eax*4 + 0x553848]
        movzx eax, word ptr [0x520A1C]
        mov edi, dword ptr [eax*4 + 0x553848]
        test esi, esi
        jz done
        test edi, edi
        jz done
        cmp esi, edi
        je done
        mov eax, dword ptr [edi + 0x11]
        sub eax, dword ptr [esi + 0x11]
        cdq
        xor eax, edx
        sub eax, edx
        cmp eax, {rng:#x}
        jae done
        mov eax, dword ptr [edi + 0x19]
        sub eax, dword ptr [esi + 0x19]
        cdq
        xor eax, edx
        sub eax, edx
        cmp eax, {rng:#x}
        jae done
        mov eax, dword ptr [edi + 0x15]
        sub eax, dword ptr [edi + 0x2F]
        cmp eax, 0x2800
        jg done
        mov eax, dword ptr [edi + 0x2F]
        sub eax, dword ptr [esi + 0x15]
        sar eax, 8
        sub eax, {deck_h}
        jle done
        cmp eax, {kmax}
        jg done
        {{VZCODE}}
        {'shr eax, %d' % sh if sh else ''}
        call here
        here:
        pop ebx
        movzx ecx, byte ptr [ebx + eax + TBLOFF]
        shl ecx, 4
        cmp dword ptr [edi + 0x193], ecx
        jge done
        mov dword ptr [edi + 0x193], ecx
        done:
        popad
        popfd
        push 0x11111111
        push 0x22222222
        ret
        """
        vzc = '' if not vz else f'''
        cmp eax, {lipk}
        jl novz
        cmp dword ptr [edi + 0x17B], {-vz * 256}
        jle novz
        mov dword ptr [edi + 0x17B], {-vz * 256}
        novz:'''
        return src.replace('{VZCODE}', vzc)
    # 兩次組譯：先求 here→表格的距離
    src = asm(0)
    enc, _ = ks.asm(src.replace('TBLOFF', '0x7f'))
    code = bytes(enc)
    here = code.index(bytes([0x5b, 0x0f, 0xb6]))          # pop ebx; movzx
    tbl_rel = len(code) - here
    enc, _ = ks.asm(src.replace('TBLOFF', hex(tbl_rel)))
    code = bytes(enc)
    assert len(code) - code.index(bytes([0x5b, 0x0f, 0xb6])) == tbl_rel
    blob = bytearray(b'\xF0\x00' + code + table(deck_h, H, L, kmax, sh))
    nxt = base_off + len(blob)
    p1 = blob.index(b'\x68\x11\x11\x11\x11'); p2 = blob.index(b'\x68\x22\x22\x22\x22')
    struct.pack_into('<I', blob, p1 + 1, code_va + nxt); struct.pack_into('<I', blob, p2 + 1, thunk_va)
    return bytes(blob), [base_off + p1 + 1, base_off + p2 + 1], nxt

if __name__ == '__main__':
    print([round(b / 16, 2) for b in table()])
    b, r, n = f0_block(0x8c, 0x1000, 0x1234)
    print(len(b), [hex(x) for x in r], hex(n))

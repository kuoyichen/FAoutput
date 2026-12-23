#!/usr/bin/env python3
"""惡劣海象：航艦甲板隨任務風速俯仰 / 滾轉（不改 FA.EXE）。見 ship_sea.c。

用法：python3 sea_build.py SH/CVN68.SH 輸出.SH [KEY=值 ...]          航艦本身：寫姿態（ship_sea.c）
      python3 sea_build.py SH/CVN68T.SH 輸出.SH MODE=deck [KEY=值 ...] 艦島：甲板飛機每幀重掃地面 + 附掛物件跟著轉（ship_deck.c，見 DECK_DEF）
  W0 / W1   風速（任務檔 wind 的第二個數字）從 W0 開始晃，到 W1 最大（預設 10 / 45）
  PMAX/RMAX 最大俯仰 / 滾轉度數（預設 3 / 5）
  T1..T4    俯仰兩個週期、滾轉兩個週期（秒，預設 9 5.3 12 7.1）
  FORCE=1   不看風速，固定最大（試驗用）

做法：WASP 容器 SH 開頭的 `42 00 "wasp.asm" 00`（註解，11 位元組，FA 跳過）換成
`F0 00 E9 rel32`：每次畫船都先跳到簽章前新加的 x86（pushfd/pushad → ship_sea(參數表) → popad/popfd →
位置無關地 push 下一個位元組碼（原本的 7A）+ push 跳板絕對位址（加一個重定位，FA 載入時改成 do_start_interp）→ ret）。
"""
import os, struct, subprocess, sys, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
SHGEN = os.path.dirname(HERE)
sys.path[:0] = [SHGEN, os.path.join(SHGEN, 'ship_wake')]
from sh_subdivide import pe_sections, insert_blocks
from f18g_growler import grow_vas
from rotor_stop import asm, SIG
from wake_curve import find_hooks

DEF = dict(W0=10.0, W1=45.0, PMAX=3.0, RMAX=5.0, T1=9.0, T2=5.3, T3=12.0, T4=7.1, FORCE=0)
P_N = 9                      # ship_sea.c 的 P_N
# MODE=deck（艦島 SH，ship_deck.c）：單位 = F2 單位（世界 >>8），預設 = CVN68.SH 的 F2 盒（x ±417、y 0..300、前後 -1616..1656）+ 餘裕
DECK_DEF = dict(RNEAR=6000, BX=440, ZMIN=-1700, ZMAX=1750, YMIN=40, YMAX=420, AYMIN=150, AYMAX=320, AGL=64, NSLOT=24, CAT=1, LDECK=200, BOW0=1100, BOW1=1550, LIFT=0, PRESS=0.0)
D_N = 17


def deck_params(P):
    k = ('RNEAR', 'BX', 'ZMIN', 'ZMAX', 'YMIN', 'YMAX', 'AYMIN', 'AYMAX', 'AGL')
    v = [round(P[x]) << 8 for x in k] + [int(P['NSLOT']), 0, int(P['CAT'])] + [round(P[x]) << 8 for x in ('LDECK', 'BOW0', 'BOW1')] + [int(P['LIFT']), round(P['PRESS'] * 256)]
    assert len(v) == D_N
    return struct.pack('<%di' % D_N, *v) + bytes(24 * int(P['NSLOT'])) + bytes(12 * 8)   # + Rest[NREST]


def compile_c(src='ship_sea.c', fn='ship_sea'):
    with tempfile.TemporaryDirectory() as td:
        o = os.path.join(td, 's.o'); b = os.path.join(td, 's.bin')
        subprocess.run(['gcc', '-m32', '-Os', '-ffreestanding', '-fno-pic', '-fno-pie', '-fno-stack-protector',
                        '-fno-asynchronous-unwind-tables', '-mno-sse', '-fno-jump-tables', '-fno-builtin', '-c',
                        os.path.join(HERE, src), '-o', o], check=True)
        rel = subprocess.run(['objdump', '-r', o], capture_output=True, text=True).stdout
        assert 'R_386' not in rel, rel
        sym = subprocess.run(['nm', o], capture_output=True, text=True).stdout
        off = int(next(l.split()[0] for l in sym.splitlines() if l.endswith(' ' + fn)), 16)
        subprocess.run(['objcopy', '-O', 'binary', '-j', '.text', o, b], check=True)
        return off, open(b, 'rb').read()


def params(P):
    deg = lambda a: round(a * 65536 / 360)
    v = [round(P['W0']), round(P['W1']), int(P['FORCE']), deg(P['PMAX']), deg(P['RMAX']),
         round(P['T1'] * 256), round(P['T2'] * 256), round(P['T3'] * 256), round(P["T4"] * 256)]
    assert len(v) == P_N and v[1] > v[0] and max(v[3], v[4]) < 8192
    return struct.pack('<%di' % P_N, *v)


def build(src, P):
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    assert [s['name'] for s in secs] == ['CODE', '.idata', '.reloc', '$$DOSX'], '只支援 WASP 容器'
    code = secs[0]
    c = bytes(d[code['ro']:code['ro'] + code['vs']])
    assert c[0x12:0x1D] == b'\x42\x00wasp.asm\x00', ('開頭不是 42 "wasp.asm" 註解（已經加過海象？）', c[0x0E:0x20].hex())
    sig = c.rfind(SIG)
    H = find_hooks(bytearray(c), sig)
    thunk = H['thunk']; assert thunk is not None and thunk > sig and c[thunk:thunk + 2] == b'\xff\x25'

    deck = P.get('MODE') == 'deck'
    cfn, cbin = compile_c('ship_deck.c', 'ship_deck') if deck else compile_c()
    pblob = deck_params(P) if deck else params(P)
    # 新區塊 = 包裝 x86 | C 函式 | 參數表（全部插在簽章 sig 之前；簽章之後的東西往後移 L）
    wl = 0
    for _ in range(8):                                       # 長度會隨位移大小（disp8/disp32）變，反覆到穩定
        cbase = wl + (-wl) % 4
        pbase = cbase + len(cbin); pbase += (-pbase) % 4
        blk_len = pbase + len(pblob)
        L = blk_len + (-blk_len) % 4
        w = asm_wrap(sig, thunk, L, cbase + cfn, pbase, 0)
        if len(w) == wl: break
        wl = len(w)
    else: raise RuntimeError('wrapper length not stable')
    blk = bytearray(w + bytes(cbase - wl) + cbin + bytes(pbase - cbase - len(cbin)) + pblob + bytes(L - blk_len))

    # 需要的話先把 CODE 後面的區段往上移（VA），再從新檔重讀 CODE（跳板 IAT 已被 grow_vas 改過）
    nxt = min(s['va'] for s in secs if s['va'] > code['va'])
    need = 0x1000 + len(c) + L - nxt
    g = 0 if need <= 0 else (need + 0xFFF) // 0x1000 * 0x1000
    d2 = grow_vas(d, g) if g else d
    pe2, _, secs2 = pe_sections(d2)
    code2 = secs2[0]
    c2 = bytearray(d2[code2['ro']:code2['ro'] + code2['vs']])
    # 42 註解 → F0 00 E9 rel32（跳到 sig 的新區塊），剩下 4 位元組不會執行
    hook = b'\xF0\x00\xE9' + struct.pack('<i', sig - (0x14 + 5)) + b'\x90' * 4
    c2[0x12:0x1D] = hook
    out = insert_blocks(bytearray(d2), pe2, secs2, code2, c2, sig, bytes(blk), extra_relocs=[wl - 5])
    info = dict(sig=hex(sig), L=L, grow=g, cfn=hex(sig + cbase + cfn), params=hex(sig + pbase), size=len(out))
    return bytes(out), info


def asm_wrap(sig, thunk, L, cfn_off, pbase, _):
    """包裝 x86（位於 CODE 位移 sig）：cfn_off / pbase = 相對區塊開頭"""
    va = 0x1000 + sig
    src = f"""
        pushfd
        pushad
        call h
    h:
        pop ebx
        lea eax, [ebx + {pbase - 7}]
        push eax
        call {va + cfn_off}
        add esp, 4
        popad
        popfd
        call g
    g:
        pop eax
        lea ecx, [eax + GNEXT]
        push ecx
        push GTHUNK
        ret
    """
    # g 的位置：先用 0 組譯找 pop eax（58）在 call g 之後
    b = asm(src.replace('GNEXT', '0x7fffffff').replace('GTHUNK', '0x7fffffff'), va)
    # 跳板一定要用絕對位址 + 重定位（push imm32）：FA 載入 SH 時把指向跳板的重定位改成 FA 的 0x4D4240，
    # 然後把簽章之後（含跳板）清成 0。位置無關算出的跳板位址會跳進 0 → 跑出 SH 尾端當掉（CVN68_X1 實機 dump）。
    gpos = b.index(b'\x9d\xe8\x00\x00\x00\x00\x58') + 6          # popfd; call g; → g = pop eax
    b = bytearray(asm(src.replace('GNEXT', str(0x1D - (sig + gpos))).replace('GTHUNK', '0x12345678'), va))
    # keystone 會把 push 0xffxx 編成 push imm8（記憶裡的 keystone 錯誤）→ 手動填 imm32
    assert b[-6:] == b'\x68\x78\x56\x34\x12\xc3'
    struct.pack_into('<I', b, len(b) - 5, 0x1000 + thunk + L)
    b = bytes(b)
    assert b.index(b'\x9d\xe8\x00\x00\x00\x00\x58') + 6 == gpos
    assert b[-6] == 0x68 and struct.unpack_from('<I', b, len(b) - 5)[0] == 0x1000 + thunk + L, b[-8:].hex()
    assert b[2:7] == b'\xe8\x00\x00\x00\x00' and b[7] == 0x5b      # call h; h: pop ebx（h = +7）
    return b


def parse_kv(args):
    P = dict(DEF); P.update(DECK_DEF); P['MODE'] = 'sea'
    for a in args:
        k, v = a.split('=')
        P[k] = v if k == 'MODE' else type(P[k])(v)
    return P


if __name__ == '__main__':
    kv = [a for a in sys.argv[1:] if '=' in a]
    args = [a for a in sys.argv[1:] if '=' not in a]
    out, info = build(args[0], parse_kv(kv))
    assert len(out) < 65536, len(out)
    open(args[1], 'wb').write(out)
    print(args[1], info)

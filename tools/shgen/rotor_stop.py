#!/usr/bin/env python3
"""螺旋槳 / 旋翼停止時顯示真的槳葉（AH-1 眼鏡蛇第一個試作）。

FA 的旋翼是 3 格貼圖的 `40 00` 動畫（一直在轉）。這支程式讓它：
  * 有動力（或離地）：照原本的模糊旋翼盤
  * 在地上、沒動力（實際推力 obj+0x1EE < 3%，或 HP = 0）：轉速慢慢降下來，看得到真的槳葉在轉，最後停住
  * 開油門：槳葉慢慢轉快，超過約 2.5 轉/秒（尾旋翼 0.5）就換回模糊盤
不改 FA.EXE。做法：
  1. 原檔沒有 .idata（AH1 就沒有）時先加一個只匯入 do_start_interp 的 .idata（照 EJECT.SH 的格式，
     main.dll；簽章後面加一個 `ff 25 [IAT]` 跳板）。檔頭放大到 0x400，各節重新排。
  2. 旋翼盤所在的 6C 節點（看眼睛在旋翼盤上方/下方、尾旋翼外側/內側）兩個分支改指到新的 F0 小程式：
     F0 呼叫共用的 update（算這架的轉速、角度，寫進槳葉 C4 的航向/俯仰），再依模式 push 原本的盤
     或新的槳葉區塊，回到位元組碼。槳葉 = C4 子零件（2 片平板槳葉，上下兩面分開，照原盤的上/下分支畫）。
  3. 每架的狀態表 32×16 B（物件索引、上次時鐘、角度、角速度），時鐘用 FA 遊戲時鐘 0x552928（1/256 秒，暫停會停）。
用法：python3 rotor_stop.py SH/AH1.SH out/AH1_1.SH
"""
import math, os, struct, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from sh_subdivide import pe_sections
from f14_nose import face_bytes

SIG = bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])

# ---- 機型設定 ----------------------------------------------------------------------------------
# hooks：(6C 節點位置, 'A'/'B' 分支, 原本目標, 槳葉畫完要接回的位置或 None = 1E 返回, 旋翼名, 'top'/'bot'/'out'/'in')
PROFILES = {
    'AH1': dict(
        rotors={
            # 主旋翼：2 葉，直徑 138（盤 ±69），轂在 (x 0, 上 19, 前 14)，弦長 8，停放時前後對齊（航向 0）
            'main': dict(axis='hdg', hub=(0, 19, 14), blades=2, r0=2, r1=69, chord=8, droop=2, col=157, ratio=1,
                         show_rev=2.5),
            # 尾旋翼：2 葉，半徑 13，在左側 x=4、前 -72、上 11，繞 x 軸（C4 俯仰），轉速 5 倍
            'tail': dict(axis='pitch', hub=(4, 11, -72), blades=2, r0=1, r1=13, chord=3, droop=0, col=157, ratio=5,
                         show_rev=2.5),
        },
        hooks=[
            (0x0cd9, 'A', 0x0d52, 0x0dbd, 'main', 'top'),
            (0x0cd9, 'B', 0x0ce6, None, 'main', 'bot'),
            (0x2545, 'A', 0x2552, 0x25c9, 'tail', 'out'),
            (0x2545, 'B', 0x267b, 0x26f2, 'tail', 'in'),
        ],
        rest_agl=22,          # 停在地上時 機身原點離地（F2 盒 ymin）
        slot=400,             # 槳葉頂點放在頂點表 400 以後（主 LOD 用 0..326）
        part_hdr=(200, 100, 200),
    ),
}

MAIN_REV = 5.4         # 全速主旋翼 轉/秒（AH-1S 324 rpm）
SPIN_UP_S = 8.0        # 0 → 全速
SPIN_DOWN_S = 15.0     # 全速 → 0
P_MIN = 3              # 實際推力 % 低於這個 = 沒動力
TICKS = 256            # 遊戲時鐘 1/256 秒


def U(rev_per_s):      # 角速度：航向單位(65536/轉) 每 tick，再 <<8
    return round(rev_per_s * 65536 / TICKS * 256)


# ---- 1. 加 .idata ----------------------------------------------------------------------------
def build_pe(hdr, code, idata_fn, relocs, dosx, code_va=0x1000):
    """hdr = 原檔前 0x200 位元組（DOS + PL 檔頭）；回傳 4 節（CODE .idata .reloc $$DOSX）的新檔。
    idata_fn(va) -> (bytes, import_dir_size)。relocs = CODE 內要重定位的 RVA 清單。"""
    al = lambda x, a: (x + a - 1) // a * a
    code_rs = al(len(code), 0x200)
    idata_va = al(code_va + len(code), 0x1000)
    idata, isz = idata_fn(idata_va)
    reloc_va = idata_va + 0x1000
    pages = {}
    for r in sorted(set(relocs)): pages.setdefault(r & ~0xFFF, []).append(0x3000 | (r & 0xFFF))
    rt = bytearray()
    for pg, es in sorted(pages.items()):
        if len(es) % 2: es.append(0)
        rt += struct.pack('<II', pg, 8 + 2*len(es)) + b''.join(struct.pack('<H', e) for e in es)
    reloc_rs = al(max(len(rt), 1), 0x200)
    dosx_va = reloc_va + al(reloc_rs, 0x1000)
    soi = dosx_va + 0x1000
    out = bytearray(hdr[:0x200]) + bytearray(0x200)
    pe = struct.unpack_from('<I', out, 0x3C)[0]
    opt = struct.unpack_from('<H', out, pe + 20)[0]
    struct.pack_into('<H', out, pe + 6, 4)
    ro = 0x400
    secs = [(b'CODE', len(code), code_va, code_rs, 0xE0000020, code),
            (b'.idata', len(idata), idata_va, al(len(idata), 0x200), 0xC0000040, idata),
            (b'.reloc', reloc_rs, reloc_va, reloc_rs, 0x42000040, rt),
            (b'$$DOSX', len(dosx), dosx_va, al(len(dosx), 0x200), 0x42000040, dosx)]
    body = bytearray()
    for k, (nm, vs, va, rs, ch, data) in enumerate(secs):
        h = pe + 24 + opt + 40*k
        out[h:h+40] = nm.ljust(8, b'\0') + struct.pack('<IIIIIIHHI', vs, va, rs, ro + len(body), 0, 0, 0, 0, ch)
        body += bytes(data) + bytes(rs - len(data))
    o = pe + 24
    struct.pack_into('<I', out, o + 4, code_rs)                # SizeOfCode
    struct.pack_into('<I', out, o + 56, soi)                   # SizeOfImage
    struct.pack_into('<I', out, o + 60, 0x400)                 # SizeOfHeaders
    struct.pack_into('<II', out, o + 96 + 8*1, idata_va, isz)  # 匯入表
    struct.pack_into('<II', out, o + 96 + 8*5, reloc_va, len(rt))
    return bytes(out + body)


def idata_one(name='do_start_interp', dll='main.dll'):
    """EJECT.SH 同格式：描述子 + 空描述子、OFT、IAT、dll 名、hint/name。回傳 (fn(va), IAT 第一格的偏移)"""
    def fn(va):
        oft, iat, dn, hn = 0x28, 0x30, 0x38, 0x44
        b = bytearray(0x44) + b'\0\0' + name.encode() + b'\0'
        struct.pack_into('<5I', b, 0, va + oft, 0, 0, va + dn, va + iat)
        struct.pack_into('<II', b, oft, va + hn, 0)
        struct.pack_into('<II', b, iat, va + hn, 0)
        b[dn:dn+len(dll)] = dll.encode()
        return bytes(b), 0x28
    return fn, 0x30


# ---- 2. 槳葉零件 -----------------------------------------------------------------------------
def blade_faces(R, side):
    """回傳 (頂點 (x, 前, 上) 清單, [(索引)] )。side：top/bot（主旋翼：朝上/朝下的面）、out/in（尾旋翼：朝 +x/−x）"""
    V, F = [], []
    for k in range(R['blades']):
        a = 2 * math.pi * k / R['blades']
        ca, sa = math.cos(a), math.sin(a)
        h = R['chord'] / 2
        quad = []
        for r, w in ((R['r0'], -h), (R['r1'], -h), (R['r1'], h), (R['r0'], h)):
            dz = -R['droop'] * (r - R['r0']) / (R['r1'] - R['r0'])
            if R['axis'] == 'hdg':      # 主旋翼：在 x-前 平面，葉片 k=0 朝前
                p = (w * ca + r * sa, r * ca - w * sa, dz)
            else:                       # 尾旋翼：在 前-上 平面，葉片 k=0 朝上，面朝 ±x
                p = (dz, w * ca - r * sa, r * ca + w * sa)
            V.append(tuple(round(t) for t in p)); quad.append(len(V) - 1)
        F.append(quad)
    want = {'top': (2, 1), 'bot': (2, -1), 'out': (0, 1), 'in': (0, -1)}[side]
    out = []
    for q in F:
        P = [V[i] for i in q]
        n = [0, 0, 0]
        for k in range(4):
            p, r = P[k], P[(k+1) % 4]
            n[0] += p[1]*r[2]-p[2]*r[1]; n[1] += p[2]*r[0]-p[0]*r[2]; n[2] += p[0]*r[1]-p[1]*r[0]
        # FA：(x,y,z) 下 ΣP×P 朝內 → 要讓 −n 朝 want
        if -n[want[0]] * want[1] < 0: q = q[::-1]
        out.append(q)
    return V, out


def part_bytes(R, side, slot, hdr):
    V, F = blade_faces(R, side)
    b = bytearray(struct.pack('<3h', *hdr))
    b += struct.pack('<BBHH', 0x82, 0, len(V), slot * 8) + b''.join(struct.pack('<3h', *v) for v in V)
    for q in F:
        b += face_bytes(0x661, R['col'], [slot + i for i in q], [V[i] for i in q])
    return bytes(b + b'\x00\x00'), 6           # 零件從 82 開始（範圍標頭在它前面 6 位元組）


# ---- 3. x86 -----------------------------------------------------------------------------------
def asm(src, va):
    from keystone import Ks, KS_ARCH_X86, KS_MODE_32
    enc, _ = Ks(KS_ARCH_X86, KS_MODE_32).asm(src, va)
    return bytes(enc)


def update_src(P, rel):
    """rel(name) = 該欄位相對 here 的位移。寫入 C4 角度欄位 + MODE 位元。"""
    main, tail = P['rotors']['main'], P['rotors']['tail']
    wmax = U(MAIN_REV)
    acc = max(1, round(wmax / (SPIN_UP_S * TICKS)))
    dec = max(1, round(wmax / (SPIN_DOWN_S * TICKS)))
    show_m = U(main['show_rev'] / main['ratio'])
    show_t = U(tail['show_rev'] / tail['ratio'])
    agl = (P['rest_agl'] + 8) << 8
    wr = []
    for nm, fld in rel('c4fields'):
        R = P['rotors'][nm]
        wr.append(f"mov eax, dword ptr [edi + 8]\n imul eax, eax, {R['ratio']}\n mov word ptr [ebx + {fld}], ax")
    wr = "\n".join(wr)
    return f"""
        call here
    here:
        pop ebx
        mov byte ptr [ebx + {rel('MODE')}], 0
        movzx ecx, word ptr [0x580bec]
        test ecx, ecx
        jz done
        cmp cx, word ptr [0x553838]
        jae done
        mov esi, dword ptr [ecx*4 + 0x553848]
        test esi, esi
        jz done
        cmp byte ptr [esi], 4
        jne done
        xor edx, edx
        mov eax, dword ptr [esi + 0x15]
        sub eax, dword ptr [esi + 0x2f]
        cmp eax, {agl}
        jg run
        cmp word ptr [esi + 0xe], 0
        je stopd
        cmp dword ptr [esi + 0x1ee], {P_MIN << 8}
        jl stopd
    run:
        inc edx
    stopd:
        mov edi, ecx
        and edi, 31
        shl edi, 4
        lea edi, [ebx + edi + {rel('TBL')}]
        mov eax, dword ptr [0x552928]
        cmp word ptr [edi], cx
        jne init
        mov ebp, eax
        sub ebp, dword ptr [edi + 4]
        cmp ebp, 256
        ja init
        mov dword ptr [edi + 4], eax
        mov eax, dword ptr [edi + 12]
        test edx, edx
        jz slow
        mov esi, ebp
        imul esi, esi, {acc}
        add eax, esi
        cmp eax, {wmax}
        jle stw
        mov eax, {wmax}
        jmp stw
    slow:
        mov esi, ebp
        imul esi, esi, {dec}
        sub eax, esi
        jns stw
        xor eax, eax
    stw:
        mov dword ptr [edi + 12], eax
        imul eax, ebp
        sar eax, 8
        add dword ptr [edi + 8], eax
        jmp outp
    init:
        mov word ptr [edi], cx
        mov dword ptr [edi + 4], eax
        mov dword ptr [edi + 8], 0
        neg edx
        and edx, {wmax}
        mov dword ptr [edi + 12], edx
    outp:
        {wr}
        mov eax, dword ptr [edi + 12]
        xor ecx, ecx
        cmp eax, {show_m}
        jge m1
        or cl, 1
    m1:
        cmp eax, {show_t}
        jge m2
        or cl, 2
    m2:
        mov byte ptr [ebx + {rel('MODE')}], cl
    done:
        ret
    """


def stub_bytes(at, upd, mode_va, bit, blades_va, orig_va, thunk_va):
    """F0 00；pushfd pushad；call update；popad popfd；test byte [MODE], bit；jz disc；
       push 槳葉；push thunk；ret；disc: push 原盤；push thunk；ret。回傳 (bytes, 需重定位的 CODE 偏移)"""
    b = bytearray(b'\xF0\x00\x9C\x60\xE8') + struct.pack('<i', upd - (at + 9)) + b'\x61\x9D'
    rel = []
    b += b'\xF6\x05'; rel.append(at + len(b)); b += struct.pack('<IB', mode_va, bit)
    b += b'\x74\x0B'
    for v in (blades_va, thunk_va): b += b'\x68'; rel.append(at + len(b)); b += struct.pack('<I', v)
    b += b'\xC3'
    for v in (orig_va, thunk_va): b += b'\x68'; rel.append(at + len(b)); b += struct.pack('<I', v)
    b += b'\xC3'
    return bytes(b), rel


def c4(at, pos, target):
    return struct.pack('<BB6h', 0xC4, 0, *pos, 0, 0, 0) + struct.pack('<h', target - (at + 16))


def build(src, prof):
    P = PROFILES[prof]
    d = open(src, 'rb').read()
    pe, opt, secs = pe_sections(d)
    names = [s['name'] for s in secs]
    assert names == ['CODE', '.reloc', '$$DOSX'], f'只處理沒有 .idata 的 SH：{names}'
    reloc_rva, reloc_sz = struct.unpack_from('<II', d, pe + 24 + 96 + 40)
    assert reloc_sz == 0, '原檔已有重定位，這版沒處理'
    code = next(s for s in secs if s['name'] == 'CODE')
    c = bytearray(d[code['ro']:code['ro'] + code['vs']])
    sig = bytes(c).rfind(SIG)
    assert sig > 0 and sig + 9 == len(c), 'CODE 結尾不是簽章'
    dosx = d[secs[2]['ro']:secs[2]['ro'] + secs[2]['vs']]

    # 原本的分支檢查
    for p6c, ab, orig, cont, nm, side in P['hooks']:
        assert c[p6c] == 0x6C and c[p6c+1] == 0
        tgt = p6c + 8 + struct.unpack_from('<h', c, p6c+6)[0] if ab == 'A' else p6c + 10 + struct.unpack_from('<h', c, p6c+8)[0]
        assert tgt == orig, (hex(p6c), ab, hex(tgt))
        assert c[orig] == 0x40 and c[orig+1] == 0, '原目標不是 40 動畫'

    VA = lambda off: 0x1000 + off
    B0 = sig
    # 版面：update | MODE(4) | TBL(512) | stubs | 槳葉區塊 | 零件
    # 先用假位移組一次 update 算長度
    fake = {'MODE': 0x1000, 'TBL': 0x1000, 'c4fields': [(h[4], 0x1000) for h in P['hooks']]}
    ulen = len(asm(update_src(P, lambda k: fake[k] if k != 'c4fields' else fake[k]), VA(B0))) + 16
    UPD = B0
    MODE = B0 + ulen + ((-ulen) % 4)
    TBL = MODE + 4
    ST = TBL + 32 * 16
    STUB_LEN = 2 + 2 + 5 + 2 + 7 + 2 + 11 + 11
    BL = ST + STUB_LEN * len(P['hooks'])
    # 槳葉區塊：C4 + (48 00 rel → cont | 1E)
    blk_at, parts = [], {}
    p = BL
    for h in P['hooks']:
        blk_at.append(p); p += 16 + (4 if h[3] is not None else 1)
    part_at = {}
    part_bin = bytearray()
    for h in P['hooks']:
        key = (h[4], h[5])
        if key in part_at: continue
        pb, off82 = part_bytes(P['rotors'][h[4]], h[5], P['slot'], P['part_hdr'])
        part_at[key] = p + len(part_bin) + off82
        part_bin += pb
    c4fields = []
    blocks = bytearray()
    for (p6c, ab, orig, cont, nm, side), at in zip(P['hooks'], blk_at):
        R = P['rotors'][nm]
        b = c4(at, R['hub'], part_at[(nm, side)])
        c4fields.append((nm, (at + (8 if R['axis'] == 'hdg' else 10))))
        if cont is not None: b += b'\x48\x00' + struct.pack('<h', cont - (at + 20))
        else: b += b'\x1e'
        blocks += b
    assert BL + len(blocks) == p
    here = UPD + 5
    vals = {'MODE': MODE - here, 'TBL': TBL - here, 'c4fields': [(nm, f - here) for nm, f in c4fields]}
    upd = asm(update_src(P, lambda k: vals[k]), VA(UPD))
    assert len(upd) <= ulen, (len(upd), ulen)
    upd = upd + b'\x90' * (MODE - UPD - len(upd))

    # 簽章 + 對齊 + 跳板
    end = p + len(part_bin)
    thunk = end + 9 + ((-(end + 9)) % 16)
    idfn, iat_off = idata_one()
    idata_va = (VA(thunk + 6) + 0xFFF) // 0x1000 * 0x1000
    stubs, relocs = bytearray(), []
    for k, (p6c, ab, orig, cont, nm, side) in enumerate(P['hooks']):
        at = ST + STUB_LEN * k
        bit = 1 if nm == 'main' else 2
        sb, rl = stub_bytes(at, UPD, VA(MODE), bit, VA(blk_at[k]), VA(orig), VA(thunk))
        assert len(sb) == STUB_LEN
        stubs += sb; relocs += [VA(r) for r in rl]
        # 6C 分支改指到 stub
        f = p6c + 6 if ab == 'A' else p6c + 8
        struct.pack_into('<h', c, f, at - (f + 2))
    new = bytes(c[:sig]) + upd + bytes(4) + bytes(512) + stubs + blocks + part_bin + SIG
    new += bytes(thunk - len(new)) + b'\xff\x25' + struct.pack('<I', idata_va + iat_off)
    relocs.append(VA(thunk + 2))
    assert len(new) == thunk + 6
    out = build_pe(d, new, idfn, relocs, dosx)
    pe2, _, secs2 = pe_sections(out)
    assert next(s for s in secs2 if s['name'] == '.idata')['va'] == idata_va
    info = dict(UPD=UPD, MODE=MODE, TBL=TBL, ST=ST, BL=BL, parts=part_at, thunk=thunk, c4=c4fields, relocs=relocs, size=len(out))
    return out, info


if __name__ == '__main__':
    src, dst = sys.argv[1], sys.argv[2]
    prof = sys.argv[3] if len(sys.argv) > 3 else os.path.basename(src).split('.')[0].upper()
    out, info = build(src, prof)
    assert len(out) < 65536
    open(dst, 'wb').write(out)
    print(dst, len(out), {k: (hex(v) if isinstance(v, int) else v) for k, v in info.items() if k != 'relocs'})

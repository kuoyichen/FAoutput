#!/usr/bin/env python3
"""F-14 主翼根部浮出翼套（Kuoyi 2026-12-18）。

原因：主 LOD 的 BSP 節點 105d（右）/1011（左）用一個 x≈±19、上傾 16° 的平面把「機身」和「主翼+平尾」分開。
主翼根部其實插在翼套裡（平面內側），眼睛在平面外側時（正上方、右上…）FA 先畫機身再畫主翼，主翼根部就蓋過翼套上表面；
從下方某些角度也一樣蓋過翼套下表面。
修法：在平面圖上和主翼（各種後掠角）重疊的機身上表面（法線朝上）和下表面（法線朝下）面，從機身群組搬到主翼旁邊：
  1. 原位置的面記錄開頭改成 38 跳過；
  2. 新區塊用 sh_subdivide.insert_blocks 插在簽章前（編輯器只讀簽章前的面）：
       N1: 6C up 4  A=[下表面群，由高到低]  B=N2
       N2: 6C up 4  A=[F0 跳回原本的主翼 C4]  B=[上表面群，由低到高]
     眼在上：下表面、主翼、上表面；眼在下：上表面、主翼、下表面（背面本來就剔除）。
     主翼 x86（後掠子程式）原本 push 主翼 C4 位址返回，改 push 新區塊。
  3. remove_dead/tools/shcompact.py 把跳過的死位元組收掉，檔案回到 65,024 以內。
注意：插入後簽章後面的 thunk 往後移 L，新區塊裡 F0 跳板的 thunk 要自己加 L（insert_blocks 不改新區塊的值）。
用法：python3 f14_glove_order.py 輸入.SH 輸出.SH 面清單.json（{"R":{"top":[CODE 位移..],"bot":[..]},"L":...}，照繪製順序）
"""
import json, struct, sys, os, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from sh_subdivide import pe_sections, parse_face, insert_blocks

THR = 4                                   # 主翼平面高度（up）
WING_POS = {'R': (32, 4, 16), 'L': (-32, 4, 16)}   # 主翼 C4 的位置（x, up, fwd）
COMPACT = os.path.join(HERE, '..', '..', 'remove_dead', 'tools', 'shcompact.py')


def code_of(d):
    pe, opt, secs = pe_sections(d)
    code = next(s for s in secs if s['name'] == 'CODE')
    return pe, secs, code, bytearray(d[code['ro']:code['ro'] + code['vs']])


def wing_hooks(c, va, side):
    """主翼 C4 的位移，和 x86 裡 `push <C4 VA>; push thunk; ret` 的 push 位置（各 LOD 都有一個）。"""
    pos = struct.pack('<hhh', *WING_POS[side])
    hits = []
    for w in range(len(c) - 16):
        if c[w] == 0xC4 and c[w + 1] == 0 and c[w + 2:w + 8] == pos:
            push = b'\x68' + struct.pack('<I', va + w)
            i = c.find(push)
            if i > 0 and c[i + 5] == 0x68 and c[i + 10] == 0xC3:
                hits.append((w, i))
    return hits


MAIN = {'R': 0x3510, 'L': 0x3754}   # 主 LOD 的主翼 C4（原始 F14.SH 的 CODE 位移）；壓縮後用它在清單裡的序號找回來


def skip_faces(d, sel):
    pe, secs, code, c = code_of(d)
    recs = {}
    for side in ('R', 'L'):
        hs = [w for w, _ in wing_hooks(c, code['va'], side)]
        main = {k: int(v, 16) for k, v in sel['main'].items()} if sel.get('main') else MAIN
        recs[side + 'rank'] = hs.index(main[side])
    for side in ('R', 'L'):
        for k in ('top', 'bot', 'wall', 'pre'):
            out = []
            for o in sel[side].get(k, []):
                f = parse_face(c, o)
                assert f and f['end'] - o >= 3, hex(o)
                out.append(bytes(c[o:f['end']]).hex())
            recs[side + k] = out
    keep = sel.get('keep', False)     # True：原面留在機身（只多畫一份在主翼後面），F14_14 起用這個
    for side in ('R', 'L'):
        for k in ('top', 'bot', 'pre'):     # pre（F14_17 深灰三角）：一定從機身搬走，改在主翼之前畫
            for o in (sel[side].get(k, []) if k == 'pre' or not keep else []):
                n = parse_face(c, o)['end'] - o
                c[o:o + n] = b'\x38' + struct.pack('<h', n - 3) + b'\x1e' * (n - 3)
    d = bytearray(d); d[code['ro']:code['ro'] + code['vs']] = c
    return bytes(d), recs


EYE_UP = 0x51CDAC        # FA 的眼睛位置（物件座標，up）


def below_block(c, va, at, n, thunk, thr, above=None, minx=None):
    """BSP 節點 n（機身 A / 主翼 B）的繪製順序改由眼睛位置決定：
      eye.up < -|eye.x|/2（從下方約 27 度以上）→ BELOW：先主翼 B 再機身 A（機身底部蓋住翼根）
      above 不是 None 且 eye.up > |eye.x| 調整後（above=0: >|x|，1: >|x|/2，-1: >2|x|）→ ABOVE：先機身 A 再主翼 B
        （主翼一定蓋住機身上的深灰三角；機身內的武器順序不變）
      其他 → 原節點。
    n 原位改成 F0 跳板 → 選擇器 x86；子節點太遠（rel16 到不了），都用 F0 跳板。
    區塊：TA | TB | NODE(原節點，子節點指到 TA/TB) | BACK | BELOW | [ABOVE] | CHOOSER"""
    assert c[n] == 0x06 and c[n + 1] == 0
    A = n + 16 + struct.unpack_from('<h', c, n + 14)[0]; B = n + 18 + struct.unpack_from('<h', c, n + 16)[0]
    tr = lambda tgt: b'\xf0\x00\x68' + struct.pack('<I', va + tgt) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
    TA, TB, NODE = 0, 13, 26; BACK = NODE + 18; BELOW = BACK + 13; ABOVE = BELOW + 11
    CHO = ABOVE + (11 if above is not None else 0)
    seq = lambda at0, first, second: b'\x12\x00' + struct.pack('<h', first - (at0 + 4)) + b'\x12\x00' \
        + struct.pack('<h', second - (at0 + 8)) + b'\x38' + struct.pack('<h', BACK - (at0 + 11))
    blk = bytearray()
    blk += tr(A) + tr(B)
    blk += bytes(c[n:n + 14]) + struct.pack('<hh', TA - (NODE + 16), TB - (NODE + 18))   # 畫完接著執行 NODE+18 = BACK
    blk += tr(n + 18)
    blk += seq(BELOW, TB, TA)
    if above is not None:
        blk += seq(ABOVE, TA, TB)
    push = lambda tgt: b'\x68' + struct.pack('<I', va + at + tgt) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
    # eax = |eye.x|, ecx = eye.up, ebx = -(eax/2)（32 位元，省空間）
    x = b'\x0f\xbf\x05' + struct.pack('<I', EYE_UP - 2) + b'\x99\x31\xd0\x29\xd0' \
        + b'\x0f\xbf\x0d' + struct.pack('<I', EYE_UP) + b'\x89\xc3\xd1\xfb\xf7\xdb\x39\xd9'
    if above is None:
        x += b'\x7c\x0b' + push(NODE) + push(BELOW)
        pushes = [NODE, BELOW]
    else:
        sh = {0: b'', 1: b'\xd1\xf8', -1: b'\xd1\xe0'}[above]      # eax 調整：/2 或 *2
        rest = sh + b'\x39\xc1' + b'\x7f\x0b' + push(NODE) + push(ABOVE)
        if minx is not None:   # F14_23：|eye.x| < minx（座艙 x=0、眼睛在機身寬度內）→ 原節點，不走 ABOVE
            rest = b'\x83\xf8' + bytes([minx]) + b'\x7c' + bytes([len(sh) + 4]) + rest
        x += b'\x7c' + bytes([len(rest)]) + rest + push(BELOW)
        pushes = [NODE, ABOVE, BELOW]
    blk += b'\xf0\x00' + x
    rl = [TA + 3, TA + 8, TB + 3, TB + 8, BACK + 3, BACK + 8]
    base = len(blk) - 11 * len(pushes)
    for k in range(len(pushes)):
        rl += [base + 11 * k + 1, base + 11 * k + 6]
    site = b'\xf0\x00\x68' + struct.pack('<I', va + at + CHO) + b'\x68' + struct.pack('<I', thunk) + b'\xc3'
    return bytes(blk), rl, (n, site)


def append_blocks(d, recs, keep=False):
    pe, secs, code, c = code_of(d)
    va = code['va']; tail = c.rfind(bytes([1, 2, 3, 2, 1, 2, 3, 2, 1])); assert tail > 0
    if keep:   # F14_14：12 呼叫主翼（F0 跳板），回來後畫下表面、上表面（背面剔除，兩群順序不影響）
        L = sum(4 + sum(len(r) // 2 for r in recs[s + 'pre']) + sum(len(r) // 2 for r in recs[s + 'bot']) + sum(len(r) // 2 for r in recs[s + 'top']) + 1 + 14
                + (11 + sum(len(r) // 2 for r in recs[s + 'wall']) + 1 if recs[s + 'wall'] else 0) for s in ('R', 'L'))
    else:
        L = sum(11 + 11 + 14 + sum(len(r) // 2 for r in recs[s + 'bot']) + 1 + sum(len(r) // 2 for r in recs[s + 'top']) + 1 for s in ('R', 'L'))
    nodes = recs.get('below_first', [])
    above = recs.get('above')
    L += len(nodes) * len(below_block(bytes([6, 0]) + bytes(16), 0, 0, 0, 0, 0, above, recs.get('above_minx'))[0])
    blocks = bytearray(); relocs = []; hooks = []
    for side in ('R', 'L'):
        w, i = wing_hooks(c, va, side)[recs[side + 'rank']]
        thunk = struct.unpack_from('<I', c, i + 6)[0]
        b0 = len(blocks)
        tramp = b'\xf0\x00\x68' + struct.pack('<I', va + w) + b'\x68' + struct.pack('<I', thunk + L) + b'\xc3\x1e'
        if keep:
            faces = b''.join(bytes.fromhex(r) for r in recs[side + 'bot'] + recs[side + 'top']) + b'\x1e'
            # 側壁（F14_15）：眼在主翼平面下 → 主翼之後再畫；眼在上 → 主翼之前（被主翼蓋住）
            walls = b''.join(bytes.fromhex(r) for r in recs[side + 'wall'])
            pre = b''
            if walls:
                a = 11; bb = a + len(walls) + 1
                pre = b'\x6c\x00\x08\x00' + struct.pack('<hhh', THR, a - 8, bb - 10) + b'\x1e' + walls + b'\x1e'
            assert not (walls and recs[side + 'pre'])
            pre += b''.join(bytes.fromhex(r) for r in recs[side + 'pre'])   # 主翼之前（主翼一定蓋住它）
            t0 = len(pre) + 4 + len(faces)
            blk = pre + b'\x12\x00' + struct.pack('<h', t0 - len(pre) - 4) + faces + tramp
            relocs += [b0 + t0 + 3, b0 + t0 + 8]
            blocks += blk; hooks.append((i + 1, b0)); continue
        bot = b''.join(bytes.fromhex(r) for r in recs[side + 'bot']) + b'\x1e'
        top = b''.join(bytes.fromhex(r) for r in recs[side + 'top']) + b'\x1e'
        a = 11; b = a + len(bot); a2 = b + 11; b2 = a2 + 14     # N1 1E | bot | N2 1E | F0 tramp 1E | top
        blk = bytearray()
        blk += b'\x6c\x00\x08\x00' + struct.pack('<hhh', THR, a - 8, b - 10) + b'\x1e'
        blk += bot
        blk += b'\x6c\x00\x08\x00' + struct.pack('<hhh', THR, a2 - (b + 8), b2 - (b + 10)) + b'\x1e'
        assert len(blk) == a2
        blk += tramp
        relocs += [b0 + a2 + 3, b0 + a2 + 8]
        assert len(blk) == b2
        blk += top
        blocks += blk
        hooks.append((i + 1, b0))
    sites = []
    if nodes:
        thunk = struct.unpack_from('<I', c, wing_hooks(c, va, 'R')[recs['Rrank']][1] + 6)[0] + L
        for n in nodes:
            blk, rl, site = below_block(c, va, tail + len(blocks), n, thunk, recs['below_thr'], above, recs.get('above_minx'))
            relocs += [len(blocks) + r for r in rl]; sites.append(site); blocks += blk
    assert len(blocks) == L
    out = bytearray(insert_blocks(bytes(d), pe, secs, code, c, tail, bytes(blocks), extra_relocs=relocs,
                                  extra_abs=[n + k for n, _ in sites for k in (3, 8)]))
    for n, tramp in sites:    # 節點原位改成跳板 → 選擇器（插入後才寫）
        out[code['ro'] + n:code['ro'] + n + len(tramp)] = tramp
    for at, b0 in hooks:      # 插入後才寫（原本就有重定位），免得被當成簽章後的位址再加 L
        struct.pack_into('<I', out, code['ro'] + at, va + tail + b0)
    _, _, s2 = pe_sections(out)
    cs = next(s for s in s2 if s['name'] == 'CODE')
    assert cs['va'] + cs['vs'] <= min(s['va'] for s in s2 if s['va'] > cs['va']), 'CODE 超過下一個區段'
    return bytes(out)


if __name__ == '__main__':
    src, dst, js = sys.argv[1:4]
    d, recs = skip_faces(open(src, 'rb').read(), json.load(open(js)))
    sel = json.load(open(js))
    if sel.get('below_first'):
        recs['below_first'] = [int(x, 16) for x in sel['below_first']]; recs['below_thr'] = sel.get('below_thr', 4)
        recs['above'] = sel.get('above'); recs['above_minx'] = sel.get('above_minx')
    d = append_blocks(d, recs, sel.get('keep', False))
    if os.environ.get('NOCOMPACT'):
        open(dst, 'wb').write(d); sys.exit(0)
    with tempfile.TemporaryDirectory() as t:
        a, b = os.path.join(t, 'a.SH'), os.path.join(t, 'b.SH')
        open(a, 'wb').write(d)
        subprocess.run([sys.executable, COMPACT, a, b], check=True, env=dict(os.environ, RD_MIN=str(json.load(open(js)).get('rd_min', os.environ.get('RD_MIN', '8'))), RD_FORCE=json.load(open(js)).get('rd_force', os.environ.get('RD_FORCE', ''))))
        out = open(b, 'rb').read()
    assert len(out) < 65536, len(out)
    open(dst, 'wb').write(out); print('wrote', dst, len(out))

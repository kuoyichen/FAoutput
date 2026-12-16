#!/usr/bin/env python3
"""BALAO 檢查：Unicorn 連續跑尾跡 F0 + 潛航狀態 F0（時鐘前進、AI 狀態 obj+0xE3 切換），
印出每秒的入口（潛航／潛望鏡／指揮塔／浮航）與有沒有尾跡，並輸出各狀態的預覽 JSON（給 render）。
用法：python3 sub_test.py OUTDIR"""
import os, sys, struct, json, math
import numpy as np
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_ESP
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE), os.path.join(os.path.dirname(HERE), 'ship_wake')]
import sub_build as SB
from trail_test import Sim

KT = 1.68781


class SubSim(Sim):
    def run(self, i, now, X, Z, h, v, e3, start):
        mu = self.mu; o = 0x560000 + 0x400 * i
        mu.mem_write(0x553848 + 4 * i, struct.pack('<I', o))
        mu.mem_write(o + 0x11, struct.pack('<i', int(X))); mu.mem_write(o + 0x19, struct.pack('<i', int(Z)))
        mu.mem_write(o + 0x1D, struct.pack('<H', int(h) & 0xFFFF)); mu.mem_write(o + 0x34, struct.pack('<i', int(v)))
        mu.mem_write(o + 0xE3, bytes([e3]))
        mu.mem_write(0x580BEC, struct.pack('<H', i)); mu.mem_write(0x552928, struct.pack('<i', int(now)))
        mu.reg_write(UC_X86_REG_ESP, 0x10F000)
        mu.emu_start(self.base + 0x1000 + start + 2, self.base + 0x20000, count=400000)
        return self.stop['ret'] - self.base - 0x1000


def walk(c, entries):
    """照 FA 順序走（06 依眼睛決定先後）：回傳面 [(pts (x,前,上), fl, col, uv)]"""
    VT = {}; out = []
    eye = np.array(walk.eye, float)      # (x, 上, 前)
    def go(o):
        while True:
            op = c[o]
            if op == 0x82:
                n2, t2 = struct.unpack_from('<HH', c, o + 2)
                for k in range(n2): VT[t2 // 8 + k] = struct.unpack_from('<hhh', c, o + 6 + 6 * k)
                o += 6 + 6 * n2; continue
            if op == 0x12: go(o + 4 + struct.unpack_from('<h', c, o + 2)[0]); o += 4; continue
            if op == 0x48: o = o + 4 + struct.unpack_from('<h', c, o + 2)[0]; continue
            if op == 0x38: o = o + 3 + struct.unpack_from('<h', c, o + 1)[0]; continue
            if op == 0xE2: o += 16; continue
            if op == 0x40: o = o + 4 + struct.unpack_from('<h', c, o + 4)[0]; continue
            if op == 0x06:
                v = struct.unpack_from('<6h', c, o + 2); ra, rb = struct.unpack_from('<hh', c, o + 14)
                a, b = o + 16 + ra, o + 18 + rb
                val = sum(v[2 * k] * (eye[k] + v[2 * k + 1]) for k in range(3))
                for t in ((a, b) if val >= 0 else (b, a)): go(t)
                o += 18; continue
            if op in (0x00, 0x1E): return
            if op == 0xFC:
                fl, col = struct.unpack_from('<HH', c, o + 1); p = o + 5
                if fl & 0x60: p += 6 + (3 if fl & 0x200 else 6)
                k = c[p]; p += 1
                idx = list(struct.unpack_from('<%dH' % k, c, p)) if fl & 0x400 else list(c[p:p + k]); p += k * (2 if fl & 0x400 else 1)
                uv = None
                if fl & 4:
                    uv = [(c[p + 2 * j], c[p + 2 * j + 1]) for j in range(k)] if fl & 0x100 else [struct.unpack_from('<HH', c, p + 4 * j) for j in range(k)]
                    p += k * (2 if fl & 0x100 else 4)
                out.append(dict(pts=[VT[i] for i in idx], fl=fl, col=col, uv=uv)); o = p; continue
            raise Exception('op %02x at %x' % (op, o))
    for e in entries:
        if c[e] == 0x82 and e < 0x80:            # 主 LOD 的 82（F0 之前載入）
            n2, t2 = struct.unpack_from('<HH', c, e + 2)
            for k in range(n2): VT[t2 // 8 + k] = struct.unpack_from('<hhh', c, e + 6 + 6 * k)
        else: go(e)
    return out


def main():
    outdir = sys.argv[1]
    out, info, winfo, sinfo = SB.build_all(outdir, 'test')
    for nm in (f'{SB.NAME}_test.SH',): os.remove(os.path.join(outdir, nm))
    winfo = dict(winfo); winfo['F0'] = winfo['F0']
    sim = SubSim(out, winfo)
    # 像 FA 一樣：載入後 CODE 裡的跳板不可用（BALAO_1 當機原因）。把有 .reloc 的 push 跳板改指到別處，
    # CODE 裡的跳板清成 0；F0 若自己用相對位址算跳板，就會跑進 0 而不是停在 hook。
    pe_, opt_, secs_ = SB.pe_sections(out); cs_ = secs_[0]
    th_ = winfo['thunk_va'] - 0x1000
    thp_ = SB.find_thunk_push(out, cs_, th_)
    FAKE = 0x44F000
    sim.mu.mem_write(sim.base + 0x1000 + thp_, struct.pack('<I', FAKE))
    sim.mu.mem_write(sim.base + 0x1000 + th_, bytes(6))
    sim.thunk = FAKE
    names = {v: k for k, v in info['E'].items()}
    X, Z, h = 1e6 * 256, 0.0, 0x1000
    v = 15 * KT * 256
    log = []; snap = {}
    for step in range(0, 100 * 4):
        t = step / 4; now = int(t * 256)
        e3 = 0x20 if 20 <= t < 60 else 0x1F
        a = h / 65536 * 2 * math.pi
        X += v * math.sin(a) / 4; Z += v * math.cos(a) / 4
        we = sim.run(1, now, X, Z, h, v, e3, winfo['F0'])
        cc0 = bytes(sim.mu.mem_read(sim.base + 0x1000, sim.n))
        se = sim.run(1, now, X, Z, h, v, e3, info['PH'])
        cc = bytes(sim.mu.mem_read(sim.base + 0x1000, sim.n))
        st = names.get(se, hex(se))
        wake = we != winfo['NONE']
        if step % 4 == 0: log.append(f'{t:4.0f}s e3={e3:02x} {st:5s} wake={int(wake)}')
        key = st + ('_wake' if wake else '')
        if t in (10, 21, 23, 40, 61, 63, 70):
            snap[f'{t:g}s_{key}'] = (cc, ([we] if wake else []) + [0x5a, se])
    print('\n'.join(log))
    walk.eye = (600, 300, 600)
    for k, (cc, ents) in snap.items():
        F = walk(cc, ents)
        F = [dict(f, pts=[(p[0], p[1], p[2]) for p in f['pts']]) for f in F]
        json.dump(F, open(os.path.join(outdir, f'snap_{k}.json'), 'w'))
        print(k, len(F), 'faces')


if __name__ == '__main__':
    main()

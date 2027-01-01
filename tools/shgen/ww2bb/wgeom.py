"""二戰水面艦通用幾何（第二批 13 艘，Kuoyi 2026-12-16「依據此前打造二戰艦艇的經驗」）。
每艘船一個小模組（ships/<名>.py）只寫資料：船身線 HD/ZD、砲塔型、砲座、上層結構清單 SS，最後呼叫 finish(globals())，
這裡補齊 bb_build 需要的一切（hd/zd/hb/stem/stern、ST 站、mounts()、superstructure()、f2_boxes()…）。
座標同 iowa_geom：公尺（x 右舷、f 前、z 上，水線 z = 0，船中 f = 0），×2.5 = SH 單位。

上層結構清單 SS 的每一項 = (種類, 參數..., 選項 dict)；每項自己是一個凸零件（cut），互相「貼著」不互插（穿透規則）。
  ('lvl', plan[(f, 半寬)], z0, z1)              甲板室一層（plan 由後往前）
  ('box', x0, x1, f0, f1, z0, z1)               方塊（選項 ramp='dark'/'steel'、top=色、inset、wall=True 側牆貼圖）
  ('bridge', x0, x1, f0, f1, z0, z1)            艦橋（中間一條窗帶）
  ('fun', fb, rfb, rxb, zb, ft, rft, rxt, zt)   煙囪（橢圓，底→頂可傾斜，頂端黑帶）
  ('mast', f, z0, z1, w)  ('yard', f, z, 半長)  ('tri', f, z0, z1, 腳距)  ('pole', f, x, z0, z1, w)
  ('dir', f, x, z, 半寬, 半長, 高, 臂長)        射擊指揮儀（測距儀兩臂不穿房）
  ('aa', f, x, z, r)                            機砲座（圓盤 + 砲管片）
  ('tt', f, x, z, n, L)                         魚雷發射管（固定，沿船長）
  ('cat', f, x, z, L)  ('plane', f, x, z)  ('crane', f, x, z0, z1, L)  ('boat', f, x, z, L, w)
  ('cyl', f, x, z0, z1, r)                      圓柱（探照燈台、司令塔…）
選項 d = 最低 LOD（0 = 低 LOD 也畫，1 = 中，2 = 只有高 LOD）。"""
import math
import numpy as np

VU = 2.5
def m(v): return v * VU

# 調色盤（亮 → 暗）
PAL = {
    'us_haze': [0x98, 0x99, 0x9a, 0x9b], 'us_ms21': [0x4f, 0x4e, 0x4c, 0x4b], 'us_navy': [0x4b, 0x4a, 0x49, 0x48], 'us_ocean': [0x9a, 0x9b, 0x9c, 0x9d],
    'ijn': [0x99, 0x9a, 0x9b, 0x9c], 'km': [0x95, 0x96, 0x97, 0x98], 'km_dark': [0x99, 0x9a, 0x9b, 0x9c],
    'rn': [0x97, 0x98, 0x99, 0x9a], 'dark': [0x9c, 0x9d, 0x9d, 0x9e], 'steel': [0x96, 0x97, 0x98, 0x99],
}


def tur(w, lr, lf, h, nb=2, gs=None, gl=10.0, gr=0.4, elmax=40, trate=4.0, erate=8.0, rmax=100000, rb=None,
        surf=None, air=None, front=0.6, roof_in=0.3):
    """砲塔型：半寬 w、後 lr、前 lf（房前緣）、高 h、nb 管、管距 gs、管長 gl（從房前緣量）、管徑 gr（根）"""
    fw = w * front
    house = [(-lr, -w), (-lr, w), (lf - (lf - 0) * 0.35, w), (lf, fw), (lf, -fw), (lf - (lf - 0) * 0.35, -w)]
    rf = lf - h * 0.75                                    # 前斜面
    ri = roof_in
    roof = [(-lr + ri, -w + ri), (-lr + ri, w - ri), (rf - (lf - 0) * 0.3, w - ri), (rf, fw - ri), (rf, -fw + ri),
            (rf - (lf - 0) * 0.3, -w + ri)]
    gs = gs if gs is not None else w * 0.8
    gx = tuple(round((i - (nb - 1) / 2) * gs, 3) for i in range(nb))
    D = dict(rb=rb if rb is not None else max(w, lr) * 0.92, house=house, roof=roof, h=h,
             trun=(lf * 0.55, h * 0.47), gx=gx, gl=gl, gr0=max(gr, 0.36), gr1=max(gr * 0.6, 0.3), elmax=elmax, trate=trate, erate=erate,
             rmax=rmax)
    if surf is not None: D['surf'] = surf
    if air is not None: D['air'] = air
    return D


def finish(g):
    """補齊模組 g（globals()）"""
    HD, ZD = g['HD'], g['ZD']
    g.setdefault('VU', VU); g['m'] = m
    col = g.get('COLORS', {})
    g.setdefault('HAZE', PAL[col.get('haze', 'us_haze')])
    g.setdefault('NAVY', PAL[col.get('lower', col.get('haze', 'us_haze'))])
    g.setdefault('DARK', PAL['dark']); g.setdefault('STEEL', PAL['steel'])
    g.setdefault('HAZE_D', g['DARK'])
    g.setdefault('C_BOOT', 0x9e); g.setdefault('C_TOP', 0x9f); g.setdefault('C_DECKB', 0x9b); g.setdefault('C_WIN', 0x9e)
    g.setdefault('TEAK', True)
    g.setdefault('F_STEM_DK', HD[-1][0]); g.setdefault('F_STERN_DK', HD[0][0])
    L = g['F_STEM_DK'] - g['F_STERN_DK']
    g.setdefault('F_STEM_WL', g['F_STEM_DK'] - g.get('RAKE', 0.035) * L)
    g.setdefault('F_STERN_WL', g['F_STERN_DK'] + g.get('OVERHANG', 0.012) * L)
    g.setdefault('ZB', -0.5); g.setdefault('ZT', 0.6)
    g.setdefault('ZN', min(z for f, z in ZD) * 0.6)
    g.setdefault('DECK_X', max(w for f, w in HD) + 0.5)
    g.setdefault('DECK_NS', 4); g.setdefault('DECK_ROWS', 64)
    g.setdefault('WALL_V0', g['DECK_NS'] * g['DECK_ROWS']); g.setdefault('PIC_H', g['WALL_V0'] + 64)
    g.setdefault('WALL_F0', g['F_STERN_DK'] * 0.45); g.setdefault('WALL_Z0', min(z for f, z in ZD))
    FS, FA = g['F_STEM_DK'], g['F_STERN_DK']
    FSW, FAW = g['F_STEM_WL'], g['F_STERN_WL']

    def hd(f): return float(np.interp(f, *zip(*HD)))
    def zd(f): return float(np.interp(f, *zip(*ZD)))
    def hw(f):
        k = FS / FSW if f > 0 else FA / FAW
        return hd(f * k) * g.get('WL_K', 0.97)
    def stem(z):
        t = max(0.0, min(1.0, z / ZD[-1][1]))
        return FSW + (FS - FSW) * t ** 1.25
    def stern(z):
        t = max(0.0, min(1.0, z / ZD[0][1]))
        return FAW + (FA - FAW) * t
    def hb(f, z):
        zt = zd(f)
        if z >= zt: return hd(f)
        if z <= 0: return hw(f)
        t = z / zt
        return hw(f) + (hd(f) - hw(f)) * t ** 1.6
    g.update(hd=hd, zd=zd, hw=hw, stem=stem, stern=stern, hb=hb)
    if 'ST_HI' not in g:
        # 站：船身線拐點 + 均勻；甲板高度的段差（ZD 相鄰兩點很近）一定要有站
        brk = [f for f, z in ZD] + [f for f, w in HD]
        def stations(n, extra):
            s = set(np.round(np.linspace(FA + L * 0.012, FS - L * 0.015, n), 2))
            s |= set(round(f, 2) for f in extra if FA + 0.5 < f < FS - 0.5)
            return sorted(s)
        steps = [f for (f, z), (f2, z2) in zip(ZD[:-1], ZD[1:]) for f in (f, f2) if abs(f2 - f) < 1.5]
        g['ST_HI'] = stations(14, [f for f, w in HD[1:-1]] + steps)
        g['ST_MID'] = stations(9, steps)
        g['ST_LOW'] = stations(5, steps)
    TYPES = g['TYPES']
    g.setdefault('TUR', TYPES[g['MOUNTS'][0][1]])
    g['TURRETS'] = [dict(name=M_[0], f=M_[2], z0=M_[4], zr=M_[5], stow=M_[6], arc=M_[7]) for M_ in g['MOUNTS'] if M_[8] == 0]

    def mounts():
        out = []
        for name, typ, f, x, z0, zr, stow, arc, kind in g['MOUNTS']:
            out.append(dict(name=name, f=f, x=x, z0=z0, zr=zr, stow=stow, arc=arc, D=TYPES[typ], kind=kind))
        return out
    g['mounts'] = mounts
    g['superstructure'] = lambda B, detail: build_ss(g, B, detail)
    g['f2_boxes'] = lambda: f2_boxes(g)
    g['GENERIC'] = True


def _ramp(g, o):
    r = o.get('ramp')
    if r is None: return g['HAZE']
    if isinstance(r, str): return {'dark': g['DARK'], 'steel': g['STEEL'], 'haze': g['HAZE']}.get(r, PAL.get(r))
    return r


def build_ss(g, B, detail):
    blk, oval, level, frum, ell, mast, cut, pg = B.blk, B.oval, B.level, B.frum, B.ell, B.mast, B.cut, B.pg
    DARK, HAZE, CDB = g['DARK'], g['HAZE'], g['C_DECKB']
    for it in g['SS']:
        o = it[-1] if isinstance(it[-1], dict) else {}
        a = it[1:-1] if o is it[-1] else it[1:]
        k = it[0]
        dmin = o.get('d', {'lvl': 0, 'box': 1, 'bridge': 0, 'fun': 0, 'mast': 1, 'tri': 1, 'yard': 2, 'pole': 2,
                           'dir': 1, 'aa': 2, 'tt': 1, 'cat': 1, 'plane': 2, 'crane': 2, 'boat': 2, 'cyl': 1}[k])
        if detail < dmin: continue
        if B.WRECK and o.get('wreck') is False: continue
        ramp = _ramp(g, o)
        top = o.get('top', CDB)
        if k == 'lvl':
            plan, z0, z1 = a
            if detail == 0 and len(plan) > 3: plan = [plan[0], plan[len(plan) // 2], plan[-1]]
            B.WALLTEX[0] = detail >= 2
            level(plan, z0, z1, ramp, top=top, inset=0.1 if detail >= 2 else 0.0)
            B.WALLTEX[0] = False
        elif k == 'box':
            x0, x1, f0, f1, z0, z1 = a
            B.WALLTEX[0] = detail >= 2 and o.get('wall', False)
            blk(x0, x1, f0, f1, z0, z1, 0, ramp, top=top, inset=o.get('inset', 0) if detail >= 2 else 0)
            B.WALLTEX[0] = False
        elif k == 'bridge':
            x0, x1, f0, f1, z0, z1 = a
            if detail >= 2:
                h = z1 - z0; zw0, zw1 = z0 + h * 0.5, z0 + h * 0.8
                B.WALLTEX[0] = True
                blk(x0, x1, f0, f1, z0, zw0, 0)
                B.WALLTEX[0] = False
                blk(x0, x1, f0, f1, zw0, zw1, 0, DARK)
                blk(x0, x1, f0, f1, zw1, z1, 0, top=top, inset=0.1)
            else:
                blk(x0, x1, f0, f1, z0, z1, 0, top=top)
        elif k == 'fun':
            fb, rfb, rxb, zb, ft, rft, rxt, zt = a
            n = o.get('n', 8) if detail >= 2 else 6 if detail else 4
            band = o.get('band', 1.0)
            lerp = lambda t: (fb + (ft - fb) * t, rfb + (rft - rfb) * t, rxb + (rxt - rxb) * t, zb + (zt - zb) * t)
            if detail == 0:
                blk(-rxb, rxb, fb - rfb, fb + rfb, zb, zt, 0, top=g['C_TOP'])
            elif detail >= 2 and band > 0:
                t1 = 1 - band / (zt - zb)
                p, q, r_ = lerp(0), lerp(t1), lerp(1)
                frum(ell(0, p[0], p[2], p[1], n), ell(0, q[0], q[2], q[1], n), p[3], q[3], ramp)
                frum(ell(0, q[0], q[2], q[1], n), ell(0, r_[0], r_[2], r_[1], n), q[3], r_[3], DARK, cols={'t': g['C_TOP']})
            else:
                p, r_ = lerp(0), lerp(1)
                frum(ell(0, p[0], p[2], p[1], n), ell(0, r_[0], r_[2], r_[1], n), p[3], r_[3], ramp, cols={'t': g['C_TOP']})
        elif k == 'mast':
            f, z0, z1, w = a
            mast(f, z0, z1, w, o.get('x', 0.0))
        elif k == 'pole':
            f, x, z0, z1, w = a
            mast(f, z0, z1, w, x)
        elif k == 'yard':
            f, z, hl = a
            blk(-hl, hl, f - 0.15, f + 0.15, z, z + 0.25, 0)
        elif k == 'tri':                                         # 三腳桅：中柱 + 兩支斜腳（往後張開）
            f, z0, z1, sp = a
            w = o.get('w', 0.6)
            mast(f, z0, z1, w)
            zt = z0 + (z1 - z0) * o.get('leg', 0.6)
            for s in (-1, 1):
                bot = B.rect(s * sp - w / 2, s * sp + w / 2, f - sp * 0.9 - w / 2, f - sp * 0.9 + w / 2)
                topr = B.rect(s * w * 0.6 - w / 2 + (0.0 if s < 0 else 0), s * w * 0.6 + w / 2, f - w * 1.1 - w / 2, f - w * 1.1 + w / 2)
                frum(bot, topr, o.get('zl', z0), zt, HAZE, cols={'t': 0x9b})
        elif k == 'dir':
            f, x, z, hw_, hl, h, arm = a
            blk(x - hw_, x + hw_, f - hl, f + hl, z, z + h, 0, HAZE, top=0x99, inset=0.2 if detail >= 2 else 0)
            if detail >= 2 and arm > hw_:
                for s in (-1, 1):
                    blk(x + min(s * hw_, s * arm), x + max(s * hw_, s * arm), f - 0.35, f + 0.35, z + h * 0.5, z + h * 0.8)
        elif k == 'aa':
            f, x, z, r = a
            if B.WRECK: continue
            oval(f, r, r, z, z + 0.8, HAZE, top=0x9b, n=4 if r < 1.6 else 6, xc=x)
            s = 1 if x > 0.05 else -1 if x < -0.05 else 0
            if s == 0:
                q = [(x - r * 0.45, f + r * 0.2, z + 1.0), (x + r * 0.45, f + r * 0.2, z + 1.0),
                     (x + r * 0.45, f + r * 1.6, z + 1.3), (x - r * 0.45, f + r * 1.6, z + 1.3)]
            else:
                xb = x + s * r * 0.2
                q = [(xb, f - r * 0.45, z + 1.0), (xb + s * r * 1.4, f - r * 0.45, z + 1.3),
                     (xb + s * r * 1.4, f + r * 0.45, z + 1.3), (xb, f + r * 0.45, z + 1.0)]
            pg(q, (0, 0, 1), g['STEEL']); pg(q, (0, 0, -1), DARK); cut()
        elif k == 'tt':
            f, x, z, n, Lt = a
            blk(x - 0.9, x + 0.9, f - 1.0, f + 1.0, z, z + 0.7, 0, HAZE, top=0x9b)
            if detail >= 2:
                sp = 0.55
                for i in range(n):
                    xc = x + (i - (n - 1) / 2) * sp
                    blk(xc - 0.22, xc + 0.22, f - Lt / 2, f + Lt / 2, z + 0.7, z + 1.15, 0, g['STEEL'])
            else:
                hwn = (n - 1) / 2 * 0.55 + 0.22
                blk(x - hwn, x + hwn, f - Lt / 2, f + Lt / 2, z + 0.7, z + 1.15, 0, g['STEEL'])
        elif k == 'cat':
            f, x, z, Lc = a
            blk(x - 0.45, x + 0.45, f - Lc / 2, f + Lc / 2, z, z + 1.0, 0, DARK)
        elif k == 'plane':
            f, x, z = a
            if not B.WRECK: B.kingfisher(f, x, z)
        elif k == 'crane':
            f, x, z0, z1, Lc = a
            blk(x - 0.6, x + 0.6, f - 0.6, f + 0.6, z0, z1, 0)
            q = [(x - 0.25, f, z1 - 0.4), (x + 0.25, f, z1 - 0.4), (x + 0.25, f + o.get('dir', 1) * Lc, z1 + 1.5),
                 (x - 0.25, f + o.get('dir', 1) * Lc, z1 + 1.5)]
            pg(q, (0, 0, 1), HAZE); pg(q, (0, 0, -1), DARK); cut()
        elif k == 'boat':
            f, x, z, Lb, wb = a
            if B.WRECK: continue
            bot = [(x, f - Lb / 2), (x + wb * 0.35, f - Lb * 0.4), (x + wb * 0.5, f), (x + wb * 0.35, f + Lb * 0.35), (x, f + Lb / 2),
                   (x - wb * 0.35, f + Lb * 0.35), (x - wb * 0.5, f), (x - wb * 0.35, f - Lb * 0.4)][::-1]
            frum(bot, bot, z, z + o.get('h', 0.9), PAL['us_haze'] if o.get('white') is None else [0x91, 0x92, 0x93, 0x94],
                 cols={'t': o.get('tcol', 0x5c)})
        elif k == 'cyl':
            f, x, z0, z1, r = a
            oval(f, r, r, z0, z1, ramp, top=top, n=o.get('n', 6) if detail >= 2 else 4, xc=x)
    # 砲塔座圈（不轉）
    for M_ in g['MOUNTS']:
        name, typ, f, x, z0, zr, stow, arc, kind = M_
        D = g['TYPES'][typ]
        if zr - z0 > 0.25 and (detail >= 1 or kind == 0):
            oval(f, D['rb'], D['rb'], z0, zr, top=CDB, n=8 if detail >= 2 and D['rb'] > 3 else 6 if detail else 4, xc=x)


def f2_boxes(g):
    """F2 碰撞盒：船身 + 上層結構（甲板以上全部合成一盒）+ 每座主砲塔"""
    hb_ = max(w for f, w in g['HD'])
    zmin = min(z for f, z in g['ZD'])
    out = [(-hb_, hb_, 0.0, zmin, g['F_STERN_DK'], g['F_STEM_DK'])]
    ss = [it for it in g['SS'] if it[0] in ('lvl', 'box', 'bridge')]
    if ss:
        xs, fs, zs = [], [], []
        for it in ss:
            a = it[1:-1] if isinstance(it[-1], dict) else it[1:]
            if it[0] == 'lvl':
                plan, z0, z1 = a
                fs += [p[0] for p in plan]; xs += [p[1] for p in plan]; zs += [z0, z1]
            else:
                x0, x1, f0, f1, z0, z1 = a
                xs += [abs(x0), abs(x1)]; fs += [f0, f1]; zs += [z0, z1]
        out.append((-max(xs), max(xs), zmin, max(zs), min(fs), max(fs)))
    for M_ in g['MOUNTS']:
        name, typ, f, x, z0, zr, stow, arc, kind = M_
        if kind: continue
        D = g['TYPES'][typ]
        r = max(math.hypot(a, b) for a, b in D['house'])
        out.append((x - r, x + r, z0, zr + D['h'], f - r, f + r))
    return out

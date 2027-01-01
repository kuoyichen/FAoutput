/* 戰艦砲塔轉動 + 砲管俯仰（Kuoyi 2026-12-16：「希望砲塔會轉動，砲管會上下」），只改 SH（不改 FA.EXE）。
 * 每座砲塔在高 LOD 是一個 `12 呼叫 → F0`，F0 呼叫這個函式，回傳接著要畫的位元組碼：
 *   靜止（回到收納角、砲管水平）：模型座標的固定畫法（靜止固定規則：不用 C4，跟船身同一套座標，沒有縫）；
 *   轉動中 / 瞄準中：C4 零件（航向 = 收納角 + 轉角），裡面的砲管再一個 C4（俯仰 = 仰角）。
 * C4 位元組是同型船共用的：這裡每次畫都先寫好才回傳（共用位元組規則）。
 * 目標 = 物件 +0xEE（u16 物件編號，FA 把主目標 0x50CF6E 寫回物件）。位置 +0x11 X、+0x15 高、+0x19 Z（呎×256），
 * 航向 +0x1D（65536 = 一圈，前 = (sin h, cos h)），HP +0x0E。時鐘 0x552928（1/256 秒）。
 * 角度單位 65536 = 360°；C4 航向正 = 往右舷轉，俯仰正 = 抬高。
 * gcc -m32 -ffreestanding 編譯，不可有重定位（不可用 static 陣列 / 字串）。 */
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))

enum { H_NM, H_NSLOT, H_SLOT, H_STATE, H_UFT, H_MAXR, H_M0 };
enum { M_PX, M_PF, M_PZ, M_STOW, M_ARC, M_TRATE, M_ERATE, M_ELMAX, M_RMAX, M_STATIC, M_C4, M_TC4, M_BC4, M_AIR, M_SURF, M_N = 16 };

typedef struct { int obj, idx, seen; } SlotHdr;
typedef struct { short yaw, el; int t; } MState;

static int isin(int a) {                     /* 回傳 ×16384 */
    a &= 0xFFFF;
    int neg = 0;
    if (a >= 0x8000) { a -= 0x8000; neg = 1; }
    int x = a >> 1;
    int y = (x * (0x4000 - x)) >> 12;
    y = (y * (12698 + ((y * 3686) >> 14))) >> 14;
    return neg ? -y : y;
}
static int icos(int a) { return isin(a + 0x4000); }

/* atan2：y = 右、x = 前 → 0 = 前，+16384 = 右（65536 = 一圈） */
static int iatan2(int y, int x) {
    if (x == 0 && y == 0) return 0;
    int ax = x < 0 ? -x : x, ay = y < 0 ? -y : y;
    int a;
    /* t = min/max（Q12），atan(t) ≈ t·(π/4 + 0.273(1-t))，換成 65536 一圈：π/4 = 8192 */
    if (ax >= ay) {
        while (ax > 0x7FFFF) { ax >>= 1; ay >>= 1; }
        int t = (ay << 12) / ax;
        a = (t * (8192 + ((2847 * (4096 - t)) >> 12))) >> 12;
    } else {
        while (ay > 0x7FFFF) { ax >>= 1; ay >>= 1; }
        int t = (ax << 12) / ay;
        a = 16384 - ((t * (8192 + ((2847 * (4096 - t)) >> 12))) >> 12);
    }
    if (x < 0) a = 32768 - a;
    if (y < 0) a = -a;
    return (short)a;
}

static unsigned isqrt(unsigned v) {
    unsigned r = 0, b = 1u << 30;
    while (b > v) b >>= 2;
    while (b) {
        if (v >= r + b) { v -= r + b; r = (r >> 1) + b; } else r >>= 1;
        b >>= 2;
    }
    return r;
}

static int approach(int cur, int want, int step) {
    if (cur < want) { cur += step; if (cur > want) cur = want; }
    else if (cur > want) { cur -= step; if (cur < want) cur = want; }
    return cur;
}

int bb_turret(unsigned char *cb, int *H, int k) {
    unsigned idx = G16(0x580BEC);
    int now = G32(0x552928);
    int obj = 0, i;
    if (idx < G16(0x553838)) obj = G32(0x553848 + idx * 4);
    int nm = H[H_NM];
    int *M = H + H_M0 + k * M_N;
    int ssz = sizeof(SlotHdr) + nm * sizeof(MState);

    /* 每艘一個 slot */
    unsigned char *S0 = cb + H[H_SLOT];
    SlotHdr *P = 0, *old = (SlotHdr *)S0;
    for (i = 0; i < H[H_NSLOT]; i++) {
        SlotHdr *s = (SlotHdr *)(S0 + i * ssz);
        if (s->obj == obj && s->idx == (int)idx) { P = s; break; }
        if (s->obj == 0 || s->seen < old->seen) old = s;
    }
    MState *ms;
    if (!P || now < P->seen) {                    /* 新船或新任務（時鐘倒退）：全部回收納 */
        if (!P) P = old;
        P->obj = obj; P->idx = idx;
        ms = (MState *)(P + 1);
        for (i = 0; i < nm; i++) { ms[i].yaw = 0; ms[i].el = 0; ms[i].t = now; }
    }
    P->seen = now;
    ms = (MState *)(P + 1) + k;

    /* 目標方位 */
    int want_yaw = 0, want_el = 0;
    if (obj) {
        unsigned ti = G16(obj + 0xEE);
        int to = 0;
        if (ti && ti != idx && ti < G16(0x553838)) to = G32(0x553848 + ti * 4);
        if (to && *(volatile short *)(to + 0xE) > 0) {
            int h = G16(obj + 0x1D);
            int dx = (G32(to + 0x11) - G32(obj + 0x11)) >> 8;    /* 呎 */
            int dz = (G32(to + 0x19) - G32(obj + 0x19)) >> 8;
            int dy = (G32(to + 0x15) - G32(obj + 0x15)) >> 8;
            int c = icos(h), s = isin(h);
            int right = (dx * (c >> 2) - dz * (s >> 2)) >> 12;
            int fwd = (dx * (s >> 2) + dz * (c >> 2)) >> 12;
            int u = H[H_UFT];                                    /* 一個 SH 單位幾呎 */
            right -= M[M_PX] * u; fwd -= M[M_PF] * u; dy -= M[M_PZ] * u;
            int ar = right < 0 ? -right : right, af = fwd < 0 ? -fwd : fwd;
            if (ar < H[H_MAXR] && af < H[H_MAXR] && !(M[M_SURF] && dy > M[M_AIR])) {   /* 主砲只打水面目標 */
                unsigned hr = isqrt((unsigned)((ar >> 5) * (ar >> 5) + (af >> 5) * (af >> 5))) << 5;  /* 水平距離（呎） */
                int rel = (short)(iatan2(right, fwd) - M[M_STOW]);
                if (rel >= -M[M_ARC] && rel <= M[M_ARC] && (int)hr < H[H_MAXR]) {
                    want_yaw = rel;
                    int el;
                    if (dy > M[M_AIR]) el = iatan2(dy, (int)hr);         /* 空中目標：直接瞄 */
                    else {                                               /* 水面：彈道仰角 0.5·asin(R / RMAX) */
                        int q = (int)(((unsigned)hr << 4) / (unsigned)(M[M_RMAX] >> 8));  /* Q12 */
                        if (q > 4096) q = 4096;
                        el = iatan2(q, (int)isqrt((unsigned)(4096 * 4096 - q * q))) >> 1;
                        if (el < 182) el = 182;                          /* 至少 1° */
                    }
                    if (el > M[M_ELMAX]) el = M[M_ELMAX];
                    if (el < 0) el = 0;
                    want_el = el;
                }
            }
        }
    }

    int dt = now - ms->t;
    if (dt < 0 || dt > 512) dt = 0;
    ms->t = now;
    int sy = (M[M_TRATE] * dt) >> 8, se = (M[M_ERATE] * dt) >> 8;
    if (sy < 1 && dt) sy = 1;
    if (se < 1 && dt) se = 1;
    /* 先轉到位再抬砲管；回收納時先放平砲管再轉回 */
    if (want_yaw == 0 && want_el == 0) {
        ms->el = (short)approach(ms->el, 0, se);
        if (ms->el == 0) ms->yaw = (short)approach(ms->yaw, 0, sy);
    } else {
        ms->yaw = (short)approach(ms->yaw, want_yaw, sy);
        ms->el = (short)approach(ms->el, want_el, se);
    }
    if (H[H_STATE]) { int *st = (int *)(cb + H[H_STATE]); st[0] = ms->yaw; st[1] = ms->el; st[2] = want_yaw; st[3] = want_el; }

    if (ms->yaw == 0 && ms->el == 0) return (int)(cb + M[M_STATIC]);
    *(short *)(cb + M[M_TC4] + 8) = (short)(M[M_STOW] + ms->yaw);
    *(short *)(cb + M[M_BC4] + 10) = ms->el;
    return (int)(cb + M[M_C4]);
}

/* 船尾跡（彎曲版）：每艘船記錄走過的路線，尾跡每一排放在「age = i*DT 秒前」船尾所在的位置。
 * 由 wake.py 以 gcc -m32 -O2 -ffreestanding 編譯成不需要重定位的程式碼，嵌進 SH 的 F0 裡。
 * 參數（-D）：NSEG Y0 DT HW0 AI0 SEGREF SHIFT NSLOT NSAMP VMIN
 * 呼叫：int wake_trail(short *vb, Slot *slots)；回傳 -1 = 不畫，否則 = 入口 m。
 * FA 物件：pos X = obj+0x11、Z = obj+0x19（呎×256），heading = obj+0x1D（65536 = 一圈），速度 = obj+0x34（呎/秒×256）。
 * 遊戲時鐘 0x552928（1/256 秒，暫停會停）。sin 表 0x515A48（Q15，256 格 + 64）。 */
#ifndef WDIV
#define WDIV 10   /* 中間泡沫帶每 WDIV 單位加寬 1（潛艇用 40：細） */
#endif
typedef struct { int x, z, t; unsigned short h; short pad; } Samp;
typedef struct { int obj, n; Samp s[NSAMP]; } Slot;

#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))

static inline int fsin(unsigned h) {
    const short *T = (const short *)0x515A48;
    unsigned i = (h >> 8) & 255, f = h & 255;
    int a = T[i], b = T[i + 1];
    return a + (((b - a) * (int)f) >> 8);
}
static inline int fcos(unsigned h) { return fsin(h + 0x4000); }
static inline int iabs(int v) { return v < 0 ? -v : v; }

/* 時間 t 時的位置 / 方向：在 slot 的樣本間線性內插；早於最舊樣本就沿最舊方向直線外插 */
static void at_time(Slot *S, int t, int px, int pz, unsigned ph, int now, int v, int *ox, int *oz, unsigned *oh) {
    int k;
    int ax = px, az = pz, at = now; unsigned ah = ph;
    for (k = 0; k < S->n; k++) {
        Samp *b = &S->s[k];
        if (t >= b->t) {
            int span = at - b->t;
            if (span <= 0) { *ox = b->x; *oz = b->z; *oh = b->h; return; }
            int f = ((at - t) << 8) / span;          /* 0..256，0 = a 端 */
            *ox = ax + (int)(((long)(b->x - ax) >> 8) * f) + (int)((((b->x - ax) & 255) * f) >> 8);
            *oz = az + (int)(((long)(b->z - az) >> 8) * f) + (int)((((b->z - az) & 255) * f) >> 8);
            short dh = (short)(b->h - ah);
            *oh = (unsigned short)(ah + ((dh * f) >> 8));
            return;
        }
        ax = b->x; az = b->z; at = b->t; ah = b->h;
    }
    /* 外插：從最舊的點往後直線（速度 v，呎/秒×256；時間 1/256 秒 → 位移 = v*dt/256） */
    {
        int dt = at - t;
        int d = (v >> 4) * (dt >> 4);                 /* 呎×256 */
        *ox = ax - ((d >> 8) * fsin(ah) >> 7);
        *oz = az - ((d >> 8) * fcos(ah) >> 7);
        *oh = ah;
    }
}

int wake_trail(short *vb, Slot *slots) {
    unsigned idx = G16(0x580BEC);
    if (idx >= G16(0x553838)) return -1;
    int obj = G32(0x553848 + idx * 4);
    if (!obj) return -1;
    int v = iabs(*(int *)(obj + 0x34));
    if (v < VMIN) return -1;
    int px = *(int *)(obj + 0x11), pz = *(int *)(obj + 0x19);
    unsigned ph = *(unsigned short *)(obj + 0x1D);
    int now = G32(0x552928);

    /* 找這艘船的 slot，沒有就拿最久沒更新的 */
    Slot *S = 0, *old = &slots[0];
    int i;
    for (i = 0; i < NSLOT; i++) {
        if (slots[i].obj == obj) { S = &slots[i]; break; }
        int ti = slots[i].n ? slots[i].s[0].t : -0x7fffffff;
        int to = old->n ? old->s[0].t : -0x7fffffff;
        if (slots[i].obj == 0 || ti < to) old = &slots[i];
    }
    if (!S) { S = old; S->obj = obj; S->n = 0; }
    /* 時間倒退（新任務）或太久沒畫 → 重來（之後外插成直線） */
    if (S->n && (now < S->s[0].t || now - S->s[0].t > 3 * DT)) S->n = 0;
    if (S->n == 0 || now - S->s[0].t >= DT) {
        for (i = NSAMP - 1; i > 0; i--) S->s[i] = S->s[i - 1];
        S->s[0].x = px; S->s[0].z = pz; S->s[0].t = now; S->s[0].h = ph;
        if (S->n < NSAMP) S->n++;
    }

#ifdef SUBSTATE
    /* 潛艇（BALAO 等，2026-12-11）：只有浮航（AI 攻擊狀態 obj+0xE3 = 0x20）才畫尾跡；路線照樣記錄 */
    if (*(volatile unsigned char *)(obj + 0xE3) != 0x20) return -1;
#endif
    int c = fcos(ph), s = fsin(ph);
    /* 每一排：age = i*DT；第 NSEG 排 = 尾端（尖） */
    int prevx = 0, prevz = 0; unsigned prevh = ph;
    int rx[NSEG + 1], rz[NSEG + 1]; unsigned rh[NSEG + 1];
    for (i = 0; i <= NSEG; i++) {
        int wx, wz; unsigned wh;
        if (i == 0) { wx = px; wz = pz; wh = ph; }
        else at_time(S, now - i * DT, px, pz, ph, now, v, &wx, &wz, &wh);
        rx[i] = wx; rz[i] = wz; rh[i] = wh;
    }
    int P[NSEG + 1][7][2];                     /* 0..5 = 六個點，6 = 排中心 */
    for (i = 0; i <= NSEG; i++) {
        int dX = (rx[i] - px) >> SHIFT, dZ = (rz[i] - pz) >> SHIFT;   /* 單位 */
        int bx = (dX * c - dZ * s) >> 15;
        int bf = (dX * s + dZ * c) >> 15;
        unsigned d = (rh[i] - ph) & 0xFFFF;
        int cd = fcos(d), sd = fsin(d);
        int ox = bx + ((Y0 * sd) >> 15), of = bf + ((Y0 * cd) >> 15);
        /* 側向方向用前後兩排方向的平均（平滑，V 字浪比較不會鋸齒） */
        {
            int a = i > 0 ? i - 1 : 0, b = i < NSEG ? i + 1 : NSEG;
            short d1 = (short)(rh[a] - rh[i]), d2 = (short)(rh[b] - rh[i]);
            unsigned dm = (d + ((d1 + 2 * 0 + d2) >> 2)) & 0xFFFF;
            cd = fcos(dm); sd = fsin(dm);
        }
        int si = i * SEGREF;
        int hw = HW0 + si / WDIV, ai = AI0 + ((si * 363) >> 10), ao = ai + 11 + ((si * 31) >> 10);
        if (i == NSEG) hw >>= 3;
        /* 轉彎：側向寬度不超過 0.75 × 轉彎半徑（避免內側的排互相交叉） */
        {
            int a = i > 0 ? i - 1 : 0, b = i < NSEG ? i + 1 : NSEG;
            int dh = iabs((short)(rh[b] - rh[a]));
            if (dh > 8) {
                int ddx = (rx[b] - rx[a]) >> SHIFT, ddz = (rz[b] - rz[a]) >> SHIFT;
                int dist = iabs(ddx) > iabs(ddz) ? iabs(ddx) + iabs(ddz) / 2 : iabs(ddz) + iabs(ddx) / 2;
                int R = dist * 10430 / dh;            /* 65536/(2π) */
                int lim = (R * 3) >> 2, alim = (R * 7) >> 4;      /* 中間帶 0.75R，V 字浪 0.44R */
                if (lim < 4) lim = 4;
                if (alim < 4) alim = 4;
                if (ao > alim) ao = alim;
                if (ai > ao - 2) ai = ao - 2;
                if (hw > lim) hw = lim;
                if (hw > ai) hw = ai;
                if (hw < 1) hw = 1;
            }
        }
        int L[6] = { -hw, hw, -ai, -ao, ai, ao };
        int k;
        for (k = 0; k < 6; k++) {
            P[i][k][0] = ox + ((L[k] * cd) >> 15);
            P[i][k][1] = of - ((L[k] * sd) >> 15);
        }
        P[i][6][0] = ox; P[i][6][1] = of;
    }
    /* 每條帶（左 a → 右 b）每一段的四邊形必須是順時針的凸四邊形（FA 的填色遇到凹面或反向會出錯）。
       不合格就把後一排的這兩點往排中心縮一半，最多 5 次；還不行就縮到中心（變三角形）。 */
    {
        int st;
        for (st = 0; st < 3; st++) {
            int a = st == 0 ? 0 : st == 1 ? 3 : 4, b = st == 0 ? 1 : st == 1 ? 2 : 5;
            for (i = 0; i < NSEG; i++) {
                int tries;
                for (tries = 0; tries < 8; tries++) {
                    int q[4][2] = { { P[i][a][0], P[i][a][1] }, { P[i][b][0], P[i][b][1] },
                                    { P[i + 1][b][0], P[i + 1][b][1] }, { P[i + 1][a][0], P[i + 1][a][1] } };
                    int j, bad = 0;
                    for (j = 0; j < 4; j++) {
                        int *p0 = q[j], *p1 = q[(j + 1) & 3], *p2 = q[(j + 2) & 3];
                        int cr = (p1[0] - p0[0]) * (p2[1] - p1[1]) - (p1[1] - p0[1]) * (p2[0] - p1[0]);
                        if (cr > 0) bad = 1;
                    }
                    if (!bad) break;
                    int cx = P[i + 1][6][0], cz = P[i + 1][6][1];
                    if (tries == 7) {                   /* 最後：前一排已退化成一點 → 後一排也放在那一點（整個面是一個點） */
                        P[i + 1][a][0] = P[i + 1][b][0] = P[i][a][0]; P[i + 1][a][1] = P[i + 1][b][1] = P[i][a][1];
                    } else if (tries == 6) {            /* 後一排兩點收成前一排 a→b 線段後方 2 單位的一點 → 順時針三角形 */
                        int ex = P[i][b][0] - P[i][a][0], ez = P[i][b][1] - P[i][a][1];
                        int m = iabs(ex) > iabs(ez) ? iabs(ex) : iabs(ez);
                        int qx = (P[i][a][0] + P[i][b][0]) >> 1, qz = (P[i][a][1] + P[i][b][1]) >> 1;
                        if (m) { qx += ez * 2 / m; qz -= ex * 2 / m; }
                        P[i + 1][a][0] = P[i + 1][b][0] = qx; P[i + 1][a][1] = P[i + 1][b][1] = qz;
                    } else {
                        P[i + 1][a][0] = (P[i + 1][a][0] + cx) >> 1; P[i + 1][a][1] = (P[i + 1][a][1] + cz) >> 1;
                        P[i + 1][b][0] = (P[i + 1][b][0] + cx) >> 1; P[i + 1][b][1] = (P[i + 1][b][1] + cz) >> 1;
                        if (iabs(P[i + 1][a][0] - P[i + 1][b][0]) + iabs(P[i + 1][a][1] - P[i + 1][b][1]) <= 2) {
                            P[i + 1][a][0] = P[i + 1][b][0] = cx; P[i + 1][a][1] = P[i + 1][b][1] = cz;
                        }
                    }
                }
            }
        }
    }
    for (i = 0; i <= NSEG; i++) {
        short *p = vb + 3 * 6 * i;
        int k;
        for (k = 0; k < 6; k++) { p[3 * k + 0] = (short)P[i][k][0]; p[3 * k + 1] = (short)P[i][k][1]; }
    }
    return NSEG - 1;
}

#ifdef SMOKE
/* 煙囪冒煙（Kuoyi 2026-12-09，先做 Essex）：每艘船每 SINT/256 秒在煙囪口放一個 FA 煙霧粒子（smoke.SH，跟飛彈煙同一套）。
 * 粒子是世界座標的物件：放出後留在原地 → 船越快煙越平；船停著煙往上；FA 自己把粒子的水平速度
 * 收斂到任務的風（0x443e80 寫入目標 +0x2E/+0x32 = 風速 [0x580e30] 沿風向 [0x583db0]），所以有風時煙會斜，
 * 而且不跟船轉。這裡只改：上升速度目標 +0x30 = SRISE 呎/秒，初速 = (風, SRISE)，壽命 SLIFE/256 秒。
 * 參數（-D）：SFX SFU SFF（煙囪口，呎×256，船身座標 x 右、上、前）SINT SLIFE SR0 SR1 STYPE SRISE SFREE SEYE NSS
 * 效果表（原版 0x53DAE8 100 格，FA_FX 版搬走放大；每格 0x66，空格 word+4 == 0xFFFF）跟飛彈煙/爆炸共用：空格少於 SFREE 就不放；
 * 眼睛（0x51CDAA，模型單位）離船超過 SEYE 單位也不放。 */
typedef struct { int obj, t; } SmkSlot;
typedef char *(__attribute__((stdcall)) *spawn_t)(int, int, int *, int, int, int, int);

static char *puff(int *pos, int age, int rise, int life) {
    char *p = ((spawn_t)0x443E80)(-1, STYPE, pos, 1, SR0, SR1, 0);
    if (!p) return 0;
    int t0 = *(int *)(p + 0x40) - age;              /* 補畫的舊煙：出生時間往前推 → 半徑已經長大 */
    *(int *)(p + 0x40) = t0;
    *(int *)(p + 0x44) = t0 + life;
    *(short *)(p + 0x30) = rise;
    *(int *)(p + 0x22) = (int)*(short *)(p + 0x2E) << 8;
    *(int *)(p + 0x26) = rise << 8;
    *(int *)(p + 0x2A) = (int)*(short *)(p + 0x32) << 8;
    return p;
}

void ship_smoke(SmkSlot *tab) {
    /* 只在真的 FA.EXE 裡放煙：0x443E80 必須是煙霧產生函式的開頭 sub esp, 0Ch（測試工具/別的 EXE 版本 → 不放） */
    if (*(volatile unsigned *)0x443E80 != 0x8B0CEC83u) return;
    unsigned idx = G16(0x580BEC);
    if (idx >= G16(0x553838)) return;
    int obj = G32(0x553848 + idx * 4);
    if (!obj) return;
    int now = G32(0x552928);
    SmkSlot *S = 0, *old = &tab[0];
    int i, fresh = 0;
    for (i = 0; i < NSS; i++) {
        if (tab[i].obj == obj) { S = &tab[i]; break; }
        if (tab[i].obj == 0 || tab[i].t < old->t) old = &tab[i];
    }
    if (!S) { S = old; S->obj = obj; S->t = now; fresh = 1; }
    else if (now < S->t || now - S->t > 4 * SINT) fresh = 1;     /* 新任務 / 好一陣子沒畫這艘船（鏡頭剛切過來） */
    if (!fresh && now - S->t < SINT) return;
    {   /* 太遠不放（也不記時間：之後靠近時算「剛看到」，一次補滿） */
        int ex = *(volatile short *)0x51CDAA, eu = *(volatile short *)0x51CDAC, ef = *(volatile short *)0x51CDAE;
        if (iabs(ex) > SEYE || iabs(eu) > SEYE || iabs(ef) > SEYE) return;
    }
    S->t = now;
    if (SFREE) {
        int nfree = 0; int a;
        /* 表的位置從 FA 自己的找空格函式 0x443C60 讀（mov eax, 表頭 / cmp eax, 表尾）：FA_FX 版把表搬走並放大 */
        int t0 = G32(0x443C62), t1 = G32(0x443C77);
        if (t1 - t0 < 0x66 || t1 - t0 > 0x66 * 4096) return;
        for (a = t0; a < t1; a += 0x66) if (*(volatile unsigned short *)(a + 4) == 0xFFFF) nfree++;
        if (nfree < SFREE) return;
    }
    unsigned ph = *(unsigned short *)(obj + 0x1D);
    int c = fcos(ph), s = fsin(ph);                     /* Q15 */
    int pos[3];
    pos[0] = *(int *)(obj + 0x11) + (int)(((long long)SFX * c + (long long)SFF * s) >> 15);
    pos[1] = *(int *)(obj + 0x15) + SFU;
    pos[2] = *(int *)(obj + 0x19) + (int)(((long long)SFF * c - (long long)SFX * s) >> 15);
    /* ESSEX_9（Kuoyi：30 節時煙應接近水平、至少一個船身長）：船速 v（世界單位/秒×256，30 節 = SVREF）
       上升速度 SRISE → SRISE_MIN，壽命 SLIFE → SLIFE1（30 節 50.6 單位/秒 × 56 秒 ≈ Essex 2572 單位） */
    int v = *(int *)(obj + 0x34); if (v < 0) v = -v; if (v > SVREF) v = SVREF;
    int rise = SRISE - (SRISE - SRISE_MIN) * v / SVREF;
    int life = SLIFE + (SLIFE1 - SLIFE) * v / SVREF;          /* 9216 × 12963 < 2^31 */
    char *p = puff(pos, 0, rise, life);
    if (!p || !fresh) return;
    /* 補滿整條煙（Kuoyi：切換鏡頭時不要從根部重新長）：船沿目前航向等速直線往回推，每團煙依年齡 a
       放在「a 秒前的煙囪口 + (風, 上升) × a」，跟一直在畫時的位置一樣（煙的速度一出生就等於風/上升） */
    {
        int wx = *(short *)(p + 0x2E), wz = *(short *)(p + 0x32);
        int age;
        for (age = SINT; age < life - SINT; age += SINT) {
            int d = (int)(((long long)v * age) >> 8);     /* 船走的距離（×256） */
            int q[3];
            q[0] = pos[0] - (int)(((long long)d * s) >> 15) + wx * age;
            q[1] = pos[1] + rise * age;
            q[2] = pos[2] - (int)(((long long)d * c) >> 15) + wz * age;
            if (!puff(q, age, rise, life)) break;
        }
    }
}
#endif

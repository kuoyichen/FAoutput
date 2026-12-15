/* 船艦擊沉後慢慢下沉（Kuoyi 2026-12-15：「船艦被擊毀目前就是換個 _A.SH，有沒有可能讓它慢慢沉沒（甚至隨機翹起一邊沉沒）」）。
 * 不改 FA.EXE：FA 在 HP = 0 時改畫 typedef 的 _A.SH（0x4A7B31），物件一直留著，但沒有「死亡時刻」欄位。
 * 所以殘骸 SH 自己記：每艘（物件編號）第一次被畫成殘骸的時鐘 = 開始下沉的時間。
 * 每個 LOD 入口換成 F0 → 這個函式 → 回傳接著要跑的位元組碼：
 *   還沒開始（爆炸中）：原本的 LOD；
 *   下沉中：C4 零件（整個船身 = 零件，位置 = 下沉深度 + 繞水線中心的傾斜，滾轉 / 俯仰）；
 *   全部沉到水面下：NONE（不畫）。
 * FA 沒有 z-buffer，海面先畫，所以水面下的船身會蓋在海面上 → 每次畫之前把世界高度在水線以下的頂點
 * 沿「世界的上」推回水線（部分沉沒的面被水線切齊），整個面都在水下的就改成 `38 rel16` 跳過。
 * 這些是同型船共用的 SH 位元組（共用位元組規則）：每次畫都從範本重寫，所以多艘同型船各自正確。
 * C4（0x4D3194）：零件 → 物件 = Rr(roll) · Rp(pitch) · v + pos，軸 (x, 上, 前)；
 *   Rp：前 → 上（正俯仰 = 船頭抬高），Rr：x → 上（正滾轉 = 右舷抬高）。由 Unicorn 跑 FA 的 C4 確認。
 * 由 sink_build.py 用 gcc -m32 -ffreestanding 編譯，不可有重定位：所有資料由呼叫端用指標傳入。 */
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))

enum { H_NV, H_NBLK, H_NFACE, H_NLOD, H_W, H_TTOT, H_DELAY, H_R0, H_RMIN, H_RMAX, H_PMIN, H_PMAX,
       H_BLK, H_TMPL, H_FACE, H_LOD, H_FLAG, H_NSLOT, H_SLOT, H_NONE, H_STATE, H_TVAR, H_LH, H_BH, H_UFT, H_CLEAR, H_N };
/* H_UFT = 一個 SH 單位幾呎 ×256；H_CLEAR = 1：下沉時把甲板上的飛機清掉（Kuoyi 2026-12-15） */
/* H_R0 = 最高點離水線高度（艦島頂），H_LH / H_BH = 半長 / 半寬 */
/* H_STATE（除錯 / 測試用）：最後一次的 t、深度、滾轉、俯仰、回傳種類 */

typedef struct { int obj, idx, t0, seen, var, d1; } Slot;   /* d1 = 最後姿勢下最高點離水線（全部沒入要沉的深度） */

/* sin，角度 65536 = 360°，回傳 ×16384 */
static int isin(int a) {
    a &= 0xFFFF;
    int neg = 0;
    if (a >= 0x8000) { a -= 0x8000; neg = 1; }
    int x = a >> 1;
    int y = (x * (0x4000 - x)) >> 12;
    y = (y * (12698 + ((y * 3686) >> 14))) >> 14;
    return neg ? -y : y;
}

static unsigned mix(unsigned h) {
    h ^= h >> 16; h *= 0x7feb352dU; h ^= h >> 15; h *= 0x846ca68bU; h ^= h >> 16;
    return h;
}

/* u：0..4096（Q12）；smoothstep */
static int smooth(int u) { if (u <= 0) return 0; if (u >= 4096) return 4096; return (u * u >> 12) * (3 * 4096 - 2 * u) >> 12; }

int ship_sink(unsigned char *cb, int *H, int lod) {
    unsigned idx = G16(0x580BEC);
    int now = G32(0x552928);
    int obj = 0;
    if (idx < G16(0x553838)) obj = G32(0x553848 + idx * 4);
    int i, k;

    /* 每艘一個 slot：開始時間、亂數 */
    Slot *S = (Slot *)(cb + H[H_SLOT]);
    int ns = H[H_NSLOT];
    Slot *P = 0, *old = &S[0];
    for (i = 0; i < ns; i++) {
        if (S[i].obj == obj && S[i].idx == (int)idx) { P = &S[i]; break; }
        if (S[i].obj == 0 || S[i].seen < old->seen) old = &S[i];
    }
    if (!P || now < P->seen) {                 /* 新的殘骸，或新任務（時鐘倒退） */
        if (!P) P = old;
        P->obj = obj; P->idx = idx; P->t0 = now;
        P->var = (int)mix(idx * 0x9E3779B1U ^ (unsigned)now * 0x85EBCA6BU ^ (unsigned)obj);
        P->d1 = 0;
    }
    P->seen = now;
    unsigned var = (unsigned)P->var;

    /* 時間軸：u = 0..1（Q12），總長 TTOT×(0.8..1.2) */
    int ttot = H[H_TTOT];
    ttot += (ttot >> 7) * ((((int)((var >> 20) & 0xFF) - 128) * H[H_TVAR]) >> 10) >> 7;   /* TVAR：±比例 ×1024 */
    int t = now - P->t0 - H[H_DELAY];
    int u = 0;
    if (t > 0) u = t >= ttot ? 4096 : (t << 12) / ttot;
    /* 傾斜：滾轉（側傾）前 50% 時間慢慢到最大；俯仰（一端翹起）越後面越大（u²） */
    int rmag = H[H_RMIN] + (int)((var & 0xFFFF) * (unsigned)(H[H_RMAX] - H[H_RMIN]) >> 16);
    int pmag = H[H_PMIN] + (int)(((var >> 8) & 0xFFFF) * (unsigned)(H[H_PMAX] - H[H_PMIN]) >> 16);
    if (var & 0x1000000) rmag = -rmag;
    if (var & 0x2000000) pmag = -pmag;
    /* 深度 = D1 × (0.3u + 0.7u³)：一開始慢慢下沉、最後加速沒入。
     * D1 = 最高點（艦島頂）+ 半長 × sin|俯仰| + 半寬 × sin|滾轉| + 4 → u = 1 時剛好全部沒入 */
    if (!P->d1) {                                  /* 第一次：用最後的滾轉 / 俯仰算每個頂點（繞水線中心）的高度 */
        int r1 = rmag, p1 = pmag;
        int s_r = isin(r1), c_r = isin(r1 + 0x4000), s_p = isin(p1), c_p = isin(p1 + 0x4000);
        const short *T0 = (const short *)(cb + H[H_TMPL]);
        int Wv = H[H_W], mx = 0;
        for (i = 0; i < H[H_NV]; i++) {
            int x = T0[3 * i], f = T0[3 * i + 1], up = T0[3 * i + 2] - Wv;
            int hh = (s_r * x + c_r * ((c_p * up + s_p * f) >> 14)) >> 14;
            if (hh > mx) mx = hh;
        }
        P->d1 = mx + 3;
    }
    int D1 = P->d1;
    int u3 = ((u * u >> 12) * u) >> 12;
    int depth = (D1 * ((u * 1229 >> 12) + (u3 * 2867 >> 12))) >> 12;
    int roll = rmag * smooth(u * 2) >> 12;
    int pitch = (pmag * (u * u >> 12)) >> 12;
    if (t <= 0) depth = roll = pitch = 0;

    int sr = isin(roll), cr = isin(roll + 0x4000), sp = isin(pitch), cp = isin(pitch + 0x4000);
    int W = H[H_W];
    /* 繞水線中心 (0, W, 0) 轉：pos = P - R·P - (0, depth, 0) */
    int crcp = cr * cp >> 14;
    int px = (sr * cp >> 14) * W >> 14;
    int pu = W - (crcp * W >> 14) - depth;
    int pf = sp * W >> 14;

    /* 頂點：從範本重寫；世界高度 < W 的沿世界上方向推回 W */
    const unsigned short *B = (const unsigned short *)(cb + H[H_BLK]);
    const short *T = (const short *)(cb + H[H_TMPL]);
    unsigned char *F = cb + H[H_FLAG];
    int up_x = sr, up_u = crcp, up_f = cr * sp >> 14;      /* 零件座標裡的「世界上」（×16384） */
    int nabove = 0, g = 0;
    for (k = 0; k < H[H_NBLK]; k++) {
        short *V = (short *)(cb + B[3 * k] + 6);
        int n = B[3 * k + 1];
        for (i = 0; i < n; i++, g++) {
            int x = T[3 * g], f = T[3 * g + 1], up = T[3 * g + 2];
            int h = pu + ((sr * x + cr * ((cp * up + sp * f) >> 14)) >> 14);
            if (h < W) {
                int d = W - h;
                x += (d * up_x + 8192) >> 14; up += (d * up_u + 8192) >> 14; f += (d * up_f + 8192) >> 14;
                F[g] = 1;
            } else { F[g] = 0; nabove++; }
            V[3 * i] = (short)x; V[3 * i + 1] = (short)f; V[3 * i + 2] = (short)up;
        }
    }
    /* 面：全部頂點都在水下 → 38 rel16 跳過；否則還原原本的前 3 byte */
    unsigned char *Fc = cb + H[H_FACE];
    for (k = 0; k < H[H_NFACE]; k++) {
        unsigned off = Fc[0] | Fc[1] << 8, len = Fc[2] | Fc[3] << 8;
        int n = Fc[7];
        const unsigned char *ix = Fc + 8;
        int all = 1;
        for (i = 0; i < n; i++) if (!F[ix[2 * i] | ix[2 * i + 1] << 8]) { all = 0; break; }
        unsigned char *f = cb + off;
        if (all) { f[0] = 0x38; f[1] = (unsigned char)(len - 3); f[2] = (unsigned char)((len - 3) >> 8); }
        else { f[0] = Fc[4]; f[1] = Fc[5]; f[2] = Fc[6]; }
        Fc += 8 + 2 * n;
    }

    /* 甲板上的飛機（Kuoyi 2026-12-15：「船艦擊毀時，就清除甲板上所有飛機」）：
     * 開始下沉後，每次畫都找停在這艘船上的飛機（typedef 第一個 byte = 5，不是人類玩家，離地 < 40 呎，
     * 在船身範圍內），把物件的「存在」位元 obj+1 bit 0 清掉 —— FA 自己讓物件消失（未出場）用的就是這個位元
     * （0x4A7977 / 0x4A799F），畫圖迴圈 0x4A7AB2 與模擬都會跳過。 */
    if (t > 0 && H[H_CLEAR] && obj) {
        int n = G16(0x553838);
        int sx = G32(obj + 0x11), sy = G32(obj + 0x15), sz = G32(obj + 0x19);
        int hs = isin(G16(obj + 0x1D)), hc = isin(G16(obj + 0x1D) + 0x4000);
        int uft = H[H_UFT];
        int lmax = ((H[H_LH] * uft) >> 8) + 30, bmax = ((H[H_BH] * uft) >> 8) + 30;
        int ytop = ((H[H_R0] * uft) >> 8) + 60;
        for (i = 1; i < n; i++) {
            int o = G32(0x553848 + i * 4);
            if (!o || o == obj) continue;
            if (!(*(volatile unsigned char *)(o + 1) & 1)) continue;
            int td = G32(o + 5);
            if (!td || *(volatile unsigned char *)td != 5) continue;
            if (*(volatile unsigned char *)(o + 0x10) & 0x80) continue;          /* 人類玩家留著 */
            int dx = (G32(o + 0x11) - sx) >> 8, dz = (G32(o + 0x19) - sz) >> 8, dy = (G32(o + 0x15) - sy) >> 8;
            if (dx < -4000 || dx > 4000 || dz < -4000 || dz > 4000) continue;
            if (dy < -60 || dy > ytop) continue;
            if (G32(o + 0x15) - G32(o + 0x2F) > 40 * 256) continue;              /* 飛行中的不算 */
            int lon = (dx * hs + dz * hc) >> 14, lat = (dx * hc - dz * hs) >> 14;
            if (lon < -lmax || lon > lmax || lat < -bmax || lat > bmax) continue;
            *(volatile unsigned char *)(o + 1) &= 0xFE;
        }
    }

    int *ST = (int *)(cb + H[H_STATE]);
    ST[0] = t; ST[1] = depth; ST[2] = roll; ST[3] = pitch;
    const unsigned short *L = (const unsigned short *)(cb + H[H_LOD]);
    if (t <= 0) { ST[4] = 0; return (int)(cb + L[2 * lod + 1]); }       /* 原本的 LOD */
    if (!nabove) { ST[4] = 2; return (int)(cb + H[H_NONE]); }         /* 全部沉沒：不畫 */
    unsigned char *c4 = cb + L[2 * lod];
    short *q = (short *)(c4 + 2);
    q[0] = (short)px; q[1] = (short)pu; q[2] = (short)pf;
    q[3] = 0; q[4] = (short)pitch; q[5] = (short)roll;
    ST[4] = 1;
    return (int)c4;
}

/* TORP.SH v3 外觀（2026-12-15，Kuoyi：魚雷機投雷要「先自由落體落水，再朝船直跑拉航跡」；不改 FA.EXE）。
 * FA 裡魚雷物件本身照 JT 在空中滑向船（改不了）；這裡只決定「畫在哪裡」：
 *   第一段：從第一次看到的高度照重力 16 t^2（FA 世界單位，同 FA 自己的重力 0x4C14E4）往下掉，水平跟著物件；
 *   落到海面：記下著水時刻，1 秒水花；
 *   第二段：畫在海面（雷身中心水下 4），航跡長度 = 著水後時間 × 速度。
 * 物件座標 = 世界座標（obj+0x15 高度，+0x2F 地面高，單位 ×256），所以偏移量 = 物件離水高度 - 畫的高度，
 * 再用物件俯仰 obj+0x1F（正 = 機頭朝上，同 fa_replay）把「水平前、世界上」換成機身座標，讓雷身與航跡都保持水平。
 * 由 torp_build.py 用 gcc -m32 -ffreestanding 編譯，不可有重定位：所有資料由呼叫端用指標傳入。
 * 回傳：0 = 只畫雷身、1 = 雷身＋航跡、2 = 雷身＋水花。 */
typedef struct { int obj, launch, h0, te, seen; } Slot;   /* h0 = 第一次看到時推回的投放高度（×256）；te = 著水時鐘，0 = 還沒 */
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))

/* sin，角度 65536 = 360°，回傳 ×16384（拋物線近似，誤差 < 0.1%） */
static int isin(int a) {
    a &= 0xFFFF;
    int neg = 0;
    if (a >= 0x8000) { a -= 0x8000; neg = 1; }
    /* 0..0x8000 = 0..180° */
    int x = a >> 1;                         /* 0..0x4000 */
    int y = (x * (0x4000 - x)) >> 12;       /* 4x(1-x)，峰值 0x4000 */
    y = (y * (12698 + ((y * 3686) >> 14))) >> 14;   /* y(0.775 + 0.225y) */
    return neg ? -y : y;
}

int torp_vis(short *V, const short *T, int nb, int nw, int ns, Slot *S, int nslot,
             int lmax, int lmin, int ftail, int nrow, const unsigned short *PT, int npt) {
    unsigned idx = G16(0x580BEC);
    int i;
    if (idx >= G16(0x553838)) return 0;
    int obj = G32(0x553848 + idx * 4);
    if (!obj) return 0;
    int now = G32(0x552928);
    int launch = *(volatile unsigned short *)(obj + 0xE8);
    int age = (now - (launch << 6)) & 0x3FFFFF;          /* 1/256 秒 */
    if (age > 600 * 256) age = 600 * 256;
    int agl = G32(obj + 0x15) - G32(obj + 0x2F);         /* ×256 */
    if (agl < 0) agl = 0;
    if (agl > 3000 * 256) agl = 3000 * 256;              /* 偏移不超過檔頭半徑 3200（更高投放：先畫在物件下 3000 呎） */

    Slot *P = 0, *old = &S[0];
    for (i = 0; i < nslot; i++) {
        if (S[i].obj == obj && S[i].launch == launch) { P = &S[i]; break; }
        if (S[i].obj == 0 || S[i].seen < old->seen) old = &S[i];
    }
    if (!P || now < P->seen) {
        if (!P) P = old;
        int a = age > 40000 ? 40000 : age;
        P->obj = obj; P->launch = launch;
        P->h0 = agl + ((a * a) >> 4);                     /* 16 t^2 ×256 = a^2/4096×256 = a^2/16 */
        P->te = 0;
    }
    P->seen = now;

    /* 畫的高度 hv（×256） */
    int hv;
    if (P->te) hv = 0;
    else {
        int a = age > 40000 ? 40000 : age;
        hv = P->h0 - ((a * a) >> 4);
        if (hv > agl) hv = agl;
        if (hv <= 0) { hv = 0; P->te = now ? now : 1; }
    }

    int sp = isin(*(volatile short *)(obj + 0x1F)), cp = isin(*(volatile short *)(obj + 0x1F) + 0x4000);
    /* 世界「上」偏移 u（單位）→ 機身 (前, 上) */
    /* 世界（水平前 F、上 U）→ 機身：前 = F cosP + U sinP，上 = -F sinP + U cosP（物件俯仰時航跡也要平貼海面） */
#define PUT(k, x, f, u) do { int _f = (f), _u = (u); V[3*(k)] = (short)(x); V[3*(k)+1] = (short)((_f * cp + _u * sp) >> 14); V[3*(k)+2] = (short)((_u * cp - _f * sp) >> 14); } while (0)
    int body_u = hv ? -((agl - hv) >> 8) : -(agl >> 8) - 4;
    for (i = 0; i < nb; i++) PUT(i, T[3*i], T[3*i+1], T[3*i+2] + body_u);

    int sea = -(agl >> 8);
    int ret = 0;
    if (!hv) {
        int w = now - P->te;
        if (w < 0) w = 0;
        int spd = G32(obj + 0x34); if (spd < 0) spd = -spd;
        int L = ((w > 120 * 256 ? 120 * 256 : w) * (spd >> 8)) >> 8;
        if (L > lmax) L = lmax;
        if (w < 256) {                                    /* 1 秒水花：交叉的兩片直立白浪，大小隨時間 */
            int s = 8 + (w * 32 >> 8), h = 2 * s;
            for (i = 0; i < ns; i++) {
                const short *t = T + 3 * (nb + nw + i);
                PUT(nb + nw + i, t[0] * s >> 4, t[1] * s >> 4, sea + (t[2] * h >> 4));
            }
            ret = 2;
        } else if (L >= lmin) {
            for (i = 0; i < nw; i++) {
                const short *t = T + 3 * (nb + i);
                int row = i >> 1;
                PUT(nb + i, t[0], ftail - (L * row) / nrow, sea + t[2]);
            }
            ret = 1;
        }
    }
    /* 每個面的平面點（i16）= 它第一個頂點的新位置：頂點搬了上千單位，舊平面點會讓背面剔除/光影算錯 */
    for (i = 0; i < npt; i++) {
        short *p = (short *)((char *)V - 6 + PT[2 * i]);
        const short *v = V + 3 * PT[2 * i + 1];
        p[0] = v[0]; p[1] = v[2]; p[2] = v[1];          /* 平面點順序 (x, 上, 前)，頂點 (x, 前, 上) */
    }
    return ret;
}

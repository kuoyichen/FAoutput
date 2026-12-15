/* TORP.SH v3 外觀（2026-12-15，Kuoyi：魚雷機投雷要「先自由落體落水，再朝船直跑拉航跡」；不改 FA.EXE）。
 * FA 裡魚雷物件本身照 JT 在空中滑向船（改不了）；這裡只決定「畫在哪裡」：
 *   第一段：從第一次看到的高度照重力 16 t^2（FA 世界單位，同 FA 自己的重力 0x4C14E4）往下掉，水平跟著物件；
 *   落到海面：記下著水時刻，1 秒水花；
 *   第二段：畫在海面（雷身中心水下 4），航跡長度 = 著水後時間 × 速度。
 * 物件座標 = 世界座標（obj+0x15 高度，+0x2F 地面高，單位 ×256），所以偏移量 = 物件離水高度 - 畫的高度，
 * 再用物件俯仰 obj+0x1F（正 = 機頭朝上，同 fa_replay）把「水平前、世界上」換成機身座標，讓雷身與航跡都保持水平。
 * 由 torp_build.py 用 gcc -m32 -ffreestanding 編譯，不可有重定位：所有資料由呼叫端用指標傳入。
 * 回傳：0 = 只畫雷身、1 = 雷身＋航跡、2 = 雷身＋水花；bit2 = 已入水（跳過平衡翼/螺旋槳、雷身改藍色）。
 * 空中（2026-12-15 Kuoyi）：灰身黑頭 + 十字平衡翼 + 會轉的雙葉螺旋槳。 */
#define NPUFF 8
typedef struct { int obj, launch, h0, te, seen, np, v0, dob, offe; } Slot;   /* v0 = 投放機速度（fps×256）、dob = 物件已走的水平距離（ft×256）、offe = 入水時雷身在物件前方多少（ft×256） */   /* np = 已放出的入水白煙團數 */   /* h0 = 第一次看到時推回的投放高度（×256）；te = 著水時鐘，0 = 還沒 */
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
             int lmax, int lmin, int ftail, int nrow, const short *PT, int npt,
             int spin, int p0, int pn, int wcol, int smokew) {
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
        P->te = 0; P->np = 0; P->dob = 0; P->offe = 0;
        /* 投放機 = obj+0xE2（FA 0x4C0D89 建投射物時寫入的發射者編號）；拿它的速度當拋物線的水平初速 */
        int v0 = G32(obj + 0x34);
        unsigned li = *(volatile unsigned short *)(obj + 0xE2);
        if (li && li < G16(0x553838)) { int lo = G32(0x553848 + li * 4); if (lo && lo != obj) v0 = G32(lo + 0x34); }
        if (v0 < 0) v0 = -v0;
        if (v0 > 800 * 256) v0 = 800 * 256;
        P->v0 = v0;
        P->seen = now;
    }
    {   /* 物件本身走的水平距離（每次畫時累加） */
        int dt = now - P->seen; if (dt < 0) dt = 0; if (dt > 1024) dt = 1024;
        int s = G32(obj + 0x34); if (s < 0) s = -s;
        P->dob += (s >> 8) * dt;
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

    /* 拋物線（Kuoyi 2026-12-15）：空中雷身照投放機速度 v0 水平前進，畫在物件前方 off；入水後 3 秒內縮回物件位置（水中減速） */
    int off;
    if (!P->te) {
        int a = age > 40000 ? 40000 : age;
        off = (P->v0 >> 8) * a - P->dob;
        if (off < 0) off = 0;
        if (off > 2500 * 256) off = 2500 * 256;
        P->offe = off;
    } else {
        int w = now - P->te; if (w < 0) w = 0;
        off = w >= 768 ? 0 : (int)(((long long)P->offe * (768 - w)) / 768);
    }
    int offu = off >> 8;

    int sp = isin(*(volatile short *)(obj + 0x1F)), cp = isin(*(volatile short *)(obj + 0x1F) + 0x4000);
    /* 世界「上」偏移 u（單位）→ 機身 (前, 上) */
    /* 世界（水平前 F、上 U）→ 機身：前 = F cosP + U sinP，上 = -F sinP + U cosP（物件俯仰時航跡也要平貼海面） */
#define PUT(k, x, f, u) do { int _f = (f), _u = (u); V[3*(k)] = (short)(x); V[3*(k)+1] = (short)((_f * cp + _u * sp) >> 14); V[3*(k)+2] = (short)((_u * cp - _f * sp) >> 14); } while (0)
    int body_u = hv ? -((agl - hv) >> 8) : -(agl >> 8) - 4;
    /* 螺旋槳：頂點 p0..p0+pn 繞雷身軸（模板 x=0,上=0）轉 */
    int pa = now * spin, ps = isin(pa), pc = isin(pa + 0x4000);
    for (i = 0; i < nb; i++) {
        int x = T[3*i], u = T[3*i+2];
        if (i >= p0 && i < p0 + pn) { int x2 = (x * pc - u * ps) >> 14; u = (x * ps + u * pc) >> 14; x = x2; }
        PUT(i, x, T[3*i+1] + offu, u + body_u);
    }

    int sea = -(agl >> 8);
    int ret = 0;
    if (!hv) {
        int w = now - P->te;
        if (w < 0) w = 0;
        int spd = G32(obj + 0x34); if (spd < 0) spd = -spd;
        int L = ((w > 120 * 256 ? 120 * 256 : w) * (spd >> 8)) >> 8;
        if (L > lmax) L = lmax;
        /* 入水白煙（Kuoyi 2026-12-15：要 F22 高 G 第一版的白煙 = FA 自己的 smoke.SH 白色煙團 type 9）：
         * 入水後 smokew 內分 NPUFF 次呼叫 FA 煙團產生器 0x443e80，煙團留在原地、半徑 r0 → r1、壽命 1.5 秒。 */
        while (P->np < NPUFF && w * NPUFF >= P->np * smokew) {
            /* 偏移（呎）x 前 上：[(0, 0, 4), (-7, 5, 8), (7, -5, 8), (3, 9, 14), (-3, -9, 14), (9, 2, 20), (-9, -2, 20), (0, 0, 26)]，打包成常數避免 .rodata 重定位 */
            unsigned long long OX = 0x00f709fd0307f900ULL, OF = 0x00fe02f709fb0500ULL, OU = 0x1a14140e0e080804ULL;
            int k = P->np++;
            int pos[3];
            /* 入水點 = 物件前方 offe（照物件航向，用 FA 自己的矩陣 0x4d5e58 / 旋轉 0x4d64d8，同 F22_7） */
            int m[16], v[3];
            typedef void (__attribute__((stdcall)) *Mat)(int *, int, int, int);
            typedef void (__attribute__((stdcall)) *Rot)(int *, int *);
            ((Mat)0x4d5e58)(m, *(volatile short *)(obj + 0x1D), 0, 0);
            v[0] = 0; v[1] = 0; v[2] = (P->offe >> 8) << 8;
            ((Rot)0x4d64d8)(v, m);
            pos[0] = G32(obj + 0x11) + v[0] + (signed char)(OX >> (8 * k)) * 256;
            pos[1] = G32(obj + 0x2F) + (signed char)(OU >> (8 * k)) * 256;
            pos[2] = G32(obj + 0x19) + v[2] + (signed char)(OF >> (8 * k)) * 256;
            typedef char *(__attribute__((stdcall)) *Spawn)(int, int, int *, int, int, int, int);
            char *pf = ((Spawn)0x443e80)(-1, 9, pos, 1, 6 + 2 * k, 30 + 4 * k, 0);
            if (pf) *(int *)(pf + 0x44) = *(int *)(pf + 0x40) + 384;
        }
        if (0) {
        } else if (L >= lmin) {
            for (i = 0; i < nw; i++) {
                const short *t = T + 3 * (nb + i);
                int row = i >> 1;
                PUT(nb + i, t[0], ftail + offu - (L * row) / nrow, sea + t[2]);
            }
            ret = 1;
        }
    }
    /* 每個面：平面點（i16）= 第一個頂點新位置；法向量 = 模板法向量（世界水平時）照同樣轉法轉；雷身色號依空中/水中 */
    int water = !hv;
    for (i = 0; i < npt; i++) {
        const short *e = PT + 6 * i;
        char *f = (char *)V - 6 + (unsigned short)e[0];
        short *p = (short *)f, *n = (short *)(f - 6);
        const short *v = V + 3 * (unsigned short)e[1];
        p[0] = v[0]; p[1] = v[2]; p[2] = v[1];          /* 平面點順序 (x, 上, 前)，頂點 (x, 前, 上) */
        int nx = e[2], nu = e[3], nf = e[4], aux = (unsigned short)e[5];
        if (aux & 1) { int x2 = (nx * pc - nu * ps) >> 14; nu = (nx * ps + nu * pc) >> 14; nx = x2; }
        n[0] = (short)nx; n[1] = (short)((nu * cp - nf * sp) >> 14); n[2] = (short)((nf * cp + nu * sp) >> 14);
        if (aux >> 8) *(unsigned short *)(f - 8) = (unsigned short)((water && !(aux & 2)) ? wcol : (aux >> 8));
    }
    if (water) ret |= 4;
    return ret;
}

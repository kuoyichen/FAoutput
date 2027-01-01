/* 惡劣海象 v3：甲板上的東西跟著晃（Kuoyi 2026-12-23 測 CVN68_X2：「船晃得很好，但甲板上的飛機一格一格的跳，小人都浮空」）。
 * 放在艦島 SH（CVN68T.SH，FA 附掛在航艦上的物件）開頭的 F0，每次畫艦島時跑（CVN68.SH 沒有空間了）。
 * 1) 找本艦：最近的 typedef+0x7D == _CARRIERProc（0x4BD5B0）的物件（P_RNEAR 內）。
 * 2) 停在甲板/機庫上的飛機（class 4，在船身範圍內，離地 < P_AGL）：obj+0x27（地面快取到期時鐘）= 0
 *    → FA 每一幀重掃地面（AI 飛機原本 1 秒才掃一次 = 一格一格跳，錄影 flight_20261223_183522 確認）。
 * 3) 附掛物件（obj+1 & 0x400：艦島、Cat Officer、Mule、Meatball…）：第一次看到時記下它在航艦「只轉航向」的本地座標
 *    （FA 擺放時船是平的），之後每次 = 航艦位置 + 航艦完整姿態矩陣 × 本地座標，俯仰/滾轉 = 航艦的（依航向差轉換）。
 *    FA 的騎乘程式每幀從目前位置取本地座標再放回（只轉航向），所以這裡寫的位置會保留到下一幀（晚一幀）。
 * 矩陣：FA 0x4D5E58(&m, hdg, pitch, roll)（stdcall，3x3 i16 Q15），世界 = 列 (m0,m3,m6)/(m1,m4,m7)/(m2,m5,m8) × 本地；
 *   本地 = 轉置（NIMZ 升降機已在遊戲裡驗證）。座標 = 物件 +0x11/+0x15/+0x19（i32，<<8），角度 +0x1D/+0x1F/+0x21。
 * 由 sea_build.py 用 gcc -m32 -ffreestanding 編譯，不可有重定位：參數表 / slot 表用指標傳入。 */
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))
#define S16(a) (*(volatile short *)(a))
#define CARRIER_PROC 0x4BD5B0

enum { D_RNEAR, D_BX, D_ZMIN, D_ZMAX, D_YMIN, D_YMAX, D_AYMIN, D_AYMAX, D_AGL, D_NSLOT, D_LASTCLK, D_CAT, D_LDECK, D_BOW0, D_BOW1, D_LIFT, D_PRESS, D_N };   /* D_CAT = 0：關掉彈射壓甲板（v4） */
/* 全部是世界單位 <<8（= F2 單位 ×256）。D_AY* = 附掛物件第一次看到時離航艦原點的高度範圍（甲板）。 */

typedef struct { int obj, idx, bx, by, bz, h; } Slot;   /* h = y − obj+0x2F（FA 的停放高度差） */
typedef struct { int obj, idx, rest; } Rest;      /* 彈射：在彈射器上（狀態 7/8）時記下 y − 地面（停機高度） */
#define NREST 8

typedef void (__attribute__((stdcall)) *MatFn)(short *, int, int, int);

static int isin(int a) {
    a &= 0xFFFF;
    int neg = 0;
    if (a >= 0x8000) { a -= 0x8000; neg = 1; }
    int x = a >> 1;
    int y = (x * (0x4000 - x)) >> 12;
    y = (y * (12698 + ((y * 3686) >> 14))) >> 14;
    return neg ? -y : y;
}

static int dot(int a, int b, int c, int ma, int mb, int mc) {
    return (int)(((long long)a * ma + (long long)b * mb + (long long)c * mc) >> 15);
}

static int iabs(int v) { return v < 0 ? -v : v; }

void ship_deck(int *P) {
    unsigned idx = G16(0x580BEC), n = G16(0x553838);
    if (idx >= n) return;
    int me = G32(0x553848 + idx * 4);
    if (!me) return;
    unsigned i;
    int cv = 0, bd = P[D_RNEAR];
    for (i = 1; i < n; i++) {
        int o = G32(0x553848 + i * 4);
        if (!o || !(G32(o + 1) & 1)) continue;
        int td = G32(o + 5);
        if (!td || G32(td + 0x7D) != CARRIER_PROC) continue;
        int d = iabs(G32(o + 0x11) - G32(me + 0x11)) + iabs(G32(o + 0x19) - G32(me + 0x19));
        if (d < bd) { bd = d; cv = o; }
    }
    if (!cv) return;

    Slot *S = (Slot *)(P + D_N);
    int ns = P[D_NSLOT], k;
    int now = G32(0x552928);
    if (now < P[D_LASTCLK]) {                                            /* 新任務（時鐘倒退） */
        for (k = 0; k < ns; k++) S[k].obj = 0;
        for (k = 0; k < NREST; k++) ((Rest *)(S + ns))[k].obj = 0;
    }
    P[D_LASTCLK] = now;

    int ch = G16(cv + 0x1D), cp = S16(cv + 0x1F), cr = S16(cv + 0x21);
    short M[9], H[9];
    ((MatFn)0x4D5E58)(M, ch, cp, cr);
    ((MatFn)0x4D5E58)(H, ch, 0, 0);
    int cx = G32(cv + 0x11), cy = G32(cv + 0x15), cz = G32(cv + 0x19);

    for (i = 1; i < n; i++) {
        int o = G32(0x553848 + i * 4);
        if (!o || o == cv) continue;
        int fl = G32(o + 1);
        if (!(fl & 1)) continue;
        int cls = *(volatile unsigned char *)o;
        if (cls == 6) continue;
        int dx = G32(o + 0x11) - cx, dy = G32(o + 0x15) - cy, dz = G32(o + 0x19) - cz;
        int R = P[D_ZMAX] - P[D_ZMIN];                                   /* 粗略：任何航向都蓋得到 */
        if (iabs(dx) > R || iabs(dz) > R) continue;
        if (cls == 4) {
            int lx = dot(dx, dy, dz, H[0], H[1], H[2]);
            int ly = dot(dx, dy, dz, H[3], H[4], H[5]);
            int lz = dot(dx, dy, dz, H[6], H[7], H[8]);
            if (iabs(lx) > P[D_BX] || lz < P[D_ZMIN] || lz > P[D_ZMAX] || ly < P[D_YMIN] || ly > P[D_YMAX]) continue;
            if (G32(o + 0x15) - G32(o + 0x2F) > P[D_AGL]) continue;      /* 在空中 */
            G32(o + 0x27) = 0;                                           /* 下一幀重掃地面 */
            /* 彈射（v4，Kuoyi：彈射路徑沒有貼船）：狀態 9 衝程中 FA 只管速度，船頭往下時飛機維持高度飛離甲板（A-6 離甲板 64 呎）。
             * 狀態 7/8 記下停機高度 rest；狀態 9 且腳下還是甲板時，飛機高於 甲板 + rest 就壓回去（跟著彈射軌道）。 */
            int stt = *(volatile unsigned char *)(o + 0xE3), surf = G32(o + 0x2F);
            if (stt < 7 || (stt > 9 && stt != 17 && stt != 18)) continue;
            if (surf - cy < P[D_YMIN] || surf - cy > P[D_YMAX]) continue;    /* 腳下不是甲板（已過艦艏，海面） */
            Rest *R = (Rest *)(S + ns), *rs = 0, *rf = 0;
            for (k = 0; k < NREST; k++) {
                if (R[k].obj == o && R[k].idx == (int)i) { rs = &R[k]; break; }
                if (!rf && (!R[k].obj || k == NREST - 1)) rf = &R[k];
            }
            if (stt < 9) {
                if (!rs) { rs = rf; rs->obj = o; rs->idx = i; }
                rs->rest = G32(o + 0x15) - surf;
                continue;
            }
            if (!rs) continue;
            int y = G32(o + 0x15), dk = surf + rs->rest;                  /* 貼傾斜甲板的高度 */
            /* v9：錄影 232509/232531/232546 — v8 把飛機抬離甲板後 FA 又讓它落回甲板 = 300 fps 觸地（0x477140 速度 − PLANE[66] > 50
             * → 墜毀），所以不抬，改成狀態 9/17/18 都壓在甲板上（再低 PRESS 呎，船頭下沉時也不離地；FA 會把它推回地面）。 */
            if (P[D_CAT] && y - (dk - P[D_PRESS]) > 256) y = dk - P[D_PRESS];
            /* v8（Kuoyi：7N 每次都墜海）：飛機在艦艏離開甲板時若低於「水平甲板 + rest」，FA 判定撞船（錄影：
             * 船頭只低 8 呎、飛機在 lz 1645、y 216 < 222 就死）。艦艏前一段（BOW0..BOW1）把最低高度從
             * 傾斜甲板漸漸拉到水平甲板 + rest，只往上抬。 */
            int lv = cy + P[D_LDECK] + rs->rest;
            if (P[D_LIFT] && lv > dk) {
                int f = (lz - P[D_BOW0]) / ((P[D_BOW1] - P[D_BOW0]) >> 8);  /* 0..256 */
                if (f > 256) f = 256;
                if (f > 0) {
                    int mn = dk + (int)(((long long)(lv - dk) * f) >> 8);
                    if (y < mn) y = mn;
                }
            }
            G32(o + 0x15) = y;
            continue;
        }
        if (!(fl & 0x400)) continue;                                     /* 只動附掛物件 */
        Slot *s = 0, *fr = 0;
        for (k = 0; k < ns; k++) {
            if (S[k].obj == o && S[k].idx == (int)i) { s = &S[k]; break; }
            if (!S[k].obj && !fr) fr = &S[k];
        }
        if (!s) {
            int lx = dot(dx, dy, dz, H[0], H[1], H[2]);
            int ly = dot(dx, dy, dz, H[3], H[4], H[5]);
            int lz = dot(dx, dy, dz, H[6], H[7], H[8]);
            if (iabs(lx) > P[D_BX] || lz < P[D_ZMIN] || lz > P[D_ZMAX] || ly < P[D_AYMIN] || ly > P[D_AYMAX]) continue;
            if (!fr) continue;
            s = fr; s->obj = o; s->idx = i; s->bx = lx; s->by = ly; s->bz = lz; s->h = G32(o + 0x15) - G32(o + 0x2F);
        }
        int wx = dot(s->bx, s->by, s->bz, M[0], M[3], M[6]);
        int wy = dot(s->bx, s->by, s->bz, M[1], M[4], M[7]);
        int wz = dot(s->bx, s->by, s->bz, M[2], M[5], M[8]);
        G32(o + 0x11) = cx + wx;
        G32(o + 0x15) = cy + wy;
        /* v6（傾印檔 FA.DMP，v3）：附掛物件的地面快取 obj+0x2F = 200 呎、到期 +0x27 = 0x7FFF00（永不更新），
         * FA 的 GV 移動每次把 y 設成 +0x2F + 停放高度差 → 回到水平。把 +0x2F 改成傾斜點的地面高度。 */
        G32(o + 0x2F) = cy + wy - s->h;
        G32(o + 0x19) = cz + wz;
        /* v5（Kuoyi：小人又跳）：FA 的船移動（0x424BCC）把船的俯仰/滾轉清成 0 後，乘客表 0x58E870
         * （90 × 0x18：+0 物件編號、+6/+A/+E 船本地座標）用 0x411D40 重新擺放附掛物件 → 回到水平位置，
         * 所以畫面在傾斜/水平之間跳。把乘客表裡的本地座標改成「傾斜點在只轉航向座標系的位置」，
         * FA 自己擺放時就落在傾斜點上。 */
        for (k = 0; k < 90; k++) {
            int e = 0x58E870 + k * 0x18;
            if (G16(e) != i) continue;
            G32(e + 6) = dot(wx, wy, wz, H[0], H[1], H[2]);
            G32(e + 10) = dot(wx, wy, wz, H[3], H[4], H[5]);
            G32(e + 14) = dot(wx, wy, wz, H[6], H[7], H[8]);
        }
        int dh = (G16(o + 0x1D) - ch) & 0xFFFF;
        int sn = isin(dh), cs = isin(dh + 0x4000);
        S16(o + 0x1F) = (short)((cp * cs + cr * sn) >> 14);
        S16(o + 0x21) = (short)((cr * cs - cp * sn) >> 14);
    }
}

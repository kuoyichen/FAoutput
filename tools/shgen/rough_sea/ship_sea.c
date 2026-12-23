/* 惡劣海象：航艦甲板隨風速俯仰 / 滾轉（Kuoyi 2026-12-23，不改 FA.EXE）。
 * 每次畫船時（SH 開頭的 F0）寫入「這艘船物件」自己的姿態：obj+0x1F 俯仰、obj+0x21 滾轉（角度 65536 = 360°）。
 * FA 的碰撞（0x42CC41）在船的俯仰或滾轉不為 0、且 typedef+9 & 0x300（航艦 $c8331 有）時，用完整的
 * 航向/俯仰/滾轉矩陣把降落箱轉到船的座標 → 甲板碰撞面跟著傾斜；停在甲板上的飛機斜度取自船的姿態。
 * 寫的是物件欄位，不是共用的 SH 位元組，所以多艘同型船各自獨立（相位用物件編號錯開）。
 * 風速 = 任務檔 `wind 方向 風速` 的風速（FA 存在 0x580E30，單位推測 ft/s；沒寫時 FA 隨機 7..28）。
 * 振幅 amp = (風速 − W0) / (W1 − W0)，限 0..1；俯仰 = amp × PMAX × (0.7 sin(t/T1) + 0.3 sin(t/T2))，滾轉同理。
 * 由 sea_build.py 用 gcc -m32 -ffreestanding 編譯，不可有重定位：參數表用指標傳入。 */
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))

enum { P_W0, P_W1, P_FORCE, P_PMAX, P_RMAX, P_T1, P_T2, P_T3, P_T4, P_HMAX, P_T5, P_N };
/* v13 升降（Kuoyi 2026-12-24：風速 45 以上 ±10 ft）：P_HMAX = 呎 ×256，P_T5 = 週期 ×256；寫 obj+0x15（船在海上的高度，原本 0）。 */
/* P_T* = 週期 ×256（秒）；P_PMAX/P_RMAX = 角度單位（65536 = 360°）；P_FORCE = 1：不看風速，固定最大；
 */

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

/* 時鐘 now（1/256 秒）→ 週期 T（秒 ×256）的角度：now / T × 65536，避免溢位分兩段 */
static int phase(int now, int T) {
    int q = now / T, r = now - q * T;
    return (q << 16) + (r << 16) / T;          /* r < T <= 32767 秒×256 → 不溢位 */
}

void ship_sea(int *P) {
    unsigned idx = G16(0x580BEC);
    if (idx >= G16(0x553838)) return;
    int obj = G32(0x553848 + idx * 4);
    if (!obj) return;
    int wind = G32(0x580E30);
    int amp;                                         /* Q12 */
    if (P[P_FORCE]) amp = 4096;
    else {
        amp = (wind - P[P_W0]) * 4096 / (P[P_W1] - P[P_W0]);
        if (amp < 0) amp = 0;
        if (amp > 4096) amp = 4096;
    }
    int now = G32(0x552928);
    int ph = (int)(idx * 0x3C6Fu);                   /* 每艘不同相位 */
    int sp = (isin(phase(now, P[P_T1]) + ph) * 7 + isin(phase(now, P[P_T2]) + ph * 3) * 3) / 10;
    int sr = (isin(phase(now, P[P_T3]) + ph * 5) * 3 + isin(phase(now, P[P_T4]) + ph * 7)) / 4;
    int pitch = P[P_PMAX] * amp / 4096 * sp / 16384;   /* PMAX < 8192 → 32 位元不溢位 */
    int roll = P[P_RMAX] * amp / 4096 * sr / 16384;
    if (P[P_HMAX]) {                                 /* 0 = 不寫高度（舊版行為） */
        int sh = (isin(phase(now, P[P_T5]) + ph * 11) * 3 + isin(phase(now, P[P_T5] * 5 / 8) + ph * 13)) / 4;
        *(volatile int *)(obj + 0x15) = P[P_HMAX] / 64 * amp / 64 * sh / 16384;   /* HMAX < 2^20 → 不溢位 */
    }
    *(volatile short *)(obj + 0x1F) = (short)pitch;
    *(volatile short *)(obj + 0x21) = (short)roll;
}

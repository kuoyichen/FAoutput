/* 惡劣海象 v10：尾跡平貼海面（Kuoyi 2026-12-23：「水波 wake 會跟著晃，水波應該要平貼海面」）。
 * 尾跡是船 SH 裡的平面（wake_curve.py），FA 用船的完整姿態畫 → 跟著船俯仰/滾轉。
 * 航艦 SH 的尾跡 stub 原本 call wake_trail(vb, slots)，改成 call sea_wake（sea_build.py 的 x86）：
 *   r = wake_trail(vb, slots); wake_level(vb, ZW); return r
 * wake_level 只改每個頂點的高度 u：FA 用完整姿態 M 畫出來的世界高度 = ZW（M = FA 0x4D5E58，世界 y = (x·M1 + u·M4 + 前·M7)>>15）。
 * x / 前 保持 wake_trail 算的值不動（v10 第一版連 x/前 一起轉 M^T·H，整數捨入讓細長面翻成反向/扭面 → Kuoyi 看到天空一秒的橫條），
 * 所以 wake_trail 保證的「順時針凸四邊形」原封不動；高度是 x/前 的線性函數 → 面仍是平的。水平位置誤差 = 1 − cos（5° 時 0.4%）。
 * SH 頂點 = (x, 前, 上)，FA 本地 = (x, 上, 前)。
 * 放在尾跡 slot 表的後段（NSLOT 24 → 8，wake_trail 只有一個 lea 用到 NSLOT，sea_build 一起改）：CVN68.SH 已經滿了。
 * 寫的是共用 SH 位元組，但每次畫之前（同一個 F0）由這艘船自己寫 → 多艘同型船各自正確。
 * gcc -m32 -ffreestanding，不可有重定位。 */
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))
typedef void (__attribute__((stdcall)) *MatFn)(short *, int, int, int);

static int dot3(int a, int b, int c, int m0, int m1, int m2) { return (a * m0 + b * m1 + c * m2) >> 15; }

void wake_level(short *vb, int zw) {
    int nv = vb[-2], k;                                /* 82 區塊：0x82, 點數, 0, 頂點… */
    unsigned idx = G16(0x580BEC);
    if (idx >= G16(0x553838)) return;
    int obj = G32(0x553848 + idx * 4);
    if (!obj) return;
    int h = G16(obj + 0x1D);
    int p = *(volatile short *)(obj + 0x1F), r = *(volatile short *)(obj + 0x21);
    if (!p && !r) {
        for (k = 0; k < nv; k++) vb[3 * k + 2] = (short)zw;
        return;
    }
    short M[9];
    ((MatFn)0x4D5E58)(M, h, p, r);
    int den = M[4];                                    /* cos p · cos r（×32768），|p|,|r| < 30° → > 0 */
    for (k = 0; k < nv; k++) {
        short *v = vb + 3 * k;
        v[2] = (short)((zw * 32768 - v[0] * M[1] - v[1] * M[7]) / den);
    }
}

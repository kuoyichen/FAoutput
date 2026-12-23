/* 惡劣海象 v10：尾跡平貼海面（Kuoyi 2026-12-23：「水波 wake 會跟著晃，水波應該要平貼海面」）。
 * 尾跡是船 SH 裡的平面（wake_curve.py），FA 用船的完整姿態畫 → 跟著船俯仰/滾轉。
 * 航艦 SH 的尾跡 stub 原本 call wake_trail(vb, slots)，改成 call sea_wake（sea_build.py 的 x86）：
 *   r = wake_trail(vb, slots); wake_level(vb, ZW); return r
 * wake_level 把每個頂點 v 換成 M^T·H·v（H = 只轉航向、M = 完整姿態，FA 0x4D5E58），FA 再乘 M 畫 = H·v → 水平。
 * SH 頂點 = (x, 前, 上)，FA 本地 = (x, 上, 前)。高度每次先放回 ZW（上一次寫過的不能再用）。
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
    short M[9], H[9];
    ((MatFn)0x4D5E58)(M, h, p, r);
    ((MatFn)0x4D5E58)(H, h, 0, 0);
    for (k = 0; k < nv; k++) {
        short *v = vb + 3 * k;
        int lx = v[0], ly = zw, lz = v[1];
        int wx = dot3(lx, ly, lz, H[0], H[3], H[6]);   /* 世界 = H·本地 */
        int wy = dot3(lx, ly, lz, H[1], H[4], H[7]);
        int wz = dot3(lx, ly, lz, H[2], H[5], H[8]);
        v[0] = (short)dot3(wx, wy, wz, M[0], M[1], M[2]);   /* 本地 = M^T·世界 */
        v[2] = (short)dot3(wx, wy, wz, M[3], M[4], M[5]);
        v[1] = (short)dot3(wx, wy, wz, M[6], M[7], M[8]);
    }
}

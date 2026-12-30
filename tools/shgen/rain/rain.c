/* Rain streaks around the camera, drawn by a sky SH (STARS.SH) that FA runs every frame.
 * Built by rain.py with gcc -m32 -O2 -ffreestanding (no relocations, no library calls) and placed in the SH F0.
 *
 * int rain(short *vb, St *st, int base): returns 0 = draw the normal stars, 1 = draw nothing, 2 = draw rain (vb filled).
 *  - rain weather = current weather layer flags [0x583940] & 0x50 == 0x10 (FOG1/CLOUD1 low layer with 0x10 added by
 *    rain.py; clear-night layers have 0x40 too).
 *  - sky pass (phase 0): insert this same shape into FA's depth-sorted object list at the camera position
 *    (0x4D057C, like FA's object pass), so it is drawn after the ground and the objects; draw nothing now.
 *  - object pass (phase 1): move the drops, write the triangles, draw.
 * Drops live in camera-relative world coordinates (units = ft*64 = SH shift 2), so they stay fixed in the world while
 * the camera flies and turns; a drop that leaves the view frustum (sides, near or far plane) re-enters on the
 * opposite side at the same screen position / depth.
 * FA globals: camera pos 0x518316/1A/1E (ft<<8, x east, y up, z north), view angles 0x573334/36/38 (hdg, pitch, roll,
 * 65536 = 360), view zoom 0x57333A (tan(half width) = Z/32768), game clock 0x552928 (1/256 s), sin table 0x515A48 (Q15). */
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))
#define G8(a) (*(volatile unsigned char *)(a))

#ifndef N
#define N 296
#endif
#ifndef CAMSHIFT
#define CAMSHIFT 0      /* model unit = 1/256 ft >> -CAMSHIFT: SH shift 0 -> unit = 1/256 ft (FA camera units) */
#endif
#define U (256 >> CAMSHIFT)   /* units per ft */
#ifndef Z0FT
#define Z0FT 12
#endif
#define Z0 (Z0FT * U)   /* near depth */
#define ZF (80 * U)     /* far depth (fog hides farther drops; i16 limit is 128 ft at shift 0) */
#ifndef FALL
#define FALL 30         /* ft/s */
#endif
#ifndef EXPO
#define EXPO 4          /* streak exposure, 1/256 s */
#endif
#ifndef LMAX
#define LMAX (30 * U)
#endif
#ifndef LMIN
#define LMIN (3 * U / 2)
#endif
#ifndef FOGCOL
#define FOGCOL 0x35     /* fog (white sky): mid grey streaks */
#endif
#ifndef CLOUDCOL
#define CLOUDCOL 0x80   /* under the overcast: light blue-white */
#endif
#ifndef HWK
#define HWK 700         /* head half width = depth / HWK (about 1.3 px at 640x480, zoom 0) */
#endif

typedef struct { int phase, init, px, py, pz, clk, rej, vx, vy, vz, seed, vmax, col; int p[N][3]; } St;
typedef void (__attribute__((stdcall)) *InsFn)(int, int, int, int, int, int, int, int, int, int);

static inline int fsin(unsigned h) {
    const short *T = (const short *)0x515A48;
    unsigned i = (h >> 8) & 255, f = h & 255;
    int a = T[i], b = T[i + 1];
    return a + (((b - a) * (int)f) >> 8);
}
static inline int fcos(unsigned h) { return fsin(h + 0x4000); }
static inline int iabs(int v) { return v < 0 ? -v : v; }
static unsigned rnd(St *s) { s->seed = s->seed * 1103515245 + 12345; return ((unsigned)s->seed >> 8) & 0xFFFF; }

static unsigned isqrt64(unsigned long long v) {
    unsigned long long r = 0, b = 1ULL << 62;
    while (b > v) b >>= 2;
    while (b) { if (v >= r + b) { v -= r + b; r = (r >> 1) + b; } else r >>= 1; b >>= 2; }
    return (unsigned)r;
}

/* camera basis, Q14: R[0] right, R[1] up, R[2] forward (world x east, y up, z north) */
static void basis(int R[3][3]) {
    unsigned h = G16(0x573334), p = G16(0x573336), r = G16(0x573338);
    int sh = fsin(h) >> 1, ch = fcos(h) >> 1, sp = fsin(p) >> 1, cp = fcos(p) >> 1;
    int sr = fsin(r) >> 1, cr = fcos(r) >> 1;
    int rt[3] = { ch, 0, -sh };                                      /* level right */
    int up[3] = { -(sh * sp) >> 14, cp, -(ch * sp) >> 14 };          /* pitched up */
    int k;
    R[2][0] = (sh * cp) >> 14; R[2][1] = sp; R[2][2] = (ch * cp) >> 14;
    for (k = 0; k < 3; k++) {                                        /* roll right-wing-down = +r */
        R[0][k] = (rt[k] * cr - up[k] * sr) >> 14;
        R[1][k] = (up[k] * cr + rt[k] * sr) >> 14;
    }
}
static inline int dot(const int *a, const int *b) { return (a[0] * b[0] + a[1] * b[1] + a[2] * b[2]) >> 14; }

static void spawn(St *s, int R[3][3], int *p, int ta, int tb, int z) {
    int q0, q1, k;
    if (!z) z = Z0 + (int)((rnd(s) * (unsigned)(ZF - Z0)) >> 16);
    q0 = ((((int)rnd(s) * 2 - 65536) >> 2) * ta >> 14) * z >> 14;   /* x = s*z, s in [-ta, ta] (ta Q14) */
    q1 = ((((int)rnd(s) * 2 - 65536) >> 2) * tb >> 14) * z >> 14;
    for (k = 0; k < 3; k++) p[k] = (R[0][k] * q0 + R[1][k] * q1 + R[2][k] * z) >> 14;
}

int rain(short *vb, St *s, int base) {
    int R[3][3], i, k;
    volatile short *hdr = (volatile short *)base;   /* CODE+4 radius, CODE+8/A/C box: FA picks the vertex scale from the box */
    if ((G8(0x583940) & 0x50) != 0x10) { hdr[2] = 200; hdr[4] = hdr[5] = hdr[6] = 200; return 0; }   /* stock stars */
    hdr[2] = 32000; hdr[4] = hdr[5] = hdr[6] = 30000;    /* rain: vertices up to 110 ft at 1/256 ft, no extra scale */
    {   /* only the main (full-screen) view gets rain: the small OTHER VIEW / target panels have their own camera,
         * which would scramble the drops and the camera speed (2026-12-30 RAIN_1: odd external views) */
        int hv = G32(0x518308) >> 16;
        if (hv > s->vmax) s->vmax = hv;
        if (hv * 4 < s->vmax * 3) return 1;
    }
    {   /* streak colour: fog layer (flag 0x80) has a white sky -> grey; under clouds -> light */
        int c = (G8(0x583940) & 0x80) ? FOGCOL : CLOUDCOL;
        if (c != s->col) {
            unsigned char *f = (unsigned char *)(vb + 9 * N);   /* faces after the vertices: 12 bytes each, colour at +3 */
            int i;
            for (i = 0; i < N; i++) f[i * 12 + 3] = (unsigned char)c;
            s->col = c;
        }
    }
#ifndef NOINSERT
    if (s->phase == 0) {
        s->phase = 1;
        ((InsFn)0x4D057C)(base, G32(0x518316), G32(0x51831A), G32(0x51831E), 0, 0, 0, 0, 0, 1);
        return 1;
    }
#endif
    s->phase = 0;
    int cx = G32(0x518316), cy = G32(0x51831A), cz = G32(0x51831E), clk = G32(0x552928);
    int zoom = G16(0x57333A);
    int ta = (zoom >> 1) * 9 / 8;            /* tan(half width) Q14 + 12% margin */
    int tb = ta * 3 / 4 + 400;
    basis(R);
    if (!s->init) {
        s->seed = clk ^ 0x5DEECE6;
        for (i = 0; i < N; i++) spawn(s, R, s->p[i], ta, tb, 0);
        s->px = cx; s->py = cy; s->pz = cz; s->clk = clk; s->init = 1; s->rej = 0;
    }
    int dx = cx - s->px, dy = cy - s->py, dz = cz - s->pz;           /* ft<<8 */
    if (iabs(dx) > (80 << 8) || iabs(dy) > (80 << 8) || iabs(dz) > (80 << 8)) {
        if (++s->rej > 20) s->init = 0;      /* camera jumped (view change): start again next frame */
        return 1;                            /* another view far away: no rain there */
    }
    if (clk != s->clk) {
        int dt = clk - s->clk;
        if (dt < 1 || dt > 32) dt = dt < 1 ? 1 : 32;
        else { s->vx = dx * 256 / dt; s->vy = dy * 256 / dt; s->vz = dz * 256 / dt; }   /* ft<<8 per s */
        int mx = dx >> CAMSHIFT, my = (dy >> CAMSHIFT) + FALL * U * dt / 256, mz = dz >> CAMSHIFT;
        for (i = 0; i < N; i++) {
            int *p = s->p[i];
            p[0] -= mx; p[1] -= my; p[2] -= mz;
            int q0 = dot(R[0], p), q1 = dot(R[1], p), q2 = dot(R[2], p), moved = 0;
            if (q2 < Z0 || q2 > ZF) {                                   /* through the near/far plane: other end */
                int z2 = q2 < Z0 ? q2 + (ZF - Z0) : q2 - (ZF - Z0);
                if (z2 < Z0 || z2 > ZF) { spawn(s, R, p, ta, tb, 0); continue; }
                q0 = q2 > 0 ? q0 * z2 / q2 : 0;
                q1 = q2 > 0 ? q1 * z2 / q2 : 0;
                if (q2 <= 0) { spawn(s, R, p, ta, tb, z2); continue; }
                q2 = z2; moved = 1;
            }
            int lx = (ta * q2) >> 14, ly = (tb * q2) >> 14;
            if (q0 > lx) { q0 -= 2 * lx; moved = 1; } else if (q0 < -lx) { q0 += 2 * lx; moved = 1; }
            if (q1 > ly) { q1 -= 2 * ly; moved = 1; } else if (q1 < -ly) { q1 += 2 * ly; moved = 1; }
            if (q0 > lx || q0 < -lx || q1 > ly || q1 < -ly) { spawn(s, R, p, ta, tb, q2); continue; }
            if (moved) for (k = 0; k < 3; k++) p[k] = (R[0][k] * q0 + R[1][k] * q1 + R[2][k] * q2) >> 14;
        }
        s->px = cx; s->py = cy; s->pz = cz; s->clk = clk; s->rej = 0;
    } else if (iabs(dx) + iabs(dy) + iabs(dz) > (1 << 8)) return 1;   /* second view this frame, elsewhere */
    /* streak = where the drop was EXPO/256 s ago, relative to the camera: head + (v_cam - v_fall) * T */
    int sx = (s->vx >> CAMSHIFT) * EXPO >> 8, sy = ((s->vy >> CAMSHIFT) + FALL * U) * EXPO >> 8, sz = (s->vz >> CAMSHIFT) * EXPO >> 8;
    {
        unsigned L = isqrt64((long long)sx * sx + (long long)sy * sy + (long long)sz * sz);
        if (L > LMAX) { sx = sx * LMAX / (int)L; sy = sy * LMAX / (int)L; sz = sz * LMAX / (int)L; }
        else if (L < LMIN) {
            if (L == 0) { sx = 0; sy = LMIN; sz = 0; }
            else { sx = sx * LMIN / (int)L; sy = sy * LMIN / (int)L; sz = sz * LMIN / (int)L; }
        }
    }
    for (i = 0; i < N; i++) {
        int *p = s->p[i];
        short *v = vb + i * 9;
        int cxp = p[1] * sz - p[2] * sy, cyp = p[2] * sx - p[0] * sz, czp = p[0] * sy - p[1] * sx;
        unsigned cl = isqrt64((long long)cxp * cxp + (long long)cyp * cyp + (long long)czp * czp);
        int d = dot(R[2], p);
        int hw = d / HWK; if (hw < 1) hw = 1;
        int wx, wy, wz;
        if (cl == 0) { wx = R[0][0] * hw >> 14; wy = R[0][1] * hw >> 14; wz = R[0][2] * hw >> 14; }
        else if (cl >> 14) { int c = cl >> 14; wx = (cxp / c) * hw >> 14; wy = (cyp / c) * hw >> 14; wz = (czp / c) * hw >> 14; }
        else { wx = cxp * 16384 / (int)cl * hw >> 14; wy = cyp * 16384 / (int)cl * hw >> 14; wz = czp * 16384 / (int)cl * hw >> 14; }
        /* SH vertex order = (x, forward, up); world/camera = (x east, y up, z north) */
        v[0] = p[0] - wx; v[2] = p[1] - wy; v[1] = p[2] - wz;
        v[3] = p[0] + wx; v[5] = p[1] + wy; v[4] = p[2] + wz;
        v[6] = p[0] + sx; v[8] = p[1] + sy; v[7] = p[2] + sz;
    }
#ifdef DEBUGTRI
    vb[0]=-10*U; vb[2]=0; vb[1]=50*U; vb[3]=10*U; vb[5]=0; vb[4]=50*U; vb[6]=0; vb[8]=10*U; vb[7]=50*U;
#endif
    return 2;
}

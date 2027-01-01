/* 潛艇潛航／浮航狀態（BALAO，2026-12-11）：由 sub_build.py 用 gcc -m32 -ffreestanding 編譯成沒有重定位的程式碼，嵌進 SH 的 F0。
 * 不改 FA.EXE（Kuoyi 2026-12-11）：狀態直接看這艘艇自己的 AI 狀態 obj+0xE3（0x20 = 攻擊 → 浮上，其他 → 潛航）。
 * 每艘艇記一個 slot：目前目標狀態 s、開始轉換的時間 t；轉換花 TT（1/256 秒），分三段：
 *   浮上：潛望鏡 → 指揮塔露出（艇身還在水下）→ 全部浮出；下潛：指揮塔 → 潛望鏡 → 只剩水面陰影。
 * 回傳入口編號：0 = 浮航（艇身＋指揮塔＋甲板砲）、1 = 指揮塔（awash）、2 = 潛望鏡、3 = 潛航（只有陰影）。
 * FA：obj = [0x553848 + word[0x580BEC]*4]；時鐘 0x552928（1/256 秒，暫停會停）。 */
typedef struct { int obj, t, s, seen; } Slot;
#define G32(a) (*(volatile int *)(a))
#define G16(a) (*(volatile unsigned short *)(a))

int sub_state(Slot *S) {
    unsigned idx = G16(0x580BEC);
    if (idx >= G16(0x553838)) return 3;
    int obj = G32(0x553848 + idx * 4);
    if (!obj) return 3;
    int want = *(volatile unsigned char *)(obj + 0xE3) == 0x20;
    int now = G32(0x552928);
    Slot *P = 0, *old = &S[0];
    int i;
    for (i = 0; i < NSLOT; i++) {
        if (S[i].obj == obj) { P = &S[i]; break; }
        if (S[i].obj == 0 || S[i].seen < old->seen) old = &S[i];
    }
    /* 新的一艘、新任務（時間倒退）或很久沒畫：直接當作已經在目前狀態 */
    if (!P || now < P->seen || now - P->seen > 30 * 256) {
        if (!P) P = old;
        P->obj = obj; P->s = want; P->t = now - 2 * TT;
    }
    P->seen = now;
    if (want != P->s) {
        int el = now - P->t;
        if (el > TT) el = TT;
        if (el < 0) el = 0;
        P->s = want; P->t = now - (TT - el);      /* 轉換到一半又反悔：從目前的深度往回 */
    }
    int el = now - P->t;
    int ph = el < 0 ? 0 : el >= TT ? 3 : el * 3 / TT;
    if (P->s) return ph == 0 ? 2 : ph == 1 ? 1 : 0;
    return ph == 0 ? 1 : ph == 1 ? 2 : 3;
}

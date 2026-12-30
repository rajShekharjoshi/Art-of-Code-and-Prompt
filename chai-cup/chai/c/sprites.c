// Affine word sprites: each word is drawn as a parallelogram on screen, given by its centre and the screen
// vectors of one atlas pixel along the text (ux, uy) and down the text (vx, vy). Words lying on the globe
// therefore foreshorten toward the edge like real lettering on a sphere. Light is added (additive).
#include <math.h>
#include <stddef.h>
#include <stdint.h>
#ifdef _OPENMP
#include <omp.h>
#endif

#define SF 14   // cx cy ux uy vx vy r g b ax ay aw ah pad

int draw(int W, int H, int n, const float *spr, const float *atlas, int AW, int AH, float *out) {
    const int NB = 64;
#pragma omp parallel for schedule(dynamic, 1)
    for (int b = 0; b < NB; b++) {
        int y0 = b * H / NB, y1 = (b + 1) * H / NB;
        for (int i = 0; i < n; i++) {
            const float *s = spr + (size_t)SF * i;
            float cx = s[0], cy = s[1], ux = s[2], uy = s[3], vx = s[4], vy = s[5];
            float aw = s[11], ah = s[12];
            float hx = fabsf(ux) * aw * 0.5f + fabsf(vx) * ah * 0.5f;
            float hy = fabsf(uy) * aw * 0.5f + fabsf(vy) * ah * 0.5f;
            if (cy + hy < y0 || cy - hy >= y1 || cx + hx < 0 || cx - hx >= W) continue;
            float det = ux * vy - vx * uy;
            if (fabsf(det) < 1e-6f) continue;
            float i00 = vy / det, i01 = -vx / det, i10 = -uy / det, i11 = ux / det;
            int ya = (int)floorf(cy - hy), yb = (int)ceilf(cy + hy);
            int xa = (int)floorf(cx - hx), xb = (int)ceilf(cx + hx);
            if (ya < y0) ya = y0; if (yb > y1 - 1) yb = y1 - 1;
            if (xa < 0) xa = 0; if (xb > W - 1) xb = W - 1;
            float r = s[6], g = s[7], bl = s[8], ax0 = s[9], ay0 = s[10];
            for (int y = ya; y <= yb; y++) {
                float dy = y + 0.5f - cy;
                for (int x = xa; x <= xb; x++) {
                    float dx = x + 0.5f - cx;
                    float u = i00 * dx + i01 * dy + aw * 0.5f - 0.5f;
                    float v = i10 * dx + i11 * dy + ah * 0.5f - 0.5f;
                    if (u < 0 || v < 0 || u >= aw - 1 || v >= ah - 1) continue;
                    int iu = (int)u, iv = (int)v;
                    float fu = u - iu, fv = v - iv;
                    const float *p = atlas + (size_t)(ay0 + iv) * AW + (int)ax0 + iu;
                    float al = (p[0] * (1 - fu) + p[1] * fu) * (1 - fv) + (p[AW] * (1 - fu) + p[AW + 1] * fu) * fv;
                    if (al < 0.003f) continue;
                    float *o = out + 3 * ((size_t)y * W + x);
                    o[0] += r * al; o[1] += g * al; o[2] += bl * al;
                }
            }
        }
    }
    return 0;
}

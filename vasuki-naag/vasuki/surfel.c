// Surfel renderer for Vasuki.
// 1) every particle is animated (formation flight, neck sway, hood flare, tongue) and lit,
// 2) a depth pass keeps the nearest surface per pixel,
// 3) an accumulation pass blends the Gaussian footprints of particles on that surface (smooth,
//    anti-aliased skin), 4) flying dust is added as light, 5) tone-map and composite over the
//    background. Rows are split into bands so threads never write the same pixel.
#include <math.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>
#ifdef _OPENMP
#include <omp.h>
#endif

typedef struct {
    int W, H, n, ng, stride, mirror;
    float cam[12];        // right(3) up(3) fwd(3) pos(3)
    float f, cx, cy, t;
    float L1[3], C1[3], L2[3], C2[3], A_top[3], A_bot[3];
    float sweep_x, sweep_w, sweep_amp;
    float hot_tau, dust_frac, dust_swirl, dust_gain, fly_gain;
    float rad_scale, exposure, depth_eps, gather;
} Params;

#define GS 16   // floats per group: pivot3 rot3 flare ext fwd3 up3 eye tlen

static inline float hsh(uint32_t i, uint32_t k) {
    uint32_t x = i * 747796405u + k * 2891336453u + 0x9e3779b9u;
    x ^= x >> 17; x *= 0xed5ad4bbu; x ^= x >> 11; x *= 0xac4c1b51u; x ^= x >> 15; x *= 0x31848babu; x ^= x >> 14;
    return (x & 0xffffff) / 16777216.0f;
}
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline void rot(const float *rv, float w, float *v) {
    float ax = rv[0] * w, ay = rv[1] * w, az = rv[2] * w;
    float th = sqrtf(ax * ax + ay * ay + az * az);
    if (th < 1e-7f) return;
    float kx = ax / th, ky = ay / th, kz = az / th, c = cosf(th), s = sinf(th);
    float d = kx * v[0] + ky * v[1] + kz * v[2];
    float cx = ky * v[2] - kz * v[1], cy = kz * v[0] - kx * v[2], cz = kx * v[1] - ky * v[0];
    v[0] = v[0] * c + cx * s + kx * d * (1 - c);
    v[1] = v[1] * c + cy * s + ky * d * (1 - c);
    v[2] = v[2] * c + cz * s + kz * d * (1 - c);
}

// Environment seen in metal: warm lamps above, a bright band at the horizon, dark floor below.
static inline void env(const float *R, float *o) {
    float y = R[1];
    float top = clampf(y, 0, 1), bot = clampf(-y, 0, 1);
    float band = expf(-y * y * 30.0f);
    float side = 0.5f + 0.5f * R[0];
    o[0] = 0.10f + 1.05f * top + 1.6f * band * (0.6f + 0.6f * side) + 0.04f * bot;
    o[1] = 0.07f + 0.80f * top + 1.15f * band * (0.6f + 0.6f * side) + 0.03f * bot;
    o[2] = 0.04f + 0.50f * top + 0.70f * band * (0.6f + 0.6f * side) + 0.02f * bot;
    // a lamp up-front-left: the glint that travels across the gold
    float lx = -0.45f, ly = 0.55f, lz = 0.70f;
    float d = R[0] * lx + R[1] * ly + R[2] * lz;
    float g = powf(clampf(d, 0, 1), 120.0f) * 9.0f;
    o[0] += g; o[1] += g * 0.92f; o[2] += g * 0.75f;
    o[0] += 0.22f; o[1] += 0.17f; o[2] += 0.10f;
}

// Per-particle outputs: sx sy sz r  r g b kind
int animate(const Params *p, const float *P1, const float *P0, const float *N, const float *alb,
            const float *mat, const float *rad, const float *tb, const float *fl, const int *grp,
            const float *wt, const float *tt, const float *ao, const float *sh, const float *G,
            float *out) {
    const float *cr = p->cam, *cu = p->cam + 3, *cf = p->cam + 6, *cp = p->cam + 9;
    int n = p->n;
#pragma omp parallel for schedule(static)
    for (int i = 0; i < n; i++) {
        float *o = out + 8 * (size_t)i;
        o[7] = 0;
        if (i % p->stride) continue;
        const float *g = G + GS * grp[i];
        float t = p->t;
        float fly0 = tb[i] - fl[i];
        int dust = 0, flying = 0;
        if (t < fly0) {
            if (hsh(i, 7) > p->dust_frac) continue;
            dust = 1;
        } else if (t < tb[i]) flying = 1;
        // ---- target (animated) position & normal
        float fl_ = g[6];
        float q[3], nn[3];
        for (int k = 0; k < 3; k++) {
            q[k] = P0[3 * i + k] + (P1[3 * i + k] - P0[3 * i + k]) * fl_;
            nn[k] = N[3 * i + k];
        }
        if (tt[i] >= 0) {               // tongue: slides out of the mouth with a flicker
            float ext = g[7];
            if (tt[i] > ext) continue;
            float back = (1 - ext) * g[15];
            float wig = sinf(t * 46.0f + tt[i] * 9.0f) * 4.0f * tt[i] * ext;
            for (int k = 0; k < 3; k++) q[k] += -g[8 + k] * back + g[11 + k] * wig;
        }
        if (wt[i] > 0) {
            float d[3] = {q[0] - g[0], q[1] - g[1], q[2] - g[2]};
            rot(g + 3, wt[i], d);
            rot(g + 3, wt[i], nn);
            q[0] = g[0] + d[0]; q[1] = g[1] + d[1]; q[2] = g[2] + d[2];
        }
        float emit = 0;
        if (dust || flying) {
            float a = 6.2831853f * hsh(i, 1) + p->dust_swirl * (0.55f + 0.9f * hsh(i, 4));
            float R = 650.0f + 900.0f * hsh(i, 2);
            float D[3] = {R * sinf(a), -150.0f + 2150.0f * hsh(i, 3), R * cosf(a) - 200.0f};
            if (dust) {
                q[0] = D[0]; q[1] = D[1] + 25.0f * sinf(t * 0.7f + 9 * hsh(i, 5)); q[2] = D[2];
                emit = p->dust_gain * (0.3f + 0.7f * hsh(i, 6));
            } else {
                float u = (t - fly0) / fl[i];
                float e = u * u * u * (u * (u * 6 - 15) + 10);
                float sp = (1 - e) * (1 - e) * 2.4f;
                float x = D[0] + (q[0] - D[0]) * e, y = D[1] + (q[1] - D[1]) * e, z = D[2] + (q[2] - D[2]) * e;
                float c = cosf(sp), s = sinf(sp);
                q[0] = x * c - z * s; q[2] = x * s + z * c; q[1] = y + sinf(u * 3.14159f) * 120.0f * (hsh(i, 8) - 0.3f);
                emit = p->fly_gain * (0.4f + 0.6f * sinf(u * 3.14159f));
            }
        }
        if (p->mirror) { q[1] = -q[1]; nn[1] = -nn[1]; }
        float v[3] = {q[0] - cp[0], q[1] - cp[1], q[2] - cp[2]};
        float zc = v[0] * cf[0] + v[1] * cf[1] + v[2] * cf[2];
        if (zc < 20.0f) continue;
        float xc = v[0] * cr[0] + v[1] * cr[1] + v[2] * cr[2];
        float yc = v[0] * cu[0] + v[1] * cu[1] + v[2] * cu[2];
        float sx = p->cx + p->f * xc / zc, sy = p->cy - p->f * yc / zc;
        float r = rad[i] * p->f / zc * p->rad_scale;
        if (sx < -10 || sy < -10 || sx > p->W + 10 || sy > p->H + 10) continue;
        o[0] = sx; o[1] = sy; o[2] = zc; o[3] = r;
        if (dust || flying) {
            float h = hsh(i, 9);
            o[4] = emit * (1.0f); o[5] = emit * (0.62f + 0.2f * h); o[6] = emit * (0.22f + 0.15f * h);
            o[7] = 2;
            continue;
        }
        // ---- shading
        float V[3] = {-v[0], -v[1], -v[2]};
        float vl = sqrtf(V[0] * V[0] + V[1] * V[1] + V[2] * V[2]);
        V[0] /= vl; V[1] /= vl; V[2] /= vl;
        float NV = nn[0] * V[0] + nn[1] * V[1] + nn[2] * V[2];
        if (NV < -0.08f) { o[7] = 0; continue; }      // back-facing: never blend through thin hoods
        if (NV < 0) NV = 0;
        const float *A = alb + 3 * i, *M = mat + 4 * i;
        float spec = M[0], shin = M[1], metal = M[2], em = M[3];
        float occl = ao[i], shad = sh[i];
        float d1 = nn[0] * p->L1[0] + nn[1] * p->L1[1] + nn[2] * p->L1[2];
        float d2 = nn[0] * p->L2[0] + nn[1] * p->L2[1] + nn[2] * p->L2[2];
        float wrap = metal > 0.5f ? 0.0f : 0.3f;
        float k1 = clampf((d1 + wrap) / (1 + wrap), 0, 1) * shad;
        float k2 = clampf((d2 + 0.15f) / 1.15f, 0, 1);
        float hy = 0.5f + 0.5f * nn[1];
        float amb[3];
        for (int k = 0; k < 3; k++) amb[k] = (p->A_bot[k] + (p->A_top[k] - p->A_bot[k]) * hy) * occl;
        // half vectors
        float H1[3] = {p->L1[0] + V[0], p->L1[1] + V[1], p->L1[2] + V[2]};
        float h1 = sqrtf(H1[0] * H1[0] + H1[1] * H1[1] + H1[2] * H1[2]) + 1e-6f;
        float nh1 = clampf((nn[0] * H1[0] + nn[1] * H1[1] + nn[2] * H1[2]) / h1, 0, 1);
        float H2[3] = {p->L2[0] + V[0], p->L2[1] + V[1], p->L2[2] + V[2]};
        float h2 = sqrtf(H2[0] * H2[0] + H2[1] * H2[1] + H2[2] * H2[2]) + 1e-6f;
        float nh2 = clampf((nn[0] * H2[0] + nn[1] * H2[1] + nn[2] * H2[2]) / h2, 0, 1);
        float norm = (shin + 8.0f) / 25.0f;
        float s1 = powf(nh1, shin) * norm * shad * (d1 > 0);
        float s2 = powf(nh2, shin) * norm * (d2 > 0);
        float fres = powf(1 - clampf(NV, 0, 1), 5.0f);
        float Rv[3];
        for (int k = 0; k < 3; k++) Rv[k] = 2 * NV * nn[k] - V[k];
        float E[3];
        env(Rv, E);
        // light sweep: a band of light that runs across the serpent
        float sw = 0;
        if (p->sweep_amp > 0) {
            float dx = (q[0] + 0.35f * q[1] - p->sweep_x) / p->sweep_w;
            sw = expf(-dx * dx) * p->sweep_amp;
        }
        float c[3];
        for (int k = 0; k < 3; k++) {
            float a = A[k];
            float dif = a * (k1 * p->C1[k] + k2 * p->C2[k] * 0.9f + amb[k]);
            float sp;
            if (metal > 0.5f) {
                float F = a + (1 - a) * fres;
                sp = F * (spec * (s1 * p->C1[k] + s2 * p->C2[k]) + E[k] * (0.35f + 0.65f * occl) * 0.55f +
                          sw * 2.2f) ;
                dif *= 0.40f;
            } else {
                float F = 0.04f + 0.96f * fres;
                sp = spec * (s1 * p->C1[k] + s2 * p->C2[k]) * (0.25f + F) + F * E[k] * 0.22f * occl + sw * 0.35f * F;
                // pearl sheen: soft cool/pink lustre at glancing angles
                float pearl = powf(1 - clampf(NV, 0, 1), 2.5f) * 0.30f * occl;
                dif += pearl * (k == 0 ? 0.95f : (k == 1 ? 0.90f : 1.05f)) * a * (0.6f + 0.6f * k2);
                dif += a * sw * 0.25f;
            }
            c[k] = dif + sp + em * g[14] * a * 3.2f;
        }
        if (t >= tb[i]) {
            float hot = expf(-(t - tb[i]) / p->hot_tau);
            c[0] = c[0] * (1 - 0.4f * hot) + 1.7f * hot;
            c[1] = c[1] * (1 - 0.4f * hot) + 1.05f * hot;
            c[2] = c[2] * (1 - 0.4f * hot) + 0.35f * hot;
        }
        o[4] = c[0]; o[5] = c[1]; o[6] = c[2]; o[7] = 1;
    }
    return 0;
}

// depth, accumulation, emission, resolve
int splat(const Params *p, const float *pt, float *zbuf, float *acc, float *E, const uint8_t *bg,
          uint8_t *outrgb, float *cov) {
    int W = p->W, H = p->H, n = p->n;
    const int NB = 48;
    float eps = p->depth_eps;
#pragma omp parallel for schedule(dynamic, 1)
    for (int b = 0; b < NB; b++) {
        int y0 = b * H / NB, y1 = (b + 1) * H / NB;
        for (int y = y0; y < y1; y++) {
            for (int x = 0; x < W; x++) {
                size_t j = (size_t)y * W + x;
                zbuf[j] = 1e30f; acc[4 * j] = acc[4 * j + 1] = acc[4 * j + 2] = acc[4 * j + 3] = 0;
                E[3 * j] = E[3 * j + 1] = E[3 * j + 2] = 0;
            }
        }
        // depth
        for (int i = 0; i < n; i++) {
            const float *o = pt + 8 * (size_t)i;
            if (o[7] != 1) continue;
            float sx = o[0], sy = o[1], r = o[3] > 0.72f ? o[3] : 0.72f;
            if (sy + r < y0 || sy - r >= y1) continue;
            int ya = (int)ceilf(sy - r), yb = (int)floorf(sy + r);
            if (ya < y0) ya = y0; if (yb >= y1) yb = y1 - 1;
            int xa = (int)ceilf(sx - r), xb = (int)floorf(sx + r);
            if (xa < 0) xa = 0; if (xb >= W) xb = W - 1;
            float r2 = r * r;
            for (int y = ya; y <= yb; y++)
                for (int x = xa; x <= xb; x++) {
                    float dx = x - sx, dy = y - sy;
                    if (dx * dx + dy * dy > r2) continue;
                    size_t j = (size_t)y * W + x;
                    if (o[2] < zbuf[j]) zbuf[j] = o[2];
                }
        }
        // accumulate
        for (int i = 0; i < n; i++) {
            const float *o = pt + 8 * (size_t)i;
            if (o[7] != 1) continue;
            float sx = o[0], sy = o[1];
            float sg = o[3] * p->gather; if (sg < 0.62f) sg = 0.62f;
            float R = sg * 2.0f;
            if (sy + R < y0 || sy - R >= y1) continue;
            int ya = (int)ceilf(sy - R), yb = (int)floorf(sy + R);
            if (ya < y0) ya = y0; if (yb >= y1) yb = y1 - 1;
            int xa = (int)ceilf(sx - R), xb = (int)floorf(sx + R);
            if (xa < 0) xa = 0; if (xb >= W) xb = W - 1;
            float inv = 1.0f / (2 * sg * sg);
            for (int y = ya; y <= yb; y++)
                for (int x = xa; x <= xb; x++) {
                    size_t j = (size_t)y * W + x;
                    if (o[2] > zbuf[j] * (1 + eps)) continue;
                    float dx = x - sx, dy = y - sy;
                    float w = expf(-(dx * dx + dy * dy) * inv);
                    if (w < 0.01f) continue;
                    acc[4 * j] += o[4] * w; acc[4 * j + 1] += o[5] * w; acc[4 * j + 2] += o[6] * w; acc[4 * j + 3] += w;
                }
        }
        // light: flying and drifting particles, hidden behind the formed body
        for (int i = 0; i < n; i++) {
            const float *o = pt + 8 * (size_t)i;
            if (o[7] != 2) continue;
            float sx = o[0], sy = o[1];
            float sg = 0.55f + o[3] * 0.35f;
            float R = sg * 2.2f;
            if (sy + R < y0 || sy - R >= y1) continue;
            int ya = (int)ceilf(sy - R), yb = (int)floorf(sy + R);
            if (ya < y0) ya = y0; if (yb >= y1) yb = y1 - 1;
            int xa = (int)ceilf(sx - R), xb = (int)floorf(sx + R);
            if (xa < 0) xa = 0; if (xb >= W) xb = W - 1;
            float inv = 1.0f / (2 * sg * sg);
            for (int y = ya; y <= yb; y++)
                for (int x = xa; x <= xb; x++) {
                    size_t j = (size_t)y * W + x;
                    if (o[2] > zbuf[j] * (1 + eps)) continue;
                    float dx = x - sx, dy = y - sy;
                    float w = expf(-(dx * dx + dy * dy) * inv);
                    E[3 * j] += o[4] * w; E[3 * j + 1] += o[5] * w; E[3 * j + 2] += o[6] * w;
                }
        }
        // resolve: filmic tone map, composite over the background
        for (int y = y0; y < y1; y++)
            for (int x = 0; x < W; x++) {
                size_t j = (size_t)y * W + x;
                float w = acc[4 * j + 3];
                float cv = clampf(w * 1.15f, 0, 1);
                cov[j] = cv;
                for (int k = 0; k < 3; k++) {
                    float c = w > 1e-6f ? acc[4 * j + k] / w : 0;
                    c *= p->exposure;
                    // ACES fit
                    float m = (c * (2.51f * c + 0.03f)) / (c * (2.43f * c + 0.59f) + 0.14f);
                    m = clampf(m, 0, 1);
                    m = powf(m, 1.0f / 2.2f);
                    float bgv = bg ? bg[3 * j + k] / 255.0f : 0;
                    float v = m * cv + bgv * (1 - cv);
                    outrgb[3 * j + k] = (uint8_t)(clampf(v, 0, 1) * 255.0f + 0.5f);
                }
            }
    }
    return 0;
}

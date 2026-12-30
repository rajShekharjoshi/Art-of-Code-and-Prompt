// Scene 4: a flight down a portal between realities. A per-pixel shader: the screen is mapped onto the
// inside of an infinite tube (depth = k / radius), whose walls are domain-warped plasma with filaments,
// energy rings and speed streaks; some wall panels are windows showing other worlds (textures).
#include "noise.h"
#include <stdlib.h>

typedef struct {
    int W, H;
    float t, travel, roll, cx, cy;
    float exit_glow;       // white light swallowing the screen at the end
    float intro;           // 0..1 fade-in of the walls (when seen through the clock)
    int tw, th, ntex;
} TP;

static inline v3 texel(const float *T, int tw, int th, int k, float u, float v) {
    u = clampf(u, 0, 0.999f) * (tw - 1); v = clampf(v, 0, 0.999f) * (th - 1);
    int i = (int)u, j = (int)v; float fu = u - i, fv = v - j;
    const float *b = T + (size_t)k * tw * th * 3;
    const float *a0 = b + 3 * ((size_t)j * tw + i), *a1 = a0 + 3, *c0 = a0 + 3 * tw, *c1 = c0 + 3;
    v3 r;
    r.x = (a0[0] * (1 - fu) + a1[0] * fu) * (1 - fv) + (c0[0] * (1 - fu) + c1[0] * fu) * fv;
    r.y = (a0[1] * (1 - fu) + a1[1] * fu) * (1 - fv) + (c0[1] * (1 - fu) + c1[1] * fu) * fv;
    r.z = (a0[2] * (1 - fu) + a1[2] * fu) * (1 - fv) + (c0[2] * (1 - fu) + c1[2] * fu) * fv;
    return r;
}

int render(const TP *P, const float *T, float *out) {
    int Wd = P->W, Hd = P->H;
    float sc = Hd * 0.5f;
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < Hd; y++) {
        for (int x = 0; x < Wd; x++) {
            float ux = (x + 0.5f - P->cx) / sc, uy = (y + 0.5f - P->cy) / sc;
            float r = sqrtf(ux * ux + uy * uy) + 1e-4f;
            float ang = atan2f(uy, ux) + P->roll;
            float z = 0.42f / r;                       // depth along the tube
            float w = z + P->travel;                   // wall coordinate
            float ca = cosf(ang), sa = sinf(ang);
            // plasma: domain-warped noise on the cylinder
            v3 q = V(ca * 1.6f, sa * 1.6f, w * 0.55f);
            v3 wv = V(fbm(add(q, V(0, 0, P->t * 0.3f)), 4), fbm(add(q, V(5.2f, 1.3f, -P->t * 0.25f)), 4), 0);
            v3 q2 = add(q, V(wv.x * 1.8f, wv.y * 1.8f, wv.x * 0.9f));
            float n = fbm(q2, 5);
            float rid = ridged(add(mul(q2, 1.7f), V(2, 7, 1)), 4);
            float fil = powf(sat(rid), 14.f);
            v3 deep = V(0.006f, 0.003f, 0.018f), vio = V(0.10f, 0.025f, 0.26f), mag = V(0.42f, 0.06f, 0.22f), fire = V(2.2f, 0.75f, 0.12f);
            float s = sat(n * 1.3f + 0.5f);
            v3 col = mix3(deep, vio, sstep(0.40f, 0.70f, s));
            col = mix3(col, mag, sstep(0.70f, 0.90f, s) * 0.8f);
            col = add(col, mul(fire, fil * 1.6f));
            col = add(col, mul(V(0.5f, 0.9f, 2.0f), powf(sat(rid), 30.f) * 3.0f));
            // energy rings passing by
            float ring = w * 0.42f;
            float rf = ring - floorf(ring);
            float rr = expf(-powf((rf - 0.5f) / 0.012f, 2)) * (0.6f + 0.4f * gnoise(ang * 3.f, ring, 0.f));
            col = add(col, mul(V(0.9f, 0.6f, 1.6f), rr * 0.7f));
            // speed streaks
            float sa_ = ang / 6.2831853f * 90.f;
            float si = floorf(sa_);
            float sh = hf(hu((uint32_t)(int)si * 2654435761u + 7u));
            float sl = w * 0.9f + sh * 50.f;
            float on = sstep(0.90f, 0.99f, sinf(sl) * 0.5f + 0.5f) * (sh > 0.75f) * sstep(0.08f, 0.25f, r);
            float lat = 1 - fabsf((sa_ - si) - 0.5f) * 2;
            col = add(col, mul(V(0.9f, 0.9f, 1.4f), on * powf(sat(lat), 30.f) * 1.4f));
            // windows into other worlds
            int nsec = 7;
            float a01 = (ang / 6.2831853f) - floorf(ang / 6.2831853f);
            float cs = a01 * nsec, cz = w / 2.4f;
            int ci = (int)floorf(cs), cj = (int)floorf(cz);
            uint32_t h = h3i(ci, cj, 77);
            float wfade = sstep(0.05f, 0.12f, r) * sstep(0.40f, 0.26f, r);
            if (hf(h) < 0.42f && P->ntex > 0 && wfade > 0) {
                float fx = cs - ci - 0.5f, fz = cz - cj - 0.5f;
                float hx = 0.36f, hz = 0.30f;
                float edge = fmaxf(fabsf(fx) / hx, fabsf(fz) / hz);
                int k = (int)(hf(hu(h + 3)) * P->ntex) % P->ntex;
                if (edge < 1.0f) {
                    v3 img = texel(T, P->tw, P->th, k, fx / (2 * hx) + 0.5f, fz / (2 * hz) + 0.5f);
                    float shimmer = 0.85f + 0.15f * gnoise(fx * 20.f, fz * 20.f, P->t * 2.f);
                    col = mix3(col, mul(img, 1.3f * shimmer), sstep(1.0f, 0.93f, edge) * wfade);
                }
                float frame = expf(-powf((edge - 1.02f) / 0.03f, 2));
                float dark = sstep(1.12f, 1.0f, edge) * sstep(0.97f, 1.0f, edge);
                col = mul(col, 1 - 0.8f * dark * wfade);
                col = add(col, mul(V(0.5f, 0.8f, 1.6f), frame * 0.9f * wfade));
            }
            // depth: far = the blinding core, near walls fall into shadow at the edges
            float core = expf(-r * 16.f);
            col = mul(col, (0.45f + 0.9f * sstep(0.0f, 0.3f, r)) * (1.0f - 0.55f * sstep(0.5f, 1.3f, r)));
            col = mix3(col, V(2.2f, 2.0f, 2.8f), sat(core * 1.4f));
            col = mul(col, P->intro);
            // exit: the white light grows from the centre
            if (P->exit_glow > 0) {
                float eg = P->exit_glow;
                float rad = eg * eg * 2.2f;
                col = add(col, mul(V(3.f, 2.9f, 3.2f), sstep(rad + 0.15f, rad - 0.15f, r) * eg + eg * eg * 0.6f));
            }
            size_t j = (size_t)y * Wd + x;
            out[3 * j] = col.x; out[3 * j + 1] = col.y; out[3 * j + 2] = col.z;
        }
    }
    return 0;
}

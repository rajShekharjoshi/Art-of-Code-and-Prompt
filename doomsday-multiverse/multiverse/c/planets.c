// Scene 2: two Earths from neighbouring realities, ray-traced per pixel.
// Analytic sphere hits; continents from fBm, relief by bump mapping; ocean glint; clouds; night lights;
// atmosphere scattering on the limb; cellular-noise lava cracks spreading from the point of contact;
// a procedural starfield and nebula behind. Writes linear HDR colour and hit depth.
#include "noise.h"
#include <stdlib.h>

typedef struct {
    int W, H;
    float cam[12];          // right up fwd pos
    float f, t;
    float sun[3];
    float pc[6];            // centres
    float pr[2];            // radii
    float rot[18];          // world->local rows, per planet
    float cdir[6];          // crack centre (local unit vector)
    float cang[2];          // crack radius (radians)
    float cglow[2];         // crack brightness
    float heat[2];          // molten core around the contact
    float cloud_t;
} PP;

static inline v3 rowmul(const float *R, v3 p) { return V(R[0] * p.x + R[1] * p.y + R[2] * p.z, R[3] * p.x + R[4] * p.y + R[5] * p.z, R[6] * p.x + R[7] * p.y + R[8] * p.z); }

static float height(v3 q) {
    return fbm(mul(q, 1.55f), 8) + 0.26f * fbm(add(mul(q, 5.2f), V(3.1f, 1.7f, 9.2f)), 5) - 0.02f;
}
static float height_lo(v3 q) {
    return fbm(mul(q, 1.55f), 5) + 0.22f * fbm(add(mul(q, 5.2f), V(3.1f, 1.7f, 9.2f)), 3) - 0.02f;
}

static v3 stars(v3 d) {
    v3 c = V(0, 0, 0);
    float scales[3] = {90.f, 220.f, 480.f};
    float bright[3] = {2.2f, 1.0f, 0.55f};
    for (int s = 0; s < 3; s++) {
        v3 p = mul(d, scales[s]);
        int X = (int)floorf(p.x), Y = (int)floorf(p.y), Z = (int)floorf(p.z);
        uint32_t h = h3i(X, Y, Z + s * 1000);
        if (hf(h) < 0.10f) {
            v3 sp = V(X + hf(hu(h + 1)), Y + hf(hu(h + 2)), Z + hf(hu(h + 3)));
            v3 dd = sub(p, sp);
            float r2 = dot(dd, dd) - dot(dd, d) * dot(dd, d);
            float b = expf(-r2 * 140.0f) * bright[s] * powf(hf(hu(h + 4)), 3.0f) * 1.6f;
            float tint = hf(hu(h + 5));
            c = add(c, mul(V(0.8f + 0.2f * tint, 0.85f, 1.0f - 0.25f * tint), b));
        }
    }
    // nebula + dust
    float n1 = fbm(mul(d, 2.2f), 5), n2 = fbm(add(mul(d, 4.5f), V(5, 1, 2)), 4);
    float neb = sstep(0.0f, 0.6f, n1 + 0.25f);
    v3 nc = mix3(V(0.05f, 0.02f, 0.10f), V(0.16f, 0.03f, 0.05f), sat(n2 + 0.5f));
    c = add(c, mul(nc, neb * 0.16f));
    float band = expf(-powf((d.y * 0.8f + d.x * 0.5f + 0.15f) / 0.35f, 2));
    c = add(c, mul(V(0.030f, 0.024f, 0.040f), band * sat(0.6f + n2)));
    return c;
}

static v3 shade(const PP *P, int i, v3 hit, v3 n, v3 d, v3 L) {
    v3 q = rowmul(P->rot + 9 * i, n);
    int twin = (i == 1);
    v3 qq = twin ? V(-q.x, q.y, q.z) : q;          // the other reality: same land, mirrored
    float h = height(qq);
    float sea = 0.03f;
    int land = h > sea;
    // bump: slope of the land
    v3 nb = n;
    if (land) {
        v3 t1 = norm(cross(n, V(0, 1, 0.001f))), t2 = cross(n, t1);
        float e = 0.004f;
        v3 a = rowmul(P->rot + 9 * i, norm(add(n, mul(t1, e))));
        v3 b = rowmul(P->rot + 9 * i, norm(add(n, mul(t2, e))));
        if (twin) { a.x = -a.x; b.x = -b.x; }
        float h0 = height_lo(qq);
        float ga = (height_lo(a) - h0) / e, gb = (height_lo(b) - h0) / e;
        float k = 0.045f;
        nb = norm(sub(n, add(mul(t1, ga * k), mul(t2, gb * k))));
    }
    float lat = fabsf(q.y);
    float moist = fbm(add(mul(qq, 3.1f), V(7, 2, 5)), 4);
    v3 col;
    float spec = 0;
    if (!land) {
        float depth = sat((sea - h) / 0.10f);
        col = twin ? mix3(V(0.10f, 0.018f, 0.010f), V(0.030f, 0.004f, 0.004f), depth)
                   : mix3(V(0.018f, 0.085f, 0.13f), V(0.004f, 0.018f, 0.055f), depth);
        spec = 1.0f;
    } else {
        float el = h - sea;
        if (!twin) {
            v3 desert = V(0.50f, 0.38f, 0.24f), grass = V(0.16f, 0.22f, 0.08f), forest = V(0.05f, 0.11f, 0.035f);
            v3 rock = V(0.30f, 0.27f, 0.23f), snow = V(0.86f, 0.89f, 0.93f), tundra = V(0.30f, 0.30f, 0.22f);
            col = mix3(desert, grass, sat(moist * 2.5f + 0.6f));
            col = mix3(col, forest, sat(moist * 3.0f - 0.1f));
            col = mix3(col, tundra, sstep(0.55f, 0.75f, lat));
            col = mix3(col, rock, sstep(0.12f, 0.28f, el));
            col = mix3(col, snow, fmaxf(sstep(0.88f, 0.94f, lat + el * 0.3f), sstep(0.34f, 0.44f, el)));
            col = mix3(col, V(0.42f, 0.36f, 0.22f), sstep(0.03f, 0.0f, el) * 0.6f);   // beaches
        } else {
            v3 ash = V(0.11f, 0.095f, 0.09f), burnt = V(0.20f, 0.08f, 0.035f), obs = V(0.04f, 0.035f, 0.04f);
            col = mix3(ash, burnt, sat(moist * 2.5f + 0.4f));
            col = mix3(col, obs, sstep(0.10f, 0.25f, el));
            col = mix3(col, V(0.40f, 0.37f, 0.35f), sstep(0.80f, 0.9f, lat));
        }
    }
    v3 sunc = V(2.3f, 2.2f, 2.05f);
    float ndl = dot(nb, L);
    float dif = sat(ndl * 1.0f + 0.03f) * sstep(-0.06f, 0.18f, ndl) + 0.004f;
    v3 c = vmul(col, mul(sunc, dif));
    // ocean glint
    if (spec > 0) {
        v3 Hh = norm(sub(L, d));
        float nh = sat(dot(n, Hh));
        float fr = 0.02f + 0.98f * powf(1 - sat(dot(n, mul(d, -1))), 5);
        float g = powf(nh, 180.f) * 6.f + powf(nh, 22.f) * 0.10f;
        c = add(c, mul(twin ? V(1.0f, 0.5f, 0.3f) : V(1.0f, 0.93f, 0.8f), g * (0.25f + fr) * sat(ndl * 4)));
    }
    // night side: city lights / magma veins
    float night = sstep(0.08f, -0.12f, ndl);
    if (!twin && land) {
        float fine = gnoise(q.x * 140.f, q.y * 140.f, q.z * 140.f);
        float cities = sstep(0.25f, 0.55f, fine) * sstep(0.05f, 0.35f, fbm(mul(q, 9.f), 3)) * sstep(0.0f, 0.06f, h - sea);
        c = add(c, mul(V(1.0f, 0.62f, 0.28f), cities * night * 0.55f));
    }
    if (twin) {
        float r = ridged(add(mul(qq, 6.f), V(1, 1, 1)), 4);
        float vein = sstep(0.86f, 0.97f, r) * (land ? 1.f : 0.3f);
        c = add(c, mul(V(1.0f, 0.22f, 0.04f), vein * (0.25f + 0.9f * night)));
    }
    // clouds
    v3 cq = add(mul(qq, 2.4f), V(P->cloud_t * (twin ? -1.f : 1.f), 0, 0));
    float cn = fbm(cq, 6) + 0.35f * fbm(mul(cq, 3.3f), 3);
    float cl = sstep(0.10f, 0.48f, cn) * (twin ? 0.80f : 0.85f);
    float cd = sat(ndl * 0.9f + 0.12f);
    v3 ccol = twin ? V(0.17f, 0.12f, 0.10f) : V(0.80f, 0.82f, 0.86f);
    c = mix3(c, vmul(ccol, mul(sunc, cd)), cl);
    // atmosphere on the limb, lit by the sun
    float mu = sat(dot(n, mul(d, -1)));
    float fres = powf(1 - mu, 2.6f);
    v3 atm = twin ? V(0.55f, 0.12f, 0.04f) : V(0.30f, 0.55f, 1.0f);
    float sunside = sat(ndl + 0.2f);
    c = add(mul(c, 1 - 0.30f * fres), mul(atm, fres * sunside * 0.75f));
    // cracks of glowing lava from the contact point
    if (P->cang[i] > 0.001f) {
        v3 cdv = V(P->cdir[3 * i], P->cdir[3 * i + 1], P->cdir[3 * i + 2]);
        float th = acosf(clampf(dot(q, cdv), -1, 1));
        float R = P->cang[i];
        if (th < R + 0.05f) {
            float F1, F2, G1, G2;
            cell3(mul(q, 6.5f), &F1, &F2, 0);
            cell3(add(mul(q, 19.f), V(3, 1, 7)), &G1, &G2, 0);
            float jag = 0.06f * fbm(mul(q, 9.f), 3);
            float inside = sstep(R + jag, R * 0.75f + jag, th);
            float l1 = 1 - sstep(0.0f, 0.055f, F2 - F1);
            float l2 = (1 - sstep(0.0f, 0.04f, G2 - G1)) * 0.55f;
            float lines = fmaxf(l1, l2) * inside;
            v3 lava = V(4.0f, 1.25f, 0.22f);
            c = mul(c, 1 - 0.55f * inside);                 // charred crust
            c = add(c, mul(lava, lines * P->cglow[i]));
            float core = sstep(R * 0.45f, 0.0f, th) * P->heat[i];
            c = mix3(c, mul(V(3.2f, 1.1f, 0.25f), 1.0f + 0.6f * fbm(mul(q, 12.f), 3)), sat(core));
        }
    }
    return c;
}

int render(const PP *P, float *out, float *depth) {
    const float *cr = P->cam, *cu = P->cam + 3, *cf = P->cam + 6;
    v3 cp = V(P->cam[9], P->cam[10], P->cam[11]);
    v3 L = norm(V(P->sun[0], P->sun[1], P->sun[2]));
    int Wd = P->W, Hd = P->H;
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < Hd; y++) {
        for (int x = 0; x < Wd; x++) {
            float sx = (x + 0.5f - Wd * 0.5f) / P->f, sy = -(y + 0.5f - Hd * 0.5f) / P->f;
            v3 d = norm(V(cf[0] + sx * cr[0] + sy * cu[0], cf[1] + sx * cr[1] + sy * cu[1], cf[2] + sx * cr[2] + sy * cu[2]));
            float best = 1e30f; int bi = -1;
            for (int i = 0; i < 2; i++) {
                v3 c = V(P->pc[3 * i], P->pc[3 * i + 1], P->pc[3 * i + 2]);
                v3 oc = sub(cp, c);
                float b = dot(oc, d), cc = dot(oc, oc) - P->pr[i] * P->pr[i];
                float disc = b * b - cc;
                if (disc > 0) {
                    float tt = -b - sqrtf(disc);
                    if (tt > 0 && tt < best) { best = tt; bi = i; }
                }
            }
            v3 col;
            if (bi >= 0) {
                v3 c = V(P->pc[3 * bi], P->pc[3 * bi + 1], P->pc[3 * bi + 2]);
                v3 hit = add(cp, mul(d, best));
                v3 n = mul(sub(hit, c), 1.0f / P->pr[bi]);
                col = shade(P, bi, hit, n, d, L);
            } else {
                col = stars(d);
            }
            // atmospheric halo for rays that graze a planet without hitting it (or pass in front)
            for (int i = 0; i < 2; i++) {
                v3 c = V(P->pc[3 * i], P->pc[3 * i + 1], P->pc[3 * i + 2]);
                v3 oc = sub(c, cp);
                float tc = dot(oc, d);
                if (tc < 0) continue;
                if (bi >= 0 && tc > best && bi != i) continue;
                v3 cl = sub(add(cp, mul(d, tc)), c);
                float b = len(cl);
                float R = P->pr[i];
                if (b > R && b < R * 1.18f) {
                    float x = (b - R) / (R * 0.045f);
                    float g = expf(-x) * 0.8f + expf(-x * 0.3f) * 0.06f;
                    float sunside = sat(dot(mul(cl, 1.0f / b), L) + 0.15f);
                    v3 atm = i == 1 ? V(0.55f, 0.13f, 0.04f) : V(0.32f, 0.58f, 1.0f);
                    col = add(col, mul(atm, g * sunside * 0.9f));
                }
            }
            size_t j = (size_t)y * Wd + x;
            out[3 * j] = col.x; out[3 * j + 1] = col.y; out[3 * j + 2] = col.z;
            depth[j] = best;
        }
    }
    return 0;
}

// Scene 5: a city at night, ray-cast through a 2D grid of building lots (DDA voxel traversal).
// Towers with three facade styles and per-window lights, wet asphalt with lane markings that reflects
// the city (one traced bounce), street-lamp pools, fog; two skies: a cloudy night and a crimson sky with
// the twin Earth hanging in it. Writes geometry colour, a geometry mask, depth, and both skies.
#include "noise.h"
#include <stdlib.h>

typedef struct {
    int W, H;
    float cam[12];
    float f, t;
    float alien;          // how much of the sky has broken open (lights the city red)
    float blackout_r;     // windows closer than this (distance from camera) are dark
    float flicker;        // city-wide power flicker 0..1
    float lightning;      // flash in the crimson sky
    float planet[4];      // direction xyz + angular radius of the twin Earth
} CTP;

static const CTP *G;

static inline float cellh(int i, int j) {
    float cx = i + 0.5f;
    if (fabsf(cx) < 1.7f) return 0;                         // the avenue
    if (((j % 6) + 6) % 6 == 0) return 0;                   // cross streets
    if (fabsf(cx) > 26.f) return 0;
    uint32_t h = h3i(i, j, 11);
    float r = hf(h);
    float far = sstep(-6.f, -40.f, (float)j);
    float near = fabsf(cx) < 4.f ? 1.f : 0.f;
    float base = near ? 1.6f + 6.0f * r * r : 2.5f + 10.f * powf(r, 1.4f);
    base += far * 7.f * hf(hu(h + 9));
    if (hf(hu(h + 5)) < 0.08f && !near) return 0;          // a plaza
    return base;
}

static v3 sky_night(v3 d) {
    float up = sat(d.y);
    v3 c = mix3(V(0.13f, 0.075f, 0.05f), V(0.008f, 0.012f, 0.03f), powf(up, 0.45f));
    if (d.y > 0.02f) {
        float k = 1.0f / (d.y + 0.08f);
        v3 q = V(d.x * k * 0.8f + G->t * 0.03f, d.z * k * 0.8f, G->t * 0.02f);
        float cl = fbm(q, 6);
        float m = sstep(-0.05f, 0.35f, cl);
        v3 cc = mix3(V(0.05f, 0.045f, 0.05f), V(0.20f, 0.11f, 0.07f), sat(1 - up * 1.6f));
        c = mix3(c, cc, m * 0.85f);
        // moon behind the clouds
        v3 md = norm(V(-0.45f, 0.62f, -0.64f));
        float mm = sat(dot(d, md));
        c = add(c, mul(V(0.55f, 0.6f, 0.7f), powf(mm, 900.f) * 3.f * (1 - m * 0.8f) + powf(mm, 40.f) * 0.10f));
        // stars in the gaps
        v3 sp = mul(d, 300.f);
        uint32_t h = h3i((int)floorf(sp.x), (int)floorf(sp.y), (int)floorf(sp.z));
        if (hf(h) < 0.008f) c = add(c, mul(V(0.7f, 0.75f, 0.9f), (1 - m) * powf(hf(hu(h + 1)), 2.f) * 0.5f * up));
    }
    return c;
}

static v3 sky_alien(v3 d) {
    float up = sat(d.y);
    v3 c = mix3(V(0.55f, 0.08f, 0.02f), V(0.05f, 0.004f, 0.012f), powf(up, 0.5f));
    if (d.y > 0.0f) {
        float k = 1.0f / (d.y + 0.1f);
        v3 q = V(d.x * k * 0.6f, d.z * k * 0.6f, G->t * 0.12f);
        v3 w = V(fbm(q, 4), fbm(add(q, V(4, 2, 1)), 4), 0);
        float cl = fbm(add(q, V(w.x * 2.f, w.y * 2.f, 0)), 6);
        float m = sstep(-0.15f, 0.45f, cl);
        v3 cc = mix3(V(0.10f, 0.012f, 0.008f), V(1.2f, 0.30f, 0.06f), sat(cl * 1.4f + 0.2f) * sat(1.2f - up));
        c = mix3(c, cc, m * 0.9f);
        // lightning inside the clouds
        c = add(c, mul(V(1.4f, 0.7f, 0.9f), G->lightning * m * sstep(0.3f, 0.0f, fabsf(d.x - 0.2f))));
    }
    // the twin Earth hanging over the city
    v3 pd = norm(V(G->planet[0], G->planet[1], G->planet[2]));
    float ar = G->planet[3];
    float cosang = dot(d, pd);
    float ang = acosf(clampf(cosang, -1, 1));
    if (ang < ar * 1.25f) {
        v3 ax = norm(cross(pd, V(0, 1, 0))), ay = cross(ax, pd);
        float px = dot(d, ax) / sinf(ar), py = dot(d, ay) / sinf(ar);
        float r2 = px * px + py * py;
        if (r2 < 1) {
            float pz = sqrtf(1 - r2);
            v3 n = norm(add(add(mul(ax, px), mul(ay, py)), mul(pd, -pz)));
            v3 nl = V(px, py, pz);
            float lt = sat(dot(nl, norm(V(0.6f, 0.3f, 0.75f))) * 1.1f + 0.05f);
            float h = fbm(mul(nl, 2.0f), 6);
            v3 land = h > 0.03f ? V(0.11f, 0.09f, 0.085f) : V(0.08f, 0.012f, 0.008f);
            float vein = sstep(0.86f, 0.97f, ridged(mul(nl, 6.f), 4));
            float cl = sstep(0.1f, 0.5f, fbm(add(mul(nl, 2.6f), V(G->t * 0.02f, 0, 0)), 5));
            v3 pc = mul(land, lt * 2.4f);
            pc = mix3(pc, mul(V(0.2f, 0.14f, 0.12f), lt * 2.f), cl * 0.7f);
            pc = add(pc, mul(V(1.6f, 0.35f, 0.05f), vein * (0.4f + 0.6f * (1 - lt))));
            float rim = powf(1 - pz, 3.f);
            pc = add(pc, mul(V(1.4f, 0.25f, 0.06f), rim * 1.2f));
            // cracks glowing on its face (it is breaking too)
            float F1, F2;
            cell3(mul(nl, 5.f), &F1, &F2, 0);
            pc = add(pc, mul(V(2.5f, 0.6f, 0.1f), (1 - sstep(0.0f, 0.05f, F2 - F1)) * sstep(0.5f, 0.9f, px * 0.5f - py * 0.6f + 0.6f)));
            float edge = sstep(1.0f, 0.97f, sqrtf(r2));
            c = mix3(c, pc, edge);
            (void)n;
        } else {
            float g = expf(-(sqrtf(r2) - 1) * 6.f);
            c = add(c, mul(V(0.9f, 0.18f, 0.05f), g * 0.45f));
        }
    }
    return c;
}

static v3 sky(v3 d) { return mix3(sky_night(d), sky_alien(d), G->alien); }

// DDA through the lots; returns t (or 1e30), normal, cell, building height
static float trace(v3 o, v3 d, v3 *nrm, int *ci, int *cj, float *bh, float tmax) {
    int i = (int)floorf(o.x), j = (int)floorf(o.z);
    int si = d.x > 0 ? 1 : -1, sj = d.z > 0 ? 1 : -1;
    float tdx = fabsf(1.0f / (d.x + 1e-9f)), tdz = fabsf(1.0f / (d.z + 1e-9f));
    float tx = ((si > 0 ? (i + 1 - o.x) : (o.x - i))) * tdx;
    float tz = ((sj > 0 ? (j + 1 - o.z) : (o.z - j))) * tdz;
    float tcur = 0;
    const float m = 0.07f;
    for (int k = 0; k < 220; k++) {
        float texit = fminf(tx, tz);
        float h = cellh(i, j);
        if (h > 0) {
            // box [i+m, i+1-m] x [0,h] x [j+m, j+1-m]
            float x0 = i + m, x1 = i + 1 - m, z0 = j + m, z1 = j + 1 - m;
            float ta = (x0 - o.x) / d.x, tb = (x1 - o.x) / d.x;
            float tn = fminf(ta, tb), tf = fmaxf(ta, tb);
            int ax = 0;
            float tz0 = (z0 - o.z) / d.z, tz1 = (z1 - o.z) / d.z;
            float tzn = fminf(tz0, tz1), tzf = fmaxf(tz0, tz1);
            if (tzn > tn) { tn = tzn; ax = 2; }
            tf = fminf(tf, tzf);
            float ty0 = (0 - o.y) / d.y, ty1 = (h - o.y) / d.y;
            float tyn = fminf(ty0, ty1), tyf = fmaxf(ty0, ty1);
            if (tyn > tn) { tn = tyn; ax = 1; }
            tf = fminf(tf, tyf);
            if (tn <= tf && tf > 0 && tn < tmax) {
                tn = fmaxf(tn, 0);
                if (ax == 0) *nrm = V(d.x > 0 ? -1 : 1, 0, 0);
                else if (ax == 2) *nrm = V(0, 0, d.z > 0 ? -1 : 1);
                else *nrm = V(0, d.y > 0 ? -1 : 1, 0);
                *ci = i; *cj = j; *bh = h;
                return tn;
            }
        }
        // ground inside this cell?
        if (d.y < 0) {
            float tg = -o.y / d.y;
            if (tg >= tcur && tg <= texit) { *nrm = V(0, 1, 0); *ci = i; *cj = j; *bh = -1; return tg; }
        }
        if (d.y > 0 && o.y + d.y * texit > 26.f) return 1e30f;
        if (texit > tmax) return 1e30f;
        tcur = texit;
        if (tx < tz) { tx += tdx; i += si; } else { tz += tdz; j += sj; }
    }
    return 1e30f;
}

static v3 lamps(v3 p, v3 n) {
    // street lamps on both kerbs every 0.8 units; light the ground and lower walls
    v3 c = V(0, 0, 0);
    float zk = floorf(p.z / 0.8f);
    for (int s = -1; s <= 1; s += 2)
        for (int k = -1; k <= 1; k++) {
            v3 lp = V(s * 1.42f, 0.42f, (zk + k + 0.5f) * 0.8f);
            v3 dv = sub(lp, p);
            float d2 = dot(dv, dv);
            float cs = sat(dot(n, mul(dv, 1.0f / sqrtf(d2))));
            c = add(c, mul(V(1.0f, 0.70f, 0.40f), cs * 0.11f / (d2 + 0.006f)));
        }
    return mul(c, 1.0f - 0.85f * G->flicker);
}

static v3 shade_hit(v3 o, v3 d, float t, v3 n, int ci, int cj, float bh, int depth);

static v3 facade(v3 p, v3 d, v3 n, int ci, int cj, float bh) {
    uint32_t hb = h3i(ci, cj, 3);
    int style = hb % 3;                                 // 0 glass, 1 concrete, 2 brick
    float s = fabsf(n.x) > 0.5f ? p.z : p.x;
    float fl = 0.16f, cw = style == 0 ? 0.10f : 0.14f;
    float fy = p.y / fl, fx = s / cw;
    int row = (int)floorf(fy), col = (int)floorf(fx);
    float wy = fy - row, wx = fx - col;
    int inwin = (style == 0) ? (wy > 0.12f && wx > 0.06f && wx < 0.94f) : (wy > 0.28f && wy < 0.84f && wx > 0.2f && wx < 0.8f);
    v3 base = style == 0 ? V(0.020f, 0.028f, 0.040f) : (style == 1 ? V(0.11f, 0.105f, 0.10f) : V(0.13f, 0.06f, 0.045f));
    v3 alien_l = mul(V(0.9f, 0.16f, 0.06f), G->alien * 0.35f);
    v3 amb = add(mul(V(0.030f, 0.030f, 0.040f), 0.6f + 0.4f * sat(p.y / bh)), alien_l);
    v3 bounce = mul(V(0.25f, 0.13f, 0.06f), expf(-p.y / 0.6f) * (1.0f - 0.8f * G->flicker));
    v3 c = vmul(base, add(add(amb, bounce), lamps(p, n)));
    if (inwin && p.y > 0.05f) {
        uint32_t hw = h3i(ci * 131 + col, cj * 71 + row, (int)hb & 1023);
        float occ = 0.20f + 0.22f * hf(hu(hb + 7));
        float on = hf(hw) < occ;
        float dist = len(sub(p, V(G->cam[9], G->cam[10], G->cam[11])));
        float off = 1.f - sstep(G->blackout_r - 3.f, G->blackout_r, dist + hf(hu(hw + 3)) * 6.f);
        on *= 1 - off;
        on *= 1 - G->flicker * (hf(hu(hw + 9)) < 0.7f);
        float warm = hf(hu(hw + 1));
        v3 wc = warm < 0.62f ? V(1.0f, 0.66f, 0.34f) : (warm < 0.9f ? V(0.78f, 0.86f, 1.0f) : V(0.4f, 0.55f, 1.0f));
        float inten = 0.55f + 0.9f * hf(hu(hw + 2));
        if (warm > 0.9f) inten *= 0.7f + 0.3f * sinf(G->t * 13.f + hw);
        // glass reflects the sky; inside, the lit room
        float fres = 0.04f + 0.96f * powf(1 - sat(-dot(d, n)), 5);
        v3 refl = sky(reflect3(d, n));
        v3 glass = mix3(V(0.01f, 0.012f, 0.016f), refl, style == 0 ? 0.15f + 0.6f * fres : 0.08f + 0.5f * fres);
        c = add(glass, mul(wc, on * inten * 1.2f));
        // window mullions
        float mull = (style == 0) ? sstep(0.06f, 0.0f, fminf(wx, 1 - wx)) : 0.f;
        c = mul(c, 1 - 0.6f * mull);
    } else if (style == 0) {
        float fres = 0.04f + 0.96f * powf(1 - sat(-dot(d, n)), 5);
        c = add(c, mul(sky(reflect3(d, n)), 0.25f * fres));
    }
    if (n.y > 0.5f) {                                  // roofs
        c = vmul(V(0.05f, 0.05f, 0.055f), add(amb, mul(alien_l, 2.f)));
    }
    return c;
}

static v3 shade_hit(v3 o, v3 d, float t, v3 n, int ci, int cj, float bh, int depth) {
    v3 p = add(o, mul(d, t));
    v3 c;
    if (bh < 0) {
        // street: asphalt road with markings, pavements, puddles
        float ax = fabsf(p.x);
        int road = ax < 1.25f;
        int cross = ((((int)floorf(p.z)) % 6) + 6) % 6 == 0 && ax > 1.25f;
        v3 base = road || cross ? V(0.028f, 0.028f, 0.030f) : V(0.07f, 0.068f, 0.065f);
        float grit = 0.75f + 0.5f * gnoise(p.x * 60.f, 0, p.z * 60.f);
        base = mul(base, grit);
        if (road) {
            float dash = (p.z * 2.5f - floorf(p.z * 2.5f)) < 0.55f;
            if (ax < 0.012f && dash) base = V(0.35f, 0.30f, 0.12f);
            if (fabsf(ax - 0.62f) < 0.008f && dash) base = V(0.30f, 0.30f, 0.30f);
            if (fabsf(ax - 1.21f) < 0.01f) base = V(0.25f, 0.25f, 0.25f);
        }
        float puddle = sstep(0.05f, 0.25f, fbm(V(p.x * 3.f, 0.5f, p.z * 3.f), 4));
        v3 nn = norm(V(gnoise(p.x * 12.f, 1, p.z * 12.f) * 0.014f * (1 - puddle), 1, gnoise(p.x * 12.f, 2, p.z * 12.f) * 0.014f * (1 - puddle)));
        v3 amb = add(V(0.02f, 0.02f, 0.026f), mul(V(0.8f, 0.14f, 0.05f), G->alien * 0.25f));
        c = vmul(base, add(amb, lamps(p, nn)));
        if (depth == 0) {
            v3 rd = reflect3(d, nn);
            float fres = 0.02f + 0.98f * powf(1 - sat(-dot(d, nn)), 5);
            float wet = 0.25f + 0.55f * puddle;
            v3 n2; int i2, j2; float b2;
            v3 o2 = add(p, mul(nn, 0.001f));
            float t2 = trace(o2, rd, &n2, &i2, &j2, &b2, 60.f);
            v3 rc = t2 < 1e29f ? shade_hit(o2, rd, t2, n2, i2, j2, b2, 1) : sky(rd);
            if (t2 < 1e29f) rc = mix3(rc, mul(V(0.10f, 0.06f, 0.05f), 1.0f), 1 - expf(-t2 * 0.03f));
            c = add(mul(c, 1 - wet * 0.6f), mul(rc, fres * wet * 0.9f + 0.05f * wet));
        }
    } else {
        c = facade(p, d, n, ci, cj, bh);
    }
    return c;
}

int render(const CTP *P, float *geo, float *mask, float *depth, float *skyn, float *skya) {
    G = P;
    const float *cr = P->cam, *cu = P->cam + 3, *cf = P->cam + 6;
    v3 o = V(P->cam[9], P->cam[10], P->cam[11]);
    int Wd = P->W, Hd = P->H;
#pragma omp parallel for schedule(dynamic, 4)
    for (int y = 0; y < Hd; y++) {
        for (int x = 0; x < Wd; x++) {
            float sx = (x + 0.5f - Wd * 0.5f) / P->f, sy = -(y + 0.5f - Hd * 0.5f) / P->f;
            v3 d = norm(V(cf[0] + sx * cr[0] + sy * cu[0], cf[1] + sx * cr[1] + sy * cu[1], cf[2] + sx * cr[2] + sy * cu[2]));
            v3 n; int ci, cj; float bh;
            float t = trace(o, d, &n, &ci, &cj, &bh, 140.f);
            size_t j = (size_t)y * Wd + x;
            if (t < 1e29f) {
                v3 c = shade_hit(o, d, t, n, ci, cj, bh, 0);
                // fog: the city's own glow, then the red of the broken sky
                v3 fogc = mix3(V(0.10f, 0.065f, 0.05f), V(0.30f, 0.05f, 0.02f), P->alien);
                float fg = 1 - expf(-t * 0.028f);
                c = mix3(c, fogc, fg);
                geo[3 * j] = c.x; geo[3 * j + 1] = c.y; geo[3 * j + 2] = c.z;
                mask[j] = 1; depth[j] = t;
                skyn[3 * j] = skyn[3 * j + 1] = skyn[3 * j + 2] = 0;
                skya[3 * j] = skya[3 * j + 1] = skya[3 * j + 2] = 0;
            } else {
                geo[3 * j] = geo[3 * j + 1] = geo[3 * j + 2] = 0;
                mask[j] = 0; depth[j] = 1e30f;
                v3 a = sky_night(d), b = sky_alien(d);
                // haze near the horizon
                float hz = expf(-fmaxf(d.y, 0) * 9.f);
                a = mix3(a, V(0.12f, 0.075f, 0.055f), hz * 0.6f);
                b = mix3(b, V(0.40f, 0.07f, 0.03f), hz * 0.6f);
                skyn[3 * j] = a.x; skyn[3 * j + 1] = a.y; skyn[3 * j + 2] = a.z;
                skya[3 * j] = b.x; skya[3 * j + 1] = b.y; skya[3 * j + 2] = b.z;
            }
        }
    }
    return 0;
}

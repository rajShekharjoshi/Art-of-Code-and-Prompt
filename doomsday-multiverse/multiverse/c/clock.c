// Scene 3: the doomsday clock, rendered by sphere tracing signed distance fields.
// Gold sunburst bezel, obsidian guilloche dial with raised numerals (2D SDF texture), engraved ring text,
// skeleton gears, ornate hands, ruby cap; soft shadows, ambient occlusion, studio reflections.
// At midnight the dial cracks red; then twelve wedges open like an iris onto the portal behind.
#include "noise.h"
#include <stdlib.h>

typedef struct {
    int W, H;
    float cam[12];
    float f, t;
    float hour, minute, second;    // hand angles (radians, clockwise from 12)
    float crack;                   // red crack radius on the dial (0 = none)
    float crack_glow;
    float iris;                    // 0 closed .. 1 open
    float gear_spin, gear_drop;
    float portal_mix;              // 0..1: background shows the portal image
    float flash;                   // white light washing over the clock (from the impact)
    int texN;
} CP;

static const CP *G;
static const float *TEX0, *TEX1;      // numerals+ticks SDF, engraved text SDF (clock units)
static const uint8_t *PORTAL;

#define M_GOLD 1
#define M_DIAL 2
#define M_STEEL 3
#define M_BRASS 4
#define M_RUBY 5
#define M_PLATE 6
#define M_RED 7

static inline float tex(const float *T, float x, float y) {
    int N = G->texN;
    float u = (x * 0.5f + 0.5f) * (N - 1), v = (0.5f - y * 0.5f) * (N - 1);
    if (u < 0 || v < 0 || u >= N - 1 || v >= N - 1) return 0.05f;
    int i = (int)u, j = (int)v;
    float fu = u - i, fv = v - j;
    const float *r0 = T + (size_t)j * N + i, *r1 = r0 + N;
    return (r0[0] * (1 - fu) + r0[1] * fu) * (1 - fv) + (r1[0] * (1 - fu) + r1[1] * fu) * fv;
}
static inline float sdRoundBox2(float x, float y, float bx, float by, float r) {
    float qx = fabsf(x) - bx + r, qy = fabsf(y) - by + r;
    float ox = fmaxf(qx, 0), oy = fmaxf(qy, 0);
    return sqrtf(ox * ox + oy * oy) + fminf(fmaxf(qx, qy), 0) - r;
}
static inline float sdSeg2(float px, float py, float ax, float ay, float bx, float by) {
    float pax = px - ax, pay = py - ay, bax = bx - ax, bay = by - ay;
    float h = sat((pax * bax + pay * bay) / (bax * bax + bay * bay));
    float dx = pax - bax * h, dy = pay - bay * h;
    return sqrtf(dx * dx + dy * dy);
}
static inline float extrude(float d2, float z, float z0, float z1) {
    float c = 0.5f * (z0 + z1), hz = 0.5f * (z1 - z0);
    float wz = fabsf(z - c) - hz;
    float ox = fmaxf(d2, 0), oz = fmaxf(wz, 0);
    return fminf(fmaxf(d2, wz), 0) + sqrtf(ox * ox + oz * oz);
}
static inline void rot2(float *x, float *y, float a) {
    float c = cosf(a), s = sinf(a), X = *x, Y = *y;
    *x = c * X - s * Y; *y = s * X + c * Y;
}

// ---- dial (annulus + raised numerals + engraved ring), in its own frame
static float dial(v3 p, int *m) {
    float r = sqrtf(p.x * p.x + p.y * p.y);
    float ann = fmaxf(r - 0.985f, 0.52f - r);
    float top = 0.0006f * sinf(r * 420.f);                      // guilloche rings
    float d = extrude(ann, p.z, -0.06f, top);
    *m = M_DIAL;
    if (d < 0.05f) {
        float n = extrude(tex(TEX0, p.x, p.y), p.z, -0.01f, 0.018f);
        if (n < d) { d = n; *m = M_GOLD; }
        float e = extrude(tex(TEX1, p.x, p.y), p.z, -0.004f, 0.02f);
        d = fmaxf(d, -e);                                         // engraved text
    }
    // gold chapter rings
    float t1 = sqrtf((r - 0.525f) * (r - 0.525f) + (p.z - 0.004f) * (p.z - 0.004f)) - 0.016f;
    float t2 = sqrtf((r - 0.975f) * (r - 0.975f) + (p.z - 0.006f) * (p.z - 0.006f)) - 0.014f;
    float t = fminf(t1, t2);
    if (t < d) { d = t; *m = M_GOLD; }
    return d;
}

static float bezel(v3 p, int *m) {
    float r = sqrtf(p.x * p.x + p.y * p.y);
    *m = M_GOLD;
    if (r < 0.95f) return 0.95f - r + fabsf(p.z) * 0.0f + 0.03f;
    float a = atan2f(p.y, p.x);
    float d = sdRoundBox2(r - 1.055f, p.z - 0.02f, 0.072f, 0.05f, 0.035f);
    d += 0.0035f * sat(cosf(a * 96.f) * 2.f);                   // fluting
    // beads
    float cell = 6.2831853f / 72.f;
    float ab = a - cell * floorf(a / cell + 0.5f);
    float bx = r * cosf(ab) - 1.168f, by = r * sinf(ab), bz = p.z - 0.005f;
    float bead = sqrtf(bx * bx + by * by + bz * bz) - 0.021f;
    d = fminf(d, bead);
    // sunburst rays, long and short alternating
    if (r > 1.15f && r < 1.62f) {
        float c2 = 6.2831853f / 36.f;
        float k = floorf(a / c2 + 0.5f);
        float ar = a - c2 * k;
        int longr = ((int)fabsf(k)) % 2 == 0;
        float x = r * cosf(ar), y = r * sinf(ar);
        float x0 = 1.16f, x1 = longr ? 1.60f : 1.40f;
        float u = sat((x - x0) / (x1 - x0));
        float w = (longr ? 0.052f : 0.040f) * (1 - u) * (1 - 0.35f * u);
        float d2 = fmaxf(fabsf(y) - w, fmaxf(x0 - x, x - x1)) * 0.85f;
        float thick = 0.016f * (1 - sat(fabsf(y) / (w + 1e-4f))) * (1 - u) + 0.003f;
        float dz = fabsf(p.z + 0.01f) - thick;
        float rd = fmaxf(d2, dz) * 0.9f;
        d = fminf(d, rd);
    }
    return d;
}

static float gear2(float x, float y, float R, float teeth, float ph) {
    float r = sqrtf(x * x + y * y);
    float a = atan2f(y, x);
    float tooth = sat(cosf(teeth * (a - ph)) * 1.8f + 0.25f);
    float d = (r - (R + 0.028f * tooth)) * 0.8f;
    // spokes: windows between 5 arms
    float c = 6.2831853f / 5.f;
    float aa = a - ph - c * floorf((a - ph) / c + 0.5f);
    float sx = r * cosf(aa), sy = r * sinf(aa);
    float arm = fabsf(sy) - 0.035f - 0.04f * R;
    float win = fmaxf(fmaxf(r - R * 0.78f, R * 0.28f - r), -arm);
    d = fmaxf(d, -win);
    d = fmaxf(d, 0.022f - r);                                    // axle hole
    (void)sx;
    return d;
}

static float gears(v3 p, int *m) {
    p.y += G->gear_drop * 1.7f;                                 // the movement falls away
    p.x -= G->gear_drop * 0.25f;
    float r = sqrtf(p.x * p.x + p.y * p.y);
    float zoff = -G->gear_drop;
    if (r > 0.75f || p.z > -0.02f + zoff + 0.05f) return fmaxf(r - 0.7f, p.z - (-0.03f + zoff)) + 0.01f;
    float s = G->gear_spin;
    float d = 1e9f, g;
    g = extrude(gear2(p.x, p.y, 0.40f, 36, s), p.z, -0.135f + zoff, -0.11f + zoff);
    if (g < d) { d = g; *m = M_BRASS; }
    g = extrude(gear2(p.x - 0.31f, p.y + 0.26f, 0.19f, 17, -s * 36.f / 17.f + 0.1f), p.z, -0.085f + zoff, -0.065f + zoff);
    if (g < d) { d = g; *m = M_STEEL; }
    g = extrude(gear2(p.x + 0.27f, p.y - 0.23f, 0.165f, 15, -s * 36.f / 15.f + 0.2f), p.z, -0.19f + zoff, -0.165f + zoff);
    if (g < d) { d = g; *m = M_STEEL; }
    g = extrude(gear2(p.x + 0.05f, p.y + 0.36f, 0.12f, 11, s * 3.1f), p.z, -0.07f + zoff, -0.052f + zoff);
    if (g < d) { d = g; *m = M_BRASS; }
    // axles
    float ax = extrude(sqrtf(p.x * p.x + p.y * p.y) - 0.022f, p.z, -0.3f + zoff, -0.02f);
    if (ax < d) { d = ax; *m = M_STEEL; }
    // back plate
    float bp = extrude(r - 0.66f, p.z, -0.31f + zoff * 4.f, -0.285f + zoff * 4.f);
    if (bp < d) { d = bp; *m = M_PLATE; }
    return d;
}

static float hand2(float x, float y, float L, float w, int kind) {
    // ornate hand along +x: shaft, a pierced spade, a tip
    float d = sdSeg2(x, y, -0.10f, 0, L * 0.92f, 0) - w * (1.0f - 0.35f * sat(x / L));
    float cx = L * 0.70f;
    float ring = fabsf(sqrtf((x - cx) * (x - cx) + y * y) - w * 2.6f) - w * 0.7f;
    d = fminf(d, ring);
    float tip = fmaxf(fabsf(y) - w * 1.9f * sat((L - x) / (L * 0.12f)), fmaxf(L * 0.84f - x, x - L));
    d = fminf(d, tip);
    float tail = sqrtf((x + 0.08f) * (x + 0.08f) + y * y) - w * (kind == 2 ? 3.2f : 2.2f);
    d = fminf(d, tail);
    return d;
}

static float hands(v3 p, int *m) {
    float d = 1e9f, g;
    if (p.z < 0.0f || p.z > 0.12f) return fmaxf(-p.z, p.z - 0.12f) + 0.002f;
    float x, y;
    // angles are clockwise from 12: hand direction (sin a, cos a)
    x = p.x; y = p.y; rot2(&x, &y, -(1.5707963f - G->hour));
    g = extrude(hand2(x, y, 0.46f, 0.018f, 0), p.z, 0.026f, 0.038f);
    if (g < d) { d = g; *m = M_GOLD; }
    x = p.x; y = p.y; rot2(&x, &y, -(1.5707963f - G->minute));
    g = extrude(hand2(x, y, 0.80f, 0.013f, 1), p.z, 0.043f, 0.053f);
    if (g < d) { d = g; *m = M_GOLD; }
    x = p.x; y = p.y; rot2(&x, &y, -(1.5707963f - G->second));
    float sh = fminf(sdSeg2(x, y, -0.2f, 0, 0.86f, 0) - 0.005f, sqrtf((x + 0.17f) * (x + 0.17f) + y * y) - 0.03f);
    g = extrude(sh, p.z, 0.058f, 0.064f);
    if (g < d) { d = g; *m = M_RED; }
    // centre cap and ruby
    g = extrude(sqrtf(p.x * p.x + p.y * p.y) - 0.055f, p.z, 0.0f, 0.072f);
    if (g < d) { d = g; *m = M_GOLD; }
    float rb = sqrtf(p.x * p.x + p.y * p.y + (p.z - 0.078f) * (p.z - 0.078f)) - 0.036f;
    if (rb < d) { d = rb; *m = M_RUBY; }
    return d;
}

// whole scene
static float map(v3 p, int *m) {
    float d = 1e9f, g;
    int mm;
    float iris = G->iris;
    float r = sqrtf(p.x * p.x + p.y * p.y);
    if (iris <= 0.0f) {
        if (r < 1.0f) {
            g = dial(p, &mm);
            if (g < d) { d = g; *m = mm; }
        } else {
            d = r - 0.99f + 0.01f;
            *m = M_DIAL;
        }
        if (r > 0.9f) {
            g = bezel(p, &mm);
            if (g < d) { d = g; *m = mm; }
        } else d = fminf(d, 0.9f - r + 0.06f + fmaxf(fabsf(p.z) - 0.08f, 0.f));
        if (r < 0.9f) {
            g = hands(p, &mm);
            if (g < d) { d = g; *m = mm; }
        }
    } else {
        // twelve wedges of dial + bezel slide outward, swing and tilt toward the camera;
        // only the wedges near this point's angle can be hit, so test just those
        float a = atan2f(p.y, p.x);
        float cw = 6.2831853f / 12.f;
        float swing = iris * 0.55f;
        float tilt = iris * 0.9f, ct = cosf(tilt), st = sinf(tilt);
        float cs = cosf(-swing), ss = sinf(-swing);
        for (int k = 0; k < 12; k++) {
            float ak = 1.5707963f - k * cw;
            float da = a - (ak + swing);
            da -= 6.2831853f * floorf(da / 6.2831853f + 0.5f);
            if (fabsf(da) > 0.95f) continue;
            float ca = cosf(ak), sa = sinf(ak);
            float push = iris * (0.85f + 0.25f * ((k * 7) % 5) / 4.f);
            v3 q = sub(p, V(cosf(ak + swing) * push, sinf(ak + swing) * push, iris * 0.35f * (1 + (k % 3) * 0.3f)));
            float x = cs * q.x - ss * q.y, y = ss * q.x + cs * q.y;
            float rr = x * ca + y * sa, tt = -x * sa + y * ca;
            float rz = rr * ct + q.z * st, zz = -rr * st + q.z * ct;
            x = rz * ca - tt * sa; y = rz * sa + tt * ca;
            v3 lp = V(x, y, zz);
            float n1x = sinf(ak - cw * 0.5f), n1y = -cosf(ak - cw * 0.5f);
            float n2x = -sinf(ak + cw * 0.5f), n2y = cosf(ak + cw * 0.5f);
            float dom = fmaxf(x * n1x + y * n1y, x * n2x + y * n2y);
            float lr = sqrtf(x * x + y * y);
            float bb = fmaxf(dom, fmaxf(0.5f - lr, lr - 1.65f));
            if (bb > 0.12f) { d = fminf(d, bb * 0.7f); continue; }
            g = lr < 1.0f ? dial(lp, &mm) : 1e9f;
            int m2;
            float b2 = lr > 0.9f ? bezel(lp, &m2) : 1e9f;
            if (b2 < g) { g = b2; mm = m2; }
            g = fmaxf(g, dom + 0.004f) * 0.8f;
            if (g < d) { d = g; *m = mm; }
        }
        if (d > 1e8f) d = 0.3f;
        (void)a;
        g = hands(sub(p, V(iris * 0.4f, iris * 2.8f, iris * 0.9f)), &mm);
        if (g < d) { d = g; *m = mm; }
    }
    g = gears(p, &mm);
    if (g < d) { d = g; *m = mm; }
    return d;
}

static v3 normal(v3 p) {
    const float e = 0.0006f;
    int m;
    float a = map(V(p.x + e, p.y - e, p.z - e), &m), b = map(V(p.x - e, p.y - e, p.z + e), &m);
    float c = map(V(p.x - e, p.y + e, p.z - e), &m), d = map(V(p.x + e, p.y + e, p.z + e), &m);
    return norm(V(a - b - c + d, -a - b + c + d, -a + b - c + d));
}

static float shadow(v3 ro, v3 rd) {
    float res = 1, t = 0.004f;
    int m;
    for (int i = 0; i < 26 && t < 1.6f; i++) {
        float h = map(add(ro, mul(rd, t)), &m);
        res = fminf(res, 10.f * h / t);
        if (res < 0.02f) return 0.f;
        t += clampf(h, 0.006f, 0.12f);
    }
    return sat(res);
}

static float ao(v3 p, v3 n) {
    float occ = 0, sca = 1;
    int m;
    for (int i = 1; i <= 4; i++) {
        float h = 0.012f * i;
        occ += (h - map(add(p, mul(n, h)), &m)) * sca;
        sca *= 0.7f;
    }
    return sat(1 - 9.f * occ);
}

// studio: two softboxes and a dim red bounce; rough surfaces see a blurrier version
static v3 env(v3 R, float rough) {
    float s = 1.0f / (0.02f + rough * 0.9f);
    float b1 = expf(-powf(fmaxf(fabsf(R.x + 0.45f) - 0.25f, 0) * s, 2) - powf(fmaxf(fabsf(R.y - 0.55f) - 0.18f, 0) * s, 2)) * sat(R.z * 3 + 0.5f);
    float b2 = expf(-powf(fmaxf(fabsf(R.x - 0.75f) - 0.05f, 0) * s, 2) - powf(fmaxf(fabsf(R.y - 0.0f) - 0.55f, 0) * s, 2)) * sat(R.z * 3 + 0.8f);
    float b3 = expf(-powf((R.y + 0.4f) * 2.2f, 2)) * 0.06f;
    v3 c = add(mul(V(3.2f, 2.9f, 2.5f), b1), mul(V(1.4f, 0.45f, 0.22f), b2 * 0.45f));
    c = add(c, mul(V(0.4f, 0.12f, 0.06f), b3));
    c = add(c, mul(V(0.018f, 0.016f, 0.02f), 1.0f));
    return c;
}

static v3 background(v3 ro, v3 rd, float px, float py) {
    v3 c = V(0.012f, 0.010f, 0.012f);
    // light behind the clock: halo and god rays on a plane at z = -0.8
    if (rd.z < -1e-4f) {
        float t = (-0.8f - ro.z) / rd.z;
        v3 q = add(ro, mul(rd, t));
        float r = sqrtf(q.x * q.x + q.y * q.y);
        float a = atan2f(q.y, q.x);
        float rays = powf(0.5f + 0.5f * gnoise(a * 9.f, G->t * 0.15f, 0.5f), 3.0f);
        float halo = expf(-powf((r - 1.25f) / 0.55f, 2)) * 0.5f + expf(-r * 0.9f) * 0.08f;
        float red = sat(G->crack_glow);
        v3 col = mix3(V(1.0f, 0.62f, 0.30f), V(1.0f, 0.12f, 0.04f), red);
        c = add(c, mul(col, (halo * (0.35f + 0.65f * rays) + rays * 0.06f * expf(-r * 0.4f)) * 0.55f));
    }
    if (G->portal_mix > 0 && PORTAL) {
        int x = (int)px, y = (int)py;
        if (x >= 0 && y >= 0 && x < G->W && y < G->H) {
            const uint8_t *pp = PORTAL + 3 * ((size_t)y * G->W + x);
            v3 pc = V(powf(pp[0] / 255.f, 2.2f), powf(pp[1] / 255.f, 2.2f), powf(pp[2] / 255.f, 2.2f));
            c = mix3(c, mul(pc, 1.4f), G->portal_mix);
        }
    }
    return c;
}

static v3 shade(v3 p, v3 rd, int m) {
    v3 n = normal(p);
    v3 V_ = mul(rd, -1);
    v3 L = norm(V(-0.55f, 0.65f, 0.75f));
    float ndl = dot(n, L);
    float sh = ndl > 0 ? shadow(add(p, mul(n, 0.002f)), L) : 0;
    float oc = ao(p, n);
    v3 R = reflect3(rd, n);
    float nv = sat(dot(n, V_));
    v3 base; float metal, rough;
    switch (m) {
        case M_GOLD: base = V(1.0f, 0.70f, 0.30f); metal = 1; rough = 0.20f; break;
        case M_DIAL: base = V(0.010f, 0.011f, 0.013f); metal = 0; rough = 0.07f; break;
        case M_STEEL: base = V(0.58f, 0.58f, 0.60f); metal = 1; rough = 0.32f; break;
        case M_BRASS: base = V(0.86f, 0.60f, 0.32f); metal = 1; rough = 0.28f; break;
        case M_RUBY: base = V(0.55f, 0.02f, 0.03f); metal = 0; rough = 0.04f; break;
        case M_PLATE: base = V(0.035f, 0.035f, 0.04f); metal = 1; rough = 0.45f; break;
        default: base = V(0.55f, 0.04f, 0.03f); metal = 0; rough = 0.25f; break;
    }
    v3 H = norm(add(L, V_));
    float nh = sat(dot(n, H));
    float shin = 2.0f / (rough * rough + 0.002f);
    float specD = powf(nh, shin) * (shin + 8) / 25.f;
    v3 F0 = metal > 0.5f ? base : V(0.04f, 0.04f, 0.04f);
    float fr = powf(1 - nv, 5);
    v3 F = add(F0, mul(sub(V(1, 1, 1), F0), fr));
    v3 key = V(2.6f, 2.35f, 2.0f);
    v3 c = V(0, 0, 0);
    if (metal < 0.5f) c = add(c, vmul(base, mul(key, sat(ndl) * sh)));
    c = add(c, vmul(F, mul(key, specD * sat(ndl) * sh)));
    c = add(c, mul(vmul(F, env(R, rough)), 0.35f + 0.65f * oc));
    // red rim from behind-right
    v3 L2 = norm(V(0.8f, -0.2f, -0.4f));
    float rim = powf(1 - nv, 3) * sat(dot(n, L2) + 0.5f);
    c = add(c, mul(V(1.2f, 0.18f, 0.08f), rim * 0.35f * (metal > 0.5f ? 1.0f : 0.3f)));
    if (m == M_RUBY) c = add(c, mul(V(0.9f, 0.03f, 0.05f), 0.25f + 0.8f * G->crack_glow));
    // midnight: red cracks across the obsidian
    if (m == M_DIAL && G->crack > 0) {
        float r = sqrtf(p.x * p.x + p.y * p.y);
        float F1, F2;
        cell3(V(p.x * 7.f, p.y * 7.f, 0.37f), &F1, &F2, 0);
        float G1, G2;
        cell3(V(p.x * 19.f + 3.f, p.y * 19.f, 1.7f), &G1, &G2, 0);
        float line = fmaxf(1 - sstep(0.0f, 0.06f, F2 - F1), (1 - sstep(0.0f, 0.05f, G2 - G1)) * 0.5f);
        float a = atan2f(p.y, p.x);
        float front = G->crack + 0.06f * gnoise(a * 4.f, 0.3f, 0.f);
        float in = sstep(front + 0.02f, front - 0.05f, r - 0.52f);
        float glow = line * in * G->crack_glow;
        c = add(c, mul(V(3.5f, 0.35f, 0.08f), glow));
    }
    if (m == M_GOLD && G->crack_glow > 0) c = add(c, mul(V(0.25f, 0.02f, 0.0f), G->crack_glow * 0.5f));
    c = mul(c, 1.0f + G->flash * 3.0f);
    return c;
}

int render(const CP *P, const float *tex0, const float *tex1, const uint8_t *portal, float *out) {
    G = P; TEX0 = tex0; TEX1 = tex1; PORTAL = portal;
    const float *cr = P->cam, *cu = P->cam + 3, *cf = P->cam + 6;
    v3 ro = V(P->cam[9], P->cam[10], P->cam[11]);
    int Wd = P->W, Hd = P->H;
    float bound = P->iris > 0 ? 3.2f : 1.66f;
#pragma omp parallel for schedule(dynamic, 2)
    for (int y = 0; y < Hd; y++) {
        for (int x = 0; x < Wd; x++) {
            float sx = (x + 0.5f - Wd * 0.5f) / P->f, sy = -(y + 0.5f - Hd * 0.5f) / P->f;
            v3 rd = norm(V(cf[0] + sx * cr[0] + sy * cu[0], cf[1] + sx * cr[1] + sy * cu[1], cf[2] + sx * cr[2] + sy * cu[2]));
            // bounding sphere
            float b = dot(ro, rd), c = dot(ro, ro) - bound * bound, disc = b * b - c;
            v3 col;
            int hitm = 0;
            float t = 0;
            if (disc > 0) {
                float t0 = fmaxf(-b - sqrtf(disc), 0.f), t1 = -b + sqrtf(disc);
                t = t0;
                for (int i = 0; i < 160 && t < t1; i++) {
                    v3 p = add(ro, mul(rd, t));
                    int m = 0;
                    float d = map(p, &m);
                    if (d < 0.00035f * t) { hitm = m; break; }
                    t += d;
                }
            }
            if (hitm) col = shade(add(ro, mul(rd, t)), rd, hitm);
            else col = background(ro, rd, x, y);
            size_t j = (size_t)y * Wd + x;
            out[3 * j] = col.x; out[3 * j + 1] = col.y; out[3 * j + 2] = col.z;
        }
    }
    return 0;
}

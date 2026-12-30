// Shared maths for the C shaders: hashing, 3D gradient noise, fBm, cellular noise, vectors.
#ifndef MV_NOISE_H
#define MV_NOISE_H
#include <math.h>
#include <stdint.h>

typedef struct { float x, y, z; } v3;
static inline v3 V(float x, float y, float z) { v3 r = {x, y, z}; return r; }
static inline v3 add(v3 a, v3 b) { return V(a.x + b.x, a.y + b.y, a.z + b.z); }
static inline v3 sub(v3 a, v3 b) { return V(a.x - b.x, a.y - b.y, a.z - b.z); }
static inline v3 mul(v3 a, float s) { return V(a.x * s, a.y * s, a.z * s); }
static inline v3 vmul(v3 a, v3 b) { return V(a.x * b.x, a.y * b.y, a.z * b.z); }
static inline float dot(v3 a, v3 b) { return a.x * b.x + a.y * b.y + a.z * b.z; }
static inline v3 cross(v3 a, v3 b) { return V(a.y * b.z - a.z * b.y, a.z * b.x - a.x * b.z, a.x * b.y - a.y * b.x); }
static inline float len(v3 a) { return sqrtf(dot(a, a)); }
static inline v3 norm(v3 a) { float l = len(a) + 1e-12f; return mul(a, 1.0f / l); }
static inline v3 mix3(v3 a, v3 b, float t) { return add(a, mul(sub(b, a), t)); }
static inline float clampf(float x, float a, float b) { return x < a ? a : (x > b ? b : x); }
static inline float sat(float x) { return clampf(x, 0.f, 1.f); }
static inline float mixf(float a, float b, float t) { return a + (b - a) * t; }
static inline float sstep(float a, float b, float x) { float t = sat((x - a) / (b - a)); return t * t * (3 - 2 * t); }
static inline v3 reflect3(v3 d, v3 n) { return sub(d, mul(n, 2 * dot(d, n))); }

static inline uint32_t hu(uint32_t x) {
    x ^= x >> 16; x *= 0x7feb352du; x ^= x >> 15; x *= 0x846ca68bu; x ^= x >> 16; return x;
}
static inline uint32_t h3i(int x, int y, int z) { return hu((uint32_t)x * 73856093u ^ hu((uint32_t)y * 19349663u ^ hu((uint32_t)z * 83492791u))); }
static inline float hf(uint32_t h) { return (h & 0xffffff) / 16777216.0f; }
static inline float h1(float x) { return hf(hu((uint32_t)(int)floorf(x) * 2654435761u + 12345u)); }

static inline float grad(int x, int y, int z, float fx, float fy, float fz) {
    uint32_t h = h3i(x, y, z);
    // 12 edge directions of a cube
    switch (h % 12) {
        case 0: return fx + fy; case 1: return -fx + fy; case 2: return fx - fy; case 3: return -fx - fy;
        case 4: return fx + fz; case 5: return -fx + fz; case 6: return fx - fz; case 7: return -fx - fz;
        case 8: return fy + fz; case 9: return -fy + fz; case 10: return fy - fz; default: return -fy - fz;
    }
}
static inline float fade(float t) { return t * t * t * (t * (t * 6 - 15) + 10); }
// gradient noise, roughly in [-1, 1]
static inline float gnoise(float x, float y, float z) {
    int X = (int)floorf(x), Y = (int)floorf(y), Z = (int)floorf(z);
    float fx = x - X, fy = y - Y, fz = z - Z;
    float u = fade(fx), v = fade(fy), w = fade(fz);
    float a = grad(X, Y, Z, fx, fy, fz), b = grad(X + 1, Y, Z, fx - 1, fy, fz);
    float c = grad(X, Y + 1, Z, fx, fy - 1, fz), d = grad(X + 1, Y + 1, Z, fx - 1, fy - 1, fz);
    float e = grad(X, Y, Z + 1, fx, fy, fz - 1), f = grad(X + 1, Y, Z + 1, fx - 1, fy, fz - 1);
    float g = grad(X, Y + 1, Z + 1, fx, fy - 1, fz - 1), h = grad(X + 1, Y + 1, Z + 1, fx - 1, fy - 1, fz - 1);
    float k0 = mixf(a, b, u), k1 = mixf(c, d, u), k2 = mixf(e, f, u), k3 = mixf(g, h, u);
    return mixf(mixf(k0, k1, v), mixf(k2, k3, v), w);
}
static inline float fbm(v3 p, int oct) {
    float s = 0, a = 0.5f, n = 0;
    for (int i = 0; i < oct; i++) {
        s += a * gnoise(p.x, p.y, p.z);
        n += a;
        // rotate + scale to break the grid
        p = V(p.x * 1.6f + p.z * 1.2f + 1.7f, p.y * 2.0f - 0.3f, -p.x * 1.2f + p.z * 1.6f + 3.1f);
        a *= 0.5f;
    }
    return s / n;
}
static inline float ridged(v3 p, int oct) {
    float s = 0, a = 0.5f, n = 0;
    for (int i = 0; i < oct; i++) {
        float r = 1 - fabsf(gnoise(p.x, p.y, p.z));
        s += a * r * r;
        n += a;
        p = V(p.x * 1.7f + p.z * 1.1f + 4.3f, p.y * 2.1f + 1.1f, -p.x * 1.1f + p.z * 1.7f - 2.2f);
        a *= 0.5f;
    }
    return s / n;
}
// cellular: returns F1 and F2 distances (for cracks: F2 - F1 is small on cell borders)
static inline void cell3(v3 p, float *F1, float *F2, uint32_t *id) {
    int X = (int)floorf(p.x), Y = (int)floorf(p.y), Z = (int)floorf(p.z);
    float f1 = 9, f2 = 9; uint32_t best = 0;
    for (int k = -1; k <= 1; k++)
        for (int j = -1; j <= 1; j++)
            for (int i = -1; i <= 1; i++) {
                uint32_t h = h3i(X + i, Y + j, Z + k);
                float cx = X + i + hf(h), cy = Y + j + hf(hu(h + 1)), cz = Z + k + hf(hu(h + 2));
                float dx = p.x - cx, dy = p.y - cy, dz = p.z - cz;
                float d = sqrtf(dx * dx + dy * dy + dz * dz);
                if (d < f1) { f2 = f1; f1 = d; best = h; } else if (d < f2) f2 = d;
            }
    *F1 = f1; *F2 = f2; if (id) *id = best;
}
#endif

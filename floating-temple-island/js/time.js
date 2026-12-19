// Time of day: four looks the whole world blends between.
// Each preset sets the sky, fog, light colours and directions, and what glows.
import * as THREE from 'three';

const C = h => new THREE.Color(h);

export const PRESETS = {
  night: {
    top: C(0x050a22), mid: C(0x14204a), low: C(0x2a2f5a), fog: C(0x1a2244),
    hemiSky: C(0x6070b0), hemiGround: C(0x101828), hemi: 0.35,
    key: C(0x9fb4ff), keyI: 0.55, keyDir: new THREE.Vector3(0.4, 0.8, -0.5),       // moonlight
    sun: 0, moon: 1, stars: 1, lamps: 1, exposure: 1.15, clouds: C(0x5a6488),
  },
  dawn: {
    top: C(0x3a4a8a), mid: C(0xd88aa0), low: C(0xffc6a0), fog: C(0xd9a8b0),
    hemiSky: C(0xffd8d0), hemiGround: C(0x4a4a6a), hemi: 1.0,
    key: C(0xffb894), keyI: 2.4, keyDir: new THREE.Vector3(0.9, 0.25, 0.2),          // sun low in the east
    sun: 1, moon: 0, stars: 0.15, lamps: 0.35, exposure: 1.0, clouds: C(0xffe0dc),
  },
  day: {
    top: C(0x2c6fd0), mid: C(0x8cc0f0), low: C(0xe4f2ff), fog: C(0xbcdcf4),
    hemiSky: C(0xe8f4ff), hemiGround: C(0x5a6a4a), hemi: 1.5,
    key: C(0xfff4e0), keyI: 3.4, keyDir: new THREE.Vector3(-0.35, 1.0, 0.45),        // high sun
    sun: 1, moon: 0, stars: 0, lamps: 0, exposure: 1.0, clouds: C(0xffffff),
  },
  sunset: {
    top: C(0x2b3a78), mid: C(0xf09a7a), low: C(0xffd9a0), fog: C(0xf2b98e),
    hemiSky: C(0xffe2c4), hemiGround: C(0x4a5a7a), hemi: 1.3,
    key: C(0xffb87a), keyI: 3.2, keyDir: new THREE.Vector3(-0.9, 0.35, -0.6),        // sun low in the west
    sun: 1, moon: 0, stars: 0.05, lamps: 0.6, exposure: 1.0, clouds: C(0xffe6d6),
  },
};
export const ORDER = ['dawn', 'day', 'sunset', 'night'];

/** A continuous "time" value: 0 dawn, 1 day, 2 sunset, 3 night, 4 dawn again. Returns a blended preset. */
export function blend(tod) {
  const t = ((tod % 4) + 4) % 4, i = Math.floor(t), k = t - i;
  const a = PRESETS[ORDER[i]], b = PRESETS[ORDER[(i + 1) % 4]];
  const s = k * k * (3 - 2 * k);
  const out = {};
  for (const key in a) {
    const va = a[key], vb = b[key];
    if (va instanceof THREE.Color) out[key] = va.clone().lerp(vb, s);
    else if (va instanceof THREE.Vector3) out[key] = va.clone().lerp(vb, s).normalize();
    else out[key] = va + (vb - va) * s;
  }
  return out;
}

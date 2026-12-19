// The cinematic shot list: every practical camera angle, through a full day.
// tod (time of day): 0 dawn · 1 day · 2 sunset · 3 night · 4 dawn again
// A shot either moves on a straight path (pos/look from -> to) or orbits the island (orbit: angle, radius, height).
import * as THREE from 'three';

const V = (x, y, z) => new THREE.Vector3(x, y, z);

export const SHOTS = [
  {name: 'Fly in through the clouds', dur: 4.5, tod: [1.0, 1.05], fov: [58, 52],
   pos: [V(9, -2, 40), V(5.5, 3.2, 16)], look: [V(0, 0.5, 0), V(0, 2.2, 0)], ease: 'out'},
  {name: 'Beneath the island', dur: 3.8, tod: [1.05, 1.15], fov: [66, 62],
   pos: [V(7, -15, 9), V(3, -12.5, 11)], look: [V(0, -4, 0), V(1.5, -1.5, 1.5)]},
  {name: 'Waterfall off the edge', dur: 3.4, tod: [1.15, 1.3], fov: [56, 54],
   pos: [V(8.6, 1.6, 7.4), V(7.9, -1.2, 8.0)], look: [V(4.8, -1.2, 3.3), V(4.9, -5.5, 3.4)]},
  {name: 'Push in to the temple door', dur: 3.8, tod: [1.75, 2.0], fov: [46, 38],
   pos: [V(0, 1.7, 9.5), V(0, 1.75, 4.6)], look: [V(0, 1.7, 0.9), V(0, 1.65, 0.9)], ease: 'inout'},
  {name: 'Tilt up the shikhara to the flag', dur: 3.8, tod: [2.0, 2.25], fov: [52, 48],
   pos: [V(2.4, 2.0, 5.2), V(2.8, 4.6, 4.7)], look: [V(0, 3.0, -0.2), V(0.45, 7.5, -0.2)], ease: 'inout'},
  {name: "Bird's-eye view", dur: 3.6, tod: [2.2, 2.45], fov: [55, 55],
   orbit: {a: [0.0, 1.1], r: [3.2, 4.0], y: [25, 23]}, look: [V(0, 0, 0), V(0, 0, 0)]},
  {name: 'Night: lamps, stars and moon', dur: 4.6, tod: [2.92, 3.05], fov: [55, 52],
   orbit: {a: [0.15, 0.9], r: [15, 13], y: [2.5, 4.5]}, look: [V(0, 2, 0), V(0, 2.4, 0)]},
  {name: 'Dawn breaks behind the island', dur: 4.2, tod: [3.7, 4.0], fov: [52, 50],
   orbit: {a: [-1.75, -1.35], r: [17, 16], y: [1.0, 2.0]}, look: [V(0, 1.5, 0), V(0, 1.8, 0)]},
  {name: 'Wide reveal', dur: 4.6, tod: [4.0, 4.6], fov: [52, 56],
   pos: [V(0, 4, 19), V(-7, 11, 46)], look: [V(0, 1, 0), V(0, -1, 0)], ease: 'inout'},
];
export const DURATION = SHOTS.reduce((s, x) => s + x.dur, 0);

const EASE = {
  linear: k => k,
  out: k => 1 - Math.pow(1 - k, 2.2),
  inout: k => k * k * (3 - 2 * k),
};

/** Camera position, look target, fov and time of day at time t (seconds, loops). */
export function sample(t) {
  t = ((t % DURATION) + DURATION) % DURATION;
  let i = 0, start = 0;
  while (t > start + SHOTS[i].dur && i < SHOTS.length - 1) { start += SHOTS[i].dur; i++; }
  const s = SHOTS[i], raw = Math.min(1, (t - start) / s.dur), k = EASE[s.ease || 'linear'](raw);
  const lerp = (a, b) => a + (b - a) * k;
  let pos;
  if (s.orbit) {
    const a = lerp(...s.orbit.a), r = lerp(...s.orbit.r), y = lerp(...s.orbit.y);
    pos = V(Math.sin(a) * r, y, Math.cos(a) * r);
  } else pos = s.pos[0].clone().lerp(s.pos[1], k);
  return {pos, look: s.look[0].clone().lerp(s.look[1], k), fov: lerp(...s.fov), tod: s.tod[0] + (s.tod[1] - s.tod[0]) * raw, shot: i, name: s.name};
}

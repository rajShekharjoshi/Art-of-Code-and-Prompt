// The world: sky, island, temple, lamps, trees, waterfall, clouds, rocks, birds and fireflies.
// buildWorld() makes everything once; world.update(t, look) animates it and applies a time-of-day look.
import * as THREE from 'three';

export function buildWorld(scene, seed = 7) {
  let s = seed;
  const R = () => (s = (s * 16807) % 2147483647) / 2147483647;     // seeded, so every run (and every video) is identical

  scene.fog = new THREE.Fog(0xf2b98e, 32, 110);

  // ---------------------------------------------------------------- sky dome (gradient, sun, moon, stars in one shader)
  const skyU = {
    uTop: {value: new THREE.Color()}, uMid: {value: new THREE.Color()}, uLow: {value: new THREE.Color()},
    uSunDir: {value: new THREE.Vector3()}, uSunCol: {value: new THREE.Color()}, uSun: {value: 1},
    uMoonDir: {value: new THREE.Vector3(0.45, 0.45, -0.77).normalize()}, uMoon: {value: 0}, uStars: {value: 0}, uT: {value: 0},
  };
  const sky = new THREE.Mesh(new THREE.SphereGeometry(300, 64, 32), new THREE.ShaderMaterial({
    uniforms: skyU, side: THREE.BackSide, depthWrite: false, fog: false,
    vertexShader: `varying vec3 vD; void main(){ vD = position; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.0); }`,
    fragmentShader: `
      uniform vec3 uTop, uMid, uLow, uSunDir, uSunCol, uMoonDir; uniform float uSun, uMoon, uStars, uT; varying vec3 vD;
      float h(vec3 p){ return fract(sin(dot(p, vec3(127.1, 311.7, 74.7))) * 43758.5453); }
      void main(){
        vec3 d = normalize(vD);
        vec3 c = d.y > 0.0 ? mix(uMid, uTop, pow(d.y, 0.55)) : mix(uMid, uLow, smoothstep(0.0, -0.35, d.y));
        float sd = max(dot(d, uSunDir), 0.0);
        c += uSunCol * uSun * (pow(sd, 8.0) * 0.35 + pow(sd, 60.0) * 0.5);                // glow round the sun
        c = mix(c, vec3(1.0, 0.97, 0.88), uSun * smoothstep(0.9993, 0.9996, sd));         // sun disc
        float md = dot(d, uMoonDir);
        c = mix(c, vec3(0.92, 0.93, 1.0), uMoon * smoothstep(0.9990, 0.9993, md));        // moon disc
        c += vec3(0.5, 0.6, 0.9) * uMoon * pow(max(md, 0.0), 200.0) * 0.6;
        vec3 g = floor(d * 260.0); float st = step(0.9975, h(g)) * (0.6 + 0.4 * sin(uT * 2.0 + h(g + 3.0) * 30.0));
        c += st * uStars * smoothstep(0.0, 0.2, d.y);
        gl_FragColor = vec4(c, 1.0);
      }`}));
  scene.add(sky);

  // ---------------------------------------------------------------- lights
  const hemi = new THREE.HemisphereLight(0xffe2c4, 0x4a5a7a, 1.3); scene.add(hemi);
  const key = new THREE.DirectionalLight(0xffc89a, 3.2);
  key.castShadow = true; key.shadow.mapSize.set(2048, 2048); key.shadow.bias = -0.0005;
  Object.assign(key.shadow.camera, {left: -12, right: 12, top: 12, bottom: -12, near: 1, far: 80});
  scene.add(key, key.target);

  const island = new THREE.Group(); scene.add(island);
  const std = (color, o = {}) => new THREE.MeshStandardMaterial({color, roughness: 0.85, ...o});
  const add = (geo, mat, x = 0, y = 0, z = 0, parent = island) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); m.castShadow = m.receiveShadow = true; parent.add(m); return m; };

  // ---------------------------------------------------------------- the island rock: an upside-down cone, roughened, with strata
  {
    const g = new THREE.ConeGeometry(6.2, 9, 48, 16); g.rotateX(Math.PI); g.translate(0, -4.5, 0);
    const p = g.attributes.position, col = [];
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), y = p.getY(i), z = p.getZ(i), a = Math.atan2(z, x);
      const k = 1 + 0.16 * Math.sin(a * 5 + y * 1.3) + 0.08 * Math.sin(a * 13 - y * 2.1) + 0.05 * Math.sin(y * 4.7);
      if (y < -0.2) { p.setX(i, x * k); p.setZ(i, z * k); }
      const band = 0.5 + 0.5 * Math.sin(y * 3.1 + Math.sin(a * 3) * 0.6);
      const c = new THREE.Color(0x8a6450).lerp(new THREE.Color(0x5e4234), band * 0.55).lerp(new THREE.Color(0x3a2a22), Math.min(1, -y / 9) * 0.5);
      col.push(c.r, c.g, c.b);
    }
    g.setAttribute('color', new THREE.Float32BufferAttribute(col, 3));
    g.computeVertexNormals();
    add(g, std(0xffffff, {flatShading: true, vertexColors: true}));
    add(new THREE.CylinderGeometry(6.35, 6.1, 0.7, 48), std(0x6f9a4a), 0, -0.3, 0);
    // hanging roots under the rim
    for (let i = 0; i < 26; i++) {
      const a = R() * Math.PI * 2, r = 5.4 + R() * 0.7, len = 0.8 + R() * 2.2;
      const root = add(new THREE.CylinderGeometry(0.02, 0.05, len, 5), std(0x4a3a22), Math.cos(a) * r, -0.6 - len / 2, Math.sin(a) * r);
      root.rotation.z = (R() - 0.5) * 0.3;
    }
  }

  // ---------------------------------------------------------------- temple: stepped plinth, sanctum, pillared porch, curved shikhara, kalash, flag
  const stone = std(0xe9d2b0), dark = std(0xb98e6a), goldM = std(0xd9a23a, {metalness: 0.8, roughness: 0.3});
  [[5, 0.35, 4.2], [4.2, 0.35, 3.5], [3.5, 0.35, 2.9]].forEach(([w, h, d], i) => add(new THREE.BoxGeometry(w, h, d), i % 2 ? dark : stone, 0, 0.17 + i * 0.35, 0));
  for (let i = 0; i < 4; i++) add(new THREE.BoxGeometry(1.2, 0.12, 0.35), stone, 0, 0.06 + i * 0.12 + 0.05, 2.25 - i * 0.18);   // front steps
  add(new THREE.BoxGeometry(2.4, 2.0, 2.2), stone, 0, 2.05, -0.2);
  for (const x of [-1.05, -0.35, 0.35, 1.05]) {
    add(new THREE.CylinderGeometry(0.11, 0.13, 1.5, 12), stone, x, 1.8, 1.2);
    add(new THREE.BoxGeometry(0.32, 0.12, 0.32), dark, x, 1.1, 1.2);
    add(new THREE.BoxGeometry(0.3, 0.1, 0.3), dark, x, 2.55, 1.2);
  }
  add(new THREE.BoxGeometry(2.6, 0.22, 0.9), dark, 0, 2.62, 1.05);
  add(new THREE.BoxGeometry(2.2, 0.18, 0.7), stone, 0, 2.8, 1.0);
  const doorMat = new THREE.MeshStandardMaterial({color: 0x3a2418, emissive: 0xffa040, emissiveIntensity: 0});
  add(new THREE.BoxGeometry(0.7, 1.1, 0.05), doorMat, 0, 1.6, 0.92);
  {
    const pts = [];
    for (let i = 0; i <= 24; i++) { const t = i / 24; pts.push(new THREE.Vector2(1.35 * Math.pow(1 - t, 0.62) + 0.06, 3.05 + t * 3.4)); }
    add(new THREE.LatheGeometry(pts, 8), std(0xf0d8b4, {flatShading: true}), 0, 0, -0.2);
    for (let i = 0; i < 6; i++) add(new THREE.TorusGeometry(1.32 * Math.pow(1 - i / 7, 0.62) + 0.06, 0.05, 6, 8), dark, 0, 3.15 + i * 0.5, -0.2).rotation.x = Math.PI / 2;
    add(new THREE.CylinderGeometry(0.42, 0.3, 0.12, 16), dark, 0, 6.5, -0.2);
    add(new THREE.SphereGeometry(0.28, 16, 12), goldM, 0, 6.72, -0.2);
    add(new THREE.ConeGeometry(0.12, 0.45, 12), goldM, 0, 7.1, -0.2);
    add(new THREE.CylinderGeometry(0.02, 0.02, 1.4, 6), std(0x553322), 0.15, 7.3, -0.2);
  }
  const flag = add(new THREE.PlaneGeometry(0.8, 0.45, 10, 2), std(0xff7a1a, {side: THREE.DoubleSide}), 0.57, 7.75, -0.2);

  // ---------------------------------------------------------------- lamps (diyas) round the plinth: they glow at dusk and night
  const flameMat = new THREE.MeshBasicMaterial({color: 0xffb040});
  const glowTex = (() => { const c = document.createElement('canvas'); c.width = c.height = 64; const x = c.getContext('2d'); const g = x.createRadialGradient(32, 32, 0, 32, 32, 32); g.addColorStop(0, 'rgba(255,200,120,1)'); g.addColorStop(0.35, 'rgba(255,150,60,0.45)'); g.addColorStop(1, 'rgba(255,120,40,0)'); x.fillStyle = g; x.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c); })();
  const glows = [], flames = [];
  const lampSpots = [];
  for (let i = 0; i < 7; i++) lampSpots.push([-2.3 + i * 0.77, 0.36, 2.0]);
  for (let i = 0; i < 4; i++) lampSpots.push([-2.4, 0.36, 1.2 - i * 0.9], [2.4, 0.36, 1.2 - i * 0.9]);
  for (const [x, y, z] of lampSpots) {
    add(new THREE.CylinderGeometry(0.07, 0.05, 0.05, 10), std(0x9a4a22), x, y, z);
    const f = add(new THREE.SphereGeometry(0.035, 8, 6), flameMat, x, y + 0.07, z); f.castShadow = false; flames.push(f);
    const g = new THREE.Sprite(new THREE.SpriteMaterial({map: glowTex, blending: THREE.AdditiveBlending, depthWrite: false, transparent: true}));
    g.position.set(x, y + 0.08, z); g.scale.setScalar(0.55); island.add(g); glows.push(g);
  }
  const doorLight = new THREE.PointLight(0xffa050, 0, 7, 1.6); doorLight.position.set(0, 1.4, 1.6); island.add(doorLight);
  const porchLight = new THREE.PointLight(0xffb060, 0, 6, 1.8); porchLight.position.set(0, 0.8, 2.3); island.add(porchLight);

  // ---------------------------------------------------------------- trees and flowering bushes
  for (let i = 0; i < 16; i++) {
    const a = i / 16 * Math.PI * 2 + 0.3, r = 4.3 + (i % 3) * 0.55, x = Math.cos(a) * r, z = Math.sin(a) * r;
    if (z > 2.0 && Math.abs(x) < 2.2) continue;
    if (Math.hypot(x - 3.4, z - 2.4) < 1.5) continue;
    const h = 0.9 + R();
    add(new THREE.CylinderGeometry(0.07, 0.1, h, 6), std(0x5a3a22), x, h / 2, z);
    add(new THREE.IcosahedronGeometry(0.55 + R() * 0.35, 0), std(i % 3 ? 0x4f8a3a : 0xe07a9a, {flatShading: true}), x, h + 0.35, z);
  }
  for (let i = 0; i < 40; i++) {                                    // little flowers in the grass
    const a = R() * Math.PI * 2, r = 2.8 + R() * 3.1;
    add(new THREE.SphereGeometry(0.06, 6, 4), std([0xffd23a, 0xff6a8a, 0xffffff][i % 3]), Math.cos(a) * r, 0.08, Math.sin(a) * r).castShadow = false;
  }

  // ---------------------------------------------------------------- pond, stream to the edge, and the waterfall
  const waterM = std(0x5fb6d6, {roughness: 0.08, metalness: 0.3});
  add(new THREE.CylinderGeometry(1.1, 1.1, 0.08, 32), waterM, 3.4, 0.03, 2.4);
  const stream = add(new THREE.BoxGeometry(2.4, 0.06, 0.35), waterM, 4.75, 0.03, 3.25); stream.rotation.y = -0.6;
  const FALL = 2600, fallGeo = new THREE.BufferGeometry(), fallPos = new Float32Array(FALL * 3), fallSeed = new Float32Array(FALL);
  for (let i = 0; i < FALL; i++) fallSeed[i] = R();
  fallGeo.setAttribute('position', new THREE.BufferAttribute(fallPos, 3));
  const fall = new THREE.Points(fallGeo, new THREE.PointsMaterial({color: 0xe4f6ff, size: 0.11, transparent: true, opacity: 0.8, depthWrite: false}));
  fall.frustumCulled = false; island.add(fall);
  const FALL_A = 0.6, FALL_R = 5.85;                                   // where the stream pours off the rim

  // ---------------------------------------------------------------- clouds (around and a sea of cloud below) and orbiting rocks
  const cloudM = std(0xffffff, {roughness: 1});
  const clouds = [];
  const puff = (r, y, a, sp, size) => {
    const g = new THREE.Group();
    for (let j = 0; j < 5; j++) add(new THREE.SphereGeometry(size * (1.2 + R() * 1.3), 16, 12), cloudM, j * 1.4 * size - 2.8 * size, R() * 0.6, R() * 1.2, g);
    g.userData = {r, a, y, s: sp}; scene.add(g); clouds.push(g);
  };
  for (let i = 0; i < 9; i++) puff(13 + (i % 3) * 4, -6 - (i % 4) * 2.2, i / 9 * Math.PI * 2 + 0.35, 0.03 + (i % 3) * 0.012, 1);
  for (let i = 0; i < 14; i++) puff(16 + R() * 26, -17 - R() * 3, R() * Math.PI * 2, 0.008, 2.6);
  const rocks = [];
  for (let i = 0; i < 9; i++) {
    const m = add(new THREE.DodecahedronGeometry(0.35 + R() * 0.5, 0), std(0x7a5644, {flatShading: true}), 0, 0, 0, scene);
    m.userData = {r: 8 + R() * 3, a: R() * 6.3, y: -2 - R() * 6, s: 0.15 + R() * 0.2};
    rocks.push(m);
  }

  // ---------------------------------------------------------------- birds (day) and fireflies (night)
  const birds = new THREE.Group(); scene.add(birds);
  const birdM = new THREE.MeshBasicMaterial({color: 0x222228, side: THREE.DoubleSide, transparent: true});
  const birdList = [];
  for (let i = 0; i < 9; i++) {
    const g = new THREE.Group();
    for (const sgn of [-1, 1]) { const w = new THREE.Mesh(new THREE.PlaneGeometry(0.45, 0.12), birdM); w.position.x = sgn * 0.22; g.add(w); }
    g.userData = {o: new THREE.Vector3((i % 3) * 0.9 - (i % 2) * 0.4, Math.floor(i / 3) * 0.6, (i % 3) * 0.8), ph: R() * 6};
    birds.add(g); birdList.push(g);
  }
  const FF = 140, ffPos = new Float32Array(FF * 3), ffBase = [];
  for (let i = 0; i < FF; i++) { const a = R() * Math.PI * 2, r = 2.8 + R() * 3.3; ffBase.push([Math.cos(a) * r, 0.3 + R() * 1.5, Math.sin(a) * r, R() * 10]); }
  const ffGeo = new THREE.BufferGeometry(); ffGeo.setAttribute('position', new THREE.BufferAttribute(ffPos, 3));
  const flies = new THREE.Points(ffGeo, new THREE.PointsMaterial({color: 0xd8ff7a, size: 0.09, transparent: true, opacity: 0, blending: THREE.AdditiveBlending, depthWrite: false}));
  flies.frustumCulled = false; island.add(flies);

  // ---------------------------------------------------------------- per-frame update
  function update(t, L) {
    // the look (time of day)
    skyU.uTop.value.copy(L.top); skyU.uMid.value.copy(L.mid); skyU.uLow.value.copy(L.low);
    skyU.uSunDir.value.copy(L.keyDir); skyU.uSunCol.value.copy(L.key); skyU.uSun.value = L.sun;
    skyU.uMoon.value = L.moon; skyU.uStars.value = L.stars; skyU.uT.value = t;
    scene.fog.color.copy(L.fog);
    hemi.color.copy(L.hemiSky); hemi.groundColor.copy(L.hemiGround); hemi.intensity = L.hemi;
    key.color.copy(L.key); key.intensity = L.keyI;
    key.position.copy(L.keyDir).multiplyScalar(30).add(island.position); key.target.position.copy(island.position);
    cloudM.color.copy(L.clouds);
    const lamp = L.lamps;
    for (let i = 0; i < flames.length; i++) {
      const f = 0.85 + 0.15 * Math.sin(t * 13 + i * 1.7) * Math.sin(t * 7.3 + i);
      flames[i].visible = lamp > 0.05; flames[i].scale.setScalar(0.8 + 0.4 * f);
      glows[i].material.opacity = lamp * f; glows[i].scale.setScalar(0.5 + 0.25 * f);
    }
    doorMat.emissiveIntensity = lamp * 1.4;
    doorLight.intensity = lamp * 6 * (0.9 + 0.1 * Math.sin(t * 11));
    porchLight.intensity = lamp * 3;
    flies.material.opacity = Math.max(0, L.stars - 0.2) * 1.1;
    birdM.opacity = Math.max(0, 1 - L.stars * 3 - L.lamps * 1.2);

    // motion
    island.position.y = Math.sin(t * 0.6) * 0.35;
    island.rotation.z = Math.sin(t * 0.4) * 0.015;
    const fp = flag.geometry.attributes.position;
    for (let i = 0; i < fp.count; i++) { const x = fp.getX(i); fp.setZ(i, Math.sin(x * 6 - t * 6) * 0.07 * (x + 0.4)); }
    fp.needsUpdate = true; flag.geometry.computeVertexNormals();
    for (let i = 0; i < FALL; i++) {
      const q = (fallSeed[i] + t * 0.42) % 1, a = FALL_A + (fallSeed[(i * 13) % FALL] - 0.5) * 0.06, out = FALL_R + q * 1.3 + q * q * 0.6;
      fallPos[i * 3] = Math.cos(a) * out; fallPos[i * 3 + 1] = -q * q * 16 - 0.05; fallPos[i * 3 + 2] = Math.sin(a) * out + (fallSeed[(i * 7) % FALL] - 0.5) * 0.3 * (1 + q * 3);
    }
    fallGeo.attributes.position.needsUpdate = true;
    for (const c of clouds) { const u = c.userData; c.position.set(Math.cos(u.a + t * u.s) * u.r, u.y + Math.sin(t * 0.3 + u.r) * 0.4, Math.sin(u.a + t * u.s) * u.r); }
    for (const m of rocks) { const u = m.userData, a = u.a + t * u.s; m.position.set(Math.cos(a) * u.r, u.y + Math.sin(t + u.r) * 0.3 + island.position.y, Math.sin(a) * u.r); m.rotation.set(t * 0.3 + u.r, t * 0.2, 0); }
    const bx = ((t * 1.8) % 60) - 30;
    birdList.forEach((b, i) => {
      const u = b.userData; b.position.set(bx + u.o.x, 9 + u.o.y + Math.sin(t * 0.6 + i) * 0.3, -6 + u.o.z);
      const flap = Math.sin(t * 9 + u.ph) * 0.5; b.children[0].rotation.z = flap; b.children[1].rotation.z = -flap;
    });
    for (let i = 0; i < FF; i++) { const [x, y, z, ph] = ffBase[i]; ffPos.set([x + Math.sin(t * 0.5 + ph) * 0.4, y + Math.sin(t * 0.8 + ph * 2) * 0.3, z + Math.cos(t * 0.6 + ph) * 0.4], i * 3); }
    ffGeo.attributes.position.needsUpdate = true;
  }

  return {island, key, update, landmarks: {
    temple: new THREE.Vector3(0, 2.2, 0), door: new THREE.Vector3(0, 1.6, 0.92), kalash: new THREE.Vector3(0, 6.9, -0.2),
    flag: new THREE.Vector3(0.57, 7.75, -0.2), fallTop: new THREE.Vector3(Math.cos(FALL_A) * FALL_R, 0, Math.sin(FALL_A) * FALL_R),
  }};
}

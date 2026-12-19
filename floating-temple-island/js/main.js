// Floating Temple Island: renderer, camera modes, time-of-day controls, Reel frame and recording.
import * as THREE from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import {buildWorld} from './world.js';
import {blend, ORDER} from './time.js';
import * as cinema from './cinema.js';

const $ = id => document.getElementById(id);
const stage = $('stage');
const renderer = new THREE.WebGLRenderer({antialias: true});
renderer.shadowMap.enabled = true;
renderer.shadowMap.type = THREE.PCFSoftShadowMap;
renderer.toneMapping = THREE.ACESFilmicToneMapping;
stage.appendChild(renderer.domElement);

const scene = new THREE.Scene();
const camera = new THREE.PerspectiveCamera(45, 1, 0.1, 600);
const world = buildWorld(scene);
const controls = new OrbitControls(camera, renderer.domElement);
controls.enableDamping = true; controls.minDistance = 4; controls.maxDistance = 70; controls.target.set(0, 1.5, 0);
controls.enabled = false;

// ------------------------------------------------------------------ state
let mode = 'cinema';                 // 'cinema' | 'orbit' | 'free'
let tod = 2, todTarget = 2, cycle = false;
let reel = false, orbitAng = 0.4, clockT = 0, cineT = 0, paused = false;

// ------------------------------------------------------------------ sizing (full window, or an exact 1080x1920 Reel frame)
function resize() {
  if (reel) { renderer.setPixelRatio(1); renderer.setSize(1080, 1920, false); camera.aspect = 1080 / 1920; }
  else { renderer.setPixelRatio(Math.min(devicePixelRatio, 2)); renderer.setSize(stage.clientWidth, stage.clientHeight); camera.aspect = stage.clientWidth / stage.clientHeight; }
  stage.classList.toggle('reel', reel);
  camera.updateProjectionMatrix();
}
new ResizeObserver(resize).observe(stage);

// ------------------------------------------------------------------ one frame
function frame(t, dt) {
  let look;
  if (mode === 'cinema') {
    const s = cinema.sample(cineT);
    camera.position.copy(s.pos); camera.lookAt(s.look);
    camera.fov = s.fov * (camera.aspect > 1 ? 0.78 : 1); camera.updateProjectionMatrix();
    tod = s.tod;
    $('shot').textContent = `${s.shot + 1}/${cinema.SHOTS.length} · ${s.name}`;
  } else {
    if (cycle) todTarget = (todTarget + dt * 0.08) % 4;
    let d = todTarget - tod; if (d > 2) d -= 4; if (d < -2) d += 4;
    tod = (tod + d * Math.min(1, dt * 2.5) + 4) % 4;
    if (mode === 'orbit') {
      orbitAng += dt * 0.08;
      const R = camera.aspect < 0.8 ? 30 : 22;
      camera.position.set(Math.sin(orbitAng) * R, 5 + Math.sin(t * 0.2) * 1.2, Math.cos(orbitAng) * R);
      camera.lookAt(0, 1.5, 0);
      camera.fov = camera.aspect < 0.8 ? 60 : 45; camera.updateProjectionMatrix();
    } else controls.update();
  }
  const L = blend(tod);
  renderer.toneMappingExposure = L.exposure;
  world.update(t, L);
  renderer.render(scene, camera);
  const names = ['Dawn', 'Day', 'Sunset', 'Night'];
  $('tod').textContent = names[Math.round(tod) % 4];
}

const clock = new THREE.Clock();
function loop() {
  const dt = Math.min(clock.getDelta(), 0.05);
  if (!paused) { clockT += dt; cineT += dt; }
  frame(clockT, paused ? 0 : dt);
  if (rec && cineT >= cinema.DURATION) stopRec();
}

// ------------------------------------------------------------------ controls
const setPressed = (sel, on) => document.querySelectorAll(sel).forEach(b => b.setAttribute('aria-pressed', on(b)));
function setMode(m) {
  mode = m; controls.enabled = m === 'free';
  if (m === 'free') { controls.target.set(0, 1.5, 0); }
  if (m === 'cinema') cineT = 0;
  setPressed('[data-mode]', b => b.dataset.mode === m);
  $('shot').hidden = m !== 'cinema';
  $('todRow').classList.toggle('dim', m === 'cinema');
}
document.querySelectorAll('[data-mode]').forEach(b => b.onclick = () => setMode(b.dataset.mode));
document.querySelectorAll('[data-tod]').forEach(b => b.onclick = () => {
  cycle = false; todTarget = ORDER.indexOf(b.dataset.tod); if (mode === 'cinema') setMode('orbit');
  setPressed('[data-tod]', x => x === b); $('cycle').setAttribute('aria-pressed', false);
});
$('cycle').onclick = e => { cycle = !cycle; e.currentTarget.setAttribute('aria-pressed', cycle); if (cycle) setPressed('[data-tod]', () => false); if (mode === 'cinema') setMode('orbit'); };
$('reel').onclick = e => { reel = !reel; e.currentTarget.setAttribute('aria-pressed', reel); resize(); };
$('pause').onclick = e => { paused = !paused; e.currentTarget.textContent = paused ? 'Play' : 'Pause'; };
addEventListener('keydown', e => {
  if (e.target.tagName === 'BUTTON' && e.key === ' ') return;
  if (e.key === ' ') { e.preventDefault(); $('pause').click(); }
  if (e.key === '1') setMode('cinema'); if (e.key === '2') setMode('orbit'); if (e.key === '3') setMode('free');
});

// ------------------------------------------------------------------ recording the cinematic Reel in the browser
let rec = null, chunks = [], downloads = null;
(async () => { try { downloads = await window.claude?.use?.('downloads'); } catch { downloads = null; } })();
async function save(blob, name) {
  if (downloads) { try { await downloads.save({filename: name, data: blob}); return; } catch (e) { if (e?.code === 'declined') return; } }
  const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = name; a.click();
}
function startRec() {
  if (!reel) $('reel').click();
  setMode('cinema'); paused = false; $('pause').textContent = 'Pause';
  const types = ['video/mp4;codecs=avc1', 'video/webm;codecs=vp9', 'video/webm'];
  const type = types.find(x => MediaRecorder.isTypeSupported(x)) || '';
  chunks = []; rec = new MediaRecorder(renderer.domElement.captureStream(30), {mimeType: type, videoBitsPerSecond: 14e6});
  rec.ondataavailable = e => e.data.size && chunks.push(e.data);
  rec.onstop = () => { save(new Blob(chunks, {type: type || 'video/webm'}), `floating-temple-island.${type.includes('mp4') ? 'mp4' : 'webm'}`); $('rec').textContent = 'Record Reel'; rec = null; };
  rec.start(250); $('rec').textContent = 'Recording… (tap to stop)';
}
function stopRec() { if (rec && rec.state !== 'inactive') rec.stop(); }
$('rec').onclick = () => rec ? stopRec() : startRec();
if (!window.MediaRecorder || !renderer.domElement.captureStream) $('rec').hidden = true;

// ------------------------------------------------------------------ deterministic film API (used to render the MP4 frame by frame: ?film)
if (new URLSearchParams(location.search).has('film')) {
  document.body.classList.add('film');
  reel = true; resize(); setMode('cinema');
  renderer.shadowMap.autoUpdate = true;
  window.film = {
    duration: cinema.DURATION,
    shots: cinema.SHOTS.map(s => ({name: s.name, dur: s.dur})),
    render(t) { cineT = t; frame(t, 1 / 30); return renderer.domElement.toDataURL('image/jpeg', 0.93); },
  };
} else {
  setMode('cinema');
  renderer.setAnimationLoop(loop);
}
resize();

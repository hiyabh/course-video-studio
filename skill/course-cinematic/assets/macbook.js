// 3D MacBook for every screenshot beat. Injected as a module; __SHOTS__ is replaced by the plan.
// Each shot: {id, t0, t1, img, marks:[{t, box:[x%,y%,w%,h%], label}]}. Seek-safe: everything derives from time.
import * as THREE from "three";
import { GLTFLoader } from "three/addons/loaders/GLTFLoader.js";
import { RoomEnvironment } from "three/addons/environments/RoomEnvironment.js";

const SHOTS = __SHOTS__;
const TW = 1548, TH = 1000;                  // MacBook 16 screen aspect 1.548
const ACCENT = "#EE9A70", INK = "#1a1410";
const WIDE = [[0, 11, -0.65], [1.7, 6.8, -0.18]];   // entrance keyframes: [offset s, distance, yaw]
const PUSH_D = 2.5, PILL_GAP = 22;

const canvas = document.getElementById("mb");
const renderer = new THREE.WebGLRenderer({ canvas, alpha: true, antialias: true });
renderer.setSize(1920, 1080, false); renderer.setPixelRatio(1);
renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.outputColorSpace = THREE.SRGBColorSpace;
const scene = new THREE.Scene();
scene.environment = new THREE.PMREMGenerator(renderer).fromScene(new RoomEnvironment(), 0.04).texture;
scene.add(new THREE.HemisphereLight(0xffffff, 0x334455, 0.6));
const key = new THREE.DirectionalLight(0xffffff, 1.4); key.position.set(3, 6, 5); scene.add(key);
const camera = new THREE.PerspectiveCamera(30, 1920 / 1080, 0.05, 200);
const tc = document.createElement("canvas"); tc.width = TW; tc.height = TH;
const ctx = tc.getContext("2d");
const tex = new THREE.CanvasTexture(tc); tex.flipY = false; tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 8;
let P = null, N = null;

function fit(shot) {                          // contain: never crop a marked area away
  const s = Math.min(TW / shot.im.width, TH / shot.im.height);
  const w = shot.im.width * s, h = shot.im.height * s;
  return { s, w, h, x: (TW - w) / 2, y: (TH - h) / 2 };
}

function markRect(shot, m) {
  const f = fit(shot);
  return { x: f.x + m.box[0] / 100 * f.w, y: f.y + m.box[1] / 100 * f.h, w: m.box[2] / 100 * f.w, h: m.box[3] / 100 * f.h };
}

function pillRect(r, label) {
  ctx.font = "700 40px Rubik";
  const w = label ? ctx.measureText(label).width + 48 : 0;
  const left = r.x + r.w / 2 > TW * 0.45;     // pill goes on the side with room
  return { x: left ? r.x - w - PILL_GAP : r.x + r.w + PILL_GAP, y: r.y + r.h / 2 - 34, w, h: 68 };
}

function drawMark(shot, m, alpha) {
  const r = markRect(shot, m), f = fit(shot);
  ctx.save(); ctx.globalAlpha = alpha;
  ctx.fillStyle = "rgba(10,12,20,0.35)"; ctx.fillRect(0, 0, TW, TH);
  ctx.drawImage(shot.im, (r.x - f.x) / f.s, (r.y - f.y) / f.s, r.w / f.s, r.h / f.s, r.x, r.y, r.w, r.h);
  ctx.lineWidth = 6; ctx.strokeStyle = ACCENT; ctx.shadowColor = ACCENT; ctx.shadowBlur = 26;
  ctx.beginPath(); ctx.roundRect(r.x - 4, r.y - 4, r.w + 8, r.h + 8, 12); ctx.stroke();
  if (m.label) {
    const p = pillRect(r, m.label);
    ctx.shadowBlur = 0; ctx.fillStyle = ACCENT; ctx.beginPath(); ctx.roundRect(p.x, p.y, p.w, p.h, 34); ctx.fill();
    ctx.font = "700 40px Rubik"; ctx.direction = "rtl"; ctx.textBaseline = "middle"; ctx.fillStyle = INK;
    ctx.fillText(m.label, p.x + p.w - 24, p.y + p.h / 2);
  }
  ctx.restore();
}

function drawScreen(shot, time) {
  const f = fit(shot);
  ctx.fillStyle = shot.edge; ctx.fillRect(0, 0, TW, TH);
  ctx.drawImage(shot.im, f.x, f.y, f.w, f.h);
  let k = -1; shot.marks.forEach((m, i) => { if (time >= m.t) k = i; });
  if (k >= 0) drawMark(shot, shot.marks[k], Math.min(1, (time - shot.marks[k].t) / 0.35));
}

function uvPoint(u, v) { return P.o.clone().addScaledVector(P.u, u).addScaledVector(P.v, v); }

function measureScreen(mesh) {
  mesh.updateWorldMatrix(true, false);
  const pos = mesh.geometry.attributes.position, uv = mesh.geometry.attributes.uv;
  let a = 0, b = 0, c = 0;
  for (let i = 0; i < uv.count; i++) {
    const u = uv.getX(i), v = uv.getY(i);
    if (u + v < uv.getX(a) + uv.getY(a)) a = i;
    if (u - v > uv.getX(b) - uv.getY(b)) b = i;
    if (v - u > uv.getY(c) - uv.getX(c)) c = i;
  }
  const w = (i) => new THREE.Vector3().fromBufferAttribute(pos, i).applyMatrix4(mesh.matrixWorld);
  const o = w(a);
  P = { o, u: w(b).sub(o), v: w(c).sub(o) };
  N = new THREE.Vector3().crossVectors(P.u, P.v).normalize();
  if (N.z < 0) N.negate();
}

function markTarget(shot, m) {                // aim between the box and its pill
  const r = markRect(shot, m), p = pillRect(r, m.label);
  const cx = m.label ? (Math.min(r.x, p.x) + Math.max(r.x + r.w, p.x + p.w)) / 2 : r.x + r.w / 2;
  return uvPoint(cx / TW, (r.y + r.h / 2) / TH);
}

function keyframes(shot) {
  const C = uvPoint(0.5, 0.62), kf = WIDE.map(([dt, d, yaw]) => [shot.t0 + dt, C, d, yaw]);
  let last = kf[kf.length - 1];
  shot.marks.forEach((m, i) => {
    const yaw = 0.16 - i * 0.02, T = markTarget(shot, m);
    kf.push([Math.max(m.t - 0.2, last[0] + 0.1), last[1], last[2], last[3]]);
    last = [Math.max(m.t + 0.7, last[0] + 0.2), T, PUSH_D, yaw];
    kf.push(last);
  });
  kf.push([Math.max(shot.t1, last[0] + 0.1), last[1], last[2] * 1.12, last[3]]);
  return kf;
}

const ease = (x) => x * x * (3 - 2 * x);
function cameraAt(kf, time) {
  let i = 0; while (i < kf.length - 2 && time > kf[i + 1][0]) i++;
  const [ta, A, da, ya] = kf[i], [tb, B, db, yb] = kf[i + 1];
  const p = ease(Math.min(1, Math.max(0, (time - ta) / (tb - ta))));
  const target = A.clone().lerp(B, p), dir = N.clone().applyAxisAngle(new THREE.Vector3(0, 1, 0), ya + (yb - ya) * p);
  camera.position.copy(target).addScaledVector(dir, da + (db - da) * p);
  camera.lookAt(target);
}

function renderAt(time) {
  if (!P) return;
  const shot = SHOTS.find((s) => time >= s.t0 - 0.1 && time <= s.t1 + 0.1);
  if (!shot) return;
  drawScreen(shot, time); tex.needsUpdate = true;
  cameraAt(shot.kf, time); renderer.render(scene, camera);
}

function loadImage(shot) {
  return new Promise((res, rej) => {
    const im = new Image();
    im.onload = () => {
      const c = document.createElement("canvas"); c.width = c.height = 1;
      const g = c.getContext("2d"); g.drawImage(im, 0, 0, 1, 1, 0, 0, 1, 1);
      const [r, gg, b] = g.getImageData(0, 0, 1, 1).data;
      shot.im = im; shot.edge = `rgb(${r},${gg},${b})`; res();
    };
    im.onerror = () => rej(new Error("screenshot failed to load: " + shot.img));
    im.src = shot.img;
  });
}

async function build() {
  const [gltf] = await Promise.all([new GLTFLoader().loadAsync("assets/macbook-pro-16.glb"),
    ...SHOTS.map(loadImage), document.fonts.load("700 40px Rubik")]);
  gltf.scene.traverse((o) => {
    if (!o.isMesh || !o.material) return;
    if (/screen/i.test(o.material.name || "")) { o.material = new THREE.MeshBasicMaterial({ map: tex, toneMapped: false }); measureScreen(o); }
    else o.material.anisotropy = 0;           // anisotropy speckles the aluminium
  });
  scene.add(gltf.scene);
  SHOTS.forEach((s) => { s.kf = keyframes(s); });
  renderAt(window.__hfThreeTime || 0);
}
window.__hf = window.__hf || {}; window.__hf.buildReady = window.__hf.buildReady || {};
window.__hf.buildReady["macbook-shots"] = build();
window.addEventListener("hf-seek", (e) => renderAt(e.detail.time));

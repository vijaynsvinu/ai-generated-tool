// Shared stage for every three-scene grammar. Everything is a pure function of the frame (no clock, seeded rng only).
import * as THREE from "three";

export const rng = (seed) => () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
export const smooth = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
export const lerp = (a, b, t) => a + (b - a) * t;

export function labelSprite(lines, { color = "#ffffff", accent = "#f2c14e", px = 64 } = {}) {
  const c = document.createElement("canvas"); c.width = 768; c.height = 256; const g = c.getContext("2d");
  g.textAlign = "center"; g.textBaseline = "middle";
  g.font = `${px}px Georgia, serif`; g.fillStyle = color; g.fillText(lines[0], 384, 90);
  if (lines[1]) { g.font = `bold ${px * 1.15}px Georgia, serif`; g.fillStyle = accent; g.fillText(lines[1], 384, 180); }
  const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, transparent: true, depthWrite: false, fog: false }));
  s.scale.set(3, 1, 1); return s;
}

export function createStage(scene) {
  const W = scene.width, H = scene.height, look = scene.look;
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true });
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  renderer.outputColorSpace = THREE.SRGBColorSpace; renderer.toneMapping = THREE.ACESFilmicToneMapping; renderer.toneMappingExposure = 1.05;
  document.body.appendChild(renderer.domElement);
  const sc = new THREE.Scene(); sc.background = new THREE.Color(look.bg); sc.fog = new THREE.FogExp2(look.fog, look.fog_density);
  // perspective camera (a dolly through depth, never a plain zoom). The full frame is rendered; the subject is framed in the top ~66%
  // (above y=1270) by a view offset, and the background bleeds behind the captions.
  const camera = new THREE.PerspectiveCamera(look.fov, W / H, 0.05, 4000);
  camera.setViewOffset(W, H, 0, Math.round(H * look.subject_lift), W, H);
  sc.add(new THREE.HemisphereLight(look.sky, look.ground_light, 0.55));
  const key = new THREE.DirectionalLight(look.key, 2.2); key.position.set(-6, 14, 10); key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048); key.shadow.radius = 5; const sh = key.shadow.camera; sh.left = -40; sh.right = 40; sh.top = 60; sh.bottom = -60; sh.far = 200;
  sc.add(key, key.target);
  const rim = new THREE.DirectionalLight(look.rim, 1.6); rim.position.set(8, 6, -14); sc.add(rim);       // rim light
  return { THREE, scene: sc, camera, renderer, key, look, W, H, render: () => renderer.render(sc, camera) };
}

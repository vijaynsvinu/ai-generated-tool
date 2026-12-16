// 3D size ladder: a lit Earth, then the camera pulls back to reveal the Sun beside it. Template for "how big is X" scenes.
// Pure in the frame: every moving value is set from f; one seeded star field; no clock.
import type { Ctx, Env } from "./core";
import type { Film } from "./film";
import * as THREE from "three";
import { draw3d, memo, rand } from "../three-core/stage";
import { DATA } from "./paperData";
import { sunTexture, earthTexture, cloudTexture, glowSprite } from "./planetKit";

const { fps: FPS, frames: N } = DATA;
const W = 1080, H = 1920;
const ease = (t: number) => (t < 0 ? 0 : t > 1 ? 1 : t * t * (3 - 2 * t));

const build = () => {
  const scene = new THREE.Scene();
  const sun = new THREE.Mesh(new THREE.SphereGeometry(109, 128, 96), new THREE.MeshBasicMaterial({ map: sunTexture() }));
  sun.position.set(-190, 0, -40); scene.add(sun);
  const corona = glowSprite("#ff8a1e", 109 * 4.2, 0.85, 2.6); corona.position.copy(sun.position); scene.add(corona);
  const corona2 = glowSprite("#ffd27a", 109 * 2.6, 0.55, 3.2); corona2.position.copy(sun.position); scene.add(corona2);
  const earth = new THREE.Mesh(new THREE.SphereGeometry(1, 96, 64), new THREE.MeshStandardMaterial({ map: earthTexture(), roughness: 0.75 }));
  const clouds = new THREE.Mesh(new THREE.SphereGeometry(1.02, 96, 64), new THREE.MeshStandardMaterial({ map: cloudTexture(), transparent: true, roughness: 1, depthWrite: false }));
  const air = glowSprite("#4f8fff", 3.4, 0.55, 3.4); air.renderOrder = -1;
  earth.add(clouds); earth.add(air); scene.add(earth);
  const sunLight = new THREE.PointLight("#fff1d6", 9000, 0, 1.2); sunLight.position.copy(sun.position).add(new THREE.Vector3(60, 10, 40)); scene.add(sunLight);
  scene.add(new THREE.AmbientLight("#3b5a9a", 1.6));
  const r = rand(7), pts: number[] = [];
  for (let i = 0; i < 900; i++) pts.push((r() - 0.5) * 2400, (r() - 0.5) * 2400, -400 - r() * 600);
  const geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3));
  scene.add(new THREE.Points(geo, new THREE.PointsMaterial({ color: "#cfd8ff", size: 2.2, sizeAttenuation: false })));
  return { scene, earth, clouds, cam: new THREE.PerspectiveCamera(38, W / H, 0.1, 4000) };
};

const draw = (ctx: Ctx, f: number, env: Env) => {
  const s = memo(env, "sizeLadder3d", build);
  const u = f / Math.max(1, N - 1);
  s.earth.rotation.y = u * 2.2; s.clouds.rotation.y = u * 0.9;
  const k = ease((u - 0.15) / 0.8);                              // hold on Earth, then pull back and drift to reveal the Sun
  const dist = 6 + k * 900, x = k * -105, y = 0.4 + k * 20;
  s.cam.position.set(x * 0.2 + Math.sin(u * 1.4) * 0.3, y, dist); s.cam.lookAt(x, 0, 0);
  s.cam.fov = 38; s.cam.aspect = W / H; s.cam.updateProjectionMatrix();
  draw3d(ctx, env, s.scene, s.cam, { clear: "#05070f", ss: 1 });
};

export const sizeLadder3d: Film = {
  meta: { title: "sizeLadder3d", W, H, fps: FPS, bpm: 60, durationFrames: N, kind: "story",
    checks: { none: { "3d": "planets and a star: nothing held, no character" } } },
  assets: { images: {} },
  shots: [{ id: "ladder", start: 0, end: N, draw }],
};

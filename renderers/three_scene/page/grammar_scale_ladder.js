// scale_ladder: pillars whose height follows a LOG scale (labelled on screen), the camera dollies along the lane and climbs.
import * as THREE from "three";
import { rng, smooth, lerp, labelSprite } from "/engine.js";

export function build(stage, scene) {
  const { look } = stage, P = scene.params, R = rng(P.seed ?? 7);
  const decades = (v) => Math.log10(v) - Math.log10(P.min_value);                   // log scale: height = decades above the smallest value
  const H = (v) => 0.35 + decades(v) * P.unit_per_decade, SP = P.spacing;
  const pill = []; const grp = new THREE.Group(); stage.scene.add(grp);
  const ground = new THREE.Mesh(new THREE.PlaneGeometry(400, 600), new THREE.MeshStandardMaterial({ color: look.floor, roughness: 0.95 }));
  ground.rotation.x = -Math.PI / 2; ground.position.set(0, 0, -SP * P.levels.length / 2); ground.receiveShadow = true; grp.add(ground);
  P.levels.forEach((lv, i) => {
    const h = H(lv.value), z = -i * SP;
    const m = new THREE.Mesh(new THREE.BoxGeometry(1.5, h, 1.5), new THREE.MeshStandardMaterial({ color: new THREE.Color(look.pillar).lerp(new THREE.Color(look.accent), i / (P.levels.length - 1)), roughness: 0.55, metalness: 0.1 }));
    m.position.set((i % 2 ? 1 : -1) * 0.6, h / 2, z); m.castShadow = m.receiveShadow = true; grp.add(m);
    const lab = labelSprite(lv.label, { accent: look.accent }); lab.position.set(m.position.x, h + 1.1, z); grp.add(lab); pill.push({ h, z, x: m.position.x });
  });
  if (P.landmark) {                                                                  // a thin outline rectangle crossing the lane at the landmark's (log) height
    const hl = H(P.landmark.value), w = 7, d = SP * (P.levels.length - 1) + 4, z0 = -SP * (P.levels.length - 1) / 2;
    const pts = [[-w, 0], [w, 0], [w, -d], [-w, -d]].map(([x, z]) => new THREE.Vector3(x, hl, z + 2));
    const L = new THREE.LineLoop(new THREE.BufferGeometry().setFromPoints(pts), new THREE.LineBasicMaterial({ color: look.landmark, fog: false })); grp.add(L);
    const lab = labelSprite(P.landmark.label, { accent: look.landmark }); lab.scale.set(4.5, 1.5, 1); lab.position.set(-w - 2.2, hl + 0.6, 2); grp.add(lab);
  }
  const dust = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ color: look.dust, size: 0.07, transparent: true, opacity: 0.6, fog: true }));   // drifting particles at many depths
  const N = 600, pos = new Float32Array(N * 3), spd = new Float32Array(N);
  for (let k = 0; k < N; k++) { pos[k * 3] = (R() - 0.5) * 26; pos[k * 3 + 1] = R() * (H(P.levels.at(-1).value) + 6); pos[k * 3 + 2] = 8 - R() * (SP * P.levels.length + 22); spd[k] = 0.05 + R() * 0.25; }
  dust.geometry.setAttribute("position", new THREE.BufferAttribute(pos, 3)); grp.add(dust);
  const occ = new THREE.Mesh(new THREE.BoxGeometry(2.2, 1.4, 0.3), new THREE.MeshStandardMaterial({ color: look.occluder, roughness: 0.8 })); stage.scene.add(occ);   // foreground occluder passing the lens

  const top = pill.at(-1); const cam = stage.camera;
  const n = P.levels.length, mid = -SP * (n - 1) / 2;
  return { update(t, dur) {
    const u = smooth(t / dur), lastY = top.h;
    cam.position.set(lerp(5.5, 17, u), lerp(1.8, lastY * 0.5 + 4, u), lerp(9, mid + 36, u));          // dolly along the lane while rising and pulling back
    cam.lookAt(lerp(0, 0, u), lerp(1.2, lastY * 0.5, u), lerp(0, mid, u));
    const a = dust.geometry.attributes.position; for (let k = 0; k < N; k++) a.array[k * 3 + 1] = pos[k * 3 + 1] + Math.sin(t * spd[k] * 6 + k) * 0.25; a.needsUpdate = true;
    const o = smooth(t / 0.9);                                                      // occluder crosses in front of the lens in the first 0.9 s, then is gone
    occ.visible = t < 0.95; occ.position.copy(cam.position).add(new THREE.Vector3(lerp(2.2, -2.6, o), -0.2, -1.4).applyQuaternion(cam.quaternion));
    occ.quaternion.copy(cam.quaternion);
  } };
}

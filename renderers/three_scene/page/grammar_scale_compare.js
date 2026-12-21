// scale_compare: objects at TRUE relative size in one plane (equal distance from the camera, so perspective never distorts the comparison).
// The camera starts close on the smallest pair and pulls back (log-interpolated) until the biggest object fits; labels grow with the distance.
import * as THREE from "three";
import { rng, smooth, lerp, labelSprite } from "/engine.js";

function tex(draw) { const c = document.createElement("canvas"); c.width = 1024; c.height = 512; draw(c.getContext("2d")); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; return t; }
const textures = {
  earth: (R) => tex((g) => { g.fillStyle = "#1f5fa8"; g.fillRect(0, 0, 1024, 512); g.fillStyle = "#3f8f4f";
    for (let k = 0; k < 26; k++) { const x = R() * 1024, y = 80 + R() * 350, r = 20 + R() * 70; g.beginPath(); g.ellipse(x, y, r, r * 0.6, R() * 3, 0, 6.3); g.fill(); }
    g.fillStyle = "#f4f8ff"; g.fillRect(0, 0, 1024, 36); g.fillRect(0, 476, 1024, 36); g.globalAlpha = 0.35; g.fillStyle = "#fff";
    for (let k = 0; k < 40; k++) { g.beginPath(); g.ellipse(R() * 1024, 40 + R() * 430, 40 + R() * 60, 8 + R() * 12, 0, 0, 6.3); g.fill(); } }),
  jupiter: (R) => tex((g) => { const cols = ["#c9a27a", "#e8d5b5", "#a97b57", "#f1e4cc", "#b88a63"]; for (let y = 0; y < 512; y += 6) { g.fillStyle = cols[Math.floor(R() * cols.length)]; g.fillRect(0, y, 1024, 7); }
    g.fillStyle = "#b5522f"; g.beginPath(); g.ellipse(640, 330, 60, 34, 0, 0, 6.3); g.fill(); }),
  sun: (R) => tex((g) => { g.fillStyle = "#ffb12e"; g.fillRect(0, 0, 1024, 512); for (let k = 0; k < 900; k++) { g.fillStyle = `rgba(255,${190 + R() * 60 | 0},${60 + R() * 60 | 0},0.35)`; g.beginPath(); g.arc(R() * 1024, R() * 512, 4 + R() * 14, 0, 6.3); g.fill(); }
    g.fillStyle = "rgba(120,40,0,0.5)"; for (let k = 0; k < 6; k++) { g.beginPath(); g.arc(R() * 1024, 120 + R() * 270, 6 + R() * 12, 0, 6.3); g.fill(); } }),
};

export function build(stage, scene) {
  const { look } = stage, P = scene.params, R = rng(P.seed ?? 5), cam = stage.camera, T = stage.THREE;
  const objs = P.objects.map((o) => {                                                           // {name, radius, label:[line1,line2], kind: earth|jupiter|sun, x, y}
    const mat = o.kind === "sun" ? new THREE.MeshBasicMaterial({ map: textures.sun(R) }) : new THREE.MeshStandardMaterial({ map: textures[o.kind](R), roughness: 0.9 });
    const m = new THREE.Mesh(new THREE.SphereGeometry(o.radius, 96, 64), mat); m.position.set(o.x, o.y, 0); stage.scene.add(m);
    const lab = labelSprite(o.label, { color: o.label_inside ? "#3a1d00" : look.text, accent: o.label_inside ? "#7a1f00" : look.accent }); lab.position.set(o.x, o.y + o.radius, 0); stage.scene.add(lab); return { o, m, lab };
  });
  const sun = P.objects.find((o) => o.kind === "sun");
  if (sun) { const g = document.createElement("canvas"); g.width = g.height = 256; const c = g.getContext("2d"), gr = c.createRadialGradient(128, 128, 60, 128, 128, 128);
    gr.addColorStop(0, "rgba(255,190,70,0.55)"); gr.addColorStop(1, "rgba(255,190,70,0)"); c.fillStyle = gr; c.fillRect(0, 0, 256, 256);
    const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: new THREE.CanvasTexture(g), transparent: true, depthWrite: false })); s.scale.set(sun.radius * 3.0, sun.radius * 3.0, 1); s.position.set(sun.x, sun.y, -1); stage.scene.add(s); }
  const k = Math.tan(look.fov * Math.PI / 360) * 2, h0 = P.view_start, h1 = P.view_end, y0 = P.center_start_y, y1 = P.center_end_y;
  return { update(t, dur) {
    const u = smooth(t / dur), h = h0 * Math.pow(h1 / h0, u), z = h / k;                            // view height grows exponentially: a steady pull-back
    // the centre moves in step with the view HEIGHT, not with time: otherwise a big size ratio leaves the small object behind and the middle of the move is empty
    const cy = lerp(y0, y1, h1 === h0 ? u : (h - h0) / (h1 - h0));
    cam.near = Math.max(0.05, z * 0.005); cam.far = Math.max(4000, z * 4); cam.updateProjectionMatrix();   // star-sized objects put the camera past any fixed far plane
    cam.position.set(Math.sin(u * 1.2) * h * 0.04, cy + h * 0.02, z); cam.lookAt(0, cy, 0);
    objs.forEach(({ o, m, lab }) => { m.rotation.y = t * (o.spin ?? 0.15); lab.scale.set(h * 0.2, h * 0.067, 1); if (o.label_inside) lab.position.set(o.x, o.y, o.radius + 1); else if (o.label_side === "right") lab.position.set(o.x + o.radius + h * 0.13, o.y, 0); else lab.position.set(o.x, o.y + o.radius + h * 0.035, 0); });
  } };
}

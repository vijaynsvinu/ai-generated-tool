// diorama: 7 transparent layers drawn in code (seeded), each a plane at its own depth; a perspective camera pushes in and drifts sideways.
// Near planes move more than far ones (real parallax). Conservative ratios: push 7 units, drift 1.6 units, nothing exposes a card edge.
import * as THREE from "three";

const rng = (seed) => () => { seed |= 0; seed = (seed + 0x6D2B79F5) | 0; let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
  t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t; return ((t ^ (t >>> 14)) >>> 0) / 4294967296; };
const smooth = (x) => { x = Math.min(1, Math.max(0, x)); return x * x * (3 - 2 * x); };
const mix = (a, b, t) => { const A = new THREE.Color(a), B = new THREE.Color(b); return "#" + A.lerp(B, t).getHexString(); };
const CW = 1024, CH = 1820;

function canvas() { const c = document.createElement("canvas"); c.width = CW; c.height = CH; return [c, c.getContext("2d")]; }
function ridge(g, R, base, amp, color, waves) {
  const ph = Array.from({ length: waves }, () => R() * 6.28), fr = Array.from({ length: waves }, (_, k) => (k + 1.3) * (0.9 + R() * 0.8));
  g.fillStyle = color; g.beginPath(); g.moveTo(0, CH);
  for (let x = 0; x <= CW; x += 8) { let y = base; for (let k = 0; k < waves; k++) y += Math.sin(x / CW * fr[k] * 3.1 + ph[k]) * amp / (k + 1); g.lineTo(x, y); }
  g.lineTo(CW, CH); g.closePath(); g.fill();
}
function tree(g, x, y, h, color) { g.fillStyle = color; g.fillRect(x - h * 0.03, y - h * 0.2, h * 0.06, h * 0.2);
  for (let k = 0; k < 4; k++) { const w = h * (0.34 - k * 0.07), yy = y - h * 0.15 - k * h * 0.2; g.beginPath(); g.moveTo(x - w, yy); g.lineTo(x, yy - h * 0.32); g.lineTo(x + w, yy); g.closePath(); g.fill(); } }

export function build(scene) {
  const L = scene.look, P = scene.params, R = rng(P.seed ?? 11), W = scene.width, H = scene.height;
  const renderer = new THREE.WebGLRenderer({ antialias: true, preserveDrawingBuffer: true, alpha: false });
  renderer.setPixelRatio(1); renderer.setSize(W, H); renderer.outputColorSpace = THREE.SRGBColorSpace; document.body.appendChild(renderer.domElement);
  const sc = new THREE.Scene(), cam = new THREE.PerspectiveCamera(L.fov, W / H, 0.1, 400);
  cam.setViewOffset(W, H, 0, Math.round(H * L.subject_lift), W, H);
  const planes = [];
  // depth in front of the start position; atmospheric perspective: colour mixes toward the mist/fog colour the farther a layer is
  const add = (depth, draw, opts = {}) => {
    const [c, g] = canvas(); draw(g); const tex = new THREE.CanvasTexture(c); tex.colorSpace = THREE.SRGBColorSpace;
    const vh = 2 * depth * Math.tan(L.fov * Math.PI / 360) * 1.34, m = new THREE.Mesh(new THREE.PlaneGeometry(vh * W / H, vh), new THREE.MeshBasicMaterial({ map: tex, transparent: true, depthWrite: false, opacity: opts.opacity ?? 1 }));
    m.position.set(0, opts.y ?? 0, -depth); m.renderOrder = -depth; sc.add(m); planes.push(m); return m;
  };
  const f = (d) => Math.min(1, d / 120);
  add(150, (g) => { const gr = g.createLinearGradient(0, 0, 0, CH); gr.addColorStop(0, L.sky_top); gr.addColorStop(0.62, L.sky_bottom); gr.addColorStop(1, L.sky_bottom);
    g.fillStyle = gr; g.fillRect(0, 0, CW, CH); for (let k = 0; k < 120; k++) { g.globalAlpha = 0.2 + R() * 0.7; g.fillStyle = "#fff"; g.fillRect(R() * CW, R() * CH * 0.45, 2, 2); } g.globalAlpha = 1;
    const sun = g.createRadialGradient(CW * 0.62, CH * 0.46, 10, CW * 0.62, CH * 0.46, 330); sun.addColorStop(0, L.glow); sun.addColorStop(1, "rgba(255,208,138,0)"); g.fillStyle = sun; g.fillRect(0, 0, CW, CH); });
  add(110, (g) => ridge(g, R, CH * 0.56, 90, mix(L.far, L.mist, 0.55), 4));
  add(80, (g) => ridge(g, R, CH * 0.62, 110, mix(L.far, L.mist, 0.3), 5));
  const lm = add(64, (g) => {                                                          // a stepped tower on the mid ridge: the landmark, with lit windows
    const cx = CW * 0.62, by = CH * 0.64; g.fillStyle = mix(L.near, L.far, 0.2);
    [[300, 90], [230, 130], [160, 170], [90, 210], [40, 250]].forEach(([w, h], k) => { g.fillRect(cx - w / 2, by - h - k * 6, w, k ? 60 : 230); });
    g.fillStyle = L.accent; for (let k = 0; k < 5; k++) { g.globalAlpha = 0.6 + R() * 0.4; g.fillRect(cx - 14 + (k % 2) * 30 - 15, by - 60 - k * 48, 16, 22); } g.globalAlpha = 1;
    ridge(g, R, CH * 0.655, 40, mix(L.near, L.far, 0.45), 3); });   // the ridge is drawn IN FRONT of the tower so its base is buried, not floating
  add(46, (g) => ridge(g, R, CH * 0.72, 120, mix(L.near, L.far, 0.25), 5));
  add(34, (g) => { const gr = g.createLinearGradient(0, CH * 0.55, 0, CH * 0.85); gr.addColorStop(0, "rgba(0,0,0,0)"); gr.addColorStop(0.5, L.mist + "55"); gr.addColorStop(1, "rgba(0,0,0,0)"); g.fillStyle = gr; g.fillRect(0, CH * 0.55, CW, CH * 0.3); }, { opacity: 0.8 });
  add(22, (g) => { ridge(g, R, CH * 0.8, 70, L.near, 4); for (let k = 0; k < 7; k++) tree(g, 40 + R() * (CW - 80), CH * 0.8 + 40, 260 + R() * 180, L.near); });
  add(13, (g) => { tree(g, 70, CH + 30, 760, L.near); tree(g, CW - 80, CH + 30, 900, L.near); tree(g, CW + 30, CH + 20, 620, L.near); });   // foreground silhouettes framing the scene
  const N = 260, pos = new Float32Array(N * 3), spd = new Float32Array(N);
  for (let k = 0; k < N; k++) { pos[k * 3] = (R() - 0.5) * 30; pos[k * 3 + 1] = (R() - 0.3) * 24; pos[k * 3 + 2] = -(6 + R() * 70); spd[k] = 0.2 + R() * 0.6; }
  const dust = new THREE.Points(new THREE.BufferGeometry(), new THREE.PointsMaterial({ color: L.glow, size: 0.14, transparent: true, opacity: 0.75, depthWrite: false }));
  dust.geometry.setAttribute("position", new THREE.BufferAttribute(pos, 3)); dust.renderOrder = -5; sc.add(dust);
  return {
    render: () => renderer.render(sc, cam),
    update(t, dur) {
      const u = smooth(t / dur);
      cam.position.set(Math.sin(u * Math.PI) * 0.0 + (u - 0.5) * 1.6, 0.2 + u * 0.5, -u * 7);                     // slow push + a small sideways drift, one move
      cam.lookAt(cam.position.x * 0.3, cam.position.y + 1.2, -40);
      const a = dust.geometry.attributes.position; for (let k = 0; k < N; k++) { a.array[k * 3 + 1] = pos[k * 3 + 1] + Math.sin(t * spd[k] * 3 + k) * 0.4; a.array[k * 3] = pos[k * 3] + Math.cos(t * spd[k] * 2 + k) * 0.3; } a.needsUpdate = true;
      lm.material.opacity = 0.92 + 0.08 * Math.sin(t * 3);                                                           // the tower's lit windows breathe
    } };
}

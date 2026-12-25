// Our own flat, outlined characters for visual type stickman-25d, standing inside the 3D sets of the shots director.
// The look is ours: a soft "pebble" head (wider at the jaw), tinted warm skin, oval eyes with a light dot, rosy cheeks, mitten hands, chunky boots.
// Each character is drawn on a 2D canvas every frame (a pure function of the time and the animation tracks) and shown on a card that turns to the camera.
//   world entry: {id, block: "person", at: [x, y, z] (feet), height?: 1.7, skin?, hair?: "tuft"|"bob"|"bald"|"curls"|"bun", hairColor?,
//                 hat?: "none"|"straw"|"bonnet"|"cap"|"tophat"|"crown"|"hood", outfit?: "shirt"|"coat"|"dress"|"apron"|"robe", color?, trim?, flip?, phase?}
//   anim tracks "<id>.<prop>": face 0 calm 1 happy 2 shocked 3 angry 4 sad 5 thinking 6 worried (change it with keys 0.01 s apart)
//                              talk 0..1 mouth moving · point, cheer, shrug, cold, think 0..1 arm poses · walk 0..1 stepping · move (metres sideways) · look -1..1 · on 0..1
import * as THREE from "three";

const INK = "#2a1c1a", W = 512, H = 768;

function draw(g, c, v, t) {
  g.clearRect(0, 0, W, H);
  g.lineJoin = g.lineCap = "round";
  const fillStroke = (fill, w = 11) => {                                      // brush ink: heavier on the lower right
    g.save(); g.translate(w * 0.42, w * 0.55); g.fillStyle = INK; g.fill(); g.strokeStyle = INK; g.lineWidth = w; g.stroke(); g.restore();
    g.fillStyle = fill; g.fill(); g.strokeStyle = INK; g.lineWidth = w * 0.85; g.stroke(); };
  const limb = (pts, width, fill) => {                                        // outlined rounded tube
    const path = () => { g.beginPath(); g.moveTo(...pts[0]); g.quadraticCurveTo(...pts[1], ...pts[2]); };
    path(); g.strokeStyle = INK; g.lineWidth = width + 20; g.stroke(); path(); g.strokeStyle = fill; g.lineWidth = width; g.stroke();
  };
  const walk = v.walk, step = Math.sin(v.move * 7.5 + c.phase), bob = walk * Math.abs(step) * -12 + Math.sin(t * 2.2 + c.phase) * 3;
  const cx = W / 2 + v.cold * Math.sin(t * 34) * 4, long = c.outfit === "dress" || c.outfit === "robe";

  // legs and boots
  for (const s of [-1, 1]) {
    const lift = walk * Math.max(0, s * step) * 34, sway = walk * s * step * 26, fx = cx + s * 44 + sway, fy = 712 - lift;
    limb([[cx + s * 34, 560 + bob], [cx + s * 46 + sway * 0.5, 640], [fx, fy - 18]], 34, c.outfit === "dress" ? c.skinC : c.trim);
    g.beginPath(); g.ellipse(fx + s * 8, fy, 40, 22, 0, 0, Math.PI * 2); fillStroke("#4a3128");
  }
  // body
  const top = 372 + bob, hem = long ? 660 : 578 + bob;
  g.beginPath(); g.moveTo(cx - 62, top + 14); g.quadraticCurveTo(cx, top - 14, cx + 62, top + 14);
  g.quadraticCurveTo(cx + (long ? 118 : 84), (top + hem) / 2, cx + (long ? 132 : 78), hem); g.quadraticCurveTo(cx, hem + 26, cx - (long ? 132 : 78), hem);
  g.quadraticCurveTo(cx - (long ? 118 : 84), (top + hem) / 2, cx - 62, top + 14); g.closePath(); fillStroke(c.color);
  if (c.outfit === "coat") { g.beginPath(); g.moveTo(cx, top + 6); g.lineTo(cx, hem + 8); g.strokeStyle = INK; g.lineWidth = 8; g.stroke();
    for (const y of [0.3, 0.52, 0.74]) { g.beginPath(); g.arc(cx + 20, top + (hem - top) * y, 8, 0, Math.PI * 2); fillStroke("#e9c46a", 6); } }
  if (c.outfit === "apron" || c.outfit === "dress") { g.beginPath(); g.moveTo(cx - 40, top + 62); g.lineTo(cx + 40, top + 62); g.lineTo(cx + 62, hem - 14); g.quadraticCurveTo(cx, hem + 4, cx - 62, hem - 14); g.closePath(); fillStroke("#f4ead8", 7); }
  if (c.outfit === "robe") { g.beginPath(); g.moveTo(cx - 92, top + (hem - top) * 0.42); g.quadraticCurveTo(cx, top + (hem - top) * 0.5, cx + 92, top + (hem - top) * 0.42); g.strokeStyle = c.trim; g.lineWidth = 24; g.stroke(); }
  if (c.outfit === "shirt") { g.beginPath(); g.moveTo(cx - 30, top + 2); g.lineTo(cx, top + 40); g.lineTo(cx + 30, top + 2); g.strokeStyle = INK; g.lineWidth = 8; g.stroke(); }

  // arms: blend the rest pose toward each named pose
  const arm = (s) => {
    const rest = { e: [s * 106, 476], h: [s * 112 + walk * -s * step * 24, 548] };
    const poses = { point: s > 0 ? { e: [132, 404], h: [212, 372] } : rest, cheer: { e: [s * 170, 370], h: [s * 208, 250] },
      shrug: { e: [s * 128, 462], h: [s * 186, 404] }, cold: { e: [s * 96, 484], h: [-s * 46, 440 + s * 10] }, think: s > 0 ? { e: [120, 486], h: [46, 372] } : rest };
    let e = rest.e.slice(), h = rest.h.slice();
    for (const [name, p] of Object.entries(poses)) { const k = v[name]; if (k <= 0) continue; e = e.map((x, i) => x + (p.e[i] - rest.e[i]) * k); h = h.map((x, i) => x + (p.h[i] - rest.h[i]) * k); }
    const sh = [cx + s * 58, top + 36];
    limb([sh, [cx + e[0], e[1] + bob], [cx + h[0], h[1] + bob]], 34, c.color);
    g.beginPath(); g.arc(cx + h[0], h[1] + bob, 25, 0, Math.PI * 2); fillStroke(c.skinC);
  };
  arm(-1); arm(1);

  // head: a pebble, wider at the jaw
  const face = Math.round(v.face), hx = cx + v.look * 8, hy = 236 + bob + (face === 4 ? 8 : 0);
  if (c.hair === "bun") { g.beginPath(); g.arc(hx, hy - 148, 46, 0, Math.PI * 2); fillStroke(c.hairColor); }
  if (c.hair === "bob" || c.hair === "curls") { g.beginPath(); g.ellipse(hx, hy + 14, 168, 150, 0, 0, Math.PI * 2); fillStroke(c.hairColor); }
  if (c.hat === "hood") { g.beginPath(); g.ellipse(hx, hy - 4, 172, 168, 0, 0, Math.PI * 2); fillStroke(c.trim); }
  const head = () => { g.beginPath(); g.moveTo(hx, hy - 128); g.bezierCurveTo(hx + 92, hy - 132, hx + 142, hy - 44, hx + 144, hy + 38);
    g.bezierCurveTo(hx + 146, hy + 112, hx + 84, hy + 142, hx, hy + 142); g.bezierCurveTo(hx - 84, hy + 142, hx - 146, hy + 112, hx - 144, hy + 38);
    g.bezierCurveTo(hx - 142, hy - 44, hx - 92, hy - 132, hx, hy - 128); g.closePath(); };
  head(); fillStroke(c.skinC, 13);
  g.save(); head(); g.clip(); g.fillStyle = "rgba(120,50,40,.16)"; g.beginPath(); g.ellipse(hx + 118, hy + 46, 96, 150, -0.2, 0, Math.PI * 2); g.fill();
  g.fillStyle = "rgba(255,246,230,.16)"; g.beginPath(); g.ellipse(hx - 74, hy - 62, 52, 40, -0.5, 0, Math.PI * 2); g.fill(); g.restore();
  if (c.hair === "tuft") { g.beginPath(); g.moveTo(hx - 46, hy - 112); g.quadraticCurveTo(hx - 20, hy - 190, hx + 26, hy - 168); g.quadraticCurveTo(hx + 8, hy - 150, hx + 40, hy - 118); g.quadraticCurveTo(hx, hy - 104, hx - 46, hy - 112); fillStroke(c.hairColor); }
  if (c.hair === "curls") for (const [dx, dy] of [[-76, -98], [-26, -120], [30, -120], [80, -96]]) { g.beginPath(); g.arc(hx + dx, hy + dy, 34, 0, Math.PI * 2); fillStroke(c.hairColor, 9); }
  if (c.hair === "bob" || c.hair === "bun") { g.beginPath(); g.moveTo(hx - 120, hy - 58); g.quadraticCurveTo(hx - 70, hy - 148, hx + 20, hy - 124); g.quadraticCurveTo(hx + 100, hy - 108, hx + 124, hy - 56); g.quadraticCurveTo(hx, hy - 94, hx - 120, hy - 58); fillStroke(c.hairColor); }

  // face
  const lx = v.look * 22, ex = [hx - 54 + lx, hx + 54 + lx], ey = hy + 6;
  const blink = face !== 2 && ((t + c.phase * 1.7) % 3.7) < 0.12;
  g.fillStyle = "rgba(232,112,108,.45)"; for (const s of [-1, 1]) { g.beginPath(); g.ellipse(hx + s * 94 + lx * 0.6, hy + 58, 26, 17, 0, 0, Math.PI * 2); g.fill(); }
  for (const x of ex) {
    if (blink || face === 1) { g.beginPath(); g.arc(x, ey + (face === 1 && !blink ? 12 : 0), 20, face === 1 && !blink ? Math.PI * 1.1 : 0.15, face === 1 && !blink ? Math.PI * 1.9 : Math.PI - 0.15); g.strokeStyle = INK; g.lineWidth = 11; g.stroke(); continue; }
    if (face === 2) { g.beginPath(); g.ellipse(x, ey, 31, 38, 0, 0, Math.PI * 2); fillStroke("#fffaf2", 9); g.fillStyle = INK; g.beginPath(); g.arc(x + lx * 0.2, ey, 12, 0, Math.PI * 2); g.fill(); continue; }
    g.fillStyle = INK; g.beginPath(); g.ellipse(x, ey, 16, 24, 0, 0, Math.PI * 2); g.fill();
    g.fillStyle = "#fff"; g.beginPath(); g.arc(x + 5, ey - 9, 6, 0, Math.PI * 2); g.fill();
  }
  // brows carry the mood: [inner height, outer height] above the eye
  const [bi, bo] = [[46, 46], [52, 50], [72, 70], [24, 58], [60, 36], [66, 44], [62, 40]][face] || [46, 46];
  g.strokeStyle = INK; g.lineWidth = 12;
  ex.forEach((x, i) => { const s = i === 0 ? 1 : -1, inner = face === 5 && i === 1 ? 42 : bi; g.beginPath(); g.moveTo(x - s * 26, ey - bo); g.lineTo(x + s * 26, ey - inner); g.stroke(); });
  const mx = hx + lx, my = hy + 76, open = v.talk * (0.35 + 0.65 * Math.abs(Math.sin(t * 13 + c.phase) * Math.sin(t * 5.3)));
  g.strokeStyle = INK; g.lineWidth = 11;
  if (face === 2) { g.beginPath(); g.ellipse(mx, my + 10, 24, 32 + open * 8, 0, 0, Math.PI * 2); fillStroke("#5c2127", 9); }
  else if (open > 0.06 || face === 1) {
    const wide = face === 1 ? 46 : 27 + open * 9, deep = face === 1 ? 30 + open * 14 : 8 + open * 26;
    const lip = () => { g.beginPath(); g.moveTo(mx - wide, my - 4); g.quadraticCurveTo(mx, my + 6, mx + wide, my - 4); g.quadraticCurveTo(mx, my + deep * 2, mx - wide, my - 4); g.closePath(); };
    lip(); g.fillStyle = "#4a1c24"; g.fill(); g.save(); lip(); g.clip();
    g.fillStyle = "#fbf5e9"; g.fillRect(mx - wide, my - 8, wide * 2, 15); g.fillStyle = "#d8555f"; g.beginPath(); g.ellipse(mx + 4, my + deep, wide * 0.55, deep * 0.5, 0, 0, Math.PI * 2); g.fill(); g.restore();
    lip(); g.strokeStyle = INK; g.lineWidth = 9; g.stroke();
  }
  else {
    g.beginPath();
    if (face === 3 || face === 4) { g.moveTo(mx - 28, my + 16); g.quadraticCurveTo(mx, my - 10, mx + 28, my + 16); }
    else if (face === 6) { g.moveTo(mx - 30, my + 6); g.quadraticCurveTo(mx - 12, my - 8, mx, my + 6); g.quadraticCurveTo(mx + 12, my + 18, mx + 30, my + 4); }
    else if (face === 5) { g.moveTo(mx - 6, my + 8); g.lineTo(mx + 30, my); }
    else { g.moveTo(mx - 22, my); g.quadraticCurveTo(mx, my + 12, mx + 22, my); }
    g.stroke();
  }
  // hats follow the head a beat late
  const H2 = hy - 104 + walk * Math.abs(Math.sin(v.move * 7.5 + c.phase - 0.9)) * -7 + Math.sin(t * 2.2 + c.phase - 0.5) * 2;
  if (c.hat === "straw") { g.beginPath(); g.ellipse(hx, H2, 190, 38, 0, 0, Math.PI * 2); fillStroke("#e3b857"); g.beginPath(); g.moveTo(hx - 92, H2); g.bezierCurveTo(hx - 86, H2 - 108, hx + 86, H2 - 108, hx + 92, H2); g.closePath(); fillStroke("#efc766"); g.beginPath(); g.moveTo(hx - 88, H2 - 20); g.quadraticCurveTo(hx, H2 - 4, hx + 88, H2 - 20); g.strokeStyle = "#8c3b2a"; g.lineWidth = 18; g.stroke(); }
  if (c.hat === "cap") { g.beginPath(); g.moveTo(hx - 118, H2 + 12); g.bezierCurveTo(hx - 110, H2 - 96, hx + 110, H2 - 96, hx + 118, H2 + 12); g.quadraticCurveTo(hx, H2 - 16, hx - 118, H2 + 12); fillStroke(c.trim); g.beginPath(); g.ellipse(hx + 56, H2 + 6, 92, 20, -0.08, 0, Math.PI * 2); fillStroke(c.trim); }
  if (c.hat === "tophat") { g.beginPath(); g.rect(hx - 78, H2 - 132, 156, 136); fillStroke("#2f2b33"); g.beginPath(); g.ellipse(hx, H2 + 6, 132, 24, 0, 0, Math.PI * 2); fillStroke("#2f2b33"); g.beginPath(); g.rect(hx - 74, H2 - 34, 148, 24); g.fillStyle = "#8c3b2a"; g.fill(); }
  if (c.hat === "crown") { g.beginPath(); g.moveTo(hx - 92, H2 + 8); g.lineTo(hx - 100, H2 - 92); g.lineTo(hx - 46, H2 - 46); g.lineTo(hx, H2 - 112); g.lineTo(hx + 46, H2 - 46); g.lineTo(hx + 100, H2 - 92); g.lineTo(hx + 92, H2 + 8); g.closePath(); fillStroke("#f2c230"); }
  if (c.hat === "bonnet") { g.beginPath(); g.moveTo(hx - 150, hy + 4); g.bezierCurveTo(hx - 168, hy - 190, hx + 168, hy - 190, hx + 150, hy + 4); g.bezierCurveTo(hx + 96, hy - 112, hx - 96, hy - 112, hx - 150, hy + 4); fillStroke("#efe6d2"); g.beginPath(); g.moveTo(hx - 144, hy + 6); g.quadraticCurveTo(hx - 118, hy + 130, hx - 34, hy + 150); g.strokeStyle = c.trim; g.lineWidth = 13; g.stroke(); }
}

// the card takes the scene light: a warm lift on the sun's side, a cool shade on the other
function light(g, side) {
  g.save(); g.globalCompositeOperation = "source-atop";
  const gr = g.createLinearGradient(side > 0 ? W : 0, 0, side > 0 ? 0 : W, H);
  gr.addColorStop(0, "rgba(255,226,170,.20)"); gr.addColorStop(0.5, "rgba(255,226,170,0)"); gr.addColorStop(1, "rgba(52,44,110,.30)");
  g.fillStyle = gr; g.fillRect(0, 0, W, H); g.restore();
}

const SKINS = ["#f4c9a0", "#e0a878", "#b87b55", "#8a5a3f", "#f8dcc0"];

function person(ctx, { height = 1.7, skin, hair = "tuft", hairColor = "#5a3a28", hat = "none", outfit = "shirt", color = "#3f6ea8", trim = "#34435c", flip = false, phase = 0, id = "" }) {
  const pick = [...id].reduce((s, ch) => s + ch.charCodeAt(0), Math.round(phase * 3));     // the same character keeps the same skin in every scene
  const c = { skinC: skin || SKINS[pick % SKINS.length], hair, hairColor, hat, outfit, color, trim, phase };
  const cv = document.createElement("canvas"); cv.width = W; cv.height = H; const g = cv.getContext("2d");
  const tex = new THREE.CanvasTexture(cv); tex.colorSpace = THREE.SRGBColorSpace; tex.anisotropy = 4;
  const h = height * H / 690, card = new THREE.Mesh(new THREE.PlaneGeometry(h * W / H, h), new THREE.MeshBasicMaterial({ map: tex, transparent: true, alphaTest: 0.35, side: THREE.DoubleSide }));
  card.position.y = h * (712 / H - 0.5); if (flip) card.scale.x = -1;                 // feet on the ground
  card.castShadow = true; card.customDepthMaterial = new THREE.MeshDepthMaterial({ depthPacking: THREE.RGBADepthPacking, map: tex, alphaTest: 0.35 });
  const shadow = new THREE.Mesh(new THREE.CircleGeometry(height * 0.2, 32), new THREE.MeshBasicMaterial({ color: "#000000", transparent: true, opacity: 0.28, depthWrite: false }));
  shadow.rotation.x = -Math.PI / 2; shadow.position.y = 0.012; shadow.scale.y = 0.45;
  const mover = new THREE.Group(); mover.add(card, shadow); const group = new THREE.Group(); group.add(mover);
  return {
    group, outline: [[0, 0, 0]], character: true,
    face: (camera) => { mover.rotation.y = Math.atan2(camera.position.x - group.position.x - mover.position.x, camera.position.z - group.position.z) - group.rotation.y; },
    update: (get, time) => {
      const v = {}; for (const k of ["face", "talk", "point", "cheer", "shrug", "cold", "think", "walk", "look", "move", "hop"]) v[k] = get(k, 0);
      const air = Math.sin(Math.PI * Math.min(1, Math.max(0, v.hop))), sy = 1 + 0.12 * air;       // a take: up, stretched, and down
      mover.position.set(v.move, air * height * 0.18, 0); group.visible = get("on", 1) > 0.01;
      const on = Math.max(1e-3, get("on", 1)); mover.scale.set(on / Math.sqrt(sy), on * sy, on); shadow.position.y = 0.012 - air * height * 0.18;
      draw(g, c, v, time); light(g, flip ? -1 : 1); tex.needsUpdate = true;
    },
  };
}

export const CAST = { person };

// A mechanical watch, part by part. Everything lies in the XY plane with its axis along z (toward the viewer), seen from the dial side.
// Shared core: one gear-tooth module, so neighbouring wheels really mesh; one escapement clock, so balance, fork and escape wheel always agree.
// Simplified on purpose: tooth counts are fewer than in a real movement (so teeth stay visible), and the seconds hand uses its own true step.
const TAU = Math.PI * 2, RAD = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const mix = (a, b, t) => a + (b - a) * t;

// ---------- layout (units: the movement is about 2.4 in radius)
const MOD = 0.028, rOf = (n) => (MOD * n) / 2;
const N = { barrel: 60, p2: 12, w2: 44, p3: 10, w3: 40, p4: 10, w4: 38, pe: 8 };
const polar = (o, r, deg) => [o[0] + r * Math.cos(deg * RAD), o[1] + r * Math.sin(deg * RAD)];
const angleTo = (a, b) => Math.atan2(b[1] - a[1], b[0] - a[0]);
const W4 = [0, 0], ESC = polar(W4, rOf(N.w4) + rOf(N.pe), -20), W3 = polar(W4, rOf(N.w3) + rOf(N.p4), 100), BAR = [-1.35, -0.3];
const W2 = (() => {                                                  // where the second wheel touches both the barrel and the third wheel
  const ra = rOf(N.barrel) + rOf(N.p2), rb = rOf(N.w2) + rOf(N.p3), dx = W3[0] - BAR[0], dy = W3[1] - BAR[1], d = Math.hypot(dx, dy);
  const a = (ra * ra - rb * rb + d * d) / (2 * d), h = Math.sqrt(Math.max(0, ra * ra - a * a));
  return [BAR[0] + (dx * a - dy * h) / d, BAR[1] + (dy * a + dx * h) / d];
})();
// lever escapement: pallets 30 degrees each side of the line of centres (2.5 tooth spaces), so the two stones lock in turn, half a tooth apart
const RE = 0.36, PSI = -80, DP = RE / Math.cos(30 * RAD), PIN = 0.13, LEVER = 0.42, RB = 0.72;
const FORK = polar(ESC, DP, PSI), BAL = polar(ESC, DP + LEVER + PIN, PSI);
const BANK = 0.14, CONTACT = (BANK * LEVER) / PIN;                     // fork angle at rest; balance angle over which pin and fork touch

// angle of gear B when gear A is at thA: a tooth of A always sits in a gap of B
const mesh = (thA, nA, nB, dir) => dir + Math.PI - (TAU / nB) * (0.5 - ((dir - thA) * nA) / TAU);

// one clock for the whole escapement. beat = number of swings so far (whole numbers: the balance passes its centre)
function escapement(beat, ampDeg) {
  const A = ampDeg * RAD, bal = A * Math.sin(Math.PI * beat), n = Math.round(beat);
  const x = 0.5 + 0.5 * clamp((A * Math.sin(Math.PI * (beat - n))) / CONTACT, -1, 1);          // 0 = pin reaches the fork, 1 = fork fully over
  const steps = n - 1 + Math.pow(clamp((x - 0.42) / 0.5), 1.7);                              // released, speeds up, then stopped dead by the other stone
  return { bal, fork: clamp((-PIN / LEVER) * bal, -BANK, BANK), steps, wheel: (PSI - 30.3 + 12 * steps) * RAD };
}
// undo the ease of an animation track (0..1), for motion that must run at an even speed
const even = (v) => 0.5 - Math.sin(Math.asin(1 - 2 * clamp(v)) / 3);

// ---------- small builders
const metal = (T, color, rough = 0.3, m = 0.9) => new T.MeshStandardMaterial({ color, roughness: rough, metalness: m });
const BRASS = "#dcae52", STEEL = "#c9d0d8", DARK = "#4a515c", RUBY = "#d3143c", GOLD = "#f0c060", BLUE = "#3563c8";

function add(T, group, geo, mat, x = 0, y = 0, z = 0) { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); group.add(m); return m; }
const rod = (T, r, z0, z1, seg = 32) => new T.CylinderGeometry(r, r, z1 - z0, seg).rotateX(Math.PI / 2).translate(0, 0, (z0 + z1) / 2);
function slab(T, shape, z, depth, bevel = 0.006) {
  return new T.ExtrudeGeometry(shape, { depth: depth - 2 * bevel, bevelEnabled: bevel > 0, bevelThickness: bevel, bevelSize: bevel, bevelOffset: -bevel, bevelSegments: 1, curveSegments: 64 }).translate(0, 0, z + bevel);
}
function annulus(T, r0, r1) {
  const s = new T.Shape(); s.absarc(0, 0, r1, 0, TAU, false);
  const h = new T.Path(); h.absarc(0, 0, r0, 0, TAU, true); s.holes.push(h); return s;
}
function bar(T, x0, y0, x1, y1, w, z, depth) {
  const len = Math.hypot(x1 - x0, y1 - y0);
  return new T.BoxGeometry(len, w, depth).rotateZ(Math.atan2(y1 - y0, x1 - x0)).translate((x0 + x1) / 2, (y0 + y1) / 2, z + depth / 2);
}
const pt = (T, r, a) => new T.Vector2(r * Math.cos(a), r * Math.sin(a));

// a toothed wheel with a tooth at angle 0; arms > 0 cuts windows between the arms
function gearShape(T, { n, r, m = MOD, arms = 0, hub = 0.1, rim = 0.07, arm = 0.06, hole = 0 }) {
  const p = TAU / n, lo = r - 1.1 * m, hi = r + 0.9 * m, pts = [];
  for (let i = 0; i < n; i++) { const a = i * p; pts.push(pt(T, lo, a - 0.3 * p), pt(T, hi, a - 0.12 * p), pt(T, hi, a + 0.12 * p), pt(T, lo, a + 0.3 * p)); }
  const s = new T.Shape(pts);
  if (hole) { const h = new T.Path(); h.absarc(0, 0, hole, 0, TAU, true); s.holes.push(h); }
  windows(T, s, arms, hub, lo - rim, arm); return s;
}
function windows(T, s, arms, ri, ro, arm) {
  for (let i = 0; i < arms; i++) {
    const a0 = (i * TAU) / arms, a1 = ((i + 1) * TAU) / arms, go = arm / 2 / ro, gi = arm / 2 / ri, q = [];
    for (let k = 0; k <= 12; k++) q.push(pt(T, ro, mix(a0 + go, a1 - go, k / 12)));
    for (let k = 0; k <= 8; k++) q.push(pt(T, ri, mix(a1 - gi, a0 + gi, k / 8)));
    s.holes.push(new T.Path(q));
  }
}
// the escape wheel: 15 hooked teeth leaning into the turn; the locking corner of a tooth is at angle 0
function escapeShape(T, R) {
  const p = TAU / 15, pts = [];
  for (let i = 0; i < 15; i++) {
    const a = i * p;
    pts.push(pt(T, 0.74 * R, a - 0.72 * p), pt(T, 0.76 * R, a - 0.45 * p), pt(T, 0.86 * R, a - 0.25 * p), pt(T, R, a - 0.18 * p), pt(T, 0.97 * R, a), pt(T, 0.86 * R, a - 0.07 * p), pt(T, 0.75 * R, a - 0.13 * p));
  }
  const s = new T.Shape(pts); windows(T, s, 4, 0.24 * R, 0.62 * R, 0.13 * R); return s;
}

// a flat ribbon wound in a spiral, re-shaped in place. set(radius(s), a0, a1): the angle runs DOWN from a0 to a1
function ribbon(T, { seg, h, t, z, mat }) {
  const g = new T.BufferGeometry(), pos = new Float32Array((seg + 1) * 24), nor = new Float32Array((seg + 1) * 24), idx = [];
  for (let i = 0; i < seg; i++) for (let f = 0; f < 4; f++) { const a = i * 8 + f * 2, b = a + 1, c = a + 8, d = a + 9; idx.push(a, c, b, b, c, d); }
  g.setAttribute("position", new T.BufferAttribute(pos, 3)); g.setAttribute("normal", new T.BufferAttribute(nor, 3)); g.setIndex(idx);
  const mesh3 = new T.Mesh(g, mat); mesh3.frustumCulled = false;
  const zf = z + h / 2, zb = z - h / 2;
  const set = (radius, a0, a1) => {
    for (let i = 0; i <= seg; i++) {
      const s = i / seg, a = a0 + (a1 - a0) * s, c = Math.cos(a), n = Math.sin(a), r = radius(s), ro = r + t / 2, ri = r - t / 2;
      const put = (k, rr, zz, nx, ny, nz) => { const j = (i * 8 + k) * 3; pos[j] = rr * c; pos[j + 1] = rr * n; pos[j + 2] = zz; nor[j] = nx; nor[j + 1] = ny; nor[j + 2] = nz; };
      put(0, ro, zf, c, n, 0); put(1, ro, zb, c, n, 0);            // outer face
      put(2, ri, zf, 0, 0, 1); put(3, ro, zf, 0, 0, 1);            // front edge
      put(4, ri, zb, -c, -n, 0); put(5, ri, zf, -c, -n, 0);        // inner face
      put(6, ro, zb, 0, 0, -1); put(7, ri, zb, 0, 0, -1);          // back edge
    }
    g.attributes.position.needsUpdate = true; g.attributes.normal.needsUpdate = true;
  };
  return { mesh: mesh3, set };
}
// mainspring in its drum: the strip keeps its length, so winding packs more turns round the centre. wind 0 = run down, 1 = fully wound
function mainspring(T, { r0, r1, h, t, z, seg = 700, color = "#9fb6d6" }) {
  const rb = ribbon(T, { seg, h, t, z, mat: metal(T, color, 0.25) }), curve = (w) => Math.exp(mix(Math.log(0.25), Math.log(4), w));
  const mean = (w) => r0 + (r1 - r0) * (0.175 + 0.65 / (curve(w) + 1)), LEN = 6.5 * mean(0), turns = (w) => LEN / mean(w);
  let last = -1;
  const set = (w) => { if (Math.abs(w - last) < 1e-5) return; last = w; const e = curve(w); rb.set((s) => r0 + (r1 - r0) * (0.35 * s + 0.65 * Math.pow(s, e)), TAU * turns(w), 0); };
  set(0.5); return { mesh: rb.mesh, set, turns };                       // the outer end stays at angle 0 of the drum
}
// hairspring: inner end turns with the balance, outer end fixed; its length is constant, so it breathes
function hairspring(T, { r0, r1, h, t, z, n = 7, color = BLUE }) {
  const rb = ribbon(T, { seg: 420, h, t, z, mat: metal(T, color, 0.25, 0.75) }), A0 = TAU * n, r = (r0 + r1) / 2;
  const set = (bal) => { const b = (r * A0 / (A0 + bal) - r) / ((r1 - r0) * 2 / 3); rb.set((s) => r0 + (r1 - r0) * (s + 4 * b * s * (1 - s)), bal, -A0); };
  set(0); return { mesh: rb.mesh, set };
}
// the balance wheel: heavy rim, three arms, rim screws, and a red timing mark at the top
function balanceWheel(T, R, z) {
  const g = new T.Group(), gold = metal(T, GOLD, 0.24), steel = metal(T, STEEL, 0.25);
  add(T, g, slab(T, annulus(T, 0.84 * R, R), z - 0.07 * R, 0.14 * R, 0.012 * R), gold);
  for (let i = 0; i < 3; i++) { const a = Math.PI / 2 + (i * TAU) / 3; add(T, g, bar(T, 0, 0, 0.88 * R * Math.cos(a), 0.88 * R * Math.sin(a), 0.1 * R, z - 0.035 * R, 0.07 * R), gold); }
  for (let i = 0; i < 12; i++) {
    const a = ((i + 0.5) * TAU) / 12, m = add(T, g, new T.CylinderGeometry(0.045 * R, 0.045 * R, 0.08 * R, 16), steel, 1.03 * R * Math.cos(a), 1.03 * R * Math.sin(a), z); m.rotation.z = a - Math.PI / 2;
  }
  add(T, g, rod(T, 0.13 * R, z - 0.06 * R, z + 0.06 * R), gold);
  add(T, g, new T.BoxGeometry(0.06 * R, 0.13 * R, 0.02 * R), new T.MeshStandardMaterial({ color: RUBY, roughness: 0.5 }), 0, 0.92 * R, z + 0.075 * R);
  return g;
}
function tag(T, group, name, x, y, z) { const m = add(T, group, new T.SphereGeometry(0.01, 6, 4), new T.MeshBasicMaterial(), x, y, z); m.name = name; m.visible = false; return m; }

// warm light on a part. Materials are read from the mesh each time, because the cutaway tools give every object its own copies
function glow(part, k) {
  part.traverse((m) => {
    if (!m.isMesh) return;
    if (m.userData.inside) { const c = m.material.color; if (!m.userData.c0) { m.userData.c0 = c.clone(); m.userData.hot = c.clone().set("#ffa032"); } c.copy(m.userData.c0).lerp(m.userData.hot, clamp(k) * 0.85); }
    else if (m.material.emissive) {                                      // tint the metal itself toward amber, so steel and blue parts turn warm, not pink
      const q = m.material, u = q.userData; if (!u.c0) { u.c0 = q.color.clone(); u.hot = q.color.clone().set("#ffa02c"); }
      q.color.copy(u.c0).lerp(u.hot, q.metalness > 0.1 ? clamp(k) * 0.75 : 0);      // ruby stones stay red q.emissive.set("#ff7a10"); q.emissiveIntensity = 0.4 * k;
    }
  });
}
// what must stay clear of the captions: the whole object (bounds), or the part in focus during a close-up (track "zoom" 0..1). [x, y, radius]
// closeOn = a second, tighter focus on one lifted part (track "close" 0..1). [x, y, radius, z]
function framing(bounds, focus, S, closeOn = null) {
  const out = Array.from({ length: 24 }, () => [0, 0, 0]);
  const set = (z, k = 0) => {
    const f = focus || bounds, n = closeOn || [...f, 0], c = [0, 1, 2].map((i) => mix(mix(bounds[i], f[i], z), n[i], k) * S);
    out.forEach((p, i) => { p[0] = c[0] + c[2] * Math.cos((i * TAU) / 24); p[1] = c[1] + c[2] * Math.sin((i * TAU) / 24); p[2] = (n[3] || 0) * k * S; });
  };
  set(0); return { out, set };
}

// ---------- the movement: barrel, three train wheels, escape wheel, pallet fork, balance, hairspring
const PARTS = ["barrel", "w2", "w3", "w4", "escape", "fork", "balance", "hairspring"];
const LAYER = { plate: -0.15, barrel: 0, w2: 0.9, w3: 1.45, w4: 0.45, escape: 0.95, fork: 1.3, balance: 0.15, hairspring: -0.1, bridge: 2.1, dial: 2.2, hands: 2.35, crystal: 2.7 };

function core(T, root, { parts = PARTS, bridge = null }) {
  const P = {}, part = (name, x = 0, y = 0) => { const g = new T.Group(); g.name = name; g.position.set(x, y, 0); root.add(g); P[name] = g; return g; };
  const plate = part("plate"); plate.userData.explode = 0;
  add(T, plate, rod(T, 2.4, -0.58, -0.5, 96), metal(T, DARK, 0.75, 0.4));
  for (const [name, [x, y]] of [["barrel", BAR], ["w2", W2], ["w3", W3], ["w4", W4], ["escape", ESC], ["fork", FORK], ["balance", BAL]]) {
    if (!parts.includes(name)) continue;                                // no bearing without its wheel
    add(T, plate, rod(T, 0.075, -0.5, -0.47), metal(T, GOLD, 0.3), x, y); add(T, plate, rod(T, 0.05, -0.49, -0.455), new T.MeshStandardMaterial({ color: RUBY, roughness: 0.15 }), x, y); }

  const wheel = (name, at, nw, np, zw, zp0, zp1, arms) => {
    const g = part(name, ...at); g.userData.explode = 0;
    add(T, g, slab(T, gearShape(T, { n: nw, r: rOf(nw), arms, hub: 0.19 }), zw, 0.05), metal(T, BRASS, 0.28));
    add(T, g, slab(T, gearShape(T, { n: np, r: rOf(np) }), zp0, zp1 - zp0, 0), metal(T, STEEL, 0.25));
    add(T, g, rod(T, 0.035, -0.46, 0.33), metal(T, STEEL, 0.2));
  };
  let spring = null, hair = null;
  if (parts.includes("barrel")) {
    const g = part("barrel", ...BAR), r = rOf(N.barrel), m = metal(T, "#c98f3c", 0.32); g.userData.explode = 0;
    add(T, g, slab(T, gearShape(T, { n: N.barrel, r, hole: r - 0.09 }), -0.07, 0.07), m);
    add(T, g, slab(T, annulus(T, r - 0.1, r - 0.045), -0.33, 0.33), m); add(T, g, rod(T, r - 0.05, -0.36, -0.31, 64), m);
    add(T, g, rod(T, 0.13, -0.4, 0.02), metal(T, STEEL, 0.25)); add(T, g, new T.BoxGeometry(0.1, 0.1, 0.1), metal(T, STEEL, 0.25), 0, 0, 0.04);
    spring = mainspring(T, { r0: 0.15, r1: r - 0.115, h: 0.25, t: 0.017, z: -0.16, seg: 520 }); g.add(spring.mesh);
  }
  if (parts.includes("w2")) wheel("w2", W2, N.w2, N.p2, 0.1, -0.08, 0.1, 5);
  if (parts.includes("w3")) wheel("w3", W3, N.w3, N.p3, 0.2, 0.05, 0.2, 5);
  if (parts.includes("w4")) wheel("w4", W4, N.w4, N.p4, 0.02, 0.07, 0.3, 5);
  if (parts.includes("escape")) {
    const g = part("escape", ...ESC); g.userData.explode = [0, 0, 1];
    add(T, g, slab(T, escapeShape(T, RE), 0.16, 0.05, 0.004), metal(T, "#e6ebf2", 0.18));
    add(T, g, slab(T, gearShape(T, { n: N.pe, r: rOf(N.pe) }), 0, 0.16, 0), metal(T, BRASS, 0.25)); add(T, g, rod(T, 0.03, -0.46, 0.27), metal(T, STEEL, 0.2));
  }
  if (parts.includes("fork")) {
    const g = part("fork", ...FORK), m = metal(T, "#8fa3c4", 0.25); g.userData.explode = 0;      // local x points from the escape wheel to the balance
    const stone = new T.MeshStandardMaterial({ color: RUBY, roughness: 0.12, metalness: 0.05 });
    for (const s of [-1, 1]) {
      const a = s * 30 * RAD, c = Math.cos(a), n = Math.sin(a), w = 0.12 * RE, at = (r, side) => [-DP + r * c - side * n, r * n + side * c];
      const [sx, sy] = at(1.15 * RE, w / 2), st = add(T, g, new T.BoxGeometry(0.3 * RE, w, 0.12), stone, sx, sy, 0.185); st.rotation.z = a;
      const [hx, hy] = at(1.24 * RE, w / 2); add(T, g, bar(T, 0, 0, hx, hy, 0.055, 0.155, 0.055), m);
      const [ax, ay] = at(1.14 * RE, w / 2), [bx, by] = at(1.34 * RE, w / 2); add(T, g, bar(T, ax, ay, bx, by, w * 2, 0.15, 0.065), m);
      add(T, g, bar(T, LEVER - 0.09, s * 0.018, LEVER + 0.05, s * 0.052, 0.028, 0.155, 0.055), m);
    }
    add(T, g, bar(T, 0, 0, LEVER - 0.06, 0, 0.055, 0.155, 0.055), m); add(T, g, rod(T, 0.06, 0.14, 0.23), m); add(T, g, rod(T, 0.022, -0.46, 0.28), metal(T, STEEL, 0.2));
  }
  if (parts.includes("balance")) {
    const g = part("balance", ...BAL), w = balanceWheel(T, RB, -0.17), a = (PSI + 180) * RAD; g.userData.explode = 0; w.children.slice().forEach((m) => g.add(m));
    add(T, g, rod(T, 0.028, -0.46, 0.13), metal(T, STEEL, 0.2)); add(T, g, rod(T, 0.17, 0.08, 0.11, 48), metal(T, STEEL, 0.3));
    add(T, g, rod(T, 0.02, 0.1, 0.24, 16), new T.MeshStandardMaterial({ color: RUBY, roughness: 0.15 }), PIN * Math.cos(a), PIN * Math.sin(a));
  }
  if (parts.includes("hairspring")) { const g = part("hairspring", ...BAL); g.userData.explode = 0; hair = hairspring(T, { r0: 0.08, r1: 0.45, h: 0.07, t: 0.012, z: -0.34 }); g.add(hair.mesh); }
  if (bridge) {                                                        // the plate that really covers these parts; a shell, so it can turn see-through
    const g = part("bridge"), m = metal(T, "#aab2bd", 0.34); g.userData.shell = true; g.userData.explode = 0;
    const s = new T.Shape(), screws = [];
    if (bridge === "train") { s.absellipse(-0.38, 0.4, 1.22, 0.86, 0, TAU, false, 0.35); screws.push([-1.35, 0.25], [0.6, 0.72], [-0.35, 1.12]); add(T, g, slab(T, s, 0.36, 0.09, 0.015), m); }
    else { const v = (PSI + 90) * RAD, c = Math.cos(v) * 0.5, n = Math.sin(v) * 0.5, [x, y] = FORK; screws.push([x - c, y - n], [x + c, y + n]); add(T, g, bar(T, x - c * 1.25, y - n * 1.25, x + c * 1.25, y + n * 1.25, 0.34, 0.34, 0.08), m); }
    for (const [x, y] of screws) add(T, g, rod(T, 0.07, 0.4, 0.475), metal(T, BLUE, 0.25), x, y);
    for (const [x, y] of bridge === "train" ? [W2, W3, W4] : [FORK]) add(T, g, rod(T, 0.05, 0.4, 0.465), new T.MeshStandardMaterial({ color: RUBY, roughness: 0.15 }), x, y);
  }

  // tracks: beat, run (0..1 of `runBeats`, even speed), amp, spin (extra turns of the fourth wheel), escrun (0..1 of `escTurns` free turns of the escape wheel at even speed, stopped dead at 1), wind, spread, show_<part>, lift_<part>, glow_<part>
  const update = (get, time, { rate = 0, runBeats = 0, escTurns = 0 }) => {
    const beat = get("beat", 0) + rate * time + runBeats * even(get("run", 0)), e = escapement(beat, get("amp", 110)), spread = get("spread", 0);
    const thE = e.wheel + TAU * escTurns * (even(get("escrun", 1)) - 1), th4 = mesh(thE, N.pe, N.w4, angleTo(ESC, W4)) - TAU * get("spin", 0);
    const th3 = mesh(th4, N.p4, N.w3, angleTo(W4, W3)), th2 = mesh(th3, N.p3, N.w2, angleTo(W3, W2)), thB = mesh(th2, N.p2, N.barrel, angleTo(W2, BAR));
    const turn = { barrel: thB, w2: th2, w3: th3, w4: th4, escape: thE, fork: PSI * RAD + e.fork, balance: e.bal };
    for (const [name, g] of Object.entries(P)) {
      const v = clamp(get("show_" + name, 1));
      g.visible = v > 0.01; g.scale.setScalar(Math.max(1e-3, v)); g.position.z = spread * (LAYER[name] || 0) + get("lift_" + name, 0) + (1 - v) * 0.6;
      if (turn[name] !== undefined) g.rotation.z = turn[name];
      if (name !== "plate" && name !== "bridge") glow(g, get("glow_" + name, 0));
    }
    spring?.set(clamp(get("wind", 0.6))); hair?.set(e.bal);
    if (P.bridge) P.bridge.traverse((m) => { m.castShadow = Number(get("ghost", 0)) < 0.3; });
    return e;
  };
  return { P, update };
}

function hand(T, len, w, tail, color, z) {
  const s = new T.Shape([[-w * 0.6, -tail], [w * 0.6, -tail], [w, len * 0.72], [0, len], [-w, len * 0.72]].map(([x, y]) => new T.Vector2(x, y))), g = new T.Group(), m = metal(T, color, 0.3, 0.6);
  add(T, g, slab(T, s, z, 0.03, 0.004), m); add(T, g, rod(T, w * 1.6, z - 0.01, z + 0.045), m); return g;
}

export const PROPS = {
  // the workbench seen from above: a wooden or soft surface behind everything, with a warm lamp
  // soft: the lamp stands low to the side with an even fill, so flat metal never mirrors it straight into a camera on the right
  bench(ctx, { color = "#7a4d2c", wood = true, z = -1.0, tool = false, lampColor = "#ffd9a6", soft = false }) {
    const T = ctx.THREE, group = new T.Group(), S = 512, cv = document.createElement("canvas"); cv.width = cv.height = S;
    const c2 = cv.getContext("2d"), im = c2.createImageData(S, S);
    for (let y = 0; y < S; y++) for (let x = 0; x < S; x++) {
      const v = wood ? 0.5 + 0.75 * ctx.fbm2(x * 0.008, y * 0.09) - (y % 256 < 3 ? 0.35 : 0) : 0.78 + 0.35 * ctx.fbm2(x * 0.25, y * 0.25), i = (y * S + x) * 4;
      im.data[i] = im.data[i + 1] = im.data[i + 2] = clamp(v) * 255; im.data[i + 3] = 255;
    }
    c2.putImageData(im, 0, 0);
    const tex = new T.CanvasTexture(cv); tex.wrapS = tex.wrapT = T.MirroredRepeatWrapping; tex.repeat.set(20, 20); tex.colorSpace = T.SRGBColorSpace; tex.anisotropy = 8;
    add(T, group, new T.PlaneGeometry(130, 130), new T.MeshStandardMaterial({ color, map: tex, roughness: wood ? 0.62 : 0.95, metalness: 0 }), 0, 0, z);
    if (tool) {                                                       // a watchmaker's screwdriver lying on the bench
      const g = new T.Group(); g.position.set(-0.4, -4.9, z + 0.2); g.rotation.z = 0.18; group.add(g);
      const along = (r0, r1, len) => new T.CylinderGeometry(r0, r1, len, 24).rotateZ(Math.PI / 2);
      add(T, g, along(0.18, 0.18, 2.4), metal(T, "#8c2f2f", 0.4, 0.5), -1.4); add(T, g, along(0.2, 0.2, 0.25), metal(T, STEEL, 0.3), -0.2); add(T, g, along(0.05, 0.07, 1.9), metal(T, STEEL, 0.25), 0.85);
    }
    const lamp = new T.PointLight(lampColor, 1, 0, 0); lamp.position.set(...(soft ? [-12, 8, 4] : [-6, 7, 10])); group.add(lamp);      // decay 0: an even, warm fill
    const fill = new T.AmbientLight(lampColor, 0); group.add(fill);
    return { group, backdrop: true, update: (get) => { const k = get("lamp", 1); lamp.intensity = (soft ? 1.2 : 1.5) * k; fill.intensity = soft ? 0.8 * k : 0; } };
  },

  // the complete watch. shell = case and dial; `step` = degrees the seconds hand moves per tick
  watch(ctx, p) {
    const { step = 1, sec0 = 0, bounds = [0, 0, 3.0], focus = null } = p, T = ctx.THREE, group = new T.Group(), mv = core(T, group, p), frame = framing(bounds, focus, 1);
    const part = (name) => { const g = new T.Group(); g.name = name; g.userData.explode = 0; group.add(g); return g; };
    const casing = part("case"), silver = metal(T, "#c4cad2", 0.2); casing.userData.shell = true;
    const prof = [[2.43, -0.78], [2.75, -0.76], [2.95, -0.45], [2.97, 0.35], [2.8, 0.75], [2.55, 0.92], [2.43, 0.8], [2.43, -0.78]].map(([x, y]) => new T.Vector2(x, y));
    add(T, casing, new T.LatheGeometry(prof, 128).rotateX(Math.PI / 2), silver);
    for (const sx of [-1, 1]) for (const sy of [-1, 1]) add(T, casing, new T.BoxGeometry(0.42, 1.1, 0.7), silver, sx * 1.42, sy * 2.95, -0.3);
    const strap = part("strap"), leather = new T.MeshStandardMaterial({ color: "#4b2a1a", roughness: 0.8 }), thread = new T.MeshStandardMaterial({ color: "#d9b78a", roughness: 0.9 });
    for (const s of [-1, 1]) { add(T, strap, new T.BoxGeometry(2.36, 5, 0.26), leather, 0, s * 5.4, -0.5); for (const x of [-1.04, 1.04]) add(T, strap, new T.BoxGeometry(0.035, 4.8, 0.02), thread, x, s * 5.45, -0.365); }

    const dial = part("dial"), white = new T.MeshStandardMaterial({ color: "#f3efe4", roughness: 0.45 }); dial.userData.shell = true;
    add(T, dial, rod(T, 2.42, 0.5, 0.54, 128), new T.MeshStandardMaterial({ color: "#1f3c68", roughness: 0.38, metalness: 0.45 }));
    for (let i = 0; i < 60; i++) {
      const a = (i * TAU) / 60, big = i % 5 === 0, len = big ? 0.36 : 0.12, r = 2.32 - len / 2;
      const m = add(T, dial, new T.BoxGeometry(big ? 0.09 : 0.025, len, big ? 0.05 : 0.015), white, r * Math.sin(a), r * Math.cos(a), 0.555); m.rotation.z = -a;
    }
    const hands = part("hands"), hour = hand(T, 1.25, 0.1, 0.25, "#f3efe4", 0.6), minute = hand(T, 1.95, 0.075, 0.3, "#f3efe4", 0.66), second = hand(T, 2.18, 0.026, 0.6, "#ff5a2a", 0.72); hands.add(hour, minute, second);
    const crystal = part("crystal"), glass = new T.MeshStandardMaterial({ color: "#ffffff", roughness: 0.04, metalness: 0, transparent: true, opacity: 0.05, depthWrite: false }); add(T, crystal, rod(T, 2.44, 0.86, 0.9, 96), glass);
    const crown = part("crown"); crown.position.set(3.02, 0, 0);
    add(T, crown, slab(T, gearShape(T, { n: 24, r: 0.38, m: 0.04 }), 0, 0.42, 0.02).rotateY(Math.PI / 2), metal(T, "#d5dae1", 0.22)); add(T, crown, rod(T, 0.07, -0.9, 0.05).rotateY(Math.PI / 2), metal(T, STEEL, 0.3));

    return { group, outline: frame.out, update: (get, time) => {
      const e = mv.update(get, time, p), spread = get("spread", 0), ghost = Number(get("ghost", 0)), race = get("race", 0);
      frame.set(clamp(get("zoom", 0)));
      dial.position.z = spread * LAYER.dial; hands.position.z = spread * LAYER.hands; crystal.position.z = spread * LAYER.crystal;
      minute.rotation.z = -(48 * RAD + TAU * race); hour.rotation.z = -(304 * RAD + (TAU * race) / 12); second.rotation.z = -(sec0 + step * e.steps) * RAD - TAU * get("spin", 0);
      crown.rotation.x = TAU * get("crown", 0);
      for (const g of [casing, dial]) g.traverse((m) => { m.castShadow = ghost < 0.3; });
      crystal.traverse((m) => { m.castShadow = false; });
    } };
  },

  // the bare movement, `size` times larger. parts: which ones to build; bridge: "train" or "pallet" (a shell)
  movement(ctx, p) {
    const { size = 1, bounds = [0, 0, 2.4], focus = null, closeOn = null } = p, T = ctx.THREE, group = new T.Group(), mv = core(T, group, p), frame = framing(bounds, focus, size, closeOn);
    group.scale.setScalar(size);
    return { group, outline: frame.out, update: (get, time) => { mv.update(get, time, p); frame.set(clamp(get("zoom", 0)), clamp(get("close", 0))); } };
  },

  // the mainspring barrel on its own, closed by a lid. free 0: the centre is turned and the drum stands still (winding); free 1: the centre is held and the drum turns
  barrel(ctx, { size = 1, peak = 1 }) {
    const T = ctx.THREE, group = new T.Group(), frame = framing([0, 0, 2.2], null, size); group.scale.setScalar(size);
    const part = (name, shell) => { const g = new T.Group(); g.name = name; g.userData.explode = 0; if (shell) g.userData.shell = true; group.add(g); return g; };
    const drum = part("drum", true), lid = part("lid", true), coil = part("mainspring"), arbor = part("arbor"), tags = part("tags"), m = metal(T, "#c98f3c", 0.3);
    add(T, drum, slab(T, gearShape(T, { n: 64, r: 2.1, m: 0.066, hole: 1.8 }), -0.52, 0.2, 0.012), m);
    add(T, drum, slab(T, annulus(T, 1.78, 1.94), -0.5, 0.92, 0.01), m); add(T, drum, rod(T, 1.9, -0.56, -0.46, 96), metal(T, "#8a6128", 0.45));
    add(T, drum, new T.BoxGeometry(0.16, 0.3, 0.8), m, 1.72, 0.06, -0.06);                 // the hook that holds the outer end of the spring
    add(T, lid, slab(T, annulus(T, 0.36, 1.93), 0.42, 0.1, 0.015), metal(T, "#d9a24c", 0.26)); add(T, lid, slab(T, annulus(T, 1.3, 1.38), 0.5, 0.03, 0.005), metal(T, "#a87430", 0.35));
    const spring = mainspring(T, { r0: 0.4, r1: 1.7, h: 0.84, t: 0.045, z: -0.02 }); spring.mesh.userData.cap = "#c3d6f0"; coil.add(spring.mesh);
    // both start above the drum floor (z -0.46), so their solid cut faces are not hidden by it
    add(T, arbor, rod(T, 0.36, -0.44, 0.62, 48), metal(T, "#7d8794", 0.3)); const slot = add(T, arbor, new T.BoxGeometry(0.5, 0.12, 0.97), metal(T, "#2c323b", 0.4), 0.12, 0, 0.065); slot.userData.cap = "#20262f";
    tag(T, tags, "coil", -0.85, -0.75, 0); tag(T, tags, "rim", 1.35, -1.32, 0);
    return { group, outline: frame.out, update: (get) => {
      const w = clamp(get("wind", 0.4)), free = clamp(get("free", 0)), top = spring.turns(peak), now = spring.turns(w), d = TAU * (top - now) * free;
      spring.set(w); drum.rotation.z = coil.rotation.z = lid.rotation.z = d; arbor.rotation.z = TAU * now + d; glow(coil, get("glow", 0));
    } };
  },

  // the same kind of spring pulled out: a long, thin, wavy metal ribbon, still rolled up at its end. on 0..1 slides it in from the left
  strip(ctx, { tail = 9, curl = 7.5, tall = 0.8, endX = 1.3 }) {
    const T = ctx.THREE, group = new T.Group(), SEG = 500, L = tail + curl, ds = L / SEG, g = new T.BoxGeometry(L, tall, 0.03, SEG, 1, 1), q = g.attributes.position;
    const path = []; let x = 0, z = 0, th = 0, x1 = 0;
    for (let i = 0; i <= SEG; i++) {
      const s = i * ds, u = clamp((s - tail) / curl);
      if (s < tail) { th = 0.38 * Math.sin((s - tail) * 1.3); x1 = x; } else th += ds / (0.6 - 0.4 * u);       // the roll gets tighter toward its centre
      path.push([x, z, th]); x += Math.cos(th) * ds; z += Math.sin(th) * ds;
    }
    for (let i = 0; i < q.count; i++) { const [px, pz, a] = path[Math.round((q.getX(i) + L / 2) / ds)], t = q.getZ(i); q.setX(i, px - x1 - Math.sin(a) * t); q.setZ(i, pz + Math.cos(a) * t); }
    g.computeVertexNormals();
    const m = add(T, group, g, metal(T, "#a9c0e0", 0.25));
    return { group, outline: [[0, 0, 0]], update: (get, time) => { const on = clamp(get("on", 0)); group.visible = on > 0.01; m.position.x = endX - 8 * (1 - on); m.rotation.x = -0.5 + 0.06 * Math.sin(time * 0.9); } };
  },

  // the balance wheel seen from its other side, with the hairspring in front. cock = the bridge that holds it (a shell); arc = how far it swings each way
  balance(ctx, p) {
    const { radius: R = 2, cock = false, arc = false, rate = 0, focus = null } = p, T = ctx.THREE, group = new T.Group(), frame = framing([0, 0, (arc ? 1.24 : 1.08) * R], focus, 1);
    const wheel = balanceWheel(T, R, 0); wheel.name = "wheel"; wheel.userData.explode = 0; add(T, wheel, rod(T, 0.05 * R, -0.3 * R, 0.4 * R), metal(T, STEEL, 0.2)); group.add(wheel);
    const spring = new T.Group(); spring.name = "hairspring"; spring.userData.explode = [0, 0, 1]; const hair = hairspring(T, { r0: 0.1 * R, r1: 0.6 * R, h: 0.09 * R, t: 0.015 * R, z: 0.24 * R }); spring.add(hair.mesh);
    add(T, spring, new T.BoxGeometry(0.07 * R, 0.1 * R, 0.14 * R), metal(T, STEEL, 0.3), 0.62 * R, 0, 0.26 * R); group.add(spring);
    tag(T, spring, "coil", -0.36 * R, 0.12 * R, 0.28 * R);
    const tags = new T.Group(); tags.name = "tags"; tags.userData.explode = 0; tag(T, tags, "rim", -0.66 * R, -0.66 * R, 0.07 * R); group.add(tags);
    let shell = null;
    if (cock) {
      shell = new T.Group(); shell.name = "cock"; shell.userData.shell = true; shell.userData.explode = 0; group.add(shell);
      const s = new T.Shape(); s.absarc(0, 0, 0.3 * R, 2.3, 5.5, false); s.lineTo(1.35 * R, 0.35 * R); s.lineTo(0.75 * R, 1.25 * R); s.closePath();
      add(T, shell, slab(T, s, 0.42 * R, 0.14 * R, 0.015 * R), metal(T, "#aab2bd", 0.32)); add(T, shell, rod(T, 0.12 * R, 0.52 * R, 0.585 * R), metal(T, GOLD, 0.25));
      add(T, shell, rod(T, 0.07 * R, 0.53 * R, 0.6 * R), new T.MeshStandardMaterial({ color: RUBY, roughness: 0.12 })); add(T, shell, rod(T, 0.09 * R, 0.5 * R, 0.59 * R), metal(T, BLUE, 0.25), 0.84 * R, 0.66 * R);
    }
    const arcs = arc ? [Math.PI / 2, -Math.PI / 2].map((a0) => add(T, group, new T.RingGeometry(1.15 * R, 1.21 * R, 90, 1, a0, Math.PI), new T.MeshBasicMaterial({ color: "#ffb347", side: T.DoubleSide }), 0, 0, 0.02)) : [];
    return { group, outline: frame.out, update: (get, time) => {
      const amp = get("amp", 120), a = amp * RAD * Math.sin(Math.PI * (get("beat", 0) + rate * time)), on = clamp(get("on", 1));
      wheel.rotation.z = a; hair.set(a); frame.set(clamp(get("zoom", 0))); glow(wheel, get("glow", 0)); glow(spring, get("glow_spring", 0));
      group.visible = on > 0.01; group.scale.setScalar(Math.max(1e-3, on));
      const k = Math.round(90 * clamp(amp / 180));                          // the arc grows from the top, the same amount each way
      if (arcs.length) { arcs[0].geometry.setDrawRange(0, 6 * k); arcs[1].geometry.setDrawRange(6 * (90 - k), 6 * k); for (const m of arcs) m.castShadow = false; }
      if (shell) { const off = clamp(get("cock_off", 0)); shell.position.set(2.6 * R * off, 1.7 * R * off, 0.5 * R * off); shell.visible = off < 0.99; }      // the bridge is lifted away to the upper right
    } };
  },

  // a clock pendulum: rod and brass bob hanging from a pivot, swinging with the same `beat` as the balance beside it
  pendulum(ctx, { length = 2, bob = 0.42 }) {
    const T = ctx.THREE, group = new T.Group(), swing = new T.Group(), brass = metal(T, BRASS, 0.24); group.add(swing);
    add(T, group, new T.BoxGeometry(1.1, 0.16, 0.5), metal(T, DARK, 0.5), 0, 0.1, 0); add(T, group, rod(T, 0.07, -0.1, 0.4), metal(T, STEEL, 0.25));
    add(T, swing, new T.CylinderGeometry(0.12 * bob, 0.12 * bob, length, 16).translate(0, -length / 2, 0.2), metal(T, STEEL, 0.25));
    add(T, swing, new T.SphereGeometry(bob, 48, 32).scale(1, 1, 0.35), brass, 0, -length, 0.2);
    const outline = [[-0.9, -length - bob, 0.2], [0.9, -length - bob, 0.2]];
    return { group, outline, update: (get) => { const on = clamp(get("on", 0)); group.visible = on > 0.01; group.scale.setScalar(Math.max(1e-3, on)); swing.rotation.z = get("amp", 22) * RAD * Math.sin(Math.PI * get("beat", 0)); } };
  },
};

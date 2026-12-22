// Props for this topic, made in code only: an old tube monitor whose screen shows a system clock, the desk it stands on
// (with a desktop case, keyboard, mouse and mug), rows of the same computers behind it, and the office around them at night.
// Every frame is a pure function of time: no clock, no unseeded randomness, nothing loaded from files.
// Scale: the desk top is y = 0 and a monitor is about 2.7 units wide.

const FONT = 'Consolas, "Courier New", monospace';
const GOOD = "#8fe8c0", BAD = "#ff6a45";
const clamp = (x) => Math.min(1, Math.max(0, x));

// a rounded rectangle outline, centred on 0,0 (Cls = THREE.Shape, or THREE.Path for a hole)
function rounded(Cls, w, h, r) {
  const s = new Cls(), x = w / 2, y = h / 2;
  s.moveTo(-x + r, -y); s.lineTo(x - r, -y); s.quadraticCurveTo(x, -y, x, -y + r);
  s.lineTo(x, y - r); s.quadraticCurveTo(x, y, x - r, y);
  s.lineTo(-x + r, y); s.quadraticCurveTo(-x, y, -x, y - r);
  s.lineTo(-x, -y + r); s.quadraticCurveTo(-x, -y, -x + r, -y);
  return s;
}

// the three shapes every monitor is made of; the origin is the middle of the foot, the screen faces +z
const MID = 1.3, SCREEN_Y = 1.4;
function monitorParts(THREE) {
  const front = rounded(THREE.Shape, 2.62, 2.12, 0.16), hole = rounded(THREE.Path, 2.24, 1.7, 0.14);
  hole.curves.forEach((c) => ["v0", "v1", "v2"].forEach((k) => { if (c[k]) c[k].y += SCREEN_Y - MID; }));
  front.holes.push(hole);
  const bezel = new THREE.ExtrudeGeometry(front, { depth: 0.3, bevelEnabled: true, bevelSize: 0.04, bevelThickness: 0.04, bevelSegments: 3, curveSegments: 8 });
  bezel.translate(0, MID, 0.18);
  // the deep back of the tube, narrowing away from the viewer
  const depth = 1.5, shell = new THREE.ExtrudeGeometry(rounded(THREE.Shape, 2.6, 2.1, 0.18), { depth, steps: 8, bevelEnabled: false, curveSegments: 8 });
  const p = shell.attributes.position;
  for (let i = 0; i < p.count; i++) { const u = p.getZ(i) / depth, s = 0.6 + 0.4 * Math.min(1, u * 1.5); p.setXYZ(i, p.getX(i) * s, p.getY(i) * s, p.getZ(i)); }
  shell.translate(0, MID, 0.16 - depth); shell.computeVertexNormals();
  // the bulging glass
  const glass = new THREE.PlaneGeometry(2.24, 1.7, 28, 20), q = glass.attributes.position;
  for (let i = 0; i < q.count; i++) { const x = q.getX(i) / 1.12, y = q.getY(i) / 0.85; q.setZ(i, 0.1 * (1 - (x * x + y * y) / 2)); }
  glass.translate(0, SCREEN_Y, 0.33);
  return { bezel, shell, glass };
}

function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }
function colorTexture(THREE, c) { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }

// scan lines and darker corners, so the picture reads as a tube
function tube(g, w, h) {
  g.fillStyle = "rgba(0,0,0,.16)"; for (let y = 0; y < h; y += 6) g.fillRect(0, y, w, 2);
  const v = g.createRadialGradient(w / 2, h / 2, h * 0.45, w / 2, h / 2, w * 0.66); v.addColorStop(0, "rgba(0,0,0,0)"); v.addColorStop(1, "rgba(0,0,0,.6)");
  g.fillStyle = v; g.fillRect(0, 0, w, h);
}

function woodTexture(THREE, R, base) {
  const c = canvas(512, 512), g = c.getContext("2d"); g.fillStyle = base; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 700; i++) { g.fillStyle = `rgba(${R() < 0.6 ? "30,14,4" : "255,205,150"},${0.03 + R() * 0.07})`; g.fillRect(R() * 512 - 120, R() * 512, 90 + R() * 420, 1 + R() * 2.5); }
  return colorTexture(THREE, c);
}

// walls, floors and glass must not block the light; called on the first frame because the director switches shadows on for everything
function noShadow(meshes) { for (const m of meshes) m.castShadow = false; }

export const PROPS = {
  // The hero: a tube monitor showing a system clock.
  // params: clocks [t-2, t-1, last, after], days [before, after], years [before, after]
  // anim: tick 0..3 (which clock line is shown, 3 = after the roll-over), utc / day / year 0..1 (that line lights up),
  //       bar 0..1 (how much of the last second has passed), glitch 0..1 (the picture tears)
  crt(ctx, { clocks = ["", "", "", ""], days = ["", ""], years = ["", ""], shell = "#cfc3a6" }) {
    const { THREE } = ctx, group = new THREE.Group(), parts = monitorParts(THREE);
    const plastic = new THREE.MeshStandardMaterial({ color: shell, roughness: 0.62 });
    const dark = new THREE.MeshStandardMaterial({ color: "#2b2a28", roughness: 0.8 });
    const add = (geo, m, x = 0, y = 0, z = 0) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); group.add(o); return o; };
    add(parts.bezel, plastic); add(parts.shell, plastic);
    add(new THREE.CylinderGeometry(0.72, 0.82, 0.12, 48), plastic, 0, 0.06, -0.25);
    add(new THREE.CylinderGeometry(0.42, 0.55, 0.2, 32), plastic, 0, 0.18, -0.25);
    for (let i = 0; i < 9; i++) add(new THREE.BoxGeometry(1.5, 0.03, 0.04), dark, 0, MID + 1.045, -0.05 - i * 0.055);      // cooling slots on top
    for (let i = 0; i < 3; i++) { const k = add(new THREE.CylinderGeometry(0.045, 0.045, 0.06, 20), dark, 0.55 + i * 0.16, 0.37, 0.53); k.rotation.x = Math.PI / 2; }
    const ledM = new THREE.MeshBasicMaterial({ color: GOOD }); add(new THREE.BoxGeometry(0.1, 0.035, 0.03), ledM, 1.06, 0.37, 0.53);

    const W = 1024, H = 768, buf = canvas(W, H), out = canvas(W, H), b = buf.getContext("2d"), g = out.getContext("2d");
    const tex = colorTexture(THREE, out), glass = add(parts.glass, new THREE.MeshBasicMaterial({ map: tex }));
    const light = new THREE.PointLight(GOOD, 5, 8, 1.6); light.position.set(0, 1.2, 1.7); group.add(light);
    const good = new THREE.Color(GOOD), bad = new THREE.Color(BAD);

    const draw = (s, time) => {
      const after = s.tick === 3, c = after ? BAD : GOOD;
      const line = (text, size, x, y, a, align = "center") => { b.globalAlpha = a; b.fillStyle = c; b.textAlign = align; b.font = `bold ${size}px ${FONT}`; b.fillText(text, x, y); b.globalAlpha = 1; };
      const bg = b.createLinearGradient(0, 0, 0, H); bg.addColorStop(0, after ? "#1f0b07" : "#08201a"); bg.addColorStop(1, after ? "#120504" : "#04120e");
      b.fillStyle = bg; b.fillRect(0, 0, W, H); b.textBaseline = "alphabetic";
      line("SYSTEM CLOCK" + (s.cursor ? "_" : ""), 46, 84, 98, 0.75, "left");
      b.globalAlpha = 0.14 + 0.86 * s.utc; b.fillStyle = c; b.fillRect(752, 40, 186, 84); b.globalAlpha = 1;          // the UTC tag
      b.fillStyle = "#06140f"; b.textAlign = "center"; b.font = `bold 72px ${FONT}`; b.fillText("UTC", 845, 106);
      line(clocks[s.tick], 176, W / 2, 262, 1);
      line(days[after ? 1 : 0], 104 + 28 * s.day, W / 2, 396, 0.16 + 0.84 * s.day);                                  // grows as it is spoken
      line(years[after ? 1 : 0], 250 + 20 * s.year, W / 2, 622, 0.12 + 0.88 * s.year);
      b.globalAlpha = 0.22; b.fillStyle = c; b.fillRect(92, 672, 840, 26); b.globalAlpha = 1; b.fillRect(92, 672, 840 * (after ? 1 : s.bar), 26);
      g.drawImage(buf, 0, 0);
      if (s.glitch > 0.01) {                                             // torn strips, new ones 14 times a second
        const R = ctx.rng(100 + Math.floor(time * 14));
        for (let i = 0; i < 12; i++) { const y = Math.floor(R() * H), h = 10 + Math.floor(R() * 60), dx = (R() - 0.5) * 170 * s.glitch; g.drawImage(buf, 0, y, W, Math.min(h, H - y), dx, y, W, Math.min(h, H - y)); }
      }
      tube(g, W, H); tex.needsUpdate = true;
    };
    let last = "";
    return {
      group, outline: [[-1.35, 0.05, 0.5], [1.35, 0.05, 0.5], [-1.35, 2.4, 0.5], [1.35, 2.4, 0.5]],
      update: (get, time) => {
        const s = { tick: Math.max(0, Math.min(3, Math.round(get("tick", 0)))), utc: clamp(get("utc", 0)), day: clamp(get("day", 0)), year: clamp(get("year", 0)),
          bar: clamp(get("bar", 0)), glitch: clamp(get("glitch", 0)), cursor: Math.floor(time * 2) % 2 === 0 };
        const key = [s.tick, s.utc.toFixed(3), s.day.toFixed(3), s.year.toFixed(3), s.bar.toFixed(4), s.glitch.toFixed(3), s.cursor, s.glitch > 0.01 ? Math.floor(time * 14) : 0].join("|");
        if (key !== last) { last = key; draw(s, time); }
        const c = s.tick === 3 ? bad : good; light.color.copy(c); ledM.color.copy(c);
        light.intensity = (s.tick === 3 ? 2.3 : 5) + 3 * s.glitch * Math.sin(time * 40) * (s.tick === 3 ? 0.5 : 1);   // the red screen must not dye the case
        glass.castShadow = false;
      },
    };
  },

  // the hero's desk: wooden top, a flat desktop case for the monitor to stand on (its top is y = 0.6), keyboard, mouse, mug
  desk(ctx, { width = 7, floor = -4.5, shell = "#c8bc9f" }) {
    const { THREE } = ctx, R = ctx.rng(17), group = new THREE.Group();
    const wood = new THREE.MeshStandardMaterial({ map: woodTexture(THREE, R, "#7a5434"), roughness: 0.55 });
    const plastic = new THREE.MeshStandardMaterial({ color: shell, roughness: 0.65 }), keyM = new THREE.MeshStandardMaterial({ color: "#e4dcc6", roughness: 0.6 });
    const dark = new THREE.MeshStandardMaterial({ color: "#24231f", roughness: 0.8 }), steel = new THREE.MeshStandardMaterial({ color: "#4a4f57", roughness: 0.45, metalness: 0.6 });
    const add = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); group.add(o); return o; };
    add(new THREE.BoxGeometry(width, 0.18, 4.4), wood, 0, -0.09, 0.5);
    for (const x of [-width / 2 + 0.3, width / 2 - 0.3]) for (const z of [-1.4, 2.4]) add(new THREE.BoxGeometry(0.16, -floor - 0.18, 0.16), steel, x, (floor - 0.18) / 2, z);
    // case: rounded front, two drive slots, air slots, a power light
    const body = new THREE.ExtrudeGeometry(rounded(THREE.Shape, 3.1, 0.52, 0.06), { depth: 2.1, bevelEnabled: true, bevelSize: 0.03, bevelThickness: 0.03, bevelSegments: 2 });
    add(body, plastic, 0, 0.31, -1.45);
    for (const y of [0.42, 0.24]) { add(new THREE.BoxGeometry(0.95, 0.12, 0.03), keyM, 0.85, y, 0.69); add(new THREE.BoxGeometry(0.8, 0.025, 0.04), dark, 0.85, y, 0.7); }
    for (let i = 0; i < 8; i++) add(new THREE.BoxGeometry(0.03, 0.3, 0.03), dark, -1.3 + i * 0.09, 0.31, 0.685);
    const led = add(new THREE.BoxGeometry(0.07, 0.04, 0.03), new THREE.MeshBasicMaterial({ color: "#7dffa8" }), 0.1, 0.31, 0.69);
    // keyboard: a wedge with separate keys
    const kb = new THREE.Group(); kb.position.set(-0.15, 0.09, 1.75); kb.rotation.x = 0.07; group.add(kb);
    kb.add(new THREE.Mesh(new THREE.BoxGeometry(2.6, 0.12, 0.95), plastic));
    const spots = []; for (let r = 0; r < 5; r++) for (let c = 0; c < 15; c++) if (r < 4 || c < 3 || c > 11) spots.push([-1.13 + c * 0.161, 0.09, -0.33 + r * 0.165]);
    const keys = new THREE.InstancedMesh(new THREE.BoxGeometry(0.135, 0.07, 0.135), keyM, spots.length), d = new THREE.Object3D();
    spots.forEach((p, i) => { d.position.set(...p); d.updateMatrix(); keys.setMatrixAt(i, d.matrix); }); kb.add(keys);
    const space = new THREE.Mesh(new THREE.BoxGeometry(1.42, 0.07, 0.135), keyM); space.position.set(0, 0.09, 0.33); kb.add(space);
    const mouse = add(new THREE.SphereGeometry(0.2, 28, 18), plastic, 1.75, 0.05, 1.75); mouse.scale.set(0.8, 0.6, 1.25);
    const prof = [[0, 0], [0.24, 0], [0.26, 0.04], [0.26, 0.56], [0.23, 0.56], [0.23, 0.08], [0, 0.08]].map(([x, y]) => new THREE.Vector2(x, y));
    const mugM = new THREE.MeshStandardMaterial({ color: "#2f5d7c", roughness: 0.35, side: THREE.DoubleSide });
    add(new THREE.LatheGeometry(prof, 36), mugM, -2.35, 0, 1.1);
    add(new THREE.TorusGeometry(0.16, 0.035, 10, 28), mugM, -2.65, 0.3, 1.1);
    return { group, backdrop: true, update: (get, time) => { led.visible = Math.floor(time * 3) % 3 !== 0; } };
  },

  // rows of the same computers on long desks behind the hero.
  // params: years [before, after], clocks [before, after]; anim: lit 0..1 (screens wake, nearest first), flip 0..1 (they roll over, nearest first)
  fleet(ctx, { years = ["", ""], clocks = ["", ""], rows = 4, gap = 6, first = -6, floor = -4.5 }) {
    const { THREE } = ctx, R = ctx.rng(23), group = new THREE.Group(), parts = monitorParts(THREE);
    const face = (year, clock, c, bg) => {
      const cv = canvas(512, 384), g = cv.getContext("2d"); g.fillStyle = bg; g.fillRect(0, 0, 512, 384);
      g.fillStyle = c; g.textAlign = "center"; g.font = `bold 200px ${FONT}`; g.fillText(year, 256, 204); g.font = `bold 72px ${FONT}`; g.fillText(clock, 256, 306);
      tube(g, 512, 384); return colorTexture(THREE, cv);
    };
    const before = face(years[0], clocks[0], GOOD, "#08201a"), after = face(years[1], clocks[1], BAD, "#230c07");
    const spots = [];
    for (let r = 0; r < rows; r++) for (const x of r % 2 ? [0, -3.6, 3.6, -7.2, 7.2] : [-1.9, 1.9, -5.4, 5.4, -8.9, 8.9]) spots.push([x, first - r * gap]);
    const far = Math.max(...spots.map(([x, z]) => Math.hypot(x, z)));
    const d = new THREE.Object3D(), tint = new THREE.Color();
    const many = (geo, mat, y, dz, shade) => {
      const m = new THREE.InstancedMesh(geo, mat, spots.length);
      spots.forEach(([x, z], i) => { d.position.set(x, y, z + dz); d.updateMatrix(); m.setMatrixAt(i, d.matrix); m.setColorAt(i, tint.setScalar(shade[i])); });
      group.add(m);
    };
    const shade = spots.map(() => 0.82 + R() * 0.18), plastic = new THREE.MeshStandardMaterial({ color: "#cfc3a6", roughness: 0.65 });
    many(parts.bezel, plastic, 0.6, 0, shade); many(parts.shell, plastic, 0.6, 0, shade);
    many(new THREE.CylinderGeometry(0.6, 0.8, 0.3, 28), plastic, 0.72, -0.25, shade);
    many(new THREE.BoxGeometry(3.05, 0.58, 2.1), plastic, 0.29, -0.4, shade); many(new THREE.BoxGeometry(2.5, 0.14, 0.9), plastic, 0.08, 1.6, shade);
    const wood = new THREE.MeshStandardMaterial({ map: woodTexture(THREE, R, "#6f4d31"), roughness: 0.6 }), steel = new THREE.MeshStandardMaterial({ color: "#3e434b", roughness: 0.5, metalness: 0.5 });
    for (let r = 0; r < rows; r++) {
      const z = first - r * gap, top = new THREE.Mesh(new THREE.BoxGeometry(21.5, 0.16, 3.9), wood); top.position.set(0, -0.08, z + 0.35); group.add(top);
      for (const x of [-10.4, -3.5, 3.5, 10.4]) { const leg = new THREE.Mesh(new THREE.BoxGeometry(0.14, -floor - 0.16, 3.2), steel); leg.position.set(x, (floor - 0.16) / 2, z + 0.35); group.add(leg); }
    }
    const screens = spots.map(([x, z]) => {
      const mat = new THREE.MeshBasicMaterial({ map: before }), m = new THREE.Mesh(parts.glass, mat); m.position.set(x, 0.6, z); group.add(m);
      return { m, mat, order: Math.hypot(x, z) / far };
    });
    return { group, backdrop: true, update: (get) => {
      const lit = clamp(get("lit", 1)), flip = clamp(get("flip", 0));
      for (const s of screens) {
        const wake = clamp((lit * 1.4 - s.order) / 0.4), f = flip * 1.35 - s.order;       // f > 0: this one has rolled over
        const pop = f > 0 && f < 0.3 ? 1 - f / 0.3 : 0;
        s.mat.map = f > 0 ? after : before; s.mat.color.setScalar((0.1 + 0.9 * wake) * (1 + 0.45 * pop)); s.m.castShadow = false;
      }
    } };
  },

  // the office at night: carpet tiles, painted walls, a ceiling with light panels, windows over a dark city
  office(ctx, { half = 12, back = -32, front = 16, floor = -4.5, ceiling = 8.5 }) {
    const { THREE } = ctx, R = ctx.rng(71), group = new THREE.Group(), meshes = [];
    const depth = front - back, mid = (front + back) / 2, tall = ceiling - floor;
    const cv = canvas(512, 512), g = cv.getContext("2d");
    for (let i = 0; i < 4; i++) for (let j = 0; j < 4; j++) { const v = (i + j) % 2 ? 58 : 66; g.fillStyle = `rgb(${v},${v + 8},${v + 22})`; g.fillRect(i * 128, j * 128, 127, 127); }
    for (let i = 0; i < 9000; i++) { g.fillStyle = `rgba(${R() < 0.5 ? "0,0,0" : "190,205,235"},.1)`; g.fillRect(R() * 512, R() * 512, 2, 2); }
    const carpet = colorTexture(THREE, cv); carpet.wrapS = carpet.wrapT = THREE.RepeatWrapping; carpet.repeat.set(half * 2 / 8, depth / 8);
    const plane = (w, h, mat, pos, rot) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), mat); m.position.set(...pos); m.rotation.set(...rot); group.add(m); meshes.push(m); return m; };
    const paint = new THREE.MeshStandardMaterial({ color: "#6d7f92", roughness: 0.92 }), white = new THREE.MeshStandardMaterial({ color: "#8d949c", roughness: 0.95 });
    plane(half * 2, depth, new THREE.MeshStandardMaterial({ map: carpet, roughness: 0.97 }), [0, floor, mid], [-Math.PI / 2, 0, 0]);
    plane(half * 2, depth, white, [0, ceiling, mid], [Math.PI / 2, 0, 0]);
    plane(half * 2, tall, paint, [0, floor + tall / 2, back], [0, 0, 0]);
    plane(depth, tall, paint, [-half, floor + tall / 2, mid], [0, Math.PI / 2, 0]); plane(depth, tall, paint, [half, floor + tall / 2, mid], [0, -Math.PI / 2, 0]);
    // light panels in the ceiling
    const panel = new THREE.MeshBasicMaterial({ color: new THREE.Color("#ffe9c8").multiplyScalar(1.05) });
    for (const x of [-6, 0, 6]) for (let z = back + 5; z < front - 3; z += 7) plane(2.6, 1.1, panel, [x, ceiling - 0.03, z], [Math.PI / 2, 0, 0]);
    // windows: towers with a few lit rooms
    const wv = canvas(512, 512), w = wv.getContext("2d"), sky = w.createLinearGradient(0, 0, 0, 512); sky.addColorStop(0, "#0a1330"); sky.addColorStop(1, "#2c3d68"); w.fillStyle = sky; w.fillRect(0, 0, 512, 512);
    for (let i = 0; i < 11; i++) { const bw = 46 + R() * 50, bh = 130 + R() * 260, bx = i * 48 - 20; w.fillStyle = `rgb(${10 + R() * 12 | 0},${14 + R() * 12 | 0},${28 + R() * 16 | 0})`; w.fillRect(bx, 512 - bh, bw, bh);
      for (let y = 512 - bh + 10; y < 500; y += 17) for (let x = bx + 6; x < bx + bw - 9; x += 13) if (R() < 0.3) { w.fillStyle = R() < 0.75 ? "#d9a860" : "#9fb8dc"; w.fillRect(x, y, 6, 8); } }
    const view = new THREE.MeshBasicMaterial({ map: colorTexture(THREE, wv) }), frame = new THREE.MeshStandardMaterial({ color: "#c9ced4", roughness: 0.6 });
    for (const x of [-8.4, -2.8, 2.8, 8.4]) {
      plane(4.4, 5, view, [x, 4.6, back + 0.05], [0, 0, 0]);
      for (const [bw, bh, dx, dy] of [[4.7, 0.18, 0, 2.5], [4.9, 0.24, 0, -2.55], [0.18, 5, -2.25, 0], [0.18, 5, 2.25, 0], [0.1, 5, 0, 0]]) { const m = new THREE.Mesh(new THREE.BoxGeometry(bw, bh, 0.2), frame); m.position.set(x + dx, 4.6 + dy, back + 0.12); group.add(m); meshes.push(m); }
    }
    // the room's own light: one warm lamp near the hero, softer ones over the rows
    for (const [x, y, z, i, c] of [[-4.5, 6.4, 6, 62, "#ffdfb8"], [3, 7.2, -8, 58, "#ffe6c8"], [-3, 7.2, -20, 58, "#e6ecff"]]) { const l = new THREE.PointLight(c, i, 34, 1.6); l.position.set(x, y, z); group.add(l); }
    let ready = false;
    return { group, backdrop: true, update: () => { if (!ready) { noShadow(meshes); ready = true; } } };
  },
};

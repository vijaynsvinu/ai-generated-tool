// Props for a video about the dry belts: a globe with painted land, air-flow arrows, clouds, rain, gauges and landscapes.
// Every frame is a pure function of the animation values and time. Numbers come in as "fact:" world params.
// Objects that must move are moved on an inner group, so the world entry's "at" and "scale" stay as written.
const TAU = Math.PI * 2, RAD = Math.PI / 180;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const tiny = (o, v) => { o.visible = v > 0.001; o.scale.setScalar(Math.max(1e-6, v)); };

function std(T, color, rough = 0.85, glow = 0, metal = 0) {
  return new T.MeshStandardMaterial({ color, roughness: rough, metalness: metal, emissive: new T.Color(color), emissiveIntensity: glow });
}
function add(T, g, geo, mat, x = 0, y = 0, z = 0) { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; }
function sub(T, parent) { const g = new T.Group(); parent.add(g); return g; }
const noShadow = (m) => { m.castShadow = false; m.receiveShadow = false; };

// ---------------------------------------------------------------- the globe
// rough coastlines as [longitude, latitude] corners: enough to recognise each continent
const LAND = [
  [[-168, 66], [-140, 70], [-95, 72], [-80, 73], [-64, 60], [-55, 52], [-70, 42], [-76, 35], [-81, 25], [-84, 30], [-97, 28], [-97, 20], [-87, 21], [-83, 10], [-79, 8], [-92, 15], [-105, 20], [-112, 29], [-110, 23], [-117, 32], [-124, 40], [-125, 49], [-136, 58], [-152, 60], [-166, 55]],
  [[-79, 9], [-60, 10], [-50, 0], [-35, -6], [-39, -18], [-48, -28], [-58, -38], [-65, -46], [-69, -55], [-75, -48], [-71, -30], [-70, -18], [-81, -5], [-77, 3]],
  [[-17, 15], [-16, 28], [-6, 36], [10, 37], [19, 30], [32, 31], [37, 22], [43, 12], [51, 12], [40, -3], [40, -16], [33, -27], [20, -35], [14, -23], [12, -6], [9, 4], [-8, 4], [-17, 12]],
  [[-10, 37], [-9, 44], [-2, 49], [5, 54], [11, 64], [25, 71], [60, 70], [100, 77], [140, 72], [180, 68], [162, 60], [142, 54], [130, 42], [122, 31], [108, 20], [105, 10], [99, 8], [98, 16], [90, 22], [80, 9], [73, 20], [66, 25], [57, 26], [50, 30], [48, 30], [56, 24], [52, 17], [43, 13], [35, 28], [34, 36], [27, 37], [23, 36], [13, 45], [3, 43]],
  [[114, -22], [122, -18], [130, -12], [137, -12], [137, -16], [142, -11], [146, -19], [153, -27], [150, -37], [140, -38], [131, -32], [124, -34], [115, -34]],
  [[-55, 60], [-22, 70], [-18, 82], [-60, 83], [-72, 77]],
  [[-180, -72], [-90, -74], [0, -70], [90, -67], [180, -72], [180, -90], [-180, -90]],
];
// the dry regions, hand placed
const DRY = {
  africa: [[[-15, 18], [-14, 27], [-3, 31], [12, 32], [22, 30], [33, 29], [37, 21], [32, 15], [15, 14], [0, 16]]],
  australia: [[[115, -23], [123, -20], [134, -20], [141, -25], [141, -31], [130, -31], [121, -30], [115, -28]]],
  mexico: [[[-113, 30], [-105, 31], [-101, 27], [-102, 22], [-106, 25], [-110, 27]]],
  southwest: [[[-120, 37], [-114, 41], [-108, 38], [-104, 32], [-109, 31], [-115, 33]]],
  rest: [[[35, 30], [47, 30], [56, 24], [55, 18], [45, 14], [38, 22]], [[54, 34], [64, 34], [70, 28], [62, 26], [55, 28]], [[14, -18], [24, -20], [22, -30], [17, -30], [13, -23]], [[-71, -18], [-68, -20], [-69, -30], [-72, -28]]],
};

function paint(T, W, H, draw) {
  const c = document.createElement("canvas"); c.width = W; c.height = H;
  draw(c.getContext("2d"), (lon, lat) => [(lon + 180) / 360 * W, (90 - lat) / 180 * H]);
  const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
}
const path = (g, px, pts) => { g.beginPath(); pts.forEach(([a, b], i) => g[i ? "lineTo" : "moveTo"](...px(a, b))); g.closePath(); };

// a point on a globe of radius r (the same convention as three.js SphereGeometry)
const onGlobe = (T, r, lon, lat) => new T.Vector3(r * Math.cos(lat * RAD) * Math.cos(lon * RAD), r * Math.sin(lat * RAD), -r * Math.cos(lat * RAD) * Math.sin(lon * RAD));

function makeGlobe(ctx, radius) {
  const { THREE: T, rng, fbm2 } = ctx, body = new T.Group(), R = rng(31);
  const map = paint(T, 2048, 1024, (g, px) => {
    g.fillStyle = "#1d5c96"; g.fillRect(0, 0, 2048, 1024);
    for (let i = 0; i < 900; i++) { g.fillStyle = R() < 0.5 ? "rgba(10,50,100,.18)" : "rgba(80,150,200,.12)"; g.beginPath(); g.arc(R() * 2048, R() * 1024, 8 + R() * 36, 0, TAU); g.fill(); }
    LAND.forEach((poly, k) => {
      const ice = k >= 5;
      g.save(); path(g, px, poly); g.fillStyle = ice ? "#e8eef2" : "#4d7f3a"; g.fill(); g.strokeStyle = "#cfe3c4"; g.lineWidth = 2.5; g.stroke(); g.clip();
      if (!ice) for (let i = 0; i < 1800; i++) { const x = R() * 2048, y = R() * 1024, n = fbm2(x * 0.01, y * 0.01); g.fillStyle = n > 0.52 ? "rgba(120,140,60,.45)" : "rgba(30,80,35,.4)"; g.beginPath(); g.arc(x, y, 6 + R() * 14, 0, TAU); g.fill(); }
      g.restore();
    });
  });
  add(T, body, new T.SphereGeometry(radius, 128, 96), new T.MeshStandardMaterial({ map, roughness: 0.82, metalness: 0 }));
  const air = add(T, body, new T.SphereGeometry(radius * 1.03, 96, 64), new T.MeshBasicMaterial({ color: "#9fd0ff", transparent: true, opacity: 0.16, side: T.BackSide, depthWrite: false }));
  return { body, air };
}

// a see-through coloured skin on the globe, its opacity animated
function skin(T, radius, tex) {
  const m = new T.Mesh(new T.SphereGeometry(radius, 128, 96), new T.MeshStandardMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false, roughness: 0.9, emissive: new T.Color("#ffffff"), emissiveMap: tex, emissiveIntensity: 0.35 }));
  return m;
}

// ---------------------------------------------------------------- arrows along a path
function flowArrow(T, pts, { radius = 0.11, color = "#ffb14a", glow = 0.55, streaks = 5 } = {}) {
  const group = new T.Group();
  const curve = new T.CatmullRomCurve3(pts, false, "centripetal");
  const SEG = 180, SIDES = 14;
  const mat = std(T, color, 0.45, glow);
  const tube = add(T, group, new T.TubeGeometry(curve, SEG, radius, SIDES), mat);
  const head = add(T, group, new T.ConeGeometry(radius * 2.5, radius * 5, 24), mat);
  const beadMat = std(T, "#ffffff", 0.3, 0.7);
  const beads = Array.from({ length: streaks }, () => add(T, group, new T.CapsuleGeometry(radius * 0.42, radius * 2.6, 4, 10), beadMat));
  const up = new T.Vector3(0, 1, 0);
  return {
    group, mat,
    set(grow, time, speed = 0.22) {
      group.visible = grow > 0.002;
      if (!group.visible) return;
      const g = clamp(grow);
      tube.geometry.setDrawRange(0, Math.ceil(SEG * g) * SIDES * 6);
      head.position.copy(curve.getPointAt(g));
      head.quaternion.setFromUnitVectors(up, curve.getTangentAt(Math.min(0.999, g)));
      beads.forEach((b, i) => {
        const u = ((i / streaks) + time * speed) % 1, s = u * g;
        b.position.copy(curve.getPointAt(s)); b.position.z += radius * 0.9;
        b.quaternion.setFromUnitVectors(up, curve.getTangentAt(Math.min(0.999, s)));
        b.visible = g > 0.25 && u > 0.04 && u < 0.92;
      });
    },
  };
}

// ---------------------------------------------------------------- soft cloud puffs, rain streaks
function puffs(ctx, { count, spread, size, seed, color = "#f4f7fb" }) {
  const { THREE: T, rng, fbm2 } = ctx, R = rng(seed), group = new T.Group();
  const geo = new T.IcosahedronGeometry(1, 4), p = geo.attributes.position, d = new T.Vector3();
  for (let i = 0; i < p.count; i++) { d.set(p.getX(i), p.getY(i), p.getZ(i)); const s = 0.82 + 0.4 * fbm2(d.x * 2.3 + d.z, d.y * 2.3 + 4); p.setXYZ(i, d.x * s, d.y * s, d.z * s); }
  geo.computeVertexNormals();
  const mat = new T.MeshStandardMaterial({ color, roughness: 1, metalness: 0, emissive: new T.Color("#8fa0b8"), emissiveIntensity: 0.28 });
  const list = Array.from({ length: count }, (_, i) => {
    const u = R() * 2 - 1, v = R() * 2 - 1, w = R() * 2 - 1, edge = 1 - Math.abs(u) * 0.55;
    const m = add(T, group, geo, mat, u * spread[0] / 2, v * spread[1] / 2 * edge, w * spread[2] / 2);
    m.userData = { s: size * (0.55 + R() * 0.6) * (0.6 + edge * 0.5), from: i / count, ph: R() * TAU };
    return m;
  });
  return {
    group, mat,
    set(amount, time) {
      group.visible = amount > 0.002;
      for (const m of list) {
        const k = clamp((amount * 1.35 - m.userData.from) / 0.35);
        tiny(m, m.userData.s * k * (1 + Math.sin(time * 1.3 + m.userData.ph) * 0.035));
      }
    },
  };
}

function streakRain(ctx, { count, width, depth, top, seed }) {
  const { THREE: T, rng } = ctx, R = rng(seed), group = new T.Group();
  const geo = new T.CylinderGeometry(0.028, 0.028, 0.5, 6);
  const mat = new T.MeshBasicMaterial({ color: "#3f86e8", transparent: true, opacity: 0.95, depthWrite: false });
  const mesh = new T.InstancedMesh(geo, mat, count), o = new T.Object3D();
  mesh.frustumCulled = false; group.add(mesh);
  const seeds = Array.from({ length: count }, () => [(R() - 0.5) * width, R(), (R() - 0.5) * depth, 0.85 + R() * 0.4]);
  return {
    group,
    set(amount, time) {
      group.visible = amount > 0.002;
      if (!group.visible) return;
      noShadow(mesh);
      seeds.forEach(([x, ph, z, sp], i) => {
        const u = (ph + time * sp * 1.5) % 1;
        o.position.set(x, top * (1 - u), z); o.scale.setScalar(i / count < amount ? 1 : 1e-6); o.updateMatrix(); mesh.setMatrixAt(i, o.matrix);
      });
      mesh.instanceMatrix.needsUpdate = true;
    },
  };
}

// ---------------------------------------------------------------- plants, rocks, buildings
function tree(ctx, R) {
  const { THREE: T } = ctx, g = new T.Group(), h = 0.6 + R() * 0.6;
  add(T, g, new T.CylinderGeometry(0.05, 0.09, h, 7), std(T, "#5b3d25", 0.95), 0, h / 2, 0);
  const greens = ["#1f6b2c", "#2f8a36", "#175224"];
  for (let i = 0; i < 4; i++) add(T, g, new T.IcosahedronGeometry(0.24 + R() * 0.14, 1), std(T, greens[i % 3], 0.9), (R() - 0.5) * 0.36, h + (R() - 0.3) * 0.3, (R() - 0.5) * 0.36);
  return g;
}
function shrub(ctx, R) {
  const { THREE: T } = ctx, g = new T.Group(), mat = std(T, "#8a7a45", 1);
  for (let i = 0; i < 11; i++) { const m = add(T, g, new T.CylinderGeometry(0.006, 0.018, 0.34 + R() * 0.2, 5), mat, 0, 0.14, 0); m.rotation.set((R() - 0.5) * 1.7, 0, (R() - 0.5) * 1.7); }
  return g;
}
function rock(ctx, R, color = "#9a7652") {
  const { THREE: T } = ctx, m = new T.Mesh(new T.DodecahedronGeometry(0.2, 1), std(T, color, 0.95));
  m.scale.set(1 + R(), 0.45 + R() * 0.5, 1 + R()); m.rotation.y = R() * TAU; return m;
}
function dune(ctx, rx, ry, rz, color = "#d8ae6c") {
  const { THREE: T } = ctx, m = new T.Mesh(new T.SphereGeometry(1, 40, 20, 0, TAU, 0, Math.PI / 2), std(T, color, 0.95));
  m.scale.set(rx, ry, rz); return m;
}

// a mountain with a ragged, snow-capped outline
function peakMesh(ctx, { height, width, seed, snow = 0.68, low = "#5d5248", high = "#8d8176" }) {
  const { THREE: T, fbm2 } = ctx;
  const geo = new T.ConeGeometry(width / 2, height, 72, 48, true), p = geo.attributes.position, cols = new Float32Array(p.count * 3);
  const a = new T.Color(low), b = new T.Color(high), w = new T.Color("#f2f5f8"), c = new T.Color();
  for (let i = 0; i < p.count; i++) {
    const x = p.getX(i), y = p.getY(i), z = p.getZ(i), h = (y + height / 2) / height, ang = Math.atan2(z, x);
    const n = fbm2(Math.cos(ang) * 3 + seed, Math.sin(ang) * 3 + h * 5), k = 1 + (n - 0.48) * 0.75 * (1 - h);
    p.setXYZ(i, x * k, y, z * k);
    c.copy(a).lerp(b, clamp(n * 1.6 - 0.2));
    if (h + (n - 0.5) * 0.35 > snow) c.copy(w);
    cols.set([c.r, c.g, c.b], i * 3);
  }
  geo.setAttribute("color", new T.Float32BufferAttribute(cols, 3)); geo.computeVertexNormals();
  return new T.Mesh(geo, new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, side: T.DoubleSide }));
}

export const PROPS = {
  // the globe. Anim: lon (longitude facing the camera), eq (equator glow), sweep (30 N line drawn round), bandN, bandS, dry (desert patches),
  // bend (poleward path drawn, curving east), spinarrow (arrow showing the spin).
  worldball(ctx, { radius = 2, lat = 30, backdrop = false }) {
    const { THREE: T } = ctx, group = new T.Group(), { body, air } = makeGlobe(ctx, radius);
    group.add(body);
    const spinner = sub(T, body);

    const dryTex = paint(T, 2048, 1024, (g, px) => {
      for (const polys of Object.values(DRY)) for (const poly of polys) { path(g, px, poly); g.fillStyle = "#f0b052"; g.fill(); g.strokeStyle = "#ffe0a0"; g.lineWidth = 4; g.stroke(); }
    });
    const dry = skin(T, radius * 1.004, dryTex); spinner.add(dry);

    const bandTex = (sign) => paint(T, 16, 512, (g) => {
      const y = (90 - sign * lat) / 180 * 512, grad = g.createLinearGradient(0, y - 30, 0, y + 30);
      grad.addColorStop(0, "rgba(255,160,40,0)"); grad.addColorStop(0.5, "rgba(255,160,40,.95)"); grad.addColorStop(1, "rgba(255,160,40,0)");
      g.fillStyle = grad; g.fillRect(0, y - 30, 16, 60);
    });
    const bandN = skin(T, radius * 1.008, bandTex(1)), bandS = skin(T, radius * 1.009, bandTex(-1)); group.add(bandN, bandS);

    const ring = (latDeg, color, thick) => {
      const pts = [];
      for (let i = 0; i <= 120; i++) pts.push(onGlobe(T, radius * 1.015, 200 + i * 3, latDeg));
      const curve = new T.CatmullRomCurve3(pts, false), m = add(T, group, new T.TubeGeometry(curve, 240, thick, 8), std(T, color, 0.4, 0.9));
      return (v) => { m.visible = v > 0.002; m.geometry.setDrawRange(0, Math.ceil(240 * clamp(v)) * 8 * 6); };
    };
    const eqRing = ring(0, "#ffffff", radius * 0.011), line = ring(lat, "#ffd23a", radius * 0.017);

    // the poleward path seen on the spinning globe: starts at the equator, curves east, ends running along the belt
    const bendPts = (sign) => Array.from({ length: 9 }, (_, i) => { const s = i / 8; return onGlobe(T, radius * 1.09, -45 + 85 * s * s, sign * (1 + (lat - 1) * Math.sin(s * Math.PI / 2))); });
    const bend = flowArrow(T, bendPts(1), { radius: radius * 0.036, color: "#e8321e", streaks: 4 });

    // the two polar regions, lit when the poles are named
    const caps = [0, Math.PI - 24 * RAD].map((from) => add(T, group, new T.SphereGeometry(radius * 1.014, 64, 16, 0, TAU, from, 24 * RAD), new T.MeshStandardMaterial({ color: "#f4fbff", emissive: new T.Color("#bfe8ff"), emissiveIntensity: 0.55, transparent: true, opacity: 0, depthWrite: false })));
    group.add(bend.group);

    const spinPts = Array.from({ length: 9 }, (_, i) => onGlobe(T, radius * 1.1, -70 + i * 15, -16));
    const spin = flowArrow(T, spinPts, { radius: radius * 0.02, color: "#e8f4ff", streaks: 3 });
    group.add(spin.group);

    return {
      group, backdrop,
      update: (get, time) => {
        const face = -(get("lon", 20) + 90) * RAD;
        body.rotation.y = face;                              // only the land turns: lines and arrows stay put for the viewer
        noShadow(air); [dry, bandN, bandS].forEach(noShadow);
        eqRing(get("eq", 0)); line(get("sweep", 0));
        caps.forEach((c) => { noShadow(c); c.material.opacity = get("caps", 0); c.visible = c.material.opacity > 0.002; });
        dry.material.opacity = get("dry", 0);
        bandN.material.opacity = get("bandN", 0); bandS.material.opacity = get("bandS", 0);
        bend.group.rotation.y = -Math.PI / 2; bend.set(get("bend", 0), time, 0.3);
        spin.group.rotation.y = -Math.PI / 2; spin.set(get("spinarrow", 0), time, 0.45);
      },
    };
  },

  // a flat relief map of the world, standing upright. Anim: africa, australia, mexico, southwest, rest (regions light), bandN, bandS.
  reliefmap(ctx, { width = 6.4, lat = 30, stretch = 1.7, backdrop = false }) {
    const { THREE: T, rng, fbm2 } = ctx, group = new T.Group(), R = rng(8), top = 75, bottom = -60;
    const height = width * (top - bottom) / 360 * stretch, W = 2048, H = Math.round(W * (top - bottom) / 360 * stretch);
    const canvas = (draw) => {
      const c = document.createElement("canvas"); c.width = W; c.height = H;
      draw(c.getContext("2d"), (lon, la) => [(lon + 180) / 360 * W, (top - la) / (top - bottom) * H]);
      const t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 8; return t;
    };
    const base = canvas((g, px) => {
      g.fillStyle = "#1e5f9a"; g.fillRect(0, 0, W, H);
      LAND.slice(0, 6).forEach((poly) => {
        g.save(); path(g, px, poly); g.fillStyle = "#4f813c"; g.fill(); g.strokeStyle = "#d7e8cc"; g.lineWidth = 3; g.stroke(); g.clip();
        for (let i = 0; i < 2200; i++) { const x = R() * W, y = R() * H; g.fillStyle = fbm2(x * 0.01, y * 0.01) > 0.52 ? "rgba(130,145,65,.45)" : "rgba(30,80,35,.4)"; g.beginPath(); g.arc(x, y, 5 + R() * 12, 0, TAU); g.fill(); }
        g.restore();
      });
    });
    add(T, group, new T.BoxGeometry(width + 0.2, height + 0.2, 0.16), std(T, "#4a3524", 0.7), 0, 0, -0.1);
    add(T, group, new T.PlaneGeometry(width, height), new T.MeshStandardMaterial({ map: base, roughness: 0.75, emissive: new T.Color("#ffffff"), emissiveMap: base, emissiveIntensity: 0.12 }), 0, 0, 0.001);
    const layer = (tex, z) => add(T, group, new T.PlaneGeometry(width, height), new T.MeshBasicMaterial({ map: tex, transparent: true, opacity: 0, depthWrite: false, toneMapped: false }), 0, 0, z);
    const regions = Object.fromEntries(Object.entries(DRY).map(([name, polys], i) => [name, layer(canvas((g, px) => {
      for (const poly of polys) { path(g, px, poly); g.fillStyle = "#f4ae45"; g.fill(); g.strokeStyle = "#fff1c4"; g.lineWidth = 6; g.stroke(); }
    }), 0.01 + i * 0.002)]));
    const band = (sign) => layer(canvas((g, px) => {
      const [, y] = px(0, sign * lat); g.fillStyle = "rgba(255,196,60,.34)"; g.fillRect(0, y - 36, W, 72); g.fillStyle = "#ffd23a"; g.fillRect(0, y - 5, W, 10);
    }), 0.03);
    const bandN = band(1), bandS = band(-1);
    const eq = add(T, group, new T.BoxGeometry(width, 0.018, 0.02), std(T, "#ffffff", 0.4, 0.8), 0, -height / 2 + (0 - bottom) / (top - bottom) * height, 0.04);
    return {
      group, backdrop,
      update: (get, time) => {
        for (const [name, m] of Object.entries(regions)) { noShadow(m); m.material.opacity = get(name, 0) * (0.93 + 0.07 * Math.sin(time * 3)); }
        noShadow(bandN); noShadow(bandS); noShadow(eq);
        bandN.material.opacity = get("bandN", 0); bandS.material.opacity = get("bandS", 0);
      },
    };
  },

  // the distance drawn on the globe's edge: equator to the belt, then two more equal steps to the pole. Anim: first, second, third.
  latarc(ctx, { radius = 2, lat = 30, pole = 90 }) {
    const { THREE: T } = ctx, group = new T.Group(), steps = Math.round(pole / lat);
    const colors = ["#ffd23a", "#7fe0ff", "#ff9ac0"];
    const arcs = Array.from({ length: steps }, (_, k) => {
      const gap = 1.2, pts = Array.from({ length: 10 }, (_, i) => { const a = (k * lat + gap + (lat - 2 * gap) * i / 9) * RAD; return new T.Vector3(Math.cos(a) * radius * 1.13, Math.sin(a) * radius * 1.13, 0.25); });
      const arc = flowArrow(T, pts, { radius: radius * 0.035, color: colors[k % 3], streaks: 0 });
      group.add(arc.group); return arc;
    });
    const tick = (a, color) => {
      const m = add(T, group, new T.BoxGeometry(radius * 0.34, 0.04, 0.04), std(T, color, 0.4, 0.8), Math.cos(a * RAD) * radius * 1.11, Math.sin(a * RAD) * radius * 1.11, 0.25);
      m.rotation.z = a * RAD; return m;
    };
    const ticks = Array.from({ length: steps + 1 }, (_, k) => tick(k * lat, "#ffffff"));
    return {
      group,
      update: (get, time) => {
        const v = ["first", "second", "third"].map((n) => get(n, 0));
        arcs.forEach((a, k) => a.set(v[k] || 0, time));
        ticks.forEach((t, k) => tiny(t, k === 0 ? (v[0] > 0.02 ? 1 : 0) : clamp((v[k - 1] - 0.8) * 5)));
      },
    };
  },

  // a rain gauge: glass tube, water, and a red ring at the limit. limit, level and tick are in the same measure; unit = scene units for one of it.
  // Anim: level (water), mark (limit ring), drops (rain or snow falling in), on.
  gauge(ctx, { limit = 25, unit = 0.1, tick = 5, height = 3.4, radius = 0.55, snow = true, accent = "#ff4d3d" }) {
    const { THREE: T, rng } = ctx, outer = new T.Group(), group = sub(T, outer), R = rng(Math.round(limit) + 3);
    const metal = std(T, "#8d97a6", 0.35, 0, 0.7);
    add(T, group, new T.CylinderGeometry(radius * 1.35, radius * 1.45, 0.22, 48), metal, 0, 0.11, 0);
    const glass = add(T, group, new T.CylinderGeometry(radius, radius, height, 48, 1, true), new T.MeshStandardMaterial({ color: "#dcefff", roughness: 0.08, metalness: 0.1, transparent: true, opacity: 0.22, side: T.DoubleSide, depthWrite: false }), 0, height / 2 + 0.2, 0);
    add(T, group, new T.TorusGeometry(radius, 0.04, 10, 64), metal, 0, height + 0.2, 0).rotation.x = Math.PI / 2;
    const water = add(T, group, new T.CylinderGeometry(radius * 0.93, radius * 0.93, 1, 48), std(T, "#2f8fe8", 0.15, 0.25));
    for (let i = 0; i * unit * tick <= height; i++) add(T, group, new T.BoxGeometry(i % 2 ? 0.16 : 0.28, 0.025, 0.03), std(T, "#ffffff", 0.5, 0.4), -radius * 0.62, 0.2 + i * unit * tick, radius * 0.82);
    const mark = sub(T, group);
    add(T, mark, new T.TorusGeometry(radius * 1.08, 0.045, 12, 80), std(T, accent, 0.4, 0.8)).rotation.x = Math.PI / 2;
    add(T, mark, new T.BoxGeometry(radius * 0.7, 0.09, 0.09), std(T, accent, 0.4, 0.8), radius * 1.4, 0, 0);
    mark.position.y = 0.2 + limit * unit;
    const flakes = Array.from({ length: 34 }, (_, i) => {
      const isSnow = snow && i % 3 === 0;
      const m = add(T, group, new T.SphereGeometry(isSnow ? 0.045 : 0.032, 8, 8), std(T, isSnow ? "#ffffff" : "#7fc4ff", 0.3, 0.5));
      if (!isSnow) m.scale.y = 3.2;
      m.userData = { x: (R() - 0.5) * radius * 1.4, z: (R() - 0.5) * radius * 1.4, ph: R(), sp: isSnow ? 0.35 : 0.9 };
      return m;
    });
    return {
      group: outer,
      update: (get, time) => {
        noShadow(glass); tiny(group, get("on", 1));
        const level = Math.max(0.01, get("level", 0) * unit), drops = get("drops", 0), surface = 0.2 + level;
        water.scale.y = level; water.position.y = 0.2 + level / 2;
        tiny(mark, get("mark", 1));
        for (const f of flakes) {
          const u = (f.userData.ph + time * f.userData.sp) % 1, y = height + 0.45 - u * (height + 0.45 - surface);
          f.position.set(f.userData.x, y, f.userData.z); f.visible = drops > 0.5;
        }
      },
    };
  },

  // a patch of dry land: dunes behind, rocks and thorny shrubs, cracks in the earth. No animation needed; "cracks" shows the cracked ground.
  dryland(ctx, { width = 9, depth = 6, seed = 12, cracks = true, dunes = true, backdrop = true, floor = false }) {
    const { THREE: T, rng } = ctx, group = new T.Group(), R = rng(seed);
    // tan earth of its own, for a dry place inside a green setting
    if (floor) add(T, group, new T.CylinderGeometry(1, 1, 0.04, 64), std(T, "#d2a96e", 0.95), 0, -0.012, 0).scale.set(width * 0.85, 1, depth * 1.9);
    for (let i = 0; i < 26; i++) {
      const s = shrub(ctx, R); let x = (R() - 0.5) * width, z = (R() - 0.5) * depth;
      if (Math.abs(x) < 1.1 && z > -0.5) x += x < 0 ? -1.2 : 1.2;
      s.position.set(x, 0, z); group.add(s);
      const r = rock(ctx, R); r.position.set((R() - 0.5) * width, 0.04, (R() - 0.5) * depth); group.add(r);
    }
    if (dunes) for (let i = 0; i < 6; i++) { const d = dune(ctx, 2 + R() * 2.5, 0.5 + R() * 0.9, 1.4 + R()); d.position.set((i - 2.5) * 3.2 + R(), -0.05, -depth / 2 - 4 - R() * 4); group.add(d); }
    if (cracks) {
      const mat = std(T, "#6e4a2c", 1);
      for (let i = 0; i < 46; i++) {
        let x = (R() - 0.5) * width * 0.7, z = (R() - 0.3) * depth * 0.7, a = R() * TAU;
        for (let j = 0; j < 4; j++) {
          const len = 0.16 + R() * 0.22, m = add(T, group, new T.BoxGeometry(len, 0.012, 0.022), mat, x + Math.cos(a) * len / 2, 0.012, z + Math.sin(a) * len / 2);
          m.rotation.y = -a; x += Math.cos(a) * len; z += Math.sin(a) * len; a += (R() - 0.5) * 1.8;
        }
      }
    }
    return { group, backdrop, update: () => {} };
  },

  // a patch of rainforest
  jungle(ctx, { width = 5, depth = 5, count = 90, seed = 4, clear = 0.9 }) {
    const { THREE: T, rng } = ctx, group = new T.Group(), R = rng(seed);
    const floor = add(T, group, new T.CylinderGeometry(1, 1, 0.06, 48), std(T, "#2e6128", 1), 0, 0.01, 0); floor.scale.set(width / 1.7, 1, depth / 1.7);
    for (let i = 0; i < count; i++) {
      const t = tree(ctx, R); let x = (R() - 0.5) * width, z = (R() - 0.5) * depth;
      if (Math.abs(x) < clear && z > -0.3) z -= depth * 0.45;
      t.position.set(x, 0, z); group.add(t);
    }
    return { group, backdrop: true, update: () => {} };
  },

  // shafts of sunshine striking the ground. Anim: on (0..1, the beams reach down).
  sunbeams(ctx, { length = 6, count = 5, width = 2.4 }) {
    const { THREE: T } = ctx, group = new T.Group(), inner = sub(T, group);
    const mat = new T.MeshBasicMaterial({ color: "#ffd23a", transparent: true, opacity: 0.6, depthWrite: false, blending: T.AdditiveBlending });
    const rays = Array.from({ length: count }, (_, i) => {
      const pivot = sub(T, inner); pivot.position.set((i / (count - 1) - 0.5) * width - length * 0.32, length, 0); pivot.rotation.z = 0.32;
      return { pivot, m: add(T, pivot, new T.CylinderGeometry(0.035, 0.085, length, 10, 1, true), mat, 0, -length / 2, 0) };
    });
    return {
      group, backdrop: true,
      update: (get, time) => {
        const v = get("on", 0);
        inner.visible = v > 0.002;
        rays.forEach(({ pivot, m }, i) => { noShadow(m); const k = clamp(v * 1.4 - i * 0.08); pivot.scale.set(1 + 0.25 * Math.sin(time * 3 + i), Math.max(1e-6, k), 1); });
      },
    };
  },

  // thick arrows along any path. params: paths [[[x,y,z],...], ...], color, radius. Anim: grow (0..1), cool (0..1, the colour turns to "cold").
  flow(ctx, { paths, color = "#ff9a3a", cold = "#bfe4ff", radius = 0.11, speed = 0.3, stagger = 0, backdrop = false }) {
    const { THREE: T } = ctx, group = new T.Group();
    const arrows = paths.map((p) => flowArrow(T, p.map((q) => new T.Vector3(...q)), { radius, color }));
    arrows.forEach((a) => group.add(a.group));
    const a = new T.Color(color), b = new T.Color(cold);
    return {
      group, backdrop,
      update: (get, time) => {
        const g = get("grow", 0), cool = get("cool", 0);
        arrows.forEach((f, i) => { f.mat.color.copy(a).lerp(b, cool); f.mat.emissive.copy(f.mat.color); f.set(clamp(g * (1 + stagger * (arrows.length - 1)) - stagger * i), time, speed); });
      },
    };
  },

  // a building cloud. Anim: grow (0..1 puffs appear), rain (0..1 streaks falling from it), vapour (0..1 faint haze gathering in from below), x (drifts sideways).
  raincloud(ctx, { spread = [2.6, 1.4, 1.2], size = 0.55, count = 34, fall = 3, seed = 17, color = "#f4f7fb" }) {
    const { THREE: T, rng, sprite } = ctx, outer = new T.Group(), group = sub(T, outer), R = rng(seed + 1);
    const cloud = puffs(ctx, { count, spread, size, seed, color }); group.add(cloud.group);
    const rain = streakRain(ctx, { count: 170, width: spread[0] * 0.95, depth: spread[2], top: fall, seed: seed + 2 });
    rain.group.position.y = -fall - spread[1] * 0.2; group.add(rain.group);
    const hazeMat = new T.SpriteMaterial({ map: sprite(), color: "#e4f2ff", transparent: true, opacity: 0, depthWrite: false });
    const haze = Array.from({ length: 14 }, () => {
      const s = new T.Sprite(hazeMat); group.add(s);
      s.userData = { x: (R() - 0.5) * spread[0], ph: R(), w: 0.5 + R() * 0.7 }; return s;
    });
    return {
      group: outer, backdrop: true,
      update: (get, time) => {
        const v = get("vapour", 0);
        group.position.x = get("x", 0);
        cloud.set(get("grow", 0), time);
        rain.set(get("rain", 0), time);
        hazeMat.opacity = 0.32 * v;
        for (const s of haze) {
          const u = (s.userData.ph + time * 0.22) % 1;
          s.position.set(s.userData.x * (1 - u * 0.5), -2.4 * (1 - u), 0.4); s.scale.setScalar(Math.max(1e-6, s.userData.w * (0.5 + u) * v)); s.visible = v > 0.002;
        }
      },
    };
  },

  // a height ruler in kilometres. Anim: grow (0..1).
  ruler(ctx, { km = 18, unit = 0.25 }) {
    const { THREE: T } = ctx, group = new T.Group(), H = km * unit, inner = sub(T, group);
    add(T, inner, new T.BoxGeometry(0.16, H, 0.1), std(T, "#f4f1e6", 0.6), 0, H / 2, 0);
    for (let i = 0; i <= km; i++) {
      const big = i % 6 === 0 || i === km;
      add(T, inner, new T.BoxGeometry(big ? 0.46 : 0.26, big ? 0.05 : 0.025, 0.12), std(T, big ? "#ff8a2a" : "#2b3550", 0.5, big ? 0.5 : 0), 0.08, i * unit, 0.01);
    }
    const cap = add(T, group, new T.BoxGeometry(2.6, 0.05, 0.05), std(T, "#ff8a2a", 0.4, 0.8), 1.3, H, 0);
    return { group, update: (get) => { const g = get("grow", 0); inner.visible = g > 0.002; inner.scale.y = Math.max(1e-6, g); tiny(cap, clamp((g - 0.9) * 10)); } };
  },

  // mountains of a given real height stacked one on the other. Anim: first, second (0..1).
  peakstack(ctx, { km = 8.849, unit = 0.25, width = 2.4 }) {
    const { THREE: T } = ctx, group = new T.Group(), H = km * unit;
    const peaks = [0, 1].map((i) => {
      const g = sub(T, group); g.position.y = i * H;
      const m = peakMesh(ctx, { height: H, width: width * (i ? 0.82 : 1), seed: 3 + i * 7 }); m.position.y = H / 2; g.add(m);
      add(T, g, new T.CylinderGeometry(width * (i ? 0.41 : 0.5), width * (i ? 0.41 : 0.5), 0.04, 48), std(T, "#4f463e", 0.95), 0, 0.02, 0);
      return g;
    });
    return { group, update: (get) => { peaks.forEach((p, i) => { const v = get(i ? "second" : "first", 0); p.visible = v > 0.002; p.scale.set(1, Math.max(1e-6, v), 1); }); } };
  },

  // a glowing line marking the equator across a landscape. Anim: on (0..1 it is drawn across).
  eqline(ctx, { length = 8 }) {
    const { THREE: T } = ctx, group = new T.Group();
    const bar = add(T, group, new T.BoxGeometry(length, 0.09, 0.09), std(T, "#ffffff", 0.4, 0.95));
    return { group, backdrop: true, update: (get) => { const v = clamp(get("on", 0)); noShadow(bar); bar.visible = v > 0.002; bar.scale.x = Math.max(1e-6, v); bar.position.x = -length / 2 * (1 - v); } };
  },

  // a parcel of air shown as a bundle of downward wind arrows carrying water drops. Anim: y (height), squeeze (0..1 it shrinks), warm (0..1 blue to orange), press (0..1 arrows pushing in), drops (share of the water left), on.
  airpack(ctx, { radius = 1, seed = 6 }) {
    const { THREE: T, rng } = ctx, group = new T.Group(), inner = sub(T, group), swirl = sub(T, inner), R = rng(seed);
    const winds = [-0.92, -0.46, 0, 0.46, 0.92].map((x, i) => {
      const h = radius * (i % 2 ? 1.05 : 1.3), z = (i % 2 ? -0.22 : 0.12) * radius;
      const pts = [[x, h], [x + 0.13, h * 0.35], [x - 0.11, -h * 0.35], [x, -h * 0.85]].map(([a, b]) => new T.Vector3(a * radius, b, z));
      const w = flowArrow(T, pts, { radius: radius * 0.085, color: "#1f6fe0", glow: 0.25, streaks: 2 });
      swirl.add(w.group); return w;
    });
    const dropMat = std(T, "#0a3a9a", 0.15, 0.3);
    const water = Array.from({ length: 22 }, (_, i) => {
      const g = sub(T, swirl);
      add(T, g, new T.SphereGeometry(0.11 * radius, 16, 12), dropMat);
      add(T, g, new T.ConeGeometry(0.1 * radius, 0.22 * radius, 16), dropMat, 0, 0.147 * radius, 0);
      g.userData = { x: (((i % 4) - 1.5) * 0.46 + (R() - 0.5) * 0.1) * radius, ph: R(), sp: 0.25 + R() * 0.2 };
      return g;
    });
    const pressMat = std(T, "#2b3f66", 0.4, 0.25);
    const presses = [0, 1, 2, 3].map((i) => {
      const g = sub(T, inner); g.rotation.z = i * Math.PI / 2 + Math.PI / 4;
      const body = sub(T, g);
      add(T, body, new T.CylinderGeometry(0.07, 0.07, 0.42, 14), pressMat, 0, 0.3, 0);
      add(T, body, new T.ConeGeometry(0.17, 0.3, 20), pressMat, 0, -0.02, 0).rotation.x = Math.PI;
      return body;
    });
    const cool = new T.Color("#1f6fe0"), hot = new T.Color("#f2560c");
    return {
      group,
      update: (get, time) => {
        const w = get("warm", 0), s = get("squeeze", 0), press = get("press", 0), left = get("drops", 1), size = 1.1 - 0.42 * s;
        inner.position.y = get("y", 0); tiny(inner, get("on", 1));
        winds.forEach((f) => { f.mat.color.copy(cool).lerp(hot, w); f.mat.emissive.copy(f.mat.color); f.set(1, time, 0.45); });
        swirl.scale.setScalar(size);
        water.forEach((d, i) => { const u = (d.userData.ph + time * d.userData.sp) % 1; d.position.set(d.userData.x, radius * (1.0 - 2.0 * u), 0.3 * radius); tiny(d, clamp((left * water.length - i))); });
        for (const a of presses) { a.position.y = radius * size * 1.35 + 0.3 + 0.1 * Math.sin(time * 6); tiny(a, press); }
      },
    };
  },

  // a gauge of the water left in the air: a tall flask that empties. Anim: level (0..1), on.
  waterflask(ctx, { height = 1.9, radius = 0.32 }) {
    const { THREE: T } = ctx, group = new T.Group(), inner = sub(T, group);
    const glass = add(T, inner, new T.CapsuleGeometry(radius, height - radius * 2, 8, 32), new T.MeshStandardMaterial({ color: "#eaf6ff", roughness: 0.08, transparent: true, opacity: 0.25, depthWrite: false }), 0, height / 2, 0);
    const water = add(T, inner, new T.CylinderGeometry(radius * 0.86, radius * 0.86, 1, 32), std(T, "#2f8fe8", 0.15, 0.35));
    add(T, inner, new T.CylinderGeometry(radius * 0.5, radius * 0.5, 0.2, 24), std(T, "#8d97a6", 0.35, 0, 0.7), 0, height + 0.08, 0);
    for (let i = 1; i < 5; i++) add(T, inner, new T.BoxGeometry(0.18, 0.025, 0.03), std(T, "#ffffff", 0.5, 0.5), -radius * 0.6, i * height / 5, radius * 0.85);
    return {
      group,
      update: (get) => {
        noShadow(glass); tiny(inner, get("on", 1));
        const h = Math.max(0.02, get("level", 1) * (height - 0.25));
        water.scale.y = h; water.position.y = 0.12 + h / 2;
      },
    };
  },

  // a thermometer. Anim: heat (0..1 column height), on.
  thermo(ctx, { height = 3 }) {
    const { THREE: T } = ctx, group = new T.Group(), inner = sub(T, group);
    add(T, inner, new T.BoxGeometry(0.62, height + 0.9, 0.12), std(T, "#f4f1e6", 0.55), 0, height / 2 + 0.2, -0.12);
    const red = std(T, "#e83a2a", 0.25, 0.4);
    add(T, inner, new T.SphereGeometry(0.26, 32, 24), red, 0, 0, 0);
    const col = add(T, inner, new T.CylinderGeometry(0.1, 0.1, 1, 24), red);
    for (let i = 1; i <= 10; i++) add(T, inner, new T.BoxGeometry(i % 5 ? 0.14 : 0.24, 0.03, 0.03), std(T, "#2b3550", 0.6), 0.2, i * height / 10, 0);
    return { group, update: (get) => { tiny(inner, get("on", 1)); const h = 0.3 + get("heat", 0) * (height - 0.3); col.scale.y = h; col.position.y = h / 2; } };
  },

  // altitude steps: one bright bar per kilometre of drop. Anim: k1, k2, k3 (0..1).
  kmsteps(ctx, { gap = 1.1, count = 3, width = 0.7 }) {
    const { THREE: T } = ctx, outer = new T.Group(), group = sub(T, outer);
    add(T, group, new T.BoxGeometry(0.07, gap * count, 0.07), std(T, "#ffffff", 0.5, 0.35), 0, gap * count / 2, 0);
    const bars = Array.from({ length: count + 1 }, (_, i) => add(T, group, new T.BoxGeometry(width, 0.07, 0.07), std(T, "#ffd23a", 0.4, 0.7), 0, gap * (count - i), 0));
    return { group: outer, update: (get) => { tiny(group, get("on", 1)); bars.forEach((b, i) => { b.scale.x = i === 0 ? 1 : 1 + get(`k${i}`, 0) * 0.7; b.material.color.set(i && get(`k${i}`, 0) > 0.5 ? "#ff6a2a" : "#ffd23a"); b.material.emissive.copy(b.material.color); }); } };
  },

  // a city street: houses with porches and balconies on both sides, live oaks, the 30 degree line across the road and a pin.
  // Anim: line (0..1), pin (0..1 drops in).
  southtown(ctx, { seed = 23 }) {
    const { THREE: T, rng } = ctx, group = new T.Group(), R = rng(seed);
    const paints = ["#d9826a", "#6fa8b8", "#e6c36a", "#9bbf8a", "#c48ab5", "#e9e2d0"];
    const house = (x, z, color) => {
      const g = sub(T, group); g.position.set(x, 0, z);
      const h = 1.7 + R() * 0.6;
      add(T, g, new T.BoxGeometry(1.5, h, 1.2), std(T, color, 0.85), 0, h / 2, 0);
      add(T, g, new T.ConeGeometry(1.15, 0.6, 4), std(T, "#4c3b3a", 0.8), 0, h + 0.3, 0).rotation.y = Math.PI / 4;
      add(T, g, new T.BoxGeometry(1.65, 0.07, 0.42), std(T, "#f1ece0", 0.7), 0, h * 0.52, 0.76);
      for (let i = 0; i < 8; i++) add(T, g, new T.CylinderGeometry(0.018, 0.018, 0.3, 6), std(T, "#20242b", 0.4, 0, 0.7), -0.75 + i * 0.214, h * 0.52 + 0.19, 0.95);
      add(T, g, new T.BoxGeometry(1.62, 0.03, 0.03), std(T, "#20242b", 0.4, 0, 0.7), 0, h * 0.52 + 0.34, 0.95);
      for (const px of [-0.72, 0, 0.72]) add(T, g, new T.CylinderGeometry(0.035, 0.035, h * 0.52, 8), std(T, "#f1ece0", 0.7), px, h * 0.26, 0.93);
      for (const [wx, wy] of [[-0.42, 0.74], [0.42, 0.74], [-0.42, 0.27], [0.42, 0.27]]) add(T, g, new T.BoxGeometry(0.3, 0.45, 0.05), std(T, "#ffe2a8", 0.4, 0.45), wx, h * wy, 0.62);
      return g;
    };
    for (let i = 0; i < 4; i++) {
      house(-3.1, -5 + i * 1.75, paints[i % 6]).rotation.y = Math.PI / 2;
      house(3.1, -5 + i * 1.75, paints[(i + 3) % 6]).rotation.y = -Math.PI / 2;
    }
    for (let i = 0; i < 4; i++) house(-4.5 + i * 3, -9, paints[(i + 1) % 6]);
    for (const x of [-2.25, 2.25]) for (let i = 0; i < 3; i++) { const t = tree(ctx, R); t.position.set(x, 0, -4.2 + i * 1.8); t.scale.setScalar(0.9); group.add(t); }
    add(T, group, new T.BoxGeometry(3.4, 0.03, 18), std(T, "#2b2e35", 0.5), 0, 0.01, -2);
    for (let i = 0; i < 12; i++) add(T, group, new T.BoxGeometry(0.08, 0.02, 0.6), std(T, "#d8d8d0", 0.6), 0, 0.035, -9 + i * 1.3);
    const line = add(T, group, new T.BoxGeometry(5, 0.06, 0.16), std(T, "#ffd23a", 0.4, 0.9), 0, 0.06, 0.6);
    const pin = sub(T, group), red = std(T, "#ff3b30", 0.3, 0.5);
    add(T, pin, new T.ConeGeometry(0.2, 0.55, 24), red, 0, 0.28, 0).rotation.x = Math.PI;
    add(T, pin, new T.SphereGeometry(0.28, 32, 24), red, 0, 0.72, 0);
    return {
      group, backdrop: true,
      update: (get, time) => {
        const l = get("line", 0), p = get("pin", 0);
        line.visible = l > 0.002; line.scale.x = Math.max(1e-6, l);
        pin.visible = p > 0.002; pin.position.set(-1.45, (1 - p) * 3 + 0.04 * Math.sin(time * 3), 0.6);
      },
    };
  },

  // a mountain range seen side on: green windward slope on the left, bare tan ground behind it.
  range(ctx, { height = 3, width = 3.6, seed = 9 }) {
    const { THREE: T, rng } = ctx, group = new T.Group(), R = rng(seed);
    for (const [x, z, s] of [[0, 0, 1], [-0.5, -1.8, 0.85], [0.5, -3.6, 0.95], [0.1, 1.2, 0.55]]) {
      const m = peakMesh(ctx, { height: height * s, width: width * s, seed: seed + z, snow: 0.82, low: "#6d5c48", high: "#94806a" }); m.position.set(x, height * s / 2, z); group.add(m);
    }
    for (let i = 0; i < 70; i++) { const t = tree(ctx, R); t.scale.setScalar(0.55); t.position.set(-1.5 - R() * 2.6, 0, (R() - 0.55) * 4.5); group.add(t); }
    for (let i = 0; i < 40; i++) { const r = rock(ctx, R, "#a8825a"); r.position.set(1.7 + R() * 2.8, 0.04, (R() - 0.55) * 4.5); group.add(r); }
    for (let i = 0; i < 16; i++) { const s = shrub(ctx, R); s.position.set(1.7 + R() * 2.8, 0, (R() - 0.55) * 4.5); group.add(s); }
    return { group, backdrop: true, update: () => {} };
  },

  // a dry coast: sea on the left with a cold current running along it, sand, rocks and dunes on the right.
  drycoast(ctx, { seed = 14 }) {
    const { THREE: T, rng, fbm2 } = ctx, group = new T.Group(), R = rng(seed);
    const seaGeo = new T.PlaneGeometry(9, 30, 90, 300).rotateX(-Math.PI / 2), base = Float32Array.from(seaGeo.attributes.position.array);
    const sea = add(T, group, seaGeo, std(T, "#14557a", 0.14), -4.5, 0.12, -2);
    for (let i = 0; i < 160; i++) { const r = rock(ctx, R, "#b08a5c"); const z = -16 + i * 0.19; r.position.set((fbm2(z, 2) - 0.5) * 1.1, 0.1, z); group.add(r); }
    for (let i = 0; i < 9; i++) { const d = dune(ctx, 1.1 + R() * 0.6, 0.6 + R() * 0.7, 0.8 + R() * 0.5, "#e2b56a"); d.position.set(1.9 + (i % 3) * 1.1 + R() * 0.4, -0.05, -8 + i * 1.5); group.add(d); }
    for (let i = 0; i < 18; i++) { const s = shrub(ctx, R); s.position.set(0.8 + R() * 3.5, 0, (R() - 0.6) * 7); group.add(s); }
    return {
      group, backdrop: true,
      update: (get, time) => {
        const a = sea.geometry.attributes.position;
        for (let i = 0; i < a.count; i++) a.setY(i, 0.05 * Math.sin(base[i * 3] * 3 + time * 1.6) + 0.04 * Math.sin(base[i * 3 + 2] * 2.4 - time * 2));
        a.needsUpdate = true; sea.geometry.computeVertexNormals();
      },
    };
  },

  // the whole loop on the globe's edge, in both hemispheres: rising at the equator, travelling poleward aloft, sinking at the belt, returning.
  // Anim: run (0..1 the arrows are drawn), wet (0..1 cloud and rain at the equator), dryness (0..1 the belts turn tan).
  bigloop(ctx, { radius = 1.8, lat = 30 }) {
    const { THREE: T } = ctx, group = new T.Group();
    const at = (deg, r) => new T.Vector3(Math.cos(deg * RAD) * r * radius, Math.sin(deg * RAD) * r * radius, 0.3);
    const loops = [1, -1].map((s) => {
      const pts = [at(s * 3, 1.09), at(s * 4, 1.3), at(s * 9, 1.43), at(s * lat * 0.6, 1.45), at(s * (lat - 2), 1.4), at(s * (lat + 1), 1.24), at(s * lat, 1.1), at(s * lat * 0.55, 1.08), at(s * 9, 1.08)];
      const a = flowArrow(T, pts, { radius: radius * 0.03, color: "#ffa23a", streaks: 6 }); group.add(a.group); return a;
    });
    const cloud = puffs(ctx, { count: 14, spread: [0.3, 0.75, 0.4], size: 0.17, seed: 44 });
    const k = radius / 1.8;
    cloud.group.position.copy(at(0, 1.45)); cloud.group.scale.setScalar(k); group.add(cloud.group);
    const drops = Array.from({ length: 18 }, () => add(T, group, new T.SphereGeometry(0.022 * k, 8, 8), std(T, "#6fc0ff", 0.3, 0.8)));
    const tan = std(T, "#f0b052", 0.9, 0.35);
    const belts = [1, -1].map((s) => {
      const g = sub(T, group);
      for (let i = -4; i <= 4; i++) { const d = at(s * lat + i * 1.7, 1.02); add(T, g, new T.SphereGeometry(radius * 0.045, 16, 12), tan, d.x, d.y, d.z - 0.2).scale.y = 0.7; }
      return g;
    });
    return {
      group,
      update: (get, time) => {
        const run = get("run", 0), wet = get("wet", 0), d = get("dryness", 0);
        loops.forEach((l) => l.set(run, time, 0.24));
        cloud.set(wet, time); if (wet <= 0.002) cloud.group.visible = false;
        drops.forEach((m, i) => { const u = (i / 18 + time * 0.9) % 1; m.position.set(radius * (1.36 - 0.34 * u), ((i % 6) - 2.5) * 0.065 * k, 0.55); m.scale.set(2.6, 1, 1); m.visible = wet > 0.5; });
        belts.forEach((b) => { b.visible = d > 0.002; b.scale.setScalar(1); b.children.forEach((c, i) => c.scale.setScalar(Math.max(1e-6, clamp(d * 1.6 - i * 0.06)))); });
      },
    };
  },
};

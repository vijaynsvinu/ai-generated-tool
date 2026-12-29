// Props for a jump on a tiny moon. Every frame is a pure function of the animation values and time.
// Sizes that stand for numbers come in as "fact:" world params. Figures in wide shots are enlarged (not to scale).
const TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const tiny = (o, on) => { o.visible = on > 0.001; o.scale.setScalar(Math.max(1e-6, on)); };

function std(T, color, rough = 0.85, metal = 0, glow = 0) {
  return new T.MeshStandardMaterial({ color, roughness: rough, metalness: metal, emissive: new T.Color(color), emissiveIntensity: glow });
}
function add(T, g, geo, mat, x = 0, y = 0, z = 0) { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); g.add(m); return m; }

// value noise in 3D, built on the smooth 2D noise of the engine
const n3 = (f, x, y, z) => (f(x + z * 0.7, y - z * 0.4) + f(y + 11.3 + x * 0.3, z + 4.1) + f(z + 23.7, x + 8.9 - y * 0.5)) / 3;

// a rocky ball: ellipsoid radii (x, y, z); `lump` 1 = bumpy with craters, 0 = the smooth ball of radius `round`.
// The top pole stays put, so things standing on it keep their footing.
function rockBall(ctx, { radii, round, color, seed, seg }) {
  const { THREE: T, fbm2, rng } = ctx, R = rng(seed);
  const geo = new T.SphereGeometry(1, seg, Math.round(seg * 0.7));
  const p = geo.attributes.position, n = p.count;
  const lumpy = new Float32Array(n * 3), smooth = new Float32Array(n * 3), cols = new Float32Array(n * 3);
  const craters = Array.from({ length: 34 }, () => {
    const u = R() * 2 - 1, a = R() * TAU, s = Math.sqrt(1 - u * u);
    return { d: new T.Vector3(Math.cos(a) * s, u, Math.sin(a) * s), r: 0.09 + R() * R() * 0.34 };
  });
  const base = new T.Color(color), c = new T.Color(), d = new T.Vector3();
  for (let i = 0; i < n; i++) {
    d.set(p.getX(i), p.getY(i), p.getZ(i)).normalize();
    let dent = 0, rim = 0;
    for (const k of craters) {
      const q = d.distanceTo(k.d) / k.r;
      if (q < 1) dent -= (1 - q * q) * k.r * 0.22;
      else if (q < 1.35) rim += (1.35 - q) * k.r * 0.1;
    }
    const big = n3(fbm2, d.x * 1.7 + 3, d.y * 1.7, d.z * 1.7) - 0.48, fine = n3(fbm2, d.x * 7, d.y * 7 + 5, d.z * 7) - 0.48;
    const pole = clamp((0.985 - d.y) / 0.2);
    const s = 1 + (big * 0.42 + fine * 0.1 + dent + rim) * pole;
    lumpy.set([d.x * radii[0] * s, d.y * radii[1] * s, d.z * radii[2] * s], i * 3);
    smooth.set([d.x * round, d.y * round, d.z * round], i * 3);
    c.copy(base).multiplyScalar(clamp(0.95 + fine * 1.5 + big * 0.5 + dent * 1.6 + rim * 2.2, 0.45, 1.5));
    cols.set([c.r, c.g, c.b], i * 3);
  }
  p.array.set(lumpy); geo.setAttribute("color", new T.Float32BufferAttribute(cols, 3)); geo.computeVertexNormals();
  const mesh = new T.Mesh(geo, new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.94, metalness: 0 }));
  let last = 1;
  const shape = (lump) => {
    if (Math.abs(lump - last) < 0.004) return;
    last = lump;
    for (let i = 0; i < n * 3; i++) p.array[i] = smooth[i] + (lumpy[i] - smooth[i]) * lump;
    p.needsUpdate = true; geo.computeVertexNormals();
  };
  return { mesh, shape };
}

export const PROPS = {
  // the little moon. size = full axes in km [long, mid, short], unit = scene units per km.
  // Anim: lump 1..0 (lumpy to smooth ball of radius rkm), turn (radians).
  moonbody(ctx, { size = [16, 12, 10], rkm = 6.2, unit = 0.25, color = "#9a8270", seed = 41, backdrop = false, lump = 1 }) {
    const { THREE: T } = ctx, group = new T.Group();
    const ball = rockBall(ctx, { radii: [size[0] * unit / 2, size[1] * unit / 2, size[2] * unit / 2], round: rkm * unit, color, seed, seg: 220 });
    group.add(ball.mesh);
    return { group, backdrop, update: (get) => { ball.shape(get("lump", lump)); ball.mesh.rotation.y = get("turn", 0); } };
  },

  // the red planet far behind: rusty patches, a pale polar cap
  redplanet(ctx, { radius = 30 }) {
    const { THREE: T, fbm2 } = ctx, group = new T.Group();
    const geo = new T.SphereGeometry(radius, 160, 110), p = geo.attributes.position, cols = new Float32Array(p.count * 3);
    const a = new T.Color("#b9532a"), b = new T.Color("#d98a4e"), dark = new T.Color("#6e3020"), ice = new T.Color("#eee3da"), c = new T.Color();
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i) / radius, y = p.getY(i) / radius, z = p.getZ(i) / radius;
      const m = n3(fbm2, x * 2.4, y * 3.4, z * 2.4), q = n3(fbm2, x * 6 + 9, y * 8, z * 6);
      c.copy(a).lerp(b, clamp((m - 0.4) * 4)).lerp(dark, clamp((q - 0.52) * 5));
      if (y + (q - 0.5) * 0.12 > 0.93) c.copy(ice);
      cols.set([c.r, c.g, c.b], i * 3);
    }
    geo.setAttribute("color", new T.Float32BufferAttribute(cols, 3));
    const m = add(T, group, geo, new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.9, metalness: 0, emissive: new T.Color("#3a140a"), emissiveIntensity: 0.35, fog: false }));
    m.rotation.z = 0.35;
    return { group, backdrop: true, update: (get, time) => { m.rotation.y = 1.2 + time * 0.008; } };
  },

  // stars all around (the sky only draws them above the horizon)
  starshell(ctx, { count = 1500, radius = 420, seed = 13 }) {
    const { THREE: T } = ctx, R = ctx.rng(seed), pos = [];
    for (let i = 0; i < count; i++) {
      const u = R() * 2 - 1, a = R() * TAU, s = Math.sqrt(1 - u * u);
      pos.push(Math.cos(a) * s * radius, u * radius, Math.sin(a) * s * radius);
    }
    const geo = new T.BufferGeometry(); geo.setAttribute("position", new T.Float32BufferAttribute(pos, 3));
    const group = new T.Group();
    group.add(new T.Points(geo, new T.PointsMaterial({ color: "#cdd8ff", size: 2.4, sizeAttenuation: false, map: ctx.sprite(), transparent: true, depthWrite: false, fog: false })));
    return { group, backdrop: true, update: () => {} };
  },

  // our jumper. Feet at y = 0, about 1.75 units tall at size 1.
  // Anim: hop 0..1 (one hop from take-off to landing, height `rise`), alt (km, needs perkm), crouch 0..1, suit 0..1, on.
  jumper(ctx, { size = 1, rise = 0.5, perkm = 0, color = "#ff8a3d", suit = 0, glow = 0.12 }) {
    const { THREE: T } = ctx, group = new T.Group(), body = new T.Group(), inner = new T.Group();
    group.add(body); body.add(inner);
    const skin = std(T, color, 0.65, 0, glow), shade = std(T, "#6273a8", 0.7, 0, glow), white = std(T, "#e8ecf4", 0.45, 0.1, 0.08);
    const cap = (g, r, len, mat, y) => add(T, g, new T.CapsuleGeometry(r, len, 6, 16), mat, 0, y, 0);
    const legs = [-1, 1].map((s) => {
      const hip = new T.Group(); hip.position.set(s * 0.13, 0.86, 0); inner.add(hip);
      cap(hip, 0.095, 0.3, shade, -0.22);
      const knee = new T.Group(); knee.position.y = -0.43; hip.add(knee);
      cap(knee, 0.078, 0.3, shade, -0.19);
      add(T, knee, new T.BoxGeometry(0.15, 0.1, 0.27), skin, 0, -0.38, 0.05);
      return { hip, knee };
    });
    const top = new T.Group(); top.position.y = 0.86; inner.add(top);
    cap(top, 0.2, 0.34, skin, 0.33);
    add(T, top, new T.SphereGeometry(0.17, 32, 24), std(T, "#e5b48c", 0.8, 0, glow), 0, 0.83, 0);
    add(T, top, new T.SphereGeometry(0.178, 32, 16, 0, TAU, 0, Math.PI * 0.42), shade, 0, 0.85, -0.01);
    const arms = [-1, 1].map((s) => {
      const sh = new T.Group(); sh.position.set(s * 0.27, 0.56, 0); top.add(sh);
      cap(sh, 0.065, 0.46, skin, -0.27);
      return { sh, s };
    });
    const kit = new T.Group(); top.add(kit);
    add(T, kit, new T.BoxGeometry(0.42, 0.52, 0.2), white, 0, 0.38, -0.27);
    add(T, kit, new T.SphereGeometry(0.27, 32, 24), new T.MeshStandardMaterial({ color: "#bfe2ff", roughness: 0.08, metalness: 0.2, transparent: true, opacity: 0.34, depthWrite: false }), 0, 0.84, 0);
    add(T, kit, new T.TorusGeometry(0.2, 0.045, 12, 40), white, 0, 0.66, 0).rotation.x = Math.PI / 2;
    return { group, update: (get, time) => {
      tiny(body, get("on", 1));
      group.visible = body.visible;                        // a hidden figure must not count for the caption gate
      body.scale.multiplyScalar(size);
      const q = clamp(get("hop", 0)), lift = 4 * rise * q * (1 - q), alt = get("alt", 0) * perkm, cr = clamp(get("crouch", 0));
      body.position.y = lift + alt;
      inner.position.y = -0.24 * cr;
      const air = clamp((lift + alt) * 4);
      legs.forEach((l, i) => { l.hip.rotation.x = -0.85 * cr - 0.12 * air * (i ? 1 : -0.4); l.knee.rotation.x = 1.6 * cr + 0.25 * air; });
      top.rotation.x = 0.35 * cr;
      arms.forEach(({ sh, s }) => { sh.rotation.z = s * (0.14 + 0.55 * air + 0.04 * Math.sin(time * 1.6 + s)); sh.rotation.x = 0.7 * cr; });
      const su = clamp(get("suit", suit));
      kit.visible = su > 0.001; kit.position.x = (1 - su) * 1.4;      // the suit slides off sideways, clear of the text above
    } };
  },

  // a solid arrow along +y (or -y with down). The group sits at the tail.
  // Anim: len (units), on. With rkm, the length also falls off as (rkm/(rkm+alt))^2 and the arrow rides at height alt*perkm.
  arrow(ctx, { len = 1, thick = 0.06, color = "#ffd34d", down = false, rkm = 0, perkm = 0 }) {
    const { THREE: T } = ctx, group = new T.Group(), body = new T.Group(), mat = std(T, color, 0.4, 0, 0.55);
    group.add(body);
    const shaft = add(T, body, new T.CylinderGeometry(1, 1, 1, 20), mat), head = add(T, body, new T.ConeGeometry(1, 1, 24), mat);
    return { group, update: (get) => {
      const alt = get("alt", 0), fade = rkm ? Math.pow(rkm / (rkm + alt), 2) : 1;
      const L = Math.max(0, get("len", len) * fade), w = thick * clamp(L / (thick * 7), 0.35, 1), h = Math.min(w * 4.2, L * 0.6);
      shaft.scale.set(w, Math.max(1e-6, L - h), w); shaft.position.y = (L - h) / 2;
      head.scale.set(w * 2.4, Math.max(1e-6, h), w * 2.4); head.position.y = L - h / 2;
      body.rotation.z = down ? Math.PI : 0; body.position.y = alt * perkm;
      tiny(body, L > 0.002 ? get("on", 1) : 0);
      group.visible = body.visible;
    } };
  },

  // a post with a tick every `step` units, growing upwards. Anim: grow 0..1.
  post(ctx, { height = 1, step = 0.5, color = "#9fc4ff", thick = 0.02 }) {
    const { THREE: T } = ctx, group = new T.Group(), mat = std(T, color, 0.4, 0.1, 0.45);
    const pole = add(T, group, new T.CylinderGeometry(thick, thick, 1, 12), mat);
    const ticks = [];
    for (let y = step; y <= height + 1e-6; y += step) ticks.push(add(T, group, new T.BoxGeometry(thick * 13, thick * 1.8, thick * 1.8), mat, 0, y, 0));
    return { group, update: (get) => {
      const g = clamp(get("grow", 1)), h = height * g;
      group.visible = g > 0.002;
      pole.scale.y = Math.max(1e-6, h); pole.position.y = h / 2;
      for (const t of ticks) t.visible = t.position.y <= h + 1e-6;
    } };
  },

  // a dashed level line with a glow, drawn from the middle outwards, at height km*perkm above its place. Anim: grow 0..1.
  dashline(ctx, { length = 2, color = "#ff7a9c", thick = 0.022, dashes = 11, km = 0, perkm = 0 }) {
    const { THREE: T } = ctx, group = new T.Group(), mat = std(T, color, 0.4, 0, 0.8), w = length / dashes;
    const bits = Array.from({ length: dashes }, (_, i) => add(T, group, new T.BoxGeometry(w * 0.6, thick * 2, thick * 2), mat, -length / 2 + w * (i + 0.5), km * perkm, 0));
    return { group, update: (get) => {
      const g = clamp(get("grow", 1));
      group.visible = g > 0.002;
      for (const b of bits) b.visible = Math.abs(b.position.x) <= g * length / 2;
    } };
  },

  // the straight-up-and-down path: beads from the ground to the height reached. Anim: alt (km).
  beads(ctx, { perkm = 1, top = 3, count = 40, r = 0.018, color = "#ffd9a8" }) {
    const { THREE: T } = ctx, group = new T.Group(), mat = std(T, color, 0.5, 0, 0.9);
    const dots = Array.from({ length: count }, (_, i) => add(T, group, new T.SphereGeometry(r, 10, 8), mat, 0, (i + 0.5) / count * top * perkm, 0));
    return { group, update: (get) => {
      const h = get("alt", 0) * perkm;
      group.visible = get("on", 1) > 0.001 && h > dots[0].position.y;
      for (const d of dots) d.visible = d.position.y <= h;
    } };
  },

  // a bathroom scale: a low platform with a small lit window. Anim: on.
  floorscale(ctx, {}) {
    const { THREE: T } = ctx, group = new T.Group(), body = new T.Group(); group.add(body);
    add(T, body, new T.CylinderGeometry(0.72, 0.78, 0.14, 48), std(T, "#cfd6e4", 0.3, 0.6), 0, 0.07, 0);
    add(T, body, new T.CylinderGeometry(0.62, 0.62, 0.02, 48), std(T, "#2a3248", 0.6), 0, 0.15, 0);
    add(T, body, new T.BoxGeometry(0.34, 0.07, 0.14), std(T, "#7dffc4", 0.3, 0, 0.9), 0, 0.15, 0.6);
    return { group, update: (get) => tiny(body, get("on", 1)) };
  },

  // a kitchen scale holding a small brass weight. Anim: on, drop 0..1 (the weight comes down onto the pan).
  kitchenscale(ctx, {}) {
    const { THREE: T } = ctx, group = new T.Group(), body = new T.Group(); group.add(body);
    add(T, body, new T.BoxGeometry(0.9, 0.26, 0.7), std(T, "#d8dce6", 0.35, 0.4), 0, 0.13, 0);
    add(T, body, new T.BoxGeometry(0.42, 0.13, 0.02), std(T, "#7dffc4", 0.3, 0, 0.9), 0, 0.13, 0.36);
    add(T, body, new T.CylinderGeometry(0.36, 0.3, 0.07, 40), std(T, "#9aa6bc", 0.25, 0.9), 0, 0.33, 0);
    const w = new T.Group(); body.add(w);
    const brass = std(T, "#d9a441", 0.28, 0.85, 0.12);
    add(T, w, new T.CylinderGeometry(0.15, 0.17, 0.24, 32), brass, 0, 0.12, 0);
    add(T, w, new T.CylinderGeometry(0.05, 0.07, 0.07, 20), brass, 0, 0.275, 0);
    add(T, w, new T.SphereGeometry(0.07, 20, 16), brass, 0, 0.35, 0);
    return { group, update: (get) => { tiny(body, get("on", 1)); w.position.y = 0.365 + (1 - clamp(get("drop", 1))) * 0.9; } };
  },

  // a speed dial: half circle from 0 to `max`, face in the XY plane. Anim: value (needle, m/s), mark 0..1 (the red escape notch), fill 0..1, on.
  speeddial(ctx, { max = 7, escape = 5.6, radius = 1.6 }) {
    const { THREE: T } = ctx, group = new T.Group(), body = new T.Group(); group.add(body);
    const ang = (v) => Math.PI * (1 - clamp(v / max));
    add(T, body, new T.CircleGeometry(radius * 1.08, 80, 0, Math.PI), std(T, "#141c33", 0.7, 0.2, 0.2));
    add(T, body, new T.TorusGeometry(radius * 1.08, 0.05, 12, 100, Math.PI), std(T, "#cfd8ee", 0.3, 0.7, 0.15));
    add(T, body, new T.BoxGeometry(radius * 2.26, 0.1, 0.1), std(T, "#cfd8ee", 0.3, 0.7, 0.15));
    for (let v = 0; v <= max; v++) {
      const a = ang(v), t = add(T, body, new T.BoxGeometry(0.17, 0.035, 0.03), std(T, "#e8eefc", 0.5, 0, 0.6), Math.cos(a) * radius * 0.94, Math.sin(a) * radius * 0.94, 0.03);
      t.rotation.z = a;
    }
    const N = 60, a1 = ang(escape);
    const slices = Array.from({ length: N }, (_, i) => {
      const s = ang(escape * (i + 1) / N), e = ang(escape * i / N);
      return add(T, body, new T.RingGeometry(radius * 0.6, radius * 0.82, 4, 1, s, e - s), std(T, "#ffb23e", 0.5, 0, 0.7), 0, 0, 0.02);
    });
    const notch = new T.Group(); body.add(notch);
    add(T, notch, new T.BoxGeometry(radius * 0.52, 0.09, 0.08), std(T, "#ff4d5e", 0.4, 0, 0.8), radius * 0.9, 0, 0.06);
    notch.rotation.z = a1;
    const needle = new T.Group(); body.add(needle);
    add(T, needle, new T.ConeGeometry(0.07, radius * 0.9, 16), std(T, "#ffffff", 0.3, 0.3, 0.5), radius * 0.45, 0, 0.14).rotation.z = -Math.PI / 2;
    add(T, body, new T.SphereGeometry(0.13, 24, 16), std(T, "#cfd8ee", 0.25, 0.8), 0, 0, 0.14);
    return { group, update: (get, time) => {
      tiny(body, get("on", 1));
      group.visible = body.visible;
      body.traverse((o) => { o.castShadow = false; });     // its shadow read as a stray black outline
      const v = get("value", 0), f = get("fill", 0);
      needle.rotation.z = ang(v) + Math.sin(time * 7) * 0.006;
      tiny(notch, get("mark", 0));
      slices.forEach((s, i) => { s.visible = f > 0.001 && (i + 0.5) / N * escape <= v; });
    } };
  },

  // a stop clock whose filled sector and hand show minutes out of `full`. Anim: min, on.
  stopclock(ctx, { full = 70, radius = 0.6 }) {
    const { THREE: T } = ctx, group = new T.Group(), body = new T.Group(); group.add(body);
    add(T, body, new T.CircleGeometry(radius, 64), std(T, "#eef2fa", 0.6, 0, 0.25));
    add(T, body, new T.TorusGeometry(radius, radius * 0.09, 14, 72), std(T, "#8b97b5", 0.25, 0.8), 0, 0, 0.02);
    add(T, body, new T.CylinderGeometry(radius * 0.11, radius * 0.11, radius * 0.22, 16), std(T, "#8b97b5", 0.25, 0.8), 0, radius * 1.17, 0);
    for (let i = 0; i < 12; i++) {
      const a = i / 12 * TAU;
      add(T, body, new T.BoxGeometry(radius * 0.14, radius * 0.035, 0.02), std(T, "#232b45", 0.6), Math.cos(a) * radius * 0.82, Math.sin(a) * radius * 0.82, 0.03).rotation.z = a;
    }
    const N = 72;
    const slices = Array.from({ length: N }, (_, i) => add(T, body, new T.CircleGeometry(radius * 0.7, 3, Math.PI / 2 - (i + 1) / N * TAU, TAU / N), std(T, "#ff9d42", 0.6, 0, 0.4), 0, 0, 0.012));
    const hand = new T.Group(); body.add(hand);
    add(T, hand, new T.BoxGeometry(radius * 0.06, radius * 0.72, 0.03), std(T, "#c22f3f", 0.4, 0, 0.3), 0, radius * 0.34, 0.06);
    add(T, body, new T.SphereGeometry(radius * 0.08, 20, 14), std(T, "#232b45", 0.4), 0, 0, 0.08);
    return { group, update: (get) => {
      tiny(body, get("on", 1));
      const f = clamp(get("min", 0) / full);
      hand.rotation.z = -f * TAU;
      slices.forEach((s, i) => { s.visible = (i + 0.5) / N <= f; });
    } };
  },

  // a ring of dust thrown up at a touchdown. Anim: burst 0..1.
  puff(ctx, { radius = 0.8, color = "#cbb7a4", seed = 5, count = 46 }) {
    const { THREE: T } = ctx, group = new T.Group(), R = ctx.rng(seed);
    const bits = Array.from({ length: count }, () => {
      const s = new T.Sprite(new T.SpriteMaterial({ map: ctx.sprite(), color, transparent: true, opacity: 0, depthWrite: false }));
      group.add(s); return { s, a: R() * TAU, d: 0.4 + R() * 0.6, h: R(), z: 0.5 + R() };
    });
    return { group, backdrop: true, update: (get) => {
      const u = clamp(get("burst", 0));
      group.visible = u > 0.001 && u < 0.999;
      for (const b of bits) {
        const r = radius * b.d * Math.sqrt(u);
        b.s.position.set(Math.cos(b.a) * r, radius * 0.35 * b.h * Math.sin(u * Math.PI), Math.sin(b.a) * r);
        b.s.scale.setScalar(radius * 0.22 * b.z * (0.5 + u)); b.s.material.opacity = 0.7 * (1 - u);
      }
    } };
  },

  // a round patch of green ground with tufts, for a small Earth set floating beside the moon scene
  turf(ctx, { radius = 0.8 }) {
    const { THREE: T } = ctx, root = new T.Group(), group = new T.Group(), R = ctx.rng(31);
    root.add(group);
    add(T, group, new T.CylinderGeometry(radius, radius * 0.85, 0.18, 48), std(T, "#4f7f33", 0.95), 0, -0.09, 0);
    add(T, group, new T.CylinderGeometry(radius * 0.85, radius * 0.5, 0.3, 48), std(T, "#6b4a30", 0.95), 0, -0.33, 0);
    const blade = new T.ConeGeometry(0.018, 0.13, 5), mat = std(T, "#7fae45", 0.9);
    for (let i = 0; i < 140; i++) {
      const r = Math.sqrt(R()) * radius * 0.94, a = R() * TAU;
      add(T, group, blade, mat, Math.cos(a) * r, 0.04, Math.sin(a) * r).scale.y = 0.6 + R();
    }
    return { group: root, update: (get) => tiny(group, get("on", 1)) };
  },

  // the ground of the smooth ball seen from close up: a gently curved, speckled surface of radius rkm*unit, top at y = 0
  moonground(ctx, { rkm = 6.2, unit = 10, size = 70, color = "#8d7767" }) {
    const { THREE: T, fbm2 } = ctx, group = new T.Group(), R = rkm * unit;
    const geo = new T.PlaneGeometry(size, size, 260, 260).rotateX(-Math.PI / 2), p = geo.attributes.position, cols = new Float32Array(p.count * 3);
    const base = new T.Color(color), c = new T.Color();
    for (let i = 0; i < p.count; i++) {
      const x = p.getX(i), z = p.getZ(i);
      p.setY(i, Math.sqrt(R * R - x * x - z * z) - R);
      c.copy(base).multiplyScalar(0.45 + 0.6 * fbm2(x * 0.5 + 3, z * 0.5) + 0.5 * fbm2(x * 3.1, z * 3.1 + 7));
      cols.set([c.r, c.g, c.b], i * 3);
    }
    geo.setAttribute("color", new T.Float32BufferAttribute(cols, 3)); geo.computeVertexNormals();
    add(T, group, geo, new T.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0 }));
    return { group, backdrop: true, update: () => {} };
  },
};

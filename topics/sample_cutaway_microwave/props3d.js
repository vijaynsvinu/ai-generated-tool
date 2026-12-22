// Props for this topic, made in code only: a microwave oven built from named solid parts (so it can be cut and seen through),
// a flat pancake whose surface shows where the energy lands, the standing wave above it, and the kitchen around them.
// Scale: 1 unit = 10 cm. The counter top is y = 0, the middle of the cavity is x = 0, z = 0, the door faces +z.
// The cavity is exactly six half-waves wide, so the wave is quiet at both metal walls; the wave and the cold spots use the same spacing.
// Every frame is a pure function of time.

const GOLD = "#ffd166", ICE = "#a9e2ff", CAP = "#e8963c";
const FOOD_R = 1.36, FOOD_Y = 0.55, WAVE_Y = 1.6;            // pancake radius and top, height of the wave's middle line
const BACK = -2.1, FRONT = 2.42;                             // the oven from its back panel to the front of the door handle
const clamp = (x) => Math.min(1, Math.max(0, x));
const step01 = (a, b, x) => { const u = clamp((x - a) / (b - a)); return u * u * (3 - 2 * u); };

function canvas(w, h) { const c = document.createElement("canvas"); c.width = w; c.height = h; return c; }
function colorTexture(THREE, c) { const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.anisotropy = 8; return t; }
function noShadow(group) { group.traverse((m) => { if (m.isMesh) { m.castShadow = false; m.receiveShadow = false; } }); }

// a dimension bar along +x from the origin; set(k, swell) draws it from its left end, swell 0..1 makes it thicker
function dimension(THREE, length, leg, color = GOLD, thick = 0.035) {
  const group = new THREE.Group(), mat = new THREE.MeshBasicMaterial({ color });
  const bar = new THREE.Mesh(new THREE.BoxGeometry(length, thick, thick).translate(length / 2, 0, 0), mat);
  const tick = () => new THREE.Mesh(new THREE.BoxGeometry(thick, leg, thick).translate(0, -leg / 2 + 0.05, 0), mat);
  const a = tick(), b = tick(); group.add(bar, a, b);
  return { group, set: (k, swell = 0) => {
    group.visible = k > 0.005; bar.scale.set(Math.max(0.001, k), 1 + swell, 1 + swell); b.position.x = length * k; a.scale.x = b.scale.x = 1 + swell;
  } };
}

export const PROPS = {
  // The hero. Parts: casing, lid (the only see-through shell), cavity, door, controls, magnetron, turntable.
  // params: halfwave_cm (spacing of the quiet points); anim: lamp 0..1, plus cut and ghost from the cutaway tools
  oven(ctx, { halfwave_cm = 6, color = "#d8d0bd" }) {
    const { THREE } = ctx, group = new THREE.Group(), W = 6 * halfwave_cm / 10, w = W / 2;
    const part = (name) => { const g = new THREE.Group(); g.name = name; group.add(g); return g; };
    const std = (c, roughness, metalness = 0) => new THREE.MeshStandardMaterial({ color: c, roughness, metalness });
    const paint = std(color, 0.42), metal = std("#87929c", 0.46, 0.35), dark = std("#15191e", 0.3, 0.2), steel = std("#c3c9ce", 0.28, 0.8), copper = std("#b4663a", 0.38, 0.6);
    const put = (g, geo, mat, x, y, z, cap) => { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); if (cap) m.userData.cap = cap; g.add(m); return m; };
    // a solid slab given by its two corners
    const slab = (g, mat, a, b, cap) => put(g, new THREE.BoxGeometry(b[0] - a[0], b[1] - a[1], b[2] - a[2]), mat, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, (a[2] + b[2]) / 2, cap);
    const L = -w - 0.24, R = w + 1.24;                        // outside left and right; the controls and electronics sit on the right

    const casing = part("casing");
    slab(casing, paint, [L, 0.12, BACK], [R, 0.21, 2.0], CAP);
    slab(casing, paint, [L, 0.21, BACK], [L + 0.09, 2.86, 2.0], CAP); slab(casing, paint, [R - 0.09, 0.21, BACK], [R, 2.86, 2.0], CAP);
    slab(casing, paint, [L + 0.09, 0.21, BACK], [R - 0.09, 2.86, BACK + 0.08], CAP);
    for (const x of [L + 0.35, R - 0.35]) for (const z of [-1.7, 1.4]) put(casing, new THREE.CylinderGeometry(0.13, 0.1, 0.12, 24), dark, x, 0.06, z);
    for (let i = 0; i < 9; i++) slab(casing, dark, [R - 0.005, 0.9 + i * 0.14, -1.5], [R + 0.01, 0.95 + i * 0.14, -0.5]);      // cooling slots

    const lid = part("lid"); lid.userData.shell = true;
    // own colours as the cut colour: the lid fades out, so its cut faces must not flash orange on the way
    slab(lid, paint, [L, 2.86, BACK], [R, 2.95, 2.0], color); slab(lid, metal, [-w - 0.06, 2.65, -w - 0.06], [w + 0.06, 2.71, 1.96], "#87929c");

    const cavity = part("cavity");
    slab(cavity, metal, [-w - 0.06, 0.29, -w - 0.06], [w + 0.06, 0.35, 1.96], CAP);
    slab(cavity, metal, [-w - 0.06, 0.35, -w - 0.06], [-w, 2.65, 1.96], CAP); slab(cavity, metal, [w, 0.35, -w - 0.06], [w + 0.06, 2.65, 1.96], CAP);
    slab(cavity, metal, [-w, 0.35, -w - 0.06], [w, 2.65, -w], CAP);
    slab(cavity, std("#cfc6ae", 0.8), [w - 0.025, 1.25, -0.45], [w + 0.005, 1.95, 0.45]);                                      // the cover where the waves come in
    const bulb = put(cavity, new THREE.SphereGeometry(0.07, 20, 14), new THREE.MeshBasicMaterial({ color: "#ffe2b0" }), -w + 0.1, 2.35, -w + 0.16);
    const lamp = new THREE.PointLight("#ffdcae", 2.4, 7, 1.4); lamp.position.set(-0.6, 2.4, -0.7); cavity.add(lamp);

    const door = part("door"), dl = L, dr = w + 0.1;
    // the door is cut away flat-on, so its cut faces keep the door's own colours (orange here would fill the picture)
    slab(door, paint, [dl, 0.14, 2.0], [dr, 0.52, 2.2], color); slab(door, paint, [dl, 2.5, 2.0], [dr, 2.93, 2.2], color);
    slab(door, paint, [dl, 0.52, 2.0], [dl + 0.42, 2.5, 2.2], color); slab(door, paint, [dr - 0.5, 0.52, 2.0], [dr, 2.5, 2.2], color);
    const cv = canvas(1024, 640), g = cv.getContext("2d"), sheen = g.createLinearGradient(0, 0, 1024, 640);
    sheen.addColorStop(0, "#39434c"); sheen.addColorStop(0.45, "#20272d"); sheen.addColorStop(1, "#12161a"); g.fillStyle = sheen; g.fillRect(0, 0, 1024, 640);
    g.fillStyle = "rgba(0,0,0,.55)"; for (let y = 0; y < 40; y++) for (let x = 0; x < 64; x++) { g.beginPath(); g.arc(8 + x * 16, 8 + y * 16, 4.6, 0, 7); g.fill(); }   // the metal mesh in the window
    slab(door, new THREE.MeshStandardMaterial({ map: colorTexture(THREE, cv), roughness: 0.16, metalness: 0.1 }), [dl + 0.42, 0.52, 2.05], [dr - 0.5, 2.5, 2.16], "#171c21");
    put(door, new THREE.CylinderGeometry(0.055, 0.055, 1.9, 24), steel, dr - 0.2, 1.5, FRONT - 0.055);
    for (const y of [0.72, 2.28]) slab(door, steel, [dr - 0.24, y - 0.04, 2.2], [dr - 0.16, y + 0.04, FRONT - 0.06]);

    const controls = part("controls"), cl = dr + 0.02, cx = (cl + R) / 2;
    slab(controls, dark, [cl, 0.14, 2.0], [R, 2.93, 2.18]);
    slab(controls, new THREE.MeshBasicMaterial({ color: "#1d5a50" }), [cl + 0.14, 2.35, 2.17], [R - 0.14, 2.7, 2.19]);
    for (const dx of [-0.24, -0.1, 0.1, 0.24]) slab(controls, new THREE.MeshBasicMaterial({ color: "#7df0cf" }), [cx + dx - 0.045, 2.5, 2.185], [cx + dx + 0.045, 2.53, 2.2]);
    for (let r = 0; r < 4; r++) for (let c = 0; c < 3; c++) slab(controls, steel, [cx - 0.35 + c * 0.25, 1.98 - r * 0.22, 2.17], [cx - 0.15 + c * 0.25, 2.12 - r * 0.22, 2.21]);
    const knob = put(controls, new THREE.CylinderGeometry(0.24, 0.27, 0.16, 40), steel, cx, 0.76, 2.25); knob.rotation.x = Math.PI / 2;
    slab(controls, dark, [cx - 0.02, 0.8, 2.32], [cx + 0.02, 0.98, 2.345]);

    // the tube that makes the microwaves: a finned block beside the cavity, its antenna facing the entry
    const magnetron = part("magnetron"), mx = w + 0.64;
    put(magnetron, new THREE.CylinderGeometry(0.2, 0.2, 0.8, 32), copper, mx, 1.6, 0);
    for (let i = 0; i < 7; i++) slab(magnetron, steel, [mx - 0.32, 1.3 + i * 0.1, -0.34], [mx + 0.32, 1.325 + i * 0.1, 0.34]);
    for (const y of [1.17, 2.02]) put(magnetron, new THREE.CylinderGeometry(0.3, 0.3, 0.12, 32), dark, mx, y, 0);
    const antenna = put(magnetron, new THREE.CylinderGeometry(0.07, 0.07, 0.26, 20), copper, mx - 0.42, 1.6, 0); antenna.rotation.z = Math.PI / 2;

    // glass plate on its roller ring
    const turntable = part("turntable"), v = (x, y) => new THREE.Vector2(x, y);
    put(turntable, new THREE.LatheGeometry([v(0, 0), v(1.38, 0), v(1.52, 0.09), v(1.5, 0.11), v(1.4, 0.05), v(0, 0.04)], 96), std("#a9c6d0", 0.12, 0.05), 0, 0.42, 0);
    const track = put(turntable, new THREE.TorusGeometry(0.9, 0.025, 10, 72), dark, 0, 0.385, 0); track.rotation.x = Math.PI / 2;

    // the visible outline follows the cut, so the framing check never reserves room for the part that was taken away
    const outline = []; for (const x of [L, R]) for (const y of [0, 2.95]) for (const z of [BACK, FRONT]) outline.push([x, y, z]);
    const mid = (BACK + FRONT) / 2, reach = (FRONT - BACK) / 2 + 0.01;
    return { group, outline, update: (get) => {
      const front = Math.min(FRONT, mid + reach * (1 - clamp(get("cut", 0)))), on = get("lamp", 1);
      for (let i = 1; i < outline.length; i += 2) outline[i][2] = front;
      lid.visible = get("lid", 1) > 0.5;                                                 // "lid": 0 on the world entry takes the lid off for a shot from above
      lid.traverse((m) => { if (m.isMesh) m.castShadow = false; });                      // a see-through lid must not leave a shadow inside
      lamp.intensity = 2.4 * on; bulb.castShadow = false;
    } };
  },

  // A flat pancake on the plate. Two crossed standing waves heat it: the quiet points form a square grid, halfwave_cm apart.
  // anim: heat 0..1 (the map spreads from the middle), mark 0..1 (a ring on every cold spot), gap 0..1 (the distance between two of them),
  //       pulse 0..1 (those two rings swell), grid 0..1 (lines through the rows and columns)
  pancake(ctx, { halfwave_cm = 6 }) {
    const { THREE, fbm2 } = ctx, group = new THREE.Group(), s = halfwave_cm / 10, k = Math.PI / s;
    const v = (x, y) => new THREE.Vector2(x, y), edge = new THREE.MeshStandardMaterial({ color: "#b9742f", roughness: 0.85 });
    const rim = new THREE.Mesh(new THREE.LatheGeometry([v(0, -0.08), v(FOOD_R - 0.04, -0.08), v(FOOD_R + 0.02, -0.04), v(FOOD_R, 0), v(0, -0.02)], 96), edge); group.add(rim);

    const geo = new THREE.RingGeometry(0.004, FOOD_R, 160, 72).rotateX(-Math.PI / 2), pos = geo.attributes.position, n = pos.count;
    const colors = new Float32Array(n * 3); geo.setAttribute("color", new THREE.BufferAttribute(colors, 3));
    const energy = new Float32Array(n), radius = new Float32Array(n), grain = new Float32Array(n);
    for (let i = 0; i < n; i++) {
      const x = pos.getX(i), z = pos.getZ(i), a = Math.sin(k * x), b = Math.sin(k * z);
      energy[i] = (a * a + b * b) / 2; radius[i] = Math.hypot(x, z); grain[i] = fbm2(x * 5 + 20, z * 5 + 20);
    }
    const top = new THREE.Mesh(geo, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.6 })); top.name = "food"; top.frustumCulled = false; group.add(top);
    const batter = new THREE.Color("#dba95c"), toast = new THREE.Color("#a5642a"), cold = new THREE.Color("#0b5cff"), mild = new THREE.Color("#7a2a6a"), hot = new THREE.Color("#ff6a14"), peak = new THREE.Color("#ffc23a");
    const c = new THREE.Color(), h = new THREE.Color();
    let last = "";
    const paint = (heat, time) => {
      const key = heat < 0.001 ? "plain" : `${heat.toFixed(4)}|${time.toFixed(3)}`; if (key === last) return; last = key;
      const front = heat * (FOOD_R + 0.35);
      for (let i = 0; i < n; i++) {
        const on = heat < 0.001 ? 0 : step01(0, 0.35, front - radius[i]), q = grain[i], fade = step01(0, 0.1, FOOD_R - radius[i]);
        const e = clamp(energy[i] + (q - 0.5) * 0.12 * energy[i] + 0.03 * Math.sin(time * 3 + q * 14) * energy[i]);
        h.copy(cold).lerp(mild, step01(0.1, 0.27, e)).lerp(hot, step01(0.24, 0.48, e)).lerp(peak, step01(0.66, 1, e));
        c.copy(batter).lerp(toast, step01(0.42, 0.72, q)).lerp(h, on);
        colors[i * 3] = c.r; colors[i * 3 + 1] = c.g; colors[i * 3 + 2] = c.b;
        pos.setY(i, 0.004 + (0.015 * q + 0.13 * e * on) * fade);
      }
      pos.needsUpdate = true; geo.attributes.color.needsUpdate = true; geo.computeVertexNormals();
    };

    // one ring per cold spot that lies on the food
    const ice = new THREE.MeshBasicMaterial({ color: ICE }), spots = [];
    for (let i = -2; i <= 2; i++) for (let j = -2; j <= 2; j++) {
      if (Math.hypot(i, j) * s > FOOD_R - 0.1) continue;
      const m = new THREE.Mesh(new THREE.TorusGeometry(0.13, 0.014, 10, 48).rotateX(Math.PI / 2), ice);
      m.position.set(i * s, 0.06, j * s); if (i === -1 && j === 1) m.name = "cold_spot"; group.add(m);
      spots.push({ m, i, j, late: Math.hypot(i, j) / 2 * 0.5 });
    }
    // lines through the spots, drawn outwards from the middle of each row and column
    const lines = [];
    for (let a = -1; a <= 1; a++) {
      const reach = Math.max(...spots.filter((q) => q.j === a).map((q) => q.i)) * s;
      for (const along of ["x", "z"]) {
        const m = new THREE.Mesh(along === "x" ? new THREE.BoxGeometry(reach * 2, 0.014, 0.018) : new THREE.BoxGeometry(0.018, 0.014, reach * 2), ice);
        m.position.set(along === "x" ? 0 : a * s, 0.13, along === "x" ? a * s : 0); group.add(m); lines.push({ m, along });
      }
    }
    // white and thick: gold disappears on the hot food
    const gap = dimension(THREE, s, 0.22, "#ffffff", 0.06); gap.group.position.set(0, 0.24, 0); group.add(gap.group);
    let ready = false;
    return { group, update: (get, time) => {
      if (!ready) { noShadow(group); top.receiveShadow = rim.receiveShadow = true; ready = true; }
      paint(clamp(get("heat", 0)), time);
      const mark = clamp(get("mark", 0)), pulse = clamp(get("pulse", 0)), grid = clamp(get("grid", 0));
      for (const q of spots) {
        const u = step01(q.late, q.late + 0.5, mark), pair = q.j === 0 && (q.i === 0 || q.i === 1);
        q.m.scale.setScalar(Math.max(0.001, u * (1 + (pair ? 0.45 * pulse : 0)))); q.m.visible = u > 0.002;
      }
      for (const l of lines) { l.m.visible = grid > 0.002; l.m.scale[l.along] = Math.max(0.001, grid); }
      gap.set(clamp(get("gap", 0)));
    } };
  },

  // The standing wave from wall to wall. It swings up and down in place; its quiet points never move.
  // params: wavelength_cm; anim: grow 0..1 (drawn from the wall where the waves come in), span 0..1 (one full wave is measured and turns gold),
  //         drop 0..1 (threads from the quiet points down to the food), settle 0..1 (it comes to rest at full height),
  //         pulse 0..1 (the measured wave and its bar swell while the rest of the wave dims)
  standing_wave(ctx, { wavelength_cm = 12, amplitude = 0.42 }) {
    const { THREE } = ctx, group = new THREE.Group(), lam = wavelength_cm / 10, s = lam / 2, len = lam * 3;
    const uniforms = { A: { value: amplitude }, k: { value: Math.PI * 2 / lam }, osc: { value: 1 }, grow: { value: 0 }, span: { value: 0 }, swell: { value: 0 }, len: { value: len }, s: { value: s },
      c: { value: new THREE.Color("#35c8ff") }, gold: { value: new THREE.Color(GOLD) } };
    const head = "uniform float grow,span,swell,len,s;uniform vec3 c,gold;varying float vx;varying float vv;void main(){if(len*.5-vx>len*grow)discard;float g=step(-s,vx)*step(vx,-s+2.*s*span);float dim=1.-.65*swell*(1.-g);vec3 q=mix(c,gold,g);";
    const line = new THREE.Mesh(new THREE.TubeGeometry(new THREE.LineCurve3(new THREE.Vector3(-len / 2, 0, 0), new THREE.Vector3(len / 2, 0, 0)), 420, 0.04, 12),
      new THREE.ShaderMaterial({ uniforms, vertexShader: "uniform float A,k,osc,swell,s;varying float vx;varying float vv;void main(){vec3 p=position;vx=p.x;vv=0.;p+=normal*.045*swell*step(abs(p.x),s);p.y+=A*osc*sin(k*p.x);gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}",
        fragmentShader: head + "gl_FragColor=vec4(q*1.1*dim,1.);}" }));
    line.name = "wave";
    // the space the wave swings through
    const veil = new THREE.Mesh(new THREE.PlaneGeometry(len, 2, 420, 8), new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide,
      vertexShader: "uniform float A,k;varying float vx;varying float vv;void main(){vec3 p=position;vx=p.x;vv=p.y;p.y*=A*sin(k*p.x);gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}",
      fragmentShader: head + "gl_FragColor=vec4(q,(.2+.5*smoothstep(.9,1.,abs(vv)))*dim);}" }));
    veil.renderOrder = 2; line.frustumCulled = veil.frustumCulled = false; group.add(veil, line);

    const ice = new THREE.MeshBasicMaterial({ color: ICE }), nodes = [], fall = WAVE_Y - FOOD_Y - 0.06;
    for (let i = -2; i <= 2; i++) {
      const bead = new THREE.Mesh(new THREE.SphereGeometry(0.07, 24, 16), ice); bead.position.x = i * s;
      const thread = new THREE.Mesh(new THREE.CylinderGeometry(0.014, 0.014, fall, 10).translate(0, -fall / 2, 0), ice); thread.position.x = i * s;
      group.add(bead, thread); nodes.push({ bead, thread, x: i * s });
    }
    const span = dimension(THREE, lam, amplitude + 0.2); span.group.position.set(-s, amplitude + 0.15, 0); group.add(span.group);
    let ready = false;
    return { group, update: (get, time) => {
      if (!ready) { noShadow(group); ready = true; }
      const grow = clamp(get("grow", 0)), settle = clamp(get("settle", 0)), drop = clamp(get("drop", 0)), sp = clamp(get("span", 0)), pulse = clamp(get("pulse", 0));
      uniforms.swell.value = pulse; group.visible = grow > 0.002; uniforms.grow.value = grow; uniforms.span.value = sp; uniforms.osc.value = Math.cos(time * 5) * (1 - settle) + settle;
      for (const q of nodes) {
        const u = step01(0, 0.12, grow - (len / 2 - q.x) / len);
        q.bead.scale.setScalar(Math.max(0.001, u)); q.thread.visible = drop > 0.002; q.thread.scale.y = Math.max(0.001, drop);
      }
      span.set(sp, pulse);
    } };
  },

  // the place: a wooden counter with cupboards under it, a tiled wall and a wall cupboard above
  kitchen(ctx, { tile = "#35525c", wood = "#8a5f3c" }) {
    const { THREE } = ctx, R = ctx.rng(41), group = new THREE.Group();
    const a = canvas(1024, 1024), g = a.getContext("2d"), base = new THREE.Color(tile); g.fillStyle = "#24363d"; g.fillRect(0, 0, 1024, 1024);
    for (let y = 0; y < 8; y++) for (let x = -1; x < 4; x++) { g.fillStyle = "#" + base.clone().multiplyScalar(0.82 + R() * 0.36).getHexString(); g.fillRect(x * 256 + (y % 2) * 128 + 4, y * 128 + 4, 248, 120); }
    const tiles = colorTexture(THREE, a); tiles.wrapS = tiles.wrapT = THREE.RepeatWrapping; tiles.repeat.set(8, 6);
    const b = canvas(1024, 512), d = b.getContext("2d"); d.fillStyle = wood; d.fillRect(0, 0, 1024, 512);
    for (let i = 0; i < 1500; i++) { d.fillStyle = `rgba(${R() < 0.6 ? "36,18,6" : "255,214,160"},${0.03 + R() * 0.07})`; d.fillRect(R() * 1024 - 200, R() * 512, 120 + R() * 600, 1 + R() * 2.5); }
    for (let i = 1; i < 5; i++) { d.fillStyle = "rgba(30,14,4,.45)"; d.fillRect(0, i * 102, 1024, 2); }
    const grain = colorTexture(THREE, b); grain.wrapS = grain.wrapT = THREE.RepeatWrapping; grain.repeat.set(3, 1);
    const box = (mat, w, h, dep, x, y, z) => { const m = new THREE.Mesh(new THREE.BoxGeometry(w, h, dep), mat); m.position.set(x, y, z); group.add(m); return m; };
    const front = new THREE.MeshStandardMaterial({ color: "#2b3d47", roughness: 0.6 }), steel = new THREE.MeshStandardMaterial({ color: "#b9bec2", roughness: 0.3, metalness: 0.8 });
    box(new THREE.MeshStandardMaterial({ map: tiles, roughness: 0.32 }), 48, 30, 0.3, 0, 9, -3.05);
    box(new THREE.MeshStandardMaterial({ map: grain, roughness: 0.5 }), 48, 0.4, 7.4, 0, -0.2, 0.8);
    for (let i = -4; i <= 4; i++) {
      box(front, 4.9, 7.6, 0.3, i * 5, -4.3, 4.1); box(steel, 1.5, 0.12, 0.16, i * 5, -1.15, 4.33);        // cupboards under the counter
      box(front, 4.9, 5, 1.5, i * 5 + 2.5, 8.1, -2.15); box(steel, 1.5, 0.12, 0.16, i * 5 + 2.5, 5.95, -1.32);     // and on the wall
    }
    return { group, backdrop: true, update: () => {} };
  },
};

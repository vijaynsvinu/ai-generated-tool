// Props for this topic, made in code only: a clapboard farmhouse, a corn field, a leafy tree, a barn, a split-rail fence,
// falling snow, a volcano island in the sea, a globe with simplified continents, a map pin and a small erupting volcano, and a sky backdrop.
// Every frame is a pure function of time: no clock, no unseeded randomness, nothing loaded from files.

const deg = Math.PI / 180;

// merge several geometries (each already placed) into one non-indexed geometry with positions and normals
function merge(THREE, list) {
  const pos = [], nor = [];
  for (const g0 of list) {
    const g = g0.index ? g0.toNonIndexed() : g0; g.computeVertexNormals();
    pos.push(...g.attributes.position.array); nor.push(...g.attributes.normal.array);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  return g;
}

// a canvas texture of horizontal boards, for clapboard or barn siding
function boards(THREE, rng, base, line, rows) {
  const c = document.createElement("canvas"); c.width = 256; c.height = 256; const g = c.getContext("2d");
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 900; i++) { const v = rng(); g.fillStyle = `rgba(${v < 0.5 ? "0,0,0" : "255,255,255"},${0.03 + rng() * 0.04})`; g.fillRect(rng() * 256, rng() * 256, 6 + rng() * 40, 1 + rng() * 2); }
  g.fillStyle = line; for (let r = 0; r < rows; r++) g.fillRect(0, Math.round(r * 256 / rows), 256, 3);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
}

export const PROPS = {
  // a two-storey clapboard farmhouse facing +z: stone footing, white boards, sash windows, a porch, a slate roof that takes snow (prop "snow" 0..1)
  farmhouse(ctx, { width = 4.2, depth = 3.2, wall = 3.1, color = "#ece6d8", roof = "#3b3f46", trim = "#fbfaf6" }) {
    const { THREE } = ctx, R = ctx.rng(31), group = new THREE.Group();
    const tex = boards(THREE, R, color, "rgba(90,80,70,.28)", 14); tex.repeat.set(2, 1);
    const wallM = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.85 });
    const trimM = new THREE.MeshStandardMaterial({ color: trim, roughness: 0.6 });
    const roofM = new THREE.MeshStandardMaterial({ color: roof, roughness: 0.7 });
    const shutM = new THREE.MeshStandardMaterial({ color: roof, roughness: 0.7 });      // shutters keep their colour when the roof takes snow
    const glassM = new THREE.MeshStandardMaterial({ color: "#1d2a3a", roughness: 0.12, metalness: 0.3, emissive: "#ffb766", emissiveIntensity: 0.12 });
    const stoneM = new THREE.MeshStandardMaterial({ color: "#7d776f", roughness: 0.95 });
    const brickM = new THREE.MeshStandardMaterial({ color: "#7a3b2e", roughness: 0.9 });
    const add = (geo, m, x, y, z, ry = 0) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); o.rotation.y = ry; group.add(o); return o; };
    add(new THREE.BoxGeometry(width + 0.15, 0.35, depth + 0.15), stoneM, 0, 0.17, 0);
    add(new THREE.BoxGeometry(width, wall, depth), wallM, 0, 0.35 + wall / 2, 0);
    // gable ends: triangles of wall under the roof, ridge running along x
    const rh = 1.45, top = 0.35 + wall, ov = 0.28;
    const tri = new THREE.Shape(); tri.moveTo(-depth / 2, 0); tri.lineTo(depth / 2, 0); tri.lineTo(0, rh); tri.lineTo(-depth / 2, 0);
    const gable = new THREE.ExtrudeGeometry(tri, { depth: width - 0.02, bevelEnabled: false }); gable.rotateY(Math.PI / 2); gable.translate(-(width - 0.02) / 2, top, 0);
    group.add(new THREE.Mesh(gable, wallM));
    // two roof planes from the ridge down past the walls (overhang), sloping like the gables
    const half = depth / 2 + ov, drop = rh * half / (depth / 2), slope = Math.hypot(half, drop), ang = Math.atan2(rh, depth / 2);
    for (const s of [-1, 1]) {
      const r = add(new THREE.BoxGeometry(width + 2 * ov, 0.12, slope), roofM, 0, top + rh - drop / 2 + 0.07, s * half / 2);
      r.rotation.x = s * ang;
    }
    add(new THREE.BoxGeometry(width + 2 * ov, 0.1, 0.12), trimM, 0, top + rh + 0.05, 0);
    add(new THREE.BoxGeometry(0.45, 1.6, 0.45), brickM, width * 0.28, top + rh - 0.1, -0.2);
    // corner boards and eave trim
    for (const x of [-width / 2, width / 2]) for (const z of [-depth / 2, depth / 2]) add(new THREE.BoxGeometry(0.12, wall, 0.12), trimM, x, 0.35 + wall / 2, z);
    for (const z of [-depth / 2 - 0.02, depth / 2 + 0.02]) add(new THREE.BoxGeometry(width + 0.1, 0.14, 0.06), trimM, 0, top - 0.05, z);
    // sash windows: two floors on the front and back, two on each side
    const win = (x, y, z, ry) => {
      add(new THREE.BoxGeometry(0.62, 0.9, 0.06), trimM, x, y, z, ry);
      const g = add(new THREE.BoxGeometry(0.5, 0.78, 0.08), glassM, x, y, z, ry);
      const bar = add(new THREE.BoxGeometry(0.5, 0.04, 0.1), trimM, x, y, z, ry); bar.position.copy(g.position);
      const sh1 = add(new THREE.BoxGeometry(0.2, 0.9, 0.05), shutM, 0, y, 0, ry), sh2 = add(new THREE.BoxGeometry(0.2, 0.9, 0.05), shutM, 0, y, 0, ry);
      const ox = Math.cos(ry) * 0.43, oz = -Math.sin(ry) * 0.43; sh1.position.set(x + ox, y, z + oz); sh2.position.set(x - ox, y, z - oz);
    };
    for (const y of [1.3, 2.75]) {
      for (const x of [-1.35, 1.35]) { win(x, y, depth / 2 + 0.03, 0); win(x, y, -depth / 2 - 0.03, 0); }
      for (const z of [-0.7, 0.7]) { win(width / 2 + 0.03, y, z, Math.PI / 2); win(-width / 2 - 0.03, y, z, Math.PI / 2); }
    }
    win(0, 2.75, depth / 2 + 0.03, 0);
    // front door and porch
    add(new THREE.BoxGeometry(0.75, 1.45, 0.08), new THREE.MeshStandardMaterial({ color: "#3d5a48", roughness: 0.6 }), 0, 1.07, depth / 2 + 0.04);
    add(new THREE.BoxGeometry(2.2, 0.16, 1.1), new THREE.MeshStandardMaterial({ color: "#8a8077", roughness: 0.9 }), 0, 0.42, depth / 2 + 0.55);
    const porchRoof = add(new THREE.BoxGeometry(2.4, 0.08, 1.2), roofM, 0, 2.05, depth / 2 + 0.58); porchRoof.rotation.x = 0.18;
    for (const x of [-1.0, 1.0]) add(new THREE.CylinderGeometry(0.06, 0.06, 1.6, 10), trimM, x, 1.25, depth / 2 + 1.0);
    const base = new THREE.Color(roof), snowC = new THREE.Color("#eef3f8");
    return { group, update: (get) => {
      group.visible = get("on", 1) > 0.01;
      roofM.color.copy(base).lerp(snowC, Math.min(1, Math.max(0, get("snow", 0))) * 0.92);
    } };
  },

  // a field of corn in rows, swaying; "frost" 0..1 turns the leaves pale and grey-white
  corn(ctx, { x0 = -7, x1 = 7, z0 = 4.8, z1 = 13, row = 0.8, step = 0.42, size = 1, seed = 4 }) {
    const { THREE } = ctx, R = ctx.rng(seed), parts = [];
    const stalk = new THREE.CylinderGeometry(0.018, 0.03, 1.9, 6); stalk.translate(0, 0.95, 0); parts.push(stalk);
    for (let k = 0; k < 7; k++) {                     // leaves: curved strips that arc out and droop
      const seg = 7, L = 0.55 + 0.1 * Math.sin(k * 1.7), wdt = 0.07, pts = [];
      const y0 = 0.35 + k * 0.22, a = k * 2.4;
      for (let i = 0; i < seg; i++) {
        const u0 = i / seg, u1 = (i + 1) / seg;
        const P = (u, s) => { const r = u * L, y = y0 + Math.sin(u * 2.2) * 0.32 - u * u * 0.4, w = wdt * Math.sin(Math.PI * (0.15 + u * 0.85)) * s;
          return [Math.cos(a) * r - Math.sin(a) * w, y, Math.sin(a) * r + Math.cos(a) * w]; };
        const p00 = P(u0, -1), p01 = P(u0, 1), p10 = P(u1, -1), p11 = P(u1, 1);
        pts.push(...p00, ...p10, ...p11, ...p00, ...p11, ...p01);
      }
      const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3)); parts.push(g);
    }
    const tassel = new THREE.ConeGeometry(0.05, 0.28, 5); tassel.translate(0, 2.02, 0); parts.push(tassel);
    const geo = merge(THREE, parts);
    const spots = [];
    for (let x = x0; x <= x1 + 1e-6; x += row) for (let z = z0; z <= z1 + 1e-6; z += step) spots.push([x + (R() - 0.5) * 0.12, z + (R() - 0.5) * 0.12, size * (0.85 + R() * 0.3), R() * 6.28, R()]);
    const mat = new THREE.MeshStandardMaterial({ roughness: 0.8, side: THREE.DoubleSide });
    const mesh = new THREE.InstancedMesh(geo, mat, spots.length), d = new THREE.Object3D(), c = new THREE.Color();
    const green = [new THREE.Color("#4e7f2c"), new THREE.Color("#6a9a35"), new THREE.Color("#3e6a24")], frostC = new THREE.Color("#dfe6ea");
    let lastFrost = -1;
    const group = new THREE.Group(); group.add(mesh);
    return { group, backdrop: true, update: (get, time) => {
      group.visible = get("on", 1) > 0.01;
      spots.forEach(([x, z, s, ph], i) => {
        d.position.set(x, ctx.groundY(x, z), z); d.scale.setScalar(s); d.rotation.set(Math.sin(time * 1.3 + ph) * 0.035, ph, Math.cos(time * 1.1 + ph * 1.3) * 0.035);
        d.updateMatrix(); mesh.setMatrixAt(i, d.matrix);
      });
      mesh.instanceMatrix.needsUpdate = true;
      const f = Math.min(1, Math.max(0, get("frost", 0)));
      if (Math.abs(f - lastFrost) > 0.004) {
        lastFrost = f;
        spots.forEach((sp, i) => { c.copy(green[i % 3]).multiplyScalar(0.85 + sp[4] * 0.3).lerp(frostC, f * (0.7 + sp[4] * 0.25)); mesh.setColorAt(i, c); });
        mesh.instanceColor.needsUpdate = true;
      }
    } };
  },

  // a broad leafy tree: tapered trunk, a few limbs, lumpy leaf clusters; "frost" 0..1 whitens the leaves
  tree(ctx, { height = 5.4, seed = 12 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group();
    const bark = new THREE.MeshStandardMaterial({ color: "#4a3a2c", roughness: 1 });
    const trunk = new THREE.Mesh(new THREE.CylinderGeometry(0.16, 0.3, height * 0.55, 10), bark); trunk.position.y = height * 0.275; group.add(trunk);
    const leafM = new THREE.MeshStandardMaterial({ color: "#3f6e2a", roughness: 0.9, flatShading: true });
    const clumps = [];
    for (let i = 0; i < 9; i++) {
      const g = new THREE.IcosahedronGeometry(0.9 + R() * 0.6, 2), p = g.attributes.position;
      for (let j = 0; j < p.count; j++) { const x = p.getX(j), y = p.getY(j), z = p.getZ(j), n = 0.75 + 0.5 * ctx.fbm2(x * 1.7 + i * 3, z * 1.7 + y); p.setXYZ(j, x * n, y * n * 0.85, z * n); }
      g.computeVertexNormals();
      const m = new THREE.Mesh(g, leafM), a = R() * 6.28, r = i === 0 ? 0 : 0.7 + R() * 0.9;
      m.position.set(Math.cos(a) * r, height * 0.62 + R() * height * 0.3, Math.sin(a) * r); group.add(m); clumps.push([m, R() * 6.28]);
      if (i > 0) {                                   // a limb from the trunk to this clump
        const from = new THREE.Vector3(0, height * 0.5, 0), to = m.position.clone(), len = from.distanceTo(to);
        const lg = new THREE.CylinderGeometry(0.05, 0.1, len, 6); lg.rotateX(Math.PI / 2);
        const limb = new THREE.Mesh(lg, bark); limb.position.copy(from).lerp(to, 0.5); limb.lookAt(to); group.add(limb);
      }
    }
    const g0 = new THREE.Color("#3f6e2a"), fr = new THREE.Color("#d8e0e4");
    return { group, backdrop: true, update: (get, time) => {
      group.visible = get("on", 1) > 0.01;
      leafM.color.copy(g0).lerp(fr, Math.min(1, Math.max(0, get("frost", 0))) * 0.8);
      clumps.forEach(([m, ph]) => { m.rotation.set(Math.sin(time * 0.9 + ph) * 0.03, ph, Math.cos(time * 0.7 + ph) * 0.03); });
    } };
  },

  // a red gambrel barn with white trim, front facing +z; "snow" 0..1 on its roof
  barn(ctx, { width = 5, depth = 6.5, wall = 3, color = "#8e2f24" }) {
    const { THREE } = ctx, R = ctx.rng(41), group = new THREE.Group();
    const tex = boards(THREE, R, color, "rgba(40,10,8,.35)", 22); tex.rotation = Math.PI / 2; tex.repeat.set(2, 2);
    const wallM = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.9 }), trimM = new THREE.MeshStandardMaterial({ color: "#f3efe6", roughness: 0.6 });
    const roofM = new THREE.MeshStandardMaterial({ color: "#3a3d42", roughness: 0.75 });
    const body = new THREE.Mesh(new THREE.BoxGeometry(width, wall, depth), wallM); body.position.y = wall / 2; group.add(body);
    const s = new THREE.Shape(), h = width / 2;
    s.moveTo(-h, 0); s.lineTo(-h * 0.72, 1.1); s.lineTo(0, 2.0); s.lineTo(h * 0.72, 1.1); s.lineTo(h, 0); s.lineTo(-h, 0);
    const end = new THREE.ExtrudeGeometry(s, { depth, bevelEnabled: false }); end.translate(0, wall, -depth / 2); group.add(new THREE.Mesh(end, wallM));
    const roofS = new THREE.Shape(); roofS.moveTo(-h - 0.25, -0.05); roofS.lineTo(-h * 0.74 - 0.15, 1.15); roofS.lineTo(0, 2.15); roofS.lineTo(h * 0.74 + 0.15, 1.15); roofS.lineTo(h + 0.25, -0.05);
    roofS.lineTo(h + 0.1, -0.05); roofS.lineTo(h * 0.72, 1.05); roofS.lineTo(0, 1.95); roofS.lineTo(-h * 0.72, 1.05); roofS.lineTo(-h - 0.1, -0.05);
    const roofG = new THREE.ExtrudeGeometry(roofS, { depth: depth + 0.5, bevelEnabled: false }); roofG.translate(0, wall, -depth / 2 - 0.25); group.add(new THREE.Mesh(roofG, roofM));
    const door = new THREE.Mesh(new THREE.BoxGeometry(2.0, 2.3, 0.08), wallM); door.position.set(0, 1.15, depth / 2 + 0.04); group.add(door);
    for (const [w, hgt, x, y] of [[2.1, 0.12, 0, 2.3], [0.12, 2.3, -1.0, 1.15], [0.12, 2.3, 1.0, 1.15], [2.6, 0.1, 0, 1.15]]) {
      const t = new THREE.Mesh(new THREE.BoxGeometry(w, hgt, 0.1), trimM); t.position.set(x, y, depth / 2 + 0.08); if (w > 2.5) t.rotation.z = Math.atan2(2.3, 2.0); group.add(t);
    }
    const base = new THREE.Color("#3a3d42"), snowC = new THREE.Color("#eef3f8");
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; roofM.color.copy(base).lerp(snowC, Math.min(1, Math.max(0, get("snow", 0))) * 0.9); } };
  },

  // a split-rail fence along x
  fence(ctx, { length = 15, seed = 8 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group();
    const wood = new THREE.MeshStandardMaterial({ color: "#6e5a44", roughness: 1 });
    const n = Math.round(length / 2.2);
    for (let i = 0; i <= n; i++) {
      const x = -length / 2 + i * length / n, post = new THREE.Mesh(new THREE.BoxGeometry(0.12, 1.15, 0.12), wood);
      post.position.set(x, ctx.groundY(x, 0) + 0.57, 0); post.rotation.y = (R() - 0.5) * 0.3; group.add(post);
      if (i < n) for (const y of [0.45, 0.9]) {
        const rail = new THREE.Mesh(new THREE.CylinderGeometry(0.05, 0.06, length / n + 0.2, 6), wood);
        rail.rotation.z = Math.PI / 2 + (R() - 0.5) * 0.06; rail.position.set(x + length / n / 2, ctx.groundY(x, 0) + y, (R() - 0.5) * 0.06); group.add(rail);
      }
    }
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; } };
  },

  // big soft snowflakes falling in a fixed region in front of the subject ("on" 0..1)
  flurry(ctx, { count = 800, min = [-5, 0, 1], span = [14, 8, 8.5], size = 0.2, fall = 1.3, seed = 63 }) {
    const { THREE } = ctx, R = ctx.rng(seed), base = [];
    for (let i = 0; i < count; i++) base.push([R() * span[0], R() * span[1], R() * span[2], R() * 6.283, 0.75 + R() * 0.5]);
    const arr = new Float32Array(count * 3), g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(arr, 3));
    const mat = new THREE.PointsMaterial({ color: "#ffffff", size, map: ctx.sprite(), transparent: true, opacity: 0, depthWrite: false, fog: false });
    const pts = new THREE.Points(g, mat); pts.frustumCulled = false;
    const group = new THREE.Group(); group.add(pts);
    return { group, backdrop: true, update: (get, time) => {
      const on = Math.min(1, Math.max(0, get("on", 1))); group.visible = on > 0.01; mat.opacity = on * 0.95;
      if (!group.visible) return;
      base.forEach(([x, y, z, ph, v], i) => {
        const h = y - fall * v * time;
        arr[i * 3] = min[0] + x + Math.sin(time * 1.1 + ph) * 0.25; arr[i * 3 + 1] = min[1] + h - Math.floor(h / span[1]) * span[1]; arr[i * 3 + 2] = min[2] + z + Math.cos(time * 0.9 + ph) * 0.2;
      });
      g.attributes.position.needsUpdate = true;
    } };
  },

  // a volcano rising out of the sea: concave gullied slopes (forest at the foot, bare dark rock at the top), a crater, lava streams on the +z side.
  // anim: on 0/1, glow 0..1 (crater and lava light), flow 0..1 (how far the lava has run). Put an eruption column at the crater (about 0.75 x height).
  volcano(ctx, { radius = 4.6, height = 4.2, crater = 0.55, water = "#123a52" }) {
    const { THREE } = ctx, group = new THREE.Group();
    const cone = (u) => height * Math.pow(Math.max(0, 1 - u), 1.6), rim = cone(crater / radius);
    const hAt = (r, a) => {
      if (r < crater) return rim - 0.5 * (1 - (r / crater) * (r / crater));
      const u = Math.min(1, r / radius), x = Math.cos(a), z = Math.sin(a), body = Math.sin(Math.PI * Math.min(1, (r - crater) / (radius - crater)));
      const gully = fbmC(x * 4 + u * 1.5 + 9, z * 4 + u * 1.5 + 9), fine = fbmC(x * r * 2.4 + 30, z * r * 2.4 + 30);
      return cone(u) - 0.08 + body * (gully * 1.25 + fine * 0.35);
    };
    function fbmC(x, y) { return ctx.fbm2(x, y) - 0.48; }
    const NR = 90, NA = 220, pos = [], col = [], idx = [], c = new THREE.Color();
    const sand = new THREE.Color("#a08c64"), forest = new THREE.Color("#35512a"), earth = new THREE.Color("#6b5138"), rock = new THREE.Color("#3a322d");
    const step = (a, b, v) => { const t = Math.min(1, Math.max(0, (v - a) / (b - a))); return t * t * (3 - 2 * t); };
    for (let i = 0; i <= NR; i++) for (let j = 0; j < NA; j++) {
      const r = 0.02 + (radius * 1.04 - 0.02) * i / NR, a = j / NA * Math.PI * 2, x = Math.cos(a) * r, z = Math.sin(a) * r;
      const y = r > radius ? -0.2 : hAt(r, a), n = fbmC(x * 1.8 + 60, z * 1.8 + 60);
      pos.push(x, y, z);
      c.copy(sand).lerp(forest, step(0.03, 0.14, y)).lerp(earth, step(0.9, 1.6, y + n * 1.6)).lerp(rock, step(1.8, 2.7, y + n * 1.4)).multiplyScalar(1 + n * 0.8);
      col.push(c.r, c.g, c.b);
    }
    for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) {
      const k = (j + 1) % NA, p = i * NA + j, q = i * NA + k, s = (i + 1) * NA + j, t = (i + 1) * NA + k;
      idx.push(p, q, s, s, q, t);
    }
    const mg = new THREE.BufferGeometry(); mg.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); mg.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); mg.setIndex(idx); mg.computeVertexNormals();
    group.add(new THREE.Mesh(mg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0, fog: false })));
    // the glowing crater and lava streams that follow the slope
    const lavaM = new THREE.MeshStandardMaterial({ color: "#2a0f08", emissive: "#ff5a14", emissiveIntensity: 0, roughness: 0.9, fog: false });
    const pool = new THREE.Mesh(new THREE.CircleGeometry(crater * 0.8, 32), lavaM); pool.rotation.x = -Math.PI / 2; pool.position.y = rim - 0.12; group.add(pool);
    const SEG = 70, streams = [[1.05, 0.5], [1.5, 0.62], [1.95, 0.42], [2.5, 0.52]].map(([a0, reach], s) => {
      const pts = [];
      for (let i = 0; i <= 24; i++) { const u = i / 24, r = crater * 0.92 + (radius * reach - crater) * u, a = a0 + Math.sin(u * 7 + s * 2) * 0.07 * (1 - u * 0.4); pts.push(new THREE.Vector3(Math.cos(a) * r, hAt(r, a) + 0.03, Math.sin(a) * r)); }
      const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), SEG, 0.06, 6), lavaM); group.add(m); return m;
    });
    const lamp = new THREE.PointLight("#ff7a2a", 0, 9, 1.6); lamp.position.set(0, rim + 0.9, 0.6); group.add(lamp);
    // the sea around the island
    const sg = new THREE.PlaneGeometry(120, 120, 100, 100).rotateX(-Math.PI / 2), sp = sg.attributes.position;
    group.add(new THREE.Mesh(sg, new THREE.MeshStandardMaterial({ color: water, roughness: 0.32, metalness: 0, envMapIntensity: 0.6, fog: false })));
    const outline = [[0, rim, 0], ...Array.from({ length: 24 }, (_, i) => [Math.cos(i * Math.PI / 12) * radius * 0.96, 0, Math.sin(i * Math.PI / 12) * radius * 0.96])];
    return { group, outline, update: (get, time) => {
      group.visible = get("on", 1) > 0.5;
      if (!group.visible) return;
      const glow = Math.min(1, Math.max(0, get("glow", 0))), flow = Math.min(1, Math.max(0, get("flow", 0)));
      lavaM.emissiveIntensity = glow * (2.3 + 0.25 * Math.sin(time * 5.3)); lamp.intensity = glow * 26;
      for (const m of streams) { m.visible = flow > 0.01; m.geometry.setDrawRange(0, Math.floor(SEG * flow) * 36); }
      for (let i = 0; i < sp.count; i++) { const x = sp.getX(i), z = sp.getZ(i); sp.setY(i, 0.04 * Math.sin(x * 0.9 + time * 1.4) + 0.03 * Math.sin(z * 1.1 - time * 1.2 + x * 0.4)); }
      sp.needsUpdate = true; sg.computeVertexNormals();
    } };
  },

  // a sky backdrop that travels with the camera ("on" 0..1 fades it in over the setting's sky and the far ground): dark and faintly starred by default,
  // or any other two colours (low = at the horizon) with stars 0
  highsky(ctx, { top = "#040a1c", low = "#13244a", stars = 1 }) {
    const { THREE } = ctx;
    const U = { op: { value: 0 }, stars: { value: stars }, top: { value: new THREE.Color(top) }, low: { value: new THREE.Color(low) } };
    const mat = new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, transparent: true, depthWrite: false, fog: false,
      vertexShader: `varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform float op,stars;uniform vec3 top,low;varying vec3 d;
        void main(){vec3 v=normalize(d);vec3 c=mix(low,top,smoothstep(-.3,.6,v.y));
          vec3 g=floor(v*380.);float r=fract(sin(dot(g,vec3(12.9898,78.233,37.719)))*43758.5453);c+=vec3(step(.9988,r)*(.25+.5*fract(r*91.)))*stars;
          gl_FragColor=vec4(c,op);}` });
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(60, 48, 24), mat);
    mesh.frustumCulled = false; mesh.renderOrder = -10;
    mesh.onBeforeRender = (r, s, cam) => { mesh.position.copy(cam.position); mesh.updateMatrixWorld(); };
    const group = new THREE.Group(); group.add(mesh);
    return { group, backdrop: true, update: (get) => { const o = get("on", 0); U.op.value = o; mesh.visible = o > 0.003; mesh.castShadow = false; mesh.receiveShadow = false; } };
  },

  // a globe with simplified continents (equirectangular canvas made from rough coastline points), a map pin, a volcano with an eruption
  // column and an ash veil spreading over the surface from the volcano.
  // anim: on 0..1, lon/lat (degrees) = the place turned to face the camera (+z), erupt 0..1 (column height), spread 0..1 (umbrella), veil 0..1 (fraction of the globe covered)
  // pinScale / ventScale enlarge the pin and the volcano (dramatised, not to scale), column = column height before ventScale; white snow is painted on the land round the pin
  globe(ctx, { radius = 3, pin = [44, -70], vent = [-8.25, 118], lon = 0, lat = 0, pinScale = 1, ventScale = 1, column = 1.8 }) {
    const { THREE } = ctx, R = ctx.rng(57);
    const W = 2048, H = 1024, cv = document.createElement("canvas"); cv.width = W; cv.height = H; const g = cv.getContext("2d");
    const rc = document.createElement("canvas"); rc.width = W / 2; rc.height = H / 2; const gr = rc.getContext("2d");
    const X = (lo) => (lo + 180) / 360 * W, Y = (la) => (90 - la) / 180 * H;
    const LAND = [
      [[-168,66],[-162,70],[-156,71],[-140,70],[-128,70],[-115,68],[-95,72],[-82,68],[-78,62],[-65,60],[-60,55],[-56,52],[-60,47],[-66,45],[-70,42],[-74,40],[-76,38],[-76,35],[-81,31],[-80,25],[-82,27],[-84,30],[-90,30],[-97,27],[-97,22],[-92,18],[-88,16],[-83,10],[-79,8],[-80,7],[-86,12],[-92,14],[-96,16],[-105,20],[-106,23],[-110,23],[-112,29],[-117,32],[-121,35],[-124,40],[-124,46],[-125,49],[-131,54],[-136,58],[-145,60],[-152,59],[-158,57],[-165,55],[-160,59],[-165,62]],
      [[-55,60],[-43,60],[-35,66],[-22,70],[-20,78],[-30,83],[-55,82],[-70,78],[-60,75],[-55,70],[-52,65]],
      [[-80,9],[-75,11],[-62,11],[-52,5],[-50,0],[-44,-2],[-35,-6],[-39,-14],[-41,-22],[-48,-26],[-53,-34],[-58,-38],[-65,-42],[-68,-50],[-70,-55],[-74,-52],[-74,-42],[-71,-30],[-70,-18],[-76,-14],[-81,-6],[-80,0],[-78,7]],
      [[-10,36],[-9,43],[-2,44],[-5,48],[2,51],[8,54],[10,57],[12,55],[20,55],[22,60],[21,64],[25,66],[14,66],[10,62],[5,60],[8,58],[12,64],[18,70],[28,71],[40,67],[44,68],[60,69],[70,73],[80,73],[100,78],[112,74],[130,71],[150,71],[170,70],[180,68],[180,65],[176,62],[163,60],[160,54],[156,51],[155,57],[143,59],[138,54],[141,48],[135,43],[130,42],[129,35],[126,38],[122,40],[118,38],[121,32],[122,28],[117,23],[110,21],[107,17],[109,12],[105,9],[103,10],[100,13],[99,8],[104,1],[101,3],[98,8],[98,16],[94,17],[92,22],[87,21],[80,15],[78,8],[73,17],[72,21],[67,24],[57,25],[56,27],[50,30],[48,29],[50,26],[52,24],[56,24],[59,22],[52,16],[43,12],[39,21],[35,28],[33,31],[35,36],[27,37],[26,40],[23,40],[22,37],[19,40],[16,38],[18,40],[13,45],[12,44],[16,41],[12,38],[8,44],[3,43],[-1,37],[-6,36]],
      [[-17,21],[-16,28],[-10,30],[-6,36],[10,37],[11,33],[20,31],[25,32],[32,31],[35,28],[43,12],[51,12],[51,10],[40,-3],[40,-11],[35,-20],[35,-25],[32,-29],[27,-34],[20,-35],[18,-32],[12,-17],[12,-6],[9,-1],[9,4],[3,6],[-5,5],[-8,4],[-13,8],[-17,14]],
      [[44,-25],[47,-25],[50,-15],[49,-12],[44,-16]],
      [[114,-22],[114,-34],[118,-35],[124,-33],[131,-31],[138,-35],[141,-38],[147,-38],[150,-37],[153,-31],[153,-25],[146,-19],[145,-15],[142,-11],[140,-17],[136,-12],[132,-11],[127,-14],[122,-17]],
      [[172,-34],[178,-38],[174,-41],[167,-46],[171,-44]],
      [[95,5],[98,4],[104,-2],[106,-6],[102,-4],[96,2]],
      [[105,-6],[110,-6.6],[114,-7],[114,-8.6],[109,-8],[105,-7]],
      [[115,-8.1],[119.2,-8.1],[119.2,-8.9],[115,-8.9]],
      [[119.6,-8.3],[123,-8.2],[123,-8.9],[119.6,-8.9]],
      [[109,2],[111,1.5],[116,7],[119,5],[118,1],[116,-4],[111,-3],[110,-1]],
      [[119,-5],[120,0],[124,1],[121,-1],[123,-5],[121,-4]],
      [[131,-1],[138,-1.5],[146,-5],[150,-10],[143,-9],[138,-8],[132,-4]],
      [[120,18],[122,18],[124,12],[126,7],[122,7],[120,14]],
      [[130,31],[135,34],[140,36],[142,40],[141,45],[144,44],[140,42],[137,37],[131,34]],
      [[80,9],[82,7],[80,6]],
      [[-5,50],[1,51],[0,53],[-2,56],[-3,58.5],[-6,58],[-5,55],[-3,54],[-5,52]],
      [[-10,52],[-6,52],[-6,55],[-10,54]],
      [[-24,64],[-14,64],[-14,66],[-22,66]],
      [[-180,-70],[-120,-73],[-60,-64],[-30,-76],[20,-70],[80,-67],[140,-66],[180,-70],[180,-90],[-180,-90]],
    ];
    const WATER = [[[-95,60],[-88,56],[-80,52],[-79,58],[-85,64],[-92,64]], [[28,42],[33,41],[41,41],[39,45],[33,46],[30,46]], [[47,45],[52,47],[54,42],[53,37],[50,37],[49,41]]];
    const path = (c, poly, sx = 1) => { c.beginPath(); poly.forEach(([lo, la], i) => (i ? c.lineTo(X(lo) * sx, Y(la) * sx) : c.moveTo(X(lo) * sx, Y(la) * sx))); c.closePath(); };
    // ocean: deep blue, lighter towards the tropics, with a shallow shelf around every coast
    const og = g.createLinearGradient(0, 0, 0, H); og.addColorStop(0, "#0d2346"); og.addColorStop(0.5, "#14467a"); og.addColorStop(1, "#0d2346");
    g.fillStyle = og; g.fillRect(0, 0, W, H);
    for (let i = 0; i < 1600; i++) { g.fillStyle = `rgba(${R() < 0.5 ? "0,10,30" : "40,90,140"},0.06)`; g.beginPath(); g.arc(R() * W, R() * H, 8 + R() * 40, 0, 6.3); g.fill(); }
    g.strokeStyle = "rgba(70,140,170,.55)"; g.lineWidth = 9; g.lineJoin = "round"; for (const p of LAND) { path(g, p); g.stroke(); }
    gr.fillStyle = "#555"; gr.fillRect(0, 0, W / 2, H / 2); gr.fillStyle = "#f0f0f0";
    for (const p of LAND) { path(g, p); g.fillStyle = "#4d6d33"; g.fill(); path(gr, p, 0.5); gr.fill(); }
    // land detail inside the coastlines: patches of forest, grass and dry ground, deserts in the dry belts, tundra and ice in the far north and south
    g.save(); g.beginPath(); for (const p of LAND) { p.forEach(([lo, la], i) => (i ? g.lineTo(X(lo), Y(la)) : g.moveTo(X(lo), Y(la)))); g.closePath(); } g.clip();
    for (let i = 0; i < 5000; i++) { const x = R() * W, y = R() * H, t = R(); g.fillStyle = t < 0.4 ? "rgba(38,72,30,.35)" : t < 0.75 ? "rgba(110,128,60,.3)" : "rgba(120,96,62,.3)"; g.beginPath(); g.arc(x, y, 4 + R() * 22, 0, 6.3); g.fill(); }
    for (const [la0, la1] of [[14, 34], [-32, -18]]) for (let i = 0; i < 2600; i++) { const y = Y(la0 + R() * (la1 - la0)); g.fillStyle = `rgba(${196 + R() * 30 | 0},${160 + R() * 30 | 0},${106 + R() * 20 | 0},.22)`; g.beginPath(); g.arc(R() * W, y, 6 + R() * 26, 0, 6.3); g.fill(); }
    const tun = g.createLinearGradient(0, Y(80), 0, Y(55)); tun.addColorStop(0, "rgba(160,150,130,.8)"); tun.addColorStop(1, "rgba(160,150,130,0)"); g.fillStyle = tun; g.fillRect(0, Y(80), W, Y(55) - Y(80));
    g.fillStyle = "rgba(240,246,250,.95)"; g.fillRect(0, 0, W, Y(78)); g.fillRect(0, Y(-66), W, H - Y(-66));
    g.restore();
    g.fillStyle = "rgba(240,246,250,.9)"; path(g, LAND[1]); g.fill();
    for (const p of WATER) { path(g, p); g.fillStyle = "#16457a"; g.fill(); path(gr, p, 0.5); gr.fillStyle = "#555"; gr.fill(); }
    g.save(); path(g, LAND[0]); g.clip();                // snow on the land round the pin, thinning outwards
    for (let i = 0; i < 420; i++) { const a = R() * 6.283, d = R(); g.fillStyle = "rgba(244,248,252,.4)"; g.beginPath(); g.arc(X(pin[1] - 2 + Math.cos(a) * d * 9), Y(pin[0] + 1 + Math.sin(a) * d * 5), 3 + R() * 7, 0, 6.3); g.fill(); }
    g.restore();
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const rough = new THREE.CanvasTexture(rc);

    const group = new THREE.Group(), tilt = new THREE.Group(), spin = new THREE.Group(); group.add(tilt); tilt.add(spin);
    const earthM = new THREE.MeshStandardMaterial({ map, roughness: 1, roughnessMap: rough, metalness: 0, fog: false });
    spin.add(new THREE.Mesh(new THREE.SphereGeometry(radius, 128, 64), earthM));
    // a thin blue rim of air, brightest at the edge
    const airU = { op: { value: 1 } };
    const air = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.025, 96, 48), new THREE.ShaderMaterial({ uniforms: airU, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
      vertexShader: `varying vec3 n,v;void main(){n=normalize(normalMatrix*normal);vec4 mv=modelViewMatrix*vec4(position,1.);v=normalize(-mv.xyz);gl_Position=projectionMatrix*mv;}`,
      fragmentShader: `uniform float op;varying vec3 n,v;void main(){float f=pow(1.-max(dot(n,v),0.),3.);gl_FragColor=vec4(vec3(.35,.6,1.)*f*.9,f*op);}` }));
    group.add(air);
    // a direction on the globe, in the spin group's frame, matching the texture
    const dir = (la, lo) => { const ph = (lo + 180) * deg; return new THREE.Vector3(-Math.cos(ph) * Math.cos(la * deg), Math.sin(la * deg), Math.sin(ph) * Math.cos(la * deg)); };
    const up = new THREE.Vector3(0, 1, 0);
    const site = (la, lo) => { const s = new THREE.Group(), n = dir(la, lo); s.position.copy(n).multiplyScalar(radius); s.quaternion.setFromUnitVectors(up, n); spin.add(s); return s; };
    // map pin
    const pinS = site(pin[0], pin[1]); pinS.scale.setScalar(pinScale);
    const stick = new THREE.Mesh(new THREE.CylinderGeometry(0.012, 0.012, 0.36, 8), new THREE.MeshStandardMaterial({ color: "#e8e8e8", roughness: 0.4, metalness: 0.4 })); stick.position.y = 0.18; pinS.add(stick);
    const head = new THREE.Mesh(new THREE.SphereGeometry(0.07, 20, 14), new THREE.MeshStandardMaterial({ color: "#d8382c", roughness: 0.35 })); head.position.y = 0.38; pinS.add(head);
    // the volcano: a rough cone with a crater that glows while it erupts (dramatised size, not to scale)
    const ventS = site(vent[0], vent[1]); ventS.scale.setScalar(ventScale);
    const coneG = new THREE.ConeGeometry(0.24, 0.2, 40, 6, true), cp = coneG.attributes.position;
    for (let i = 0; i < cp.count; i++) { const x = cp.getX(i), y = cp.getY(i), z = cp.getZ(i), n = 0.85 + 0.3 * ctx.fbm2(x * 20 + 3, z * 20 + y * 10); cp.setXYZ(i, x * n, y, z * n); }
    coneG.computeVertexNormals(); coneG.translate(0, 0.08, 0);
    ventS.add(new THREE.Mesh(coneG, new THREE.MeshStandardMaterial({ color: "#5b4a3c", roughness: 1, side: THREE.DoubleSide, fog: false })));
    const craterM = new THREE.MeshStandardMaterial({ color: "#2a1a10", emissive: "#ff6a1a", emissiveIntensity: 0, fog: false });
    const crater = new THREE.Mesh(new THREE.CircleGeometry(0.06, 20), craterM); crater.rotation.x = -Math.PI / 2; crater.position.y = 0.17; ventS.add(crater);
    // the eruption column: soft puffs climbing from the vent, orange near the vent and grey ash above, flattening into an umbrella
    const N = 520, PH = [], RA = [], AN = [], SZ = [];
    for (let i = 0; i < N; i++) { PH.push(R()); RA.push(Math.sqrt(R())); AN.push(R() * 6.283); SZ.push(R()); }
    const pg = new THREE.BufferGeometry(), pa = new Float32Array(N * 3), ca = new Float32Array(N * 3);
    pg.setAttribute("position", new THREE.BufferAttribute(pa, 3)); pg.setAttribute("color", new THREE.BufferAttribute(ca, 3));
    const puffs = new THREE.Points(pg, new THREE.PointsMaterial({ size: 0.24 * ventScale, map: ctx.sprite(), vertexColors: true, transparent: true, opacity: 0.85, depthWrite: false, fog: false, sizeAttenuation: true }));
    puffs.frustumCulled = false; ventS.add(puffs);
    const hot = new THREE.Color("#ff8a2a"), ashC = new THREE.Color("#a59a8c"), dark = new THREE.Color("#5f574f"), tmp = new THREE.Color();
    // the veil: a thin shell of haze that spreads outward from the vent
    const vn = dir(vent[0], vent[1]);
    const VU = { cover: { value: 0 }, vent: { value: vn }, t: { value: 0 } };
    const veil = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.012, 128, 64), new THREE.ShaderMaterial({ uniforms: VU, transparent: true, depthWrite: false, fog: false,
      vertexShader: `varying vec3 p;varying vec3 n;void main(){p=normalize(position);n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: ctx.NOISE + `uniform float cover,t;uniform vec3 vent;varying vec3 p;varying vec3 n;
        void main(){float d=acos(clamp(dot(p,normalize(vent)),-1.,1.))/3.14159;
          float q=fbm(vec2(atan(p.z,p.x)*3.+t*.05,p.y*5.)),edge=cover*1.05+(q-.5)*.12;
          float a=smoothstep(edge,edge-.08,d)*(.45+.4*q)*step(.001,cover);
          float l=.55+.45*max(dot(n,normalize(vec3(-.5,.4,.8))),0.);
          gl_FragColor=vec4(vec3(.74,.69,.62)*l,a*.8);}` }));
    spin.add(veil);
    // a key light for the globe (only while it is shown)
    const key = new THREE.DirectionalLight("#fff4e6", 0), fill = new THREE.DirectionalLight("#9fc0ff", 0);
    key.position.set(-7, 5, 9); fill.position.set(8, -2, -4); group.add(key, key.target, fill, fill.target);
    const outline = [[0, -radius, 0], [radius, 0, 0], [-radius, 0, 0], [0, 0, radius], [0, radius, 0],
      ...Array.from({ length: 12 }, (_, i) => [Math.cos(i * Math.PI / 6) * radius * 0.7, -radius * 0.7, Math.sin(i * Math.PI / 6) * radius * 0.7])];
    return { group, outline, update: (get, time) => {
      const on = Math.min(1, Math.max(0, get("on", 1)));
      group.visible = on > 0.003; group.scale.setScalar(0.9 + 0.1 * on);
      group.traverse((m) => { if (m.isMesh || m.isPoints) m.castShadow = false; });
      key.intensity = 2.4 * on; fill.intensity = 0.5 * on; airU.op.value = on;
      tilt.rotation.x = get("lat", lat) * deg; spin.rotation.y = -(get("lon", lon) + 90) * deg;
      const e = Math.min(1, Math.max(0, get("erupt", 0))), sp = Math.min(1, Math.max(0, get("spread", 0)));
      craterM.emissiveIntensity = 2.2 * Math.min(1, e * 3);
      const Hc = column * e;
      for (let i = 0; i < N; i++) {
        const ph = (PH[i] + time * 0.22) % 1, h = ph * Hc, cap = Math.max(0, (ph - 0.72) / 0.28);
        const r = 0.05 + 0.16 * ph * RA[i] + (0.3 + 0.7 * sp) * cap * cap * RA[i], a = AN[i] + time * 0.15;
        pa[i * 3] = Math.cos(a) * r; pa[i * 3 + 1] = 0.17 + h + cap * sp * 0.08; pa[i * 3 + 2] = Math.sin(a) * r;
        tmp.copy(ashC).lerp(dark, SZ[i] * 0.6).lerp(hot, Math.max(0, 1 - ph * 3.2));
        ca[i * 3] = tmp.r; ca[i * 3 + 1] = tmp.g; ca[i * 3 + 2] = tmp.b;
      }
      pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
      puffs.visible = e > 0.01; puffs.material.opacity = 0.85 * Math.min(1, e * 2);
      VU.cover.value = Math.min(1, Math.max(0, get("veil", 0))); VU.t.value = time;
    } };
  },
};

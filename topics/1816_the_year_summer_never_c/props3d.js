// Props for this topic, made in code only. Farm: farmhouse, corn, tree, barn, fence, cart. Town and woods: church, rowhouses, cabin, pines, peaks.
// Eruption and air: volcano, cloudbank, rainfall, hazelayer, aerosol. Measuring: thermometer, sunplots, statemap. Also flurry (snow), highsky, globe.
// Every frame is a pure function of time: no clock, no unseeded randomness, nothing loaded from files.

const deg = Math.PI / 180;
const clamp = (x) => Math.min(1, Math.max(0, x));
const SNOW = "#eef3f8";

// the director switches shadows on for every mesh; see-through things must not cast one
function noCast(group) { group.traverse((m) => { m.castShadow = false; }); }

// merge several geometries (each already placed) into one non-indexed geometry with positions and normals
function merge(THREE, list) {
  const pos = [], nor = [];
  for (const g0 of list) {
    const g = g0.index ? g0.toNonIndexed() : g0; g.computeVertexNormals();
    for (const v of g.attributes.position.array) pos.push(v);
    for (const v of g.attributes.normal.array) nor.push(v);
  }
  const g = new THREE.BufferGeometry();
  g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute("normal", new THREE.Float32BufferAttribute(nor, 3));
  return g;
}

// a canvas texture of horizontal boards (clapboard, barn siding) or brick courses
function boards(THREE, rng, base, line, rows) {
  const c = document.createElement("canvas"); c.width = 256; c.height = 256; const g = c.getContext("2d");
  g.fillStyle = base; g.fillRect(0, 0, 256, 256);
  for (let i = 0; i < 900; i++) { const v = rng(); g.fillStyle = `rgba(${v < 0.5 ? "0,0,0" : "255,255,255"},${0.03 + rng() * 0.04})`; g.fillRect(rng() * 256, rng() * 256, 6 + rng() * 40, 1 + rng() * 2); }
  g.fillStyle = line; for (let r = 0; r < rows; r++) g.fillRect(0, Math.round(r * 256 / rows), 256, 3);
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.colorSpace = THREE.SRGBColorSpace; return t;
}

// a triangular prism: width w (x), height h (y), depth d (z, centred); its base is y = 0
function prism(THREE, w, h, d) {
  const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(0, h); s.lineTo(-w / 2, 0);
  const g = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }); g.translate(0, 0, -d / 2); return g;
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
    const base = new THREE.Color(roof), snowC = new THREE.Color(SNOW);
    return { group, update: (get) => {
      group.visible = get("on", 1) > 0.01;
      roofM.color.copy(base).lerp(snowC, clamp(get("snow", 0)) * 0.92);
    } };
  },

  // a field of corn in rows, swaying; "frost" 0..1 turns the leaves grey-white, "wilt" 0..1 makes the stalks brown, bent and collapsed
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
    mesh.frustumCulled = false;
    const green = [new THREE.Color("#4e7f2c"), new THREE.Color("#6a9a35"), new THREE.Color("#3e6a24")], frostC = new THREE.Color("#dfe6ea"), deadC = new THREE.Color("#7d6440");
    let lastLook = "";
    const group = new THREE.Group(); group.add(mesh);
    return { group, backdrop: true, update: (get, time) => {
      group.visible = get("on", 1) > 0.01;
      const f = clamp(get("frost", 0)), w = clamp(get("wilt", 0));
      spots.forEach(([x, z, s, ph, v], i) => {
        const bend = w * (0.45 + 0.75 * v);           // every stalk leans its own way and sinks
        d.position.set(x, ctx.groundY(x, z), z); d.scale.set(s, s * (1 - 0.45 * w * (0.5 + v * 0.5)), s);
        d.rotation.set(Math.sin(time * 1.3 + ph) * 0.035 * (1 - w) + Math.sin(ph) * bend, ph, Math.cos(time * 1.1 + ph * 1.3) * 0.035 * (1 - w) + Math.cos(ph) * bend);
        d.updateMatrix(); mesh.setMatrixAt(i, d.matrix);
      });
      mesh.instanceMatrix.needsUpdate = true;
      const look = `${f.toFixed(2)}|${w.toFixed(2)}`;
      if (look !== lastLook) {
        lastLook = look;
        spots.forEach((sp, i) => { c.copy(green[i % 3]).multiplyScalar(0.85 + sp[4] * 0.3).lerp(deadC, w * 0.9).lerp(frostC, f * (0.7 + sp[4] * 0.25) * (1 - w * 0.55)); mesh.setColorAt(i, c); });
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
      leafM.color.copy(g0).lerp(fr, clamp(get("frost", 0)) * 0.8);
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
    const base = new THREE.Color("#3a3d42"), snowC = new THREE.Color(SNOW);
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; roofM.color.copy(base).lerp(snowC, clamp(get("snow", 0)) * 0.9); } };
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

  // a two-wheeled wooden harvest cart, long side along x, with only a few withered ears lying in its bed
  cart(ctx, { ears = 6 }) {
    const { THREE } = ctx, R = ctx.rng(19), group = new THREE.Group();
    const tex = boards(THREE, R, "#8a6a45", "rgba(40,25,12,.45)", 6);
    const wood = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95 }), dark = new THREE.MeshStandardMaterial({ color: "#5a4028", roughness: 1 });
    const iron = new THREE.MeshStandardMaterial({ color: "#3a3a3c", roughness: 0.6, metalness: 0.6 }), husk = new THREE.MeshStandardMaterial({ color: "#a08a55", roughness: 0.95 });
    const add = (geo, m, x, y, z, parent = group) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); parent.add(o); return o; };
    add(new THREE.BoxGeometry(2.5, 0.08, 1.3), wood, 0, 0.78, 0);
    for (const z of [-0.65, 0.65]) for (const y of [0.92, 1.13]) add(new THREE.BoxGeometry(2.5, 0.15, 0.05), wood, 0, y, z);
    for (const x of [-1.25, 1.25]) for (const y of [0.92, 1.13]) add(new THREE.BoxGeometry(0.05, 0.15, 1.3), wood, x, y, 0);
    for (const x of [-1.2, 0, 1.2]) for (const z of [-0.69, 0.69]) add(new THREE.BoxGeometry(0.08, 0.52, 0.05), dark, x, 1.0, z);
    for (const z of [-0.45, 0.45]) { const p = add(new THREE.CylinderGeometry(0.035, 0.045, 1.9, 8), dark, 2.05, 0.62, z); p.rotation.z = Math.PI / 2 - 0.2; }
    const axle = add(new THREE.CylinderGeometry(0.05, 0.05, 1.8, 10), iron, -0.1, 0.56, 0); axle.rotation.x = Math.PI / 2;
    for (const z of [-0.86, 0.86]) {
      const w = new THREE.Group(); w.position.set(-0.1, 0.56, z); group.add(w);
      add(new THREE.TorusGeometry(0.5, 0.05, 10, 40), dark, 0, 0, 0, w); add(new THREE.TorusGeometry(0.55, 0.018, 8, 40), iron, 0, 0, 0, w);
      const hub = add(new THREE.CylinderGeometry(0.1, 0.1, 0.16, 14), dark, 0, 0, 0, w); hub.rotation.x = Math.PI / 2;
      for (let i = 0; i < 5; i++) { const s = add(new THREE.BoxGeometry(0.045, 0.98, 0.045), dark, 0, 0, 0, w); s.rotation.z = i * Math.PI / 5; }
    }
    for (let i = 0; i < ears; i++) { const e = add(new THREE.ConeGeometry(0.06, 0.36, 8), husk, -0.75 + R() * 1.4, 0.88, -0.35 + R() * 0.7); e.rotation.set(Math.PI / 2, 0, R() * 6.28); }
    return { group, outline: [[-1.3, 0, 0.9], [1.3, 0.4, 0.9], [-1.3, 0, -0.9]], update: (get) => { group.visible = get("on", 1) > 0.01; } };
  },

  // a white New England meeting house: long hall, square tower and spire, front facing +z; "snow" 0..1 on the roofs. About 10 units tall.
  church(ctx, { color = "#efebe1" }) {
    const { THREE } = ctx, R = ctx.rng(51), group = new THREE.Group();
    const tex = boards(THREE, R, color, "rgba(90,85,75,.25)", 16); tex.repeat.set(2, 2);
    const wallM = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.85 }), trimM = new THREE.MeshStandardMaterial({ color: "#fbfaf6", roughness: 0.6 });
    const roofM = new THREE.MeshStandardMaterial({ color: "#41464d", roughness: 0.75 }), glassM = new THREE.MeshStandardMaterial({ color: "#1f2b3a", roughness: 0.15, metalness: 0.3 });
    const add = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); group.add(o); return o; };
    add(new THREE.BoxGeometry(4, 3.4, 6), wallM, 0, 1.7, -1.5);
    add(prism(THREE, 4.6, 1.75, 6.4), roofM, 0, 3.35, -1.5); add(prism(THREE, 3.9, 1.48, 6.46), wallM, 0, 3.36, -1.5);
    add(new THREE.BoxGeometry(1.7, 5.6, 1.7), wallM, 0, 2.8, 1.9);
    add(new THREE.BoxGeometry(1.9, 0.16, 1.9), trimM, 0, 5.65, 1.9);
    add(new THREE.BoxGeometry(1.25, 1.2, 1.25), trimM, 0, 6.3, 1.9);
    for (const [x, z, ry] of [[0, 0.64, 0], [0.64, 0, Math.PI / 2], [-0.64, 0, Math.PI / 2]]) { const o = add(new THREE.BoxGeometry(0.55, 0.8, 0.04), glassM, x, 6.3, 1.9 + z); o.rotation.y = ry; }
    add(new THREE.BoxGeometry(1.45, 0.12, 1.45), trimM, 0, 6.95, 1.9);
    const spire = add(new THREE.ConeGeometry(0.92, 3.0, 4), roofM, 0, 8.5, 1.9); spire.rotation.y = Math.PI / 4;
    for (const s of [-1, 1]) for (const z of [0.4, -1.3, -3.0]) add(new THREE.BoxGeometry(0.06, 1.7, 0.7), glassM, s * 2.01, 1.95, z);
    add(new THREE.BoxGeometry(0.9, 1.8, 0.08), new THREE.MeshStandardMaterial({ color: "#4a2f22", roughness: 0.7 }), 0, 0.9, 2.77);
    add(new THREE.BoxGeometry(0.6, 1.1, 0.06), glassM, 0, 3.4, 2.77);
    const base = new THREE.Color("#41464d"), snowC = new THREE.Color(SNOW);
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; roofM.color.copy(base).lerp(snowC, clamp(get("snow", 0)) * 0.9); } };
  },

  // a street of brick town houses side by side along x, fronts facing +z; "snow" 0..1 on the roofs
  rowhouses(ctx, { count = 3, width = 2.5 }) {
    const { THREE } = ctx, R = ctx.rng(61), group = new THREE.Group();
    const roofM = new THREE.MeshStandardMaterial({ color: "#3d3a3a", roughness: 0.8 }), trimM = new THREE.MeshStandardMaterial({ color: "#efe9dc", roughness: 0.7 });
    const glassM = new THREE.MeshStandardMaterial({ color: "#22303f", roughness: 0.15, metalness: 0.3, emissive: "#ffb766", emissiveIntensity: 0.18 });
    const add = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); group.add(o); return o; };
    for (let i = 0; i < count; i++) {
      const tex = boards(THREE, R, ["#8a4a38", "#9a6248", "#77402f"][i % 3], "rgba(225,205,185,.22)", 26); tex.repeat.set(1, 2);
      const m = new THREE.MeshStandardMaterial({ map: tex, roughness: 0.95 }), h = 3.6 + (i % 2) * 0.7, x = (i - (count - 1) / 2) * width;
      add(new THREE.BoxGeometry(width - 0.06, h, 4), m, x, h / 2, 0);
      add(prism(THREE, width + 0.1, 1.5, 4.3), roofM, x, h, 0); add(prism(THREE, width - 0.3, 1.3, 4.36), m, x, h, 0);
      add(new THREE.BoxGeometry(0.4, 1.2, 0.4), m, x + width * 0.28, h + 1.2, -0.6);
      for (const y of [1.25, 2.75]) for (const dx of [-0.6, 0.6]) {
        if (y < 2 && dx > 0) continue;
        add(new THREE.BoxGeometry(0.62, 0.96, 0.06), trimM, x + dx, y, 2.02); add(new THREE.BoxGeometry(0.48, 0.82, 0.08), glassM, x + dx, y, 2.03); add(new THREE.BoxGeometry(0.48, 0.04, 0.1), trimM, x + dx, y, 2.04);
      }
      add(new THREE.BoxGeometry(0.72, 1.6, 0.08), new THREE.MeshStandardMaterial({ color: ["#2f4a5a", "#5a2f28", "#33513a"][i % 3], roughness: 0.6 }), x + 0.6, 0.8, 2.02);
    }
    const base = new THREE.Color("#3d3a3a"), snowC = new THREE.Color(SNOW);
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; roofM.color.copy(base).lerp(snowC, clamp(get("snow", 0)) * 0.9); } };
  },

  // a small log cabin facing +z with a stone chimney; "snow" 0..1 on the roof
  cabin(ctx, { width = 3.6, depth = 2.8 }) {
    const { THREE } = ctx, R = ctx.rng(71), group = new THREE.Group();
    const roofM = new THREE.MeshStandardMaterial({ color: "#4a3b2e", roughness: 0.95 }), endM = new THREE.MeshStandardMaterial({ color: "#6b4d33", roughness: 1 });
    const add = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); group.add(o); return o; };
    const N = 9, r = 0.13;
    for (let i = 0; i < N; i++) {
      const m = new THREE.MeshStandardMaterial({ color: new THREE.Color("#7a5638").multiplyScalar(0.8 + R() * 0.4), roughness: 1 }), y = r + i * r * 1.85;
      for (const z of [-depth / 2, depth / 2]) { const l = add(new THREE.CylinderGeometry(r, r, width + 0.5, 10), m, 0, y, z); l.rotation.z = Math.PI / 2; }
      for (const x of [-width / 2, width / 2]) { const l = add(new THREE.CylinderGeometry(r, r, depth + 0.5, 10), m, x, y + r * 0.9, 0); l.rotation.x = Math.PI / 2; }
    }
    const top = N * r * 1.85 + 0.1;
    const roof = add(prism(THREE, depth + 0.9, 1.35, width + 0.7), roofM, 0, top, 0); roof.rotation.y = Math.PI / 2;
    const gab = add(prism(THREE, depth, 1.08, width + 0.76), endM, 0, top, 0); gab.rotation.y = Math.PI / 2;
    add(new THREE.BoxGeometry(0.8, 1.55, 0.12), new THREE.MeshStandardMaterial({ color: "#3b2a1d", roughness: 0.9 }), 0.6, 0.8, depth / 2 + 0.13);
    add(new THREE.BoxGeometry(0.66, 0.6, 0.1), endM, -0.75, 1.2, depth / 2 + 0.13);
    add(new THREE.BoxGeometry(0.52, 0.46, 0.13), new THREE.MeshStandardMaterial({ color: "#2a2620", emissive: "#ffb04a", emissiveIntensity: 0.9, roughness: 0.4 }), -0.75, 1.2, depth / 2 + 0.13);
    add(new THREE.BoxGeometry(0.6, top + 1.9, 0.6), new THREE.MeshStandardMaterial({ color: "#7c7770", roughness: 1 }), -width / 2 - 0.35, (top + 1.9) / 2, 0);
    const base = new THREE.Color("#4a3b2e"), snowC = new THREE.Color(SNOW), hx = width / 2 + 0.65, hz = depth / 2 + 0.3;
    return { group, outline: [[-hx, 0, hz], [hx, 0, hz], [-hx, 0, -hz], [hx, 0, -hz]], update: (get) => { group.visible = get("on", 1) > 0.01; roofM.color.copy(base).lerp(snowC, clamp(get("snow", 0)) * 0.95); } };
  },

  // conifers in a half ring behind and beside the middle, which stays clear; "snow" 0..1 whitens the branches
  pines(ctx, { count = 46, inner = 4.5, outer = 19, size = 1, seed = 27 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group(), tiers = [];
    for (let i = 0; i < 6; i++) { const c = new THREE.ConeGeometry(1.35 - i * 0.2, 1.5, 11, 1); c.translate(0, 1.5 + i * 0.78, 0); const p = c.attributes.position; for (let j = 0; j < p.count; j++) { const n = 0.82 + 0.36 * ctx.fbm2(p.getX(j) * 3 + i * 5, p.getZ(j) * 3); p.setX(j, p.getX(j) * n); p.setZ(j, p.getZ(j) * n); } tiers.push(c); }
    const leafM = new THREE.MeshStandardMaterial({ roughness: 0.95 }), barkM = new THREE.MeshStandardMaterial({ color: "#4b3a2b", roughness: 1 });
    const trunk = new THREE.CylinderGeometry(0.1, 0.18, 1.6, 8); trunk.translate(0, 0.8, 0);
    const leaves = new THREE.InstancedMesh(merge(THREE, tiers), leafM, count), trunks = new THREE.InstancedMesh(trunk, barkM, count), d = new THREE.Object3D(), shade = [];
    leaves.frustumCulled = trunks.frustumCulled = false; group.add(leaves, trunks);
    for (let i = 0; i < count; i++) {
      const a = Math.PI * (0.96 + 1.08 * (i + R() * 0.8) / count), r = inner + (outer - inner) * Math.sqrt(R()), x = Math.cos(a) * r, z = Math.sin(a) * r;
      d.position.set(x, ctx.groundY(x, z), z); d.rotation.set(0, R() * 6.28, 0); d.scale.setScalar(size * (0.7 + R() * 0.6)); d.updateMatrix();
      leaves.setMatrixAt(i, d.matrix); trunks.setMatrixAt(i, d.matrix); shade.push(R());
    }
    const a = new THREE.Color("#23452c"), b = new THREE.Color("#3a5f38"), snowC = new THREE.Color(SNOW), c = new THREE.Color(); let last = -1;
    return { group, backdrop: true, update: (get) => {
      group.visible = get("on", 1) > 0.01; const s = clamp(get("snow", 0));
      if (Math.abs(s - last) > 0.004) { last = s; shade.forEach((v, i) => { c.copy(a).lerp(b, v).lerp(snowC, s * (0.5 + 0.25 * v)); leaves.setColorAt(i, c); }); leaves.instanceColor.needsUpdate = true; }
    } };
  },

  // a ridge of high rocky mountains with snow on their upper parts
  peaks(ctx, { height = 14, count = 5, spread = 30, seed = 33 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group();
    const rock = new THREE.Color("#59606b"), low = new THREE.Color("#46563f"), snowC = new THREE.Color(SNOW), c = new THREE.Color();
    const mat = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, flatShading: true });
    for (let i = 0; i < count; i++) {
      const h = height * (i === Math.floor(count / 2) ? 1 : 0.55 + R() * 0.3), g = new THREE.ConeGeometry(h * 0.75, h, 36, 18), p = g.attributes.position, col = [];
      for (let j = 0; j < p.count; j++) {
        const x = p.getX(j), y = p.getY(j), z = p.getZ(j), u = y / h + 0.5, n = ctx.fbm2(x * 0.45 + i * 9 + 40, z * 0.45 + y * 0.3 + 40) - 0.48, k = 1 + n * 1.1 * (1 - u * 0.5);
        p.setXYZ(j, x * k, y + n * h * 0.22 * (1 - u), z * k);
        c.copy(low).lerp(rock, clamp((u - 0.12) / 0.2)).lerp(snowC, clamp((u + n * 0.7 - 0.46) / 0.1)); col.push(c.r, c.g, c.b);
      }
      g.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); g.computeVertexNormals();
      const m = new THREE.Mesh(g, mat); m.position.set((i - (count - 1) / 2) * spread / count, h / 2 - 0.6, (R() - 0.5) * 5); m.rotation.y = R() * 6.28; group.add(m);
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
      const on = clamp(get("on", 1)); group.visible = on > 0.01; mat.opacity = on * 0.95;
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
  // All relief follows radius and height, so it can be built small. scenery true = part of the landscape (may pass behind the captions).
  volcano(ctx, { radius = 4.6, height = 4.2, crater = 0.55, water = "#123a52", scenery = false }) {
    const { THREE } = ctx, group = new THREE.Group(), q = height / 4.2, s0 = radius / 4.6;
    const cone = (u) => height * Math.pow(Math.max(0, 1 - u), 1.6), rim = cone(crater / radius);
    const fbmC = (x, y) => ctx.fbm2(x, y) - 0.48;
    const hAt = (r, a) => {
      if (r < crater) return rim - 0.5 * q * (1 - (r / crater) * (r / crater));
      const u = Math.min(1, r / radius), x = Math.cos(a), z = Math.sin(a), rr = r / s0, body = Math.sin(Math.PI * Math.min(1, (r - crater) / (radius - crater)));
      const gully = fbmC(x * 4 + u * 1.5 + 9, z * 4 + u * 1.5 + 9), fine = fbmC(x * rr * 2.4 + 30, z * rr * 2.4 + 30);
      return cone(u) + q * (-0.08 + body * (gully * 1.25 + fine * 0.35));
    };
    const NR = 90, NA = 220, pos = [], col = [], idx = [], c = new THREE.Color();
    const sand = new THREE.Color("#a08c64"), forest = new THREE.Color("#35512a"), earth = new THREE.Color("#6b5138"), rock = new THREE.Color("#3a322d");
    const step = (a, b, v) => { const t = clamp((v - a) / (b - a)); return t * t * (3 - 2 * t); };
    for (let i = 0; i <= NR; i++) for (let j = 0; j < NA; j++) {
      const r = 0.02 * s0 + (radius * 1.04 - 0.02 * s0) * i / NR, a = j / NA * Math.PI * 2, x = Math.cos(a) * r, z = Math.sin(a) * r;
      const y = r > radius ? -0.2 * q : hAt(r, a), n = fbmC(x / s0 * 1.8 + 60, z / s0 * 1.8 + 60), h = y / q;
      pos.push(x, y, z);
      c.copy(sand).lerp(forest, step(0.03, 0.14, h)).lerp(earth, step(0.9, 1.6, h + n * 1.6)).lerp(rock, step(1.8, 2.7, h + n * 1.4)).multiplyScalar(1 + n * 0.8);
      col.push(c.r, c.g, c.b);
    }
    for (let i = 0; i < NR; i++) for (let j = 0; j < NA; j++) {
      const k = (j + 1) % NA, p = i * NA + j, p2 = i * NA + k, s = (i + 1) * NA + j, t = (i + 1) * NA + k;
      idx.push(p, p2, s, s, p2, t);
    }
    const mg = new THREE.BufferGeometry(); mg.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3)); mg.setAttribute("color", new THREE.Float32BufferAttribute(col, 3)); mg.setIndex(idx); mg.computeVertexNormals();
    group.add(new THREE.Mesh(mg, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: 0.95, metalness: 0, fog: false })));
    // the glowing crater and lava streams that follow the slope
    const lavaM = new THREE.MeshStandardMaterial({ color: "#2a0f08", emissive: "#ff5a14", emissiveIntensity: 0, roughness: 0.9, fog: false });
    const pool = new THREE.Mesh(new THREE.CircleGeometry(crater * 0.8, 32), lavaM); pool.rotation.x = -Math.PI / 2; pool.position.y = rim - 0.12 * q; group.add(pool);
    const SEG = 70, streams = [[1.05, 0.5], [1.5, 0.62], [1.95, 0.42], [2.5, 0.52]].map(([a0, reach], s) => {
      const pts = [];
      for (let i = 0; i <= 24; i++) { const u = i / 24, r = crater * 0.92 + (radius * reach - crater) * u, a = a0 + Math.sin(u * 7 + s * 2) * 0.07 * (1 - u * 0.4); pts.push(new THREE.Vector3(Math.cos(a) * r, hAt(r, a) + 0.03 * q, Math.sin(a) * r)); }
      const m = new THREE.Mesh(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(pts), SEG, 0.06 * Math.min(1, s0 * 0.6 + q * 0.4), 6), lavaM); group.add(m); return m;
    });
    const lamp = new THREE.PointLight("#ff7a2a", 0, 9 * s0, 1.6); lamp.position.set(0, rim + 0.9 * s0, 0.6 * s0); group.add(lamp);
    // the sea around the island
    const sg = new THREE.PlaneGeometry(120, 120, 100, 100).rotateX(-Math.PI / 2), sp = sg.attributes.position, swell = Math.min(1, q * 1.2);
    group.add(new THREE.Mesh(sg, new THREE.MeshStandardMaterial({ color: water, roughness: 0.62, metalness: 0, envMapIntensity: 0.6, fog: false })));
    const outline = [[0, rim, 0], ...Array.from({ length: 24 }, (_, i) => [Math.cos(i * Math.PI / 12) * radius * 0.96, 0, Math.sin(i * Math.PI / 12) * radius * 0.96])];
    return { group, outline, backdrop: scenery, update: (get, time) => {
      group.visible = get("on", 1) > 0.5;
      if (!group.visible) return;
      const glow = clamp(get("glow", 0)), flow = clamp(get("flow", 0));
      lavaM.emissiveIntensity = glow * (2.3 + 0.25 * Math.sin(time * 5.3)); lamp.intensity = glow * 26 * s0 * s0;
      for (const m of streams) { m.visible = flow > 0.01; m.geometry.setDrawRange(0, Math.floor(SEG * flow) * 36); }
      for (let i = 0; i < sp.count; i++) { const x = sp.getX(i), z = sp.getZ(i); sp.setY(i, swell * (0.04 * Math.sin(x * 0.9 + time * 1.4) + 0.03 * Math.sin(z * 1.1 - time * 1.2 + x * 0.4))); }
      sp.needsUpdate = true; sg.computeVertexNormals();
    } };
  },

  // a deck of billowing cloud made of soft puffs, white on top and grey underneath; "on" 0..1, "shift" slides it along x (it wraps round), hole = clear radius in the middle
  cloudbank(ctx, { count = 420, spread = [12, 0.5, 7], size = 1.9, top = "#ffffff", under = "#8f9db0", hole = 0, opacity = 0.75, seed = 81 }) {
    const { THREE } = ctx, R = ctx.rng(seed), [w, h, dp] = spread, arr = new Float32Array(count * 3), col = new Float32Array(count * 3), base = [];
    const a = new THREE.Color(top), b = new THREE.Color(under), c = new THREE.Color(), heads = Array.from({ length: 16 }, () => [(R() - 0.5) * w, (R() - 0.5) * dp, 0.5 + R() * 0.5]);
    for (let i = 0; i < count; i++) {
      const [hx, hz, hh] = heads[i % 16], ang = R() * 6.283, r = Math.sqrt(R()) * 1.3, up = R() * hh * (1 - r / 1.9);
      base.push([hx + Math.cos(ang) * r, (up - 0.35) * h, hz + Math.sin(ang) * r]);
      c.copy(b).lerp(a, clamp(up * 1.7 + 0.1)); col[i * 3] = c.r; col[i * 3 + 1] = c.g; col[i * 3 + 2] = c.b;
    }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.BufferAttribute(arr, 3)); g.setAttribute("color", new THREE.BufferAttribute(col, 3));
    const mat = new THREE.PointsMaterial({ size, map: ctx.sprite(), vertexColors: true, transparent: true, opacity, depthWrite: false, fog: false });
    const pts = new THREE.Points(g, mat); pts.frustumCulled = false; const group = new THREE.Group(); group.add(pts);
    return { group, backdrop: true, update: (get, time) => {
      const on = clamp(get("on", 1)); group.visible = on > 0.01; mat.opacity = opacity * on; if (!group.visible) return;
      const sh = get("shift", 0) + time * 0.06, W = w + 2.6;
      base.forEach(([x, y, z], i) => {
        let X = x + sh + W / 2; X = X - Math.floor(X / W) * W - W / 2; let Z = z;
        const r = Math.hypot(X, Z); if (r < hole) { const k = hole / Math.max(0.05, r); X *= k; Z *= k; }
        arr[i * 3] = X; arr[i * 3 + 1] = y; arr[i * 3 + 2] = Z;
      });
      g.attributes.position.needsUpdate = true;
    } };
  },

  // rain: thin streaks falling through a box whose top is y = 0; "on" 0..1
  rainfall(ctx, { count = 420, span = [10, 3, 5], length = 0.2, thick = 0.011, fall = 5, color = "#d5e4f4", seed = 91 }) {
    const { THREE } = ctx, R = ctx.rng(seed), spots = [], d = new THREE.Object3D(), group = new THREE.Group();
    for (let i = 0; i < count; i++) spots.push([(R() - 0.5) * span[0], R() * span[1], (R() - 0.5) * span[2], 0.8 + R() * 0.4]);
    const mat = new THREE.MeshBasicMaterial({ color, transparent: true, opacity: 0, depthWrite: false, fog: false });
    const m = new THREE.InstancedMesh(new THREE.BoxGeometry(thick, length, thick), mat, count); m.frustumCulled = false; group.add(m);
    return { group, backdrop: true, update: (get, time) => {
      const on = clamp(get("on", 1)); group.visible = on > 0.01; mat.opacity = 0.7 * on; m.castShadow = false; if (!group.visible) return;
      spots.forEach(([x, y, z, v], i) => { const h = y + fall * v * time; d.position.set(x, -(h - Math.floor(h / span[1]) * span[1]), z); d.updateMatrix(); m.setMatrixAt(i, d.matrix); });
      m.instanceMatrix.needsUpdate = true;
    } };
  },

  // a calm upper layer of air seen from the side: an upright band of deep, smooth blue behind the subject, with a crisp bright lower edge at y = 0
  // and faint level streaks; it opens outwards from the middle ("on" 0..1)
  hazelayer(ctx, { width = 24, height = 7, back = 3, color = "#17398a", edge = "#e2f1ff" }) {
    const { THREE } = ctx, U = { on: { value: 0 }, t: { value: 0 }, c: { value: new THREE.Color(color) }, e: { value: new THREE.Color(edge) } };
    const geo = new THREE.PlaneGeometry(width, height); geo.translate(0, height / 2, 0);
    const m = new THREE.Mesh(geo, new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, side: THREE.DoubleSide, fog: false,
      vertexShader: `varying vec2 q;void main(){q=position.xy;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: ctx.NOISE + `uniform float on,t;uniform vec3 c,e;varying vec2 q;void main(){float open=1.-smoothstep(on*13.-3.,on*13.,abs(q.x));
        float line=1.-smoothstep(.02,.07,q.y),glow=exp(-q.y*5.)*.35,streak=smoothstep(.5,.75,fbm(vec2(q.x*.12+t*.03,q.y*3.5)))*.16;
        float k=clamp(line+glow+streak,0.,1.);gl_FragColor=vec4(mix(c,e,k),open*mix(.62,.95,line));}` }));
    m.position.z = -back; m.renderOrder = -5; const group = new THREE.Group(); group.add(m);
    return { group, backdrop: true, update: (get, time) => { U.on.value = clamp(get("on", 1)); U.t.value = time; m.castShadow = false; group.visible = U.on.value > 0.003; } };
  },

  // the air darkens to deep blue behind the captions: a screen-space gradient over the finished 3D picture, clear above pixel row "from", full at "to" (1920 rows)
  lowshade(ctx, { from = 1120, to = 1245, color = "#0b1d3a", strength = 0.86 }) {
    const { THREE } = ctx, row = (y) => (1 - 2 * y / 1920).toFixed(4);
    const U = { on: { value: 1 }, c: { value: new THREE.Color(color) } };
    const m = new THREE.Mesh(new THREE.PlaneGeometry(2, 2), new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthTest: false, depthWrite: false, fog: false,
      vertexShader: `varying float v;void main(){v=position.y;gl_Position=vec4(position.xy,0.,1.);}`,
      fragmentShader: `uniform float on;uniform vec3 c;varying float v;void main(){gl_FragColor=vec4(c,on*(1.-smoothstep(${row(to)},${row(from)},v)));}` }));
    m.frustumCulled = false; m.renderOrder = 1000; const group = new THREE.Group(); group.add(m);
    return { group, backdrop: true, update: (get) => { U.on.value = clamp(get("on", 1)) * strength; m.castShadow = false; group.visible = U.on.value > 0.003; } };
  },

  // gas molecules (one yellow and two red atoms each) that turn into glossy liquid droplets; sunbeams come down, hit droplets and bounce back up.
  // anim: turn 0..1 (gas to droplets), rays 0..1 (sunbeams arrive), back 0..1 (they bounce away), shine 0..1 (how strong the beams look)
  aerosol(ctx, { count = 36, seed = 101 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group(), d = new THREE.Object3D(), up = new THREE.Vector3(0, 1, 0);
    const hits = [[-1.1, 0.95, 0.8], [0.45, 1.3, 0.5], [1.15, 0.2, 0.9], [-0.25, -0.05, 1.1], [-1.35, -0.45, 0.6]];
    const spots = Array.from({ length: count }, (_, i) => ({ p: i < hits.length ? hits[i] : [(R() - 0.5) * 4.2, -0.8 + R() * 2.7, -2.6 + R() * 2.6], r: i < hits.length ? 0.24 : 0.12 + R() * 0.13, ph: R() * 6.283, v: R() }));
    const ball = new THREE.SphereGeometry(1, 28, 20);
    const S = new THREE.InstancedMesh(ball, new THREE.MeshStandardMaterial({ color: "#f0c02c", roughness: 0.35, fog: false }), count);
    const O = new THREE.InstancedMesh(ball, new THREE.MeshStandardMaterial({ color: "#d63c2c", roughness: 0.35, fog: false }), count * 2);
    const D = new THREE.InstancedMesh(ball, new THREE.MeshPhysicalMaterial({ color: "#d4e8ff", roughness: 0.04, metalness: 0.1, clearcoat: 1, transparent: true, opacity: 0.86, envMapIntensity: 1.7, fog: false }), count);
    for (const m of [S, O, D]) { m.frustumCulled = false; group.add(m); }
    const beamM = new THREE.MeshBasicMaterial({ color: "#ffe39a", transparent: true, opacity: 0.8, depthWrite: false, fog: false });
    const outM = new THREE.MeshBasicMaterial({ color: "#fff6d8", transparent: true, opacity: 0.85, depthWrite: false, fog: false });
    const rodG = new THREE.CylinderGeometry(0.035, 0.035, 1, 10), rays = hits.map((_, i) => {
      const a = new THREE.Mesh(rodG, beamM), b = new THREE.Mesh(rodG, outM); group.add(a, b);
      return { a, b, from: new THREE.Vector3(-0.42, 1, 0.05).normalize(), to: new THREE.Vector3(0.38 + (i % 3) * 0.14, 1, 0.08).normalize() };
    });
    const A = new THREE.Vector3(), B = new THREE.Vector3(), dir = new THREE.Vector3(), hit = new THREE.Vector3();
    const rod = (m, p, q) => { dir.copy(q).sub(p); const len = dir.length(); m.visible = len > 0.02; if (!m.visible) return; m.position.copy(p).lerp(q, 0.5); m.scale.set(1, len, 1); m.quaternion.setFromUnitVectors(up, dir.normalize()); };
    const L = 7;
    return { group, outline: [[-1.6, -0.75, 0.6], [1.4, -0.75, 0.6]], update: (get, time) => {
      const turn = clamp(get("turn", 0)), inn = clamp(get("rays", 0)), out = clamp(get("back", 0));
      group.visible = get("on", 1) > 0.01; noCast(group);
      spots.forEach((s, i) => {
        const k = clamp(turn * 1.6 - 0.6 * s.v), x = s.p[0] + Math.sin(time * 0.5 + s.ph) * 0.07, y = s.p[1] + Math.cos(time * 0.43 + s.ph) * 0.07, z = s.p[2], g = Math.max(1e-4, 1 - k), a = time * 0.6 + s.ph;
        d.rotation.set(0, 0, 0);
        d.position.set(x, y, z); d.scale.setScalar(0.125 * g); d.updateMatrix(); S.setMatrixAt(i, d.matrix);
        [a + 1.04, a - 1.04].forEach((w, j) => { d.position.set(x + Math.cos(w) * 0.19 * g, y + Math.sin(w) * 0.19 * g, z + Math.sin(s.ph + time * 0.4) * 0.05); d.scale.setScalar(0.1 * g); d.updateMatrix(); O.setMatrixAt(i * 2 + j, d.matrix); });
        d.position.set(x, y, z); d.scale.setScalar(Math.max(1e-4, s.r * k)); d.updateMatrix(); D.setMatrixAt(i, d.matrix);
        if (i < rays.length) {
          const q = rays[i]; hit.set(x, y + s.r * 0.9, z);
          A.copy(hit).addScaledVector(q.from, L); B.copy(A).lerp(hit, inn); rod(q.a, A, B);
          B.copy(hit).addScaledVector(q.to, L * out); rod(q.b, hit, B);
        }
      });
      for (const m of [S, O, D]) m.instanceMatrix.needsUpdate = true;
      const shine = clamp(get("shine", 1));
      beamM.opacity = (0.74 + 0.08 * Math.sin(time * 2.1)) * shine; outM.opacity = 0.85 * shine;
    } };
  },

  // farm plots in full sun, one shaft of sunlight per plot, all equal; "beams" 0..1 brings the light down, "lost" 0..1 switches exactly one shaft off and its plot goes dark
  sunplots(ctx, { parts = 48, cols = 6, pitch = 0.8, height = 6, seed = 111 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group(), rows = Math.round(parts / cols), d = new THREE.Object3D(), c = new THREE.Color();
    const at = (i) => [((i % cols) - (cols - 1) / 2) * pitch, (Math.floor(i / cols) - (rows - 1) / 2) * pitch], lostI = Math.min(parts - 1, (rows - 1) * cols + 3), PER = 25;      // front row, so no other shaft stands in front of it
    const soilG = new THREE.BoxGeometry(pitch * 0.92, 0.1, pitch * 0.92), plantG = new THREE.ConeGeometry(0.055, 0.24, 5); plantG.translate(0, 0.17, 0);
    const soilM = new THREE.MeshStandardMaterial({ color: "#6a4c30", roughness: 1 }), plantM = new THREE.MeshStandardMaterial({ roughness: 0.85 });
    const soilL = new THREE.MeshStandardMaterial({ color: "#6a4c30", roughness: 1 }), plantL = new THREE.MeshStandardMaterial({ roughness: 0.85 });
    const soil = new THREE.InstancedMesh(soilG, soilM, parts - 1), plants = new THREE.InstancedMesh(plantG, plantM, (parts - 1) * PER), one = new THREE.InstancedMesh(plantG, plantL, PER);
    const slab = new THREE.Mesh(soilG, soilL); group.add(soil, plants, one, slab);
    const shaftMat = () => new THREE.ShaderMaterial({ uniforms: { on: { value: 0 } }, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending, fog: false,
      vertexShader: `varying float h;void main(){h=uv.y;vec4 p=vec4(position,1.);
        #ifdef USE_INSTANCING
        p=instanceMatrix*p;
        #endif
        gl_Position=projectionMatrix*modelViewMatrix*p;}`,
      fragmentShader: `uniform float on;varying float h;void main(){float a=smoothstep(1.-on*1.05,1.05-on*1.05,h)*(.35+.65*(1.-h))*smoothstep(1.,.6,h);gl_FragColor=vec4(vec3(1.,.86,.5)*a*.07,1.);}` });
    const shaftG = new THREE.CylinderGeometry(pitch * 0.33, pitch * 0.33, height, 20, 1, true); shaftG.translate(0, height / 2 + 0.05, 0);
    const lightM = shaftMat(), lightL = shaftMat(), shafts = new THREE.InstancedMesh(shaftG, lightM, parts - 1), shaftL = new THREE.Mesh(shaftG, lightL); group.add(shafts, shaftL);
    for (const m of [soil, plants, one, shafts]) m.frustumCulled = false;
    const greens = [new THREE.Color("#5f9a34"), new THREE.Color("#7bb040"), new THREE.Color("#4c842c")];
    let n = 0, k = 0;
    for (let i = 0; i < parts; i++) {
      const [x, z] = at(i), lost = i === lostI;
      d.scale.setScalar(1); d.rotation.set(0, 0, 0); d.position.set(x, 0.05, z); d.updateMatrix();
      if (lost) slab.position.set(x, 0.05, z); else soil.setMatrixAt(n, d.matrix);
      d.position.set(x, 0, z); d.updateMatrix(); if (lost) shaftL.position.set(x, 0, z); else { shafts.setMatrixAt(n, d.matrix); n++; }
      for (let j = 0; j < PER; j++) {
        d.position.set(x + ((j % 5) - 2) * pitch * 0.17 + (R() - 0.5) * 0.04, 0.06, z + (Math.floor(j / 5) - 2) * pitch * 0.17 + (R() - 0.5) * 0.04); d.scale.setScalar(0.8 + R() * 0.5); d.updateMatrix(); c.copy(greens[j % 3]).multiplyScalar(0.85 + R() * 0.3);
        if (lost) { one.setMatrixAt(j, d.matrix); one.setColorAt(j, c); } else { plants.setMatrixAt(k, d.matrix); plants.setColorAt(k, c); k++; }
      }
    }
    const hx = cols * pitch / 2, hz = rows * pitch / 2, soil0 = new THREE.Color("#6a4c30");
    return { group, outline: [[-hx, 0, hz], [hx, 0, hz], [-hx, 0, -hz], [hx, 0, -hz]], update: (get) => {
      const b = clamp(get("beams", 1)), l = clamp(get("lost", 0));
      group.visible = get("on", 1) > 0.01; shafts.castShadow = shaftL.castShadow = false;
      lightM.uniforms.on.value = b; lightL.uniforms.on.value = b * (1 - l); shaftL.visible = l < 0.99;
      plantL.color.setScalar(1 - 0.93 * l); soilL.color.copy(soil0).multiplyScalar(1 - 0.93 * l);
    } };
  },

  // a garden thermometer on a painted wooden board standing on y = 0, 4.5 units tall. The gold bar is the normal temperature, each tick below it is one degree.
  // anim: on 0..1 (size), rise 0..1 (comes up out of the ground), drop = degrees below normal (red falls, the lost part shows blue)
  thermometer(ctx, { perC = 0.6, label = "", ticks = 5, board = "#f3ecdc" }) {
    const { THREE } = ctx, group = new THREE.Group(), body = new THREE.Group(); group.add(body);
    const H = 4.5, W = 1.4, NORMAL = 3.7, BULB = 0.45, Y = (y) => 1024 * (1 - y / H);
    const cv = document.createElement("canvas"); cv.width = 318; cv.height = 1024; const g = cv.getContext("2d");
    g.fillStyle = board; g.fillRect(0, 0, 318, 1024); g.strokeStyle = "#5b4630"; g.lineWidth = 8; g.strokeRect(9, 9, 300, 1006);
    g.fillStyle = "#2b2118"; g.textAlign = "center"; g.textBaseline = "middle"; g.font = "bold 60px Bahnschrift, 'Segoe UI', sans-serif"; g.fillText(label, 159, Y(4.2), 280);
    for (let i = 0; i <= ticks * 2; i++) { const y = Y(NORMAL - i * perC / 2), w = i % 2 ? 28 : 54; g.fillRect(210, y - 3, w, 6); g.fillRect(108 - w, y - 3, w, 6); }
    g.fillStyle = "#9a6a08"; g.textAlign = "left"; g.font = "bold 34px Bahnschrift, 'Segoe UI', sans-serif"; g.fillText("NORMAL", 18, Y(NORMAL) - 30, 120); g.fillStyle = "#2b2118"; g.textAlign = "center";
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    const add = (geo, m, x, y, z) => { const o = new THREE.Mesh(geo, m); o.position.set(x, y, z); body.add(o); return o; };
    add(new THREE.BoxGeometry(W, H, 0.12), new THREE.MeshStandardMaterial({ color: "#6b4f35", roughness: 0.9, fog: false }), 0, H / 2, 0);
    add(new THREE.PlaneGeometry(W * 0.97, H * 0.99), new THREE.MeshStandardMaterial({ map, roughness: 0.8, fog: false }), 0, H / 2, 0.064);
    const red = new THREE.MeshStandardMaterial({ color: "#d4261c", roughness: 0.25, emissive: "#a01008", emissiveIntensity: 0.35, fog: false });
    const blue = new THREE.MeshStandardMaterial({ color: "#3f9dff", roughness: 0.3, emissive: "#1f6fd8", emissiveIntensity: 0.55, fog: false });
    const tubeG = new THREE.CylinderGeometry(0.13, 0.13, 1, 24);
    add(new THREE.SphereGeometry(0.29, 32, 24), red, 0, BULB, 0.2);
    const col = add(tubeG, red, 0, 1, 0.2), gap = add(tubeG, blue, 0, 1, 0.2);
    const glass = add(new THREE.CylinderGeometry(0.17, 0.17, 3.5, 24), new THREE.MeshPhysicalMaterial({ color: "#ffffff", transparent: true, opacity: 0.08, roughness: 0.03, clearcoat: 1, depthWrite: false, fog: false }), 0, BULB + 1.72, 0.2);
    add(new THREE.BoxGeometry(1.1, 0.05, 0.05), new THREE.MeshStandardMaterial({ color: "#e0a21a", roughness: 0.4, metalness: 0.5, fog: false }), 0, NORMAL, 0.4);
    return { group, outline: [[-W / 2, 0, 0.1], [W / 2, 0, 0.1]], update: (get) => {
      const on = clamp(get("on", 1)), rise = clamp(get("rise", 1)), drop = Math.max(0, get("drop", 0));
      group.visible = on > 0.01 && rise > 0.005; body.scale.setScalar(Math.max(0.001, on)); body.position.y = (rise - 1) * (H + 0.1);
      const y = NORMAL - drop * perC, h = y - BULB;
      col.scale.set(1, h, 1); col.position.y = BULB + h / 2; gap.visible = drop > 0.01; gap.scale.set(1, Math.max(0.001, drop * perC), 1); gap.position.y = (y + NORMAL) / 2;
      glass.castShadow = false;
    } };
  },

  // four neighbouring states as thick map pieces lying on the ground (simplified outlines), north away from the camera; "frost" 0..4 whitens them one after another
  statemap(ctx, { scale = 0.62, thick = 0.22 }) {
    const { THREE } = ctx, group = new THREE.Group(), X = (lo) => (lo + 74.85) * 0.74 * scale, Y = (la) => (la - 43.1) * scale;
    const STATES = [
      ["NY", [-75.6, 42.95], 0.75, [[-79.76, 42.0], [-75.35, 42.0], [-74.7, 41.36], [-73.95, 41.0], [-74.0, 40.6], [-73.65, 41.0], [-73.5, 42.05], [-73.26, 42.75], [-73.25, 43.6], [-73.4, 44.0], [-73.34, 45.01], [-74.7, 45.0], [-75.3, 44.85], [-76.3, 44.2], [-76.2, 43.55], [-77.5, 43.27], [-79.05, 43.27], [-78.9, 42.87], [-79.76, 42.27]]],
      ["VT", [-72.72, 44.35], 0.6, [[-73.34, 45.01], [-73.4, 44.0], [-73.25, 43.6], [-73.26, 42.75], [-72.46, 42.73], [-72.35, 43.4], [-72.05, 44.1], [-71.6, 44.5], [-71.5, 45.01]]],
      ["NH", [-71.55, 43.45], 0.6, [[-71.5, 45.01], [-71.6, 44.5], [-72.05, 44.1], [-72.35, 43.4], [-72.46, 42.73], [-71.3, 42.7], [-70.82, 42.87], [-70.7, 43.07], [-70.98, 43.4], [-71.08, 45.3]]],
      ["MA", [-72.1, 42.37], 0.6, [[-73.5, 42.05], [-71.8, 42.02], [-71.38, 42.02], [-71.2, 41.5], [-70.65, 41.55], [-69.95, 41.65], [-70.0, 42.05], [-70.5, 41.8], [-70.7, 42.2], [-71.0, 42.35], [-70.6, 42.65], [-70.82, 42.87], [-71.3, 42.7], [-72.46, 42.73], [-73.26, 42.75]]],
    ];
    const frostC = new THREE.Color("#f4f8fc"), side = new THREE.MeshStandardMaterial({ color: "#5d452e", roughness: 1 });
    const tops = STATES.map(([name, [lo, la], size, pts], i) => {
      const s = new THREE.Shape(); pts.forEach(([a, b], j) => (j ? s.lineTo(X(a), Y(b)) : s.moveTo(X(a), Y(b)))); s.closePath();
      const geo = new THREE.ExtrudeGeometry(s, { depth: thick, bevelEnabled: true, bevelSize: 0.015, bevelOffset: -0.035, bevelThickness: 0.02, bevelSegments: 2 }); geo.rotateX(-Math.PI / 2);
      const green = new THREE.Color(["#d8c08a", "#e4cf9c", "#cdb47c", "#dec993"][i]), mat = new THREE.MeshStandardMaterial({ color: green, roughness: 0.9 });
      const m = new THREE.Mesh(geo, [mat, side]); group.add(m);
      const cv = document.createElement("canvas"); cv.width = 256; cv.height = 128; const g = cv.getContext("2d");
      g.font = "bold 110px Bahnschrift, 'Segoe UI', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.lineWidth = 14; g.lineJoin = "round"; g.strokeStyle = "rgba(255,255,255,.92)"; g.strokeText(name, 128, 66); g.fillStyle = "#14202c"; g.fillText(name, 128, 66);      // dark on light: still readable when the state is white
      const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
      const tag = new THREE.Mesh(new THREE.PlaneGeometry(size, size / 2).rotateX(-Math.PI / 2), new THREE.MeshBasicMaterial({ map, transparent: true, depthWrite: false })); tag.position.set(X(lo), thick + 0.05, -Y(la)); group.add(tag);
      return { m, mat, green, tag };
    });
    return { group, outline: [[X(-79.7), 0, -Y(42)], [X(-74), 0, -Y(40.6)], [X(-70), 0, -Y(41.6)]], update: (get) => {
      group.visible = get("on", 1) > 0.5; const f = get("frost", 0);
      tops.forEach((s, i) => { const k = clamp(f - i); s.mat.color.copy(s.green).lerp(frostC, k); s.m.position.y = 0.12 * Math.sin(Math.PI * k); s.tag.position.y = thick + 0.05 + s.m.position.y; s.tag.castShadow = false; });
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
  // anim: on 0..1, lon/lat (degrees) = the place turned to face the camera (+z), erupt 0..1 (column height), spread 0..1 (umbrella), veil 0..1 (fraction of the globe covered),
  //       sun 0..1 (how bright its daylight is), tropics / north 0..1 (that belt turns icy blue)
  // pinScale / ventScale enlarge the pin and the volcano (dramatised, not to scale), column = column height before ventScale; white snow is painted on the land round the pin
  // scenery true = a close-up in which the planet is the ground (may pass behind the captions)
  globe(ctx, { radius = 3, pin = [44, -70], vent = [-8.25, 118], lon = 0, lat = 0, pinScale = 1, ventScale = 1, column = 1.8, scenery = false }) {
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
    gr.fillStyle = "#a4a4a4"; gr.fillRect(0, 0, W / 2, H / 2); gr.fillStyle = "#f0f0f0";
    for (const p of LAND) { path(g, p); g.fillStyle = "#4d6d33"; g.fill(); path(gr, p, 0.5); gr.fill(); }
    // land detail inside the coastlines: patches of forest, grass and dry ground, deserts in the dry belts, tundra and ice in the far north and south
    g.save(); g.beginPath(); for (const p of LAND) { p.forEach(([lo, la], i) => (i ? g.lineTo(X(lo), Y(la)) : g.moveTo(X(lo), Y(la)))); g.closePath(); } g.clip();
    for (let i = 0; i < 5000; i++) { const x = R() * W, y = R() * H, t = R(); g.fillStyle = t < 0.4 ? "rgba(38,72,30,.35)" : t < 0.75 ? "rgba(110,128,60,.3)" : "rgba(120,96,62,.3)"; g.beginPath(); g.arc(x, y, 4 + R() * 22, 0, 6.3); g.fill(); }
    for (const [la0, la1] of [[14, 34], [-32, -18]]) for (let i = 0; i < 2600; i++) { const y = Y(la0 + R() * (la1 - la0)); g.fillStyle = `rgba(${196 + R() * 30 | 0},${160 + R() * 30 | 0},${106 + R() * 20 | 0},.22)`; g.beginPath(); g.arc(R() * W, y, 6 + R() * 26, 0, 6.3); g.fill(); }
    const tun = g.createLinearGradient(0, Y(80), 0, Y(55)); tun.addColorStop(0, "rgba(160,150,130,.8)"); tun.addColorStop(1, "rgba(160,150,130,0)"); g.fillStyle = tun; g.fillRect(0, Y(80), W, Y(55) - Y(80));
    g.fillStyle = "rgba(240,246,250,.95)"; g.fillRect(0, 0, W, Y(78)); g.fillRect(0, Y(-66), W, H - Y(-66));
    g.restore();
    g.fillStyle = "rgba(240,246,250,.9)"; path(g, LAND[1]); g.fill();
    for (const p of WATER) { path(g, p); g.fillStyle = "#16457a"; g.fill(); path(gr, p, 0.5); gr.fillStyle = "#a4a4a4"; gr.fill(); }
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
    const N = 900, PH = [], RA = [], AN = [], SZ = [];
    for (let i = 0; i < N; i++) { PH.push(R()); RA.push(Math.sqrt(R())); AN.push(R() * 6.283); SZ.push(R()); }
    const pg = new THREE.BufferGeometry(), pa = new Float32Array(N * 3), ca = new Float32Array(N * 3);
    pg.setAttribute("position", new THREE.BufferAttribute(pa, 3)); pg.setAttribute("color", new THREE.BufferAttribute(ca, 3));
    const puffs = new THREE.Points(pg, new THREE.PointsMaterial({ size: 0.28 * ventScale, map: ctx.sprite(), vertexColors: true, transparent: true, opacity: 0.6, depthWrite: false, fog: false, sizeAttenuation: true }));
    puffs.frustumCulled = false; ventS.add(puffs);
    const hot = new THREE.Color("#ff8a2a"), ashC = new THREE.Color("#a59a8c"), dark = new THREE.Color("#5f574f"), tmp = new THREE.Color();
    // the veil: a thin shell of haze that spreads outward from the vent
    const vn = dir(vent[0], vent[1]);
    const VU = { cover: { value: 0 }, vent: { value: vn }, t: { value: 0 } };
    const veil = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.012, 128, 64), new THREE.ShaderMaterial({ uniforms: VU, transparent: true, depthWrite: false, fog: false,
      vertexShader: `varying vec3 p;varying vec3 n;void main(){p=normalize(position);n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: ctx.NOISE + `uniform float cover,t;uniform vec3 vent;varying vec3 p;varying vec3 n;
        void main(){float d=acos(clamp(dot(p,normalize(vent)),-1.,1.))/3.14159;
          float q=fbm(vec2(p.x*2.6+p.y*1.3+t*.05,p.z*2.6-p.y*1.1)),edge=cover*1.2+(q-.5)*.12;   // 1.2: at cover 1 the haze also closes over the point opposite the vent; no atan: an angle that wraps drew a seam
          float a=smoothstep(edge,edge-.08,d)*(.45+.4*q)*step(.001,cover);
          float l=.55+.45*max(dot(n,normalize(vec3(-.5,.4,.8))),0.);
          gl_FragColor=vec4(vec3(.74,.69,.62)*l,a*.8);}` }));
    spin.add(veil);
    // two belts that can be tinted: the tropics, and everything north of them
    const CU = { trop: { value: 0 }, north: { value: 0 } };
    const chill = new THREE.Mesh(new THREE.SphereGeometry(radius * 1.007, 128, 64), new THREE.ShaderMaterial({ uniforms: CU, transparent: true, depthWrite: false, fog: false,
      vertexShader: `varying vec3 p;varying vec3 n;void main(){p=normalize(position);n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform float trop,north;varying vec3 p;varying vec3 n;void main(){float la=degrees(asin(clamp(p.y,-1.,1.)));
        float a=trop*smoothstep(-24.2,-23.,la)*smoothstep(24.,23.,la)+north*smoothstep(23.,24.,la);
        float line=max(trop*smoothstep(1.,.3,abs(abs(la)-23.5)),0.);
        float l=.5+.5*max(dot(n,normalize(vec3(-.5,.4,.8))),0.);gl_FragColor=vec4(mix(vec3(.42,.74,1.),vec3(1.),line*.7)*l,clamp(a*.36+line*.5,0.,1.));}` }));
    spin.add(chill);
    // a key light for the globe (only while it is shown)
    const key = new THREE.DirectionalLight("#fff4e6", 0), fill = new THREE.DirectionalLight("#9fc0ff", 0);
    key.position.set(-7, 5, 9); fill.position.set(8, -2, -4); group.add(key, key.target, fill, fill.target);
    const outline = [[0, -radius, 0], [radius, 0, 0], [-radius, 0, 0], [0, 0, radius], [0, radius, 0],
      ...Array.from({ length: 12 }, (_, i) => [Math.cos(i * Math.PI / 6) * radius * 0.7, -radius * 0.7, Math.sin(i * Math.PI / 6) * radius * 0.7])];
    return { group, outline, backdrop: scenery, update: (get, time) => {
      const on = clamp(get("on", 1)), sun = clamp(get("sun", 1));
      group.visible = on > 0.003; group.scale.setScalar(0.9 + 0.1 * on);
      noCast(group);
      key.intensity = 2.4 * on * sun; fill.intensity = 0.5 * on * sun; airU.op.value = on;
      tilt.rotation.x = get("lat", lat) * deg; spin.rotation.y = -(get("lon", lon) + 90) * deg;
      const e = clamp(get("erupt", 0)), sp = clamp(get("spread", 0));
      craterM.emissiveIntensity = 2.2 * Math.min(1, e * 3);
      const Hc = column * e;
      for (let i = 0; i < N; i++) {
        const ph = (PH[i] + time * 0.22) % 1, h = ph * Hc, cap = Math.max(0, (ph - 0.72) / 0.28);
        const r = 0.03 + 0.1 * ph * RA[i] + (0.12 + 0.7 * sp) * cap * RA[i], a = AN[i] + time * 0.15;
        pa[i * 3] = Math.cos(a) * r; pa[i * 3 + 1] = 0.17 + h + cap * (SZ[i] - 0.5) * 0.14 * e; pa[i * 3 + 2] = Math.sin(a) * r;
        tmp.copy(ashC).lerp(dark, SZ[i] * 0.6).lerp(hot, Math.max(0, 1 - ph * 3.2));
        ca[i * 3] = tmp.r; ca[i * 3 + 1] = tmp.g; ca[i * 3 + 2] = tmp.b;
      }
      pg.attributes.position.needsUpdate = true; pg.attributes.color.needsUpdate = true;
      puffs.visible = e > 0.01; puffs.material.opacity = 0.6 * Math.min(1, e * 2);
      VU.cover.value = clamp(get("veil", 0)); VU.t.value = time;
      CU.trop.value = clamp(get("tropics", 0)); CU.north.value = clamp(get("north", 0)); chill.visible = CU.trop.value + CU.north.value > 0.002;
    } };
  },
};

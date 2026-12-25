// Storybook sets for the flat characters, made in code only: redhouse, maizerows, orchardtree, rail, signpost, hens, birds, planet, nightsky, flakes.
// Every frame is a pure function of time; the only randomness is ctx.rng(seed); everything is built here.

const deg = Math.PI / 180;
const clamp = (x) => Math.min(1, Math.max(0, x));

function paint(THREE, color, extra = {}) { return new THREE.MeshStandardMaterial({ color, roughness: 0.9, flatShading: true, ...extra }); }
function put(THREE, parent, geo, mat, x, y, z) { const m = new THREE.Mesh(geo, mat); m.position.set(x, y, z); parent.add(m); return m; }
// a triangular prism: width w (x), height h, depth d (z); its base is y = 0
function gable(THREE, w, h, d) {
  const s = new THREE.Shape(); s.moveTo(-w / 2, 0); s.lineTo(w / 2, 0); s.lineTo(0, h); s.lineTo(-w / 2, 0);
  const g = new THREE.ExtrudeGeometry(s, { depth: d, bevelEnabled: false }); g.translate(0, 0, -d / 2); return g;
}

// outlines of the land as [longitude, latitude], rough on purpose (a storybook globe)
const LAND = [
  [[-168,66],[-156,71],[-128,70],[-95,72],[-78,62],[-60,55],[-66,45],[-70,42],[-76,35],[-81,31],[-80,25],[-84,30],[-97,27],[-97,22],[-88,16],[-79,8],[-92,14],[-105,20],[-117,32],[-124,40],[-125,49],[-136,58],[-152,59],[-165,55],[-165,62]],
  [[-55,60],[-43,60],[-22,70],[-20,78],[-55,82],[-70,78],[-55,70]],
  [[-80,9],[-62,11],[-50,0],[-35,-6],[-41,-22],[-53,-34],[-65,-42],[-70,-55],[-74,-42],[-70,-18],[-81,-6],[-78,7]],
  [[-10,36],[-9,43],[-2,44],[-5,48],[8,54],[20,55],[21,64],[14,66],[5,60],[18,70],[40,67],[70,73],[100,78],[130,71],[180,68],[176,62],[160,54],[155,57],[138,54],[135,43],[126,38],[118,38],[122,28],[110,21],[109,12],[100,13],[104,1],[98,8],[94,17],[87,21],[78,8],[72,21],[57,25],[48,29],[59,22],[43,12],[35,28],[35,36],[26,40],[19,40],[13,45],[16,38],[8,44],[-6,36]],
  [[-17,21],[-10,30],[-6,36],[10,37],[32,31],[43,12],[51,12],[40,-3],[35,-25],[20,-35],[12,-17],[9,4],[-8,4],[-17,14]],
  [[44,-25],[50,-15],[44,-16]],
  [[114,-22],[115,-34],[131,-31],[141,-38],[150,-37],[153,-25],[142,-11],[140,-17],[132,-11],[122,-17]],
  [[95,5],[104,-2],[106,-6],[96,2]],
  [[105,-6],[114,-7],[114,-8.6],[105,-7]],
  [[115,-8],[119.2,-8],[119.2,-9],[115,-9]],
  [[119.6,-8.3],[123,-8.2],[123,-8.9],[119.6,-8.9]],
  [[109,2],[116,7],[119,1],[116,-4],[110,-1]],
  [[119,-5],[120,0],[124,1],[123,-5]],
  [[131,-1],[146,-5],[150,-10],[138,-8]],
  [[130,31],[140,36],[142,45],[131,34]],
  [[-5,50],[1,51],[-3,58],[-6,56],[-3,54]],
];

export const PROPS = {
  // a small red New England house with a steep roof, a brick chimney and drifting chimney smoke; "snow" 0..1 whitens the roof
  redhouse(ctx, {}) {
    const { THREE } = ctx, group = new THREE.Group();
    const wall = paint(THREE, "#a8422f"), trim = paint(THREE, "#f3ead6"), roof = paint(THREE, "#4a4650"), glass = paint(THREE, "#2b3b52", { emissive: "#ffc070", emissiveIntensity: 0.35 });
    put(THREE, group, new THREE.BoxGeometry(2.6, 1.7, 2), wall, 0, 0.85, 0);
    put(THREE, group, gable(THREE, 3, 1.25, 2.3), roof, 0, 1.68, 0);
    put(THREE, group, new THREE.BoxGeometry(0.34, 1, 0.34), paint(THREE, "#7a3a2c"), 0.75, 2.5, 0);
    for (const x of [-0.75, 0.75]) { put(THREE, group, new THREE.BoxGeometry(0.62, 0.66, 0.06), trim, x, 1.0, 1.01); put(THREE, group, new THREE.BoxGeometry(0.46, 0.5, 0.08), glass, x, 1.0, 1.02); put(THREE, group, new THREE.BoxGeometry(0.04, 0.5, 0.1), trim, x, 1.0, 1.02); }
    put(THREE, group, new THREE.BoxGeometry(0.56, 1.05, 0.08), paint(THREE, "#3c5a46"), 0, 0.52, 1.02);
    const map = ctx.sprite();
    const puffs = Array.from({ length: 7 }, () => { const s = new THREE.Sprite(new THREE.SpriteMaterial({ map, color: "#e4e0da", transparent: true, depthWrite: false })); group.add(s); return s; });
    const base = new THREE.Color("#4a4650"), white = new THREE.Color("#eef3f8");
    return { group, backdrop: true, update: (get, time) => {
      group.visible = get("on", 1) > 0.01; roof.color.copy(base).lerp(white, clamp(get("snow", 0)));
      puffs.forEach((s, i) => { const u = (time * 0.28 + i / puffs.length) % 1; s.position.set(0.75 + u * 0.8 + Math.sin(time + i) * 0.08, 3.05 + u * 1.5, 0); s.scale.setScalar(0.28 + u * 0.7); s.material.opacity = 0.75 * (1 - u) * Math.min(1, u * 6); });
    } };
  },

  // short rows of young maize on both sides of a clear middle; "frost" 0..1 turns them pale and droops them
  maizerows(ctx, { seed = 6 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group(), spots = [];
    for (const side of [-1, 1]) for (let i = 0; i < 4; i++) for (let j = 0; j < 9; j++) spots.push([side * (1.35 + i * 0.55) + (R() - 0.5) * 0.12, -1.4 - j * 0.45 + (R() - 0.5) * 0.12, 0.8 + R() * 0.4, R() * 6.28]);
    const mat = paint(THREE, "#5f9431"), d = new THREE.Object3D();
    const stalk = new THREE.CylinderGeometry(0.02, 0.03, 0.8, 6); stalk.translate(0, 0.4, 0);
    const leaf = new THREE.ConeGeometry(0.055, 0.5, 4); leaf.scale(1, 1, 0.25); leaf.translate(0, 0.25, 0);
    const stalks = new THREE.InstancedMesh(stalk, mat, spots.length), leaves = new THREE.InstancedMesh(leaf, mat, spots.length * 4);
    stalks.frustumCulled = leaves.frustumCulled = false; group.add(stalks, leaves);
    const green = new THREE.Color("#5f9431"), pale = new THREE.Color("#d5dfdc");
    return { group, backdrop: true, update: (get, time) => {
      group.visible = get("on", 1) > 0.01;
      const f = clamp(get("frost", 0)); mat.color.copy(green).lerp(pale, f * 0.85);
      spots.forEach(([x, z, s, ph], i) => {
        const sway = Math.sin(time * 1.4 + ph) * 0.04;
        d.position.set(x, ctx.groundY(x, z), z); d.rotation.set(sway, ph, sway); d.scale.setScalar(s); d.updateMatrix(); stalks.setMatrixAt(i, d.matrix);
        for (let k = 0; k < 4; k++) {
          d.position.set(x, ctx.groundY(x, z) + (0.15 + k * 0.15) * s, z); d.rotation.set(0, ph + k * 1.7, (k % 2 ? 1 : -1) * (0.75 + f * 0.9) + sway); d.scale.setScalar(s); d.updateMatrix(); leaves.setMatrixAt(i * 4 + k, d.matrix);
        }
      });
      stalks.instanceMatrix.needsUpdate = leaves.instanceMatrix.needsUpdate = true;
    } };
  },

  // a round storybook apple tree; "frost" 0..1 whitens the crown
  orchardtree(ctx, { seed = 14 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group();
    put(THREE, group, new THREE.CylinderGeometry(0.13, 0.22, 1.5, 9), paint(THREE, "#5a4030"), 0, 0.75, 0);
    const leaf = paint(THREE, "#3f7d33"), fruit = paint(THREE, "#c8342c");
    for (const [x, y, z, r] of [[0, 2.1, 0, 0.95], [-0.7, 1.75, 0.1, 0.6], [0.72, 1.8, 0, 0.62], [0.1, 2.75, -0.1, 0.6]]) {
      put(THREE, group, new THREE.IcosahedronGeometry(r, 2), leaf, x, y, z);
      for (let i = 0; i < 5; i++) { const a = R() * 6.28; put(THREE, group, new THREE.SphereGeometry(0.07, 10, 8), fruit, x + Math.cos(a) * r * 0.65, y + (R() - 0.5) * r, z + r * 0.8); }
    }
    const green = new THREE.Color("#3f7d33"), white = new THREE.Color("#dde7ea");
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; leaf.color.copy(green).lerp(white, clamp(get("frost", 0)) * 0.85); } };
  },

  // a low rail fence along x
  rail(ctx, { length = 9 }) {
    const { THREE } = ctx, group = new THREE.Group(), wood = paint(THREE, "#8a6a48");
    for (let x = -length / 2; x <= length / 2; x += 0.9) put(THREE, group, new THREE.BoxGeometry(0.1, 0.72, 0.1), wood, x, 0.36, 0);
    for (const y of [0.3, 0.58]) put(THREE, group, new THREE.BoxGeometry(length, 0.08, 0.05), wood, 0, y, 0);
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; } };
  },

  // a wooden signpost with two boards; "a" 0..1 swings the upper board in, "b" 0..1 the lower one
  signpost(ctx, { first = "NEW YORK", second = "MAINE" }) {
    const { THREE } = ctx, group = new THREE.Group(), wood = paint(THREE, "#6b4a30");
    put(THREE, group, new THREE.CylinderGeometry(0.05, 0.065, 2.55, 10), wood, 0, 1.27, 0);
    const board = (label, y) => {
      const cv = document.createElement("canvas"); cv.width = 512; cv.height = 144; const g = cv.getContext("2d");
      g.fillStyle = "#f4e6c4"; g.fillRect(0, 0, 512, 144); g.strokeStyle = "#2a1c1a"; g.lineWidth = 16; g.strokeRect(8, 8, 496, 128);
      g.fillStyle = "#2a1c1a"; g.font = "bold 92px Bahnschrift, 'Segoe UI', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(label, 256, 77, 460);
      const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
      const holder = new THREE.Group(); holder.position.set(0, y, 0.08); group.add(holder);
      put(THREE, holder, new THREE.BoxGeometry(1.28, 0.36, 0.05), wood, 0, 0, 0);
      put(THREE, holder, new THREE.PlaneGeometry(1.24, 0.33), new THREE.MeshBasicMaterial({ map, color: "#e6e6e6" }), 0, 0, 0.032);
      return holder;
    };
    const A = board(first, 2.4), B = board(second, 1.98);
    const swing = (o, k) => { o.visible = k > 0.01; const u = 1 - k; o.rotation.y = u * 1.5; o.scale.setScalar(0.4 + 0.6 * k); };
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.01; swing(A, clamp(get("a", 0))); swing(B, clamp(get("b", 0))); } };
  },

  // a few pecking hens; "flap" 0..1 makes them hop and beat their wings
  hens(ctx, { spots = [[-0.4, 0, 1], [0.3, -0.15, -1], [0.62, 0.1, -1]] }) {
    const { THREE } = ctx, group = new THREE.Group();
    const white = paint(THREE, "#f1e7d3"), brown = paint(THREE, "#b5723c"), red = paint(THREE, "#c8342c"), yellow = paint(THREE, "#e9a92c"), ink = paint(THREE, "#2a1c1a");
    const birds = spots.map(([x, z, dir], i) => {
      const hen = new THREE.Group(), neck = new THREE.Group(), coat = i % 2 ? brown : white; hen.position.set(x, 0, z); hen.scale.x = dir; group.add(hen);
      put(THREE, hen, new THREE.SphereGeometry(0.13, 16, 12), coat, 0, 0.17, 0).scale.set(1.25, 0.95, 0.9);
      const tail = put(THREE, hen, new THREE.ConeGeometry(0.07, 0.17, 8), coat, -0.17, 0.26, 0); tail.rotation.z = 0.9;
      neck.position.set(0.11, 0.2, 0); hen.add(neck);
      put(THREE, neck, new THREE.SphereGeometry(0.07, 14, 10), coat, 0.05, 0.1, 0);
      put(THREE, neck, new THREE.SphereGeometry(0.028, 8, 6), red, 0.05, 0.18, 0);
      put(THREE, neck, new THREE.ConeGeometry(0.025, 0.07, 8), yellow, 0.14, 0.09, 0).rotation.z = -Math.PI / 2;
      put(THREE, neck, new THREE.SphereGeometry(0.012, 8, 6), ink, 0.08, 0.12, 0.062);
      const wing = put(THREE, hen, new THREE.SphereGeometry(0.08, 12, 8), coat, -0.01, 0.19, 0.11); wing.scale.set(1.2, 0.7, 0.35);
      for (const dz of [-0.04, 0.04]) put(THREE, hen, new THREE.CylinderGeometry(0.01, 0.01, 0.09, 5), yellow, 0, 0.045, dz);
      return { hen, neck, wing };
    });
    return { group, backdrop: true, update: (get, time) => {
      group.visible = get("on", 1) > 0.01; const f = clamp(get("flap", 0));
      birds.forEach(({ hen, neck, wing }, i) => {
        neck.rotation.z = -Math.max(0, Math.sin(time * 3.1 + i * 2.2)) * 1.1 * (1 - f);
        hen.position.y = f * Math.abs(Math.sin(time * 9 + i * 1.7)) * 0.14;
        wing.rotation.x = -f * Math.abs(Math.sin(time * 16 + i)) * 0.9;
      });
    } };
  },

  // a few summer birds circling high up; "on" 0..1 (they leave when the cold comes)
  birds(ctx, { count = 4, seed = 21 }) {
    const { THREE } = ctx, R = ctx.rng(seed), group = new THREE.Group(), mat = new THREE.MeshBasicMaterial({ color: "#2a1c1a", side: THREE.DoubleSide });
    const flock = Array.from({ length: count }, (_, i) => {
      const bird = new THREE.Group(), wings = [-1, 1].map((s) => { const hinge = new THREE.Group(); bird.add(hinge); put(THREE, hinge, new THREE.PlaneGeometry(0.34, 0.06), mat, s * 0.17, 0, 0); return hinge; });
      group.add(bird); return { bird, wings, x: (i - (count - 1) / 2) * 1.3 + (R() - 0.5), y: R() * 0.8, ph: R() * 6.28 };
    });
    return { group, backdrop: true, update: (get, time) => {
      const on = clamp(get("on", 1)); group.visible = on > 0.01;
      flock.forEach(({ bird, wings, x, y, ph }) => {
        bird.position.set(x + Math.sin(time * 0.7 + ph) * 0.7, y + Math.sin(time * 1.3 + ph) * 0.15 + (1 - on) * 3, 0); bird.scale.setScalar(on);
        const a = Math.sin(time * 8 + ph) * 0.55; wings[0].rotation.z = -a; wings[1].rotation.z = a;
      });
    } };
  },

  // A flat-coloured globe with an erupting volcano, a haze that spreads from it, and a dotted arrow from the volcano to the pin.
  // At roll 0 the pin is on top and the volcano is low on the right, at their true angle apart. anim: on, roll (degrees, turns in the screen plane),
  // erupt 0..1 (ash column), veil 0..1 (haze cover), path 0..1 (the arrow grows towards the pin), vsize (enlarges the volcano and its ash)
  planet(ctx, { radius = 1.4, pin = [44, -70], vent = [-8.25, 118] }) {
    const { THREE } = ctx, R = ctx.rng(57), group = new THREE.Group(), spin = new THREE.Group(); group.add(spin);
    const W = 2048, H = 1024, cv = document.createElement("canvas"); cv.width = W; cv.height = H; const g = cv.getContext("2d");
    const X = (lo) => (lo + 180) / 360 * W, Y = (la) => (90 - la) / 180 * H;
    g.fillStyle = "#2f7fc1"; g.fillRect(0, 0, W, H); g.lineJoin = "round";
    for (const poly of LAND) { g.beginPath(); poly.forEach(([lo, la], i) => (i ? g.lineTo(X(lo), Y(la)) : g.moveTo(X(lo), Y(la)))); g.closePath(); g.fillStyle = "#7cb34a"; g.fill(); g.strokeStyle = "#2a1c1a"; g.lineWidth = 7; g.stroke(); }
    g.fillStyle = "#f2f6fa"; g.fillRect(0, 0, W, Y(78)); g.fillRect(0, Y(-70), W, H - Y(-70));
    for (let i = 0; i < 360; i++) { const a = R() * 6.283, r = Math.sqrt(R()); g.fillStyle = "rgba(248,251,255,.75)"; g.beginPath(); g.arc(X(pin[1] + Math.cos(a) * r * 11), Y(pin[0] + Math.sin(a) * r * 8), 5 + R() * 9, 0, 6.3); g.fill(); }
    const map = new THREE.CanvasTexture(cv); map.colorSpace = THREE.SRGBColorSpace; map.anisotropy = 8;
    spin.add(new THREE.Mesh(new THREE.SphereGeometry(radius, 96, 48), new THREE.MeshStandardMaterial({ map, roughness: 0.95, fog: false })));
    group.add(new THREE.Mesh(new THREE.SphereGeometry(radius * 1.018, 96, 48), new THREE.MeshBasicMaterial({ color: "#2a1c1a", side: THREE.BackSide, fog: false })));   // the same dark outline the characters have

    const dir = (la, lo) => { const ph = (lo + 180) * deg; return new THREE.Vector3(-Math.cos(ph) * Math.cos(la * deg), Math.sin(la * deg), Math.sin(ph) * Math.cos(la * deg)); };
    const yAxis = new THREE.Vector3(0, 1, 0), zAxis = new THREE.Vector3(0, 0, 1);
    const up = dir(pin[0], pin[1]), vn = dir(vent[0], vent[1]);
    const right = vn.clone().addScaledVector(up, -vn.dot(up)).normalize(), fwd = new THREE.Vector3().crossVectors(right, up);
    const base = new THREE.Quaternion().setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, up, fwd)).invert(), turn = new THREE.Quaternion();

    // the volcano, standing on the surface
    const site = new THREE.Group(); site.position.copy(vn).multiplyScalar(radius - 0.06); site.quaternion.setFromUnitVectors(yAxis, vn); spin.add(site);
    const coneG = new THREE.CylinderGeometry(0.09, 0.4, 0.36, 28, 6, true), cp = coneG.attributes.position;
    for (let i = 0; i < cp.count; i++) { const x = cp.getX(i), y = cp.getY(i), z = cp.getZ(i), n = 0.82 + 0.36 * ctx.fbm2(x * 14 + 3, z * 14 + y * 8); cp.setXYZ(i, x * n, y, z * n); }
    coneG.computeVertexNormals(); coneG.translate(0, 0.18, 0);
    put(THREE, site, coneG, paint(THREE, "#6a4c3c", { side: THREE.DoubleSide, fog: false }), 0, 0, 0);
    const lava = new THREE.MeshBasicMaterial({ color: "#ff7a1c", fog: false });
    const pool = put(THREE, site, new THREE.CircleGeometry(0.085, 20), lava, 0, 0.35, 0); pool.rotation.x = -Math.PI / 2;
    for (const a of [0.7, 1.6, 2.5]) {
      const s = put(THREE, site, new THREE.CylinderGeometry(0.014, 0.03, 0.34, 6), lava, Math.cos(a) * 0.23, 0.2, Math.sin(a) * 0.23);
      s.quaternion.setFromUnitVectors(yAxis, new THREE.Vector3(-Math.cos(a) * 0.62, 0.78, -Math.sin(a) * 0.62).normalize());
    }
    const bombs = Array.from({ length: 14 }, () => ({ m: put(THREE, site, new THREE.SphereGeometry(0.022, 8, 6), lava, 0, 0, 0), a: R() * 6.28, ph: R(), r: 0.2 + R() * 0.3, h: 0.25 + R() * 0.35 }));
    const N = 520, seeds = Array.from({ length: N }, () => [R(), Math.sqrt(R()), R() * 6.283, R()]);
    const pa = new Float32Array(N * 3), ca = new Float32Array(N * 3), pg = new THREE.BufferGeometry();
    pg.setAttribute("position", new THREE.BufferAttribute(pa, 3)); pg.setAttribute("color", new THREE.BufferAttribute(ca, 3));
    const puffs = new THREE.Points(pg, new THREE.PointsMaterial({ size: 0.2, map: ctx.sprite(), vertexColors: true, transparent: true, opacity: 0.75, depthWrite: false, fog: false }));
    puffs.frustumCulled = false; site.add(puffs);
    const hot = new THREE.Color("#ff9a30"), ash = new THREE.Color("#c3b8ab"), dark = new THREE.Color("#6d635a"), tmp = new THREE.Color();

    // the haze, spreading outwards from the volcano
    const U = { cover: { value: 0 }, vent: { value: vn }, t: { value: 0 } };
    spin.add(new THREE.Mesh(new THREE.SphereGeometry(radius * 1.012, 96, 48), new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false, fog: false,
      vertexShader: `varying vec3 p;void main(){p=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: ctx.NOISE + `uniform float cover,t;uniform vec3 vent;varying vec3 p;
        void main(){float d=acos(clamp(dot(p,normalize(vent)),-1.,1.))/3.14159;float q=fbm(vec2(p.x*2.8+p.y*1.4+t*.06,p.z*2.8-p.y*1.2));
          float edge=cover*1.2+(q-.5)*.14;float a=smoothstep(edge,edge-.09,d)*(.15+.3*q)*step(.001,cover);gl_FragColor=vec4(.56,.47,.37,a);}` })));

    // the dotted arrow round the outside of the globe: it does not turn with it
    const glow = new THREE.MeshBasicMaterial({ color: "#ffd34d", fog: false });
    const place = (m, a) => m.position.set(Math.sin(a * deg) * radius * 1.17, Math.cos(a * deg) * radius * 1.17, 0.12);
    const N_DOT = 11, A0 = 100, A1 = 40;
    const dots = Array.from({ length: N_DOT }, (_, i) => { const m = put(THREE, group, new THREE.SphereGeometry(0.04, 12, 10), glow, 0, 0, 0); place(m, A0 + (A1 - A0) * i / (N_DOT - 1)); return m; });
    const tip = put(THREE, group, new THREE.ConeGeometry(0.11, 0.25, 16), glow, 0, 0, 0);

    return { group, backdrop: true, update: (get, time) => {
      group.visible = get("on", 1) > 0.01;
      turn.setFromAxisAngle(zAxis, get("roll", 0) * deg); spin.quaternion.copy(turn).multiply(base);
      const e = clamp(get("erupt", 0)), Hc = 0.85 * e;
      const vs = get("vsize", 1); site.scale.setScalar(vs); puffs.material.size = 0.2 * vs;   // point size does not follow the parent's scale
      for (let i = 0; i < N; i++) {
        const [s0, s1, s2, s3] = seeds[i], u = (s0 + time * 0.3) % 1, cap = clamp((u - 0.68) / 0.32), r = 0.03 + 0.09 * u * s1 + 0.3 * e * cap * s1, a = s2 + time * 0.2;
        pa[i * 3] = Math.cos(a) * r; pa[i * 3 + 1] = 0.37 + u * Hc + (s3 - 0.5) * 0.12 * cap; pa[i * 3 + 2] = Math.sin(a) * r;
        tmp.copy(ash).lerp(dark, s3 * 0.7).lerp(hot, clamp(1 - u * 3.4)); ca[i * 3] = tmp.r; ca[i * 3 + 1] = tmp.g; ca[i * 3 + 2] = tmp.b;
      }
      pg.attributes.position.needsUpdate = pg.attributes.color.needsUpdate = true; puffs.visible = e > 0.01;
      for (const b of bombs) { const u = (b.ph + time * 0.9) % 1; b.m.visible = e > 0.3; b.m.position.set(Math.cos(b.a) * b.r * u, 0.37 + b.h * 4 * u * (1 - u), Math.sin(b.a) * b.r * u); }
      U.cover.value = clamp(get("veil", 0)); U.t.value = time;
      const k = clamp(get("path", 0)), at = A0 + (A1 - A0) * k;
      dots.forEach((m, i) => { m.visible = k > 0.01 && i / (N_DOT - 1) <= k - 0.04; });
      tip.visible = k > 0.03; place(tip, at); tip.quaternion.setFromUnitVectors(yAxis, new THREE.Vector3(-Math.cos(at * deg), Math.sin(at * deg), 0));
    } };
  },

  // a starry backdrop that travels with the camera; "on" 0 or 1. It hides everything farther than 60 units, so the far-off farm is not seen.
  nightsky(ctx, { top = "#0a1030", low = "#2b3a78" }) {
    const { THREE } = ctx, group = new THREE.Group();
    const U = { op: { value: 0 }, top: { value: new THREE.Color(top) }, low: { value: new THREE.Color(low) } };
    const mesh = new THREE.Mesh(new THREE.SphereGeometry(60, 48, 24), new THREE.ShaderMaterial({ uniforms: U, side: THREE.BackSide, transparent: true, depthWrite: false, fog: false,
      vertexShader: `varying vec3 d;void main(){d=normalize(position);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform float op;uniform vec3 top,low;varying vec3 d;void main(){vec3 v=normalize(d);vec3 c=mix(low,top,smoothstep(-.25,.35,v.y));
        vec3 q=floor(v*300.);float r=fract(sin(dot(q,vec3(12.9898,78.233,37.719)))*43758.5453);c+=vec3(step(.9986,r))*.7;gl_FragColor=vec4(c,op);}` }));
    mesh.frustumCulled = false; mesh.renderOrder = -10;
    mesh.onBeforeRender = (renderer, scene, cam) => { mesh.position.copy(cam.position); mesh.updateMatrixWorld(); };
    group.add(mesh);
    return { group, backdrop: true, update: (get) => { const o = clamp(get("on", 0)); U.op.value = o; mesh.visible = o > 0.003; mesh.castShadow = mesh.receiveShadow = false; } };
  },

  // a small patch of soft snowflakes falling in a box above its position; "on" 0..1
  flakes(ctx, { count = 90, span = [2.4, 1.6, 0.8], seed = 63, size = 0.07 }) {
    const { THREE } = ctx, R = ctx.rng(seed), spots = Array.from({ length: count }, () => [R(), R(), R(), R() * 6.283]);
    const arr = new Float32Array(count * 3), geo = new THREE.BufferGeometry(); geo.setAttribute("position", new THREE.BufferAttribute(arr, 3));
    const mat = new THREE.PointsMaterial({ color: "#ffffff", size, map: ctx.sprite(), transparent: true, opacity: 0, depthWrite: false, fog: false });
    const pts = new THREE.Points(geo, mat); pts.frustumCulled = false; const group = new THREE.Group(); group.add(pts);
    return { group, backdrop: true, update: (get, time) => {
      const on = clamp(get("on", 1)); group.visible = on > 0.01; mat.opacity = on;
      spots.forEach(([x, y, z, ph], i) => { const h = y - time * 0.22; arr[i * 3] = (x - 0.5) * span[0] + Math.sin(time + ph) * 0.05; arr[i * 3 + 1] = (h - Math.floor(h)) * span[1]; arr[i * 3 + 2] = (z - 0.5) * span[2] + 0.2; });
      geo.attributes.position.needsUpdate = true;
    } };
  },
};

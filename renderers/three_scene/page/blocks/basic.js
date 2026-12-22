// Reusable 3D objects for any topic. Each block: build(ctx, params) -> {group, update(get, time, ctx)}.
// get(prop, fallback) reads the animation track "<object id>.<prop>". No topic words, no topic numbers in here.
import * as THREE from "three";
import { NOISE } from "/kit.js";
import { makeStar, planetMaterial } from "/grammar_cosmos.js";

const col = (c) => new THREE.Color(c);
// the true outline of a flat round object (its square box would reach much lower on screen)
const ring = (r, y = 0) => Array.from({ length: 32 }, (_, i) => [r * Math.cos(i * Math.PI / 16), y, r * Math.sin(i * Math.PI / 16)]);

function grain(rng) {                                               // brushed-metal roughness, made in code
  const c = document.createElement("canvas"); c.width = c.height = 512; const g = c.getContext("2d");
  g.fillStyle = "#777"; g.fillRect(0, 0, 512, 512);
  for (let i = 0; i < 2600; i++) { const v = 80 + rng() * 110 | 0; g.fillStyle = `rgba(${v},${v},${v},.35)`; g.fillRect(rng() * 512 - 100, rng() * 512, 40 + rng() * 220, 1); }
  const t = new THREE.CanvasTexture(c); t.wrapS = t.wrapT = THREE.RepeatWrapping; return t;
}

// a room or box with metal walls, open towards the camera (+z)
function room(ctx, { size = [6, 4.2, 5], color = "#8a909c", roughness = 0.42, floor = 0 }) {
  const [w, h, d] = size, group = new THREE.Group(), tex = grain(ctx.rng(5));
  const mat = new THREE.MeshStandardMaterial({ color: col(color), metalness: 0.92, roughness, roughnessMap: tex });
  const ground = new THREE.MeshStandardMaterial({ color: col(color).multiplyScalar(0.22), metalness: 0.75, roughness: 0.62, roughnessMap: tex, envMapIntensity: 0.55 });
  const wall = (pw, ph, pos, rot, m0 = mat) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(pw, ph), m0); m.position.set(...pos); m.rotation.set(...rot); group.add(m); };
  wall(w, d, [0, floor, 0], [-Math.PI / 2, 0, 0], ground); wall(w, d, [0, floor + h, 0], [Math.PI / 2, 0, 0]);
  wall(w, h, [0, floor + h / 2, -d / 2], [0, 0, 0]); wall(d, h, [-w / 2, floor + h / 2, 0], [0, Math.PI / 2, 0]); wall(d, h, [w / 2, floor + h / 2, 0], [0, -Math.PI / 2, 0]);
  const edge = new THREE.LineBasicMaterial({ color: col("#9fb4d8").multiplyScalar(0.5) });
  const box = new THREE.LineSegments(new THREE.EdgesGeometry(new THREE.BoxGeometry(w, h, d)), edge); box.position.y = floor + h / 2; group.add(box);
  // panel seams and two light strips: they give the walls a shape to read and something for the metal to reflect
  const seam = new THREE.LineBasicMaterial({ color: col("#6f83ad").multiplyScalar(0.35) }), pts = [];
  for (let i = 1; i < 6; i++) { const x = -w / 2 + w * i / 6; pts.push(x, floor, -d / 2 + 0.01, x, floor + h, -d / 2 + 0.01); }
  for (let i = 1; i < 8; i++) { const z = -d / 2 + d * i / 8; for (const x of [-w / 2 + 0.01, w / 2 - 0.01]) pts.push(x, floor, z, x, floor + h, z); pts.push(-w / 2, floor + 0.005, z, w / 2, floor + 0.005, z); }
  const sg = new THREE.BufferGeometry(); sg.setAttribute("position", new THREE.Float32BufferAttribute(pts, 3)); group.add(new THREE.LineSegments(sg, seam));
  for (const x of [-w / 2 + 0.06, w / 2 - 0.06]) { const bar = new THREE.Mesh(new THREE.BoxGeometry(0.05, 0.05, d * 0.9), new THREE.MeshBasicMaterial({ color: col("#ffd9a8").multiplyScalar(1.5) })); bar.position.set(x, floor + h * 0.62, 0); group.add(bar); }
  const lamp = new THREE.PointLight(col("#ffcf8a"), 5, 12, 1.5); lamp.position.set(0, floor + h * 0.9, -d * 0.38); group.add(lamp);
  return { group, backdrop: true, update: (get) => { lamp.intensity = 5 * get("lamp", 1); } };
}

// a solid disc or platform
function disc(ctx, { radius = 2, height = 0.1, color = "#1b2436", rim = "#7fa6ff" }) {
  const group = new THREE.Group();
  group.add(new THREE.Mesh(new THREE.CylinderGeometry(radius, radius * 0.98, height, 96), new THREE.MeshPhysicalMaterial({ color: col(color), metalness: 0.1, roughness: 0.16, clearcoat: 1 })));
  const lip = new THREE.Mesh(new THREE.TorusGeometry(radius, 0.018, 12, 160), new THREE.MeshBasicMaterial({ color: col(rim) })); lip.rotation.x = Math.PI / 2; lip.position.y = height / 2; group.add(lip);
  return { group, outline: ring(radius, -height / 2), update: (get) => { group.rotation.y = get("spin", 0); } };
}

// a standing-wave field over a flat area: bright raised peaks, dark quiet lines every `spacing` units
function field(ctx, { radius = 2, spacing = 1, hot = "#ff7a1a", cold = "#123a8c", lift = 0.28 }) {
  const uniforms = { t: { value: 0 }, on: { value: 0 }, sp: { value: spacing }, rad: { value: radius }, lift: { value: lift }, hot: { value: col(hot) }, cold: { value: col(cold) } };
  const m = new THREE.Mesh(new THREE.PlaneGeometry(radius * 2, radius * 2, 220, 220).rotateX(-Math.PI / 2), new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide,
    vertexShader: `uniform float t,on,sp,lift;varying float a;varying vec2 q;void main(){q=position.xz;vec3 p=position;
      a=pow(abs(sin(3.14159265*p.x/sp)*sin(3.14159265*p.z/sp)),1.3); p.y+=a*lift*on*(.86+.14*sin(t*5.));
      gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`,
    fragmentShader: NOISE + `uniform float t,on,rad;uniform vec3 hot,cold;varying float a;varying vec2 q;void main(){float r=length(q);if(r>rad)discard;
      float n=fbm(q*5.+vec2(t*.25,-t*.18)),m=fbm(q*1.4+3.);                 // turbulence and uneven strength, so it reads as heat and not as a pattern of dots
      float h=clamp(a*(.62+.75*m)+(n-.5)*.42,0.,1.);
      vec3 mid=mix(cold,hot,.5)*vec3(1.05,.55,.95);
      vec3 c=mix(cold*.42,mid,smoothstep(.04,.42,h)); c=mix(c,hot*1.15,smoothstep(.38,.74,h)); c+=vec3(1.,.8,.45)*smoothstep(.72,1.,h)*.5;
      c+=vec3(.25,.5,1.)*pow(1.-abs(fract(h*5.-t*.35)*2.-1.),14.)*.1;       // moving contour lines
      float al=(.78+.22*h)*on*smoothstep(rad,rad-.18,r); gl_FragColor=vec4(c,al);}` }));
  const group = new THREE.Group(); group.add(m);
  return { group, outline: ring(radius - 0.1), update: (get, time) => { uniforms.t.value = time; uniforms.on.value = get("on", 1); group.visible = uniforms.on.value > 0.001; } };
}

// a glowing sine wave through space; `run` 1 = travelling, 0 = frozen
function wave(ctx, { length = 4, wavelength = 1.2, amplitude = 0.4, color = "#7fd4ff" }) {
  const uniforms = { ph: { value: 0 }, A: { value: amplitude }, k: { value: Math.PI * 2 / wavelength }, op: { value: 1 }, grow: { value: 1 }, len: { value: length }, c: { value: col(color) } };
  const vert = (flat) => `uniform float ph,A,k;varying float x;varying float v;void main(){vec3 p=position;x=p.x;v=uv.y;float y=A*cos(k*p.x-ph);p.y${flat ? "*=" : "+="}y;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}`;
  const frag = (alpha, gain) => `uniform float op,grow,len;uniform vec3 c;varying float x;varying float v;void main(){if(x>len*(grow-.5))discard;gl_FragColor=vec4(c*${gain},${alpha}*op);}`;
  const tube = new THREE.Mesh(new THREE.TubeGeometry(new THREE.LineCurve3(new THREE.Vector3(-length / 2, 0, 0), new THREE.Vector3(length / 2, 0, 0)), 400, 0.035, 10),
    new THREE.ShaderMaterial({ uniforms, transparent: true, vertexShader: vert(false), fragmentShader: frag("1.", "1.7") }));
  const veil = new THREE.Mesh(new THREE.PlaneGeometry(length, 1, 300, 1).translate(0, 0.5, 0), new THREE.ShaderMaterial({ uniforms, transparent: true, depthWrite: false, side: THREE.DoubleSide, blending: THREE.AdditiveBlending,
    vertexShader: vert(true), fragmentShader: frag(".3*v*v", ".9") }));
  const group = new THREE.Group(); group.add(veil, tube);
  return { group, update: (get, time) => { uniforms.ph.value = get("shift", 0) + time * 5 * get("run", 1); uniforms.op.value = get("on", 1); uniforms.grow.value = get("grow", 1); group.visible = uniforms.op.value > 0.001; } };
}

// a sphere: kind "earth" | "jupiter" (painted planet), "sun" | "arc" | "bet" (star), "glass" (drop, lens, bubble)
function sphere(ctx, { kind = "glass", radius = 1, color = "#cfe6ff" }) {
  const group = new THREE.Group();
  if (["sun", "arc", "bet"].includes(kind)) { const s = makeStar(group, kind, radius); return { group, update: (get, time) => { s.uniforms.t.value = time * 0.02; s.set(0, 0, get("on", 1)); s.body.rotation.y = time * 0.05; } }; }
  const mat = kind === "glass" ? new THREE.MeshPhysicalMaterial({ color: col(color), metalness: 0, roughness: 0.04, transmission: 1, thickness: radius * 1.4, ior: 1.33, clearcoat: 1 }) : planetMaterial(kind);
  const m = new THREE.Mesh(new THREE.SphereGeometry(radius, 96, 64), mat); group.add(m);
  return { group, update: (get, time) => { m.rotation.y = time * 0.15 + get("turn", 0); group.scale.setScalar(Math.max(1e-6, get("on", 1))); group.visible = get("on", 1) > 0.001; } };
}

// floating specks that give the camera something to move past
// `fall` > 0 makes them drift down (snow, ash); `fall` < 0 makes them rise (embers). They wrap round, so it never runs out.
function dust(ctx, { count = 500, spread = [14, 10, 14], color = "#9fb4d8", size = 0.025, fall = 0 }) {
  const R = ctx.rng(9), pos = [];
  for (let i = 0; i < count; i++) pos.push((R() - 0.5) * spread[0], (R() - 0.5) * spread[1], (R() - 0.5) * spread[2]);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  // round soft sprite: a bare PointsMaterial draws hard SQUARES when a speck passes near the camera (review round 3)
  const cv = document.createElement("canvas"); cv.width = cv.height = 64;
  const cx = cv.getContext("2d"), gr = cx.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.45, "rgba(255,255,255,0.6)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  cx.fillStyle = gr; cx.fillRect(0, 0, 64, 64);
  const group = new THREE.Points(g, new THREE.PointsMaterial({ color: col(color), size, map: new THREE.CanvasTexture(cv), alphaTest: 0.02, transparent: true, opacity: 0.55, depthWrite: false }));
  const base = Float32Array.from(pos), arr = g.attributes.position.array, H = spread[1];
  return { group, backdrop: true, update: (get, time) => {
    group.position.y = fall ? 0 : Math.sin(time * 0.2) * 0.15; group.rotation.y = time * 0.01;
    if (fall) { for (let i = 0; i < count; i++) { const y = base[i * 3 + 1] - fall * time + H / 2; arr[i * 3 + 1] = y - Math.floor(y / H) * H - H / 2; arr[i * 3] = base[i * 3] + Math.sin(time * 0.7 + i) * 0.06; } g.attributes.position.needsUpdate = true; }
  } };
}

// an eruption column: a hot core that cools into grey ash, rising and then spreading into a cap, with a shockwave ring at the base.
// props: rise 0..1 (column height), spread 0..1 (cap), cool 0..1 (orange to ash), shock 0..1 (ring), on (opacity)
// `from`: draw nothing below this height (e.g. the crater rim when the block stands at sea level)
function plume(ctx, { height = 2, radius = 0.3, count = 420, hot = "#ff7a1a", ash = "#8c8279", size = 0.55, from = 0 }) {
  const R = ctx.rng(21), pos = [], seed = [], hh = [], h0 = Math.min(0.95, Math.max(0, from / height));
  for (let i = 0; i < count; i++) {
    const h = h0 + (1 - h0) * Math.pow(R(), 0.85), a = R() * Math.PI * 2, cap = Math.max(0, (h - 0.72) / 0.28);
    const r = radius * (0.3 + 0.75 * h) * Math.sqrt(R()) + radius * 2.4 * cap * cap * Math.sqrt(R());
    pos.push(Math.cos(a) * r, h * height, Math.sin(a) * r); seed.push(R()); hh.push(h);
  }
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  g.setAttribute("aSeed", new THREE.Float32BufferAttribute(seed, 1)); g.setAttribute("aH", new THREE.Float32BufferAttribute(hh, 1));
  const U = { t: { value: 0 }, rise: { value: 0 }, spread: { value: 0 }, cool: { value: 0 }, on: { value: 1 }, px: { value: 1 }, size: { value: size }, hot: { value: col(hot) }, ash: { value: col(ash) } };
  const pts = new THREE.Points(g, new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false,
    vertexShader: `uniform float t,rise,spread,px,size;attribute float aSeed;attribute float aH;varying float vH;varying float vS;varying float vOn;
      void main(){vec3 p=position;float k=smoothstep(aH-.05,aH+.02,rise);vH=aH;vS=aSeed;vOn=k;
        float cap=max(0.,(aH-.72)/.28);p.xz*=1.+spread*cap*1.5;p.y+=spread*cap*.18;
        p.x+=sin(t*1.7+aSeed*40.)*.05*(.4+aH);p.z+=cos(t*1.3+aSeed*31.)*.05*(.4+aH);p.y+=sin(t*1.1+aSeed*25.)*.03;
        vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
        gl_PointSize=min(260.,size*(.65+aSeed*.8)*(.55+.9*aH)*(.4+.6*k)*projectionMatrix[1][1]*px*.5/max(.1,-mv.z));}`,
    fragmentShader: `uniform float cool,on;uniform vec3 hot,ash;varying float vH;varying float vS;varying float vOn;
      void main(){float d=length(gl_PointCoord-.5)*2.;if(d>1.)discard;float a=smoothstep(1.,.15,d);
        float heat=clamp(1.-vH*1.15-cool*.9+(vS-.5)*.25,0.,1.);
        vec3 c=mix(ash*(.55+.45*vS),hot*1.5,heat);c+=vec3(1.,.75,.35)*pow(heat,3.)*.6;
        gl_FragColor=vec4(c,a*.62*on*vOn);}` }));
  pts.frustumCulled = false;
  const ringM = new THREE.MeshBasicMaterial({ color: col("#ffd9a8"), transparent: true, opacity: 0, depthWrite: false });
  const shock = new THREE.Mesh(new THREE.TorusGeometry(radius * 1.6, 0.03, 8, 96), ringM); shock.rotation.x = Math.PI / 2;
  const group = new THREE.Group(); group.add(pts, shock); U.px.value = 1920 * (ctx.k || 1);
  return { group, outline: [[0, 0, 0]], update: (get, time) => {
    U.t.value = time; U.rise.value = get("rise", 0); U.spread.value = get("spread", 0); U.cool.value = get("cool", 0); U.on.value = get("on", 1);
    const s = get("shock", 0); shock.scale.setScalar(1 + s * 5); ringM.opacity = s > 0 && s < 1 ? (1 - s) * 0.8 : 0;
    group.visible = U.on.value > 0.001 && (U.rise.value > 0.001 || s > 0);
  } };
}

// a segmented gauge: `segments` cells in a row, the first `value` of them lit (a fraction lights the last one partly)
function meter(ctx, { length = 4, segments = 8, thick = 0.3, color = "#ff8a3a", track = "#222c44" }) {
  const group = new THREE.Group(), cells = [], gap = 0.08, w = (length - gap * (segments - 1)) / segments;
  for (let i = 0; i < segments; i++) {
    const m = new THREE.MeshStandardMaterial({ color: col(track), roughness: 0.35, metalness: 0.3, emissive: col(color), emissiveIntensity: 0 });
    const c = new THREE.Mesh(new THREE.BoxGeometry(w, thick, thick * 0.8), m); c.position.x = -length / 2 + w / 2 + i * (w + gap); group.add(c); cells.push(m);
  }
  return { group, update: (get) => {
    const on = get("on", 1), v = get("value", 0);
    cells.forEach((m, i) => { const f = Math.max(0, Math.min(1, v - i)); m.emissiveIntensity = f * 0.9; m.color.set(track).lerp(col(color), f); m.toneMapped = f < 0.5; });   // a lit cell shows its real colour (tone mapping turned it khaki)
    group.scale.setScalar(Math.max(1e-6, on)); group.visible = on > 0.001;
  } };
}

export const BLOCKS = { room, disc, field, wave, sphere, dust, plume, meter };

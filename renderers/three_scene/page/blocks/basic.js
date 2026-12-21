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
function dust(ctx, { count = 500, spread = [14, 10, 14], color = "#9fb4d8", size = 0.025 }) {
  const R = ctx.rng(9), pos = [];
  for (let i = 0; i < count; i++) pos.push((R() - 0.5) * spread[0], (R() - 0.5) * spread[1], (R() - 0.5) * spread[2]);
  const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
  const group = new THREE.Points(g, new THREE.PointsMaterial({ color: col(color), size, transparent: true, opacity: 0.55, depthWrite: false }));
  return { group, backdrop: true, update: (get, time) => { group.position.y = Math.sin(time * 0.2) * 0.15; group.rotation.y = time * 0.01; } };
}

export const BLOCKS = { room, disc, field, wave, sphere, dust };

// cosmos: one true-scale world (unit = Sun radius) shared by every scene, so each scene can start exactly where the last one ended.
// Everything is a pure function of the frame and is driven by the scene's spoken-word marks:
//   params.cam  [[at, cx, cy, upx], ...]   camera: world point shown at screen (540, 720), world units per pixel (log-interpolated)
//   params.anim {track: [[at, value], ...]} row, glass, fill, dots, line, square, cube, jups, sun, bet, arc, pulse
//   params.text [{at, out?, px, py, size, text, n?, count?, sig?, decimals?, color?, spacing?, weight?, align?}]
//   params.markers [{at, out?, world: [x, y], label, side}]
// "at" = a mark name, "start", "end", a number of seconds, or "mark+0.3" / "mark-0.3".
// The camera is orthographic: screen = (540 + (x - cx) / upx, 720 - (y - cy) / upx), so scale is exact and layout can be checked.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { rng, smooth, lerp } from "/engine.js";

const SAFE_Y = 1270, CENTRE_Y = 720, Z = 2000;

const NOISE = `float h(vec3 p){p=fract(p*.3183099+.1);p*=17.;return fract(p.x*p.y*p.z*(p.x+p.y+p.z));}
float n(vec3 x){vec3 i=floor(x),f=fract(x);f=f*f*(3.-2.*f);return mix(mix(mix(h(i),h(i+vec3(1,0,0)),f.x),mix(h(i+vec3(0,1,0)),h(i+vec3(1,1,0)),f.x),f.y),mix(mix(h(i+vec3(0,0,1)),h(i+vec3(1,0,1)),f.x),mix(h(i+vec3(0,1,1)),h(i+vec3(1,1,1)),f.x),f.y),f.z);}
float fbm(vec3 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*n(p);p=p*2.03+vec3(1.7,9.2,3.1);a*=.5;}return s*1.03;}`;
const VERT = `varying vec3 p,nv;void main(){p=normalize(position);
 #ifdef USE_INSTANCING
  nv=normalize(normalMatrix*mat3(instanceMatrix)*normal); gl_Position=projectionMatrix*modelViewMatrix*instanceMatrix*vec4(position,1.);
 #else
  nv=normalize(normalMatrix*normal); gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
 #endif
}`;

const STARS = {   // dark, mid, hot, convection cells, exposure, corona colour, corona strength
  sun: ["0.62,0.17,0.01", "1.15,0.48,0.05", "1.45,0.95,0.34", 7, 0.82, "1.0,0.45,0.08", 0.5],
  arc: ["0.22,0.025,0.002", "0.80,0.14,0.006", "1.20,0.42,0.05", 5, 0.90, "1.0,0.22,0.02", 0.62],
  bet: ["0.10,0.006,0.002", "0.55,0.07,0.010", "1.15,0.34,0.06", 3, 0.92, "1.0,0.17,0.03", 0.72],
};

export function makeStar(world, kind, radius) {
  const [dark, mid, hot, cells, boost, glow, strength] = STARS[kind];
  const uniforms = { t: { value: 0 }, op: { value: 1 }, glass: { value: 0 }, dim: { value: 0 }, halo: { value: 1 } };
  const body = new THREE.Mesh(new THREE.SphereGeometry(1, 192, 128), new THREE.ShaderMaterial({
    uniforms, transparent: true, vertexShader: VERT,
    fragmentShader: NOISE + `uniform float t,op,glass,dim;varying vec3 p,nv;void main(){
      vec3 w=vec3(fbm(p*${cells}.+t),fbm(p*${cells}.+5.2),fbm(p*${cells}.+9.7));
      float big=fbm(p*${cells}.+w*2.2),fine=fbm(p*38.+w*3.);
      float g=clamp((big-.47)*2.6+.5+(fine-.47)*.9,0.,1.);
      vec3 c=mix(vec3(${dark}),vec3(${mid}),smoothstep(.08,.55,g));c=mix(c,vec3(${hot}),smoothstep(.55,.98,g));
      float mu=clamp(abs(normalize(nv).z),0.,1.);
      c*=.22+.78*pow(mu,.55); c+=vec3(${mid})*pow(1.-mu,3.)*.55;
      float a=mix(1.,.04+.9*pow(1.-mu,2.2),glass);
      gl_FragColor=vec4(c*${boost.toFixed(3)}*(1.-.55*dim),a*op);}` }));
  const halo = new THREE.Mesh(new THREE.PlaneGeometry(4.2, 4.2), new THREE.ShaderMaterial({
    uniforms, transparent: true, depthWrite: false, blending: THREE.AdditiveBlending,
    vertexShader: `varying vec2 u;void main(){u=uv*2.-1.;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: NOISE + `uniform float t,op,glass,dim,halo;varying vec2 u;void main(){float d=length(u)*2.1;if(d<.985)discard;float a=atan(u.y,u.x);
      float s=fbm(vec3(cos(a)*5.,sin(a)*5.,d*1.3+t));
      float f=exp(-(d-1.)*5.5)*(.55+.9*s)+exp(-(d-1.)*1.7)*.12;
      gl_FragColor=vec4(vec3(${glow})*f*${strength.toFixed(3)}*smoothstep(2.1,1.5,d)*op*(1.-.6*glass)*(1.-.4*dim)*halo,1.);}` }));
  const group = new THREE.Group(); group.add(halo, body); world.add(group);
  return { group, body, uniforms, radius, set(x, y, op, scale = 1) {
    group.position.set(x, y, 0); group.scale.setScalar(radius * scale); uniforms.op.value = op; group.visible = op > 0.001;
    body.material.depthWrite = op > 0.95 && uniforms.glass.value < 0.3;
  } };
}

// planets: lit from the upper left, with a thin atmosphere rim so they read against a bright star
export function planetMaterial(kind) {
  const paint = kind === "earth" ? `float h=fbm(p*2.6)*.65+fbm(p*9.)*.35; vec3 c=mix(vec3(.01,.06,.22),vec3(.03,.22,.55),smoothstep(.35,.5,h));
       c=mix(c,vec3(.05,.20,.05),smoothstep(.505,.53,h)); c=mix(c,vec3(.34,.24,.11),smoothstep(.57,.66,h));
       c=mix(c,vec3(.85,.9,.95),smoothstep(.78,.9,abs(p.y))); c=mix(c,vec3(.92),smoothstep(.52,.72,fbm(p*vec3(3.,6.,3.)+fbm(p*5.)))*.75);`
    : `float w=fbm(p*vec3(3.,9.,3.)); float b=sin(p.y*19.+w*3.2)*.5+.5; vec3 c=mix(vec3(.30,.15,.07),vec3(.78,.62,.43),smoothstep(.2,.8,b));
       c=mix(c,vec3(.88,.79,.63),smoothstep(.55,.75,fbm(p*vec3(2.,22.,2.))));
       vec2 s=vec2(atan(p.x,p.z)-.5,(p.y+.33)*2.6); c=mix(c,vec3(.55,.17,.06),smoothstep(.34,.18,length(s)));`;
  const rim = kind === "earth" ? "0.25,0.55,1.0" : "0.9,0.75,0.55";
  return new THREE.ShaderMaterial({ vertexShader: VERT, transparent: true, uniforms: { op: { value: 1 } },
    fragmentShader: NOISE + `uniform float op;varying vec3 p,nv;void main(){ ${paint}
      vec3 N=normalize(nv); float l=max(dot(N,normalize(vec3(-.55,.45,.7))),0.);
      c*=.07+1.15*l; c+=vec3(${rim})*pow(1.-clamp(N.z,0.,1.),2.5)*${kind === "earth" ? ".45" : ".9"};
      gl_FragColor=vec4(c,op);}` });
}

const SPACE_VERT = `attribute vec3 color;attribute float size;varying vec3 c;void main(){c=color;gl_PointSize=size;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`;
function starfield(seed) {
  const R = rng(seed), layers = [];
  for (const [num, size, op] of [[1700, 1.6, 0.5], [420, 2.6, 0.75], [70, 4.2, 1.0]]) {
    const P = [], C = [], S = [];
    for (let i = 0; i < num; i++) { P.push((R() - 0.5) * 1500, (R() - 0.5) * 2600, 0); const k = R(), b = (0.3 + 0.7 * R()) * op; C.push(b, b * (k < 0.3 ? 0.85 : 0.95), b * (k < 0.3 ? 0.68 : k > 0.7 ? 1.18 : 1)); S.push(size * (0.6 + 0.8 * R())); }
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(P, 3)); g.setAttribute("color", new THREE.Float32BufferAttribute(C, 3)); g.setAttribute("size", new THREE.Float32BufferAttribute(S, 1));
    layers.push(new THREE.Points(g, new THREE.ShaderMaterial({ vertexShader: SPACE_VERT, fragmentShader: `varying vec3 c;void main(){float d=length(gl_PointCoord-.5)*2.;gl_FragColor=vec4(c*smoothstep(1.,.2,d),1.);}`, transparent: true, blending: THREE.AdditiveBlending, depthWrite: false })));
  }
  return layers;
}

// Earths in bulk: every "many Earths" picture is made of the same lit globes, never flat dots or blocks
const PILE = 900, AXIS = 21, SPAN = 24;
function makeGlobes(world, seed) {
  const R = rng(seed), mat = planetMaterial("earth"), geo = new THREE.SphereGeometry(1, 28, 18);
  const mesh = (n) => { const m = new THREE.InstancedMesh(geo, mat, n); m.frustumCulled = false; m.visible = false; return m; };
  const spots = []; while (spots.length < PILE) { const v = [R() * 2 - 1, R() * 2 - 1, R() * 2 - 1]; if (v[0] * v[0] + v[1] * v[1] + v[2] * v[2] <= 1) spots.push(v.map((a) => a * 0.9)); }
  spots.sort((a, b) => a[1] - b[1]);                                                  // the Sun fills from the bottom up
  const pile = mesh(PILE), axes = mesh(AXIS * 3), span = mesh(SPAN), group = new THREE.Group();
  group.add(pile, axes); world.add(group, span);
  return { spots, pile, axes, span, group };
}

export function build(stage, scene) {
  const P = scene.params, W = scene.width, H = scene.height, k = W / 1080, dur = scene.duration_s;
  const renderer = stage.renderer; renderer.toneMappingExposure = 1.0; renderer.shadowMap.enabled = false;
  const marks = P.marks || {};
  const at = (a) => {
    if (typeof a === "number") return a;
    const m = /^([a-z0-9_]+)([+-][0-9.]+)?$/i.exec(a); if (!m) throw new Error("bad time " + a);
    const base = m[1] === "start" ? 0 : m[1] === "end" ? dur : marks[m[1]];
    if (base === undefined) throw new Error("unknown mark " + m[1]);
    return base + Number(m[2] || 0);
  };
  const track = (name, t, fallback) => {
    const keys = P.anim?.[name]; if (!keys) return fallback;
    const k2 = keys.map(([a, v]) => [at(a), v]);
    if (t <= k2[0][0]) return k2[0][1];
    for (let i = 1; i < k2.length; i++) if (t <= k2[i][0]) return lerp(k2[i - 1][1], k2[i][1], smooth((t - k2[i - 1][0]) / Math.max(1e-6, k2[i][0] - k2[i - 1][0])));
    return k2[k2.length - 1][1];
  };
  const cams = P.cam.map(([a, cx, cy, upx]) => [at(a), cx, cy, upx]);
  const camAt = (t) => {
    let i = 1; while (i < cams.length - 1 && t > cams[i][0]) i++;
    const a = cams[Math.max(0, i - 1)], b = cams[Math.min(i, cams.length - 1)];
    const u = a === b ? 1 : smooth((t - a[0]) / Math.max(1e-6, b[0] - a[0]));
    const upx = a[3] * Math.pow(b[3] / a[3], u), c = Math.abs(b[3] - a[3]) > 1e-9 * a[3] ? (upx - a[3]) / (b[3] - a[3]) : u;   // centre moves with the zoom, so nothing is left behind
    return { cx: lerp(a[1], b[1], c), cy: lerp(a[2], b[2], c), upx };
  };

  const world = new THREE.Scene(), space = new THREE.Scene(); space.background = new THREE.Color("#020203");
  const cam = new THREE.OrthographicCamera(-1, 1, 1, -1, Z - 1000, Z + 1000); cam.position.z = Z;
  const bgCam = new THREE.OrthographicCamera(-540, 540, 960, -960, -10, 10);
  const layers = starfield(P.seed ?? 7); layers.forEach((l) => space.add(l));

  const R = P.r, unit = R.sun;
  const rE = R.earth / unit, rJ = R.jupiter / unit, rA = R.arcturus / unit, rB = R.betelgeuse / unit;
  const W_ = { sun: [0, 0], arc: [0, P.arc_y ?? 40.4], bet: [0, P.bet_y ?? 880] };
  const sun = makeStar(world, "sun", 1), arc = makeStar(world, "arc", rA), bet = makeStar(world, "bet", rB);
  const globes = makeGlobes(world, 11);

  const rowN = Math.floor(unit / R.earth);                                            // whole Earths that fit across
  const earths = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 40, 28), planetMaterial("earth"), rowN); world.add(earths);
  const jups = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 64, 48), planetMaterial("jupiter"), 10); world.add(jups);
  earths.frustumCulled = jups.frustumCulled = false;
  const dummy = new THREE.Object3D();
  const sliver = new THREE.Mesh(new THREE.PlaneGeometry(1, 1), new THREE.MeshBasicMaterial({ color: new THREE.Color(1.6, 1.6, 1.6), transparent: true, depthTest: false })); world.add(sliver);

  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(space, bgCam));
  const main = new RenderPass(world, cam); main.clear = false; main.clearDepth = true; composer.addPass(main);
  composer.addPass(new UnrealBloomPass(new THREE.Vector2(W, H), 0.38, 0.6, 0.8));
  composer.addPass(new OutputPass());
  const film = new ShaderPass({ uniforms: { tDiffuse: { value: null }, f: { value: 0 } },
    vertexShader: `varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: `uniform sampler2D tDiffuse;uniform float f;varying vec2 u;void main(){vec2 d=u-.5;
      vec3 c=vec3(texture2D(tDiffuse,u+d*.0018).r,texture2D(tDiffuse,u).g,texture2D(tDiffuse,u-d*.0018).b);
      c*=1.-.5*smoothstep(.28,.78,length(d*vec2(1.,.75)));
      c+=(fract(sin(dot(u*vec2(1080.,1920.)+f,vec2(12.9898,78.233)))*43758.5453)-.5)*.026; gl_FragColor=vec4(c,1.);}` });
  composer.addPass(film);

  // ---- 2D finish: type and markers (same frame, crisp)
  const layer = document.createElement("div");
  layer.style.cssText = `position:absolute;left:0;top:0;width:1080px;height:1920px;transform:scale(${k});transform-origin:0 0;pointer-events:none;font-family:Bahnschrift,'Segoe UI',sans-serif`;
  document.body.appendChild(layer);
  const shadow = "0 4px 28px #000,0 0 10px #000,0 0 3px #000";
  const texts = (P.text || []).map((c) => {
    const e = document.createElement("div");
    const x = c.px ?? 540, align = c.align || "center";
    e.style.cssText = `position:absolute;white-space:nowrap;line-height:1;top:${c.py}px;font-size:${c.size}px;font-weight:${c.weight || 700};color:${c.color || "#fff"};letter-spacing:${c.spacing || 0}px;text-shadow:${shadow};` +
      (align === "center" ? `left:${x - 540}px;width:1080px;text-align:center` : `left:${x}px`);
    layer.appendChild(e); return { c, e };
  });
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg");
  svg.setAttribute("width", "1080"); svg.setAttribute("height", "1920"); svg.style.cssText = "position:absolute;left:0;top:0"; layer.appendChild(svg);
  const marks2 = (P.markers || []).map((c) => {
    const g = document.createElementNS(NS, "g");
    g.innerHTML = `<circle r="24" fill="none" stroke="#ffe7b0" stroke-width="3"/><path stroke="#ffe7b0" stroke-width="3"/><text fill="#ffe7b0" font-size="40" font-weight="700" letter-spacing="3" dominant-baseline="middle" style="filter:drop-shadow(0 0 6px #000) drop-shadow(0 2px 10px #000)">${c.label}</text><circle r="3" fill="#ffd27a"/>`;
    svg.appendChild(g); return { c, g };
  });
  const format = (c, t) => {
    if (c.n === undefined) return c.text;
    let v = c.n;
    if (c.count) { const [a, b] = c.count.map(at); v = c.n * smooth((t - a) / Math.max(1e-6, b - a)); }
    if (c.sig && v > 0) { const m = Math.pow(10, Math.floor(Math.log10(v)) - c.sig + 1); v = Math.round(v / m) * m; }
    return c.text.replaceAll("{n}", v.toLocaleString("en-US", { minimumFractionDigits: c.decimals || 0, maximumFractionDigits: c.decimals || 0 }));
  };
  const fade = (c, t) => { const a = at(c.at), b = c.out === undefined ? 1e9 : at(c.out); return Math.min(smooth((t - a + 0.04) / 0.22), smooth((b - t) / 0.2)); };

  let boxes = [];
  function update(t) {
    const { cx, cy, upx } = camAt(t);
    const drift = Math.sin(t * 0.7) * upx * 4;                                        // the frame is never completely still
    cam.left = cx + drift - 540 * upx; cam.right = cx + drift + 540 * upx; cam.top = cy + CENTRE_Y * upx; cam.bottom = cy - (1920 - CENTRE_Y) * upx; cam.updateProjectionMatrix();
    const X = (x) => 540 + (x - cx - drift) / upx, Y = (y) => CENTRE_Y - (y - cy) / upx;
    const global = t + (P.t0 || 0), zoom = Math.log10(upx);
    layers.forEach((l, i) => { const s = 1.25 - zoom * 0.02 * (i + 1); l.scale.setScalar(s); l.position.set(-global * (2 + 3 * i), global * (1 + i), 0); });
    film.uniforms.f.value = Math.floor(global * 24) % 997;

    const glass = track("glass", t, 0), pulse = 1 + track("pulse", t, 0) * 0.035 * Math.sin(global * 7);
    sun.uniforms.glass.value = glass; sun.uniforms.dim.value = track("dim", t, 0); sun.uniforms.t.value = global * 0.02; arc.uniforms.t.value = global * 0.012; bet.uniforms.t.value = global * 0.008;
    sun.set(0, 0, track("sun", t, 1)); const arcX = W_.arc[0] + track("arcx", t, 0); arc.set(arcX, W_.arc[1], track("arc", t, 0)); bet.set(W_.bet[0], W_.bet[1], track("bet", t, 0), pulse);
    for (const s of [sun, arc, bet]) s.uniforms.halo.value = 1 - 0.93 * smooth((s.radius / upx - 480) / 900);   // no flat wash when the camera is close to a giant
    sun.body.rotation.y = global * 0.05; arc.body.rotation.y = global * 0.03 + 1.1; bet.body.rotation.set(0.35, 0.6 + global * 0.015, 0.15);

    const row = track("row", t, 0), shown = row * (rowN + 4); earths.visible = row > 0.001;
    for (let i = 0; i < rowN; i++) {
      const pop = Math.min(1, Math.max(0, (shown - i) / 4)), r = rE * smooth(pop);
      dummy.position.set(-1 + rE * (2 * i + 1), (1 - smooth(pop)) * rE * 9, 1.05); dummy.scale.setScalar(Math.max(r, 1e-9)); dummy.rotation.set(0.3, global * 0.5 + i, 0); dummy.updateMatrix(); earths.setMatrixAt(i, dummy.matrix);
    }
    earths.instanceMatrix.needsUpdate = true; earths.material.uniforms.op.value = track("rowfade", t, 1);
    const jp = track("jups", t, 0) * 10; jups.visible = jp > 0.001;
    for (let i = 0; i < 10; i++) {
      const pop = smooth(Math.min(1, Math.max(0, jp - i)));
      dummy.position.set(-0.9 + 0.2 * i, (1 - pop) * 0.9, 1.2); dummy.scale.setScalar(Math.max(rJ * pop, 1e-9)); dummy.rotation.set(0.15, global * 0.3 + i * 0.7, 0.05); dummy.updateMatrix(); jups.setMatrixAt(i, dummy.matrix);
    }
    jups.instanceMatrix.needsUpdate = true; jups.material.uniforms.op.value = track("jupfade", t, 1);
    const sl = track("sliver", t, 0), over = unit / R.earth - rowN;                     // what is left over after the last whole Earth
    sliver.visible = sl > 0.001; sliver.material.opacity = sl;
    sliver.position.set(1 - over * rE, 0, 1.1); sliver.scale.set(2 * over * rE, 7 * rE, 1);

    const spin = global * 0.25, place = (mesh, i, x, y, z, r) => { dummy.position.set(x, y, z); dummy.scale.setScalar(Math.max(r, 1e-9)); dummy.rotation.set(0.3, spin + i * 0.9, 0); dummy.updateMatrix(); mesh.setMatrixAt(i, dummy.matrix); };
    const pile = track("pile", t, 0), fill = track("fill", t, 0); globes.pile.visible = pile > 0.001;
    if (globes.pile.visible) {
      globes.spots.forEach(([x, y, z], i) => { const drop = smooth((fill * 1.1 - i / PILE) / 0.1); place(globes.pile, i, x, y + (1 - drop) * 0.7, z, 0.085 * drop * pile * (0.85 + 0.3 * ((i * 7919) % 97) / 97)); });
      globes.pile.instanceMatrix.needsUpdate = true;
    }
    const ax = [track("ax", t, 0), track("ay", t, 0), track("az", t, 0)]; globes.axes.visible = ax[0] + ax[1] + ax[2] > 0.001;
    if (globes.axes.visible) {                                                        // width, height, depth: three rows of Earths through the Sun
      for (let a = 0; a < 3; a++) for (let i = 0; i < AXIS; i++) { const u = -0.92 + 1.84 * i / (AXIS - 1), p = [0, 0, 0]; p[a] = u;
        place(globes.axes, a * AXIS + i, ...p, a && i === (AXIS - 1) / 2 ? 0 : 0.047 * smooth(ax[a] * 1.6 - i / AXIS * 0.6)); }
      globes.axes.instanceMatrix.needsUpdate = true;
    }
    const turn = track("turn", t, 0); globes.group.rotation.set(0.5 * turn, -0.7 * turn - 0.08 * turn * Math.sin(global), 0);
    const span = track("span", t, 0); globes.span.visible = span > 0.001;              // a row of Earths drawn across Betelgeuse
    if (globes.span.visible) {
      const r = rB * pulse;
      for (let i = 0; i < SPAN; i++) place(globes.span, i, W_.bet[0] - r + 2 * r * (i + 0.5) / SPAN, W_.bet[1], r * 1.2, 9 * upx * smooth((span * 1.1 - i / SPAN) / 0.1));
      globes.span.instanceMatrix.needsUpdate = true;
    }

    composer.render();

    boxes = [];
    texts.forEach(({ c, e }) => {
      const o = fade(c, t); e.style.opacity = o; e.textContent = format(c, t);
      e.style.transform = `translateY(${(1 - o) * 26}px)`;
      if (o > 0.5) { const b = e.getBoundingClientRect(); boxes.push({ what: "text " + e.textContent, bottom: b.bottom / k }); }
    });
    marks2.forEach(({ c, g }) => {
      const o = fade(c, t), x = X(c.world[0]), y = Y(c.world[1]), left = c.side === "left";
      g.setAttribute("opacity", o); g.children[0].setAttribute("cx", x); g.children[0].setAttribute("cy", y);
      g.children[1].setAttribute("d", left ? `M${x - 24} ${y} H${x - 110}` : `M${x + 24} ${y} H${x + 110}`);
      g.children[2].setAttribute("x", left ? x - 124 : x + 124); g.children[2].setAttribute("y", y); g.children[2].setAttribute("text-anchor", left ? "end" : "start"); g.children[3].setAttribute("cx", x); g.children[3].setAttribute("cy", y); g.children[3].setAttribute("opacity", 1 / upx < 3 ? 1 : 0);
      if (o > 0.5) boxes.push({ what: "marker " + c.label, bottom: y + 24 });
    });
    // a body that fits in the frame is a subject: its lowest point must clear the captions
    const body = (what, x, y, r, op) => { const d = 2 * r / upx; if (op > 0.6 && d > 6 && d < 1000 && Math.abs(X(x) - 540) < 540 && Y(y) > 0 && Y(y) < 1920) boxes.push({ what, bottom: Y(y) + r / upx }); };
    body("sun", 0, 0, 1, track("sun", t, 1)); body("arcturus", arcX, W_.arc[1], rA, track("arc", t, 0)); body("betelgeuse", ...W_.bet, rB, track("bet", t, 0));
  }
  // words that start an event (a bare mark name in cam / anim / text / markers) but leave everything as it was
  const state = (t) => {
    const c = camAt(t), items = [...(P.text || []), ...(P.markers || [])];
    return [c.cx / c.upx / 100, c.cy / c.upx / 100, Math.log(c.upx), ...Object.keys(P.anim || {}).map((n) => track(n, t, 0) / (n === "arcx" ? 100 : 1)),
      ...items.map((x) => Math.max(0, fade(x, t))), ...items.filter((x) => x.count).map((x) => smooth((t - at(x.count[0])) / Math.max(1e-6, at(x.count[1]) - at(x.count[0]))))];
  };
  const quiet = () => {
    const refs = [...P.cam.map((k2) => k2[0]), ...Object.values(P.anim || {}).flatMap((v) => v.map((k2) => k2[0])), ...[...(P.text || []), ...(P.markers || [])].flatMap((x) => [x.at, x.out])];
    return Object.keys(marks).filter((m) => refs.includes(m)).filter((m) => { const a = state(marks[m] - 0.2), b = state(marks[m] + 0.5); return a.every((v, i) => Math.abs(v - b[i]) < 0.02); });
  };
  return { update, quiet, render: false, layout: () => boxes.filter((b) => b.bottom > SAFE_Y) };
}

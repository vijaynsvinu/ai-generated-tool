// Settings: WHERE a video happens. Sky, ground, weather and light, made in code, for any topic.
//   params.setting = {sky: "day"|"overcast"|"dusk"|"night"|"space", ground: "field"|"snow"|"sea"|"desert"|"rock"|"city"|"none",
//                     weather: "none"|"snow"|"rain"|"ash", flat?: radius of the flat middle where props stand (default 8), hills?: 0..3, mountains?: 0..30, sun?: [azimuth deg, elevation deg]}
//   animation tracks on the id "set": set.snow (0..1 snow cover on the ground), set.weather (0..1 how much falls), set.dim (0..1 sky darkened by smoke or ash), set.sunEl (sun elevation, degrees)
// Everything is a pure function of time. Sky and ground are backdrop: they may sit behind the captions; subjects may not.
import * as THREE from "three";
import { NOISE } from "/kit.js";

export const SKIES = {
  day:      { zenith: "#2a64c8", horizon: "#b9d3ee", sun: "#fff1d8", sunI: 2.4, el: 38, cloud: 0.35, hs: "#d4e6ff", hg: "#5a6648", hi: 1.0, fog: 0.010 },
  overcast: { zenith: "#5f6977", horizon: "#aab1ba", sun: "#e9edf3", sunI: 0.9, el: 35, cloud: 0.9, hs: "#c9cfd8", hg: "#4a4f55", hi: 1.15, fog: 0.018 },
  dusk:     { zenith: "#1d2a58", horizon: "#f0965a", sun: "#ffb072", sunI: 2.0, el: 7, cloud: 0.45, hs: "#9a96c4", hg: "#3a2c28", hi: 0.8, fog: 0.012 },
  night:    { zenith: "#03081a", horizon: "#1a2848", sun: "#aac4ff", sunI: 0.6, el: 35, cloud: 0.2, hs: "#3c4c7c", hg: "#0b0d14", hi: 0.6, fog: 0.008, stars: 1 },
  space:    { zenith: "#000000", horizon: "#02030a", sun: "#ffffff", sunI: 2.4, el: 20, cloud: 0, hs: "#2c3446", hg: "#000000", hi: 0.3, fog: 0, stars: 1 },
};
const GROUND = {
  field:  { a: "#3f6a26", b: "#6d8c34", c: "#24401a", rough: 0.95 },
  snow:   { a: "#eef3f9", b: "#dfe8f2", c: "#c9d6e6", rough: 0.6 },
  desert: { a: "#d6ae74", b: "#c39660", c: "#a87a48", rough: 0.95 },
  rock:   { a: "#6c645c", b: "#857a6e", c: "#46403a", rough: 0.9 },
  city:   { a: "#3c3f45", b: "#4a4d54", c: "#2c2e33", rough: 0.85 },
};
const WEATHER = { snow: { color: "#ffffff", size: 0.11, fall: 1.1, sway: 0.5 }, rain: { color: "#b9cbe0", size: 0.05, fall: 11, sway: 0.05 }, ash: { color: "#8d8780", size: 0.09, fall: 0.45, sway: 0.7 } };

// deterministic value noise in JS (the same numbers on every machine), for heights and patches
const h2 = (x, y) => { const s = Math.sin(x * 127.1 + y * 311.7) * 43758.5453; return s - Math.floor(s); };
const vn = (x, y) => { const i = Math.floor(x), j = Math.floor(y), f = x - i, g = y - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g);
  return (h2(i, j) * (1 - u) + h2(i + 1, j) * u) * (1 - v) + (h2(i, j + 1) * (1 - u) + h2(i + 1, j + 1) * u) * v; };
export const fbm2 = (x, y) => { let a = 0.5, s = 0; for (let k = 0; k < 5; k++) { s += a * vn(x, y); x = x * 2.03 + 1.7; y = y * 2.03 + 9.2; a *= 0.5; } return s; };

// a soft round sprite: every particle in the kit uses it (never square points)
export function roundSprite() {
  const c = document.createElement("canvas"); c.width = c.height = 64; const g = c.getContext("2d"), gr = g.createRadialGradient(32, 32, 0, 32, 32, 32);
  gr.addColorStop(0, "rgba(255,255,255,1)"); gr.addColorStop(0.45, "rgba(255,255,255,.55)"); gr.addColorStop(1, "rgba(255,255,255,0)");
  g.fillStyle = gr; g.fillRect(0, 0, 64, 64); return new THREE.CanvasTexture(c);
}

function skyMaterial(S) {
  return new THREE.ShaderMaterial({ side: THREE.BackSide, depthWrite: false, fog: false,
    uniforms: { zen: { value: new THREE.Color(S.zenith) }, hor: { value: new THREE.Color(S.horizon) }, sunC: { value: new THREE.Color(S.sun) }, sunD: { value: new THREE.Vector3(0, 1, 0) },
      cloud: { value: S.cloud }, stars: { value: S.stars || 0 }, dim: { value: 0 }, t: { value: 0 } },
    vertexShader: `varying vec3 d;void main(){d=normalize(position);vec4 p=projectionMatrix*modelViewMatrix*vec4(position,1.);gl_Position=p.xyww;}`,
    fragmentShader: NOISE + `uniform vec3 zen,hor,sunC,sunD;uniform float cloud,stars,dim,t;varying vec3 d;
      void main(){vec3 v=normalize(d);float h=v.y;vec3 c=mix(hor,zen,pow(clamp(h,0.,1.),.55));if(h<0.)c=hor*.75;
        float s=max(dot(v,normalize(sunD)),0.);c+=sunC*(pow(s,900.)*4.+pow(s,60.)*.35+pow(s,6.)*.08)*(1.-dim*.8);
        if(h>0.&&cloud>0.){vec2 q=v.xz/(h+.12)*1.4+vec2(t*.012,t*.004);float n=fbm(q*1.3)*.75+fbm(q*4.1)*.25;
          float a=smoothstep(.62-cloud*.42,.86-cloud*.3,n)*smoothstep(0.,.18,h);vec3 cc=mix(hor*.9,vec3(1.),.55+.45*pow(s,4.))*(1.-cloud*.25);c=mix(c,cc,a*.92);}
        if(stars>0.&&h>0.){vec3 g=floor(v*420.);float r=fract(sin(dot(g,vec3(12.9898,78.233,37.719)))*43758.5453);c+=vec3(step(.9985,r)*(.4+.6*fract(r*97.)))*stars*(1.-cloud);}
        float L=dot(c,vec3(.3,.59,.11));c=mix(c,vec3(L)*vec3(1.02,.94,.86),dim*.75)*(1.-dim*.45);
        gl_FragColor=vec4(c,1.);}` });
}

export function buildSetting(world, renderer, setting, rng) {
  const S = SKIES[setting.sky || "day"]; if (!S) throw new Error("unknown sky " + setting.sky);
  const flat = setting.flat ?? 8, hills = setting.hills ?? 1, mountains = setting.mountains ?? (setting.ground === "sea" ? 0 : 14);
  const [az0, el0] = setting.sun || [35, S.el];
  const groundY = (x, z) => {
    if (setting.ground === "sea" || !setting.ground || setting.ground === "none") return 0;
    const r = Math.hypot(x, z), far = Math.max(0, Math.min(1, (r - 70) / 80));
    return hills * 1.6 * (fbm2(x * 0.035 + 5, z * 0.035) - 0.5) * 2 * Math.min(1, Math.max(0, (r - flat) / (flat * 2.5))) + mountains * far * far * fbm2(x * 0.012, z * 0.012) * 1.6;
  };
  const group = new THREE.Group(); world.add(group);

  // sky dome, also the reflection map for metal and glass
  const skyMat = skyMaterial(S), dome = new THREE.Mesh(new THREE.SphereGeometry(900, 64, 32), skyMat); dome.frustumCulled = false; dome.renderOrder = -1; group.add(dome);
  const sunDir = (el, az = az0) => new THREE.Vector3(Math.cos(el * Math.PI / 180) * Math.sin(az * Math.PI / 180), Math.sin(el * Math.PI / 180), Math.cos(el * Math.PI / 180) * Math.cos(az * Math.PI / 180));
  skyMat.uniforms.sunD.value.copy(sunDir(el0));
  const envScene = new THREE.Scene(); envScene.add(new THREE.Mesh(new THREE.SphereGeometry(50, 32, 16), skyMaterial(S)));
  envScene.children[0].material.uniforms.sunD.value.copy(sunDir(el0));
  const pm = new THREE.PMREMGenerator(renderer); world.environment = pm.fromScene(envScene, 0.04).texture; pm.dispose();
  world.background = null; const exposure0 = renderer.toneMappingExposure;
  const fogCol = new THREE.Color(S.horizon); world.fog = S.fog ? new THREE.FogExp2(fogCol, S.fog) : null;

  // light that matches the sky
  const hemi = new THREE.HemisphereLight(new THREE.Color(S.hs), new THREE.Color(S.hg), S.hi); group.add(hemi);
  const sun = new THREE.DirectionalLight(new THREE.Color(S.sun), S.sunI); sun.castShadow = true;
  sun.shadow.mapSize.set(2048, 2048); sun.shadow.bias = -0.0004; sun.shadow.normalBias = 0.02; const sc = sun.shadow.camera; sc.left = -22; sc.right = 22; sc.top = 22; sc.bottom = -22; sc.near = 1; sc.far = 160;
  group.add(sun, sun.target);
  renderer.shadowMap.enabled = true; renderer.shadowMap.type = THREE.PCFSoftShadowMap;

  // ground
  let ground = null, colors = null, patch = null, base = null, snowCol = new THREE.Color("#e4ebf3"), lastSnow = -1, sea = null;
  if (setting.ground === "sea") {
    const g = new THREE.PlaneGeometry(600, 600, 300, 300).rotateX(-Math.PI / 2);
    sea = { g, base: Float32Array.from(g.attributes.position.array) };
    ground = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ color: new THREE.Color(S === SKIES.dusk ? "#14304a" : "#0f3550"), roughness: 0.12, metalness: 0.0, envMapIntensity: 1.2 }));
    ground.receiveShadow = true; group.add(ground);
  } else if (GROUND[setting.ground]) {
    const G = GROUND[setting.ground], g = new THREE.PlaneGeometry(600, 600, 260, 260).rotateX(-Math.PI / 2), p = g.attributes.position;
    const n = p.count, ca = new THREE.Color(G.a), cb = new THREE.Color(G.b), cc = new THREE.Color(G.c), tmp = new THREE.Color();
    base = new Float32Array(n * 3); patch = new Float32Array(n); colors = new Float32Array(n * 3);
    for (let i = 0; i < n; i++) {
      const x = p.getX(i), z = p.getZ(i); p.setY(i, groundY(x, z));
      const m = fbm2(x * 0.08, z * 0.08), q = fbm2(x * 0.5 + 40, z * 0.5);
      tmp.copy(ca).lerp(cb, m).lerp(cc, Math.max(0, q - 0.55) * 1.6);
      if (setting.ground === "field") { const row = 0.5 + 0.5 * Math.sin(x * 2.2 + Math.floor(fbm2(x * 0.03, z * 0.03) * 4) * 1.3); tmp.multiplyScalar(0.86 + 0.18 * row); }
      if (setting.ground === "city") { const gx = Math.abs(((x % 6) + 6) % 6 - 3), gz = Math.abs(((z % 6) + 6) % 6 - 3); if (Math.min(gx, gz) < 0.08) tmp.set("#8a8d93"); }
      base[i * 3] = tmp.r; base[i * 3 + 1] = tmp.g; base[i * 3 + 2] = tmp.b; patch[i] = fbm2(x * 0.22 + 7, z * 0.22);
    }
    g.computeVertexNormals(); colors.set(base); g.setAttribute("color", new THREE.Float32BufferAttribute(colors, 3));
    ground = new THREE.Mesh(g, new THREE.MeshStandardMaterial({ vertexColors: true, roughness: G.rough, metalness: 0 }));
    ground.receiveShadow = true; group.add(ground);
  }

  // weather: particles in a box that travels with the camera, so it never runs out
  let wx = null;
  if (setting.weather && setting.weather !== "none") {
    const W = WEATHER[setting.weather]; if (!W) throw new Error("unknown weather " + setting.weather);
    const R = rng(77), N = 2600, B = [26, 18, 26], pos = [];
    for (let i = 0; i < N; i++) pos.push(R() * B[0], R() * B[1], R() * B[2]);
    const g = new THREE.BufferGeometry(); g.setAttribute("position", new THREE.Float32BufferAttribute(pos, 3));
    const U = { t: { value: 0 }, cam: { value: new THREE.Vector3() }, box: { value: new THREE.Vector3(...B) }, fall: { value: W.fall }, sway: { value: W.sway }, amt: { value: 1 },
      size: { value: W.size }, px: { value: renderer.domElement.height }, c: { value: new THREE.Color(W.color) }, map: { value: roundSprite() } };
    const m = new THREE.ShaderMaterial({ uniforms: U, transparent: true, depthWrite: false,
      vertexShader: `uniform float t,fall,sway,size,px;uniform vec3 cam,box;varying float a;
        void main(){vec3 p=position;p.y-=fall*t;p.x+=sin(t*.8+position.z*3.)*sway;p.z+=cos(t*.6+position.x*2.)*sway*.6;
          p=mod(p-cam+box*.5,box)-box*.5+cam;vec4 mv=modelViewMatrix*vec4(p,1.);gl_Position=projectionMatrix*mv;
          float dz=-mv.z;a=smoothstep(.6,2.5,dz)*smoothstep(13.,8.,dz);gl_PointSize=min(48.,size*projectionMatrix[1][1]*px*.5/max(.2,dz));}`,
      fragmentShader: `uniform vec3 c;uniform sampler2D map;uniform float amt;varying float a;void main(){vec4 s=texture2D(map,gl_PointCoord);if(s.a<.02)discard;gl_FragColor=vec4(c,s.a*a*amt*.9);}` });
    const pts = new THREE.Points(g, m); pts.frustumCulled = false; group.add(pts); wx = U;
  }

  return {
    groundY, sun, hemi,
    update(get, time, camera) {
      dome.position.copy(camera.position);
      const dim = get("dim", 0), el = get("sunEl", el0), sd = sunDir(el);
      skyMat.uniforms.t.value = time; skyMat.uniforms.dim.value = dim; skyMat.uniforms.sunD.value.copy(sd);
      sun.position.copy(sd).multiplyScalar(60); sun.intensity = S.sunI * (1 - dim * 0.7) * Math.min(1, Math.max(0.15, el / 12)); hemi.intensity = S.hi * (1 - dim * 0.55);
      // dimming must darken the WHOLE picture (ground, buildings, crops), not only the sky: the reflections and the exposure drop too
      world.environmentIntensity = 1 - dim * 0.75; renderer.toneMappingExposure = exposure0 * (1 - dim * 0.3);
      if (world.fog) { world.fog.color.set(S.horizon); const L = (world.fog.color.r + world.fog.color.g + world.fog.color.b) / 3; world.fog.color.lerp(new THREE.Color(L, L * 0.95, L * 0.9), dim * 0.75).multiplyScalar(1 - dim * 0.45); }
      if (wx) { wx.t.value = time; wx.cam.value.copy(camera.position); wx.amt.value = get("weather", 1); }
      if (colors) {
        const snow = get("snow", setting.ground === "snow" ? 1 : 0);
        if (Math.abs(snow - lastSnow) > 0.002) {
          lastSnow = snow; const c = ground.geometry.attributes.color;
          for (let i = 0; i < patch.length; i++) { const k = Math.min(1, Math.max(0, (snow * 1.35 - patch[i] * 0.5) / 0.25));
            c.array[i * 3] = base[i * 3] + (snowCol.r - base[i * 3]) * k; c.array[i * 3 + 1] = base[i * 3 + 1] + (snowCol.g - base[i * 3 + 1]) * k; c.array[i * 3 + 2] = base[i * 3 + 2] + (snowCol.b - base[i * 3 + 2]) * k; }
          c.needsUpdate = true;
        }
      }
      if (sea) { const a = sea.g.attributes.position.array, b = sea.base;
        for (let i = 0; i < a.length; i += 3) { const x = b[i], z = b[i + 2]; a[i + 1] = 0.12 * Math.sin(x * 0.35 + time * 1.3) + 0.08 * Math.sin(z * 0.5 - time * 1.1 + x * 0.2) + 0.04 * Math.sin((x + z) * 1.3 + time * 2.1); }
        sea.g.attributes.position.needsUpdate = true; sea.g.computeVertexNormals(); }
    },
  };
}

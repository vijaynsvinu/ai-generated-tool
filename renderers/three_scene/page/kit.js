// kit: everything a cinematic film needs that is not about its topic. One film file per topic lives in page/films/<name>.js and exports build(kit).
// Screen space: x 0..1080, y 0..1920 (down), z toward the viewer. Pure function of the frame, driven by the scene's spoken-word marks.
//   params.anim {track: [[at, value], ...]}   the film reads them with kit.track(name, t, fallback)
//   params.text [{at, out?, py, size, text, n?, count?, sig?, decimals?, color?, spacing?, weight?, px?, align?}]
//   "at" = a mark name, "start", "end", seconds, or "mark+0.3" / "mark-0.3"
// Gates used by the renderer: quiet() = words that start an event but change nothing; layout() = subjects or labels below y=1270.
import * as THREE from "three";
import { EffectComposer } from "three/addons/postprocessing/EffectComposer.js";
import { RenderPass } from "three/addons/postprocessing/RenderPass.js";
import { UnrealBloomPass } from "three/addons/postprocessing/UnrealBloomPass.js";
import { OutputPass } from "three/addons/postprocessing/OutputPass.js";
import { ShaderPass } from "three/addons/postprocessing/ShaderPass.js";
import { rng, smooth, lerp } from "/engine.js";

export const SAFE_Y = 1270;
export const NOISE = `float hsh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
float vn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(hsh(i),hsh(i+vec2(1,0)),f.x),mix(hsh(i+vec2(0,1)),hsh(i+vec2(1,1)),f.x),f.y);}
float fbm(vec2 p){float a=.5,s=0.;for(int i=0;i<5;i++){s+=a*vn(p);p=p*2.03+vec2(1.7,9.2);a*=.5;}return s;}`;

export function createKit(stage, scene, opts = {}) {
  const P = scene.params, k = scene.width / 1080, dur = scene.duration_s, marks = P.marks || {};
  const renderer = stage.renderer; renderer.toneMappingExposure = 1.0; renderer.shadowMap.enabled = false;
  const at = (a) => {
    if (typeof a === "number") return a;
    const m = /^([A-Za-z0-9_]+?)([+-][0-9.]+)?$/.exec(a); if (!m) throw new Error("bad time " + a);
    const base = m[1] === "start" ? 0 : m[1] === "end" ? dur : marks[m[1]];
    if (base === undefined) throw new Error("unknown mark " + m[1]);
    return base + Number(m[2] || 0);
  };
  const track = (name, t, fallback = 0) => {
    const keys = P.anim?.[name]; if (!keys) return fallback;
    const v = keys.map(([a, x]) => [at(a), x]);
    if (t <= v[0][0]) return v[0][1];
    for (let i = 1; i < v.length; i++) if (t <= v[i][0]) return lerp(v[i - 1][1], v[i][1], smooth((t - v[i - 1][0]) / Math.max(1e-6, v[i][0] - v[i - 1][0])));
    return v[v.length - 1][1];
  };

  const world = new THREE.Scene(); world.background = new THREE.Color("#020308");
  const camera = opts.camera || new THREE.OrthographicCamera(0, 1080, 1920, 0, -4000, 4000);      // films place things with at2(x, y): y grows downward on screen
  const at2 = (obj, x, y, z = 0) => { obj.position.set(x, 1920 - y, z); return obj; };

  const composer = new EffectComposer(renderer);
  composer.addPass(new RenderPass(world, camera));
  composer.addPass(new UnrealBloomPass(new THREE.Vector2(scene.width, scene.height), 0.32, 0.55, 0.82));
  composer.addPass(new OutputPass());
  const film = new ShaderPass({ uniforms: { tDiffuse: { value: null }, f: { value: 0 }, shade: { value: opts.shade || 0 } },
    vertexShader: `varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: `uniform sampler2D tDiffuse;uniform float f,shade;varying vec2 u;void main(){vec2 d=u-.5;
      vec3 c=vec3(texture2D(tDiffuse,u+d*.0018).r,texture2D(tDiffuse,u).g,texture2D(tDiffuse,u-d*.0018).b);
      c*=1.-.45*smoothstep(.3,.8,length(d*vec2(1.,.75)));
      float L=dot(c,vec3(.299,.587,.114)), band=smoothstep(.58,.30,u.y);   // the caption area (centre y=1345) and below
      c*=1.-band*shade*(.75+.45*smoothstep(.3,.9,L));                 // a soft, even veil, a little darker on bright snow or cloud; never a slab with an edge (review 2026-12-22)
      c+=(fract(sin(dot(u*vec2(1080.,1920.)+f,vec2(12.9898,78.233)))*43758.5453)-.5)*.022; gl_FragColor=vec4(c,1.);}` });
  composer.addPass(film);

  // ---- crisp 2D finish: type and thin guide lines in the same frame
  const layer = document.createElement("div");
  layer.style.cssText = `position:absolute;left:0;top:0;width:1080px;height:1920px;transform:scale(${k});transform-origin:0 0;pointer-events:none;font-family:Bahnschrift,'Segoe UI',sans-serif`;
  document.body.appendChild(layer);
  const NS = "http://www.w3.org/2000/svg", svg = document.createElementNS(NS, "svg");
  svg.setAttribute("width", "1080"); svg.setAttribute("height", "1920"); svg.style.cssText = "position:absolute;left:0;top:0"; layer.appendChild(svg);
  const shape = (tag, attrs = {}) => { const e = document.createElementNS(NS, tag); for (const [a, v] of Object.entries(attrs)) e.setAttribute(a, v); svg.appendChild(e); return e; };
  const shadow = "0 4px 28px #000,0 0 10px #000,0 0 3px #000";
  const texts = (P.text || []).map((c) => {
    const e = document.createElement("div"), x = c.px ?? 540, centre = (c.align || "center") === "center";
    e.style.cssText = `position:absolute;white-space:nowrap;line-height:1;top:${c.py}px;font-size:${c.size}px;font-weight:${c.weight || 700};color:${c.color || "#fff"};letter-spacing:${c.spacing || 0}px;text-shadow:${shadow};` +
      (centre ? `left:${x - 540}px;width:1080px;text-align:center` : `left:${x}px`);
    layer.appendChild(e); return { c, e };
  });
  const format = (c, t) => {
    if (c.n === undefined) return c.text;
    let v = c.n;
    if (c.count) { const [a, b] = c.count.map(at); v = c.n * smooth((t - a) / Math.max(1e-6, b - a)); }
    if (c.sig && v > 0) { const m = Math.pow(10, Math.floor(Math.log10(v)) - c.sig + 1); v = Math.round(v / m) * m; }
    return c.text.replaceAll("{n}", v.toLocaleString("en-US", { minimumFractionDigits: c.decimals || 0, maximumFractionDigits: c.decimals || 0 }));
  };
  const fade = (c, t) => Math.max(0, Math.min(smooth((t - at(c.at) + 0.04) / 0.22), c.out === undefined ? 1 : smooth((at(c.out) - t) / 0.2)));

  return {
    THREE, scene, params: P, renderer, world, camera, at2, track, at, marks, shape, rng, smooth, lerp, dur,
    // film = {update(t, global), subjects?() -> [{what, bottom}]}
    finish(filmApi) {
      let boxes = [];
      const update = (t) => {
        const global = t + (P.t0 || 0);
        filmApi.update(t, global);
        film.uniforms.f.value = Math.floor(global * 24) % 997;
        composer.render();
        boxes = [...(filmApi.subjects?.() || [])];
        for (const { c, e } of texts) {
          const o = fade(c, t); e.style.opacity = o; e.textContent = format(c, t); e.style.transform = `translateY(${(1 - o) * 26}px)`;
          if (o > 0.5) boxes.push({ what: "text " + e.textContent, bottom: e.getBoundingClientRect().bottom / (scene.width / 1080) });
        }
      };
      const state = (t) => [...(filmApi.state?.(t) || []), ...Object.keys(P.anim || {}).map((n) => track(n, t)), ...(P.text || []).map((c) => fade(c, t)),
        ...(P.text || []).filter((c) => c.count).map((c) => smooth((t - at(c.count[0])) / Math.max(1e-6, at(c.count[1]) - at(c.count[0]))))];
      const quiet = () => {
        const refs = [...(filmApi.refs?.() || []), ...Object.values(P.anim || {}).flatMap((v) => v.map((x) => x[0])), ...(P.text || []).flatMap((c) => [c.at, c.out])];
        return Object.keys(marks).filter((m) => refs.includes(m)).filter((m) => { const a = state(marks[m] - 0.2), b = state(marks[m] + 0.5); return a.every((v, i) => Math.abs(v - b[i]) < 0.02); });
      };
      return { update, quiet, render: false, layout: () => boxes.filter((b) => b.bottom > SAFE_Y) };
    },
  };
}

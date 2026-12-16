// Procedural planet textures for 3D scenes: seeded value-noise, no images, no clock. Each texture is built once (memo) and is
// identical on every render. Sun: granulation + sunspots + limb darkening via shading. Earth: oceans, continents, ice. Clouds: alpha noise.
import * as THREE from "three";
import { rand } from "../three-core/stage";

const noise2 = (seed: number, size = 64) => {
  const r = rand(seed), g = new Float32Array(size * size).map(() => r());
  const at = (x: number, y: number) => g[((y % size + size) % size) * size + ((x % size + size) % size)];
  return (u: number, v: number) => {                      // u, v in 0..1, wraps horizontally and vertically
    const x = u * size, y = v * size, x0 = Math.floor(x), y0 = Math.floor(y), fx = x - x0, fy = y - y0;
    const sx = fx * fx * (3 - 2 * fx), sy = fy * fy * (3 - 2 * fy);
    return (at(x0, y0) * (1 - sx) + at(x0 + 1, y0) * sx) * (1 - sy) + (at(x0, y0 + 1) * (1 - sx) + at(x0 + 1, y0 + 1) * sx) * sy;
  };
};
const fbm = (n: (u: number, v: number) => number, u: number, v: number, oct = 5) => {
  let a = 0.5, s = 0, f = 1; for (let i = 0; i < oct; i++) { s += a * n((u * f) % 1, (v * f) % 1); a *= 0.5; f *= 2; } return s;
};
const canvas = (w: number, h: number, paint: (x: number, y: number) => [number, number, number, number]) => {
  const c = document.createElement("canvas"); c.width = w; c.height = h; const g = c.getContext("2d")!, img = g.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) { const [r, gg, b, a] = paint(x / w, y / h), i = (y * w + x) * 4; img.data[i] = r; img.data[i + 1] = gg; img.data[i + 2] = b; img.data[i + 3] = a; }
  g.putImageData(img, 0, 0); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; t.wrapS = THREE.RepeatWrapping; t.anisotropy = 4; return t;
};
const mix = (a: number[], b: number[], t: number) => a.map((v, i) => v + (b[i] - v) * t);

export const sunTexture = (seed = 11) => {
  const big = noise2(seed, 16), cells = noise2(seed + 1, 48), fine = noise2(seed + 2, 96), spots = noise2(seed + 3, 8);
  return canvas(1024, 512, (u, v) => {
    const gran = 0.55 * fbm(cells, u, v, 3) + 0.45 * fine(u, v), flow = fbm(big, u, v, 4);
    let t = Math.min(1, Math.max(0, 0.30 + gran * 0.9 + (flow - 0.5) * 0.35));
    let c = mix(mix([214, 74, 8], [255, 150, 28], Math.min(1, t * 1.6)), [255, 226, 130], Math.max(0, t - 0.55) * 2.2);
    const sp = spots(u * 2 % 1, v * 2 % 1); const lat = Math.abs(v - 0.5);
    if (sp > 0.78 && lat < 0.22) c = mix(c, [70, 22, 4], Math.min(1, (sp - 0.78) * 9));     // a few sunspots near the equator
    return [c[0], c[1], c[2], 255];
  });
};

export const earthTexture = (seed = 5) => {
  const land = noise2(seed, 8), detail = noise2(seed + 1, 32), moist = noise2(seed + 2, 6);
  return canvas(1024, 512, (u, v) => {
    const h = 0.62 * fbm(land, u, v, 5) + 0.38 * fbm(detail, u, v, 4), lat = Math.abs(v - 0.5) * 2;
    if (lat > 0.88 - fbm(detail, u, v, 3) * 0.1) return [236, 244, 250, 255];                       // polar ice
    if (h < 0.50) { const d = Math.min(1, (0.50 - h) * 5); const c = mix([38, 110, 190], [8, 36, 98], d); return [c[0], c[1], c[2], 255]; }
    const dry = moist(u, v) * 0.6 + lat * 0.5; const e = Math.min(1, (h - 0.50) * 4);
    const c = dry > 0.62 ? mix([196, 170, 110], [150, 120, 80], e) : mix([70, 140, 60], [34, 92, 44], e);
    return [c[0], c[1], c[2], 255];
  });
};

export const cloudTexture = (seed = 21) => {
  const n = noise2(seed, 10), d = noise2(seed + 1, 40);
  return canvas(1024, 512, (u, v) => { const c = 0.65 * fbm(n, u, v, 5) + 0.35 * fbm(d, u, v, 3); const a = Math.min(1, Math.max(0, (c - 0.50) * 4.2)); return [255, 255, 255, Math.round(a * 235)]; });
};

/** A smooth radial glow (corona / atmosphere) as a billboard sprite: additive, no hard bands. */
export const glowSprite = (color: string, scale: number, opacity = 1, power = 2.2) => {
  const c = document.createElement("canvas"); c.width = c.height = 512; const g = c.getContext("2d")!, grd = g.createRadialGradient(256, 256, 0, 256, 256, 256);
  for (let i = 0; i <= 8; i++) { const t = i / 8; grd.addColorStop(t, `rgba(255,255,255,${Math.pow(1 - t, power).toFixed(4)})`); }
  g.fillStyle = grd; g.fillRect(0, 0, 512, 512); const tex = new THREE.CanvasTexture(c);
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: tex, color, transparent: true, opacity, blending: THREE.AdditiveBlending, depthWrite: false }));
  s.scale.set(scale, scale, 1); return s;
};

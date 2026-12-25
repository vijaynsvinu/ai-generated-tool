// A dartboard and the things drawn on it. The board face lies in the XY plane, faces +z, radius R = the outer double wire.
// Every frame is a pure function of the animation values and time. Sizes that stand for numbers come in as "fact:" world params.
const R = 1.5, TAU = Math.PI * 2;
const clamp = (x, a = 0, b = 1) => Math.max(a, Math.min(b, x));
const lg = Math.log10;

function std(T, color, rough = 0.8, metal = 0, glow = 0) {
  return new T.MeshStandardMaterial({ color, roughness: rough, metalness: metal, emissive: new T.Color(color), emissiveIntensity: glow });
}
function add(T, group, geo, mat, x = 0, y = 0, z = 0) { const m = new T.Mesh(geo, mat); m.position.set(x, y, z); group.add(m); return m; }
const noShadow = (g) => g.traverse((m) => { if (m.isMesh) m.castShadow = false; });

// a short word or digit drawn in code, always facing the camera
function label(T, text, size, color = "#ffffff") {
  const c = document.createElement("canvas"); c.width = c.height = 128;
  const g = c.getContext("2d");
  g.font = "bold 96px Bahnschrift, 'Segoe UI', sans-serif"; g.textAlign = "center"; g.textBaseline = "middle";
  g.lineWidth = 14; g.strokeStyle = "#05060a"; g.strokeText(text, 64, 68); g.fillStyle = color; g.fillText(text, 64, 68);
  const map = new T.CanvasTexture(c); map.colorSpace = T.SRGBColorSpace;
  const s = new T.Sprite(new T.SpriteMaterial({ map, depthTest: false, transparent: true }));
  s.scale.set(size, size, 1); s.renderOrder = 5; return s;
}

export const PROPS = {
  // The board. Anim: zoom and shrink are STAGES (0 whole board, 1 bull, 2 dot, 3 hair, beyond: towards a point);
  // ring = target visible; flood = filled area from the centre; bright = the filled board lights up; pa, pb = two equal patches.
  // macro: a close-up where the board overfills the frame on purpose, so it may run behind the captions.
  board(ctx, { bull = 12.7, dot = 1, hair = 0.1, a = [-0.66, 0.34], b = [0.52, -0.52], patch = 0.24, macro = false }) {
    const { THREE: T } = ctx, group = new T.Group();
    const U = {
      uMag: { value: 1 }, uGrow: { value: 1 }, uTarget: { value: 0 }, uRing: { value: 0 }, uFlood: { value: 0 }, uBright: { value: 0 },
      uPa: { value: new T.Vector4(a[0] / R, a[1] / R, patch / R, 0) }, uPb: { value: new T.Vector4(b[0] / R, b[1] / R, patch / R, 0) },
    };
    const face = new T.MeshStandardMaterial({ color: "#ffffff", roughness: 0.92, metalness: 0 });
    face.onBeforeCompile = (sh) => {
      Object.assign(sh.uniforms, U);
      sh.vertexShader = "uniform float uGrow; varying vec2 vB;\n" + sh.vertexShader.replace("#include <begin_vertex>", "#include <begin_vertex>\n vB = position.xy / 1.5 * uGrow;");
      sh.fragmentShader = `varying vec2 vB; uniform float uMag,uTarget,uRing,uFlood,uBright; uniform vec4 uPa,uPb; vec3 bGlow;
        float bh(vec2 p){return fract(sin(dot(p,vec2(127.1,311.7)))*43758.5453);}
        float bn(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(bh(i),bh(i+vec2(1,0)),f.x),mix(bh(i+vec2(0,1)),bh(i+vec2(1,1)),f.x),f.y);}
        float line(float d,float w){return 1.-smoothstep(w,w+max(fwidth(d),1e-5),abs(d));}
        ` + sh.fragmentShader.replace("#include <color_fragment>", `#include <color_fragment>
        {
          float rr = length(vB);                      // 0..1 on the disc
          float mm = rr * 170. / uMag;                // distance from the centre on the real board
          float ang = atan(vB.x, vB.y) / 6.2831853 * 20. + .5;
          float odd = mod(floor(ang), 2.);
          vec3 black = vec3(.014,.013,.012), cream = vec3(.56,.44,.24), red = vec3(.42,.018,.016), green = vec3(.006,.17,.055);
          vec3 c = mix(black, cream, odd);
          if ((mm > 99. && mm < 107.) || mm > 162.) c = mix(red, green, odd);
          if (mm < 15.9) c = green;
          if (mm < 6.35) c = red;
          float px = 170. / uMag;                     // millimetres per disc radius
          float w = max(line(mm-6.35,.3), line(mm-15.9,.3));
          w = max(w, max(line(mm-99.,.45), line(mm-107.,.45)));
          w = max(w, line(mm-162.,.45));
          float fa = fract(ang), spoke = min(fa, 1.-fa) * 6.2831853 / 20. * mm;
          if (mm > 15.9) w = max(w, 1.-smoothstep(.3, .3 + px*.004, spoke));
          c = mix(c, vec3(.42,.43,.45), w);
          // fibres that stay the same size on screen at every zoom
          float L = log2(uMag), k = floor(L), f = L - k, s = exp2(-f);
          float n = mix(bn(vB*vec2(70.,26.)*s + k*7.), bn(vB*vec2(140.,52.)*s + (k+1.)*7.), f);
          float n2 = mix(bn(vB.yx*vec2(58.,22.)*s + k*13.), bn(vB.yx*vec2(116.,44.)*s + (k+1.)*13.), f);
          c *= .62 + .42*n + .34*n2;
          bGlow = vec3(0.);
          vec3 gold = vec3(1.,.52,.06);
          // two patches of exactly the same size
          for (int i = 0; i < 2; i++) {
            vec4 P = i == 0 ? uPa : uPb; float d = length(vB - P.xy);
            if (P.w > 0.) { float inside = 1.-smoothstep(P.z-.004, P.z+.004, d); c = mix(c, gold*.5, inside*P.w*.75); bGlow += gold*(inside*.22 + line(d-P.z,.008)*1.3)*P.w; }
          }
          // the filled area
          if (uFlood > 0.) { float inside = 1.-smoothstep(uFlood-.006, uFlood+.006, rr); c = mix(c, gold*.55, inside*.45); bGlow += gold*(inside*(.09+.04*uBright) + line(rr-uFlood,.008)*1.2 + line(rr-uFlood,.025)*1.8*uBright); }
          // the target circle, at true size for its diameter and the zoom
          if (uRing > 0.) {
            float alive = smoothstep(0., .012, uTarget), d = rr - uTarget;
            float inside = 1.-smoothstep(uTarget-.004, uTarget+.004, rr);
            c = mix(c, gold*.6, inside*.45*uRing*alive);
            bGlow += gold*(line(d,.008)*2. + inside*.1)*uRing*alive;
          }
          diffuseColor.rgb = c;
        }`).replace("#include <emissivemap_fragment>", "#include <emissivemap_fragment>\n totalEmissiveRadiance += bGlow + diffuseColor.rgb * .2;");
    };
    const disc = add(T, group, new T.CircleGeometry(R, 180), face, 0, 0, 0.001);
    const body = add(T, group, new T.CylinderGeometry(R + 0.03, R + 0.03, 0.14, 96).rotateX(Math.PI / 2), std(T, "#2a1a10", 0.8), 0, 0, -0.075);
    const wire = add(T, group, new T.TorusGeometry(R + 0.01, 0.032, 12, 180), std(T, "#8f949c", 0.35, 0.8), 0, 0, 0);
    const stops = [lg(2 * 170), lg(bull), lg(dot), lg(hair)];
    const mags = [0, lg(0.3 * 340 / bull),lg(0.3 * 340 / dot), lg(0.2 * 340 / hair)];
    const along = (list, s, step) => (s >= 3 ? list[3] + (s - 3) * step : list[Math.floor(s)] + (list[Math.floor(s) + 1] - list[Math.floor(s)]) * (s - Math.floor(s)));
    return { group, backdrop: macro, update: (get) => {
      const z = Math.max(0, get("zoom", 0)), s = Math.max(0, get("shrink", 0));
      const mag = Math.pow(10, along(mags, z, 0.7));
      // zooming in, the board itself swells past the frame, so its rim does not read as a plate on the easel
      const grow = Math.min(2.2, mag); U.uGrow.value = grow; disc.scale.set(grow, grow, 1); body.scale.set(grow, grow, 1); wire.scale.set(grow, grow, 1);
      body.visible = wire.visible = mag <= 2.2;
      U.uMag.value = mag; U.uTarget.value = Math.pow(10, along(stops, s, -1.6)) * mag / 340;
      U.uRing.value = get("ring", 0); U.uFlood.value = get("flood", 0); U.uBright.value = get("bright", 0);
      U.uPa.value.w = get("pa", 0); U.uPb.value.w = get("pb", 0);
    } };
  },

  // the easel a board stands on: scenery, it may run down behind the captions
  stand(ctx, { top = 0.7, width = 1.1 }) {
    const { THREE: T } = ctx, group = new T.Group(), wood = std(T, "#5a3a22", 0.85);
    for (const [x, z] of [[-width, 0.15], [width, 0.15], [0, -1.0]]) {
      const from = new T.Vector3(x, 0, z), to = new T.Vector3(x * 0.35, top + 0.2, -0.2), d = to.clone().sub(from);
      const leg = add(T, group, new T.CylinderGeometry(0.055, 0.075, d.length(), 12), wood);
      leg.position.copy(from).addScaledVector(d, 0.5); leg.quaternion.setFromUnitVectors(new T.Vector3(0, 1, 0), d.normalize());
    }
    add(T, group, new T.BoxGeometry(width * 1.2, 0.1, 0.16), wood, 0, top * 0.72, -0.12);
    return { group, backdrop: true, update: (get) => { group.visible = get("on", 1) > 0.5; } };
  },

  // a dart with its tip at the object's position. dir points from tip to tail. Anim: fly (0 away .. 1 stuck), on, ideal (the tip becomes a point of light)
  dart(ctx, { dir = [0.5, 0.42, 0.75], dist = 3, color = "#d8322c" }) {
    const { THREE: T } = ctx, group = new T.Group(), body = new T.Group(); group.add(body);
    const d = new T.Vector3(...dir).normalize(); body.quaternion.setFromUnitVectors(new T.Vector3(0, 0, 1), d);
    const steel = std(T, "#d8dde4", 0.22, 0.9, 0.08), brass = std(T, "#c99a45", 0.3, 0.85, 0.06), dark = std(T, "#22252c", 0.5, 0.5);
    const along = (geo) => geo.rotateX(Math.PI / 2);
    add(T, body, new T.ConeGeometry(0.022, 0.34, 24).rotateX(-Math.PI / 2), steel, 0, 0, 0.17);
    add(T, body, along(new T.CylinderGeometry(0.07, 0.045, 0.14, 28)), brass, 0, 0, 0.4);
    add(T, body, along(new T.CylinderGeometry(0.07, 0.07, 0.36, 28)), brass, 0, 0, 0.65);
    for (let i = 0; i < 7; i++) add(T, body, new T.TorusGeometry(0.071, 0.008, 8, 28), dark, 0, 0, 0.51 + i * 0.047);
    add(T, body, along(new T.CylinderGeometry(0.026, 0.04, 0.42, 20)), dark, 0, 0, 1.04);
    const s = new T.Shape(); s.moveTo(1.08, 0.02); s.lineTo(1.28, 0.25); s.lineTo(1.52, 0.23); s.lineTo(1.44, 0.02);
    const fin = new T.ExtrudeGeometry(s, { depth: 0.008, bevelEnabled: false }).rotateY(-Math.PI / 2);   // shape x -> local z
    const mat = std(T, color, 0.55, 0.1, 0.3); mat.side = T.DoubleSide;
    for (let i = 0; i < 4; i++) add(T, body, fin, mat, 0, 0, 0).rotation.z = i * Math.PI / 2 + 0.4;
    const tip = new T.Group(); group.add(tip);
    add(T, tip, new T.SphereGeometry(0.035, 24, 16), std(T, "#ffe08a", 0.4, 0, 2.6));
    const halo = add(T, tip, new T.TorusGeometry(0.11, 0.006, 8, 64), std(T, "#ffd45a", 0.4, 0, 2));
    return { group, update: (get, time) => {
      const f = get("fly", 1), on = get("on", 1), ideal = get("ideal", 0);
      group.visible = on > 0.01;
      body.position.copy(d).multiplyScalar((1 - f) * dist); body.scale.setScalar(Math.max(0.001, on));
      tip.position.copy(body.position); tip.visible = ideal > 0.01; tip.scale.setScalar(Math.max(0.001, ideal));
      halo.scale.setScalar(1 + 0.18 * Math.sin(time * 3));
      noShadow(tip);
    } };
  },

  // a glowing marker: a point with a ring that snaps in around it. Anim: on, ringOn, size (of the ring: towards 0 it closes on the point)
  mark(ctx, { radius = 0.17, color = "#ffd45a" }) {
    const { THREE: T } = ctx, group = new T.Group();
    const dot = add(T, group, new T.SphereGeometry(0.038, 24, 16), std(T, color, 0.4, 0, 2.4));
    const ring = add(T, group, new T.TorusGeometry(radius, 0.016, 12, 96), std(T, color, 0.4, 0, 1.8), 0, 0, 0.02);
    ring.material.transparent = true;
    return { group, update: (get, time) => {
      const on = get("on", 0), r = get("ringOn", 0), size = get("size", 1);
      dot.visible = on > 0.01; dot.scale.setScalar(Math.max(0.001, on));
      // a hidden ring still counts in the framing box, so it is shrunk away, not only hidden
      ring.visible = r > 0.01; ring.material.opacity = r;
      ring.scale.setScalar(r > 0.01 ? Math.max(0.001, (1 + (1 - r) * 3) * size * (1 + 0.06 * Math.sin(time * 4))) : 0.001);
      noShadow(group);
    } };
  },

  // a digit or short tag floating in the scene. Anim: on
  tag(ctx, { text = "0", size = 0.4, color = "#ffe08a" }) {
    const { THREE: T } = ctx, group = new T.Group(), s = label(T, String(text), size, color); group.add(s);
    return { group, update: (get, time) => {
      const on = get("on", 0); group.visible = on > 0.01; const k = size * (0.4 + 0.6 * on) * (1 + 0.05 * Math.sin(time * 3));
      s.scale.set(k, k, 1); s.material.opacity = on;
    } };
  },

  // random throws: spread evenly BY AREA over the board. Anim: n (0..1 of them have landed)
  hits(ctx, { count = 260, seed = 11 }) {
    const { THREE: T } = ctx, group = new T.Group(), rnd = ctx.rng(seed);
    const mesh = new T.InstancedMesh(new T.SphereGeometry(0.021, 10, 8), std(T, "#fff0c0", 0.4, 0, 1.5), count), m = new T.Matrix4();
    for (let i = 0; i < count; i++) { const r = R * 0.98 * Math.sqrt(rnd()), a = rnd() * TAU; m.makeTranslation(r * Math.cos(a), r * Math.sin(a), 0.03); mesh.setMatrixAt(i, m); }
    group.add(mesh);
    return { group, update: (get) => { const n = Math.round(clamp(get("n", 0)) * count); mesh.count = n; group.visible = n > 0; mesh.castShadow = false; } };
  },

  // chosen points on the board, each with a tag. tags: "index" (1, 2, 3 ...) or "value" (the same value on each). Anim: n (how many), tagged (0..1)
  points(ctx, { first = [], count = 14, seed = 5, tags = "index", value = 0, size = 0.27 }) {
    const { THREE: T } = ctx, group = new T.Group(), rnd = ctx.rng(seed), at = [...first];
    for (let tries = 0; at.length < count && tries < 4000; tries++) {
      const r = R * 0.85 * Math.sqrt(rnd()), a = rnd() * TAU, p = [r * Math.cos(a), r * Math.sin(a)];
      if (at.every((q) => Math.hypot(q[0] - p[0], q[1] - p[1]) > 0.34)) at.push(p);
    }
    const mat = std(T, "#ffd45a", 0.4, 0, 2.2), geo = new T.SphereGeometry(0.045, 16, 12);
    const items = at.map(([x, y], i) => {
      const g = new T.Group(); g.position.set(x, y, 0.05); add(T, g, geo, mat);
      const s = label(T, tags === "index" ? String(i + 1) : String(value), size); s.position.set(0.02, 0.17, 0.12); g.add(s);
      group.add(g); return { g, s };
    });
    return { group, update: (get, time) => {
      const n = get("n", 0), tg = get("tagged", 1);
      items.forEach(({ g, s }, i) => {
        const k = clamp(n - i); g.visible = k > 0.01; g.scale.setScalar(Math.max(0.001, k * (1 + 0.08 * Math.sin(time * 3 + i))));
        s.visible = tg > 0.01; s.material.opacity = tg;
      });
      noShadow(group);
    } };
  },

  // a single hair, lying beside the target at the same width. Anim: on
  hair(ctx, { radius = 0.3, off = 0.72 }) {
    const { THREE: T } = ctx, group = new T.Group(), inner = new T.Group(); group.add(inner);
    const curve = new T.CatmullRomCurve3([[-0.18, -2.1, 0], [0.04, -0.7, 0.04], [-0.02, 0.6, 0.02], [0.2, 2.1, 0]].map((p) => new T.Vector3(...p)));
    add(T, inner, new T.TubeGeometry(curve, 120, radius, 32, false), std(T, "#8a5a30", 0.45, 0.15, 0.12));
    const scaleMat = std(T, "#b98552", 0.5, 0.1, 0.15), up = new T.Vector3(0, 0, 1);
    for (let i = 1; i < 16; i++) {                                                   // the overlapping cuticle edges of a real hair
      const u = i / 16, ring = add(T, inner, new T.TorusGeometry(radius * 1.005, 0.009, 8, 48), scaleMat);
      ring.position.copy(curve.getPointAt(u)); ring.quaternion.setFromUnitVectors(up, curve.getTangentAt(u)); ring.rotateX(0.14 * (i % 2 ? 1 : -1));
    }
    for (const u of [0, 1]) add(T, inner, new T.SphereGeometry(radius, 32, 16), std(T, "#8a5a30", 0.45, 0.15, 0.12)).position.copy(curve.getPointAt(u));
    // anim k: 0..1 progress of the last zoom step; width and distance from the target grow with it, as the zoom does
    return { group, backdrop: true, update: (get) => { const on = get("on", 0), k = Math.pow(0.15, 1 - get("k", 1)); group.visible = on > 0.01; inner.scale.set(k, 1, k); inner.position.x = -off * (1 - k) + (1 - on) * 1.6; } };
  },

  // a wall of day tiles, and one single second inside one of them. Anim: n (0..1 of the days shown), sec
  calendar(ctx, { days = 134, cols = 10, pitch = 0.22 }) {
    const { THREE: T } = ctx, group = new T.Group(), rows = Math.ceil(days / cols), rnd = ctx.rng(3);
    const geo = new T.BoxGeometry(pitch * 0.86, pitch * 0.86, 0.08), head = new T.BoxGeometry(pitch * 0.86, pitch * 0.2, 0.09);
    const paper = std(T, "#d9ccb0", 0.75, 0, 0.12), band = std(T, "#a83a30", 0.6, 0, 0.2);
    const xy = (i) => [((i % cols) - (cols - 1) / 2) * pitch, ((rows - 1) / 2 - Math.floor(i / cols)) * pitch];
    const tiles = Array.from({ length: days }, (_, i) => {
      const g = new T.Group(), [x, y] = xy(i); g.position.set(x, y, (rnd() - 0.5) * 0.04);
      add(T, g, geo, paper); add(T, g, head, band, 0, pitch * 0.33, 0.005); group.add(g); return g;
    });
    const [sx, sy] = xy(Math.floor(days * 0.42) - 1);
    const speck = add(T, group, new T.SphereGeometry(0.014, 12, 8), std(T, "#35e0ff", 0.3, 0, 3), sx + 0.03, sy - 0.02, 0.09);
    const ring = add(T, group, new T.TorusGeometry(0.15, 0.022, 10, 64), std(T, "#35e0ff", 0.3, 0, 2.4), sx + 0.03, sy - 0.02, 0.12);
    return { group, update: (get, time) => {
      const n = get("n", 0) * (days + 6), sec = get("sec", 0);
      group.visible = n > 0.01;
      tiles.forEach((g, i) => { const k = clamp((n - i) / 6); g.visible = k > 0.01; g.scale.setScalar(Math.max(0.001, k)); });
      speck.visible = ring.visible = sec > 0.01;
      speck.scale.setScalar(Math.max(0.001, sec)); ring.material.transparent = true; ring.material.opacity = sec;
      ring.scale.setScalar(sec > 0.01 ? (1 + (1 - sec) * 8) * (1 + 0.08 * Math.sin(time * 5)) : 0.001);
      noShadow(ring);
    } };
  },

  // a close look at a dart tip coming down on a block of board fibre. blunt: a real tip with width. Anim: down, patch
  closetip(ctx, { blunt = true }) {
    const { THREE: T } = ctx, group = new T.Group(), rnd = ctx.rng(blunt ? 21 : 22), tip = new T.Group(); group.add(tip);
    add(T, group, new T.BoxGeometry(1.25, 0.34, 1.1), std(T, "#8a6c3c", 0.95), 0, -0.17, 0);
    const fibre = new T.CylinderGeometry(0.012, 0.012, 0.07, 5), fm = std(T, "#b89a62", 0.9);
    for (let i = 0; i < 380; i++) {
      const x = (rnd() - 0.5) * 1.2, z = (rnd() - 0.5) * 1.05; if (Math.hypot(x, z) < 0.2) continue;
      add(T, group, fibre, fm, x, 0.01, z).rotation.set((rnd() - 0.5) * 1.6, 0, (rnd() - 0.5) * 1.6);
    }
    const steel = std(T, "#d8dde4", 0.22, 0.9, 0.1), end = blunt ? 0.15 : 0;
    add(T, tip, new T.CylinderGeometry(0.21, end, 0.75, 40), steel, 0, 0.375, 0);
    add(T, tip, new T.CylinderGeometry(0.24, 0.24, 0.5, 40), std(T, "#c99a45", 0.3, 0.85, 0.08), 0, 1.0, 0);
    for (let i = 0; i < 6; i++) add(T, tip, new T.TorusGeometry(0.242, 0.016, 8, 48).rotateX(Math.PI / 2), std(T, "#22252c", 0.5, 0.5), 0, 0.82 + i * 0.075, 0);
    // shaft and flights, so it reads as a dart and not as a screw
    add(T, tip, new T.CylinderGeometry(0.07, 0.11, 0.45, 24), std(T, "#22252c", 0.5, 0.5), 0, 1.47, 0);
    const fs = new T.Shape(); fs.moveTo(0.02, 0); fs.lineTo(0.36, 0.22); fs.lineTo(0.33, 0.55); fs.lineTo(0.02, 0.45);
    const fin = new T.ExtrudeGeometry(fs, { depth: 0.012, bevelEnabled: false }), red = std(T, "#d8322c", 0.55, 0.1, 0.3); red.side = T.DoubleSide;
    for (let i = 0; i < 4; i++) add(T, tip, fin, red, 0, 1.45, 0).rotation.y = i * Math.PI / 2 + 0.4;
    const spot = add(T, group, blunt ? new T.CylinderGeometry(0.17, 0.17, 0.02, 48) : new T.SphereGeometry(0.035, 20, 14), std(T, "#ffb428", 0.4, 0, 2.2), 0, 0.02, 0);
    const ring = add(T, group, new T.TorusGeometry(blunt ? 0.24 : 0.14, 0.012, 10, 64).rotateX(Math.PI / 2), std(T, "#ffd45a", 0.4, 0, 2), 0, 0.05, 0);
    return { group, update: (get, time) => {
      const down = get("down", 0), p = get("patch", 0);
      tip.position.y = 0.05 + (1 - down) * 0.45+ Math.sin(time * 1.7) * 0.012 * (1 - down);
      spot.visible = ring.visible = p > 0.01; spot.scale.set(Math.max(0.001, p), 1, Math.max(0.001, p)); ring.material.transparent = true; ring.material.opacity = p;
      ring.scale.setScalar(p > 0.01 ? (1 + (1 - p) * 2) * (1 + 0.05 * Math.sin(time * 4)) : 0.001);
      noShadow(ring);
    } };
  },

  // a gold frame that draws itself around something (the model). Anim: on
  frame(ctx, { w = 1.55, h = 2.2 }) {
    const { THREE: T } = ctx, group = new T.Group(), gold = std(T, "#ffc23c", 0.35, 0.6, 1.1);
    const sides = [[0, h / 2, w, 0.05], [w / 2, 0, 0.05, h], [0, -h / 2, w, 0.05], [-w / 2, 0, 0.05, h]]
      .map(([x, y, sx, sy]) => add(T, group, new T.BoxGeometry(sx, sy, 0.05), gold, x, y, 0));
    return { group, update: (get) => {
      const on = get("on", 0); group.visible = on > 0.01;
      sides.forEach((m, i) => { const k = Math.max(0.001, clamp(on * 4 - i)); m.visible = on * 4 > i; if (i % 2) m.scale.y = k; else m.scale.x = k; });
      noShadow(group);
    } };
  },
};

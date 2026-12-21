// Film: rainbows and Alexander's dark band. Two places that dissolve into each other: the rain sky (angles from the point opposite the
// Sun, drawn to angle: screen radius = degrees x pixels per degree) and one glass raindrop with ray paths computed from Snell's law.
// Tracks: turn, shadow, p (first bow), s (second bow), glow, outer, band, guides, ruler, reach, zoom, drop, ray, x, bounces, fan, sparkle, spread
import { createKit, NOISE } from "/kit.js";

const N = { red: 1.331, green: 1.335, violet: 1.343 }, COL = { red: [1.0, 0.22, 0.14], green: [0.35, 1.0, 0.35], violet: [0.45, 0.35, 1.0] };

export function build(stage, scene) {
  const kit = createKit(stage, scene), { THREE, world, at2, track, params: P, smooth, lerp } = kit;
  const f = P.f, cy0 = 1180, ppd0 = 9.4;                                            // the point opposite the Sun; pixels per degree

  // ---------- the sky: everything in it is a function of the angle from the point opposite the Sun
  const sky = { t: { value: 0 }, cy: { value: cy0 }, cx: { value: 540 }, ppd: { value: ppd0 }, turn: { value: 1 }, shadow: { value: 0 }, p: { value: 0 }, s: { value: 0 },
    glow: { value: 0 }, outer: { value: 0 }, band: { value: 0 }, sparkle: { value: 0 }, dim: { value: 0 },
    A: { value: new THREE.Vector4(f.violet_in, f.red_out, f.red_in2, f.violet_out2) } };
  const skyMesh = at2(new THREE.Mesh(new THREE.PlaneGeometry(1080, 1920), new THREE.ShaderMaterial({ uniforms: sky, depthWrite: false,
    vertexShader: `varying vec2 q;void main(){q=vec2(uv.x*1080.,(1.-uv.y)*1920.);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: NOISE + `uniform float t,cy,cx,ppd,turn,shadow,p,s,glow,outer,band,sparkle,dim;uniform vec4 A;varying vec2 q;
    vec3 spec(float u){return clamp(vec3(smoothstep(.35,.75,u)+.35*(1.-smoothstep(0.,.25,u)),smoothstep(.1,.45,u)*(1.-smoothstep(.65,.92,u)),1.-smoothstep(.22,.52,u)),0.,1.);}
    float seg(vec2 p,vec2 a,vec2 b,float r){vec2 pa=p-a,ba=b-a;return length(pa-ba*clamp(dot(pa,ba)/dot(ba,ba),0.,1.))-r;}
    void main(){
      vec2 c=vec2(cx,cy); vec2 d=q-c; float a=length(d)/ppd;
      float pan=(1.-turn)*1500.; vec2 w=q+vec2(pan,0.);
      // storm sky lit from behind the viewer
      float h=clamp((cy-q.y)/1500.,0.,1.);
      vec3 col=mix(vec3(.060,.085,.120),vec3(.012,.020,.042),h);
      float cl=fbm(w*vec2(.0022,.0040)+vec2(t*.015,0.)+fbm(w*.0031)*1.4); col+=vec3(.050,.055,.068)*smoothstep(.38,.85,cl); col*=.82+.3*smoothstep(.2,.7,fbm(w*.0012+3.));
      // the Sun itself, seen only before the viewer turns round
      float sd=length(w-vec2(2040.,520.)); col+=vec3(1.6,.95,.40)*exp(-sd/95.)+vec3(.5,.24,.08)*exp(-sd/420.);
      // light returned by the rain, by angle
      float inner=(1.-smoothstep(A.x-.6,A.x+.2,a)); col+=glow*inner*vec3(.085,.105,.140)*(.55+.45*smoothstep(A.x-14.,A.x,a));
      col+=outer*smoothstep(A.w-.2,A.w+.8,a)*(1.-smoothstep(A.w+3.,A.w+16.,a))*vec3(.040,.048,.064);
      float u1=(a-A.x)/(A.y-A.x); float b1=smoothstep(-.35,.15,u1)*(1.-smoothstep(.85,1.25,u1));
      float u2=(a-A.z)/(A.w-A.z); float b2=smoothstep(-.3,.15,u2)*(1.-smoothstep(.85,1.2,u2));
      float patchy=.78+.45*fbm(w*.006+vec2(0.,t*.05));
      col+=spec(clamp(u1,0.,1.))*b1*p*.78*patchy;                 // violet inside, red outside
      col+=spec(clamp(1.-u2,0.,1.))*b2*s*.36*patchy;              // flipped, fainter
      float gap=smoothstep(A.y+.1,A.y+.9,a)*(1.-smoothstep(A.z-.9,A.z-.1,a)); col*=1.-.42*band*gap;
      // falling rain: streaks that flash in the colour their angle sends back
      vec2 g=vec2(w.x+w.y*.10,w.y-t*1500.); float id=floor(g.x/7.); float cell=floor(g.y/90.+hsh(vec2(id,1.))*9.);
      float streak=step(.90,hsh(vec2(id,cell)))*smoothstep(.5,.0,abs(fract(g.x/7.)-.5))*smoothstep(0.,.5,fract(g.y/90.+hsh(vec2(id,1.))*9.));
      vec3 back=vec3(.10,.13,.17)+glow*inner*vec3(.12,.15,.2)+spec(clamp(u1,0.,1.))*b1*p*1.2+spec(clamp(1.-u2,0.,1.))*b2*s*.7;
      col+=streak*back*(.45+.8*sparkle);
      vec2 gc=floor(q/26.); float tw=step(.955,hsh(gc))*pow(.5+.5*sin(t*5.+hsh(gc+7.)*40.),6.)*smoothstep(9.,0.,length(q-(gc+.5)*26.));
      col+=sparkle*tw*(spec(clamp(u1,0.,1.))*b1*6.+spec(clamp(1.-u2,0.,1.))*b2*4.+inner*vec3(.9,1.,1.2)+vec3(.05)*(1.-gap));
      // land in front, with the viewer's own shadow ending at the point opposite the Sun
      float ridge=cy-70.+(fbm(vec2(w.x*.004,2.))-.5)*130.+(fbm(vec2(w.x*.03,5.))-.5)*22.;
      if(q.y>ridge){ float depth=clamp((q.y-ridge)/600.,0.,1.);
        vec3 land=mix(vec3(.016,.026,.020),vec3(.003,.005,.004),depth)+vec3(.035,.030,.012)*fbm(q*vec2(.012,.05))*(1.-depth);
        vec2 o=q-c; o.y/=1.35; float head=length(o-vec2(0.,6.))-27.;                       // a person's long evening shadow, head first
        vec2 ax=vec2(abs(o.x),o.y);
        float torso=seg(ax,vec2(13.,58.),vec2(20.,190.),27.); float arm=seg(ax,vec2(36.,62.),vec2(72.,200.),12.); float leg=seg(ax,vec2(20.,200.),vec2(44.,520.),20.);
        float neck=seg(ax,vec2(0.,28.),vec2(0.,50.),11.);
        float sh=smoothstep(7.,-5.,min(min(head,neck),min(torso,min(arm,leg))))*shadow;
        land+=vec3(.070,.055,.022)*shadow*exp(-length(o)/300.)*(1.-sh); land*=1.-.93*sh;
        col=mix(col,land,smoothstep(0.,6.,q.y-ridge)); }
      col*=1.-.55*dim; gl_FragColor=vec4(col,1.);}` })), 540, 960, -900);
  world.add(skyMesh);

  // ---------- thin guides drawn on the sky: the two edges, the measured radius, the band's width
  const stroke = (w, colour, dash) => kit.shape("path", { fill: "none", stroke: colour, "stroke-width": w, "stroke-linecap": "round", ...(dash ? { "stroke-dasharray": dash } : {}) });
  const g1 = stroke(4, "#ffd9a0", "4 16"), g2 = stroke(4, "#9ec5ff", "4 16"), rad = stroke(6, "#ffffff"), br = stroke(7, "#ffffff");
  const tip = kit.shape("circle", { r: 13, fill: "#fff" }), pin = kit.shape("circle", { r: 34, fill: "none", stroke: "#ffe7b0", "stroke-width": 5 });
  const num = kit.shape("text", { fill: "#fff", "font-size": 62, "font-weight": 700, "text-anchor": "middle", style: "filter:drop-shadow(0 0 8px #000) drop-shadow(0 2px 14px #000)" });
  const rim = (cx, cy, r, half) => { const a0 = -Math.PI / 2 - half, a1 = -Math.PI / 2 + half;
    return half <= 0.01 ? "" : `M${cx + r * Math.cos(a0)} ${cy + r * Math.sin(a0)} A${r} ${r} 0 0 1 ${cx + r * Math.cos(a1)} ${cy + r * Math.sin(a1)}`; };

  // ---------- one raindrop
  const DX = 600, DY = 610, R = 265;
  const drop = new THREE.Group(); world.add(drop);
  const glass = new THREE.Mesh(new THREE.SphereGeometry(1, 128, 96), new THREE.ShaderMaterial({ transparent: true, depthWrite: false, uniforms: { op: { value: 0 }, t: { value: 0 } },
    vertexShader: `varying vec3 n;void main(){n=normalize(normalMatrix*normal);gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
    fragmentShader: NOISE + `uniform float op,t;varying vec3 n;void main(){vec3 N=normalize(n);float z=clamp(N.z,0.,1.);float fr=pow(1.-z,2.6);
      vec2 r=N.xy*(1.+.9*(1.-z)); vec3 inside=mix(vec3(.010,.022,.050),vec3(.10,.17,.28),smoothstep(-.9,.9,-r.y))+vec3(.09,.11,.13)*smoothstep(.45,.85,fbm(-r*2.4+t*.05));
      vec3 c=inside+fr*vec3(.55,.72,1.0)*.85; c+=vec3(1.5)*pow(max(dot(N,normalize(vec3(-.55,.62,.55))),0.),90.); c+=vec3(.5,.6,.8)*pow(max(dot(N,normalize(vec3(.5,-.68,.5))),0.),24.)*.5;
      gl_FragColor=vec4(c,(.55+.45*fr)*op);}` }));
  glass.scale.set(R, R, R); drop.add(glass); at2(drop, DX, DY, 0);

  // Descartes: a ray from the left meets the sphere at height x (radius 1), refracts, reflects `bounces` times, refracts out. y up.
  const refract = (d, n, eta) => { const c = -(d[0] * n[0] + d[1] * n[1]), k = 1 - eta * eta * (1 - c * c), m = eta * c - Math.sqrt(k); return [eta * d[0] + m * n[0], eta * d[1] + m * n[1]]; };
  const path = (x, idx, bounces) => {
    const y = Math.min(0.995, x) * (bounces === 2 ? -1 : 1);                          // twice-bounced light leaves downward when it enters low
    let p = [-Math.sqrt(1 - y * y), y], d = refract([1, 0], p, 1 / idx); const pts = [[-3.2, y], p];
    for (let i = 0; i <= bounces; i++) {
      const s = -2 * (p[0] * d[0] + p[1] * d[1]); p = [p[0] + s * d[0], p[1] + s * d[1]]; pts.push(p);
      if (i < bounces) { const dot = d[0] * p[0] + d[1] * p[1]; d = [d[0] - 2 * dot * p[0], d[1] - 2 * dot * p[1]]; }
    }
    const out = refract(d, [-p[0], -p[1]], idx); pts.push([p[0] + 3.4 * out[0], p[1] + 3.4 * out[1]]);
    return pts;
  };
  const MAXV = 8 * 6;
  const ribbon = () => {
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(new Float32Array(MAXV * 3), 3));
    geo.setAttribute("along", new THREE.BufferAttribute(new Float32Array(MAXV), 1));
    geo.setAttribute("side", new THREE.BufferAttribute(new Float32Array(MAXV), 1));
    const u = { col: { value: new THREE.Color() }, op: { value: 0 }, reveal: { value: 1 } };
    const mesh = new THREE.Mesh(geo, new THREE.ShaderMaterial({ uniforms: u, transparent: true, depthTest: false, depthWrite: false, blending: THREE.AdditiveBlending, side: THREE.DoubleSide,
      vertexShader: `attribute float along,side;varying float a,s;void main(){a=along;s=side;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);}`,
      fragmentShader: `uniform vec3 col;uniform float op,reveal;varying float a,s;void main(){if(a>reveal)discard;float core=exp(-s*s*14.),halo=exp(-s*s*2.6)*.35;
        float head=exp(-(reveal-a)*(reveal-a)*260.)*step(reveal,.995);gl_FragColor=vec4(col*(core+halo)*(1.+head*2.)*op,1.);}` }));
    mesh.frustumCulled = false; mesh.visible = false; drop.add(mesh); mesh.position.z = R * 1.2;
    return { mesh, u, set(pts, width, colour, op, reveal) {
      mesh.visible = op > 0.002; if (!mesh.visible) return;
      const P3 = geo.attributes.position.array, A = geo.attributes.along.array, S = geo.attributes.side.array;
      const len = pts.slice(1).map((p, i) => Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1])), total = len.reduce((a, b) => a + b, 0);
      P3.fill(0); let v = 0, run = 0;
      len.forEach((l, i) => {
        const a = pts[i], b = pts[i + 1], nx = -(b[1] - a[1]) / l * width, ny = (b[0] - a[0]) / l * width;
        for (const [end, sd] of [[0, -1], [1, -1], [1, 1], [0, -1], [1, 1], [0, 1]]) {
          const q = end ? b : a; P3[v * 3] = q[0] * R + nx * sd; P3[v * 3 + 1] = q[1] * R + ny * sd; A[v] = (run + end * l) / total; S[v] = sd; v++;
        }
        run += l;
      });
      geo.setDrawRange(0, v);
      for (const n of ["position", "along", "side"]) geo.attributes[n].needsUpdate = true;
      u.col.value.setRGB(...colour); u.op.value = op; u.reveal.value = reveal;
    } };
  };
  const main = [ribbon(), ribbon(), ribbon()], fan = Array.from({ length: 34 }, ribbon), incoming = ribbon();

  let subjects = [];
  function update(t, global) {
    const dz = track("drop", t), zoom = track("zoom", t), turn = track("turn", t, 1);
    const ppd = lerp(ppd0, ppd0 * 2.6, zoom), mid = (f.red_out + f.red_in2) / 2;
    const cy = lerp(cy0, 660 + mid * ppd0 * 2.6, zoom) , cx = 540 + Math.sin(global * 0.45) * 5;
    Object.assign(sky.t, { value: global }); sky.cy.value = cy; sky.cx.value = cx; sky.ppd.value = ppd * (1 + 0.006 * Math.sin(global * 0.6));
    for (const n of ["shadow", "p", "s", "glow", "outer", "band", "sparkle"]) sky[n].value = track(n, t);
    sky.turn.value = turn; sky.dim.value = dz * 0.75;

    const fade = 1 - dz, P1 = track("guides", t) * fade;
    g1.setAttribute("d", rim(cx, cy, f.red_out * ppd, 1.45 * Math.min(1, P1))); g2.setAttribute("d", rim(cx, cy, f.red_in2 * ppd, 1.45 * Math.min(1, P1)));
    g1.setAttribute("opacity", P1); g2.setAttribute("opacity", P1);
    const reach = track("reach", t), ro = track("ruler", t) * fade, ang = -Math.PI / 2 - 0.42;   // the radius measured outward, in degrees
    const rx = cx + reach * ppd * Math.cos(ang), ry = cy + reach * ppd * Math.sin(ang);
    rad.setAttribute("d", `M${cx} ${cy} L${rx} ${ry}`); rad.setAttribute("opacity", ro); tip.setAttribute("cx", rx); tip.setAttribute("cy", ry); tip.setAttribute("opacity", ro);
    num.setAttribute("x", rx - 20); num.setAttribute("y", ry - 34); num.setAttribute("opacity", ro * smooth((reach - 4) / 6)); num.textContent = Math.round(reach) + "\u00b0";
    const pn = track("shadow", t) * fade * track("pin", t, 1);
    pin.setAttribute("cx", cx); pin.setAttribute("cy", Math.min(cy, 1230) + 6); pin.setAttribute("opacity", pn * (cy < 1300 ? 1 : 0));
    const w = track("width", t) * fade, bx = cx + 190, top = cy - Math.sqrt(Math.max(0, (f.red_in2 * ppd) ** 2 - 190 ** 2)), bot = cy - Math.sqrt(Math.max(0, (f.red_out * ppd) ** 2 - 190 ** 2));
    br.setAttribute("d", `M${bx - 26} ${top} H${bx + 26} M${bx} ${top} V${lerp(top, bot, w)} M${bx - 26} ${lerp(top, bot, w)} H${bx + 26}`); br.setAttribute("opacity", Math.min(1, w * 3));

    drop.visible = dz > 0.002;
    const grow = 0.04 + 0.96 * smooth(dz);
    at2(drop, lerp(540, DX, smooth(dz)), lerp(cy - f.red_out * ppd, DY, smooth(dz)), 0); drop.scale.setScalar(grow);   // the drop grows out of the bow itself
    glass.material.uniforms.op.value = Math.min(1, dz * 1.6); glass.material.uniforms.t.value = global;
    const bounces = track("bounces", t, 1) > 1.5 ? 2 : 1, x = track("x", t, 0.86), ray = track("ray", t), fn = track("fan", t), spread = track("spread", t);
    const one = 1 - Math.min(1, spread);
    incoming.set([[-3.2, 0], [-3.2, 0]], 0, [0, 0, 0], 0, 1);
    main.forEach((m, i) => {
      const key = ["red", "green", "violet"][i];
      const colour = COL[key].map((c) => lerp(1.0, c, Math.min(1, spread)) * (spread < 0.02 ? (i === 1 ? 1 : 0) : 1));
      m.set(path(x, lerp(N.green, N[key], Math.min(1, spread)), bounces), 11, colour, dz * (ray > 0.001 ? 1 : 0) * (1 - 0.8 * Math.min(1, fn)) * (i === 1 || spread > 0.02 ? 1 : 0) * (1 - one * 0.0), ray);
    });
    fan.forEach((r, i) => {
      const fx = bounces === 2 ? 0.55 + 0.44 * (i / 33) : 0.08 + 0.91 * (i / 33);
      r.set(path(fx, N.red, bounces), 5, [1.0, 0.86, 0.62], dz * Math.max(0, Math.min(1, fn * 34 - i)) * 0.30, 1);
    });
    subjects = dz > 0.6 ? [{ what: "raindrop", bottom: DY + R * grow }] : [];
  }
  return kit.finish({ update, subjects: () => subjects });
}

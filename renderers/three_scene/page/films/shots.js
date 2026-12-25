// The generic cinematic director: a scene is data only, for any topic.
//   params.world  [{id, block, at?: [x,y,z], rot?: [x,y,z], subject?, ...block params}]   the same list in every scene = one continuous world
//   params.cam    [[at, [eye], [target], fov], ...]                                      camera keys tied to spoken words
//   params.anim   {"<id>.<prop>": [[at, value], ...]}
//   params.measures [{at, out?, a: [x,y,z], b: [x,y,z], label}]                          a dimension drawn between two points in the world
//   params.text   see kit.js
//   params.setting {sky, ground, weather, ...}   WHERE it happens (page/sets.js): lit sky, ground and weather. Old scenes without it use params.mood (dark space).
//   params.props   true -> also load the topic's own objects from topics/<id>/props3d.js (export const PROPS = {name: (ctx, params) => ({group, update})})
import * as THREE from "three";
import { createKit, NOISE } from "/kit.js";
import { BLOCKS } from "/blocks/basic.js";
import { buildSetting, roundSprite, fbm2 } from "/sets.js";
import { wanted as cutawayWanted, makeCutaway } from "/cutaway.js";

const MOODS = { ember: ["#06040a", "#ffd2a0", "#6f8dff"], deep: ["#02040c", "#cfe0ff", "#3fd0c0"], clean: ["#0a0f1c", "#ffffff", "#ffb060"] };

export async function build(stage, scene) {
  const P0 = scene.params, camera = new THREE.PerspectiveCamera(42, 1080 / 1920, 0.05, P0.setting ? 2000 : 200);
  camera.setViewOffset(1080, 1920, 0, 230, 1080, 1920);                 // the picture's centre sits at y=730, clear of the captions
  const kit = createKit(stage, scene, { camera, shade: P0.setting ? 0.42 : 0 }), P = kit.params, { world, renderer, lerp, smooth, at } = kit;
  const set = P.setting ? buildSetting(world, renderer, P.setting, kit.rng) : null;
  const ctx = { THREE, NOISE, rng: (s) => kit.rng(s), k: scene.width / 1080, groundY: set ? set.groundY : () => 0, sprite: roundSprite, fbm2 };
  const cast = (P.world || []).some((o) => o.block === "person") ? (await import("/characters.js")).CAST : {};   // stickman-25d only
  const LIB = { ...BLOCKS, ...cast, ...(P.props ? (await import("/props.js")).PROPS : {}) };
  if (!set) { const [bg, key, rim] = MOODS[P.mood || "deep"];
  world.background = new THREE.Color(bg); world.fog = new THREE.FogExp2(new THREE.Color(bg), 0.028);

  // an environment made in code, so metal and glass have something to reflect
  const env = new THREE.Scene(); env.background = new THREE.Color("#05060a");
  const card = (c, gain, pos, w, h) => { const m = new THREE.Mesh(new THREE.PlaneGeometry(w, h), new THREE.MeshBasicMaterial({ color: new THREE.Color(c).multiplyScalar(gain), side: THREE.DoubleSide })); m.position.set(...pos); m.lookAt(0, 0, 0); env.add(m); };
  card(key, 6, [-6, 5, 5], 6, 4); card(rim, 5, [7, 2, -4], 3, 7); card("#ffffff", 1.2, [0, 8, 0], 9, 9); card(rim, 1.6, [-7, 0, -5], 2, 8); card("#8a93a8", 0.5, [0, 0, 10], 12, 6);
  const pm = new THREE.PMREMGenerator(renderer); world.environment = pm.fromScene(env, 0.02).texture; pm.dispose();
  const sun = new THREE.DirectionalLight(new THREE.Color(key), 1.7); sun.position.set(-4, 6, 5); world.add(sun);
  const back = new THREE.DirectionalLight(new THREE.Color(rim), 1.4); back.position.set(5, 3, -5); world.add(back); }

  const objects = (P.world || []).map((o) => {
    if (!LIB[o.block]) throw new Error("unknown block " + o.block);
    const b = LIB[o.block](ctx, o), at0 = o.at || [0, 0, 0];
    b.group.position.set(at0[0], o.onGround && set ? set.groundY(at0[0], at0[2]) + at0[1] : at0[1], at0[2]); if (o.rot) b.group.rotation.set(...o.rot); if (o.scale) b.group.scale.setScalar(o.scale);
    if (set && !b.character) b.group.traverse((m) => { if (m.isMesh) { m.castShadow = true; m.receiveShadow = true; } });
    world.add(b.group); return { o, b };
  });

  const measures = (P.measures || []).map((m) => {
    const line = kit.shape("path", { stroke: "#fff", "stroke-width": 5, fill: "none", "stroke-linecap": "round" });
    const label = kit.shape("text", { fill: "#fff", "font-size": 62, "font-weight": 700, "text-anchor": "middle", style: "filter:drop-shadow(0 0 6px #000) drop-shadow(0 3px 14px #000)" });
    label.textContent = m.label; return { m, line, label };
  });

  const cams = P.cam.map(([a, eye, target, fov]) => ({ t: at(a), v: [...eye, ...target, fov || 42, 0] }));   // last value: upward shift in pixels, set by fit()
  const camAt = (t) => {
    let i = 0; while (i < cams.length - 1 && t > cams[i + 1].t) i++;
    const a = cams[i], b = cams[Math.min(i + 1, cams.length - 1)];
    const u = a === b ? 0 : smooth((t - a.t) / Math.max(1e-6, b.t - a.t));
    return a.v.map((x, k) => lerp(x, b.v[k], u));
  };
  const show = (c, t) => Math.max(0, Math.min(smooth((t - at(c.at) + 0.04) / 0.22), c.out === undefined ? 1 : smooth((at(c.out) - t) / 0.2)));
  const v = new THREE.Vector3();
  const px = (p) => { v.set(...p).project(camera); return [(v.x + 1) * 540, (1 - v.y) * 960]; };
  const boxes = [];
  // a character standing outside the picture (waiting for its shot) must not pull the camera back or count as hidden by captions
  const offstage = (b) => { if (!b.character) return false; const p = b.group.position, m = b.group.children[0].position.x, [x] = px([p.x + m, p.y + 1, p.z]); return x < -60 || x > 1140 || v.z > 1; };
  // how far down the screen an object reaches, with the camera as it is now
  const lowest = (o, b) => {
    let pts = b.outline?.map(([x, y, z]) => [x + b.group.position.x, y + b.group.position.y, z + b.group.position.z]);
    if (!pts) { const box = new THREE.Box3().setFromObject(b.group); pts = [];
      for (const x of [box.min.x, box.max.x]) for (const y of [box.min.y, box.max.y]) for (const z of [box.min.z, box.max.z]) pts.push([x, y, z]); }
    return Math.max(...pts.map((p) => px(p)[1]));
  };
  const aim = (c, sway = 0, bob = 0) => {
    camera.position.set(c[0] + sway, c[1] + bob, c[2]); camera.lookAt(c[3], c[4], c[5]); camera.fov = c[6];
    camera.setViewOffset(1080, 1920, 0, 230 + c[7], 1080, 1920); camera.updateProjectionMatrix(); camera.updateMatrixWorld();
  };
  let cut = null;                                                       // cutaway tools (3d-cutaway): only when a scene asks for them
  const pose = (t, global) => { cut?.undo(); for (const { o, b } of objects) b.update((prop, fallback) => kit.track(`${o.id}.${prop}`, t, o[prop] ?? fallback), global); cut?.apply(t); };
  if (cutawayWanted(P)) cut = makeCutaway({ objects, P, kit, renderer, px, show });
  // whatever a shot asks for, nothing may end up behind the captions: shift the picture up a little, then move the camera back
  const fit = () => { for (const key of cams) {
    pose(key.t, key.t + (P.t0 || 0));
    const low = () => { aim(key.v); objects.forEach(({ b }) => b.face?.(camera)); return Math.max(0, ...objects.filter(({ b }) => !b.backdrop && b.group.visible && !offstage(b)).map(({ o, b }) => lowest(o, b))); };
    key.v[7] = Math.max(0, Math.min(150, low() - 1235));
    for (let i = 0; i < 16 && low() > 1235; i++) for (const k of [0, 1, 2]) key.v[k] = key.v[k + 3] + (key.v[k] - key.v[k + 3]) * 1.03;
  } };

  function update(t, global) {
    const c = camAt(t), sway = Math.sin(global * 0.55) * 0.05;          // the frame is never completely still
    aim(c, sway, Math.sin(global * 0.4) * 0.03);
    boxes.length = 0; pose(t, global);
    for (const { b } of objects) b.face?.(camera);                      // flat characters turn to the camera
    if (set) set.update((prop, fallback) => kit.track(`set.${prop}`, t, fallback), global, camera);
    for (const { o, b } of objects) {
      if (!b.backdrop && b.group.visible && !offstage(b)) boxes.push({ what: o.id, bottom: lowest(o, b) });
    }
    for (const { m, line, label } of measures) {
      const o = show(m, t), [ax, ay] = px(m.a), [bx, by] = px(m.b), dx = bx - ax, dy = by - ay, n = Math.hypot(dx, dy) || 1, nx = -dy / n * 22, ny = dx / n * 22;
      const ex = lerp(ax, bx, o), ey = lerp(ay, by, o);
      line.setAttribute("d", `M${ax + nx} ${ay + ny}L${ax - nx} ${ay - ny}M${ax} ${ay}L${ex} ${ey}M${ex + nx} ${ey + ny}L${ex - nx} ${ey - ny}`);
      line.setAttribute("opacity", o); label.setAttribute("opacity", o);
      label.setAttribute("x", (ax + bx) / 2); label.setAttribute("y", Math.min(ay, by) - 46);
      if (o > 0.5) boxes.push({ what: "measure " + m.label, bottom: Math.max(ay, by) + 22 });
    }
    cut?.labels(t, boxes);
  }
  fit();
  return kit.finish({
    update, subjects: () => boxes,
    state: (t) => [...camAt(t).map((x, k) => (k === 6 ? x / 10 : k === 7 ? x / 100 : x)), ...(P.measures || []).map((m) => show(m, t)), ...(cut ? cut.state(t) : [])],
    refs: () => [...P.cam.map((k) => k[0]), ...(P.measures || []).flatMap((m) => [m.at, m.out]), ...(cut ? cut.refs() : [])],
  });
}

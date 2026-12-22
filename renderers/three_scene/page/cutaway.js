// Cutaway tools for the shots director (visual type 3d-cutaway). Switched on ONLY by these params, so other scenes never run this code.
//   world entry  cut: {normal: [x,y,z], cap: "#hex"}   anim "<id>.cut" 0..1: a cutting plane sweeps in from the side `normal` points to
//                                                      (0 = whole object, 1 = cut through its middle); the cut faces show as solid `cap` colour
//                explode: <distance>                   anim "<id>.explode" 0..1: the object's parts (its direct children) slide apart from its
//                                                      centre; a part may set userData.explode = [x,y,z] for its own direction, or 0 to stay
//                ghost: true                           anim "<id>.ghost" 0..1: parts marked userData.shell = true (or the whole object if none
//                                                      is marked) turn see-through, so what is inside shows
//   params.labels [{at, out?, id, part?, point?, text, side?: "left"|"right", py?}]   a name at the screen edge with a thin leader line to the
//                                                      part (a child of object `id` with that .name) or to a world point
import * as THREE from "three";

export const wanted = (P) => (P.labels || []).length > 0 || (P.world || []).some((o) => o.cut || o.explode || o.ghost);

export function makeCutaway({ objects, P, kit, renderer, px, show }) {
  renderer.localClippingEnabled = true;
  const byId = Object.fromEntries(objects.map(({ o, b }) => [o.id, b]));
  const tools = [];

  for (const { o, b } of objects) {
    if (!(o.cut || o.explode || o.ghost)) continue;
    const mats = [];                                   // own copies, so a cut or ghost never leaks to another object using the same material
    b.group.traverse((m) => { if (m.isMesh && m.material) { m.material = Array.isArray(m.material) ? m.material.map((x) => x.clone()) : m.material.clone(); mats.push(m); } });
    const tool = { o, b };

    if (o.cut) {
      b.group.updateMatrixWorld(true);
      const n = new THREE.Vector3(...(o.cut.normal || [0, 0, 1])).normalize(), box = new THREE.Box3().setFromObject(b.group);
      const c = box.getCenter(new THREE.Vector3()), size = box.getSize(new THREE.Vector3());
      const reach = Math.abs(n.x) * size.x / 2 + Math.abs(n.y) * size.y / 2 + Math.abs(n.z) * size.z / 2 + 0.01;
      const plane = new THREE.Plane(n.clone().negate(), 0), cap = o.cut.cap ? new THREE.Color(o.cut.cap) : null;
      const isShell = (m) => { let x = m; while (x && x !== b.group) { if (x.userData.shell) return true; x = x.parent; } return false; };
      for (const m of mats) {
        for (const x of [].concat(m.material)) { x.clippingPlanes = [plane]; x.clipShadows = true; }
        // the inside of each cut part, in that part's own colour (a little darker), so parts stay apart from each other; `cap` colours only the shell
        const own = [].concat(m.material)[0].color ? [].concat(m.material)[0].color.clone().multiplyScalar(0.72) : new THREE.Color("#888888");
        const inside = new THREE.Mesh(m.geometry, new THREE.MeshBasicMaterial({ color: m.userData.cap ? new THREE.Color(m.userData.cap) : (cap && isShell(m) ? cap : own), side: THREE.BackSide, clippingPlanes: [plane] }));
        inside.renderOrder = 1; inside.userData.inside = true; m.add(inside);
      }
      tool.cut = (k) => { plane.constant = n.dot(c) + reach * (1 - k); };   // keeps points with n.p <= constant
      tool.cut(0);
    }

    if (o.explode) {
      const g = new THREE.Box3().setFromObject(b.group).getCenter(new THREE.Vector3()), inv = b.group.matrixWorld.clone().invert(); g.applyMatrix4(inv);
      tool.parts = b.group.children.filter((p) => p.userData.explode !== 0).map((p) => {
        let d = p.userData.explode ? new THREE.Vector3(...p.userData.explode) : new THREE.Box3().setFromObject(p).getCenter(new THREE.Vector3()).applyMatrix4(inv).sub(g);
        if (d.lengthSq() < 1e-6) d = new THREE.Vector3(); else d.normalize();
        return { p, d, prev: new THREE.Vector3() };
      });
    }

    if (o.ghost) {
      const shells = mats.filter((m) => { let x = m; while (x && x !== b.group) { if (x.userData.shell) return true; x = x.parent; } return false; });
      tool.ghost = (shells.length ? shells : mats).flatMap((m) => [m, ...m.children.filter((c) => c.userData.inside)]);   // the cut insides fade with their part
      // transparent from the start (switching it on mid-film is not picked up without a recompile); only the opacity animates
      for (const m of tool.ghost) for (const x of [].concat(m.material)) { x.transparent = true; x.needsUpdate = true; }
    }
    tools.push(tool);
  }

  const labels = (P.labels || []).map((l) => {
    const line = kit.shape("path", { stroke: "#ffffff", "stroke-width": 3, fill: "none", opacity: 0 });
    const dot = kit.shape("circle", { r: 7, fill: "#ffffff", opacity: 0 });
    const text = kit.shape("text", { fill: "#ffffff", "font-size": 44, "font-weight": 700, "text-anchor": (l.side || "left") === "left" ? "start" : "end",
      style: "filter:drop-shadow(0 0 6px #000) drop-shadow(0 3px 12px #000)", opacity: 0 });
    text.textContent = l.text; return { l, line, dot, text };
  });
  const v = new THREE.Vector3(), box = new THREE.Box3();

  return {
    // parts are moved by an offset that is taken off again before the objects animate, so a prop's own animation is never overwritten
    undo() { for (const t of tools) for (const q of t.parts || []) q.p.position.sub(q.prev); },
    apply(t) {
      for (const t0 of tools) {
        const get = (prop) => kit.track(`${t0.o.id}.${prop}`, t, 0);
        if (t0.cut) t0.cut(Math.max(0, Math.min(1, get("cut"))));
        for (const q of t0.parts || []) { q.prev.copy(q.d).multiplyScalar(t0.o.explode * get("explode")); q.p.position.add(q.prev); }
        if (t0.ghost) { const g = Math.max(0, Math.min(1, get("ghost")));
          for (const m of t0.ghost) for (const x of [].concat(m.material)) { x.opacity = 1 - 0.85 * g; x.depthWrite = g < 0.5; } }
      }
    },
    labels(t, boxes) {
      for (const { l, line, dot, text } of labels) {
        const o = show(l, t), b = byId[l.id];
        let p = l.point;
        if (!p && b) { const part = l.part ? b.group.getObjectByName(l.part) : b.group; if (part) { box.setFromObject(part); box.getCenter(v); p = [v.x, v.y, v.z]; } }
        if (!p) continue;
        const [ax, ay] = px(p), left = (l.side || "left") === "left", ty = l.py ?? Math.max(300, Math.min(1150, ay)), tx = left ? 60 : 1020;
        const w = text.getComputedTextLength ? text.getComputedTextLength() : l.text.length * 24, ex = left ? tx + w + 16 : tx - w - 16;
        text.setAttribute("x", tx); text.setAttribute("y", ty); line.setAttribute("d", `M${ex} ${ty - 14}L${ax} ${ay}`); dot.setAttribute("cx", ax); dot.setAttribute("cy", ay);
        for (const e of [line, dot, text]) e.setAttribute("opacity", o);
        if (o > 0.5) boxes.push({ what: "label " + l.text, bottom: Math.max(ty + 12, ay + 7) });
      }
    },
    state: (t) => labels.map(({ l }) => show(l, t)),
    refs: () => labels.flatMap(({ l }) => [l.at, l.out]),
  };
}

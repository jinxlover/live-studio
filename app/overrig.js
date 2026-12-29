// The control-room wall in the office: built into the opening left of the window, with a monitor for everyone at work, one for the people beside them, and a
// strip above and below. Its own chair stands in front of it, with a button beside it.
// It only builds what overwall.js laid out, so the page, the picture on the monitors and the monitors themselves always have the same places.
import * as THREE from 'three';
const V = new URL(import.meta.url).search, { UNITS, TALL, spare } = await import('./overwall.js' + V);

/** Every screen on the rig, in units of the wall. */
export const screens = L => [{ x: 0, y: 0, w: UNITS, h: 32 }, ...L.cells.filter(c => !c.slim), ...spare(L), ...(L.panel ? [L.panel] : []), ...(L.shelf ? [{ x: 0, y: L.shelf.y, w: UNITS, h: L.shelf.h }] : [])];

/** Many boxes [x, y, z, width, height, depth] as one shape. */
function boxes(list) { const pos = [], nor = [], idx = []; for (const [x, y, z, w, h, d] of list) { const b = new THREE.BoxGeometry(w, h, d).translate(x, y, z), o = pos.length / 3; pos.push(...b.attributes.position.array); nor.push(...b.attributes.normal.array); for (const i of b.index.array) idx.push(o + i); b.dispose(); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx); return g; }
/** A soft patch of light: bright in the middle, or bright along the edge of the wall. */
function soft(w, h, draw) { const c = Object.assign(document.createElement('canvas'), { width: w, height: h }); draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }

export function rig(scene, place, picture) {
  const pane = place.pane, floor = place.y, W = pane.w, H = W * TALL / UNITS, k = W / UNITS, dead = [], keep = x => (dead.push(x), x), steel = keep(new THREE.MeshStandardMaterial({ color: 0x20262b, roughness: .42, metalness: .75 })), shell = keep(new THREE.MeshStandardMaterial({ color: 0x0b0e11, roughness: .38, metalness: .35 })), trim = keep(new THREE.MeshStandardMaterial({ color: 0x3b444b, roughness: .30, metalness: .85 }));
  const lit = keep(new THREE.MeshBasicMaterial({ map: picture })); lit.color.setScalar(.95); const glass = new THREE.Mesh(new THREE.PlaneGeometry(W, H), lit); glass.position.copy(pane.at); glass.rotation.set(-pane.tilt, pane.yaw, 0, 'YXZ');
  const add = (g, m, on = glass) => { const o = new THREE.Mesh(keep(g), m); on.add(o); return o; };
  // what holds it: two posts from the floor to the roof laths, a skirting under the screens, and one beam over the whole opening, so that it is part of the front
  const base = new THREE.Group(); base.position.set(pane.at.x, floor, pane.at.z); const up = pane.at.y - floor, foot = up - H / 2 - .051, roof = 2.605, end = place.left - pane.at.x + .06, px = W / 2 + .089;
  add(boxes([...[-1, 1].map(s => [s * px, roof / 2 + .002, -.045, .078, roof - .004, .15]), [0, foot / 2 + .002, -.055, W + .10, foot - .004, .10], [(end + px) / 2, 2.555, -.045, px - end, .075, .13]]), steel, base); add(boxes([[0, foot - .012, -.002, W + .10, .010, .010], [(end + px) / 2, 2.512, .012, px - end, .010, .012]]), keep(new THREE.MeshStandardMaterial({ color: 0x8b949c, roughness: .28, metalness: 1 })), base);
  add(boxes([[0, H / 2 + .052, -.03, W + .06, .034, .12], [0, -H / 2 - .040, -.045, W + .06, .022, .07], [-W / 2 - .040, 0, -.055, .018, H + .10, .09], [W / 2 + .040, 0, -.055, .018, H + .10, .09]]), steel);
  // the light: a strip under the cap, and what it throws on the plate behind the monitors and on the floor
  const lamp = keep(new THREE.MeshBasicMaterial({ color: 0xffffff })), strip = add(new THREE.PlaneGeometry(W, .010), lamp); strip.position.set(0, H / 2 + .033, .031);
  const plateT = keep(soft(256, 144, (g, w, h) => { g.fillStyle = '#05070a'; g.fillRect(0, 0, w, h); const s = g.createLinearGradient(0, 0, 0, h); s.addColorStop(0, 'rgba(255,255,255,.95)'); s.addColorStop(.4, 'rgba(255,255,255,.62)'); s.addColorStop(1, 'rgba(255,255,255,.38)'); g.fillStyle = s; g.fillRect(0, 0, w, h); })), plate = keep(new THREE.MeshBasicMaterial({ map: plateT })); add(new THREE.PlaneGeometry(W + .06, H + .09), plate).position.z = -.075;
  add(boxes([[0, 0, -.092, W + .07, H + .10, .030]]), shell); const rear = add(new THREE.PlaneGeometry(W, H), lit); rear.rotation.y = Math.PI; rear.position.z = -.110;          // and the right way round for whoever looks up from the hall
  const poolT = keep(soft(128, 128, (g, w) => { const r = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.5, 'rgba(255,255,255,.36)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = '#000'; g.fillRect(0, 0, w, w); g.fillStyle = r; g.fillRect(0, 0, w, w); })), pool = keep(new THREE.MeshBasicMaterial({ map: poolT, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: .16 })), spot = add(new THREE.PlaneGeometry(W * 1.05, 2.5), pool, base); spot.rotation.x = -Math.PI / 2; spot.position.set(0, .034, 1.30); spot.renderOrder = 2;
  const chair = seat(place.chairs.wall, floor, keep), stand = knob(place.button, floor, keep, soft); scene.add(chair, stand.group);
  scene.add(base, glass); base.updateMatrixWorld(true); glass.updateMatrixWorld(true);

  // the monitors: rebuilt only when somebody comes or goes
  let key = '', frames = null; const R = { glass, parts: [base, chair, stand.group] };
  R.build = L => { const S = screens(L), now = JSON.stringify(S.map(s => [s.x, s.y, s.w, s.h].map(Math.round))); if (now === key) return; key = now; const pos = [], uv = [], idx = [], nor = [], rim = [], E = 3.2 * k;
    for (const s of S) { const x = (s.x + s.w / 2) * k - W / 2, y = H / 2 - (s.y + s.h / 2) * k, w = s.w * k, h = s.h * k, o = pos.length / 3; for (const [a, b] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) { pos.push(x + a * w / 2, y + b * h / 2, 0); nor.push(0, 0, 1); uv.push((x + a * w / 2) / W + .5, (y + b * h / 2) / H + .5); } idx.push(o, o + 2, o + 1, o + 2, o + 3, o + 1);
      rim.push([x, y, -.021, w + 2 * E, h + 2 * E, .036], [x, y + h / 2 + E / 2, .002, w + 2 * E, E, .012], [x, y - h / 2 - E / 2, .002, w + 2 * E, E, .012], [x - w / 2 - E / 2, y, .002, E, h, .012], [x + w / 2 + E / 2, y, .002, E, h, .012]); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeBoundingSphere(); glass.geometry.dispose(); glass.geometry = g; const f = boxes(rim); if (frames) { frames.geometry.dispose(); frames.geometry = f; } else { frames = new THREE.Mesh(f, trim); glass.add(frames); } };
  /** Its light: orange while somebody needs you, else a cool white. */
  R.call = on => { const c = on ? '#ff8d5c' : '#cfe6f2'; lamp.color.set(c).multiplyScalar(on ? 2.2 : 1.6); plate.color.set(c).multiplyScalar(on ? 1 : .72); pool.color.set(on ? '#ffb08a' : '#8fc0dc'); stand.call(on); };
  R.press = stand.press; R.update = stand.update;
  R.call(false); R.dispose = () => { for (const g of [base, chair, stand.group]) g.removeFromParent(); glass.removeFromParent(); frames?.geometry.dispose(); glass.geometry.dispose(); for (const x of dead) x.dispose(); }; return R;
}

/** The chair in front of the wall: the desk chair's sister, with a low back that never covers a screen. */
function seat(at, floor, keep) {
  const g = new THREE.Group(), T = q => q.map(p => new THREE.Vector2(...p)), M = (color, roughness, metalness = 0) => keep(new THREE.MeshStandardMaterial({ color, roughness, metalness })), brass = M(0xaab2ba, .24, 1), oak = M(0x15181c, .40, .3), hide = M(0x1b1e23, .55), put = (geo, m) => { const o = new THREE.Mesh(keep(geo), m); g.add(o); return o; };
  put(new THREE.LatheGeometry(T([[0, .02], [.24, .02], [.25, .035], [.10, .06], [.045, .09], [.040, .40], [.07, .43]]), 40), brass).material.side = THREE.DoubleSide; put(new THREE.LatheGeometry(T([[0, .43], [.20, .43], [.215, .45], [.215, .475], [0, .48]]), 40), oak).material.side = THREE.DoubleSide; put(new THREE.LatheGeometry(T([[.205, .475], [.222, .50], [.200, .535], [.10, .548], [0, .550]]), 40), hide).material.side = THREE.DoubleSide;
  const ring = (r, y, a) => new THREE.Vector3(Math.sin(a) * r, y, Math.cos(a) * r); for (let d = -60; d <= 60; d += 20) { const a = d * Math.PI / 180; put(new THREE.TubeGeometry(new THREE.LineCurve3(ring(.19, .46, a), ring(.225, .80, a)), 1, .009, 8), brass); }
  put(new THREE.TubeGeometry(new THREE.CatmullRomCurve3(Array.from({ length: 18 }, (_, i) => ring(.228, .815, (-68 + i * 8) * Math.PI / 180))), 48, .024, 12), hide); for (const s of [-1, 1]) put(new THREE.SphereGeometry(.024, 16, 12), hide).position.copy(ring(.228, .815, s * 68 * Math.PI / 180));
  g.position.set(at.x, floor, at.z); return g;
}
/** The button beside it: press it and you see everyone. It glows orange while somebody needs you, else a cool white. */
function knob(at, floor, keep, soft) {
  const group = new THREE.Group(), M = (color, roughness, metalness = 0) => keep(new THREE.MeshStandardMaterial({ color, roughness, metalness })), steel = M(0x20262b, .42, .75), brass = M(0xaab2ba, .24, 1), put = (geo, m, on = group) => { const o = new THREE.Mesh(keep(geo), m); on.add(o); return o; };
  put(new THREE.CylinderGeometry(.13, .14, .022, 40), steel).position.y = .031; put(new THREE.CylinderGeometry(.024, .024, .66, 24), steel).position.y = .36; const head = new THREE.Group(); head.position.y = .705; head.rotation.x = .42; group.add(head);
  put(new THREE.BoxGeometry(.24, .040, .20), steel, head); put(new THREE.CylinderGeometry(.064, .068, .014, 48), brass, head).position.set(0, .026, -.022); const light = keep(new THREE.MeshStandardMaterial({ color: 0xdfeaf2, emissive: 0x9fd8ff, emissiveIntensity: .35, roughness: .3 })), cap = put(new THREE.CylinderGeometry(.050, .053, .030, 48), light, head); cap.position.set(0, .044, -.022);
  const T = keep(soft(512, 96, (g, w, h) => { g.clearRect(0, 0, w, h); g.fillStyle = '#eef3f7'; g.font = '600 58px Bahnschrift, sans-serif'; g.textAlign = 'center'; g.textBaseline = 'middle'; g.fillText('SEE EVERYONE', w / 2, h / 2 + 3); })); T.anisotropy = 8; const word = put(new THREE.PlaneGeometry(.20, .0375), keep(new THREE.MeshBasicMaterial({ map: T, transparent: true, depthWrite: false })), head); word.rotation.x = -Math.PI / 2; word.position.set(0, .0212, .074);
  group.position.set(at.x, floor, at.z); let down = 0, on = false, t = 0; return { group, call: v => { on = v; }, press: () => { down = 1; }, update: dt => { t += dt; down = Math.max(0, down - dt * 4); cap.position.y = .044 - .014 * Math.sin(down * Math.PI); light.emissive.set(on ? 0xff7a33 : 0x9fd8ff); light.color.set(on ? 0xe8833a : 0xdfeaf2); light.emissiveIntensity = on ? 1.5 + .7 * Math.sin(t * 3) : .35; } };
}

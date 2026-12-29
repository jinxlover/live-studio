// The control-room wall in the office: a steel rig with a monitor for everyone at work, one for the people beside them, and a strip above and below.
// It only builds what overwall.js laid out, so the page, the picture on the monitors and the monitors themselves always have the same places.
import * as THREE from 'three';
const V = new URL(import.meta.url).search, { UNITS, TALL, spare } = await import('./overwall.js' + V);

/** Every screen on the rig, in units of the wall. */
export const screens = L => [{ x: 0, y: 0, w: UNITS, h: 32 }, ...L.cells.filter(c => !c.slim), ...spare(L), ...(L.panel ? [L.panel] : []), ...(L.shelf ? [{ x: 0, y: L.shelf.y, w: UNITS, h: L.shelf.h }] : [])];

/** Many boxes [x, y, z, width, height, depth] as one shape. */
function boxes(list) { const pos = [], nor = [], idx = []; for (const [x, y, z, w, h, d] of list) { const b = new THREE.BoxGeometry(w, h, d).translate(x, y, z), o = pos.length / 3; pos.push(...b.attributes.position.array); nor.push(...b.attributes.normal.array); for (const i of b.index.array) idx.push(o + i); b.dispose(); } const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setIndex(idx); return g; }
/** A soft patch of light: bright in the middle, or bright along the edge of the wall. */
function soft(w, h, draw) { const c = Object.assign(document.createElement('canvas'), { width: w, height: h }); draw(c.getContext('2d'), w, h); const t = new THREE.CanvasTexture(c); t.colorSpace = THREE.SRGBColorSpace; return t; }

export function rig(scene, pane, floor, picture) {
  const W = pane.w, H = W * TALL / UNITS, k = W / UNITS, dead = [], keep = x => (dead.push(x), x), steel = keep(new THREE.MeshStandardMaterial({ color: 0x20262b, roughness: .42, metalness: .75 })), shell = keep(new THREE.MeshStandardMaterial({ color: 0x0b0e11, roughness: .38, metalness: .35 })), trim = keep(new THREE.MeshStandardMaterial({ color: 0x3b444b, roughness: .30, metalness: .85 }));
  const lit = keep(new THREE.MeshBasicMaterial({ map: picture })); lit.color.setScalar(.95); const glass = new THREE.Mesh(new THREE.PlaneGeometry(W, H), lit); glass.position.copy(pane.at); glass.rotation.set(-pane.tilt, pane.yaw, 0, 'YXZ');
  const add = (g, m, on = glass) => { const o = new THREE.Mesh(keep(g), m); on.add(o); return o; };
  // what holds it: two uprights with feet, three rails, and a cap with the light in it. Out of the tilt, so that it stands straight
  const base = new THREE.Group(); base.position.set(pane.at.x, floor, pane.at.z); base.rotation.y = pane.yaw; const up = pane.at.y - floor, top = up + H / 2, back = -.13;
  add(boxes([...[-1, 1].flatMap(s => [[s * W * .33, (top + .06) / 2, back - .05, .075, top + .06, .075], [s * W * .33, .022, back + .02, .11, .044, .86], [s * W * .33, .10, back - .05, .14, .16, .14]]), ...[-.40, 0, .40].map(q => [0, up + q * H, back, W * .97, .055, .035])]), steel, base);
  add(boxes([[0, H / 2 + .052, -.03, W + .06, .034, .12], [0, -H / 2 - .040, -.045, W + .06, .022, .07], [-W / 2 - .040, 0, -.055, .018, H + .10, .09], [W / 2 + .040, 0, -.055, .018, H + .10, .09]]), steel);
  // the light: a strip under the cap, and what it throws on the plate behind the monitors and on the floor
  const lamp = keep(new THREE.MeshBasicMaterial({ color: 0xffffff })), strip = add(new THREE.PlaneGeometry(W, .010), lamp); strip.position.set(0, H / 2 + .033, .031);
  const plateT = keep(soft(256, 144, (g, w, h) => { g.fillStyle = '#05070a'; g.fillRect(0, 0, w, h); const s = g.createLinearGradient(0, 0, 0, h); s.addColorStop(0, 'rgba(255,255,255,.95)'); s.addColorStop(.4, 'rgba(255,255,255,.62)'); s.addColorStop(1, 'rgba(255,255,255,.38)'); g.fillStyle = s; g.fillRect(0, 0, w, h); })), plate = keep(new THREE.MeshBasicMaterial({ map: plateT })); add(new THREE.PlaneGeometry(W + .06, H + .09), plate).position.z = -.075;
  add(boxes([[0, 0, -.092, W + .07, H + .10, .030]]), shell); const rear = add(new THREE.PlaneGeometry(W, H), lit); rear.rotation.y = Math.PI; rear.position.z = -.110;          // and the right way round for whoever looks up from the hall
  const poolT = keep(soft(128, 128, (g, w) => { const r = g.createRadialGradient(w / 2, w / 2, 0, w / 2, w / 2, w / 2); r.addColorStop(0, 'rgba(255,255,255,1)'); r.addColorStop(.5, 'rgba(255,255,255,.36)'); r.addColorStop(1, 'rgba(255,255,255,0)'); g.fillStyle = '#000'; g.fillRect(0, 0, w, w); g.fillStyle = r; g.fillRect(0, 0, w, w); })), pool = keep(new THREE.MeshBasicMaterial({ map: poolT, blending: THREE.AdditiveBlending, transparent: true, depthWrite: false, opacity: .16 })), spot = add(new THREE.PlaneGeometry(W * 1.15, 2.6), pool, base); spot.rotation.x = -Math.PI / 2; spot.position.set(0, .034, .75); spot.renderOrder = 2;
  const shadeT = keep(soft(128, 64, (g, w, h) => { g.clearRect(0, 0, w, h); g.filter = 'blur(7px)'; g.fillStyle = 'rgba(0,0,0,.85)'; g.fillRect(16, 22, w - 32, h - 44); })), shade = add(new THREE.PlaneGeometry(W * 1.08, .95), keep(new THREE.MeshBasicMaterial({ map: shadeT, transparent: true, depthWrite: false, opacity: .8 })), base); shade.rotation.x = -Math.PI / 2; shade.position.set(0, .032, back); shade.renderOrder = 1;
  scene.add(base, glass); base.updateMatrixWorld(true); glass.updateMatrixWorld(true);

  // the monitors: rebuilt only when somebody comes or goes
  let key = '', frames = null; const R = { glass };
  R.build = L => { const S = screens(L), now = JSON.stringify(S.map(s => [s.x, s.y, s.w, s.h].map(Math.round))); if (now === key) return; key = now; const pos = [], uv = [], idx = [], nor = [], rim = [], E = 3.2 * k;
    for (const s of S) { const x = (s.x + s.w / 2) * k - W / 2, y = H / 2 - (s.y + s.h / 2) * k, w = s.w * k, h = s.h * k, o = pos.length / 3; for (const [a, b] of [[-1, 1], [1, 1], [-1, -1], [1, -1]]) { pos.push(x + a * w / 2, y + b * h / 2, 0); nor.push(0, 0, 1); uv.push((x + a * w / 2) / W + .5, (y + b * h / 2) / H + .5); } idx.push(o, o + 2, o + 1, o + 2, o + 3, o + 1);
      rim.push([x, y, -.021, w + 2 * E, h + 2 * E, .036], [x, y + h / 2 + E / 2, .002, w + 2 * E, E, .012], [x, y - h / 2 - E / 2, .002, w + 2 * E, E, .012], [x - w / 2 - E / 2, y, .002, E, h, .012], [x + w / 2 + E / 2, y, .002, E, h, .012]); }
    const g = new THREE.BufferGeometry(); g.setAttribute('position', new THREE.Float32BufferAttribute(pos, 3)); g.setAttribute('normal', new THREE.Float32BufferAttribute(nor, 3)); g.setAttribute('uv', new THREE.Float32BufferAttribute(uv, 2)); g.setIndex(idx); g.computeBoundingSphere(); glass.geometry.dispose(); glass.geometry = g; const f = boxes(rim); if (frames) { frames.geometry.dispose(); frames.geometry = f; } else { frames = new THREE.Mesh(f, trim); glass.add(frames); } };
  /** Its light: orange while somebody needs you, else a cool white. */
  R.call = on => { const c = on ? '#ff8d5c' : '#cfe6f2'; lamp.color.set(c).multiplyScalar(on ? 2.2 : 1.6); plate.color.set(c).multiplyScalar(on ? 1 : .72); pool.color.set(on ? '#ffb08a' : '#8fc0dc'); };
  R.call(false); R.dispose = () => { base.removeFromParent(); glass.removeFromParent(); frames?.geometry.dispose(); glass.geometry.dispose(); for (const x of dead) x.dispose(); }; return R;
}

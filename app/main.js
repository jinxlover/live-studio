// The shell: window, camera, walking, the live link. It stays put while the world around you is swapped for a newer one.
import * as THREE from 'three';
import { EffectComposer } from 'three/addons/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/addons/postprocessing/RenderPass.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { OutputPass } from 'three/addons/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/addons/postprocessing/ShaderPass.js';

const $ = id => document.getElementById(id), Q = new URLSearchParams(location.search), TEST = Q.has('test');
const gl = new THREE.WebGLRenderer({ canvas: $('view'), antialias: false, depth: false, powerPreference: 'high-performance', stencil: false });
gl.toneMapping = THREE.NeutralToneMapping; gl.toneMappingExposure = 1.75; gl.info.autoReset = false;
const FOV = 72, camera = new THREE.PerspectiveCamera(FOV, 1, .06, 900); camera.rotation.order = 'YXZ';
const target = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, format: THREE.RGBFormat, internalFormat: 'R11F_G11F_B10F', samples: 4 });
const composer = new EffectComposer(gl, target); composer.renderTarget1.samples = 0; composer.renderTarget1.depthBuffer = false; const pass = new RenderPass(new THREE.Scene(), camera), bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .32, .55, .95);       // only the scene itself needs depth and smooth edges
const lens = new ShaderPass({ uniforms: { tDiffuse: { value: null }, t: { value: 0 } }, vertexShader: 'varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position, 1.); }',
  fragmentShader: 'uniform sampler2D tDiffuse; uniform float t; varying vec2 vUv; float h(vec2 p){ return fract(sin(dot(p, vec2(12.9898, 78.233)) + t) * 43758.5453); } void main(){ vec4 c = texture2D(tDiffuse, vUv); vec2 d = vUv - .5; c.rgb *= 1. - dot(d, d) * .42; c.rgb += (h(gl_FragCoord.xy) - .5) * .016; gl_FragColor = c; }' });
for (const t of [bloom.renderTargetBright, ...bloom.renderTargetsHorizontal, ...bloom.renderTargetsVertical]) t.depthBuffer = false;
composer.addPass(pass); composer.addPass(bloom); composer.addPass(new OutputPass()); composer.addPass(lens);
function size() { const w = innerWidth, h = innerHeight, r = Math.min(devicePixelRatio, Math.sqrt(2560 * 1440 / Math.max(1, w * h))); gl.setPixelRatio(r); gl.setSize(w, h, false); composer.setPixelRatio(r); composer.setSize(w, h); camera.aspect = w / h; camera.updateProjectionMatrix(); }
addEventListener('resize', size); size();

export const app = window.app = { version: 8, pad: { in: false, last: 'keys', f: 0, s: 0, run: false, zoom: 0 }, seat: null, THREE, gl, camera, state: null, world: null, me: { x: 0, z: 9, y: 0, yaw: 0, pitch: 0, vx: 0, vz: 0, eye: 1.68, bob: 0 }, keys: new Set(), locked: false, test: TEST, pic: (id, w) => `/pic/${id}?w=${w || 0}&k=${STUDIO.key}`, toast, panel, post, clock: 0, skew: 0, now: () => Date.now() / 1000 - app.skew, awake: true };
try { const s = JSON.parse(sessionStorage.getItem('me') || 'null'); if (s) Object.assign(app.me, s, { vx: 0, vz: 0 }); app.kept = !!s; } catch {}
setInterval(() => { const { x, z, y, yaw, pitch } = app.me; sessionStorage.setItem('me', JSON.stringify({ x, z, y, yaw, pitch })); }, 700);

// ---- words on the glass
let toastOff; function toast(text, ms = 4200) { $('toast').innerHTML = keyed(text); $('toast').classList.add('on'); clearTimeout(toastOff); toastOff = setTimeout(() => $('toast').classList.remove('on'), ms); }
export const ago = s => s < 8 ? 'just now' : s < 60 ? `${Math.round(s)} seconds ago` : s < 3600 ? `${Math.round(s / 60)} min ago` : s < 86400 * 1.5 ? `${Math.round(s / 3600)} h ago` : `${Math.round(s / 86400)} days ago`; app.ago = ago;
const esc = s => String(s ?? '').replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' })[c]); app.esc = esc;
// keys in words: [[V]] in a text, or cap('V'), shows the key, or the button's picture while a controller is what you use (pad.js)
app.cap = (k, button) => app.world?.pad?.cap(k, button) || `<kbd>${esc(k)}</kbd>`; const keyed = app.keyed = text => esc(text).replace(/\[\[(\w+)\]\]/g, (_, k) => app.world?.pad?.cap(k) || k);
async function post(path, body) { return (await fetch(path, { method: 'POST', headers: { 'X-Studio': STUDIO.key, 'Content-Type': 'application/json' }, body: JSON.stringify(body) })).json(); }
let panelKey = null, panelMake = null;
function panel(key, make, tell) { // make() returns HTML, drawn again when new work arrives; the message box above it stays put while you write
  panelKey = key; panelMake = make; const p = $('panel'); p.hidden = !make; p.innerHTML = ''; if (!make) return;
  p.innerHTML = `<button class="close">Back to walking</button>${tell?.to ? `<form class="tell"><label for="tellbox">${esc(tell.label)}</label><textarea id="tellbox" rows="3" maxlength="1500" placeholder="Your words arrive exactly as you write them"></textarea><div><button type="submit">Send</button><span class="note">Ctrl+Enter sends</span></div><ul></ul></form>` : tell?.closed ? `<p class="sub closed">${esc(tell.closed)}</p>` : ''}<div class="body"></div>`; p.querySelector('.body').innerHTML = make(); p.querySelector('.close').onclick = () => { panel(null); lock(); };
  const f = p.querySelector('.tell'); if (f) { const box = f.querySelector('textarea'), btn = f.querySelector('button'), out = f.querySelector('ul'); let armed = false; const cool = () => { armed = false; btn.textContent = 'Send'; }; box.oninput = cool; box.onkeydown = e => { e.stopPropagation(); if (e.key === 'Enter' && e.ctrlKey) f.requestSubmit(); if (e.key === 'Escape') { panel(null); lock(); } };
    f.onsubmit = async e => { e.preventDefault(); const text = box.value.trim(); if (!text || btn.disabled) return; if (tell.sure && !armed) { armed = true; const n = app.state.projects.flatMap(q => q.workers).filter(w => w.state !== 'done' && w.source === 'session' && (tell.to === 'all' || tell.to === 'project:' + w.project)).length; btn.textContent = `Yes, send to ${n} session${n === 1 ? '' : 's'}`; return; } btn.disabled = true; btn.textContent = 'On its way…'; let r; try { r = await post('/order', { to: tell.to, text }); } catch { r = { sent: [], why: 'The studio lost its engine for a moment. Check the session before you send it again.' }; } const got = r.sent || []; out.innerHTML = got.length ? got.map(q => `<li class="${q.ok ? '' : 'no'}">${q.ok ? 'Delivered to ' + esc(q.name) : esc(q.name || 'A session') + ': ' + esc(q.why)}</li>`).join('') : `<li class="no">${esc(r.why || 'Nothing was sent')}</li>`; if (got.length && got.every(q => q.ok)) box.value = ''; btn.disabled = false; cool(); for (const q of got) if (q.ok) app.world?.people?.salute?.(q.id); if (got.some(q => q.ok)) app.world?.sound?.sent(); }; }
  if (document.pointerLockElement) { app.quietUnlock = true; document.exitPointerLock(); }
}
$('panel').addEventListener('click', e => { const t = e.target.closest('[data-put], [data-back], [data-putall]'); if (t) return app.world?.tidy?.(t); const im = e.target.closest('.strip img'); if (!im) return; const b = $('panel').querySelector('.big'); if (b) { b.src = app.pic(im.dataset.id, 1280); $('panel').querySelector('.cap').textContent = im.title; } $('panel').querySelectorAll('.strip img').forEach(i => i.classList.toggle('on', i === im)); });

// ---- mouse and keys
app.active = () => app.locked || TEST || app.pad.in;     // is the visitor inside and in control: the mouse is caught, or a controller has walked in
app.enter = () => { app.pad.in = true; veil(false); document.activeElement?.blur?.(); }; app.padGone = () => { const was = app.pad.in; app.pad.in = false; if (was && !app.locked && !TEST && $('panel').hidden) { $('go').textContent = 'Keep walking'; veil(true); } };
app.lock = () => lock(); function lock() { if (TEST || app.pad.last === 'pad') return; const p = $('view').requestPointerLock?.(); p?.catch?.(() => { if (!app.pad.in) veil(true); }); }
function veil(on, soft = true) { if (on) app.pad.in = false; $('veil').classList.toggle('off', !on); $('veil').classList.toggle('soft', soft); }
$('go').onclick = () => { veil(false); lock(); app.world?.wake?.(); };
document.addEventListener('pointerlockchange', () => { app.locked = document.pointerLockElement === $('view'); if (app.locked) { veil(false); app.pad.in = false; } else { app.keys.clear(); if (!app.quietUnlock && !(app.pad.in && app.pad.last === 'pad') && !app.world?.over?.unlocked() && $('panel').hidden) { $('go').textContent = 'Keep walking'; veil(true); } app.quietUnlock = false; } });
document.addEventListener('mousemove', e => { if (!app.locked) return; if (Math.abs(e.movementX) > 400 || Math.abs(e.movementY) > 400) return; app.me.yaw -= e.movementX * .0021; app.me.pitch = Math.max(-1.45, Math.min(1.45, app.me.pitch - e.movementY * .0021)); });
$('view').addEventListener('mousedown', e => { if (!app.locked) { if ($('panel').hidden) lock(); return; } if (e.button === 0) app.world?.fire?.(); });
addEventListener('wheel', e => { if (app.locked) app.world?.wheel?.(Math.sign(e.deltaY)); }, { passive: true });
app.full = () => { if (window.chrome?.webview) chrome.webview.postMessage('full'); else if (document.fullscreenElement) document.exitFullscreen(); else document.documentElement.requestFullscreen().catch(() => toast('F11 fills the screen')); };
addEventListener('keydown', e => { if (e.repeat) return; if (e.code === 'Tab' || e.code === 'F11') e.preventDefault(); if (/^(TEXTAREA|INPUT)$/.test(e.target.tagName) && e.code !== 'F11') return; if (e.code === 'F11') return app.full(); if (!$('panel').hidden && (e.code === 'KeyE' || e.code === 'Escape')) { panel(null); lock(); return; } if (app.seat?.t > .4 && /^(Key[WASD]|Arrow)/.test(e.code)) return app.stand(); app.keys.add(e.code); if (!app.active()) return; if (!app.locked && app.pad.in) { if (e.code === 'Escape') return veil(true); if (/^(Key|Arrow|Shift)/.test(e.code)) lock(); }  /* from the controller to the keyboard: the mouse comes along */ if (e.code === 'KeyE') app.world?.use?.(); else app.world?.key?.(e.code); });
addEventListener('keyup', e => app.keys.delete(e.code)); addEventListener('blur', () => app.keys.clear());

// ---- walking
const down = c => app.keys.has(c) ? 1 : 0;
app.sit = (o, onStand) => { const f = new THREE.Vector3(0, 0, 1).applyQuaternion(o.quaternion), m = app.me; app.seat = { x: o.position.x, z: o.position.z, yaw: Math.atan2(-f.x, -f.z), home: Math.atan2(-f.x, -f.z), pitch: -.03, t: 0, back: [m.x, m.z], onStand }; app.keys.clear(); };
app.lean = (pos, at, fov) => { const s = app.seat; if (!s) return; s.t = 0; if (!pos) { s.lean = null; s.yaw = s.home; s.pitch = -.03; return; } s.over = pos.clone(); s.lean = { fov }; if (at) { const d = at.clone().sub(pos); s.yaw = Math.atan2(-d.x, -d.z); s.pitch = Math.atan2(d.y, Math.hypot(d.x, d.z)); } };
app.stand = () => { const s = app.seat; if (!s) return; app.seat = null; [app.me.x, app.me.z] = s.back; try { s.onStand?.(); } catch (e) { console.warn(e); } };
function walk(dt) {
  const seat = app.seat, me = app.me; me.eye += ((seat ? 1.2 : 1.68) - me.eye) * (1 - Math.exp(-dt * 6));
  const pad = app.pad, wide = (app.seat?.lean?.fov || FOV) * (1 - .45 * pad.zoom); if (Math.abs(camera.fov - wide) > .01) { camera.fov += (wide - camera.fov) * (1 - Math.exp(-dt * 7)); camera.updateProjectionMatrix(); }
  if (seat) { seat.t += dt; const k = 1 - Math.exp(-dt * 6); me.x += (seat.x - me.x) * k; me.z += (seat.z - me.z) * k; me.vx = me.vz = 0; if (seat.t < 1) { const d = Math.atan2(Math.sin(seat.yaw - me.yaw), Math.cos(seat.yaw - me.yaw)); me.yaw += d * k; me.pitch += (seat.pitch - me.pitch) * k; } seat.k = (seat.k || 0) + ((seat.lean ? 1 : 0) - (seat.k || 0)) * k; camera.position.set(me.x, me.y + me.eye, me.z); if (seat.over && seat.k > .001) camera.position.lerp(seat.over, seat.k); camera.rotation.set(me.pitch, me.yaw, 0); return; }
  const m = app.me, f = down('KeyW') + down('ArrowUp') - down('KeyS') - down('ArrowDown') + pad.f, s = down('KeyD') + down('ArrowRight') - down('KeyA') - down('ArrowLeft') + pad.s, n = Math.max(1, Math.hypot(f, s)), v = (down('ShiftLeft') || pad.run ? 6.2 : 3.3), sin = Math.sin(m.yaw), cos = Math.cos(m.yaw);
  const wx = (-sin * f + cos * s) / n * v, wz = (-cos * f - sin * s) / n * v, k = 1 - Math.exp(-dt * 12); m.vx += (wx - m.vx) * k; m.vz += (wz - m.vz) * k; m.x += m.vx * dt; m.z += m.vz * dt;
  const w = app.world; if (w) { for (let i = 0; i < 2; i++) for (const b of w.solids) { if (m.y > b[4] - .25 || b[5] > m.y + 1.7) continue; /* over it, or under it */ const cx = Math.max(b[0], Math.min(b[2], m.x)), cz = Math.max(b[1], Math.min(b[3], m.z)); let dx = m.x - cx, dz = m.z - cz, d = Math.hypot(dx, dz); const r = .30; if (d >= r) continue; if (d > 1e-5) { m.x = cx + dx / d * r; m.z = cz + dz / d * r; } else { const o = [m.x - b[0], b[2] - m.x, m.z - b[1], b[3] - m.z], i = o.indexOf(Math.min(...o)); if (i === 0) m.x = b[0] - r; if (i === 1) m.x = b[2] + r; if (i === 2) m.z = b[1] - r; if (i === 3) m.z = b[3] + r; } } const g = w.floor(m.x, m.z, m.y); m.y += (g - m.y) * (1 - Math.exp(-dt * 14)); const c = w.bounds; m.x = Math.max(c[0], Math.min(c[2], m.x)); m.z = Math.max(c[1], Math.min(c[3], m.z)); }
  const sp = Math.hypot(m.vx, m.vz); m.stride = (m.stride || 0) + sp * dt; const amp = Math.min(1, sp / 3) * .022; camera.position.set(m.x, m.y + m.eye + Math.sin(m.stride * 4.2) * amp, m.z); camera.rotation.set(m.pitch, m.yaw, 0); if (Math.floor(m.stride / 1.5) !== m.foot) { m.foot = Math.floor(m.stride / 1.5); if (sp > .8) w?.step?.(); }
}

// ---- the live link
let lastWord = Date.now();
function listen() {
  const es = new EventSource('/live?k=' + STUDIO.key); let bad = 0;
  es.onmessage = e => { bad = 0; lastWord = Date.now(); const s = JSON.parse(e.data); if (!s.projects) return; app.state = s; app.world?.news?.(s); if (!$('panel').hidden && panelMake) { const p = $('panel').querySelector('.body'), y = p.scrollTop, big = p.querySelector('.big')?.src, had = p.querySelector('.strip img.on')?.dataset.id; const html = panelMake(); if (html) { p.innerHTML = html; if (had) { p.querySelectorAll('.strip img').forEach(i => i.classList.toggle('on', i.dataset.id === had)); if (big) p.querySelector('.big').src = big; } p.scrollTop = y; } } if (s.build !== STUDIO.build && !swapping) { STUDIO.build = s.build; swap(s.build); } };
  es.addEventListener('tick', e => { lastWord = Date.now(); app.skew = Date.now() / 1000 - Number(e.data); });
  es.onerror = async () => { if (++bad < 2 && es.readyState !== 2) return; es.close(); try { const r = await fetch('/hello', { cache: 'no-store' }); if (r.ok) { const k = /key: "([^"]+)"/.exec(await (await fetch('/', { cache: 'no-store' })).text()); if (k) { STUDIO.key = k[1]; return listen(); } } } catch {} setTimeout(retry, 1200); }; const retry = () => es.onerror(bad = 9); // the engine restarted: take its new key and carry on, no reload
}
const fresh = { index: null };
let swapping = false, latest = null;
async function swap(build) { // builds the newer world out of sight, then changes places
  if (app.seat) { clearTimeout(swap.later); swap.later = setTimeout(() => swap(latest || build), 4000); return; }      // never pull the chair away from under somebody
  if (swapping) { latest = build; return; } swapping = true;
  try { const { create } = await import(`/world.js?v=${build}`), next = await create(app, build); const old = app.world; next.take?.(old?.give?.()); app.world = next; pass.scene = next.scene; if (app.state) next.news(app.state); if (old) { old.dispose(); toast('The studio was just updated around you'); } }
  catch (e) { console.error('swap', e); if (!app.world) { $('veilsay').textContent = 'The studio could not open yet, trying again: ' + e.message; } else toast('An update did not load, so you are still in the last good one'); }
  swapping = false; if (latest && latest !== build) { const b = latest; latest = null; swap(b); }
}
app.swap = swap;

// ---- status line: how fresh is what you see
setInterval(() => { const s = app.state, gap = (Date.now() - lastWord) / 1000; if (!s) return; let busy = 0, all = 0, stuck = 0, t = 0; for (const p of s.projects) for (const w of p.workers) { if (w.state !== 'done') all++; if (w.state === 'working' || w.state === 'testing') busy++; if (w.state === 'stuck') stuck++; t = Math.max(t, w.t || 0); } const quiet = app.now() - t; $('status').innerHTML = gap > 15 ? `<span class="quiet">The studio lost its live link ${ago(gap)}</span>` : `<b>${busy}</b> working now, ${all - busy - stuck} free${stuck ? `\n<span class="quiet"><b>${stuck}</b> need${stuck === 1 ? 's' : ''} your answer</span>` : ''}` + (quiet > 90 ? `\n<span class="quiet">Last work seen ${ago(quiet)}</span>` : '') + (s.usage?.windows[0] ? `\n<span class="plan">Claude plan <b>${s.usage.windows[0].used}%</b> used</span>` : ''); }, 1000);

// ---- the loop: 60 at most, a slow idle when another window has the keyboard, nothing when hidden
let last = 0, next = 0; app.fps = 0; let count = 0, since = performance.now();
function frame(t) {
  requestAnimationFrame(frame); if ((document.hidden || app.shown === false) && !TEST) return; const front = app.front ?? document.hasFocus(), step = front || TEST ? 1000 / 60 : 1000 / 8; if (t < next - 2) return; next = Math.max(next + step, t - step); const dt = Math.min(.1, (t - last) / 1000); last = t; if (!app.world || app.hold) return; draw(dt);
}
let seen = 0; function draw(dt) { app.clock += dt; app.world.pad?.read(dt); if (!app.freecam) walk(dt); const h = app.world.update(dt, app.clock), hot = h ? `${h.run ? app.cap('E') : ''}${esc(h.say)}` + (h.more || []).map(([k, t]) => `<i></i>${app.cap(k)}${esc(t)}`).join('') : ''; const p = $('prompt'); if (hot && hot !== p.said) { p.said = hot; p.innerHTML = hot; } p.classList.toggle('on', !!hot && app.active()); $('cross').classList.toggle('hot', !!hot); lens.uniforms.t.value = app.clock % 10; const n = performance.now(); if (!app.thin || n - seen > app.thin) { seen = n; gl.info.reset(); composer.render(dt); } /* thin: a page covers the hall, so it is drawn only now and then */ count++; if (n - since > 1000) { app.fps = Math.round(count * 1000 / (n - since)); count = 0; since = n; } }
app.draw = draw; app.bloom = bloom;

(async () => { listen(); await swap(STUDIO.build); while (!app.world) { await new Promise(r => setTimeout(r, 2500)); await swap(STUDIO.build); } $('veilsay').textContent = 'Every project has a bay. Every worker is a real session.'; $('go').hidden = $('keys').hidden = false; if (app.kept) $('go').textContent = 'Keep walking'; if (TEST) veil(false); app.ready = true; requestAnimationFrame(frame); $('go').focus(); })();

// Calls a worker up to your office: they leave what they stand at, climb the stairs and sit down across your desk. They speak first, about their real work,
// and everything you say to them there goes the usual road (talk.js). Their session never stops for it. How it fits together: docs/OVERSEER.md
import * as THREE from 'three';
const V3 = THREE.Vector3, { clamp } = THREE.MathUtils;
const mem = window.studioSummon ||= { here: {} };          // who is called: id -> { n: place, t: when, in: when they arrived, met: they have spoken }. Kept when the studio is updated around you

export function create(app, W, place) {
  const S = {}, P = W.people, me = app.me, name = id => W.find(id)[0]?.name || P.all.get(id)?.w.name || 'They'; P.guest = new Map(); S.has = id => { const h = mem.here[id]; return !h ? '' : h.in ? 'here' : 'coming'; }; S.waiting = () => Object.keys(mem.here).filter(id => mem.here[id].in && !mem.here[id].met);
  if (!place) return Object.assign(S, { off: true, call() {}, back() {}, toggle() {}, facing: () => null, hot: () => null, heard: () => null, press: () => false, update() {}, dispose() {} });

  // ---- where they go: two chairs across the desk, a place beside them and one at your side. The wall of screens fills the opening to the left and has a chair of its own, so nobody is ever in front of it
  const desk = place.seat, y = place.y, look = (x, z) => Math.atan2(desk.x - x, desk.z - z), at = (x, z) => new V3(x, y, z);
  const SPOTS = [[1.02, -1.30, -.62, .02], [-1.15, -1.28, -.62, .02], [.35, -1.36], [1.60, .12]].map(([dx, dz, vx, vz], n) => { const p = at(desk.x + dx, desk.z + dz), yaw = look(p.x, p.z), sit = vx !== undefined; return { p, yaw, home: yaw, key: 'guest' + n, near: true, guest: true, sit, clip: sit ? 'sit' : 'idle', via: sit ? at(p.x + vx, p.z + vz) : null, chair: sit ? P.chairAt('guest' + n, p, yaw) : null }; });

  const inOffice = () => { const [x0, z0, x1, z1] = place.box; return me.y > y - .6 && me.x > x0 - .3 && me.x < x1 + .3 && me.z > z0 - .3 && me.z < z1 + .3; }, mode = () => { const m = W.over?.mode(); return m === 'look' ? '' : m || ''; }, shown = () => { W.over?.redraw?.(); };
  const send = id => { const x = P.all.get(id); if (x?.last) { x.later = null; x.news(...x.last); } };
  for (const id in mem.here) P.guest.set(id, SPOTS[mem.here[id].n]);          // updated in the middle of a meeting: everybody keeps their chair

  S.call = id => {
    if (S.has(id)) return true; const w = W.find(id)[0], x = P.all.get(id); if (!w || w.state === 'done' || !x || x.out || x.tour) { app.toast(w ? `${w.name}'s session is closed, so they can't come` : 'They have gone home, so they can\'t come'); return false; }
    const taken = Object.values(mem.here).map(h => h.n), n = SPOTS.findIndex((_, i) => !taken.includes(i)); if (n < 0) { app.toast('Your office is full. Send somebody back first.'); return false; }
    mem.here[id] = { n, t: app.clock }; P.guest.set(id, SPOTS[n]); send(id); W.sound?.sent(); app.toast(`${w.name} is on the way up to your office`); shown(); return true; };
  S.back = (id, quiet) => { if (!mem.here[id]) return; const n = name(id); delete mem.here[id]; P.guest.delete(id); send(id); if (P.talk === id && !W.talk?.busy()) P.talk = null; if (!quiet) app.toast(`${n} is going back`); shown(); };
  /** One button for all of it: call them, change your mind while they walk, or meet them once they are here. In front of you it sends them back. */
  S.toggle = (id, there) => { const h = S.has(id); if (!h) return S.call(id); if (h === 'coming' || there) return S.back(id); W.over?.meet(id); };
  /** The words on that button. */
  S.word = id => ({ '': 'Call to my office', coming: 'On the way. Never mind', here: 'Meet them' })[S.has(id)];

  // ---- in front of you
  S.facing = () => { if (mode() || !inOffice()) return null; const x = P.facing(); return x && mem.here[x.id]?.in ? x : null; };
  S.spot = id => SPOTS[mem.here[id]?.n]?.p || null; const K = () => app.pad?.last === 'pad' ? 'l3' : 'H';
  S.hot = () => { if (W.sat() || W.asking?.open() || W.over?.chair()) return null; const x = S.facing(); if (!x) return null; const h = W.talk?.hot(); if (!h?.run || W.talk.card()) return h; return { ...h, say: `Look at ${x.w.name}'s work`, run: () => W.over.page(x.id), more: [...(h.more || []), [K(), 'send them back']] }; };
  /** H, or the left stick pressed in: whoever is in front of you, else whoever you aim at from the window. */
  S.press = () => { const g = S.facing(); if (g) { S.toggle(g.id, true); return true; } const id = inOffice() ? W.over?.aimed() : P.facing()?.id; if (!id) return false; S.toggle(id); return true; };
  const key = e => { if (e.code !== 'KeyH' || e.repeat || e.ctrlKey || e.altKey || e.metaKey || mode() || /^(TEXTAREA|INPUT)$/.test(e.target?.tagName || '') || !app.active() || W.sat() || W.asking?.open() || W.talk?.card()) return; S.press(); }; addEventListener('keydown', key);

  // ---- said out loud: "Idris, come up to my office", and "that's all" when you are done
  const TO = '(?:on|over|up|in|into|to|back|by|along|here|me|see|and|right|now)', ROOM = '(?:my|the) office', COME = new RegExp(`\\b(?:come|pop|head|walk|report|go)(?: ${TO})* ${ROOM}\\b|\\b(?:meet|see|need|want|like)(?: (?:me|you|to|see|a|meeting|with|up))* (?:in|up in|at) ${ROOM}\\b|\\bcome (?:on )?(?:up ?stairs|up here)\\b|^(?:\\w+ ){0,3}my office(?: now| please)*$`), LEAVE = /^(?:\w+ ){0,3}(?:that ?s (?:all|it)|that is all|that ?(?:ll|will) be all|dismissed|you (?:can|may) go(?: back| now)?|meeting(?: is| s)? over|(?:head|go) back(?: down)?(?: to your desk)?)(?: now| then| for now| thanks| thank you| \w+)?$/;
  /** Gives back what was understood, or null when it was meant for the session itself. */
  S.heard = (text, called, other) => { const t = String(text).toLowerCase().replace(/[^a-z ]+/g, ' ').replace(/ +/g, ' ').trim(), x = called || other; if (!x?.id || !P.all.has(x.id) || t.split(' ').length > 14) return null; if (COME.test(t)) { if (S.has(x.id)) return `${x.w.name} is already ${S.has(x.id) === 'here' ? 'here' : 'on the way'}`; return S.call(x.id) ? `${x.w.name} is coming up` : ''; } if (S.has(x.id) && LEAVE.test(t)) { S.back(x.id, true); return `${x.w.name} is going back`; } return null; };

  // ---- the meeting
  let slow = 0, gone = 0, clock = 0;
  S.update = (dt, t) => {
    const now = performance.now(), lag = clock ? Math.min((now - clock) / 1000 - dt, .5) : 0; clock = now;          // behind the console the hall is drawn four times a second and its time runs slow: whoever is on the way walks on at their own pace
    if (lag > .02) for (const id in mem.here) { const x = P.all.get(id); for (let k = lag; x?.path.length && k > .001; k -= .05) x.update(Math.min(k, .05), t, me); }
    const m = mode(), mine = inOffice(), seen = m === 'console' ? desk : me;
    for (const id in mem.here) { const h = mem.here[id], x = P.all.get(id), g = SPOTS[h.n]; if (!x) continue; if (x.at === g && !x.path.length) { if (!h.in) { h.in = t; W.sound?.arrived?.(g.p); if (!mine) app.toast(`${name(id)} is in your office`); shown(); } const d = mine ? Math.atan2(seen.x - x.pos.x, seen.z - x.pos.z) - g.home : 0, a = Math.atan2(Math.sin(d), Math.cos(d)); g.yaw = g.home + (g.sit ? clamp(a, -1.1, 1.1) : a); } }
    if ((slow += dt) < .25) return; const step = slow; slow = 0; if (!Object.keys(mem.here).length) { gone = 0; return; }
    if (app.state && P.all.size) for (const id in mem.here) { const w = W.find(id)[0]; if (!w || w.state === 'done') { delete mem.here[id]; P.guest.delete(id); shown(); } }          // closed or put away while they were with you
    gone = mine || m ? 0 : gone + step; for (const id in mem.here) { const h = mem.here[id]; if (mine && h.in) h.seen = (h.seen || 0) + step; if (h.in && ((h.met || h.seen > 5) && gone > 45 || gone > 300 && t - h.in > 300)) S.back(id); }          // you left: they go back to their desk, and wait a while longer if you never came
    if (m || !mine || W.sat() || W.asking?.open() || W.asking?.now() || app.front === false || !(app.locked || app.pad?.in || app.test) || !W.talk?.free()) return;
    const front = S.facing()?.id, next = Object.keys(mem.here).sort((a, b) => (b === front) - (a === front)).find(id => { const h = mem.here[id]; return h.in && !h.met && t - h.in > .7 && P.all.get(id)?.near < 6.5; }); if (next) { mem.here[next].met = true; W.talk.greet(next); }
  };
  S.now = () => Object.fromEntries(Object.entries(mem.here).map(([id, h]) => [id, { ...h, up: P.all.get(id)?.pos.y > y - .3, left: P.all.get(id)?.path.length }]));          // for tests
  S.dispose = () => removeEventListener('keydown', key); return S;
}

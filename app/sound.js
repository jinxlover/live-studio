// What the hall sounds like. Everything you hear is tied to something real: keys click only at desks where somebody is working,
// a chime means a picture landed, and people's steps are where the people are.
import * as THREE from 'three';
const mem = window.studioSound ||= { off: false };                        // kept when the studio is updated around you
const rnd = (a, b) => a + Math.random() * (b - a), pick = a => a[Math.random() * a.length | 0];

export async function create(app, W) {
  const S = { on: () => !mem.off }, c = mem.c ||= new AudioContext({ latencyHint: 'interactive' }), out = c.createGain(), room = c.createConvolver(), wet = c.createGain(), tight = c.createDynamicsCompressor();
  out.gain.value = 0; tight.threshold.value = -14; tight.ratio.value = 3; out.connect(tight).connect(c.destination); wet.gain.value = .34; room.connect(wet).connect(out);
  const noise = (sec, f) => { const b = c.createBuffer(2, sec * c.sampleRate | 0, c.sampleRate); for (let k = 0; k < 2; k++) { const d = b.getChannelData(k); f(d, k); } return b; };
  room.buffer = noise(1.7, d => { let lp = 0; for (let i = 0; i < d.length; i++) { const t = i / c.sampleRate, k = .55 * Math.exp(-t * 2.2) + .04; lp += (rnd(-1, 1) - lp) * k; d[i] = lp * Math.exp(-t * 3.6) * (t < .012 ? t / .012 : 1); } });
  const load = async n => { const r = await fetch(`/assets/sound/${n}.ogg`); return c.decodeAudioData(await r.arrayBuffer()); }, step = {}; let sent, picture;
  await Promise.all([...['concrete', 'wood', 'carpet'].map(async k => { step[k] = await Promise.all([0, 1, 2, 3, 4].map(i => load(`step_${k}_${i}`))); }), load('sent').then(b => sent = b), load('picture').then(b => picture = b)]);

  // the hall itself: slow air from the duct and a faint hum under it, seamless
  const air = noise(9, d => { let a = 0, b = 0; const n = d.length, x = c.sampleRate | 0; const raw = new Float32Array(n + x); for (let i = 0; i < raw.length; i++) { a += (rnd(-1, 1) - a) * .028; b += (a - b) * .10; raw[i] = b * 3.2; } for (let i = 0; i < n; i++) { const k = i < x ? i / x : 1; d[i] = raw[i] * Math.sqrt(k) + (i < x ? raw[n + i] * Math.sqrt(1 - k) : 0); } }), bed = c.createBufferSource(), bedG = c.createGain(); bed.buffer = air; bed.loop = true; bedG.gain.value = .06; bed.connect(bedG).connect(out); bed.start();
  const hum = [55, 110.3].map((f, i) => { const o = c.createOscillator(), g = c.createGain(); o.frequency.value = f; g.gain.value = i ? .0003 : .0008; o.connect(g).connect(out); o.start(); return o; });

  // a key press, made from scratch in a few sizes: a click on the way down, a soft knock at the bottom
  const keys = Array.from({ length: 10 }, () => { const n = c.sampleRate * .07 | 0, b = c.createBuffer(1, n, c.sampleRate), d = b.getChannelData(0), f = rnd(1900, 3100), low = rnd(170, 260), gap = rnd(.006, .013); let l = 0; for (let i = 0; i < n; i++) { const t = i / c.sampleRate, u = t - gap, w = rnd(-1, 1); l += (w - l) * .5; d[i] = (w - l) * Math.exp(-t * 900) * .5 + Math.sin(t * f * 6.283) * Math.exp(-t * 700) * .22 + (u > 0 ? (l * Math.exp(-u * 260) * .55 + Math.sin(u * low * 6.283) * Math.exp(-u * 150) * .30) : 0); } return b; });

  function play(b, { gain = 1, rate = 1, at = null, dull = 0, echo = .5, when = 0 } = {}) {
    if (!b || c.state !== 'running' || mem.off || app.front === false) return; const s = c.createBufferSource(), g = c.createGain(); s.buffer = b; s.playbackRate.value = rate; g.gain.value = gain; let n = s; if (dull) { const f = c.createBiquadFilter(); f.type = 'lowpass'; f.frequency.value = dull; n = n.connect(f); } n = n.connect(g);
    if (at) { const p = c.createPanner(); p.panningModel = 'HRTF'; p.distanceModel = 'inverse'; p.refDistance = 1.2; p.rolloffFactor = 1.5; p.positionX.value = at.x; p.positionY.value = at.y ?? 1.2; p.positionZ.value = at.z; n = n.connect(p); s.onended = () => p.disconnect(); }
    n.connect(out); if (echo) { const e = c.createGain(); e.gain.value = echo; n.connect(e).connect(room); } s.start(c.currentTime + when); }

  // ---- what is under a foot
  const soft = W.layout.mods.loft?.anchors.loft[0].rugs || [], floor = (x, z, y = 0) => { if (y > 2) return soft.some(r => x > r[0] && x < r[2] && z > r[1] && z < r[3]) ? 'carpet' : 'wood'; if (W.floor(x, z) > .02) return 'wood'; if (z > 0) { const s = W.lounge; return s && Math.abs(x - s.x) < 2.3 && Math.abs(z - s.z) < 1.9 ? 'carpet' : 'concrete'; } if (Math.abs(x) < 3.7 || z < -W.sections * W.layout.seg) return 'concrete'; return Math.abs(x) > 6.6 && Math.abs(x) < 9 ? 'carpet' : 'wood'; };
  S.bus = { c, out, room, play, noise };      // the game table makes its own sounds and sends them through here
  S.floor = floor; let last = -1; const foot = (x, z, own, loud = 1, y = 0) => { const k = floor(x, z, y); let i; do i = Math.random() * 5 | 0; while (own && i === last); if (own) last = i; play(step[k][i], { gain: (k === 'concrete' ? .15 : k === 'wood' ? .20 : .15) * loud * rnd(.85, 1.1), rate: rnd(.88, 1.0), dull: k === 'concrete' ? 2600 : 3400, echo: k === 'carpet' ? .15 : .55, at: own ? null : { x, y: 0, z } }); };
  S.step = () => { const m = app.me, sp = Math.hypot(m.vx, m.vz); foot(m.x, m.z, true, Math.min(1.5, .7 + sp / 8), m.y); };
  S.away = () => play(sent, { gain: .10, rate: .62, echo: .4 }); S.arrived = at => { W.pad?.feel('picture'); for (const [i, r] of [1.12, .84].entries()) play(picture, { gain: .6, rate: r, when: i * .15, at, echo: .6 }); }; S.needs = () => { W.pad?.feel('picture'); for (const [i, r] of [1, 1.26].entries()) play(picture, { gain: .8, rate: r, when: i * .16, echo: .7 }); };
  S.sent = () => { W.pad?.feel('sent'); play(sent, { gain: .16, echo: .3 }); }; S.picture = at => { W.pad?.feel('picture'); for (const [i, r] of [.75, 1, 1.5].entries()) play(picture, { gain: .55, rate: r, when: i * .09, at, echo: .9 }); };

  const hands = new Map(), fwd = new THREE.Vector3(), up = new THREE.Vector3();
  S.update = (dt, t) => {
    const live = !mem.off && app.front !== false && !document.hidden; out.gain.setTargetAtTime(live ? (W.talk?.busy?.() ? .55 : 1) : 0, c.currentTime, .12); if (!live || c.state !== 'running') return;
    const L = c.listener, m = app.camera; m.getWorldDirection(fwd); up.set(0, 1, 0); if (L.positionX) { const T = c.currentTime + .03; L.positionX.linearRampToValueAtTime(m.position.x, T); L.positionY.linearRampToValueAtTime(m.position.y, T); L.positionZ.linearRampToValueAtTime(m.position.z, T); L.forwardX.linearRampToValueAtTime(fwd.x, T); L.forwardY.linearRampToValueAtTime(fwd.y, T); L.forwardZ.linearRampToValueAtTime(fwd.z, T); }
    for (const x of W.people.all.values()) { let h = hands.get(x.id); if (!h) hands.set(x.id, h = { p: x.pos.clone(), way: 0, next: t + rnd(0, 2), left: 0 }); const go = Math.hypot(x.pos.x - h.p.x, x.pos.z - h.p.z); h.p.copy(x.pos); h.way += go; if (h.way > .74) { h.way = 0; if (x.near < 11 && go < 1) foot(x.pos.x, x.pos.z, false, 1.5); }
      if (x.near < 9 && go < .001 && x.w.state === 'working' && x.at?.chair && x.at.clip === 'type' && t > h.next) { if (h.left-- <= 0) { h.left = rnd(4, 26) | 0; h.next = t + rnd(.35, 2.6); } else { h.next = t + (Math.random() < .12 ? rnd(.2, .4) : rnd(.065, .17)); play(pick(keys), { gain: rnd(.30, .52), rate: rnd(.92, 1.1), at: { x: x.pos.x + Math.sin(x.at.yaw) * .45, y: .8, z: x.pos.z + Math.cos(x.at.yaw) * .45 }, echo: .22 }); } } }
  };
  const wake = () => { if (c.state !== 'running') c.resume(); }, toggle = e => { if (e.repeat || e.code !== 'KeyM' || /^(TEXTAREA|INPUT)$/.test(e.target.tagName) || !app.active()) return; S.toggle(); }; S.toggle = () => { mem.off = !mem.off; app.toast(mem.off ? 'Studio sounds off' : 'Studio sounds on'); }; addEventListener('pointerdown', wake); addEventListener('keydown', wake); addEventListener('keydown', toggle); wake();
  const an = c.createAnalyser(); tight.connect(an); S.level = () => { const d = new Float32Array(an.fftSize); an.getFloatTimeDomainData(d); return Math.sqrt(d.reduce((s, v) => s + v * v, 0) / d.length); };
  S.dispose = () => { removeEventListener('pointerdown', wake); removeEventListener('keydown', wake); removeEventListener('keydown', toggle); bed.stop(); hum.forEach(o => o.stop()); tight.disconnect(); };
  return S;
}

// A PlayStation 5 controller in your hands. It walks, looks, talks and works every page and card; the keyboard and mouse carry on as they were.
// main.js calls read(dt) once a frame, before you walk. There is no loop in here, so a newer studio can take over without leaving one behind.
// Which button does what, and how to test it without a controller: docs/CONTROLLER.md

// ---- the buttons as pictures. One drawing each, used on the glass, in the pages and on the screens in the hall
const DARK = '#15181a', RIM = '#ffffff42', PALE = '#f3e9d8', FONT = 'Bahnschrift, Segoe UI, sans-serif';
const COLOUR = { cross: '#78b4f2', circle: '#ff6461', square: '#f78ccf', triangle: '#3ddaa5' };
const round = (name, mark) => [24, `<circle cx="12" cy="12" r="11.2" fill="${DARK}" stroke="${RIM}"/><g fill="none" stroke="${COLOUR[name]}" stroke-width="2.3" stroke-linejoin="round" stroke-linecap="round">${mark}</g>`];
const word = (t, x, y, size) => `<text x="${x}" y="${y}" font-family="${FONT}" font-weight="600" font-size="${size}" text-anchor="middle" fill="${PALE}">${t}</text>`;
const shoulder = t => [32, `<path d="M3.2 10.4C3.6 6.6 6 5.2 9.4 4.9h13.2c3.4.3 5.8 1.7 6.2 5.5v5.2c0 2.2-1.4 3.6-3.6 3.6H6.8c-2.2 0-3.6-1.4-3.6-3.6z" fill="${DARK}" stroke="${RIM}"/>${word(t, 16, 16.6, 12.5)}`];
const trigger = t => [30, `<path d="M5 9.6C5.6 3.4 9 .9 15 .9s9.4 2.5 10 8.7l.8 9.4c.2 2.5-1.2 4.1-3.6 4.1H7.8c-2.4 0-3.8-1.6-3.6-4.1z" fill="${DARK}" stroke="${RIM}"/>${word(t, 15, 17, 12.5)}`];
const stick = (t, arrows, size = 11) => [arrows ? 30 : 24, `<g transform="translate(${arrows ? 15 : 12} 12)"><circle r="${arrows ? 8.6 : 11.2}" fill="${DARK}" stroke="${RIM}"/>${arrows ? `<g fill="${PALE}"><path d="M0-11.8l2.5 2.2h-5zM0 11.8l2.5-2.2h-5zM-13.6 0l2.5-2.7v5.4zM13.6 0l-2.5-2.7v5.4z"/></g>` : `<circle r="8.4" fill="none" stroke="#ffffff24"/>`}${word(t, 0, size * .36, size)}</g>`];
const ARM = { up: 'M8.6 2.6q0-1.6 1.6-1.6h3.6q1.6 0 1.6 1.6v4.7L12 10.7 8.6 7.3z', down: 'M8.6 21.4q0 1.6 1.6 1.6h3.6q1.6 0 1.6-1.6v-4.7L12 13.3l-3.4 3.4z', left: 'M2.6 8.6Q1 8.6 1 10.2v3.6q0 1.6 1.6 1.6h4.7L10.7 12 7.3 8.6z', right: 'M21.4 8.6q1.6 0 1.6 1.6v3.6q0 1.6-1.6 1.6h-4.7L13.3 12l3.4-3.4z' };
const cross4 = lit => [24, Object.entries(ARM).map(([k, d]) => { const on = lit === 'all' || lit.includes(k); return `<path d="${d}" fill="${on ? PALE : '#23282b'}" stroke="${on ? '#0000' : RIM}" stroke-width=".8"/>`; }).join('')];
const GLYPH = {
  cross: round('cross', '<path d="M7.7 7.7l8.6 8.6m0-8.6l-8.6 8.6"/>'), circle: round('circle', '<circle cx="12" cy="12" r="5.1"/>'), square: round('square', '<path d="M7.6 7.6h8.8v8.8H7.6z"/>'), triangle: round('triangle', '<path d="M12 6.3l5.5 9.4h-11z"/>'),
  l1: shoulder('L1'), r1: shoulder('R1'), l2: trigger('L2'), r2: trigger('R2'), l3: stick('L3'), r3: stick('R3'), ls: stick('L', true), rs: stick('R', true),
  up: cross4('up'), down: cross4('down'), left: cross4('left'), right: cross4('right'), updown: cross4('up down'), leftright: cross4('left right'), dpad: cross4('all'),
  create: [20, `<rect x="5" y="3.4" width="10" height="17.2" rx="5" fill="${DARK}" stroke="${RIM}"/><path d="M10 6.6v3.2M6.9 8l1.5 2.4M13.1 8l-1.5 2.4" stroke="${PALE}" stroke-width="1.5" stroke-linecap="round"/>`],
  options: [20, `<rect x="2.6" y=".9" width="14.8" height="22.2" rx="7.4" fill="${DARK}" stroke="${RIM}"/><path d="M6.4 8.4h7.2M6.4 12h7.2M6.4 15.6h7.2" stroke="${PALE}" stroke-width="1.7" stroke-linecap="round"/>`],
};
const NAMES = { cross: 'X button', circle: 'Circle button', square: 'Square button', triangle: 'Triangle button', ls: 'left stick', rs: 'right stick', options: 'Options button', create: 'Create button' };
export const glyph = n => `<svg class="pg" role="img" aria-label="${NAMES[n] || n}" viewBox="0 0 ${GLYPH[n][0]} 24" style="width:${GLYPH[n][0] / 24}em">${GLYPH[n][1]}</svg>`;
const inside = (n, x, y, h) => `<svg x="${x - GLYPH[n][0] / 48 * h}" y="${y - h / 2}" width="${GLYPH[n][0] / 24 * h}" height="${h}" viewBox="0 0 ${GLYPH[n][0]} 24">${GLYPH[n][1]}</svg>`;

// ---- the controller itself, drawn once, with a line from every part to what it does where you are now
export function drawing(says) {
  const X = 560, both = f => [-1, 1].map(s => `<g transform="translate(${X} 0) scale(${s} 1)">${f}</g>`).join('');
  const row = (n, y, ...way) => { // a label, its button, and a line that ends in a dot on the part itself; way: x,y pairs from the middle of the controller
    if (!says[n]) return ''; const l = way[0][0] < 0, x = l ? 246 : 874, end = way.at(-1), pts = [[l ? x + 18 : x - 18, y], [way[0][0] + X, y], ...way.slice(1).map(p => [p[0] + X, p[1]])];
    return `<path d="M${pts.map(p => p.join(' ')).join('L')}" fill="none" stroke="#e8833a" stroke-width="1.5" stroke-linejoin="round" opacity=".8"/><circle cx="${X + end[0]}" cy="${end[1]}" r="3.4" fill="#e8833a"/>${inside(n, l ? x - 18 : x + 18, y, 31)}<text x="${l ? x - 46 : x + 46}" y="${y + 6}" text-anchor="${l ? 'end' : 'start'}">${says[n]}</text>`; };
  const face = (n, x, y) => inside(n, X + 117 + x, 118 + y, 31), thumb = x => `<circle cx="${X + x}" cy="196" r="36" fill="#0b0d0e"/><circle cx="${X + x}" cy="196" r="29" fill="#2a2f32" stroke="#ffffff38"/><circle cx="${X + x}" cy="196" r="20.5" fill="#1b1f21" stroke="#ffffff1c"/>`;
  return `<svg class="pmap" viewBox="-56 0 1232 330"><defs><linearGradient id="padshell" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#f5f2ec"/><stop offset="1" stop-color="#cfcbc3"/></linearGradient></defs><g font-family="${FONT}" font-size="18.5" fill="${PALE}">
    ${both('<path d="M-146 46c-2-26 6-40 26-40 18 0 26 12 26 34z" fill="#363b3e" stroke="#0b0d0e" stroke-width="1.5"/><path d="M-157 56c2-18 12-26 35-26 20 0 30 6 32 20z" fill="#50565a" stroke="#0b0d0e" stroke-width="1.5"/>')}
    ${both('<path d="M-84 46h-12c-16-8-38-8-54 2-20 12-28 38-38 78-14 54-30 108-26 142 4 28 26 38 46 26 18-10 30-40 46-64 4-6 8-10 14-14l24-10z" fill="url(#padshell)"/>')}
    <path d="M${X - 90} 44c-1 40 2 72-4 96-6 18-28 28-28 58 0 16 3 24 8 30 8 8 18 6 30 6h168c12 0 22 2 30-6 5-6 8-14 8-30 0-30-22-40-28-58-6-24-3-56-4-96z" fill="#15181a"/>
    ${both('<path d="M-81 44c-2 32 2 60 8 80" fill="none" stroke="#5f93ff" stroke-width="4" stroke-linecap="round"/>')}<path d="M${X - 78} 40h156c2 30-2 62-8 82-3 9-9 13-17 13h-106c-8 0-14-4-17-13-6-20-10-52-8-82z" fill="#f0ede7"/>
    ${both('<rect x="-102" y="60" width="8" height="19" rx="4" transform="rotate(-9 -98 69)" fill="#85898a"/><circle cx="-117" cy="118" r="41" fill="#0000000f"/>')}
    <g transform="translate(${X - 117} 118) scale(2.5) translate(-12 -12)">${Object.values(ARM).map(d => `<path d="${d}" fill="#23282b" stroke="#ffffff2a" stroke-width=".5"/>`).join('')}</g>
    ${face('triangle', 0, -25)}${face('circle', 25, 0)}${face('cross', 0, 25)}${face('square', -25, 0)}${thumb(-62)}${thumb(62)}<rect x="${X - 13}" y="172" width="26" height="8" rx="4" fill="#343a3d"/>
    ${row('l2', 26, [-226], [-122, 18])}${row('l1', 72, [-226], [-140, 46])}${row('dpad', 120, [-226], [-138, 118])}${row('create', 129, [-226], [-98, 69])}${row('up', 72, [-226], [-117, 94])}${row('left', 106, [-226], [-141, 116])}${row('right', 140, [-226], [-97, 126])}${row('down', 174, [-226], [-117, 143])}${row('ls', DIRS.some(d => says[d]) ? 216 : 186, [-240], [-82, 194])}${row('l3', 234, [-226], [-72, 212])}
    ${row('r2', 26, [226], [122, 18])}${row('r1', 66, [226], [140, 46])}${row('triangle', 106, [206], [128, 92])}${row('circle', 146, [218], [153, 119])}${row('cross', 186, [206], [128, 145])}${row('square', 226, [176], [103, 168], [90, 131])}${row('rs', says.r3 ? 262 : 272, [196], [82, 208])}${row('r3', 290, [196], [72, 212])}
    ${says.options ? `<path d="M${X + 62} 16H${X + 84}L${X + 98} 62" fill="none" stroke="#e8833a" stroke-width="1.5" opacity=".8"/><circle cx="${X + 98}" cy="64" r="3.4" fill="#e8833a"/>${inside('options', X - 50, 16, 27)}<text x="${X - 34}" y="22">${says.options}</text>` : ''}
  </g></svg>`;
}

const CSS = `
.pg { height: 1.5em; width: auto !important; vertical-align: -.42em; overflow: visible; } #prompt .pg { margin-right: 8px; } #prompt .pg + .pg { margin-left: -3px; } #toast .pg, #say .pg { height: 1.35em; margin: 0 2px; } #order .keys .pg { height: 1.6em; margin-right: 8px; } #order .keys .pg + .pg { margin-left: -3px; }
body.pad, body.pad * { cursor: none !important; } body:not(.pad) .padonly, body.pad .keysonly { display: none !important; }
.padcard { margin: 16px 0 0 !important; font-size: 14px; }
body.pad #panel h2 { padding-right: 170px; } #panel .close .pg { height: 1.35em; margin-right: 7px; }
.padsel { outline: 3px solid #fff !important; outline-offset: 2px; } #panel .strip img.padsel { opacity: 1; }
.padrow { order: 3; display: flex; flex-wrap: wrap; gap: 4px 18px; padding: 11px 24px 13px; background: #0f1313; border-top: 1px solid var(--line); font: 500 15px Bahnschrift, "Segoe UI", sans-serif; color: #d5c8b2; } .padrow .pg { margin-right: 7px; } .padrow .pg + .pg { margin-left: -3px; }
#padmap { position: fixed; inset: 0; display: grid; place-items: center; background: #0b0d0dd9; z-index: 5; font-family: Bahnschrift, "Segoe UI", sans-serif; } #padmap section { width: min(1180px, 97vw, 150vh); background: #1b1f1e; border: 1px solid var(--line); border-radius: 12px; padding: clamp(14px, 2.6vh, 26px) clamp(16px, 2.4vw, 32px); }
#padmap header { display: flex; align-items: baseline; justify-content: space-between; } #padmap h1 { font-size: clamp(22px, 3.6vh, 32px); font-weight: 600; margin: 0; } #padmap header span { color: var(--dim); font-size: 16px; } #padmap .pmap { display: block; width: 100%; margin: clamp(8px, 2vh, 20px) 0; }
#padmap ul { list-style: none; margin: 0; padding: clamp(10px, 2vh, 18px) 0 0; border-top: 1px solid var(--line); display: grid; grid-template-columns: repeat(4, 1fr); gap: 8px; } #padmap li button { width: 100%; display: flex; justify-content: space-between; gap: 10px; align-items: center; background: #262b2a; color: var(--ink); font-size: 16px; font-weight: 500; padding: 9px 13px; text-align: left; } #padmap li b { font-weight: 600; color: var(--dim); white-space: nowrap; } #padmap li b.on { color: #7fc48f; } #padmap li b i { font-style: normal; color: var(--go); }`;

// ---- numbers that make the feel. The look speed on the controller page multiplies LOOK
const DEAD = .12, FULL = .96, LOOK = 2.75, RISE = 1.75, EDGE = .55, FINE = .30, SMOOTH = 45, SPEEDS = [.55, .75, 1, 1.3, 1.65];
const B = { cross: 0, circle: 1, square: 2, triangle: 3, l1: 4, r1: 5, l2: 6, r2: 7, create: 8, options: 9, l3: 10, r3: 11, up: 12, down: 13, left: 14, right: 15 }, DIRS = ['up', 'down', 'left', 'right'];
const FEEL = { sent: [[0, 45, .15, .55], [110, 90, .35, .8]], picture: [[0, 35, 0, .30], [100, 35, 0, .42], [200, 60, .1, .55]], voice: [[0, 55, .08, .38]], listening: [[0, 35, 0, .5]], pick: [[0, 40, .3, .45]], step: [[0, 18, 0, .3]], needs: [[0, 70, .2, .5], [150, 70, .2, .5]], no: [[0, 80, .4, .1]] };   // [after ms, for ms, deep, fine]
const clamp = (v, a, b) => Math.max(a, Math.min(b, v)), still = () => ({ f: 0, s: 0, run: false, zoom: 0 });

/** A stick as it should feel: nothing in the middle, no jump where it starts, and a straight push stays straight. */
export function shape(x, y, fine = 1) {
  const r = Math.hypot(x, y); if (r < DEAD) return [0, 0, 0]; const t = Math.min(1, (r - DEAD) / (FULL - DEAD)), k = (fine * t + (1 - fine) * t * t * t) / r, m = Math.max(Math.abs(x), Math.abs(y)) * .09, side = v => Math.sign(v) * Math.max(0, Math.abs(v) - m) / .91;
  return [side(x) * k, side(y) * k, t];
}

export async function create(app, W) {
  const M = window.studioPad ||= { was: [], index: -1, cold: false, dirs: {}, set: { rumble: true, speed: 2, flip: false } };       // kept when the studio is updated around you
  if (!M.loaded) { M.loaded = true; try { Object.assign(M.set, JSON.parse(localStorage.getItem('studioPad') || '{}')); } catch {} }
  const out = app.pad, P = {}, $ = id => document.getElementById(id), panel = $('panel'), timers = new Set(), ears = []; const on = (n, f, o) => { addEventListener(n, f, o); ears.push(() => removeEventListener(n, f, o)); };
  const style = document.head.appendChild(Object.assign(document.createElement('style'), { textContent: CSS })), save = () => { try { localStorage.setItem('studioPad', JSON.stringify(M.set)); } catch {} };
  const card = document.querySelector('#veil .card').appendChild(Object.assign(document.createElement('p'), { className: 'padcard', innerHTML: 'Got a controller? Press any button on it to walk in.' }));
  const art = {}; await Promise.all(Object.entries(GLYPH).map(async ([n, [w, d]]) => { const im = art[n] = new Image(); im.src = 'data:image/svg+xml,' + encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w * 8}" height="192" viewBox="0 0 ${w} 24">${d}</svg>`); await im.decode().catch(() => {}); }));

  let fresh = false, own = {}, shown = null, hold = 0, edge = 0, lx = 0, ly = 0, idle = 0, mapKey = null, map = null, sel = null, rep = null, orderAt = -9, voiced = null, talking = false, listening = false, scroll = 0, moved = 0, movedAt = 0, touched = -9, hot = null, note = '';
  const using = () => out.last === 'pad', clock = () => performance.now() / 1000;
  P.on = using;

  // ---- which of the two you touched last decides which keys are shown
  function touch(kind) { if (kind === 'pad') { touched = clock(); if (!veiled()) out.in = true; } out.last = kind; }
  const veiled = () => !$('veil').classList.contains('off');
  const hands = e => { if (!e.isTrusted || out.last === 'keys' || clock() - touched < .3) return; // the moment itself belongs to the controller: some programs turn a stick into mouse movement
    if (e.type === 'mousemove') { const t = clock(); if (t - movedAt > .4) moved = 0; movedAt = t; moved += Math.abs(e.movementX) + Math.abs(e.movementY); if (moved < 24) return; if (out.in && !app.locked && !app.test && panel.hidden && !map) app.toast('Click once to look around with the mouse'); }
    touch('keys'); };
  for (const n of ['keydown', 'mousedown', 'mousemove', 'wheel']) on(n, hands, { capture: true, passive: true });
  on('keydown', e => { if (map && /^(Escape|KeyE|Backspace)$/.test(e.code)) { e.stopImmediatePropagation(); e.preventDefault(); closeMap(); } }, true);
  function redraw() { document.body.classList.toggle('pad', using()); W.hands?.(); if (map) drawMap(); if (!using() && sel) { mark(null); } }

  // ---- the hint line and every other place that names a key. E, V, T and the rest come in as they always did and go out as pictures
  const KEY = { E: 'cross', V: 'square', T: 'triangle', Enter: 'triangle', R: 'r1', Escape: 'circle', B: 'options', N: 'options', M: 'options', F11: 'options' }, WANT = { Z: 'left', C: 'down', X: 'up' };
  const dirFor = k => { const set = W.table?.sitting() && { Z: 'left', C: 'down', X: 'up', Q: 'right' }[k]; if (set) return set; if (M.dirs[k]) return M.dirs[k]; const free = DIRS.filter(d => !Object.values(M.dirs).includes(d)); return M.dirs[k] = free.includes(WANT[k]) ? WANT[k] : free.find(d => !Object.values(WANT).includes(d)) || free[0] || 'up'; };     // an add-on's own keys get a direction on the D-pad, and keep it
  P.cap = (k, button) => using() ? (button || (GLYPH[k] ? k : KEY[k] || dirFor(k))).split(' ').map(glyph).join('') : null;
  P.paint = (g, n, x, y, h) => { const im = art[n], w = GLYPH[n][0] / 24 * h; if (im.naturalWidth) g.drawImage(im, x, y - h / 2, w, h); return w; };
  P.hint = h => { hot = h; if (!app.seat) own = {}; else for (const [k, t] of h?.more || []) if (!KEY[k]) own[dirFor(k)] = t; if (!using()) return h; if (map) return null; if (W.talk?.box()) return { say: 'Typing needs the keyboard.', more: [['V', 'hold it and say it instead'], ['circle', 'close']] }; if (!h || h.quiet) return h;
    const more = (h.more || []).slice(); if (h.wall) more.unshift(['l1 r1', 'step through them']); if (app.seat && h.run && !/^(Get|Stand) up/.test(h.say)) more.push(['circle', 'get up']); return { ...h, say: h.say.replace(' (or roll the wheel)', ''), more }; };

  // ---- a light touch in the hands, only when a controller is what you are using
  let pad = null; P.feel = n => { if (!M.set.rumble || !using() || !front()) return; const v = pad?.vibrationActuator; if (!v?.playEffect) return; for (const [after, duration, strongMagnitude, weakMagnitude] of FEEL[n] || []) { const id = setTimeout(() => { timers.delete(id); try { v.playEffect('dual-rumble', { duration, strongMagnitude, weakMagnitude })?.catch?.(() => {}); } catch {} }, after); timers.add(id); } };

  // ---- pages: a white frame shows where you are, and the D-pad or left stick moves it
  const parts = () => [...(map || panel).querySelectorAll(map ? 'li button' : '.put button, .subject button, .strip img, .tell textarea, .tell button, .close')], keyOf = e => e.dataset.on ? 'on' + e.dataset.on : e.dataset.id ? 'p' + e.dataset.id : e.dataset.do || (e.matches('textarea') ? 'text' : e.matches('.close') ? 'close' : 'send');
  const at = () => sel && parts().find(e => keyOf(e) === sel) || null, tell = () => panel.querySelector('.tell textarea'), body = () => panel.querySelector('.body');
  function mark(e) { for (const x of document.querySelectorAll('.padsel')) if (x !== e) x.classList.remove('padsel'); sel = e ? keyOf(e) : null; if (e && using()) e.classList.add('padsel'); }
  function choose(e) { if (document.activeElement?.matches?.('#panel textarea') && e !== document.activeElement) document.activeElement.blur(); mark(e); if (!e) return; if (e.matches('.strip img') && !e.classList.contains('on')) e.click(); if (!e.matches('.strip img')) e.scrollIntoView({ block: 'nearest' }); else seen(e); }
  const seen = e => { const b = body(), r = e.getBoundingClientRect(), q = b.getBoundingClientRect(), big = b.querySelector('.big')?.getBoundingClientRect(); if (r.bottom > q.bottom - 12) b.scrollTop += r.bottom - q.bottom + 12; else if (r.top < q.top + 12) b.scrollTop += r.top - q.top - 12; else if (big && big.top < q.top && r.bottom + q.top - big.top < q.bottom - 12) b.scrollTop += big.top - q.top - 12; };
  function go(dir) { const from = at(); if (!from) return choose(first()); const a = from.getBoundingClientRect(), x = (a.left + a.right) / 2, y = (a.top + a.bottom) / 2, across = dir === 'left' || dir === 'right', sign = dir === 'left' || dir === 'up' ? -1 : 1; let best = null, cost = 1e9;
    for (const e of parts()) { if (e === from || e.disabled) continue; const r = e.getBoundingClientRect(), far = ((across ? (r.left + r.right) / 2 - x : (r.top + r.bottom) / 2 - y)) * sign, off = across ? Math.max(0, Math.max(r.top - a.bottom, a.top - r.bottom) + 8) : Math.max(0, Math.max(r.left - x, x - r.right)); if (far < 6 || (across && off > 8)) continue; const c = far + off * 2.4; if (c < cost) { cost = c; best = e; } } if (best) choose(best); }
  const first = () => map ? parts()[0] : panel.querySelector('.strip img.on') || tell() || panel.querySelector('.close');
  const step = d => { const all = [...panel.querySelectorAll('.strip img')], i = all.findIndex(e => e.classList.contains('on')), e = all[clamp(i + d, 0, all.length - 1)]; if (e && all[i] !== e) choose(e); };
  const shut = () => { const c = panel.querySelector('.close'); mark(null); c?.click(); };
  function press(e) { if (!e) return choose(first()); if (e.matches('textarea')) { e.focus(); note = 'Typing needs the keyboard'; } else if (!e.matches('.strip img')) e.click(); }
  function dictate(down) { const box = tell(); if (!box) return; talking = down; if (down) { note = ''; box.blur(); } W.talk?.hold(down, (text, why) => { if (!box.isConnected) return; if (why) { note = why; return; } box.value = (box.value.trim() + ' ' + text).trim().slice(0, box.maxLength); box.dispatchEvent(new Event('input')); note = ''; choose(panel.querySelector('.tell button')); P.feel('listening'); }); }
  function strip() { // the line of buttons under a page, and the way back on its button
    const close = panel.querySelector('.close'); if (close && !close.querySelector('.padonly')) close.insertAdjacentHTML('afterbegin', `<span class="padonly">${glyph('circle')}</span>`); let row = panel.querySelector('.padrow'); if (!row) { row = Object.assign(document.createElement('div'), { className: 'padrow padonly' }); panel.append(row); }
    const e = at(), b = body(), many = panel.querySelectorAll('.strip img').length > 1, say = []; if (note) say.push(`<span>${app.esc(note)}</span>`); if (talking) say.push(`<span>${glyph('square')}Let go when you have said it</span>`); else { if (e && !e.matches('.strip img')) say.push(`<span>${glyph('cross')}${e.matches('textarea') ? 'write here' : e.matches('.close') ? 'back to walking' : app.esc(e.textContent.toLowerCase())}</span>`); if (tell()) say.push(`<span>${glyph('square')}hold it and speak</span>`); if (many) say.push(`<span>${glyph('l1')}${glyph('r1')}pictures</span>`); if (b && b.scrollHeight > b.clientHeight + 4) say.push(`<span>${glyph('rs')}scroll</span>`); } const h = say.join(''); if (row.said !== h) { row.said = h; row.innerHTML = h; } const quiet = panel.querySelector('.tell .note'); if (quiet && !quiet.said) { quiet.said = true; quiet.classList.add('keysonly'); } }

  // ---- the controller page: what each button does where you stand, and the switches that have no button of their own
  const SWITCH = [
    ['Hands-free talking', () => window.studioVoice?.open, () => W.talk?.press('KeyB')], ['Voices', () => !window.studioVoice?.mute, () => W.talk?.press('KeyN')], ['Other sounds', () => !window.studioSound?.off, () => W.sound?.toggle()], ['Rumble', () => M.set.rumble, () => { M.set.rumble = !M.set.rumble; save(); P.feel('sent'); }],
    ['Look speed', null, d => { M.set.speed = clamp(M.set.speed + (d || (M.set.speed > 3 ? -4 : 1)), 0, 4); save(); }, () => `<i>${'●'.repeat(M.set.speed + 1)}</i>${'●'.repeat(4 - M.set.speed)}`], ['Look up and down', null, () => { M.set.flip = !M.set.flip; save(); }, () => M.set.flip ? 'turned round' : 'normal'], ['Fill the screen', null, () => app.full(), () => ''], ['Back to walking', null, () => closeMap(), () => '']];
  const words = () => { if (W.talk?.card()?.state === 'ask') return { say: 'with an order in your hand', cross: 'send it', triangle: 'change the words', circle: 'drop it', square: 'hold it and say "send it"', l1: 'someone else', r1: 'someone else', ls: 'walk', rs: 'look around' };
    if (!panel.hidden) return { say: 'with a page open', cross: 'choose', circle: 'back', square: tell() ? 'hold it and say your message' : 0, triangle: tell() ? 'write your message' : 0, dpad: 'move the white frame', ls: 'move the white frame', rs: 'scroll', l1: 'picture on the left', r1: 'picture on the right', r2: 'choose' };
    const up = W.asking?.words() || W.over?.words(); if (up) return up;      // in the overseer's office
    const game = W.table?.words(); if (game) return game;
    if (app.seat) return { say: 'while you sit', cross: 'choose what you look at', r2: 'chooses too', circle: 'get up', square: 'hold it and speak', triangle: 'type instead', rs: 'look around', ls: 'look around', l2: 'lean in', ...own };
    return { say: 'walking around', create: 'the overseer\'s office and back', l2: 'look closer from here', l1: 'earlier picture on the wall', r1: 'later picture on the wall', ls: 'walk', l3: 'click it to run', rs: 'look around', cross: 'use, look closer, sit', circle: 'back', square: 'hold it and speak', triangle: 'type to them' }; };
  function drawMap() { const w = words(), pad = using(); map.innerHTML = `<section><header><h1>Your controller, ${w.say}</h1><span>${pad ? glyph('circle') + '&ensp;back' : 'Esc closes this'}</span></header>${drawing({ ...w, options: 'this page' })}<ul>${SWITCH.map(([n, is, , t], i) => `<li><button data-do="s${i}">${n}<b class="${is?.() ? 'on' : ''}">${is ? (is() ? 'on' : 'off') : t()}</b></button></li>`).join('')}</ul></section>`; const e = at(); if (e) mark(e); }
  function openMap() { if (map) return; map = Object.assign(document.createElement('div'), { id: 'padmap' }); document.body.append(map); mapKey = sel; sel = null; drawMap(); choose(first()); map.onclick = e => { const b = e.target.closest('button'); if (b) flip(+b.dataset.do.slice(1)); else if (e.target === map) closeMap(); }; }
  function closeMap() { if (!map) return; map.remove(); map = null; sel = mapKey; const e = !panel.hidden && at(); mark(e || null); }
  const flip = (i, d) => { SWITCH[i][2](d); if (map) { drawMap(); const id = setTimeout(() => { timers.delete(id); if (map) drawMap(); }, 350); timers.add(id); } };

  // ---- once a frame
  const front = () => app.test || (app.front ?? document.hasFocus()) && !document.hidden;
  const letGo = () => { Object.assign(out, still()); if (talking) { talking = false; W.talk?.hold(false); } };
  const deaf = app.test && /native code/.test(String(navigator.getGamepads));      // a hidden test window: the controller on the desk belongs to whoever is playing, so only a pretend one counts here
  function find() { if (deaf) return null; // the controller you are really using: it stays the same one until another is touched
    const all = [...(navigator.getGamepads?.() || [])].filter(g => g?.connected && g.mapping === 'standard'), busy = g => g.buttons.some(b => b.pressed) || g.axes.slice(0, 4).some(a => Math.abs(a) > .5); let g = all.find(g => g.index === M.index); const other = all.find(q => q !== g && busy(q)); if ((!g || !busy(g)) && other) { g = other; M.was = []; }
    if (!g && all.length) g = all[0]; if ((g?.index ?? -1) !== M.index) { const had = M.index >= 0; M.index = g ? g.index : -1; if (g && !had) fresh = true; if (!g) { letGo(); M.was = []; M.run = false; out.last = 'keys'; closeMap(); app.toast('Controller disconnected. Keyboard and mouse still work.', 6000); app.padGone?.(); } } return g;
  }
  // On a busy PC pictures come slowly, and a short press can begin and end between two of them. So the buttons are watched on their own clock, and nothing you press gets lost.
  let quick = [], raw = [], flick = null, tilted = false, stepped = false; const way = (x, y) => Math.max(Math.abs(x), Math.abs(y)) > .55 ? Math.abs(x) > Math.abs(y) ? x < 0 ? 'left' : 'right' : y < 0 ? 'up' : 'down' : null;
  const watch = setInterval(() => { if (deaf || M.index < 0 || !using()) return; const g = navigator.getGamepads?.()[M.index]; if (!g) return; g.buttons.forEach((b, i) => { if (i === 6 || i === 7) return; const d = b.pressed || b.value > .5; if (d && !raw[i]) quick[i] = true; raw[i] = d; }); const w = way(g.axes[0] || 0, g.axes[1] || 0); if (w && !tilted) flick = w; tilted = !!w; }, 8);
  P.read = dt => {
    if (out.last !== shown) { shown = out.last; redraw(); }
    pad = find() || null; if (!pad) return; if (!veiled()) M.met = true; if (!front()) { letGo(); M.cold = true; return; }
    const now = pad.buttons.map((b, i) => b.pressed && !(i === 6 || i === 7) || b.value > ((i === 6 || i === 7) && !M.was[i] ? .45 : (i === 6 || i === 7) ? .25 : .5)); const again = []; if (!M.cold) quick.forEach((q, i) => { if (q && !now[i] && !M.was[i]) now[i] = true; else if (q && now[i] && M.was[i]) again[i] = true; }); quick = []; now.forEach((v, i) => { if (v && pad.buttons[i].pressed) raw[i] = true; }); if (M.cold) { M.cold = false; M.was = now; } // back from another window: what is still held down doesn't count as a press
    const was = M.was.map((v, i) => v && !again[i]), hit = n => now[B[n]] && !was[B[n]], let_ = n => !now[B[n]] && was[B[n]]; M.was = now; const [ax = 0, ay = 0, bx = 0, by = 0] = pad.axes, L = shape(ax, ay), R = shape(bx, by, FINE); if (now.some((v, i) => v && !was[i]) || L[2] > .3 || R[2] > .3) touch('pad');
    if (let_('square') && talking) { talking = false; W.talk?.hold(false); }                              // letting go of Square always ends what it began
    if (fresh && using()) { fresh = false; app.toast('Controller connected. [[options]] shows what the buttons do.', 6000); }
    if (!using() && (M.met || !veiled())) { Object.assign(out, still()); return; }
    if (veiled()) { Object.assign(out, still()); if (now.some((v, i) => v && !was[i]) || !M.met) { app.enter(); window.studioSound?.c?.resume?.(); touch('pad'); } M.met = true; return; }     // a browser only shows a controller after its first press, so the first time it is seen is a press, even if a busy moment hid it

    const rec = !!W.talk?.hearing(); if (rec !== listening) { listening = rec; if (rec && talking) P.feel('listening'); }
    const v = W.people?.voice; if (v !== voiced) { if (v && !voiced) P.feel('voice'); voiced = v; }
    const order = W.talk?.card(); if (order && order.id !== hold) { hold = order.id; orderAt = clock(); } if (hit('options')) { P.feel('listening'); return map ? closeMap() : openMap(); }

    // a direction from the D-pad or the left stick, once and then again and again while it is held
    const dir = DIRS.find(d => now[B[d]]) || way(ax, ay) || (stepped ? null : flick), page = !!map || !panel.hidden; let move = null; if (!page) rep = null; else if (dir !== rep?.dir) { rep = dir && { dir, t: .38 }; move = dir; } else if (rep && (rep.t -= dt) <= 0) { rep.t = .11; move = dir; } flick = null; stepped = !!dir;
    if (page) {
      Object.assign(out, still()); lx = ly = 0; if (!panel.hidden && !map) strip();
      if (map) { const i = sel ? +sel.slice(1) : 0; if (move) { if (i === 4 && (move === 'left' || move === 'right')) flip(4, move === 'left' ? -1 : 1); else go(move); } if (hit('cross') || hit('r2')) flip(i); else if (hit('circle')) closeMap(); return; }
      if (!sel || !at()) mark(first()); else if (!at().classList.contains('padsel')) mark(at()); if (move) { note = ''; go(move); } if (hit('l1')) step(-1); if (hit('r1')) step(1); if (hit('triangle') && tell()) { choose(tell()); press(tell()); } if (hit('square')) dictate(true); if (hit('cross') || hit('r2')) press(at()); if (hit('circle')) { shut(); return; }
      scroll += R[1] * 1500 * dt; const px = Math.trunc(scroll); if (px) { scroll -= px; const b = body(); if (b) b.scrollTop += px; } return;
    }
    if (sel) mark(null); note = '';

    if (W.over?.mode() === 'console' || W.over?.mode() === 'crane' || W.asking?.open()) { if (hit('square')) { talking = true; W.talk?.hold(true, W.asking?.into()); } Object.assign(out, still()); lx = ly = 0; }
    if (W.asking?.pad({ hit })) return;      // somebody with a question in front of you, or the computer that holds them all (asking.js)
    if (W.over?.pad({ hit, dir, L, R, dt, pull: pad.buttons[7].value - pad.buttons[6].value })) return;      // the office has its own use for the buttons (overseer.js)

    // walking and looking
    const sit = app.seat; if (hit('l3')) M.run = true; if (L[2] < .15) { if ((idle += dt) > .12) M.run = false; } else idle = 0; const z = clamp((pad.buttons[6].value - .06) / .9, 0, 1); out.zoom += (z - out.zoom) * (1 - Math.exp(-dt * 14)); if (out.zoom < .002) out.zoom = 0; out.run = !!M.run; out.f = sit ? 0 : -L[1]; out.s = sit ? 0 : L[0];
    const full = R[2] > .97, was_ = edge; edge = clamp(edge + (full ? dt / .4 : -dt / .12), 0, 1); const near = app.camera.fov / 72, pace = LOOK * SPEEDS[M.set.speed] * near * (1 + EDGE * (edge + was_) / 2), k = 1 - Math.exp(-dt * SMOOTH); let tx = R[0], ty = R[1]; if (sit) { const q = shape(ax, ay, FINE); tx = clamp(tx + q[0], -1, 1); ty = clamp(ty + q[1], -1, 1); } if (sit && sit.t < .5) tx = ty = 0;
    const gx = lx, gy = ly; lx += (tx - lx) * k; ly += (ty - ly) * k; const mx = tx * dt - (lx - gx) / SMOOTH, my = ty * dt - (ly - gy) / SMOOTH; app.me.yaw -= mx * pace; app.me.pitch = clamp(app.me.pitch - my * pace / RISE * (M.set.flip ? -1 : 1), -1.45, 1.45);   // the exact area under the smoothed stick, so 30 and 144 pictures a second turn you equally far

    // what the buttons do
    if (W.talk?.box()) { if (hit('circle')) W.talk.shut(); else if (hit('square')) { W.talk.shut(); talking = true; W.talk.hold(true); } return; }
    if (hit('square')) { talking = true; W.talk?.hold(true); }
    if (order?.state === 'sent' && hit('circle')) return W.talk.drop();
    if (order?.state === 'ask') { if (hit('circle')) { W.talk.drop(); P.feel('no'); } else { if (hit('cross') && clock() - orderAt > .45) W.talk.send(); if (hit('triangle')) W.talk.type(); if (hit('r1') || hit('right')) W.talk.next(1); if (hit('l1') || hit('left')) W.talk.next(-1); const q = document.querySelector('#order blockquote'); if (q) q.scrollTop += (now[B.down] - now[B.up]) * 420 * dt; } return; }
    if (hit('triangle')) W.talk?.type(); if (hit('cross')) { if (app.seat && hot?.run) P.feel('pick'); W.use(); return; } if (hit('r2')) { if (app.seat && hot?.run) P.feel('pick'); W.fire(); return; } if (hit('circle') && app.seat && app.seat.t > .4) return app.stand();
    if (hit('l1')) W.wheel(-1); if (hit('r1')) W.wheel(1); for (const d of DIRS) if (hit(d)) { const key = W.table?.sitting() ? { left: 'Z', down: 'C', up: 'X', right: 'Q' }[d] : Object.keys(M.dirs).find(k => M.dirs[k] === d && (hot?.more || []).some(q => q[0] === k)); if (key) W.key('Key' + key); else if (d === 'left' || d === 'right') W.wheel(d === 'left' ? -1 : 1); }
  };
  P.dispose = () => { clearInterval(watch); ears.forEach(f => f()); timers.forEach(clearTimeout); style.remove(); card.remove(); map?.remove(); panel.querySelector('.padrow')?.remove(); Object.assign(out, still()); };
  return P;
}

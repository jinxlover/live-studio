// The game table in the loft. Only this small file is always there: the table's own parts are fetched when somebody comes up the stairs and are gone again soon after
// they have left. Without the loft in the layout nothing happens at all.
const V = new URL(import.meta.url).search;
export async function create(app, W, scr) {
  const an = W.lf?.an, T = { hot: () => null, update() {}, dispose() {}, news() {}, heard: () => false, fire: () => false, wheel: () => false, key: () => false, words: () => null, sitting: () => false }; if (!an?.game_table || !an.game_map) return T;
  const [x0, y0, x1, y1] = an.loft[0].a.box, door = an.loft[0].a.door || [x0, x1]; let P = null, coming = null, away = 0, at = null, gone = false, tries = 0, css = null;
  const near = () => { const m = app.me; return m.y > 3 && m.x > x0 - .5 && m.x < x1 + .5 && (m.z > -y1 || m.z > -y1 - 2.6 && m.x > door[0] - 1.6 && m.x < door[1] + 1.6); };
  async function come() { css ||= document.head.appendChild(Object.assign(document.createElement('link'), { rel: 'stylesheet', href: '/tabletop.css' + V })); try { const p = await (await import('./table_play.js' + V)).play(app, W, scr); if (gone) return p.dispose(); P = T.play = p; if (at != null) P.news(at); tries = 0; } catch (e) { console.warn('The game table', e); tries++; } coming = null; }
  function free() { const p = P; P = T.play = null; p?.dispose(); css?.remove(); css = null; }
  T.update = (dt, t) => { if (near()) { away = 0; if (!P && !coming && tries < 3) coming = come(); } else if (P && (away += dt) > 20 && !P.sitting()) free(); P?.tick(dt, t); };
  T.hot = () => P?.hot() || null; T.news = s => { if (s.table != null && s.table !== at) { at = s.table; P?.news(at); } }; for (const k of ['heard', 'fire', 'wheel', 'key', 'sitting']) T[k] = x => P?.[k](x) || false; T.words = () => P?.words() || null; T.dispose = () => { gone = true; free(); }; return T;
}

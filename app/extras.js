// Add-ons: things other sessions built for this hall. Each one lives in extras/<name>/ and never touches the hall's own files.
// The rules and a worked example are in docs/EXTRAS.md. If an add-on fails, it is taken out and the rest of the hall carries on.
import * as THREE from 'three';

export async function create(app, W, scr, V, put) {
  const all = new Map(), wanted = new Set(), X = { all }, ray = new THREE.Raycaster(), mid = new THREE.Vector2(); let gone = false;
  const drop = (n, e) => { const x = all.get(n); all.delete(n); if (e) { console.warn('add-on', n, e); app.toast(`The "${n}" add-on had a problem, so it was left out: ${String(e.message || e).slice(0, 120)}`, 8000); } try { x?.inst?.dispose?.(); } catch {} x?.kit.clean(); };
  const run = (n, f, ...a) => { const x = all.get(n); if (!x?.inst?.[f]) return; try { const r = x.inst[f](...a); r?.catch?.(e => drop(n, e)); return r; } catch (e) { drop(n, e); } };

  function kitFor(name) {
    const made = [], called = new Set(); let seated = false;
    const kit = {
      name, screens: scr, V, THREE, meet: W.meet,
      screen: (anchor, px = 1280, options) => kit.put(anchor, new scr.Screen(app, anchor.a, px, Math.round(px * anchor.a.h / anchor.a.w), options)),    // a picture surface that fills an anchor
      put: (anchor, screen) => { put(anchor, screen); made.push(screen); return screen; },                       // a Screen from kit.screens, hung at an anchor
      add: obj => { W.scene.add(obj); made.push({ dispose() { obj.removeFromParent(); obj.traverse?.(o => { o.geometry?.dispose(); o.material?.dispose?.(); }); } }); return obj; },
      looking: (mesh, max = 4) => { ray.setFromCamera(mid, app.camera); const h = ray.intersectObject(mesh, false)[0]; return !!h && h.distance < max; },
      close: (anchor, max = 2) => Math.hypot(anchor.position.x - app.me.x, anchor.position.z - app.me.z) < max,
      sit: (anchor, onStand) => { seated = true; app.sit(anchor, () => { seated = false; onStand?.(); }); }, stand: () => seated && app.stand(), seated: () => seated, lean: (pos, at, fov) => { if (seated) app.lean(pos, at, fov); },   // lean in over something; lean(null) sits back
     
      call: (id, anchor) => { called.add(id); return W.people.call(id, anchor); }, free: id => { called.delete(id); W.people.call(id, null); },   // a worker walks over and sits down; free sends them back to work
      tell: (id, text, wav) => W.talk.tell(id, text, wav), worker: id => W.find(id)[0] || null,
      post: (what, data) => app.post(`/x/${name}/${what}`, data || {}), pic: (id, w) => app.pic(id, w), file: f => `/x/${name}/${f}`, toast: app.toast, now: app.now, ago: app.ago,
      clean() { for (const id of called) W.people.call(id, null); if (seated) app.stand(); for (const m of made) try { m.mesh?.removeFromParent(); m.dispose(); } catch {} made.length = 0; },
    }; return kit;
  }

  X.news = state => { for (const [n, x] of Object.entries(state.extras || {})) { if (x.page && !wanted.has(n)) { wanted.add(n); (async () => { const kit = kitFor(n); try { const m = await import(`/x/${n}/page.js?v=${x.v}`), inst = (await m.create?.(app, W, kit)) || {}; if (gone) { inst.dispose?.(); return kit.clean(); } all.set(n, { kit, inst, board: m.board || null }); run(n, 'news', app.state, app.state.extras[n]?.data ?? null); if (m.board) W.news(app.state); } catch (e) { kit.clean(); drop(n, e); } })(); } else if (all.has(n)) run(n, 'news', state, x.data ?? null); } };
  X.update = (dt, t) => { for (const n of [...all.keys()]) run(n, 'update', dt, t); };
  X.hot = () => { for (const n of [...all.keys()]) { const h = run(n, 'hot'); if (h) return h; } return null; };
  X.heard = text => [...all.entries()].some(([n, x]) => x.kit.seated() && taken(run(n, 'heard', text))); X.fire = () => { for (const [n, x] of [...all.entries()]) if (x.kit.seated()) run(n, 'fire'); };
  const taken = r => r === true || !!r?.then;
  X.key = code => [...all.keys()].some(n => run(n, 'key', code) === true);

  // ---- a project's own board: page.js exports board = { project, draw(screen, data, help) } and gets that bay's big screen
  const boardOf = p => { for (const [n, x] of all) if (x.board?.project === p.name && app.state.extras[n]?.data) return [n, x]; return null; }, help = p => ({ font: scr.font, night: scr.night, colour: p.colour, ago: app.ago, now: app.now });
  X.board = (screen, p) => { const b = boardOf(p); if (!b) return false; try { b[1].board.draw(screen, app.state.extras[b[0]].data, help(p)); return true; } catch (e) { drop(b[0], e); return false; } };
  X.boardName = p => boardOf(p)?.[0] || null; let near = null;
  X.closeUp = p => { near ||= { c: Object.assign(document.createElement('canvas'), { width: 1600, height: 900 }), show(sig, draw) { const k = p.name + JSON.stringify(sig); if (k === this.k) return; this.k = k; const g = this.c.getContext('2d'); g.save(); g.clearRect(0, 0, 1600, 900); draw(g, 1600, 900, []); g.restore(); this.url = this.c.toDataURL('image/png'); } }; return X.board(near, p) ? `<img class="chart" src="${near.url}" alt="">` : ''; };
  X.dispose = () => { gone = true; for (const n of [...all.keys()]) drop(n); };
  return X;
}

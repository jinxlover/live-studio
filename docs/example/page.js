// Guestbook: sit at the meeting table, say something with V or T, and it is written on the wall.
export async function create(app, W, kit) {
  const { font } = kit.screens, meet = kit.meet, wall = kit.screen(meet.screen, 1600);
  let lines = [], mate = null;
  const draw = () => wall.show(['guestbook', lines], (g, w, h) => {      // drawn again only when the first argument changes
    g.fillStyle = '#10151b'; g.fillRect(0, 0, w, h); g.fillStyle = '#ffd9a0'; font(g, 92, 700); g.fillText('Guestbook', 80, 150);
    g.fillStyle = '#f2ece2'; font(g, 58, 500); lines.forEach((l, i) => g.fillText(l.text, 80, 270 + i * 96, w - 160));
  });
  const sitDown = () => { mate = app.state.projects.flatMap(p => p.workers).find(w => w.state === 'working')?.id || null; if (mate) kit.call(mate, meet.mate); kit.sit(meet.seat, () => { if (mate) kit.free(mate); mate = null; }); };
  return {
    news(state, mine) { lines = mine?.lines || []; draw(); },            // every change in the studio, and what engine.py's read() gave
    hot: () => !kit.seated() && kit.close(meet.seat, 2.2) ? { say: 'Sit down', run: sitDown } : null,
    async heard(text) { const r = await kit.post('sign', { text, worker: mate }); if (r.ok && mate) kit.tell(mate, r.say, r.wav); },
  };
}

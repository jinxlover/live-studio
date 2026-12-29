// the voice is pretend: what the page would have asked it is kept in window.SAID, and nothing is spent
{ const f = window.fetch; window.SAID = []; window.fetch = (u, o) => { if (String(u).startsWith('/talk/say')) { SAID.push(JSON.parse(o.body)); return Promise.resolve(new Response('{"say":"(pretend answer)","wav":0}\n{"end":true}\n')); } return f(u, o); }; }

# Add-ons

An add-on is a folder, `extras/<name>/`, that adds something to the hall without touching the hall's files. It loads by itself,
reloads by itself when you save, and if it breaks it is taken out while the hall carries on. Names: small letters, digits, `-`, `_`.

```
extras/guestbook/
  page.js      what you see and use       (runs in the page)
  engine.py    its data and its memory    (runs in the engine; optional)
  DRAFT        while this file exists, only hidden test copies show the add-on
```

**Start from [`docs/example/`](example/)**, a guestbook at the meeting table, about 40 lines, tested. `DRAFT` has to be there first, or the
half-finished add-on shows up around the user. In Git Bash, from the studio's folder, as one command:

```bash
mkdir extras/guestbook && touch extras/guestbook/DRAFT && cp docs/example/* extras/guestbook/
```

Delete `DRAFT` when the add-on is good enough for the user to walk into.

## page.js

```js
export async function create(app, W, kit) {
  // build your things here, once
  return {
    news(state, mine) {},   // something changed. state: the whole studio. mine: what your engine.py's read() gave, or null
    update(dt, t) {},       // every frame. Keep it tiny
    hot() {},               // what E does right now: { say: 'Sit down', run: () => ... }, or null
    key(code) {},           // a key went down ('KeyG'). Return true if it was yours
    heard(text) {},         // seated only: what the visitor said or typed. Return true (or be async) to take it
    fire() {},              // seated only: left click
    dispose() {},           // you are being taken out. Things made with kit are cleaned up for you
  };
}
```

Every one of them is optional. `three` can be imported as `kit.THREE`.

- `news` comes when something in the studio changed, not on a clock. Something that ticks belongs in `update`, which should then draw at most
  once a second: `surface.show` skips the work while its `signature` is the same.
- `heard` gets what the visitor spoke (V held) or typed (T) while they sit at your place. If you don't return `true` or a promise, the words
  go to the worker they face, as anywhere else in the hall.

### What `state` holds

`state.projects` is a list of bays: `name`, `colour`, `workers`, `t` (last sign of life) and `feed` (see [FEED.md](FEED.md)) if it has one. A worker has:

| Field | Holds |
|---|---|
| `id`, `name`, `project` | who it is. `kit.call`, `kit.tell` and `kit.worker` want the `id` |
| `state` | `working`, `testing`, `waiting` (finished its turn: free), `stuck` (needs an answer) or `done` (closed). The hall counts working and testing as "at work" |
| `q` | the question it asked you, or nothing: `t`, `text`, `about`, `options` (`label`, `line`), `wait` (it can wait), `window` (only Claude's own window can answer it), `box` (a question from an open box in Claude) |
| `where` | `desk`, `break` (the break room) or `lounge` |
| `doing`, `kind` | one plain line, and its sort: `write`, `read`, `run`, `test`, `web`, `think` |
| `plan`, `step`, `recap` | its steps (`text`, `state`), the one it is on, its own summary (`text`, `t`). Any of them can be missing |
| `shots`, `events` | pictures (`id`, `t`, `text`) and the last things it did (`t`, `kind`, `text`), oldest first |
| `helpers` | its helper agents: `id`, `name`, `doing` |
| `t`, `since`, `open` | last activity, when it started, whether words can reach it |

Also in `state`: `finished` (sessions that left for good), `usage` (the plan meter, see [METER.md](METER.md)), `extras`. All times are seconds since 1970, like `kit.now()`.
`app` and `W`, the visitor and the hall, are described in [CHANGING.md](CHANGING.md#the-page). Read from them; change only what is yours.

### What kit gives you

| Call | Does |
|---|---|
| `kit.screen(anchor, pixels, options)` | hangs a picture surface that fills an anchor, `pixels` wide. `options`: `{ glow: 1 }` how bright, `{ flat: true }` lit by the room like paper instead of glowing, `{ solid: true }` with flat: no see-through parts |
| `surface.show(signature, draw, pictures)` | draws it. Runs `draw(g, w, h, images)` only when `signature` changed. `pictures`: `[[id, width], ...]` |
| `kit.screens.font(g, size, weight)`, `kit.screens.night(g, w, h)` | the hall's lettering (sets `g.font`) and its night-blue background. On a screen 1600 wide, 90 for headings and 58 for text reads well from a chair. Ink `#f2ece2`, warm `#ffd9a0`, quiet `#9fb0bd` |
| `kit.add(object3D)` | puts your own model in the hall |
| `kit.looking(mesh, metres)`, `kit.close(anchor, metres)` | is the visitor aiming at it, or standing near it |
| `kit.sit(anchor, onStand)`, `kit.stand()`, `kit.seated()` | sits the visitor down. E or any walking key stands them up, and `onStand` (optional) tells you |
| `kit.lean(position, lookAt, fov)`, `kit.lean(null)` | seated: eases the view in over something, and back |
| `kit.call(workerId, anchor)`, `kit.free(workerId)` | a worker walks over and sits down; free sends them back. `false` if they aren't here |
| `kit.tell(workerId, text, wav)` | a worker says this, with subtitles; `wav` from `studio.talk.speak` |
| `await kit.post(what, data)` | asks your engine.py |
| `kit.pic(id, width)`, `kit.file(name)` | address of a picture, or of a file in your folder |
| `kit.toast(text)`, `kit.now()`, `kit.ago(time)` | a short note on screen, the time in seconds since 1970, and "3 minutes ago" for such a time |

An **anchor** is a place in the hall: `anchor.position`, `anchor.quaternion`, and its size in `anchor.a` (`w`, `h`, `d`).
Free for add-ons: the meeting corner by the entrance, `kit.meet` = `table` (top centre, 1.1 × 1.0 m clear), `seat` (visitor),
`mate` (worker), `screen` (3.0 × 1.69 m on the wall). **One add-on at a time sits there.** For another place, mark an anchor of your own in `build/hall.py` ([CHANGING.md](CHANGING.md#models-and-light)).

Units are metres, y is up, and the hall runs from the entrance (z = 9) toward the big wall (z below zero). `app.me` is the visitor.

## engine.py

```python
def read():                       # every 2 seconds; must be quick. Return a small dictionary, or None
def post(what, data, studio):     # answers kit.post(what, data). Return a dictionary
def close():                      # optional: a newer version of this file is taking over
```

- `studio.talk.speak(worker_id, text)` makes that worker's voice say it and returns a number for `kit.tell`.
- `studio.pics.add(path, None, "caption")` registers a picture file and returns a record; its `id` goes to `kit.pic`.
- If `read()` returns `"project"` and `"say"`, that project's workers know it too, and can answer questions about it.
- Save your own files inside your own folder. Slow work goes in a thread of your own; `read()` only hands over the last result.
- `print` goes to `studio.log`. An error is logged once and `read()` is tried again after 20 seconds.
- The page can fetch your files at `/x/<name>/<file>`, never `.py` files or names that start with a dot.

## A project's own board

Export `board`, and the big screen of that project's bay is yours. E there shows the same drawing large in the panel.

```js
export const board = { project: 'My Game', draw(screen, data, help) { screen.show([data.sold], (g, w, h) => { ... }); } };
```

`data` is what `read()` gave; while it is null the bay shows its pictures as usual. `help` has `font`, `night`, `colour`, `ago`, `now`.

## See it without disturbing anyone

From `build/`, in Git Bash. Use a port of your own, 8811 or higher, so tests don't meet:

```bash
DRAFTS=guestbook PORT=8811 ./look.sh shots/g.jpg "4.4,1.68,7.6,-90,0"     # a picture: x, eye height, z, yaw, pitch (degrees)
DRAFTS=guestbook PORT=8811 ./drive.sh tests/table.json                    # plays a visitor and prints what happened
```

The view in the first line looks at the meeting corner. Paths of pictures start in `build/`. What your engine.py prints, and its errors, are in
`build/tests/dev-8811.log`, not in `studio.log`.

**The private engine stays up for about 3 minutes and is used again by the next test on that port.** It keeps the `DRAFTS` it started with and its
old engine files, so after changing those, take the next port. Your `page.js` and `engine.py` are loaded again by themselves.

`tests/table.json` sits down, calls a worker, speaks, leans in and stands up: copy it and change the steps. It is a list, one step per entry:

| Step | Does |
|---|---|
| `{"js": "...", "name": "seat"}` | runs one expression in the page and prints the answer. Several things: `"(a(), b(), c)"`, no `;` |
| `{"until": "...", "limit": 15000}` | waits until the expression is true; prints YES or NEVER |
| `{"wait": 1500}` | milliseconds |
| `{"key": "KeyE"}` | presses a key; `"only": "keyDown"` holds it |
| `{"type": "some text"}` | types into the open box |
| `{"mouse": [640, 360], "click": true}` | moves the pointer, and clicks |
| `{"shot": "shots/g.jpg"}` | a picture |

A run is stopped after 80 seconds; `LIMIT=200` in front allows more.

## Before you delete DRAFT

- [ ] Looked at pictures of it from where the visitor stands, near and far.
- [ ] It says something sensible with no data, old data, and nobody at work.
- [ ] Nothing in it was invented, and nothing came from a chat.
- [ ] It costs no frames: in the `info` line of `look.sh`, compare the same view with and without `DRAFTS`. On a busy PC both are low, and only the difference counts.
- [ ] Told the user in one message: its name, and what to do with it.

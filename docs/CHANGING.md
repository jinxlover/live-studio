# Changing the hall itself

Most things don't need this: see [EXTRAS.md](EXTRAS.md) first. Commands are for Git Bash, run from `build/`.

## The way every change goes

1. **Edit in `build/dev/`.** It is a full copy of the page. `app/` is what the user is standing in.
2. **Look at it hidden and silent.** Both tools start a private engine on their own port, and it stops by itself.
   ```bash
   ./look.sh shots/a.jpg "0,1.68,9,0,8" shots/b.jpg "-3.5,1.68,6,60,6"     # pictures from: x, eye height, z, yaw, pitch
   ./drive.sh tests/table.json                                             # plays a visitor and prints what happened
   ```
   `./locked.sh <command>` waits until nobody else on this PC is baking or looking: put it in front when several sessions work here at once. It also waits while somebody plays
   Ship Wrecker, and refuses while GTA is open. Pages and buttons can be tested meanwhile: `NODRAW=1 tests/padrun.sh <port> <test.json>` draws no 3D and leaves the graphics card alone.
   The last line of `look.sh` has frames a second, triangles, draw calls and textures. Errors in the page are printed.
3. **Copy only the files you changed** to `app/`, after `diff -rq dev ../app` showed that only yours differ. One quick step: files that arrive one by one rebuild the hall several times.
4. **Check `studio.log`** and `curl http://127.0.0.1:8791/hello`.

| You changed | What the user sees |
|---|---|
| `world.js`, `screens.js`, `people.js`, `helpers.js`, `talk.js`, `things.js`, `sound.js`, `rest.js`, `extras.js`, `pad.js`, `overseer.js`, `overwall.js`, `overrig.js`, `overseer.css`, `asking.js`, `summon.js`, anything in `assets/` | the hall is rebuilt around them within seconds; they stay where they stand. While they sit at a table it waits until they get up |
| `main.js`, `index.html`, `style.css` | nothing until the page reloads. Raise `version` in `app` (`main.js`) and the check at the top of `world.js` together, and an open studio reloads itself once |
| `server.py`, `talk.py`, `post.py`, `rest.py`, `names.py`, `away.py`, `usage.py`, `box.py`, `studio.json` | the engine tries the new version in a separate process, and restarts into it only if it starts. The page reconnects by itself |
| `program/LiveStudio.cs` | the next time it is opened. Build with `program/build.cmd`; a running exe can be renamed, not overwritten |
| `extras/*` | only that add-on reloads |

Try an engine change yourself before you walk away: `python server.py --check` from the studio's folder prints `ok`.

## The page

`main.js` is a small, steady shell: window, renderer, walking, hint line, panel, connection. It builds a **world** from `world.js`, and
swaps in a newer one while the old one is still showing. So every module is `create(app, W, ...)`, gives back `update` and `dispose`,
and leaves nothing behind: no listeners, timers, textures or sounds.

| File | Holds |
|---|---|
| `world.js` | the hall, bays, desks, screens, what E does where, the panels' text |
| `screens.js` | everything drawn on screens and signs |
| `people.js` | the workers: where they go, how they move, their name cards |
| `talk.js` | microphone, subtitles, voices, order cards |
| `helpers.js` | the drones of helper agents: their fixed places beside a desk, how they give way to each other, their faces (one picture for all) and signs. Test: `tests/drones.js` |
| `sound.js`, `things.js` | footsteps and room sound; the centrepieces and small props |
| `rest.js` | the break room: [BREAKROOM.md](BREAKROOM.md) |
| `extras.js` | loads add-ons and gives them `kit` |
| `pad.js` | the PS5 controller, and the pictures of its buttons: [CONTROLLER.md](CONTROLLER.md) |
| `overseer.js`, `overwall.js`, `overrig.js`, `overseer.css` | the office over the entrance: [OVERSEER.md](OVERSEER.md) |
| `summon.js` | calling a worker up to your office for a meeting. Also in [OVERSEER.md](OVERSEER.md) |
| `asking.js` | questions for the visitor: who walks up, the card, the desk computer. Also in [OVERSEER.md](OVERSEER.md) |

`window.app` in the page: `state` (what the engine sent), `me` (the visitor), `world`, `toast()`, `post()`, `pic()`. A world has `W.people`,
`W.talk`, `W.sound`, `W.wall`, `W.rest`, `W.extras`, `W.over`, `W.find(workerId)`, and anchors by name in `W.fr.an` (entrance) and `W.rs.an` (break room).

The hall is as long as the work needs, two bays to a section. It grows at once and shrinks after a quarter of an hour. Any Claude process the engine
starts has to run in the folder `voice/`: elsewhere it counts as a worker and gets a desk.

An engine on any other port than the one in `studio.json` is a test: it shows the user's break room and names but writes nothing there, and nobody
thinks or picks a name. Switches in the environment: `STUDIO_REST` (a room of its own, which is alive), `STUDIO_USAGE` (another file for the meter),
`STUDIO_CLAUDE`, `STUDIO_CONFIG`, `STUDIO_EXTRAS` and `STUDIO_VOICE` (other folders and settings, see `demo/demo.py`); `PORT`, `APPDIR` (another copy than `dev`), `W`, `H`, `WAIT`, `LIMIT` (seconds), `DRAFTS`, `JS`
(look: run this and print it), `PRE` (drive: run this file before the page), `MIC` (drive: a 48 kHz wav the microphone hears).

## Pictures and films for other people

Never from the real hall: it shows the user's own projects, pictures and plan. `demo/demo.py` runs the same hall with pretend workers.

```bash
PORT=8824 python ../demo/demo.py --quiet                                   # the demo's engine, without a window
PORT=8824 W=1920 H=1080 node film.mjs tests/route0.json shots/film.mp4     # films a walk, one exact frame after another
```

The demo never sends anything: orders and answers only pretend to arrive. `--free 6` adds six people who have finished, `--permit` one who waits for
your OK, `--names` lets them pick names. `STUDIO_APP` points it at another page folder (`build/dev`), `STUDIO_SERVER` at another engine file.

The whole short film: `./locked.sh bash film/all.sh` films every shot in `film/`, `film/cut.py` puts them together with the tune in `film/music/`.
Only things that were really said in the hall go in as words. `--calm` gives the demo a crew without questions.

The route is a list of places with times, and things to do on the way: see the top of `film.mjs`.

## Graphics memory

About 470 MB counted by the page itself at 1920 × 1080 (2026-12-29, with the loft). Windows counted 690 for the whole browser before that, of which an empty browser is 85. To see what takes it: run `drive.sh` with `PRE=tests/gpu.js` and
print `gpuReport()`. What keeps it low: one smoothed colour buffer in a compact format (`main.js`), baked light in four bytes a point, canvases
in normal memory (`willReadFrequently`). A new screen of 1024 × 576 costs 3 MB, a baked light map 16.

## Models and light

Everything is made by script, so it can be made again. Blender 5.2, always headless:

```bash
./final.sh out_final 2048 150                          # the whole bake, in four runs of a minute or two; the clean result lands in out_finalc
NEW=office GOON=1 PARTS=office ./final.sh out_final 2048 150                  # one module built anew, the rest as it was
python join.py ../../dev                               # model, layout and light together into the page
```

Run them in `build/loft/room/`. `denoise.py` takes the speckle out and keeps the shadows (`clean_light.py` is the older way).

- **`hall.glb`, `layout.json` and all `light_*.hdr` belong together.** Never mix two bakes: Blender numbers rounded edges differently on every run, so the
  places in the light no longer fit. That is why the shapes are saved once (`shapes.pkl`, `uv_*.npy` in `out_final`) before the light is baked in parts.
- **Rebuilt light costs 117 MB until the old one is let go.** `letGo()` in `world.js` does that three seconds after the swap. A big file is known by its address and size.
- `hall.py` builds eight modules (`rest`, `front`, `office`, `loft`, `seg` repeated down the hall, `end`, `deskL`, `deskR`) with `kit.py` and bakes their light.
  Always bake all of them: light goes from one into the next.
- In Blender x is across, y down the hall, z up. In the page that is (x, z, −y): the entrance wall is at z = 11, the break room behind it up to z = 19.8, the big wall far below zero.
- `k.anchor("name", matrix, w=, h=)` marks a place the page can use; `k.solid(...)` is something you can't walk through.
- `office.py` makes the overseer's cabin and its stairs, a module of its own that `hall.py` puts in: [OVERSEER.md](OVERSEER.md)
- `loft.py` makes the room with the game table, above the break room: [TABLETOP.md](TABLETOP.md). It isn't drawn while you are down in the hall.
- `heroes.py` (centrepieces), `props.py` (chair, drone), `worker.py` (the people) and `moves.py` (their movements in the break room) write the other
  `.glb` files. The last two need Mixamo clips.
- Surfaces are drawn by code in `studio.tx.js` with the `loom` skill.
- Name one question before each bake. Never two graphics card jobs at once.

## Before you call it done

- [ ] Pictures from where the user stands, compared with the ones from before.
- [ ] 60 frames a second, and graphics memory under about 700 MB (`drive.sh` in one window, `tests/vram.ps1` in another).
- [ ] The hall was swapped once while the page was open, and nothing doubled: `tests/swaploft.sh` for new models and light, `tests/leak.sh` for the memory.
- [ ] Anything somebody can choose shows what is marked with a controller, too: `body.pad` in the styles. A browser's own focus ring isn't seen there.
- [ ] Nothing in `build/` that only you needed.
- [ ] If a document here is now wrong, it is fixed too.

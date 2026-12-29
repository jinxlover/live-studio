# Working on Live Studio

A 3D hall the user walks around in to watch, question and steer their Claude sessions. **They are often inside it while you work.**
Everything in `app/` changes around them the moment you save it. Read this page, then only the document for your job.

| Your job | Read | You may write in |
|---|---|---|
| Show something new in the hall (a board, a table, a thing to use) | [docs/EXTRAS.md](docs/EXTRAS.md) | `extras/<your name>/` only |
| Show your project's pictures, progress or play button | [docs/FEED.md](docs/FEED.md) | your own project's feed folder |
| Change the hall, the engine, models, light or voices | [docs/CHANGING.md](docs/CHANGING.md) | `build/dev/`, then `app/` |
| Leave something in the break room, or change how it works | [docs/BREAKROOM.md](docs/BREAKROOM.md) | `python board.py`, nothing else |
| Change the overseer's office: its window, zoom, console or cabin | [docs/OVERSEER.md](docs/OVERSEER.md), then CHANGING.md | `build/dev/`, then `app/` |
| Change the game table in the loft, or write a story for it | [docs/TABLETOP.md](docs/TABLETOP.md), then CHANGING.md | `build/dev/`, then `app/`; `tabletop/campaigns/<name>/` |
| Know what is read, shown and kept private | [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) | |

Not sure which? It is an add-on. Most ideas fit in one.

## Rules that always hold

1. **Everything shown is real.** No invented progress, workers, pictures or numbers. If something is old or missing, say so.
2. **Never show or speak what was typed in a chat.** Session names, plan steps, one-line summaries, short activity lines and pictures
   are fine. Nothing else from a transcript.
3. **An order is sent only when the user confirms it**, word for word. Never send one yourself, not even to test: use your own session.
4. **Nothing unfinished goes into `app/`.** Test in a hidden copy first (one command, see CHANGING.md).
5. **Light on the graphics card.** Games and Unreal need it: 60 frames at most, almost nothing when the window isn't in front,
   under about 700 MB in all (732 at the game table with a decoration on, 2026-12-29: there is no room left). Draw a screen again only when what it shows has changed.
6. **Test invisibly and muted.** Never open the user's window, take the mouse or keyboard, or play sound. Close what you started.
7. **Nothing personal goes public.** `extras/`, `rest/`, `tabletop/save/`, any campaign marked `"share": false`, `usage.json`, `studio.json`, logs, `window/` and test pictures stay on this PC.
8. **Nothing the workers do of their own is premade.** No lists of things to do, say, draw or be in the break room, and none of names to pick from,
   not even as examples. The user's own rule.
9. **Readable from where you stand.** Few words, big, plain. If it needs a paragraph, put it in the panel that E opens.
10. **It should look like it belongs.** Oak, brick, dark steel, warm evening light, night-blue screens. No default grey boxes, no
   game-show styling. If it looks cheap, do it again before you show it.

## Asking the user something, from any session

Whoever needs an answer walks up to the user in the hall and shows the choices. The hall reads that from your session, so there is nothing to call:

- End your turn with your question and its choices as you normally do (`wrap_up` with `ask` and `actions`, or `AskUserQuestion`).
  A box from `AskUserQuestion` can only be answered in its own window, so `wrap_up` is better.
- Ask only what you can't decide yourself. "What should I do next?" isn't a question here: it counts as free, and nobody walks up with it.
- Short labels, and one decision at a time: they are read from two metres away. The answer reaches you as a message from "Live Studio", in the user's words.

## Who does what

If one session looks after the hall's own files, message it with SendMessage and say what you need, not how to build it. If there is none, follow
CHANGING.md.
Two sessions never edit the same file at once: before copying over `build/dev/` or `app/`, run `diff -rq build/dev app`. A file that differs is
somebody's unfinished work: ask, don't overwrite.

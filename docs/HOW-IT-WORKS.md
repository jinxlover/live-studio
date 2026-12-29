# How it works

```
Claude Code's own files ──┐
project feeds ────────────┼─► server.py ──(live)──► the page in the desktop program
extras/*/engine.py ───────┘      ▲  │
                                 │  ├─► talk.py   hears you, thinks with a small Claude, speaks
                                 │  ├─► rest.py   the minds in the break room
                                 │  ├─► names.py  lets everybody pick a name
                                 │  ├─► usage.py  asks how much of the plan is used
                  what you say ──┘  └─► post.py   carries confirmed words to the real session
```

## What is read, and what is shown

| Read on this PC | Shown in the hall |
|---|---|
| `~/.claude/sessions/*.json`: which sessions are open | a person at a desk, with the name they picked and the session's title beside it |
| the last part of each session's own record | which tool it is using, in plain words; its plan steps; its one-line summary; pictures it made or opened |
| helper agents' records | small drones beside their boss |
| the app's list of recent sessions | people in the lounge: closed, but busy in the last 24 hours |
| project feeds | goal, stages, pictures, the portal |
| Claude Code's own answer to `/usage` | the meter over the entrance: [METER.md](METER.md) |

**Never shown, spoken or passed on:** what anybody typed in a chat, what Claude answered there, file contents, commands, screenshots
taken of a browser or the desktop, and `*.key` files, which aren't opened at all.

The engine listens on 127.0.0.1 only and wants a key that is new at every start. The page can ask only for pictures the engine has
registered, by number, never by path. The engine stops 3 minutes after the last window has closed.

## What a person is doing

| In the hall | Means |
|---|---|
| typing or reading at the desk | working |
| standing at the bench | testing |
| at the whiteboard | thinking about the plan for more than a few seconds |
| turned to you, leaning back | finished its turn, and free for new orders |
| walking up to you with a card | asked you something and can't go on without an answer |
| standing with an arm up | the same, while somebody else is at your side with a question, or the box is open in Claude's own window |
| in the break room | nothing to do for 12 minutes, but still open: [BREAKROOM.md](BREAKROOM.md) |
| on the sofas by the entrance | its session was closed a short while ago |
| a card under "Clocked out" in the break room | finished for good |

A session's bay comes from `studio.json`: first `projects` (part of the session's name or folder), then the folder it works in.

## Names

Everybody in the hall picks their own name. `names.py` asks each worker once, while somebody is in the hall: a small Claude without tools gets that
worker's real record, writes down the six names it would think of first, may take none of them, and picks another one with a reason of its own. A name
that is taken, sounds like a taken one, repeats the session's title or project, or can't be called out is refused, and it picks again. It keeps the name for good.
Ask somebody why they are called that: they know.

- In the state, `name` is the picked name and `title` is the session's title. Until somebody has picked, both are the title. **Find people by `id`,** never by name.
- Names and reasons are in `rest/names.json`, on this PC only.
- You are a session and want to pick your own? `python board.py name "..." --what "why"`. It replaces the one that was picked for you.
- `studio.json`: `"names": { "choose": true, "model": "sonnet" }`. Off: everybody goes by their session's title.

## Talking

Start with a name and that worker answers from wherever you are, over the suit's radio. Names that were heard a little wrong still work. At the board you
can say "tell Brindle to ...", and the card goes to Brindle.


Hold V, and your words are turned into text on this PC by a speech model on the processor; the sound is never stored or sent. The text
goes to a small Claude (`talk_model`, Haiku by default) that plays that worker. It has no tools and knows only what the hall shows.
This uses a little of your Claude plan. Answers are spoken by Windows' voices, or natural ones if you add them ([SETUP.md](SETUP.md)).

The board at the entrance answers for everyone at once.

## Orders

1. You say what you want. The worker repeats it back, and a card shows **your exact words** and who gets them.
2. Nothing is sent until you confirm. "Everyone" and whole projects ask a second time.
3. `post.py` keeps one messenger, a headless Claude whose only tool is `SendMessage`. Every send stops at the engine, which lets through
   only the message you confirmed, with your words put in place of whatever the messenger wrote.
4. The session gets it as a message from "Live Studio", with a line saying these are your own words. What it sends back to
   "Live Studio" is spoken aloud by that worker.

A message like that can't approve a permission prompt: that still happens in the session's own window. A closed session can't get one.

## Questions

Somebody who asks you something walks over, wherever you stand. You answer there, at the overseer's console, or at the computer on the office
desk (`asking.js`, all three): with one of their choices, in your own words, or both. "B, but smaller" is B with your words added; "not the big one"
picks nothing and goes to them as you said it (`which()`; `build/tests/which.mjs` tries it).

- A worker carries `q`: `t`, `text`, `options` (`label`, `line`), `about`. `wait` marks one that has time, `window` one that can only be answered in
  Claude's own window, and `permit` one that waits for your OK there. They still come over for those, but the hall never approves anything.
- `POST /answer` takes `{id, t}` with `pick` (0 is A), `text`, or both, or `later: true` for "not now". `t` has to be that of the open question.
- A question goes to the session with the answer, through the same messenger as an order.

## Put away

`POST /away` with `{ids}` or `{project}` clears people out of the hall, and `back: true` brings them back. Somebody who is at work stays. Whoever
starts working again comes back alone. What was put away is kept in `rest/away.json` (private).

**If you are a session and a message from "Live Studio" arrives:** it is what the user just said to you in the hall. Do it as part of your
work, within your own permissions, and answer with SendMessage to "Live Studio" in one or two short sentences that sound right aloud.

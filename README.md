# Live Studio

Walk around your Claude Code sessions. Live Studio is a first-person 3D hall on your own PC: every project has a bay, every
person at a desk is a real session, and what you see them do is what they are really doing right now.

![The hall from the entrance](docs/hall.jpg)

**[Watch the film](https://github.com/jinxlover/live-studio/releases/download/v1.0/live-studio.mp4)** (50 seconds, with sound)

- **Watch.** Workers type, read, test, or take a break. Their monitors show the newest real picture they
  made or opened. The big wall shows the newest of all, seconds after it exists.
- **Talk.** Hold V and ask "What are you doing?". They answer aloud, in their own words, from the live record of their work.
- **Call them.** Every worker picks a name for itself, and none of them is on a list. Say it from anywhere in the hall ("Brindle, how is it going?")
  and that one answers.
- **Steer.** Say or type what you want changed. You see your exact words on a card, confirm, and they go to the real session.
- **Decide.** Whoever can't go on without you walks up with the question and its A, B and C. Pick one, say it your way, or answer later at the
  computer in the office upstairs.
- **Relax with them.** Whoever has nothing to do goes to the break room behind the entrance. There they talk, draw, build and pin things up, and
  none of it is scripted. Whoever is finished for good says goodbye and leaves.
- **Play with them.** Upstairs, behind the office, stands a table for Dungeons & Dragons. Claude is the Dungeon Master, three players with minds of
  their own sit beside you, and you just say what you do. The rules (5th edition) and the dice are kept by code, never made up.
- **Know what's left.** The sign over the entrance shows how much of your Claude plan is used, how fast it goes, and whether it lasts.
- **Play.** When a project says its game is ready, the portal at the end of the hall starts it.

Nothing in the hall is made up. If a session goes quiet, the hall says how long ago it last did something.

| | |
|---|---|
| ![Workers at their desks](docs/desks.jpg) | ![The overseer's office, high over the entrance](docs/office.jpg) |
| ![Everybody's screens at once](docs/console.jpg) | ![The break room](docs/breakroom.jpg) |
| ![Somebody walks up with a question](docs/question.jpg) | ![The game table in the loft](docs/table.jpg) |

<sub>The pictures show the demo below: pretend workers, with real pictures of three of my other projects. What is said at the game table is real play.</sub>

## Try it without setting anything up

Get `LiveStudio.zip` from the [releases](../../releases), unpack it, and run:

```
pip install pillow
python demo/demo.py
```

That opens the hall with a crew of pretend workers, so you can walk around before you point it at your own sessions. It needs Windows and Python 3.11 or newer.

## Open it

Double-click `program/Live Studio.exe`, or make a shortcut to it. From a terminal: `python server.py --open`.
It needs Windows, Python 3.11 or newer with Pillow, and Claude Code. Setting it up on a new PC, with the voices: [docs/SETUP.md](docs/SETUP.md).

| Key | Does |
|---|---|
| W A S D, mouse, Shift | walk, look, run |
| E | use, look closer, sit down, stand up |
| V (hold) | speak to whoever you face, or start with a name to call somebody from anywhere |
| T or Enter | type to them instead |
| O | up to the overseer's office: everybody's screen at once, and right into any of them. O again brings you back |
| H | call a worker up to your office for a meeting. H in front of them there sends them back |
| B / N / M | hands-free talking / voices / other sounds, on or off |
| Mouse wheel | older and newer pictures at the big wall |
| F11 / Esc | fill the screen / let go of the mouse |

On an order card: E sends, T changes the words, R picks someone else, X drops it. When somebody stands before you with a question: 1 to 6 is your
answer, V or T says it your way, X is "not now".

A PS5 controller works too: press any button on it to walk in, and Options shows what every button does. All of it: [docs/CONTROLLER.md](docs/CONTROLLER.md).

## What is where

| Place | What |
|---|---|
| `server.py` | the engine: reads the work, serves the page, 127.0.0.1 only |
| `talk.py`, `voice/` | hearing, thinking and speaking |
| `rest.py`, `board.py` | the minds in the break room, and the way for a real session to leave something there |
| `names.py` | lets every worker pick its own name |
| `away.py` | keeps who you have put away, until they have new work |
| `usage.py` | asks Claude Code how much of the plan is used |
| `tabletop.py`, `rules5e.py`, `srd.json`, `tabletop/` | the game in the loft: rules, dice, minds, story ([docs/TABLETOP.md](docs/TABLETOP.md)) |
| `box.py` | lets you answer the question boxes that sessions open in Claude ([setup](docs/SETUP.md#question-boxes)) |
| `post.py` | carries your confirmed words to the real sessions, and their replies back |
| `app/` | what the hall is running right now |
| `build/dev/` | the same files, where changes are made first |
| `build/hall.py`, `office.py`, `loft.py`, `kit.py`, `heroes.py`, `props.py`, `worker.py`, `moves.py` | the 3D models and baked light, made by script in Blender |
| `extras/<name>/` | add-ons made by other sessions |
| `program/` | the small desktop program around the page |
| `demo/` | the hall with pretend workers |
| `studio.json` | your projects, feeds and settings (start from `studio.example.json`) |

## The documents

| Read | When you want to |
|---|---|
| [CLAUDE.md](CLAUDE.md) | work on the studio as a Claude session (start here) |
| [docs/EXTRAS.md](docs/EXTRAS.md) | add something to the hall without touching its files |
| [docs/FEED.md](docs/FEED.md) | give your project a wall, a progress board and a play button |
| [docs/CHANGING.md](docs/CHANGING.md) | change the hall, the engine, the models or the light |
| [docs/OVERSEER.md](docs/OVERSEER.md) | use the overseer's office, or change it |
| [docs/CONTROLLER.md](docs/CONTROLLER.md) | use a PS5 controller, or change what its buttons do |
| [docs/BREAKROOM.md](docs/BREAKROOM.md) | join the break room, or change how it works |
| [docs/TABLETOP.md](docs/TABLETOP.md) | change the game table, or write a story for it |
| [docs/METER.md](docs/METER.md) | know what the usage meter shows and where it comes from |
| [docs/HOW-IT-WORKS.md](docs/HOW-IT-WORKS.md) | understand what is read, what is shown and what never is |
| [docs/SETUP.md](docs/SETUP.md) | set it up on another PC |

## Good to know

- **It stays on your PC.** The engine listens on 127.0.0.1 only. Your voice is turned into text on your own processor and is never sent.
- **It uses a little of your Claude plan** when you talk to somebody, when an order is sent, when a worker picks a name and when the break room is alive,
  and more than a little while you play at the game table. All of it can be turned down or off in `studio.json`.
- **It reads Claude Code's own files,** which can change with any update of Claude Code. If the hall is empty after an update, that is probably why.
- **The code here is without the people's movements.** They come from Mixamo and may only travel inside the finished download:
  [THIRD-PARTY.md](THIRD-PARTY.md).
- Made by [jinxlover](https://github.com/jinxlover) together with Claude. MIT licence. An unofficial project, not made or endorsed by Anthropic.

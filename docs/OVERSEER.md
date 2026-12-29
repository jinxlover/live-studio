# The overseer's office

A cabin over the entrance. From its window you see the whole hall and can go right into anybody's monitor in one move. The left half of the front is
a wall of screens with everyone on it at once. It has a chair and a button of its own; the desk is for meetings, questions and the computer.

![The console](console.jpg)

## Using it

**O** takes you up from anywhere, and back to the very spot you left. The stairs in the window corner get you there on foot.

| You are | Keys | What happens |
|---|---|---|
| at the window | wheel forward | the view travels from the window to that person's monitor: whole monitor first, then its pixels. Wheel back is the same way home |
| | click, Enter or ↑ | the same trip in one go |
| | ← → | aim at the next person along |
| | Space | aim at the next one who needs you |
| | ↓, or E at the chair, the button or the wall of screens | see everyone: the console |
| | E at the desk chair | sit down there. Look around, talk, use the computer, receive visitors. E, W or Esc stands you up |
| | H | call the one you aim at up to your office |
| at a monitor | ← → | the next desk |
| | H | call them up |
| | drag or move the mouse | look around the picture when you are close |
| | E | everything about them |
| | Esc | back to the window |
| at the console | arrows, Enter or a click | choose, and open |
| | Space | the next one who needs you |
| | Del | put the one you are on away until they have new work. Z brings the last one back |
| | H, or the button on their picture | call them up. Once they are here, H stands you up in front of them |
| a question popped in | A to F, or a click | that is your answer |
| | T | answer in your own words |
| | X | not now: it waits, and stays on the desk computer |
| | Esc | stand up |
| on somebody's page | wheel, + and − | into the picture under the pointer. 0 shows all of it, 1 its real pixels |
| | ← → | the person before and after. Closer in, all four arrows move the picture |
| | L | back to the newest picture |
| | T, or V held down | write to them, or say it |
| | G | go and stand at their desk |
| | H, or "Call to my office" | call them up |
| face to face, up here | V held down, or T | talk to them |
| | H | send them back to their work |

You needn't aim well: the nearest person within reach of the middle is yours, and their card shows who it is and what they are doing.
Somebody in the break room still has a monitor at their desk, so you can look at it, and G takes you to where they really are.

**On a controller**

| Button | At the window | At a monitor | At the console | On somebody's page |
|---|---|---|---|---|
| Create | back down | back down | back down | back down |
| R2, L2 | closer | closer, further away | open them | closer, further away |
| Cross | go to their screen | everything about them | open them | closer, or choose |
| Circle | | back | stand up | one step back |
| Triangle | next who needs you | next who needs you | next who needs you | next who needs you |
| L1, R1 | | the desk before, after | | the person before, after |
| D-pad | left, right: somebody else. Down: sit down | | move the frame | move about the page |
| R3 | | | put away | |
| L3 | call who you aim at. In front of you: send them back | call them up | call them up. Just put somebody away: bring them back | call them up |
| Square, held | speak | speak | speak | speak |

While a question is up: D-pad up and down marks an answer and Cross sends it, Square held says it your way, Circle is "not now" (you stay seated), Triangle shows their
work, R1 and L1 go to another question. The mark is drawn by `popDraw` in `asking.js` and never depends on the browser's focus ring, which stays hidden after a mouse click.
On somebody's page with an open question, Square held fills in your answer there (`O.into` in `overseer.js`).

## What the console shows

**At work** fills the wall, as large as it goes: working, testing and needing an answer. A fresh look puts whoever needs you first.
**At work, no picture yet** is the tall monitor beside it: helpers with no picture, no plan and no steps to show get a small card with their whole job on it.
**Free** stands under them, whoever finished last on top. **Clocked out** and **Put away** are the row at the bottom.

Every tile has the person's newest real picture, their name, their state, what they are doing and how old the picture is. No picture yet:
how far their plan is, step by step. No plan either: their last steps with the times, or how long ago they last gave a sign. A place nobody has is a screen that is off. A picture whose file was deleted is skipped.

- **The line under a tile** is that person's last 30 minutes, on the same clock for everyone. Bars are activity, square marks are pictures.
  So a quiet person, or two who got stuck at the same moment, can be seen without reading.
- **A question pops in over everything** with its choices, and stays until you answer or say "not now". Several come one after another. On somebody's
  page only a question that came up after you opened it covers the page.
- **Needs you** is orange, framed and written out, and only for somebody who can't go on without you. A finished worker is **Free**: a question of theirs
  that can wait is a line on their row. Colour is never the only sign.
- **Nobody moves while you look**, except from the wall to the panel and back when they finish or start. Whoever leaves the wall leaves a gap.
- **Names** are the ones they picked themselves ([how](HOW-IT-WORKS.md)); the session's own title is behind it, smaller.
- **Clocked out**, along the bottom, has everyone who closed or finished for good today or lately. Open one for their last words and last picture.
  Whoever went home but still has their session open comes back if you write. With many of them the row slides.
- **Tiles are as large as they can be** for the number of people and the size of the window. One to thirty fit without scrolling.

Messages go through the hall's own order card or the box on the page, and only when you send them. A card can't be sent in its first half
second: counted from when it was drawn to when the key was pressed, so a press meant for something else never sends one. Nothing typed in a
chat is ever shown.

## Questions, and the computer on the desk

Whoever needs an answer **walks up to you**, wherever you are, also up the stairs. They stand beside you with a card: 1 to 6 or the wheel and E choose,
V held down says it your way ("the second one, but smaller" works), T writes it, X is "not now". One comes at a time, and follows when you walk on.

The **computer beside the console** (E) keeps all of them: open ones, those that can wait, and what you answered. You answer in your own words or ask
something back first: a question back goes to that worker's voice, which knows their work, and only "Send this to their session" reaches the session.
Its lamp glows while somebody is waiting. A question box that is open in Claude is answered here as well, one question after the other ([how](HOW-IT-WORKS.md#questions)). Whoever needs a permission comes over too, after six
seconds of waiting, and sends you to that window: the hall never approves anything.

## Call somebody up

Press **H** on anybody, up here or in front of them down in the hall, or use the button "Call to my office" on their page. Or say it: "Idris, come up to my office".
They leave what they stand at, take the stairs and sit down at the open end of your desk, in about ten to fifteen seconds. Stand up from the console and you are facing them.

- **They speak first**, once: where their work stands, and what they need. It is a real answer about their real work, made on the spot like every other one.
- **Their session never stops for it.** What you tell them goes the usual way: talk is talk, and an order still waits for your yes.
- **Four at a time**: two chairs across the desk, a place beside them and one at your side. Nobody is ever in front of the wall of screens. A fifth is refused, and the hall says so.
- **They go back** when you press H in front of them or say "that's all". On their own: 45 seconds after you left the office, or after five minutes if you never came.
- Somebody whose session is closed can't be called, and the hall says that too.
- Do they have a question? They bring it, get their answer, and sit down again.

## How it works

| File | Holds |
|---|---|
| `asking.js` | who has a question, the way they walk to you, their card, the one that pops in at the console, the desk computer |
| `overseer.js` | the window, the crane, the console, the keys |
| `summon.js` | calling somebody up: the places, the words you can say, when they speak and when they leave. Walking there is in `people.js` (`P.guest`) |
| `overwall.js` | the layout (`layout(at work, helpers without a picture, free, closed)`), and the same wall drawn as one picture |
| `overrig.js` | the wall in the room: the steel rig, a framed monitor for each place in that layout, and the light behind them |
| `overseer.css` | the console's look. Every size is a share of the glass (`--u`), so it reads the same in every window |
| `build/office.py` | the cabin and its stairs. `hall.py` puts it in the hall and bakes its light |

The hall touches it in few places: `W.over` in `world.js` (made, told the news, thrown away), `app.thin`, `app.lock` and solids with an
underside in `main.js`, `W.eye` in `people.js` and `talk.js`, and the Create button in `pad.js`.

- **The plan meter is the front of the balustrade.** Its place is the anchor `title` in `office.py`; `world.js` draws on it.
- **Sizes come from the model.** `office.py` ends with an anchor called `office`: floor, stairs, seat, where to stand and what can't be walked
  through. Change them there and bake, and the page follows.
- **One zoom scale.** 0 is the window, 1 the whole monitor, 2 its pixels. Each step of the wheel takes the same share of the distance that is
  left, so it feels even all the way. The wheel catches for a moment at 1.
- **The path** goes over the bays' beams and comes down in front of the desk, never through a wall or a person.
- **Sharpness.** The monitor gets the full picture when you come near, and the small one back when you leave.
- **The wall of screens is built into the open left half of the front**, flat behind the rail: two posts from the floor to the ceiling, and nothing in the walkway.
  Its place and height are `RIG` in `place()` at the end of `overseer.js`; the chair, the button, what you can't walk through and the picture for the hall behind it
  all follow. Its back shows the same screens to the hall. The window in front of the desk is a clear view, and the look-out is there.
- **Nothing may touch anything.** `tests/touch.js` measures every edge of the wall against the hall around it: `touch()` must say 0 hits, and `touch(.12)`, which shifts it
  12 cm, must find some.
- **Two ways of sitting.** At the desk `app.seat.desk` is true and everything else goes on: ask `W.sat()`, not `app.seat`, whether somebody is too busy sitting to be spoken to. The strip of light on top turns orange while somebody needs you.
- **Few people free?** Then their cards grow and show more of what they said last.
- **Light on the graphics card.** Tiles load small pictures. The hall behind the console is drawn about four times a second, and the glass
  in the room is painted again only when something on it changed.
- **After an update** you are still where you were, with the same person open and your unsent words in the box (`window.studioOver`).
- **The light** was baked with 160 samples, except the hall sections and the end wall (300), and then cleaned: `python clean_light.py out_hq out_clean`.
  It takes the speckle out of floors and walls and keeps the shadows. Do it after every full bake, or the speckle is back.
- `W.over.mode()` says `''`, `look`, `crane` or `console`. `W.over.press('ArrowLeft')` does what the key does.

## Test it

From `build/`. `tests/crowd.js` fills the page with a made-up crew, only in that hidden copy: never let it near `app/`.

```bash
W=1920 H=1080 PRE=tests/crowd.js ./drive.sh tests/overseer.json        # window, monitor, pixels, console, a page, their desk; pictures in shots/overseer_*.jpg
tests/run_sum.sh 8901 tests/summon3.json tests/summon_pre.js --calm        # calling four up, by button and by voice, and sending them back; answers are pretend
tests/run_sum.sh 8902 tests/summon5.json tests/summon_pad.js --calm        # the same on a pretend controller
python tests/box.py 8903 tests/box_pad.json tests/box_pad.js              # two workers open a question box: answered on the floor, then at the console, on a pretend controller
python tests/box.py 8904 tests/box_keys.json tests/box_keys.js            # the same by keyboard, with an answer in your own words
python tests/box_close.py                                                             # answered in Claude first: does the helper let go? box_dead.py: and when it is ended without a word?
node tests/walls.mjs                                                                  # every mix of 0 to 30 at work, 0 to 12 helpers without a picture and 0 to 14 free: does each tile fit on the wall?
```

`CROWD=1`, `12` or `30` at the top of `crowd.js` sets how many are at work. A fresh `PORT` for each copy you test: an engine that is still
running on that port goes on showing the copy it was started with. The pictures show real projects, so they stay on this PC.

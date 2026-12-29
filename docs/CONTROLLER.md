# The controller

Live Studio works with a PS5 DualSense, by cable or Bluetooth, next to the keyboard and mouse. Whichever was touched last decides which
buttons are shown. Nothing to install and nothing to switch on: press any button on the opening card and you are inside.

![The controller page](controller.jpg)

## The buttons

| | Walking | A page is open | An order in your hand | Sitting down |
|---|---|---|---|---|
| **Left stick** | walk, slower with a small push | move the white frame | walk | look around |
| **L3** (click) | run until you let go of the stick | | | |
| **Right stick** | look | scroll | look | look around |
| **X** | use, look closer, sit down | choose | send it | choose what you look at |
| **Circle** | put away the typing box or a sent order | close the page | drop it | get up |
| **Square** (hold) | speak to whoever you face | speak your message into the box | say "send it" | speak |
| **Triangle** | type to them | go to the message box | change the words | type |
| **L1 / R1** | older and newer pictures at the big wall | the same, in the page | who gets it | |
| **L2** | look closer from where you stand | | | lean in |
| **R2** | | choose | | chooses too |
| **D-pad** | left and right step the wall's pictures | move the white frame | left, right: who gets it. Up, down: scroll | the add-on's own keys |
| **Create** | up to the [overseer's office](OVERSEER.md) and back | | | |
| **Options** | the controller page, with a drawing of what every button does where you are | | | |

- **Somebody with a question in front of you:** one answer is marked from the start. D-pad up and down moves it, Cross gives it, Square held says it your way, Circle is "not now".
- **A question box with several questions:** they stay until the last one. Where you may choose more than one, Cross adds the marked one, and "That's all" ends it.
- **A question on the console:** the same buttons. Your own words are the last choice, and what you say lands there; nothing goes until Cross. R1 and L1 change the question, Triangle shows their work.
- **Presses are watched on their own clock** (`watch` in `pad.js`, every 8 ms), so a short press still counts when a busy PC draws only a few pictures a second.
- **In the overseer's office** the triggers are the wheel: R2 goes in, L2 comes back out. The D-pad steps to the next person, X opens and Circle goes back. L3 calls somebody up for a meeting; in front of them it sends them back.
- **Switches without a button of their own** are on the Options page: hands-free talking, voices, other sounds, rumble, look speed, looking up
  and down turned round, and filling the screen.
- **Typing needs the keyboard.** The hint says so, and offers Square to say it instead.
- **X does nothing for the first half second of a new order card**, so a press meant for something else can't send an order.
- **Rumble:** listening, an answer, an order sent, a new picture, a choice at a table.
- **Left out:** the light bar's colour and the stiff triggers. A page can only reach those through WebHID, which asks for a permission.

## For add-ons

Nothing to do. `hot()` and `key(code)` work as they are:

- `run` is X. The `more: [['Z', 'go back'], ...]` list gives your own keys a direction on the D-pad while the visitor sits, and the hint and the
  controller page show it. Z, C and X prefer left, down and up.
- At most four such keys at once. B, E, N, R, T and V already have a button.
- In your own texts write `[[V]]` in `kit.toast()`, and the visitor sees the key or the button's picture. On a screen in the hall, call
  `app.world.pad?.paint(g, 'cross', x, y, height)` when `app.world.pad?.on()` is true, and put that answer in your signature so the screen is drawn again.

## How it works

`pad.js` holds nearly everything. The shell (`main.js`) calls `pad.read(dt)` once a frame, before walking, so there is no second loop.

| Where | What |
|---|---|
| `app.pad` | what the shell walks with: `in` (walked in by controller), `last` (`'pad'` or `'keys'`), `f`, `s`, `run`, `zoom` |
| `app.active()` | is the visitor inside and in control. Ask this, never `app.locked`: a controller doesn't catch the mouse |
| `app.cap('E')` | a key as the right picture for what was touched last |
| `shape(x, y)` | the feel of a stick: a calm middle, no jump at the edge, a straight push stays straight. The numbers are at the top of the file |
| `window.studioPad` | what must outlive an update of the hall: buttons held down, D-pad places, settings |

- **A hidden test window (`?test=1`) ignores real controllers.** Whoever is playing would steer it, and X could send an order. Only a pretend one counts there.
- A browser only shows a controller after its first press, so the first time one is seen while the card is up counts as that press.
- Mouse and key events within 0.3 seconds of the controller are ignored for the hints: some programs turn a stick into mouse movement.
- The look comes out the same at 30, 60 and 144 frames a second. Reading the controller costs about 0.01 milliseconds a frame.
- `dispose()` takes away its listeners, timers, styles and pages. After an update there is exactly one of each.

## Test it without a controller

`tests/dualsense.js` is a pretend DualSense, with a stand-in for catching the mouse, which a hidden window can't do. From `build/`:

```bash
LIMIT=110 DRAFTS=meeting PRE=tests/dualsense.js MIC="$(cygpath -w "$PWD/talk/q1.wav")" ./drive.sh tests/pad-tour.json    # a whole visit by controller, 50 seconds
LIMIT=50 DRAFTS=meeting PRE=tests/dualsense.js ./drive.sh tests/pad-keys.json                                           # keyboard and mouse only: must stay as it was
```

- The tour walks in, goes to a worker, opens and scrolls a page, speaks, changes and drops an order, and picks a game at the meeting table. It
  sends no orders, and writes pictures to `shots/pad_*.jpg`. A line that says `NEVER` is a failure.
- In a step: `PAD.tap('cross')`, `PAD.down('square')`, `PAD.up('square')`, `PAD.left(x, y)`, `PAD.right(x, y)`, `PAD.trigger('l2', 1)`, `PAD.plug(false)`,
  `PAD.walk(x, z)`, `PAD.face(x, z)`. `PAD.buzz` is what it felt. Button names are PlayStation's, as in `PAD.names`.
- `{"mouse": [x, y], "click": true}` is a real mouse move and click in `drive.sh`.
- **What this can't tell you:** how the sticks feel in the hand. Only the user can.

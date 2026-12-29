# The loft and its game table

A floor above the break room, reached from the overseer's office through an opening in the brick wall. In the middle stands a table made for one
thing: a game of Dungeons & Dragons, 5th edition, that goes on for as long as the user likes.

## What it is like

- You walk through the wall next to your office and there it is: a lamp over a big half-round table, a map with miniatures on it, a window with
  the planet behind the Dungeon Master, three people already arguing about snacks they can't eat.
- **You sit down and play.** The DM talks to you, out loud and in subtitles. You answer in your own words: hold V and speak, or type. No menus to
  learn: what you *could* do is offered as two or three ideas, never as the only choices. Leave whenever you like; it goes on where you stopped.
- **You are new, and that is fine.** The DM explains one rule at a time, in one sentence, at the moment you need it. Nobody gets lectured, no
  mistake costs you the game, and "can I...?" is always a good question.
- **The dice are honest.** The engine rolls them, never a mind. They really tumble over the table and land on what was rolled.
- **The other three are people**, each a mind of its own that knows only what its character knows. They want things, disagree, make plans
  that don't work, remember, and leave you the room to shine. They never decide for you. Nothing they say is written in advance.
- **The rules are kept by code** (hit points, armour, turns, spell slots, conditions), the story by the DM.

## Where it lives

| Part | File |
|---|---|
| rules, dice, state, saving, the minds | `tabletop.py`, `rules5e.py`, `srd.json` |
| the campaign, the players, the DM | `tabletop/campaigns/<id>/campaign.json`, `tabletop/players.json`, `tabletop/dm.json` |
| the running game | `tabletop/save/` (private: what the user said at the table). Delete it, or move it away, and the evening starts anew |
| the page | `app/tabletop.js` is always there and small; `app/table_*.js` are fetched when somebody comes up the stairs and let go 20 seconds after they left |
| dice, miniatures, scenery, costumes | `app/assets/tabletop.glb`, `props.json`; made in `build/loft/props/` (`./run.sh make NAME`, `./run.sh make join`, `node verify.mjs`) |
| the room | `build/loft/room/`: [CHANGING.md](CHANGING.md#models-and-light) |

In `studio.json`, `"table": {"dm_model": "opus", "player_model": "sonnet", "campaign": "<folder name>", "deadly": false}`: all of it can be left out.
It uses the user's Claude plan while they sit there, and nothing while they don't.

**Trying something out:** an engine on another port never writes into the real game. `STUDIO_TABLE=<folder>` gives it a game of its own, and then the minds play.
`build/loft/engine/` holds the same engine with its tests (`test_rules.py`, `test_table.py`) and with a cardboard DM that uses no Claude: see `READY.txt` there.

## Places (room -> page), in `layout.json` under `mods.loft.anchors`

Blender axes: x across, y down the hall, z up; the page is (x, z, -y). The loft lies over the break room: x -7.2 to 7.2, y -19.6 to -11.3, floor at
z = 3.60, the same as the office (`F` in `office.py`). Every anchor has `p` (place), `f` (the way it faces), `u` (up), like all others.

| Anchor | What | More |
|---|---|---|
| `loft` | the floor | `floor`, `box=[x0,y0,x1,y1]`, `door=[x0,x1]`, `up=[...]` solids like the office's |
| `game_table` | middle of the table top, `f` points from the visitor's side to the DM | `r` (radius of the arc), `top` (height over the floor) |
| `game_map` | the map set into the table, faces up, its top edge towards the DM | `w=1.50, h=1.00`: 24 by 16 squares of 6.25 cm, 5 feet each |
| `game_seat` i=0 | the visitor's chair: `p` on the floor, `f` towards the table | seat height `.47` |
| `game_seat` i=1..3 | the other players: all four sit around the arc, the visitor in the middle left | |
| `game_dm` | the DM's chair at the straight side, back to the window | |
| `game_screen` | the outside of the DM's folding screen, faces the players | `w`, `h` |
| `game_tray` | felt tray in front of the visitor where dice land | `w`, `h` |
| `game_wall` | a big surface on a wall you can see from the visitor's seat: party, story so far, handouts | `w`, `h`, at least 2.4 by 1.35 |

## What the page and the engine say to each other

All under `/table`, with the studio's key like every other call. The studio's own state carries `table`, a number that goes up whenever something
changed; the page then asks for `GET /table?since=<last n it has>`. Everything the page shows comes from here. Unknown fields are ignored.

```
{"v": 41, "phase": "empty | hello | play | fight | pause", "thinking": "dm" | player id | null,
 "campaign": {"id": "", "title": "", "by": "", "chapter": "", "source": ""},
 "scene": {"id": "", "title": "", "place": "", "mood": "tavern | road | forest | cave | ruin | town | night | storm | fight | calm",
           "map": {"id": "", "w": 24, "h": 16, "rows": ["24 characters", ... 16 of them], "props": [{"kind": "", "x": 0, "y": 0, "turn": 0}], "seen": ["24 of 0/1", ...]} | null,
           "tokens": [{"id": "", "name": "", "side": "party | friend | foe", "look": "name of a miniature", "x": 0, "y": 0, "size": 1, "hurt": "fine | hurt | badly hurt | down", "hp": [now, max] only for the party, "conditions": []}]},
 "party": [{"id": "you | player id", "player": "name of the person", "name": "name of the character", "race": "", "class": "", "level": 1, "xp": 0, "hp": [9, 11], "ac": 14, "speed": 30,
            "stats": {"str": 10, ...}, "mods": {...}, "saves": {...}, "skills": {"Stealth": 5, ...}, "attacks": [{"name": "", "hit": 5, "damage": "1d8+3 piercing", "range": ""}],
            "spells": [...], "slots": {"1": [2, 2]}, "items": [], "coins": {"gp": 0}, "conditions": [], "look": "miniature", "inspiration": false, "about": "two sentences"}],
 "turn": {"round": 1, "order": [token ids], "who": token id, "left": {"move": 30, "action": true, "bonus": true}} | null,
 "ask": {"to": "you", "kind": "words | roll | move | hero", "text": "what the DM wants from you", "ideas": ["", ""],
         "roll": {"dice": "1d20", "mod": 5, "for": "Stealth", "how": "adv | dis | ''"}, "why": "the rule behind it, one sentence for a newer player"} | null,
 "log": [{"n": 120, "t": 0, "kind": "dm | say | act | roll | gain | scene | rule", "who": "dm | you | player id | npc", "name": "", "text": "", "speak": true,
          "roll": {"for": "Stealth", "dice": [{"d": 20, "v": 14, "keep": true}], "mod": 5, "total": 19, "good": true | false | null}}],
 "heroes": [...]      ready-made characters to pick from, only while the visitor has none}
```

A `dm` entry may arrive in pieces: the same `n`, a longer `text`, `"open": true` until it is finished, so that the voice can begin at once.
Rows of a map: `#` wall, `.` floor, `,` rough ground, `T` tree, `~` water, `+` door, `/` open door, `^` rock, `=` road or bridge, `<` stairs, blank for nothing.

| Call | Body | What |
|---|---|---|
| `GET /table?since=n` | | the state, `log` only after n (all of the last 80 without `since`) |
| `POST /table/sit`, `/table/stand` | | the visitor sits down, gets up. With nobody at the table nobody plays |
| `POST /table/say` | `{"text"}` | the visitor's words, spoken or typed: to the DM, to a player, in character or not. The minds work that out |
| `POST /table/roll` | `{}` | the roll the DM asked for, or your attack; the answer holds the dice |
| `POST /table/move` | `{"x", "y"}` | move your miniature; the engine checks the way and the speed |
| `POST /table/hero` | `{"id"}` or `{"own": "what you'd like to be, in your own words"}` | the character you play |
| `POST /table/speak` | `{"n"}` | `{"wav": id or 0}`, played like every other voice in the studio |
| `POST /table/again` | `{}` | what happened so far, told short by the DM, for somebody coming back |

Good to know:

- A growing entry comes again under the same `n`: replace, don't append. Each spoken sentence or two is an entry of its own, so wait until it has no `open`, then `speak` it.
- `ask` is null from the moment the visitor has said something until the DM is done, except when a roll is still owed.
- Errors are `{"ok": false, "why": "one sentence you can show"}`.
- `people` says who wears which costume in which colours. `state.story` is the chronicle on the wall, `state.known` what the group knows. The visitor reads both: no notes for the machine in there.
- Whoever is on the way with a question from the hall turns back while the visitor plays.

## What the story hands to the engine

`campaign.json`: `id, title, by, source {url, licence, how it may be used}, levels, pitch, tone, start (scene id)`,
`chapters [{id, title, goal, summary}]`, and

```
"scenes": {"<id>": {"title", "chapter", "place", "mood", "arrive": "what you see first, 2 to 4 sentences, own words", "truth": "what only the DM knows",
   "people": [ids], "foes": [{"is": "goblin", "n": 2, "at": [[x, y], ...], "when": "", "wants": ""}], "finds": [{"what", "how": "Perception 12"}],
   "checks": [{"for", "dc", "good", "bad"}], "ways": [{"to": scene id, "how"}], "map": map id or null, "lesson": "the one rule a newer player meets here"}},
"people": {"<id>": {"name", "look", "voice", "wants", "knows", "never"}},
"maps": {"<id>": {"w": 24, "h": 16, "rows": [...], "props": [...], "start": [[x, y] x 4]}},
"creatures": ["ids of everything that can be met, as in the SRD"]
```

`players.json`: three of `{id, player (name), hero {a 5e character sheet as in "party"}, person, talks, wants, sore_spot, with_others, at_the_table, never, voice {rate, pitch}, look {costume, colours, miniature}}`,
and `heroes`: four ready-made characters for the visitor that fill what the party lacks. `dm.json`: how the DM is, talks and teaches.

## Rights

Rules text and monsters only from the System Reference Document 5.1 (Creative Commons Attribution 4.0; the notice it asks for goes into `srd.json` and `THIRD-PARTY.md`).
A published adventure stays its author's: our files hold our own notes in our own words, with a link and credit, no copied text, no copied maps
or pictures. What the licence doesn't clearly allow to be passed on is marked `"share": false` and never leaves this PC.

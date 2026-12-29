# Feeds: pictures, progress and a play button for a project

Every open Claude session is in the hall already; a project needs nothing for that. A **feed** adds what a session's own record can't
show: the goal, the stages on the progress board, pictures from the real game or app, and the portal.

A feed is a folder. The project writes it, the studio only reads it, and neither waits for the other.

```
feed/
  status.json      how things stand. Write status.tmp, then rename it over the old one
  events.jsonl     one line per event, only ever added to
  shots/           JPG or PNG, named YYYYMMDD-HHMMSS-what-it-is.jpg, never changed once written
```

```jsonc
// status.json. Every field may be missing
{ "updated": "2026-01-31T18:04:05Z", "goal": "one line", "now": "one plain sentence", "stage": "graphics",
  "stages":  [ { "id": "graphics", "title": "Light and sparks", "state": "done | doing | waiting" } ],
  "workers": [ { "id": "lead", "name": "Lead", "role": "Game", "state": "working | testing | waiting | done | stuck",
                 "doing": "plain words", "shot": "shots/x.jpg" } ],
  "play":    { "ready": false, "exe": "Build/Game.exe", "note": "what is still missing" } }

// events.jsonl
{ "t": "2026-01-31T18:04:05Z", "who": "lead", "kind": "start | step | shot | test | fail | fix | done | note",
  "text": "plain words", "shot": "shots/x.jpg" }
```

- `workers` is for helpers that are not sessions of their own. The one that is the session itself goes in `lead_worker` below.
- A picture's caption is the `text` of the event that names it, else the words in its file name.
- A new picture reaches the big wall in under a second. Its caption should say what to look at.
- The portal starts only the `exe` named here, only when `ready` is true, and only if it lies inside `play_root`.

Then add it to `studio.json`; the studio restarts itself within two seconds:

```json
"feeds": [ { "project": "My Game", "colour": "#E8833A", "folder": "D:\\MyGame\\feed", "play_root": "D:\\MyGame",
             "lead_session": "part of the session's name", "lead_worker": "lead" } ]
```

A reader has to cope with a missing file, a half-written last line and fields it doesn't know. The studio does.

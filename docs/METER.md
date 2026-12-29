# The usage meter

The big sign over the entrance: how much of the user's Claude plan is used, readable from the far end of the hall. The same number stands
small in the corner of the screen. The user wants to see it at a glance at any time, so keep the sign free from everywhere in the hall.

| On the sign | Means |
|---|---|
| big number and bar | used of this week's plan |
| white tick on the bar | where an even pace would be right now |
| the line below | when it runs out at this pace, or that it lasts |
| small print | when it starts again, and the 5-hour window or a model's own limit when Claude reports one |

`usage.py` asks Claude Code itself, `claude -p /usage`, every 5 minutes while the hall is open. That uses no model and costs nothing, and no
key or login file is opened. Every answer of a voice brings the newest numbers too. Until the first answer the sign shows the last reading and
how old it is.

- It takes about 15 seconds and runs in the folder `voice/`, so that the hall doesn't take it for a worker. Do the same with any Claude
  process the studio starts.
- From Git Bash `claude -p /usage` turns into a path and becomes a real question. Call it from Python or PowerShell.
- **Speed:** once an hour of readings without a gap is there, the sign shows percent an hour and a minute, and its forecast uses that speed. Until then it shows
  how many of the 60 minutes it has, and the forecast uses the week's average. `rate()` in `usage.py` times the moments when the whole percent goes up, and looks back up
  to 6 hours when little is used (the sign says how far). A gap of 25 minutes, such as a closed hall, starts it over. The readings are `past` in `usage.json`.
  `python build/tests/rate.py` tries it on known speeds.
- Settings: `"usage": { "show": true, "minutes_between": 5 }`. The break room uses the number too: see [BREAKROOM.md](BREAKROOM.md).
- `usage.json` and pictures of the sign with real numbers stay on this PC. `STUDIO_USAGE` points a test at another file with made-up numbers.
- It is drawn by `usage()` in `screens.js` on the anchor `title`.

# Setting it up on another PC

**Needs:** Windows 10 or 11 with the WebView2 runtime (comes with Edge), [Claude Code](https://claude.com/claude-code) signed in,
Python 3.11 or newer, a graphics card with about 700 MB to spare. For talking also Node 20 or newer.

1. `pip install pillow`
2. Copy `studio.example.json` to `studio.json`. It works as it is; add your projects when you like.
3. `python server.py --open` opens the hall in a browser window of its own.

**The desktop program** (optional): get the `Microsoft.Web.WebView2` package from NuGet, put `Microsoft.Web.WebView2.Core.dll`,
`Microsoft.Web.WebView2.WinForms.dll` and the x86 `WebView2Loader.dll` in `program/`, and run `program/build.cmd`. It uses the compiler that
comes with Windows.

**Talking:** in `voice/`, run `npm install sherpa-onnx-node`, then put the four files of a sherpa-onnx Parakeet TDT 0.6b int8 model
(`encoder.int8.onnx`, `decoder.int8.onnx`, `joiner.int8.onnx`, `tokens.txt`, about 640 MB) in `voice/model/`. Build Windows' voice helper with
`csc /out:Tongue.exe Tongue.cs /r:System.Speech.dll`. Without all this the hall works, and you type instead of speaking.

**Natural voices** (optional): unpack a sherpa-onnx Kokoro model into `voice/natural/`.

## Question boxes

A session can open a question box in Claude. To answer those in the hall, let Claude start the studio's helper with every box. Add this to
`~/.claude/settings.json`, with your own two paths, beside whatever `hooks` are there already:

```json
{ "hooks": { "PermissionRequest": [ { "matcher": "AskUserQuestion", "hooks": [
  { "type": "command", "command": "C:/Python313/python.exe", "args": ["C:/LiveStudio/box.py"], "timeout": 21600 } ] } ] } }
```

Keep the matcher exactly like that: it is what keeps permissions out of it. The box still opens in Claude as before, and either place can answer.
Take the entry out again and everything is as it was.

## studio.json

| Setting | Does |
|---|---|
| `title`, `port` | the name on the door, and the local port (8791) |
| `show_hours` | how long closed sessions stay in the lounge |
| `projects` | bays: `name`, `colour`, and `session_has` / `folder_has`, parts of a session's name or folder that belong there |
| `home` | where your projects live: `{ "folder": "Projects", "shelves": ["Games", "Tools"] }` finds `Projects/Games/<name>` |
| `feeds` | projects that report more: see [FEED.md](FEED.md) |
| `break_room` | who goes there when, and how much they talk: [BREAKROOM.md](BREAKROOM.md) |
| `names` | whether workers pick their own names: [HOW-IT-WORKS.md](HOW-IT-WORKS.md#names) |
| `table` | the game in the loft: which minds play, which story: [TABLETOP.md](TABLETOP.md) |
| `usage` | the meter over the entrance: [METER.md](METER.md) |
| `talk_model` | the small Claude that speaks for the workers (`haiku`) |
| `alert_file` | optional: a file in your temp folder, with `{session}` in its name, that some hook of yours touches when a session is stuck |

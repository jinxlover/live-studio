# Made by others

| What | Where | Terms |
|---|---|---|
| [three.js](https://threejs.org) r170 | `app/vendor/` | MIT, see `app/vendor/LICENSE` |
| Footsteps and interface sounds by [Kenney](https://kenney.nl) | `app/assets/sound/` | CC0, see `License.txt` there |
| Body movements from [Mixamo](https://www.mixamo.com) (Adobe) | `app/assets/worker.glb`, `app/assets/moves/`, only in the download under Releases | Adobe's terms: they may travel inside a finished program, not as files of their own. Don't take them out and pass them on |
| Microsoft WebView2 | `program/*.dll`, only in the download | Microsoft's redistributable terms |
| sherpa-onnx and the Parakeet speech model | not included; [SETUP.md](docs/SETUP.md) says where to get them | Apache 2.0; the model has its own licence |

**Building from the source here?** `build/worker.py` and `build/moves.py` make the missing files again from clips you download from Mixamo with
your own free account, or copy `app/assets/worker.glb` and `app/assets/moves/` out of the download for your own use.

Everything else, the hall, its people's bodies and suits, textures and light, was made by script for this project. The pictures in
`demo/pictures/` are from the author's own projects.

An unofficial project. Not made or endorsed by Anthropic; Claude and Claude Code are theirs.

## The rules of the game table

This work includes material taken from the System Reference Document 5.1 (“SRD 5.1”) by Wizards of the Coast LLC and available at https://dnd.wizards.com/resources/systems-reference-document. The SRD 5.1 is licensed under the Creative Commons Attribution 4.0 International License available at https://creativecommons.org/licenses/by/4.0/legalcode.

They are in `srd.json`, shortened and brought into a form the program can use.

"""A hall to walk around in without Claude Code: pretend workers, real pictures of three of the author's other projects.

  python demo/demo.py            opens the hall in a browser window
  python demo/demo.py --chat     the workers also think for themselves in the break room (needs Claude Code; uses a little of your plan)
  python demo/demo.py --names    they pick new names; otherwise they go by the ones they once picked, kept in demo/names.json

It writes pretend session records into a temporary folder and starts the studio on them, on a port of its own.
Your own sessions, settings and add-ons are neither read nor shown."""
import json, os, random, shutil, subprocess, sys, tempfile, threading, time, uuid
from datetime import datetime, timezone

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); PICS = os.path.join(HERE, "pictures"); PORT = os.environ.get("PORT", "8790")
run = lambda d: ("Bash", {"command": "", "description": d}); write = lambda f: ("Edit", {"file_path": f}); read = lambda f: ("Read", {"file_path": f}); see = lambda f: ("Read", {"file_path": os.path.join(PICS, f + ".jpg")}); web = ("WebSearch", {"query": ""}); find = ("Grep", {"pattern": ""})

# project, name, minutes since it last did something (0: at work), its steps, what it does in turns, its summary
CREW = [
    ("Ship Wrecker", "Winter Assembly", 0, ["Shape the star liner", "Light the reactor room", "Hang the tether hooks", "Play the whole ship once"], [write("reactor.rs"), run("Build the game"), see("ember"), write("lights.rs"), see("cockpit"), find], None),
    ("Ship Wrecker", "Cutter sound", 0, ["Layer the beam", "Metal that rings by thickness", "Mix it against the engine hum"], [run("Render 335 sounds"), write("cutter.py"), run("Test the mix for clipping"), read("materials.toml")], None),
    ("Ship Wrecker", "Quiet Thunder menu", 0, ["Ship list", "Big title card", "Controller support"], [write("menu.rs"), see("menu"), write("title.wgsl"), see("courier")], None),
    ("Promised Ground", "Bugs that climb", 0, ["Find the walls", "Climb and hold on", "Come in through windows", "Night battle test"], [write("Climb.cs"), run("Test 400 bugs on the keep"), see("keep"), see("night battle"), read("Hive.cs")], None),
    ("Promised Ground", "Supply lines", 0, ["Carry shells by hand", "Works that run dry", "Let engineers repair"], [read("Works.cs"), write("Carry.cs"), run("Run the colony for ten days"), see("colony")], None),
    ("Promised Ground", "Trench digging", 34, ["Dig", "Take cover", "Reload in turn"], [write("Trench.cs")], "Squads dig their own trenches now, split their fire and reload in turn. Tested for 20 minutes, not yet with tanks."),
    ("Uplift", "Before and after pictures", 0, ["Same camera, both halves", "Materials", "Fog and light", "Write the page"], [see("before and after"), write("hangar.py"), run("Render the hangar"), see("fog"), see("materials")], None),
    ("Uplift", "Denoiser", 0, ["Read how others do it", "Three samples a pixel", "Compare"], [web, write("denoise.py"), run("Measure the noise left over"), see("light")], None),
    ("Uplift", "Sound checklist", 51, ["Collect", "Order", "Try it on a real game"], [write("audio.md")], "The checklist for sound is done, and it was tried on one game. A person still has to do the last listening."),
    ("Uplift", "Install line", 22, ["One line", "Try it on a clean PC"], [write("README.md")], "Installing is one line now. It was tried on a clean PC."),
]
# a question for the visitor, with the choices they offer. "Trench digging" only wants to know what is next, so that one can wait
ASKS = {
    "Quiet Thunder menu": ("The title card works in two sizes, and both fit a television.", "Which title do you want on the first screen?", [("The big one", "It fills the left half, the ship stays on the right"), ("The small one", "More room for the ship list"), ("Neither", "I bring you a third one")]),
    "Install line": ("Installing is one line now. It was tried on a clean PC.", "Should the installer also put a shortcut on the desktop?", [("Yes, add it", "One more line in the script"), ("No shortcut", "People start it from the menu")]),
    "Trench digging": ("Squads dig their own trenches now, split their fire and reload in turn.", "What should I dig into next?", [("Trenches against tanks", ""), ("Wire and mines", "")]),
}
if "--calm" in sys.argv: ASKS = {}                # --calm: nobody has a question
PERMIT = "Denoiser" if "--permit" in sys.argv else None      # --permit: that one stands still until you allow something in its window
DONE = ("Promised Ground", "Release notes", 80, "The notes for version 0.3.7 are written and the test copy is up.")


def main():
    home = tempfile.mkdtemp(prefix="live-studio-demo-"); work = lambda p: os.path.join(home, "Projects", p); put = lambda path, d: (os.makedirs(os.path.dirname(path), exist_ok=True), open(path, "w", encoding="utf-8").write(json.dumps(d)))
    stop = threading.Event(); iso = lambda t: datetime.fromtimestamp(t, timezone.utc).isoformat()

    def act(sid, what, t, took=1.0):      # one tool call and its answer, the way Claude Code writes them down
        n = "toolu_" + uuid.uuid4().hex[:20]
        with open(os.path.join(home, "claude", "projects", "demo", sid + ".jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps({"type": "assistant", "timestamp": iso(t), "message": {"content": [{"type": "tool_use", "id": n, "name": what[0], "input": what[1]}]}}) + "\n")
        return lambda t: open(os.path.join(home, "claude", "projects", "demo", sid + ".jsonl"), "a", encoding="utf-8").write(json.dumps({"type": "user", "timestamp": iso(t), "message": {"content": [{"type": "tool_result", "tool_use_id": n, "content": "ok"}]}}) + "\n")

    picked, called, lock = {}, {}, threading.Lock()
    if "--names" not in sys.argv and os.path.isfile(os.path.join(HERE, "names.json")): picked = json.load(open(os.path.join(HERE, "names.json"), encoding="utf-8"))
    def known(sid, name):                  # the name this worker once picked for itself
        with lock:
            if name in picked: called[sid] = dict(picked[name], t=time.time()); put(os.path.join(home, "rest", "names.json"), called)

    def live(n, row):
        project, name, idle, steps, acts, recap = row; sid = str(uuid.uuid4()); born = time.time() - 4000 - n * 700; r = random.Random(n); at = 1 if not idle else len(steps); last = time.time() - idle * 60
        me = lambda busy: put(os.path.join(home, "claude", "sessions", f"demo-{n}.json"), {"pid": os.getpid(), "sessionId": sid, "name": name, "cwd": work(project), "status": "waiting" if name == PERMIT else "busy" if busy else "idle", "startedAt": born * 1000, "statusUpdatedAt": last * 1000})
        os.makedirs(os.path.join(home, "claude", "projects", "demo"), exist_ok=True); plan = lambda: ("mcp__ccd_turn__update_plan", {"items": [{"content": s, "status": "completed" if i < at else "in_progress" if i == at else "pending"} for i, s in enumerate(steps)]})
        act(sid, plan(), last - 300)(last - 299)
        for a in acts: act(sid, a, last - 200)(last - 190)
        q = ASKS.get(name); at_ask = last if idle else time.time() - 90
        if recap or q: act(sid, ("mcp__ccd_turn__wrap_up", {"recap": q[0] if q else recap, **({"ask": q[1], "actions": [{"label": a, "line": b} for a, b in q[2]]} if q else {})}), at_ask)(at_ask)
        known(sid, name); me(not idle)
        def answered():                    # the visitor's words, written down the way they arrive in a real session
            try: mine = [x for x in map(json.loads, open(os.path.join(home, "post.jsonl"), encoding="utf-8")) if x["to"] == sid]
            except (OSError, ValueError): return False
            if len(mine) <= heard[0]: return False
            heard[0] = len(mine); open(os.path.join(home, "claude", "projects", "demo", sid + ".jsonl"), "a", encoding="utf-8").write(json.dumps({"type": "user", "timestamp": iso(time.time()), "origin": {"kind": "human"}, "message": {"content": mine[-1]["text"]}}) + "\n"); return True
        heard = [0]
        if name == PERMIT: act(sid, run("Install the noise meter"), last - 20); me(True); return
        while not stop.is_set():
            if answered(): idle = 0; last = time.time(); me(True)
            if idle: stop.wait(1); continue
            what = r.choice(acts); done = act(sid, what, time.time()); stop.wait(r.uniform(5, 22)); done(time.time()); stop.wait(r.uniform(.5, 4))
            if r.random() < .06 and at < len(steps) - 1: at += 1; act(sid, plan(), time.time())(time.time())

    spare = int(sys.argv[sys.argv.index("--free") + 1]) if "--free" in sys.argv else 0      # --free 6: that many more of them have finished
    for n in [n for n, row in enumerate(CREW) if not row[2] and row[1] not in ASKS][:spare]: p, name, _, steps, acts, _ = CREW[n]; CREW[n] = (p, name, 12 + n * 9, steps, acts, f"{steps[-1]}: done and tried out. Nothing is left open.")
    for n, row in enumerate(CREW): threading.Thread(target=live, args=(n, row), daemon=True).start()
    p, name, idle, words = DONE; sid = str(uuid.uuid4()); known(sid, name); t = time.time() - idle * 60; os.makedirs(os.path.join(home, "claude", "projects", "demo"), exist_ok=True); act(sid, ("mcp__ccd_turn__wrap_up", {"recap": words}), t)(t)
    put(os.path.join(home, "local", "Claude-Data", "demo", "claude-code-sessions", "demo.json"), {"cliSessionId": sid, "title": name, "cwd": work(p), "lastActivityAt": t * 1000, "createdAt": (t - 3000) * 1000})
    put(os.path.join(home, "studio.json"), {"title": "Live Studio", "port": int(PORT), "home": [{"folder": "Projects"}], "projects": [{"name": "Ship Wrecker", "colour": "#E8833A", "folder_has": ["Ship Wrecker"]}, {"name": "Promised Ground", "colour": "#C8483B", "folder_has": ["Promised Ground"]}, {"name": "Uplift", "colour": "#3BA99C", "folder_has": ["Uplift"]}], "break_room": {"chat": "--chat" in sys.argv, "alone_below_percent": 0}, "names": {"choose": "--chat" in sys.argv or "--names" in sys.argv}, "usage": {"ask": False}, "pretend_post": os.path.join(home, "post.jsonl")})
    put(os.path.join(home, "usage.json"), {"t": time.time(), "windows": [{"key": "week", "name": "This week", "used": 38, "resets": time.time() + 3.6 * 86400, "span": 7 * 86400}]})
    env = dict(os.environ, PORT=PORT, STUDIO_CLAUDE=os.path.join(home, "claude"), STUDIO_CONFIG=os.path.join(home, "studio.json"), STUDIO_REST=os.path.join(home, "rest"), STUDIO_BOXES=os.environ.get("STUDIO_BOXES") or os.path.join(home, "boxes"), STUDIO_USAGE=os.path.join(home, "usage.json"), STUDIO_EXTRAS=os.environ.get("DEMO_EXTRAS") or os.path.join(home, "extras"), STUDIO_APPDATA=os.path.join(home, "local"))
    print("These workers are pretend: a script moves them. The pictures are real, from the author's other projects.\nClose the window to stop; the studio ends by itself a few minutes later, or press Ctrl+C here.", flush=True); time.sleep(1.5)
    try: subprocess.run([sys.executable, os.path.join(ROOT, os.environ.get("STUDIO_SERVER", "server.py"))] + ([] if "--quiet" in sys.argv else ["--open"]), env=env)
    except KeyboardInterrupt: pass
    finally: stop.set(); time.sleep(.3); shutil.rmtree(home, ignore_errors=True)


if __name__ == "__main__": main()

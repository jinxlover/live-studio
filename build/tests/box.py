"""tests/box.py <port> <steps> <pre>: a sample hall in which two workers open a real question box, one after the other. The helper is the real box.py;
the steps answer in the hall, and what the session would get back is printed."""
import glob, json, os, subprocess, sys, tempfile, threading, time
port, steps, pre = sys.argv[1:4]; B = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); R = os.path.dirname(B); boxes = tempfile.mkdtemp(prefix="studio-boxes-")
env = dict(os.environ, PORT=port, STUDIO_APP=os.path.join(B, "dev"), STUDIO_BOXES=boxes); demo = subprocess.Popen([sys.executable, os.path.join(R, "demo", "demo.py"), "--quiet", "--calm"], env=env, stdout=open(os.path.join(B, "tests", f"demo-{port}.log"), "w"), stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
time.sleep(5); home = max(glob.glob(os.path.join(tempfile.gettempdir(), "live-studio-demo-*")), key=os.path.getmtime); S = [json.load(open(f)) for f in glob.glob(os.path.join(home, "claude", "sessions", "*.json"))]
Q = lambda q, o, many=False: {"question": q, "header": q[:10], "multiSelect": many, "options": [{"label": a, "description": b} for a, b in o]}
A = [Q("I'll keep the marble floor and make the hall a club. Which kind?", [("Dark lounge", "Black walls, slim lines of violet light"), ("Light show", "Lasers and moving beams through haze"), ("Neon 80s", "Pink and cyan tubes, a mirror ball"), ("Raw warehouse", "Bare concrete, one hard colour")]), Q("What should be in it?", [("A bar", "With lit bottles"), ("A stage", "Under the big screen"), ("Booths", "Along the windows")], True), Q("How loud may the music be?", [("Quiet", "You can talk over it"), ("Loud", "Like a real club")])]
B2 = [Q("Keep the old lamps?", [("Keep them", "They still fit"), ("Take them out", "The new light is enough")])]
def ask(name, qs):
    s = next(x for x in S if name in x["name"]); p = subprocess.Popen([sys.executable, os.path.join(R, "box.py")], stdin=subprocess.PIPE, stdout=subprocess.PIPE, env=env); t = time.time(); out = p.communicate(json.dumps({"session_id": s["sessionId"], "tool_name": "AskUserQuestion", "tool_input": {"questions": qs}, "transcript_path": ""}).encode())[0]
    print(f"   SESSION GETS after {time.time() - t:.0f} s:", json.dumps(json.loads(out)["hookSpecificOutput"]["decision"]["updatedInput"]["answers"], ensure_ascii=False) if out else "nothing", flush=True)
def both(): time.sleep(6); ask("Cutter sound", A); time.sleep(5); ask("Denoiser", B2)
threading.Thread(target=both, daemon=True).start()
try: subprocess.run(["node", "drive.mjs", steps], cwd=B, env=dict(os.environ, STUDIO_PORT=port, PRE=pre, W="1600", H="900", LIMIT="85"), timeout=95)
finally: print("left in the mailbox:", os.listdir(boxes))

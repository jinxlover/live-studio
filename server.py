"""Live Studio's server: plain Python, this PC only (127.0.0.1). It only reads the work; it never changes it.

What it reads
  - Claude's list of running sessions   ~/.claude/sessions/*.json        (name, folder, busy or idle; never the .key files)
  - each session's own log, last part   ~/.claude/projects/*/<id>.jsonl  (which tool, in plain words; pictures it opened)
  - an alert's time stamp, if you use one  studio.json "alert_file"      (a session is stuck waiting for you)
  - project feeds                       studio.json "feeds"              (status.json, events.jsonl, shots/)
What was said in a chat is never sent to the page: only session names, short activity lines and picture files.

Start:  python server.py --open      Stops by itself a few minutes after the last window has closed.
"""
import ctypes, glob, hashlib, importlib.util, io, json, os, re, secrets, subprocess, sys, threading, time
from collections import Counter, OrderedDict, deque
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, unquote, urlsplit
import talk
from talk import Brain, Talk
from post import Post
import box, names, rest, tabletop
from away import BUSY, Away
from usage import Usage

try:
    from PIL import Image
    Image.MAX_IMAGE_PIXELS = 120_000_000
except ImportError:
    Image = None

HERE = os.path.dirname(os.path.abspath(__file__))
APP = os.path.abspath(os.environ.get("STUDIO_APP") or os.path.join(HERE, "app"))
HOME = os.path.expanduser("~")
CLAUDE = os.environ.get("STUDIO_CLAUDE") or os.path.join(HOME, ".claude")
TYPES = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8", ".css": "text/css; charset=utf-8",
         ".json": "application/json", ".png": "image/png", ".jpg": "image/jpeg", ".webp": "image/webp", ".glb": "model/gltf-binary",
         ".hdr": "application/octet-stream", ".ogg": "audio/ogg", ".wav": "audio/wav", ".woff2": "font/woff2", ".ttf": "font/ttf",
         ".txt": "text/plain; charset=utf-8", ".ico": "image/x-icon", ".svg": "image/svg+xml", ".mp4": "video/mp4", ".webm": "video/webm"}
EXTRAS, DRAFTS = os.path.normpath(os.environ.get("STUDIO_EXTRAS") or os.path.join(HERE, "extras")), os.environ.get("STUDIO_DRAFTS", "").split(",")
PICTURE = re.compile(r"\.(png|jpe?g|webp|bmp)$", re.I)
QUIET_STOP = 180          # seconds without any open window before the server stops itself
PALETTE = ["#E8833A", "#3BA99C", "#E3B23C", "#C8483B", "#5B8CC9", "#86A94B", "#9A78C2", "#D57F92", "#5FB0C9", "#B98A55"]


def now(): return time.time()
def log(*a):
    try: print(time.strftime("%H:%M:%S"), *a, flush=True)
    except Exception: pass


def stamp(text):
    """An ISO time from a log or feed as seconds, or None."""
    try:
        d = datetime.fromisoformat(str(text).replace("Z", "+00:00"))
        return (d if d.tzinfo else d.replace(tzinfo=timezone.utc)).timestamp()
    except Exception: return None


def load_json(path, fallback=None):
    try:
        with open(path, encoding="utf-8-sig") as f: return json.load(f)
    except Exception: return fallback


def alive(pid):
    if os.name != "nt": return True
    k = ctypes.windll.kernel32; h = k.OpenProcess(0x1000, False, int(pid))
    if not h: return False
    code = ctypes.c_ulong(); ok = k.GetExitCodeProcess(h, ctypes.byref(code)); k.CloseHandle(h)
    return bool(ok) and code.value == 259


# ---------------------------------------------------------------- pictures

def measure(path):
    """How big a picture is, read from its first bytes, for a PC without Pillow."""
    try:
        with open(path, "rb") as f: b = f.read(600_000)
    except OSError: return None
    if b[:8] == b"\x89PNG\r\n\x1a\n": return int.from_bytes(b[16:20], "big"), int.from_bytes(b[20:24], "big")
    if b[:3] == b"GIF": return int.from_bytes(b[6:8], "little"), int.from_bytes(b[8:10], "little")
    if b[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(b) and b[i] == 0xFF:
            if 0xC0 <= b[i + 1] <= 0xCF and b[i + 1] not in (0xC4, 0xC8, 0xCC): return int.from_bytes(b[i + 7:i + 9], "big"), int.from_bytes(b[i + 5:i + 7], "big")
            i += 2 + int.from_bytes(b[i + 2:i + 4], "big")
    return None


class Pictures:
    """Only files registered here can be asked for. The page never sends a path."""
    def __init__(self): self.byid, self.cache, self.lock = {}, OrderedDict(), threading.Lock()

    def add(self, path, t=None, text=""):
        """Returns a small record, or None while the file is missing or only half written."""
        try: st = os.stat(path)
        except OSError: return None
        pid = hashlib.sha1(f"{os.path.normcase(path)}|{st.st_mtime_ns}|{st.st_size}".encode()).hexdigest()[:16]
        with self.lock:
            have = self.byid.get(pid)
            if have: return dict(have["rec"], t=t or have["rec"]["t"], text=text or have["rec"]["text"])
        w = h = 0
        if Image:
            try:
                with Image.open(path) as im: im.load(); w, h = im.size
            except Exception: return None
        elif st.st_size < 100 or not (size := measure(path)): return None
        else: w, h = size
        rec = {"id": pid, "t": t or st.st_mtime, "text": text, "w": w, "h": h}
        with self.lock: self.byid[pid] = {"path": path, "rec": rec}
        return dict(rec)

    def data(self, pid, width):
        with self.lock:
            entry = self.byid.get(pid); key = (pid, width)
            if not entry: return None
            if key in self.cache: self.cache.move_to_end(key); return self.cache[key]
        path = entry["path"]
        try:
            if Image and width:
                with Image.open(path) as im:
                    if im.format == "JPEG": im.draft("RGB", (width, width))
                    im = im.convert("RGB")
                    if im.width > width: im = im.resize((width, max(1, round(im.height * width / im.width))), Image.LANCZOS)
                    out = io.BytesIO(); im.save(out, "JPEG", quality=88); got = (out.getvalue(), "image/jpeg")
            else:
                with open(path, "rb") as f: got = (f.read(), TYPES.get(os.path.splitext(path)[1].lower(), "image/jpeg"))
        except Exception: return None
        with self.lock:
            self.cache[key] = got
            while len(self.cache) > 48: self.cache.popitem(last=False)
        return got


# ---------------------------------------------------------------- a session's log, in plain words

TESTY = re.compile(r"\b(tests?|testing|playtest|smoke|verify|verif(?:y|ies|ying)|prove|benchmark|measure)\b", re.I)


def short(text, n=90):
    text = re.sub(r"\s+", " ", str(text or "")).strip()
    return text if len(text) <= n else text[:n - 1].rstrip() + "\u2026"


def base(path): return short(re.split(r"[\\/]", str(path or "").rstrip("\\/"))[-1], 60)


def plain(name, inp):
    """(kind, plain words) for one tool call. The kind picks what the worker does with their hands."""
    inp = inp if isinstance(inp, dict) else {}
    if name in ("Bash", "PowerShell"):
        d = short(inp.get("description")) or "Running a command"
        return ("test" if TESTY.search(d) else "run"), d
    if name in ("Edit", "Write", "MultiEdit", "NotebookEdit"): return "write", "Writing " + base(inp.get("file_path") or inp.get("notebook_path"))
    if name == "Read":
        f = inp.get("file_path")
        return ("look", "Looking at " + base(f)) if PICTURE.search(str(f or "")) else ("read", "Reading " + base(f))
    if name in ("Grep", "Glob", "LS"): return "read", "Searching the files"
    if name in ("WebSearch", "WebFetch"): return "web", "Looking something up online"
    if name in ("Agent", "Task"): return "talk", "Briefing a helper: " + short(inp.get("description"), 60)
    if name == "Workflow": return "talk", "Running a team of helpers"
    if name == "Skill": return "read", "Opening the " + short(inp.get("skill"), 40) + " guide"
    if name == "AskUserQuestion": return "ask", "Has a question for you"
    if name == "ExitPlanMode": return "ask", "Has a plan for you to read"
    if name == "SendMessage": return "talk", "Messaging another session"
    if name == "SendUserFile": return "look", "Sending you a file"
    if name == "ToolSearch": return "read", "Finding the right tool"
    if name in ("TaskStop", "TaskOutput", "Monitor"): return "run", "Watching a background job"
    if name.startswith("mcp__"):
        server, _, tool = name[5:].partition("__"); low = server.lower()
        words = short(tool.replace("_", " "), 40)
        if "ccd_turn" in low: return None, None            # its own to-do list: not worth a line
        if "browser" in low or "chrome" in low: return "web", "Using the browser: " + words
        if "computer" in low: return "test", "Using the screen: " + words
        if "memory" in low: return "read", "Checking its memory"
        if "terminal" in low: return "run", "Using the terminal"
        if "session" in low: return "talk", "Working with other sessions"
        return "run", "Using a tool: " + words
    return "run", "Using a tool: " + short(name, 40)


PLACE, SEEN, SHELF = [], [], None    # where projects live on this PC, from studio.json "home": [{"folder": "Projects", "shelves": ["Games", "Tools"]}]
def places(config):
    """Patterns that find a project's folder name in a path: <folder>/<shelf>/<project>, or <folder>/<project> without shelves."""
    global SHELF
    for h in config.get("home") or []:
        f, sh = re.escape(h["folder"]), "|".join(re.escape(x) for x in h.get("shelves") or []); PLACE.append(re.compile(f + r"[\\/]+" + (f"(?:{sh})" + r"[\\/]+" if sh else "") + r"""([^\\/"'\r\n:*?<>|]{2,48})""", re.I)); SEEN.extend(PLACE[-1:] if sh or len(config["home"]) == 1 else [])
    SHELF = re.compile("(?:" + "|".join(re.escape(h["folder"]) for h in config.get("home") or []) + r"|Desktop|Documents)[\\/]*$", re.I) if config.get("home") else re.compile(r"(?:Desktop|Documents)[\\/]*$", re.I)


OFFER = re.compile(r"\b(want me to|like me to|shall i also|should i also|anything else|what(?:'s| is) next|what (?:should|shall|would you like)\b.*\b(?:next|add|build|make|do))\b", re.I)
APP_BUTTONS = {"commit": "Commit it", "create_pr": "Open a pull request", "merge": "Merge it", "fix_ci": "Fix the checks", "address_comments": "Answer the comments", "resolve_conflicts": "Solve the conflicts", "verify": "Check it", "new_session": "Start a new session"}
def asks(text):
    """The question somebody's last words stop on, or nothing. An offer to do more isn't a question that needs you."""
    text = re.sub(r"[\s*_`)\"'\u201d\u2019]+$", "", str(text)); last = re.split(r"(?<=[.!?:])\s+|\n+", text)[-1]
    return short(re.sub(r"[*_`#]+", "", last), 240) if text.endswith("?") and not OFFER.search(last) else ""
def choices(items, line):
    """The buttons that came with a question, in the session's own words: A, B, C."""
    out = []
    for a in items if isinstance(items, list) else []:
        if isinstance(a, dict) and a.get("action") != "archive" and (label := short(a.get("label") or APP_BUTTONS.get(a.get("action")), 60)): out.append({"label": label, "line": short(a.get(line), 160)})
    return out[:6]
def yours(d, m):
    """Did the person at this PC write this? In its own window, while it worked, or from the studio."""
    a = d.get("attachment") if d.get("type") == "attachment" else None
    if a: return a.get("type") == "queued_command" and (((a.get("origin") or {}).get("kind") == "human") or STUDIO_WORDS in json.dumps(a.get("prompt")))
    if d.get("type") != "user" or d.get("isSidechain"): return False
    c = (m or {}).get("content"); text = c if isinstance(c, str) else " ".join(str(b.get("text")) for b in c or [] if isinstance(b, dict) and b.get("type") == "text")
    if not text.strip(): return False
    kind = (d.get("origin") or {}).get("kind"); return kind == "human" or STUDIO_WORDS in text or (kind is None and not d.get("isMeta") and not text.lstrip().startswith("<"))
STUDIO_WORDS = "said to this session in Live Studio"


BOXES = box.Boxes(short, choices)          # question boxes that are open in Claude right now, and can be answered here


class Tail:
    """Follows one .jsonl log from near its end. Copes with half-written lines and 1 GB files."""
    def __init__(self, path, pics, back=10_000_000):
        self.path, self.pics, self.pos, self.rest, self.back = path, pics, None, b"", back
        self.events, self.shots = deque(maxlen=60), deque(maxlen=40)
        self.open, self.last, self.kind, self.doing, self.asks = OrderedDict(), None, None, None, 0
        self.places, self.done, self.waitshots = Counter(), False, {}
        self.plan, self.recap, self.turn, self.asked, self.said, self.box = [], None, 0, (0, ""), 0, None         # turn: when somebody or something last wrote to it. said: when YOU last did. asked: the question its last words stopped on. box: a question with choices that is open in its own window

    def poll(self):
        try: size = os.path.getsize(self.path)
        except OSError: return
        if self.pos is None:
            self.pos = max(0, size - self.back); skip = self.pos > 0
        else: skip = False
        if size < self.pos: self.pos, self.rest = 0, b""       # the file was replaced
        if size == self.pos: return
        with open(self.path, "rb") as f:
            f.seek(self.pos); data = f.read(min(size - self.pos, 24_000_000)); self.pos += len(data)
        lines = (self.rest + data).split(b"\n"); self.rest = lines.pop()
        if len(self.rest) > 40_000_000: self.rest = b""
        for line in lines[1:] if skip else lines:
            if line.startswith(b'{"type":"api-request') or not line.strip(): continue
            try: self.line(json.loads(line))
            except Exception: continue

    def line(self, d):
        kind, m = d.get("type"), d.get("message")
        if kind in ("attachment", "user") and yours(d, m): self.said = max(self.said, stamp(d.get("timestamp")) or now())
        if kind not in ("assistant", "user") or not isinstance(m, dict): return
        t = stamp(d.get("timestamp")) or now(); self.last = max(self.last or 0, t)
        blocks = m.get("content")
        if kind == "user" and (isinstance(blocks, str) or isinstance(blocks, list) and any(isinstance(b, dict) and b.get("type") == "text" for b in blocks)): self.turn = max(self.turn, t)
        if not isinstance(blocks, list): return
        for b in blocks:
            if not isinstance(b, dict): continue
            what = b.get("type")
            if what == "tool_use":
                self.asked = (0, ""); name, inp = b.get("name") or "", b.get("input") or {}
                for p in (p for r in SEEN for p in r.findall(json.dumps(inp, ensure_ascii=False)[:20000].replace("\\\\", "\\"))): self.places[p.strip()] += 1
                self.planned(name, inp, t)
                if name == "AskUserQuestion":
                    qs = [x for x in inp.get("questions") or [] if isinstance(x, dict)]; self.box = {"text": short(qs[0].get("question"), 240), "options": choices(qs[0].get("options"), "description"), "about": f"There are {len(qs)} questions in that box." if len(qs) > 1 else ""} if qs else None
                elif name == "ExitPlanMode": self.box = None
                k, words = plain(name, inp)
                if not words: continue
                self.open[b.get("id")] = (t, name, k, words)
                while len(self.open) > 40: self.open.popitem(last=False)
                self.kind, self.doing = k, words
                self.events.append({"t": t, "kind": k, "text": words, "shot": None})
                if name == "Read" and k == "look": self.waitshots[b.get("id")] = [inp.get("file_path")]
                if name == "SendUserFile": self.waitshots[b.get("id")] = [f for f in inp.get("files") or [] if PICTURE.search(str(f))]
            elif what == "tool_result":
                self.open.pop(b.get("tool_use_id"), None)
                if self.kind == "ask" and not self.asking(): self.kind, self.doing = "think", "Reading your answer"
                for f in self.waitshots.pop(b.get("tool_use_id"), []):
                    if b.get("is_error") or not f or not os.path.isabs(str(f)): continue
                    rec = self.pics.add(f, t, base(f))
                    if rec and rec["w"] >= 200 and rec["h"] >= 120:
                        self.shots.append(rec); self.events.append({"t": t, "kind": "shot", "text": "Picture: " + base(f), "shot": rec["id"]})
            elif what == "thinking" and kind == "assistant" and not self.open: self.kind, self.doing = "think", "Thinking"
            elif what == "text" and kind == "assistant":
                if str(b.get("text") or "").strip() and not d.get("isSidechain"): self.asked = (t, asks(b["text"]))
                if not self.open: self.kind, self.doing = "talk", "Writing to you"

    def planned(self, name, inp, t):
        """The session's own step list, exactly as it keeps it."""
        if not isinstance(inp, dict): return
        if name.endswith("update_plan"):
            items, p = inp.get("items"), self.plan
            if isinstance(items, list): self.plan = [{"text": short(x.get("content"), 90), "state": x.get("status") or "pending"} for x in items if isinstance(x, dict)][:12]; return
            if inp.get("advance"):
                i = next((i for i, x in enumerate(p) if x["state"] == "in_progress"), None)
                if i is not None: p[i]["state"] = "completed"
                j = next((j for j, x in enumerate(p) if x["state"] == "pending" and (i is None or j > i)), None)
                if j is not None: p[j]["state"] = "in_progress"
            for n in inp.get("done") or []:
                if isinstance(n, (int, float)) and 1 <= n <= len(p): p[int(n) - 1]["state"] = "completed"
            n = inp.get("start")
            if isinstance(n, (int, float)) and 1 <= n <= len(p):
                for x in p:
                    if x["state"] == "in_progress": x["state"] = "completed"
                p[int(n) - 1]["state"] = "in_progress"
        elif name == "TodoWrite" and isinstance(inp.get("todos"), list): self.plan = [{"text": short(x.get("content"), 90), "state": x.get("status") or "pending"} for x in inp["todos"] if isinstance(x, dict)][:12]
        elif name.endswith("wrap_up"):
            acts = inp.get("actions") if isinstance(inp.get("actions"), list) else []; tidy = bool(acts) and all(isinstance(a, dict) and a.get("action") == "archive" for a in acts)      # "all done, archive this session?" is a goodbye, not a question
            self.recap = {"t": t, "text": short(inp.get("recap"), 320), "ask": bool(inp.get("ask") or inp.get("blocked")) and not tidy, "question": "" if tidy else short(inp.get("ask"), 240), "options": choices(acts, "line")}
            for x in self.plan: x["state"] = "completed"

    def asking(self): return any(v[2] == "ask" for v in self.open.values())
    def question(self):
        """What it wants to know from you, until you have answered: the question in its last summary, with the choices it offers, or the one its last words stopped on.
        Most sessions that finish only want new orders. "What should I do next?" is one of those: that one can wait."""
        r = self.recap
        if r and r["question"] and r["t"] > self.said: return {"t": r["t"], "text": r["question"], "options": r["options"], "about": r["text"], **({"wait": True} if OFFER.search(r["question"]) else {})}
        if self.asked[1] and self.asked[0] > max(self.said, (r or {"t": 0})["t"]): return {"t": self.asked[0], "text": self.asked[1], "options": [], "about": ""}
        return None
    def window(self):
        """A question that is open as a box in its own window. With the helper (box.py) it can be answered here too, else only there."""
        x = next((v for v in self.open.values() if v[2] == "ask"), None)
        return {"t": x[0], "text": (self.box or {}).get("text") or x[3], "options": (self.box or {}).get("options") or [], "about": (self.box or {}).get("about") or "", "window": True} if x else None
    def place(self): return self.places.most_common(1)[0][0] if self.places else None


# ---------------------------------------------------------------- all Claude sessions on this PC

class Sessions:
    def __init__(self, config, pics):
        self.config, self.pics, self.tails, self.paths, self.helpers, self.records, self.past = config, pics, {}, {}, {}, {}, []
        self.next_past = 0; self.doors = {}                     # where each open session takes messages

    def log_of(self, sid):
        p = self.paths.get(sid)
        if p and os.path.exists(p): return p
        for p in glob.glob(os.path.join(CLAUDE, "projects", "*", sid + ".jsonl")): self.paths[sid] = p; return p

    def tail(self, sid):
        if sid not in self.tails:
            p = self.log_of(sid)
            if not p: return None
            self.tails[sid] = Tail(p, self.pics)
        self.tails[sid].poll(); return self.tails[sid]

    def project(self, name, cwd, tail):
        for r in self.config.get("projects", []):
            if any(x.lower() in (name or "").lower() for x in r.get("session_has", [])): return r["name"]
            if any(x.lower() in (cwd or "").lower() for x in r.get("folder_has", [])): return r["name"]
        m = next((m for m in (r.search(cwd or "") for r in PLACE) if m), None)
        if m: return m.group(1)
        seen = tail.place() if tail else None                  # a session without a folder: where its files really are
        if seen: return next((r["name"] for r in self.config.get("projects", []) if any(x.lower() in seen.lower() for x in r.get("folder_has", []))), seen)
        return "General" if "scratch" in (cwd or "").lower() or SHELF.search(cwd or "") else base(cwd) or "General"

    def crew(self, sid):
        """Helper agents this session started, while they are really running."""
        log_path = self.log_of(sid); out = []
        if not log_path: return out
        folder = os.path.join(log_path[:-6], "subagents")
        if not os.path.isdir(folder): return out
        for meta in glob.glob(os.path.join(folder, "**", "agent-*.meta.json"), recursive=True):
            logf = meta[:-10] + ".jsonl"
            try: m = os.path.getmtime(logf)
            except OSError: continue
            if now() - m > 600: continue
            d = load_json(meta, {}); d = d if isinstance(d, dict) else {}
            if d.get("finished"): continue
            hid = os.path.basename(meta)[6:-10]; t = self.helpers.setdefault(hid, Tail(logf, self.pics, 400_000)); t.poll()
            out.append({"id": hid, "name": short(d.get("description") or d.get("agentType") or "Helper", 48), "doing": t.doing or "Starting", "kind": t.kind or "think", "t": t.last or m})
        return sorted(out, key=lambda h: h["id"])[:8]

    def alerted(self, sid):
        if not self.config.get("alert_file"): return 0
        try: return os.path.getmtime(os.path.join(os.environ.get("TEMP", ""), self.config["alert_file"].replace("{session}", sid)))
        except OSError: return 0

    def live(self):
        out, doors = [], {}
        for f in glob.glob(os.path.join(CLAUDE, "sessions", "*.json")):
            d = load_json(f)
            if not isinstance(d, dict) or not d.get("sessionId") or not alive(d.get("pid") or 0): continue
            if os.path.normcase(str(d.get("cwd") or "")).startswith(tuple(os.path.normcase(os.path.join(HERE, x)) for x in ("voice", "extras"))): continue   # a worker's own voice, not a session
            if d.get("messagingSocketPath"): doors[d["sessionId"]] = {"name": d.get("name") or "Session", "address": "uds:" + d["messagingSocketPath"]}
            sid, tail = d["sessionId"], self.tail(d["sessionId"]); status = d.get("status") or "idle"
            last = max((tail.last or 0) if tail else 0, (d.get("statusUpdatedAt") or 0) / 1000)
            busy = status not in ("idle", "waiting")
            stuck = (tail and tail.asking()) or status == "waiting" or (busy and self.alerted(sid) > (tail.last or 0) - 1 if tail else False) or bool(tail and BOXES.of(sid))
            box = BOXES.ask(sid, tail.window()) if tail and stuck else None
            q = tail and ((box or (tail.window() if box is None else None)) if stuck else tail.question()); held = q and not stuck and not q.get("wait")      # finished, or still busy with something else, but there is a question for you
            if stuck and not q and box is not False and now() - last > 6:      # Claude asks for a permission. Only its own window can give it, but somebody can come and tell you
                q = {"t": last, "text": "Can you give me your OK?", "options": [], "about": f"I can't go on without it: {tail.doing}" if tail and tail.doing else "", "window": True, "permit": True}
            state = "stuck" if stuck or held else ("testing" if busy and tail and tail.kind == "test" else "working") if busy else "waiting"
            was = (tail.doing if tail else None) or "Working"; doing = q["text"] if held or box else ((tail.doing if tail and tail.kind == "ask" else "Waiting for your OK") if stuck else (tail.doing if tail else None) or "Working") if (busy or stuck) else "Free, ready for new orders"
            out.append(self.worker(sid, d.get("name") or "Session", d.get("cwd"), tail, state, doing, last, (d.get("startedAt") or 0) / 1000)); out[-1].update(open=sid in doors, q=q or None, also=was if held and busy else "")      # also: what goes on meanwhile
        self.doors = doors; return out

    def worker(self, sid, name, cwd, tail, state, doing, last, since):
        return {"id": sid, "name": short(name, 60), "project": self.project(name, cwd, tail), "state": state, "doing": doing,
                "kind": (tail.kind if tail else None) or "think", "t": last, "since": since, "source": "session",
                "shots": list(tail.shots)[-12:] if tail else [], "events": list(tail.events)[-40:] if tail else [],
                "plan": list(tail.plan) if tail else [], "recap": tail.recap if tail else None,
                "step": next((x["text"] for x in tail.plan if x["state"] == "in_progress"), "") if tail and state in ("working", "testing", "stuck") else "",
                "helpers": self.crew(sid) if state in ("working", "testing", "stuck") else []}

    def recent(self, live_ids):
        """Sessions that were busy lately but whose program is closed now: they are off the floor, in the lounge."""
        if now() > self.next_past:
            self.next_past = now() + 20; hours = self.config.get("show_hours", 24); found = {}
            for f in glob.glob(os.path.join(os.environ.get("STUDIO_APPDATA") or os.environ.get("LOCALAPPDATA", ""), "Claude-Data", "*", "claude-code-sessions", "**", "*.json"), recursive=True) \
                   + glob.glob(os.path.join(os.environ.get("STUDIO_APPDATA") or os.environ.get("APPDATA", ""), "Claude", "claude-code-sessions", "**", "*.json"), recursive=True):
                try: m = os.path.getmtime(f)
                except OSError: continue
                if now() - m > hours * 3600: continue
                had = self.records.get(f)
                if not had or had[0] != m:
                    d = load_json(f, {}); d = d if isinstance(d, dict) else {}
                    had = self.records[f] = (m, {k: d.get(k) for k in ("cliSessionId", "title", "cwd", "lastActivityAt", "isArchived", "createdAt")})
                r = had[1]
                if r.get("cliSessionId") and not r.get("isArchived") and now() - (r.get("lastActivityAt") or 0) / 1000 < hours * 3600: found[r["cliSessionId"]] = r
            self.past = list(found.values())
        out = []
        for r in sorted(self.past, key=lambda r: -(r.get("lastActivityAt") or 0)):
            if r["cliSessionId"] in live_ids or len(out) >= 8: continue
            out.append(self.worker(r["cliSessionId"], r.get("title") or "Session", r.get("cwd"), self.tail(r["cliSessionId"]), "done",
                                   "Done and off the floor", (r.get("lastActivityAt") or 0) / 1000, (r.get("createdAt") or 0) / 1000))
        return out


# ---------------------------------------------------------------- a project's own feed (status.json, events.jsonl, shots/)

class Feed:
    def __init__(self, spec, pics):
        self.spec, self.pics, self.folder = spec, pics, spec["folder"]
        self.status, self.events, self.pos, self.rest, self.shots, self.captions = {}, deque(maxlen=200), 0, b"", {}, {}
        self.seen_status = None

    def poll(self):
        p = os.path.join(self.folder, "status.json")
        try: m = os.stat(p).st_mtime_ns
        except OSError: m = None
        if m and m != self.seen_status:
            d = load_json(p)
            if isinstance(d, dict): self.status, self.seen_status = d, m
        self.read_events()
        try: names = [n for n in os.listdir(os.path.join(self.folder, "shots")) if PICTURE.search(n)]
        except OSError: names = []
        for n in names:
            if n in self.shots: continue
            m = re.match(r"(\d{8})-(\d{6})-?(.*)\.\w+$", n); t = None
            path = os.path.join(self.folder, "shots", n)
            try: t = os.path.getmtime(path)
            except OSError: continue
            rec = self.pics.add(path, t, (m.group(3).replace("-", " ") if m else os.path.splitext(n)[0]).strip())
            if rec: self.shots[n] = rec                         # half-written ones come back next time round
        for n in [n for n in self.shots if n not in names]: del self.shots[n]

    def read_events(self):
        p = os.path.join(self.folder, "events.jsonl")
        try: size = os.path.getsize(p)
        except OSError: return
        if size < self.pos: self.pos, self.rest = 0, b""; self.events.clear()
        if size == self.pos: return
        with open(p, "rb") as f: f.seek(self.pos); data = f.read(); self.pos += len(data)
        lines = (self.rest + data).split(b"\n"); self.rest = lines.pop()
        for l in lines:
            try: d = json.loads(l)
            except Exception: continue
            if not isinstance(d, dict): continue
            e = {"t": stamp(d.get("t")) or now(), "who": str(d.get("who") or ""), "kind": str(d.get("kind") or "note"), "text": short(d.get("text"), 220), "file": base(d.get("shot")) if d.get("shot") else None}
            self.events.append(e)
            if e["file"] and e["text"]: self.captions[e["file"]] = (e["text"], e["who"])

    def shot(self, name):
        r = self.shots.get(base(name)) if name else None
        if not r: return None
        cap = self.captions.get(base(name)); return dict(r, text=cap[0] if cap else r["text"], who=cap[1] if cap else "")

    def exe(self):
        """The game file named in the feed, only if it is a real .exe inside the allowed folder."""
        play = self.status.get("play") if isinstance(self.status.get("play"), dict) else {}
        name = play.get("exe"); root = os.path.realpath(self.spec.get("play_root") or "")
        if not play.get("ready") or not name or not self.spec.get("play_root"): return None
        path = os.path.realpath(os.path.join(root, str(name)))
        try: inside = os.path.normcase(os.path.commonpath([root, path])) == os.path.normcase(root)
        except ValueError: return None
        return path if inside and path.lower().endswith(".exe") and os.path.isfile(path) else None

    def view(self):
        s = self.status; shots = sorted((self.shot(n) for n in self.shots), key=lambda r: r["t"])
        ev = [dict({k: e[k] for k in ("t", "who", "kind", "text")}, shot=(self.shots.get(e["file"]) or {}).get("id")) for e in list(self.events)[-60:]]
        play = s.get("play") if isinstance(s.get("play"), dict) else {}
        ready = self.exe() is not None
        note = str(play.get("note") or "") if not play.get("ready") or ready else "The feed says ready, but the game file is missing or outside its folder"
        last = max([stamp(s.get("updated")) or 0] + [e["t"] for e in ev] + [r["t"] for r in shots])
        return {"goal": short(s.get("goal"), 140), "now": short(s.get("now"), 180), "stage": str(s.get("stage") or ""), "updated": last or None,
                "stages": [{"id": str(x.get("id")), "title": short(x.get("title"), 60), "state": x.get("state")} for x in s.get("stages") or [] if isinstance(x, dict)][:12],
                "play": {"ready": ready, "note": short(note, 160)}, "events": ev, "shots": shots[-240:], "there": bool(s)}

    def workers(self):
        out = []; view = [w for w in self.status.get("workers") or [] if isinstance(w, dict) and w.get("id")]
        shots = [self.shot(n) for n in self.shots]
        for w in view:
            wid = str(w["id"]); mine = sorted((r for r in shots if r and r.get("who") == wid), key=lambda r: r["t"])
            named = self.shot(w.get("shot"))
            if named and all(r["id"] != named["id"] for r in mine): mine.append(named)
            ev = [e for e in self.events if e["who"] == wid]
            state = w.get("state") if w.get("state") in ("working", "testing", "waiting", "done", "stuck") else "working"
            out.append({"id": "feed:" + self.spec["project"] + ":" + wid, "wid": wid, "name": short(w.get("name") or wid, 40), "role": short(w.get("role"), 40), "project": self.spec["project"],
                        "state": state, "doing": short(w.get("doing"), 140), "kind": {"testing": "test"}.get(state, "write"), "source": "feed", "helpers": [], "since": 0,
                        "t": max([e["t"] for e in ev] + [stamp(self.status.get("updated")) or 0]), "shots": mine[-12:],
                        "events": [{"t": e["t"], "kind": e["kind"], "text": e["text"], "shot": (self.shots.get(e["file"]) or {}).get("id")} for e in ev][-40:]})
        return out


# ---------------------------------------------------------------- everything together

class Studio:
    def __init__(self):
        self.config = load_json(os.path.join(HERE, "studio.json"), {}) or {}
        if os.environ.get("STUDIO_CONFIG"): self.config = load_json(os.environ["STUDIO_CONFIG"], {}) or {}
        places(self.config); self.pics = Pictures(); self.sessions = Sessions(self.config, self.pics)
        self.feeds = [Feed(f, self.pics) for f in self.config.get("feeds", [])]
        self.key, self.clients, self.last_client, self.version, self.busy = secrets.token_urlsafe(18), 0, now(), 0, 0      # busy: somebody is talking or using something, so don't restart under them
        self.text, self.changed, self.stop = "{}", threading.Condition(), False
        self.build = self.app_stamp(); self.next_slow = 0; self.extras = OrderedDict(); self.talk = Talk(self.config, log); self.post = Post(self.config, log, lambda sid: self.sessions.doors.get(sid)); self.table = tabletop.Table(self.config, log, lambda model, rules: Brain("table", model, rules, "low"), self.talk.speak); self.talk.cast = self.table.cast(); self.people = []; self.usage = talk.USAGE = Usage(self.config, log); self.rest = rest.Rest(self.config, log, lambda model, rules: Brain("rest", model, rules), self.pics, sorted(f[:-4].replace("_", " ") for f in os.listdir(os.path.join(APP, "assets", "moves"))) if os.path.isdir(os.path.join(APP, "assets", "moves")) else ()); self.crowd, self.finished, self.gone, self.away = [], [], [], Away(log); talk.BREAK = self.rest; self.names = talk.NAMES = names.Names(self.config, log, lambda model, rules: Brain("name", model, rules), self.rest.renamed); self.rest.naming = self.names.take; self.rest.used = self.usage.week; self.own = None; self.own = self.own_stamp()

    # ---- add-ons: extras/<name>/page.js (what you see) and extras/<name>/engine.py (its data). See docs/EXTRAS.md
    def extra_names(self):
        try: names = sorted(os.listdir(EXTRAS))
        except OSError: return []
        return [n for n in names if re.fullmatch(r"[a-z][a-z0-9_-]{1,30}", n) and os.path.isdir(os.path.join(EXTRAS, n)) and (n in DRAFTS or "all" in DRAFTS or not os.path.exists(os.path.join(EXTRAS, n, "DRAFT")))]
    def poll_extras(self):
        """Loads each add-on, loads it again when its engine.py changes, and asks it for its data. The studio itself never restarts for one."""
        out, names = {}, self.extra_names()
        for n in [n for n in self.extras if n not in names]: del self.extras[n]
        for n in names:
            x = self.extras.setdefault(n, {"mod": None, "data": None, "next": 0, "stamp": 0}); path, page = (os.path.join(EXTRAS, n, f) for f in ("engine.py", "page.js"))
            stamp, v = (os.stat(f).st_mtime_ns if os.path.isfile(f) else 0 for f in (path, page))
            if stamp != x["stamp"] and now() - stamp / 1e9 > .6:        # not while it is still being written
                x["stamp"], x["next"] = stamp, 0
                if not stamp: x["mod"] = x["data"] = None
                else:
                    try:
                        spec = importlib.util.spec_from_file_location("extra_" + n.replace("-", "_"), path); m = importlib.util.module_from_spec(spec); sys.modules[spec.name] = m
                        exec(compile(open(path, encoding="utf-8").read(), path, "exec"), m.__dict__)
                        old, x["mod"] = x["mod"], m; getattr(old, "close", lambda: None)(); log("add-on", n, "loaded")
                    except Exception as e: log("add-on", n, "did not load, so the last good one stays:", type(e).__name__, e)
            read = getattr(x["mod"], "read", None)
            if read and now() >= x["next"]:
                x["next"] = now() + 2
                try: d = read(); x["data"] = d if isinstance(d, dict) and len(json.dumps(d)) < 100_000 else None
                except Exception as e: log("add-on", n, "read:", type(e).__name__, e); x["next"] = now() + 20
            out[n] = {"page": bool(v), "v": str(v), "data": x["data"]}
        return out
    def extra_post(self, name, what, data):
        x = self.extras.get(name); post = getattr(x and x["mod"], "post", None)
        if not post: return {"ok": False, "why": "This add-on isn't running"}
        try: return post(what, data, self) or {"ok": True}
        except Exception as e: log("add-on", name, what + ":", type(e).__name__, e); return {"ok": False, "why": "The add-on had a problem"}

    def own_stamp(self):
        try: return tuple(os.stat(os.path.join(HERE, f)).st_mtime_ns for f in ("server.py", "talk.py", "post.py", "rest.py", "names.py", "away.py", "usage.py", "tabletop.py", "rules5e.py", "box.py", "studio.json"))
        except OSError: return self.own

    def sound(self, stamp):
        """Only restart into a version that really starts: it is tried out first, in a process of its own."""
        if stamp == getattr(self, "bad", None): return False
        try: r = subprocess.run([sys.executable, os.path.abspath(__file__), "--check"], capture_output=True, text=True, timeout=30, creationflags=0x08000000 if os.name == "nt" else 0); why = (r.stderr or r.stdout or "").strip().splitlines()[-1:]
        except Exception as e: r, why = None, [str(e)]
        if r and r.returncode == 0: return True
        self.bad = stamp; log("the engine was changed, but the new one does not start, so this one carries on:", *why); return False

    def app_stamp(self):
        newest = 0
        for r, dirs, files in os.walk(APP):
            dirs[:] = [d for d in dirs if d != "vendor"]
            for f in files:
                try: newest = max(newest, os.stat(os.path.join(r, f)).st_mtime_ns)
                except OSError: pass
        for n in self.extra_names():
            for f in glob.glob(os.path.join(EXTRAS, n, "*.js")):
                try: newest = max(newest, os.stat(f).st_mtime_ns)
                except OSError: pass
        try: newest = max(newest, os.stat(os.path.join(HERE, "lines.txt")).st_mtime_ns)
        except OSError: pass
        return str(newest)

    def colour(self, name):
        for r in self.config.get("projects", []) + [dict(f, name=f["project"]) for f in self.config.get("feeds", [])]:
            if r["name"] == name and r.get("colour"): return r["colour"]
        return PALETTE[int(hashlib.sha1(name.encode()).hexdigest(), 16) % len(PALETTE)]

    def gather(self):
        for f in self.feeds: f.poll()
        if now() >= self.next_slow:
            live = self.sessions.live(); self.people = live + self.sessions.recent({w["id"] for w in live}); self.next_slow = now() + 0.7
        projects, people = {}, [dict(w) for w in self.people]
        def bay(name): return projects.setdefault(name, {"name": name, "colour": self.colour(name), "workers": [], "feed": None, "t": 0})
        for f in self.feeds:
            b = bay(f.spec["project"]); b["feed"] = f.view(); lead_name = (f.spec.get("lead_session") or "").lower(); lead = f.spec.get("lead_worker", "lead")
            chief = next((w for w in people if lead_name and lead_name in w["name"].lower()), None)
            for w in f.workers():
                if w["wid"] == lead and chief:                  # the same person seen twice: one body, the feed's words, the session's hands
                    chief["project"] = f.spec["project"]; chief["shots"] = (chief["shots"] + w["shots"])[-12:] if not w["shots"] else w["shots"]
                    chief["role"] = w["role"]; chief["feed_says"] = w["doing"]
                    chief["events"] = sorted(chief["events"] + w["events"], key=lambda e: e["t"])[-40:]
                    if w["state"] == "stuck": chief["state"] = "stuck"; chief["doing"] = w["doing"]
                    continue
                w["where"], w["open"], w["boss"] = "desk", bool(chief and chief.get("open")), chief["id"] if chief else None   # a feed worker has no window of its own: words go to the session that runs it
                b["workers"].append(w)
        finished, put = [], []
        def card(w, **more): return {"id": w["id"], "name": w["name"], "project": w["project"], "colour": self.colour(w["project"]), "t": w["t"], "text": (w.get("recap") or {}).get("text") or "", "steps": len(w.get("plan") or []), "shot": (w["shots"][-1] or {}).get("id") if w["shots"] else None, "open": bool(w.get("open")), **more}
        for w in people:                                        # at a desk, on a break, off the floor, finished for good and gone home, or put away by you
            if (q := w.get("q")) and not q.get("window") and not q.get("box") and self.away.since.get("later:" + w["id"]) == q["t"]:      # you said "not now" to this question: it waits, and so do they
                w["q"] = dict(q, wait=True); w["doing"], w["state"], w["also"] = (w["also"], "working", "") if w["also"] else ("Free, ready for new orders", "waiting", "")
            tail = self.sessions.tails.get(w["id"]); w["where"] = self.rest.place(w, tail); t = self.away.gone(w, tail.last if tail else w["t"])
            if t: put.append(card(w, away=t))
            elif w["where"] == "left": finished.append(card(w))
            else: bay(w["project"])["workers"].append(w)
        for b in list(projects.values()):                       # the same for people who only stand in a project's feed, and for a bay nobody is left in
            for w in [w for w in b["workers"] if w["source"] == "feed"]:
                if t := self.away.gone(w, w["t"]): b["workers"].remove(w); put.append(card(w, away=t))
            if not b["workers"] and self.away.empty(b["name"], (b["feed"] or {}).get("updated")): del projects[b["name"]]
        for w in finished + put + [w for b in projects.values() for w in b["workers"]]: w["title"] = w["name"]; w["name"] = self.names.of(w["id"]).get("name") or w["name"]      # the name they picked themselves; "title" is the session's
        extras = self.poll_extras()
        for n, x in extras.items():                             # what an add-on wants the workers to know
            d = x["data"] or {}
            if d.get("project") in projects and d.get("say"): projects[d["project"]].setdefault("notes", []).append(f"On the {n} board in this bay: {str(d['say'])[:900]}")
        for b in projects.values(): b["t"] = max([w["t"] for w in b["workers"]] + [(b["feed"] or {}).get("updated") or 0]); b["live"] = sum(w["state"] in ("working", "testing", "stuck") for w in b["workers"])
        order = sorted(projects.values(), key=lambda b: (b["feed"] is None, all(w["state"] == "done" for w in b["workers"]), b["name"].lower()))
        ids = {x["address"]: sid for sid, x in self.sessions.doors.items()}; names = {x["name"]: sid for sid, x in self.sessions.doors.items()}
        letters = [{"t": l["t"], "id": ids.get(l["address"]) or names.get(l["name"]), "name": l["name"], "text": l["text"], "kind": l["kind"]} for l in self.post.letters[-6:]]
        for l in letters: l["name"] = self.names.of(l["id"]).get("name") or l["name"]
        self.finished = sorted(finished, key=lambda w: -w["t"])[:14]; self.gone = sorted(put, key=lambda w: -w["away"]); self.crowd = [dict(w, colour=b["colour"]) for b in order for w in b["workers"]]
        return {"letters": letters, "finished": self.finished, "away": self.gone, "board": self.rest.n, "table": self.table.version, "usage": self.usage.view(), "extras": extras, "projects": order, "title": self.config.get("title", "Live Studio"), "build": self.build}

    def run(self):
        slow = 0
        while not self.stop:
            try:
                if now() > slow:
                    self.build = self.app_stamp(); slow = now() + 1.5; self.talk.tidy(); self.post.tidy(); self.rest.tidy_up(); self.rest.tick(self.crowd, self.clients > 0); self.names.tick(self.crowd, self.clients > 0); self.usage.tick(self.clients > 0); self.table.tick(self.clients > 0)
                    if (stamped := self.own_stamp()) != self.own and now() - self.busy > 15 and self.sound(stamped): log("the engine was updated: starting again"); self.stop = True; break
                BOXES.scan(); text = json.dumps(self.gather(), ensure_ascii=False, separators=(",", ":"))
                if text != self.text:
                    with self.changed: self.text = text; self.version += 1; self.changed.notify_all()
            except Exception as e: log("gather:", type(e).__name__, e)
            if self.clients > 0: self.last_client = now()
            elif now() - self.last_client > QUIET_STOP: log("no window open: stopping"); self.stop = True
            time.sleep(0.35)
        self.talk.tidy(all=True); self.post.tidy(all=True); self.rest.tidy_up(all=True); self.table.close()
        with self.changed: self.changed.notify_all()

    def put_away(self, d):
        """Clears people out of the hall, or brings them back. Somebody who is working right now stays: that is never clutter."""
        ids = {str(x) for x in (d.get("ids") or [])[:200]}; project = str(d.get("project") or ""); people = [w for p in json.loads(self.text).get("projects", []) for w in p["workers"]]
        if d.get("back"):
            if project: ids |= {w["id"] for w in self.gone if w["project"] == project} | {"project:" + project}
            else: ids |= {"project:" + w["project"] for w in self.gone if w["id"] in ids}
            self.away.back(ids); self.next_slow = 0; return {"back": sorted(ids)}
        if project: ids |= {w["id"] for w in people if w["project"] == project}
        found = {w["id"]: w for w in people + self.finished if w["id"] in ids}; at_it = lambda w: w.get("state") in BUSY or bool(w.get("also")); busy = [w["name"] for w in found.values() if at_it(w)]; go = [w for w in found.values() if not at_it(w)]
        self.away.put([w["id"] for w in go] + (["project:" + project] if project and not busy else [])); self.next_slow = 0
        return {"put": [{"id": w["id"], "name": w["name"]} for w in go], "busy": busy}

    def answer(self, d):
        """Your answer to a question somebody asked: one of their own choices, your own words, or both. Only while that question is still open."""
        w = next((w for p in json.loads(self.text).get("projects", []) for w in p["workers"] if w["id"] == d.get("id")), None); q = (w or {}).get("q"); text = str(d.get("text") or "").strip()[:1500]
        if not q or d.get("t") and abs(float(d["t"]) - q["t"]) > .01: return {"sent": [], "why": "That question isn't open any more"}
        if q.get("window"): return {"sent": [], "why": "This one can only be answered in its own window in Claude"}
        if d.get("later") and q.get("box"): return {"sent": [], "later": True}          # the box stays open in Claude, and on the desk computer
        if d.get("later"): self.away.since["later:" + w["id"]] = q["t"]; self.away.save(); self.next_slow = 0; return {"sent": [], "later": True}
        k = d.get("pick"); o = q["options"][k] if isinstance(k, int) and 0 <= k < len(q["options"]) else None
        if not o and not text: return {"sent": [], "why": "There was nothing to send"}
        if q.get("box"):          # straight into the box they opened, one question after the other
            try: end = BOXES.answer(w["id"], q, k, text)
            except OSError: return {"sent": [], "why": "The box could not be reached. Answer it in Claude"}
            if end is None: return {"sent": [], "why": "That box was just closed"}
            self.next_slow = 0; return {"sent": [{"id": w["id"], "name": w["name"], "ok": True}], "more": not end}
        words = f'My answer to your question "{q["text"]}"\n\n' + (f'{chr(65 + k)}: {o["label"]}' + (f' ({o["line"]})' if o["line"] else "") if o else "") + ("\n\n" if o and text else "") + text
        sent = self.post.send([w["id"]], words)
        if any(x["ok"] for x in sent) and (tail := self.sessions.tails.get(w["id"])): tail.said = max(tail.said, now()); self.next_slow = 0
        return {"sent": [dict(x, name=w["name"]) for x in sent]}

    def order(self, to, text):
        """Your words, to one worker, everyone on a project, or everyone who is here. To "board" they are only pinned up in the break room, to "board:12" as an answer in subject 12."""
        if to == "board" or to.startswith("board:"): return self.rest.pin(text, int(to[6:]) if to[6:].isdigit() else None)
        people = [w for p in json.loads(self.text).get("projects", []) for w in p["workers"] if w["state"] != "done"]; text = str(text or "").strip()
        if any(w["id"] == to and w["open"] for w in self.finished + self.gone): return {"sent": self.post.send([to], text)}      # called back from home
        if to == "all": ids = [w["id"] for w in people if w["source"] == "session"]
        elif to.startswith("project:"): ids = [w["id"] for w in people if w["source"] == "session" and w["project"] == to[8:]]
        else:
            w = next((w for w in people if w["id"] == to), None)
            if not w: return {"sent": [], "why": "That worker has left"}
            if w["source"] == "feed":
                if not w.get("boss"): return {"sent": [], "why": f"{w['name']} has no window of its own, and the session that runs it is closed"}
                ids, text = [w["boss"]], f"For your worker {w['title']}: {text}"
            else: ids = [to]
        if not ids: return {"sent": [], "why": "Nobody is here to hear it"}
        return {"sent": [dict(r, name=self.names.of(r["id"]).get("name") or r["name"]) for r in self.post.send(ids, text)]}

    def play(self, project):
        f = next((f for f in self.feeds if f.spec["project"] == project), None); path = f and f.exe()
        if not path: return {"ok": False, "why": "The game isn't ready yet"}
        subprocess.Popen([path], cwd=os.path.dirname(path), creationflags=0x00000008 | 0x00000200, close_fds=True, stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        log("portal started", base(path)); return {"ok": True}


def handler(studio, port):
    hosts = (f"127.0.0.1:{port}", f"localhost:{port}")

    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"
        def log_message(self, *a): pass
        def allowed(self, q): return secrets.compare_digest((q.get("k") or [""])[0] or self.headers.get("X-Studio", ""), studio.key)

        def send(self, code, data, kind="text/plain; charset=utf-8", cache="no-cache"):
            if isinstance(data, str): data = data.encode()
            self.send_response(code); self.send_header("Content-Type", kind); self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", cache); self.send_header("X-Content-Type-Options", "nosniff"); self.send_header("Cross-Origin-Resource-Policy", "same-origin")
            self.end_headers()
            if self.command != "HEAD": self.wfile.write(data)

        def do_HEAD(self): self.do_GET()
        def do_GET(self):
            try: self.get()
            except (ConnectionError, TimeoutError): self.close_connection = True

        def get(self):
            if self.headers.get("Host") not in hosts: return self.send(403, "no")
            u = urlsplit(self.path); path, q = unquote(u.path), parse_qs(u.query)
            if path == "/":
                with open(os.path.join(APP, "index.html"), encoding="utf-8") as f: page = f.read()
                return self.send(200, page.replace("%KEY%", studio.key).replace("%BUILD%", studio.build), TYPES[".html"], "no-store")
            if path == "/hello": return self.send(200, "live-studio")
            if path == "/favicon.ico": path = "/icon.png"
            if path == "/live": return self.stream() if self.allowed(q) else self.send(403, "no")
            if path == "/state": return self.send(200, studio.text, TYPES[".json"]) if self.allowed(q) else self.send(403, "no")
            if path == "/table": s = (q.get("since") or [""])[0]; return self.send(200, json.dumps(studio.table.view(int(s) if s.isdigit() else None), ensure_ascii=False), TYPES[".json"], "no-store") if self.allowed(q) else self.send(403, "no")
            if path == "/rest/board": return self.send(200, json.dumps(studio.rest.view(), ensure_ascii=False), TYPES[".json"], "no-store") if self.allowed(q) else self.send(403, "no")
            if path == "/lines":
                try:
                    with open(os.path.join(HERE, "lines.txt"), encoding="utf-8-sig") as f: return self.send(200, f.read())
                except OSError: return self.send(200, "")
            if path.startswith("/pic/"):
                if not self.allowed(q): return self.send(403, "no")
                try: w = max(0, min(2560, int((q.get("w") or ["0"])[0])))
                except ValueError: w = 0
                got = studio.pics.data(path[5:], w)
                return self.send(200, got[0], got[1], "private, max-age=86400, immutable") if got else self.send(404, "no such picture")
            if path.startswith("/talk/wav/"):
                got = studio.talk.wavs.get(int(path[10:]) if path[10:].isdigit() else -1) if self.allowed(q) else None
                return self.send(200, got, "audio/wav", "no-store") if got else self.send(404, "no such words")
            root, rel = APP, path.lstrip("/")
            if path.startswith("/x/"):                               # an add-on's own files, never its engine or anything hidden
                name, _, rel = path[3:].partition("/"); root = os.path.join(EXTRAS, name)
                if name not in studio.extras or os.path.splitext(rel)[1].lower() not in TYPES or any(q.startswith(".") for q in rel.split("/")): return self.send(404, "not here")
            full = os.path.normpath(os.path.join(root, rel))
            if not full.startswith(root + os.sep) or not os.path.isfile(full): return self.send(404, "not here")
            with open(full, "rb") as f: data = f.read()
            vendor = f"{os.sep}vendor{os.sep}" in full
            self.send(200, data, TYPES.get(os.path.splitext(full)[1].lower(), "application/octet-stream"), "max-age=86400" if vendor or "v" in q else "no-cache")

        def stream(self):
            self.send_response(200); self.send_header("Content-Type", "text/event-stream"); self.send_header("Cache-Control", "no-store"); self.send_header("Connection", "close"); self.end_headers()
            self.close_connection = True; studio.clients += 1; seen = -1 if studio.version else 0      # nothing to show before the first look round
            try:
                while not studio.stop:
                    with studio.changed:
                        if studio.version == seen: studio.changed.wait(5)
                        text, fresh, seen = studio.text, studio.version != seen, studio.version
                    self.wfile.write((f"data: {text}\n\n" if fresh else f"event: tick\ndata: {now():.0f}\n\n").encode()); self.wfile.flush()
            except OSError: pass
            finally: studio.clients -= 1; studio.last_client = now()

        def do_POST(self):
            u = urlsplit(self.path); studio.busy = studio.busy if u.path == "/rest/here" else now(); n = min(int(self.headers.get("Content-Length") or 0), 2_000_000 if u.path == "/talk/hear" else 200_000 if u.path.startswith("/x/") else 4000); body = self.rfile.read(n)
            origin = self.headers.get("Origin")
            if self.headers.get("Host") not in hosts or not self.allowed({}) or (origin and origin not in tuple("http://" + h for h in hosts)): return self.send(403, "no")
            if u.path == "/play":
                try: project = str(json.loads(body or b"{}").get("project"))
                except Exception: project = ""
                return self.send(200, json.dumps(studio.play(project)), TYPES[".json"])
            if u.path.startswith("/x/"):
                name, _, what = u.path[3:].partition("/")
                try: d = json.loads(body or b"{}")
                except Exception: d = {}
                return self.send(200, json.dumps(studio.extra_post(name, what, d if isinstance(d, dict) else {})), TYPES[".json"])
            if u.path.startswith("/rest/"):
                try: d = json.loads(body or b"{}"); return self.send(200, json.dumps(studio.rest.post(u.path[6:], d, studio.talk.speak)), TYPES[".json"])
                except (ConnectionError, TimeoutError): self.close_connection = True; return
                except Exception as e: log("break room:", type(e).__name__, e); return self.send(200, json.dumps({"ok": False, "wav": 0}), TYPES[".json"])
            if u.path.startswith("/table/"):
                try: d = json.loads(body or b"{}"); return self.send(200, json.dumps(studio.table.post(u.path[7:], d if isinstance(d, dict) else {}), ensure_ascii=False), TYPES[".json"])
                except (ConnectionError, TimeoutError): self.close_connection = True; return
                except Exception as e: log("game table:", type(e).__name__, e); return self.send(200, json.dumps({"ok": False, "why": "The table lost its thread for a moment. Try that again."}), TYPES[".json"])
            if u.path == "/answer":
                try: d = json.loads(body or b"{}"); return self.send(200, json.dumps(studio.answer(d if isinstance(d, dict) else {})), TYPES[".json"])
                except (ConnectionError, TimeoutError): self.close_connection = True; return
                except Exception as e: log("answer:", type(e).__name__, e); return self.send(200, json.dumps({"sent": [], "why": "The messenger had a problem, nothing is known to have been sent"}), TYPES[".json"])
            if u.path == "/away":
                try: d = json.loads(body or b"{}"); return self.send(200, json.dumps(studio.put_away(d if isinstance(d, dict) else {})), TYPES[".json"])
                except (ConnectionError, TimeoutError): self.close_connection = True; return
                except Exception as e: log("put away:", type(e).__name__, e); return self.send(200, json.dumps({"put": [], "busy": [], "why": "That didn't work"}), TYPES[".json"])
            if u.path == "/order":
                try: d = json.loads(body or b"{}"); return self.send(200, json.dumps(studio.order(str(d.get("to") or ""), d.get("text"))), TYPES[".json"])
                except (ConnectionError, TimeoutError): self.close_connection = True; return
                except Exception as e: log("order:", type(e).__name__, e); return self.send(200, json.dumps({"sent": [], "why": "The messenger had a problem, nothing is known to have been sent"}), TYPES[".json"])
            if u.path.startswith("/talk/"):
                try: return self.talk(u.path[6:], body)
                except (ConnectionError, TimeoutError): self.close_connection = True; return
                except Exception as e: log("talk:", type(e).__name__, e); return self.send(200, json.dumps({"end": True, "text": "", "why": "The voices had a problem"}), TYPES[".json"])
            self.send(404, "not here")

        def talk(self, what, body):
            if what == "hear": return self.send(200, json.dumps(studio.talk.hear(body)), TYPES[".json"])
            d = json.loads(body or b"{}"); wid = str(d.get("id") or "")
            if what == "near": return self.send(200, json.dumps(studio.talk.near(wid)), TYPES[".json"])
            if what == "read":                                     # a session's own answer, read out loud: only words that really came in
                text = str(d.get("text") or "")
                return self.send(200, json.dumps({"wav": studio.talk.speak(wid, text) if any(l["text"] == text for l in studio.post.letters) else 0}), TYPES[".json"])
            if what != "say": return self.send(404, "not here")
            self.send_response(200); self.send_header("Content-Type", "application/x-ndjson"); self.send_header("Cache-Control", "no-store"); self.send_header("Connection", "close"); self.end_headers(); self.close_connection = True
            for x in studio.talk.answer(json.loads(studio.text), wid, short(d.get("text"), 600), bool(d.get("greet")), bool(d.get("far")), bool(d.get("meet"))): self.wfile.write((json.dumps(x) + "\n").encode()); self.wfile.flush()
    return H


class Server(ThreadingHTTPServer):
    request_queue_size = 64      # two windows that open at once ask for everything at the same moment
    allow_reuse_address = False      # on Windows "reuse" would let two copies share the port
    daemon_threads = True
    def handle_error(self, request, client_address): pass


def edge():
    for root in (os.environ.get("ProgramFiles(x86)"), os.environ.get("ProgramFiles"), os.environ.get("LOCALAPPDATA")):
        p = os.path.join(root or "", "Microsoft", "Edge", "Application", "msedge.exe")
        if os.path.isfile(p): return p


def open_window(url):
    """An app window with its own small profile, so it can't disturb the user's browser."""
    p = edge()
    if not p: import webbrowser; webbrowser.open(url); return
    subprocess.Popen([p, f"--app={url}", f"--user-data-dir={os.path.join(HERE, 'window')}", "--window-size=1600,900", "--no-first-run", "--no-default-browser-check",
                      "--disable-features=msEdgeSidebarV2,Translate", "--autoplay-policy=no-user-gesture-required"], creationflags=0x00000008, close_fds=True)


def main():
    if "--check" in sys.argv: Studio().gather(); print("ok"); return            # does this version start and read the work?
    if sys.stdout is None or os.path.basename(sys.executable).lower() == "pythonw.exe":
        sys.stdout = sys.stderr = open(os.path.join(HERE, "studio.log"), "w", encoding="utf-8")
    studio = Studio(); port = int(os.environ.get("PORT") or studio.config.get("port", 8791)); url = f"http://127.0.0.1:{port}/"
    try: server = Server(("127.0.0.1", port), handler(studio, port))
    except OSError:
        log("already running:", url)
        if "--open" in sys.argv: open_window(url)
        return
    threading.Thread(target=studio.run, daemon=True).start(); threading.Thread(target=server.serve_forever, daemon=True).start()
    log("Live Studio at", url)
    if "--open" in sys.argv: open_window(url)
    try:
        while not studio.stop: time.sleep(0.5)
    except KeyboardInterrupt: studio.stop = True
    server.shutdown()


if __name__ == "__main__": main()

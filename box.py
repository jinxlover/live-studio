"""Question boxes you can answer in the hall.

A session that opens a question box in Claude (AskUserQuestion) starts this file as its helper: a PermissionRequest hook, set up in
docs/SETUP.md. The box stays open in Claude as always. The helper lays the questions in boxes/ and waits there; the studio shows them, and
your answer goes back the same way. Whoever is first counts: answer in Claude and the hall lets go, answer in the hall and the box closes.
It only ever carries answers to questions. A permission is never asked, seen or given here.

   boxes/<session>.<number>.json          the questions, kept fresh by the helper every two seconds for as long as the box is open
   boxes/<session>.<number>.answer        your answers, written by the studio, taken and deleted by the helper
"""
import json, os, sys, threading, time

HERE = os.path.dirname(os.path.abspath(__file__)); DIR = os.environ.get("STUDIO_BOXES") or os.path.join(HERE, "boxes")
LONGEST, FRESH = 6 * 3600, 20          # a helper gives up after six hours. A box whose helper has been silent for 20 seconds is closed


def write(path, d):
    with open(path + ".tmp", "w", encoding="utf-8") as f: json.dump(d, f, ensure_ascii=False)
    os.replace(path + ".tmp", path)


def alive(pid):
    """Is that helper still running? Claude may end it without a word, and then its box is closed too."""
    if os.name != "nt":
        try: os.kill(pid, 0); return True
        except OSError: return False
    import ctypes; from ctypes import wintypes as w; k = ctypes.WinDLL("kernel32", use_last_error=True); k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]; k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]; k.CloseHandle.argtypes = [w.HANDLE]
    h = k.OpenProcess(0x00100000, False, pid)
    if not h: return ctypes.get_last_error() == 5
    on = k.WaitForSingleObject(h, 0) == 258; k.CloseHandle(h); return on


def parent():
    """A question to ask again and again: is the session that started this helper still there? Claude may start it through a shell, which only waits for us: look past those."""
    if os.name != "nt": first = os.getppid(); return lambda: os.getppid() == first
    import ctypes; from ctypes import wintypes as w; k = ctypes.WinDLL("kernel32", use_last_error=True)
    class Entry(ctypes.Structure): _fields_ = [("size", w.DWORD), ("usage", w.DWORD), ("pid", w.DWORD), ("heap", ctypes.c_size_t), ("module", w.DWORD), ("threads", w.DWORD), ("parent", w.DWORD), ("prio", ctypes.c_long), ("flags", w.DWORD), ("exe", w.WCHAR * 260)]
    k.CreateToolhelp32Snapshot.restype = k.OpenProcess.restype = w.HANDLE; k.OpenProcess.argtypes = [w.DWORD, w.BOOL, w.DWORD]; k.WaitForSingleObject.argtypes = [w.HANDLE, w.DWORD]; k.CloseHandle.argtypes = [w.HANDLE]
    k.Process32FirstW.argtypes = k.Process32NextW.argtypes = [w.HANDLE, ctypes.POINTER(Entry)]; snap = k.CreateToolhelp32Snapshot(2, 0); e = Entry(size=ctypes.sizeof(Entry)); all_ = {}; more = k.Process32FirstW(snap, ctypes.byref(e))
    while more: all_[e.pid] = (e.parent, e.exe.lower()); more = k.Process32NextW(snap, ctypes.byref(e))
    k.CloseHandle(snap); pid = os.getppid()
    for _ in range(6):
        if pid in all_ and all_[pid][1] in ("bash.exe", "sh.exe", "cmd.exe", "powershell.exe", "pwsh.exe", "py.exe", "python.exe") and all_[pid][0] in all_: pid = all_[pid][0]
    h = k.OpenProcess(0x00100000, False, pid); return lambda: not h or k.WaitForSingleObject(h, 0) == 258


def closed(path, since, first):
    """Was the box answered in Claude? Then its result stands in the session's own log."""
    try:
        with open(path, "rb") as f: f.seek(max(0, os.path.getsize(path) - 400000)); rows = f.read().decode("utf-8", "replace").splitlines()
    except OSError: return False
    ask = None
    for r in rows:
        if "AskUserQuestion" not in r and (not ask or ask not in r): continue
        try: blocks = (json.loads(r).get("message") or {}).get("content")
        except ValueError: continue
        for b in blocks if isinstance(blocks, list) else []:
            if not isinstance(b, dict): continue
            if b.get("type") == "tool_use" and b.get("name") == "AskUserQuestion" and first in json.dumps(b.get("input"), ensure_ascii=False): ask = b.get("id")
            elif ask and b.get("type") == "tool_result" and b.get("tool_use_id") == ask: return True
    return False


def helper():
    """The session's side. Says nothing at all when there is no answer from the hall: then only Claude's own box counts."""
    d = json.loads(sys.stdin.buffer.read().decode("utf-8")); inp = d.get("tool_input") or {}; qs = inp.get("questions")
    if d.get("tool_name") != "AskUserQuestion" or not isinstance(qs, list) or not qs: return
    sid = "".join(c for c in str(d.get("session_id") or "") if c.isalnum() or c == "-"); t0 = time.time()
    if not sid: return
    os.makedirs(DIR, exist_ok=True); f = os.path.join(DIR, f"{sid}.{os.getpid()}.json"); back = f[:-5] + ".answer"; first = json.dumps(qs[0].get("question"), ensure_ascii=False)
    try:
        write(f, {"session": sid, "t": t0, "questions": qs}); beat = look = t0; there = parent()
        while (t := time.time()) - t0 < LONGEST and os.path.exists(f):
            if os.path.exists(back):
                with open(back, encoding="utf-8") as h: answers = json.load(h)["answers"]
                sys.stdout.buffer.write(json.dumps({"hookSpecificOutput": {"hookEventName": "PermissionRequest", "decision": {"behavior": "allow", "updatedInput": {**inp, "answers": answers}}}}).encode()); sys.stdout.flush(); return
            if t - beat > 2: beat = t; os.utime(f)
            if t - look > 3:
                look = t
                if not there() or closed(str(d.get("transcript_path") or ""), t0, first): return
            time.sleep(.2)
    finally:
        for x in (f, back):
            try: os.remove(x)
            except OSError: pass


class Boxes:
    """The studio's side: every open box as one question at a time, so each card, page and controller treats it like any other question."""
    def __init__(self, short, choices): self.short, self.choices, self.open, self.lock, self.done = short, choices, {}, threading.Lock(), {}

    def scan(self):
        seen = {}; names = os.listdir(DIR) if os.path.isdir(DIR) else []
        for n in names:
            p = os.path.join(DIR, n)
            try:
                if time.time() - os.path.getmtime(p) > FRESH or n.endswith(".json") and not alive(int(n.split(".")[-2])): os.remove(p); continue          # its helper was ended from outside
                if n.endswith(".json"): seen[n] = p
            except (OSError, ValueError, IndexError): continue
        with self.lock:
            for n in [n for n in self.open if n not in seen]: del self.open[n]
            for n, p in seen.items():
                if n in self.open: continue
                try:
                    with open(p, encoding="utf-8") as f: d = json.load(f)
                    self.open[n] = {"session": d["session"], "t": d["t"], "qs": [q for q in d["questions"] if isinstance(q, dict) and q.get("question")], "all": d["questions"], "at": 0, "step": 0, "picked": [], "answers": {}, "path": p}
                except (OSError, ValueError, KeyError, TypeError): pass

    def of(self, sid): return max((b for b in self.open.values() if b["session"] == sid), key=lambda b: b["t"], default=None)

    def ask(self, sid, window):
        """The question to show now. None: no helper, the box can only be answered in Claude. False: it is just opening or just answered, so show nothing yet."""
        with self.lock:
            b = self.of(sid)
            if self.done.get(sid, 0) > time.time() - 8 and (not b or b["at"] >= len(b["qs"])): return False
            if not b or b["at"] >= len(b["qs"]): return False if window and time.time() - window["t"] < 4 else None
            q = b["qs"][b["at"]]; n = len(b["qs"]); o = self.choices(q.get("options"), "description"); many = bool(q.get("multiSelect")); about = [f"Question {b['at'] + 1} of {n}."] if n > 1 else []
            if many:
                o = [x for x in o if x["label"] not in b["picked"]]; about.append(f"Chosen so far: {', '.join(b['picked'])}." if b["picked"] else "You can choose more than one.")
                if b["picked"]: o = [{"label": "That's all", "line": "", "end": True}] + o
            return {"t": round(b["t"] + b["step"] * .05, 3), "text": self.short(q["question"], 400), "options": o[:6], "about": " ".join(about), "box": True}

    def answer(self, sid, q, pick, text):
        """One answer. True when that was the last one and everything is on its way back to the session."""
        with self.lock:
            b = self.of(sid)
            if not b or b["at"] >= len(b["qs"]): return None
            now, o = b["qs"][b["at"]], q["options"][pick] if isinstance(pick, int) and 0 <= pick < len(q["options"]) else None; b["step"] += 1
            full = lambda x: next((str(y.get("label")) for y in now.get("options") or [] if isinstance(y, dict) and self.short(y.get("label"), 60) == x["label"]), x["label"])
            if now.get("multiSelect"):
                if o and not o.get("end"): b["picked"].append(full(o))
                if text: b["picked"].append(text)
                if not (text or o and o.get("end") or len(b["picked"]) >= len(now.get("options") or [])): return False
                b["answers"][now["question"]] = ", ".join(b["picked"])
            else: b["answers"][now["question"]] = f"{full(o)}. {text}" if o and text else full(o) if o else text
            b["at"] += 1; b["picked"] = []
            if b["at"] < len(b["qs"]): return False
            write(b["path"][:-5] + ".answer", {"answers": b["answers"]}); self.done[sid] = time.time(); return True


if __name__ == "__main__":
    try: helper()
    except Exception: pass          # whatever goes wrong here, the box in Claude stays as it is

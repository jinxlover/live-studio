"""How much of the Claude plan is used, for the meter over the entrance.

Claude Code itself is asked (`claude -p /usage`): that uses no model, costs nothing, and no key or login file is ever opened here.
Every answer of a voice also carries the newest numbers, so while people talk the meter moves without asking.
The last reading is kept in usage.json, on this PC only: never publish that file, or a picture of the meter with real numbers."""
import json, os, re, shutil, subprocess, threading, time

HERE = os.path.dirname(os.path.abspath(__file__)); KEPT = os.environ.get("STUDIO_USAGE") or os.path.join(HERE, "usage.json"); SPAN = {"session": 5 * 3600, "week": 7 * 86400}
QUIET = os.path.join(HERE, "voice")      # what runs in there is the studio's own, so the hall doesn't show it as a worker
LINE = re.compile(r"^(Current [^:]+): (\d+)% used(.*)$", re.M); AT = re.compile(r"(?:([A-Z][a-z]{2})[a-z]* (\d+)(?:, (\d{4}))?,?\s+(?:at )?)?(\d{1,2})(?::(\d\d))?\s*([ap]m)", re.I); MONTHS = "jan feb mar apr may jun jul aug sep oct nov dec".split()


def when(text, now):
    """'Jan 1, 2027, 12am' or '3:30pm' as a moment."""
    m = AT.search(text)
    if not m: return None
    mon, day, year, h, mi, half = m.groups(); n = time.localtime(now); h = int(h) % 12 + (12 if half.lower() == "pm" else 0); mi = int(mi or 0)
    if not mon: t = time.mktime((n.tm_year, n.tm_mon, n.tm_mday, h, mi, 0, 0, 0, -1)); return t if t > now else time.mktime((n.tm_year, n.tm_mon, n.tm_mday + 1, h, mi, 0, 0, 0, -1))
    y = int(year or n.tm_year); t = time.mktime((y, MONTHS.index(mon.lower()) + 1, int(day), h, mi, 0, 0, 0, -1)); return t if year or t > now - 86400 else time.mktime((y + 1, MONTHS.index(mon.lower()) + 1, int(day), h, mi, 0, 0, 0, -1))


def read(text, now):
    """The limits in what Claude Code prints: the 5-hour session, the week, and single models."""
    out = []
    for name, used, rest in LINE.findall(text):
        low = name.lower(); key = "session" if "session" in low else "week"; model = re.search(r"\((?!all models)([^)]+)\)", name); out.append({"key": f"{key}:{model.group(1)}" if model else key, "name": f"{model.group(1)}, this week" if model else "Last 5 hours" if key == "session" else "This week", "used": int(used), "resets": when(rest.partition("resets")[2], now), "span": SPAN[key]})
    return sorted(out, key=lambda w: (w["key"] != "week", w["key"] != "session"))


def rate(past, now):
    """How fast the week is being used, in percent an hour, from readings [[t, percent]...] in whole percents.
    Only an unbroken stretch counts (the hall was open), and only from an hour on. The moments when the number went up are what is timed:
    that is far steadier than one reading minus another. Slow use needs more than an hour to show, so it looks back up to 6 hours for 4 steps."""
    run = past[-1:]
    for a in reversed(past[:-1]):
        if run[0][0] - a[0] > 1500 or a[1] > run[0][1]: break
        run.insert(0, a)
    if not run or run[-1][0] - run[0][0] < 3540: return {"minutes": int((run[-1][0] - run[0][0]) / 60) if run else 0}
    end = run[-1][0]
    for hours in (1, 2, 3, 4, 5, 6):
        part = [a for a in run if a[0] >= end - hours * 3600 - 60]; ups = [((a[0] + b[0]) / 2, b[1], b[1] - a[1]) for a, b in zip(part, part[1:]) if b[1] > a[1]]
        if len(ups) >= 4 or part[0] is run[0]: break
    long = (end - part[0][0]) / 3600; d = {"minutes": 60, "hours": max(1, round(long))}
    if not ups: return {**d, "hour": 0, "under": round(1 / long, 2)}
    if len(ups) == 1: return {**d, "hour": round(ups[0][2] / long, 2)}
    steps = ups[-1][1] - ups[0][1]; per = steps / max(ups[-1][0] - ups[0][0], 300) * 3600
    return {**d, "hour": round(min(per, (steps + 1) / max(end - ups[0][0], 300) * 3600), 2)}      # no new step for a while: it has slowed down


class Usage:
    def __init__(self, config, log):
        self.past = []; self.config, self.log, self.windows, self.t, self.busy, self.next, self.lock = config.get("usage", {}), log, [], 0, False, 0, threading.Lock()
        try:
            with open(KEPT, encoding="utf-8") as f: d = json.load(f); self.windows, self.t = d["windows"], d["t"]; self.past = d.get("past") or []
        except Exception: pass
    def view(self): return {"t": self.t, "windows": self.windows, "rate": self.speed()} if self.windows and self.config.get("show", True) else None
    def speed(self):
        try: return rate(self.past, self.t)
        except Exception: return None
    def week(self): return next((w["used"] for w in self.windows if w["key"] == "week" and (w["resets"] or 0) > time.time()), None)
    def tick(self, watching):
        if watching and self.config.get("show", True) and self.config.get("ask", True) and not self.busy and time.time() > self.next: self.busy = True; threading.Thread(target=self.ask, daemon=True).start()
    def ask(self):
        try:
            exe = shutil.which("claude") or os.path.expanduser("~/.local/bin/claude.exe"); env = {k: v for k, v in os.environ.items() if not k.upper().startswith(("CLAUDE", "ANTHROPIC"))}
            os.makedirs(QUIET, exist_ok=True); r = subprocess.run([exe, "-p", "/usage", "--output-format", "json", "--no-session-persistence", "--setting-sources", "", "--strict-mcp-config"], capture_output=True, stdin=subprocess.DEVNULL, cwd=QUIET, env=env, timeout=240, creationflags=(0x08000000 | 0x4000) if os.name == "nt" else 0); got = read(json.loads(r.stdout.decode("utf-8", "replace")).get("result") or "", time.time())
            if got: self.keep(got)
            else: self.log("usage: Claude Code named no limits")
        except Exception as e: self.log("usage:", type(e).__name__, str(e)[:120])
        finally: self.next = time.time() + 60 * max(2, self.config.get("minutes_between", 5)); self.busy = False
    def keep(self, windows):
        with self.lock:
            self.windows, self.t = windows, round(time.time()); w = next((w for w in windows if w["key"] == "week"), None)
            if w:
                if self.past and w["used"] < self.past[-1][1] - 1: self.past = []                 # a new week
                self.past = [a for a in self.past if a[0] > self.t - 7 * 3600] + [[self.t, max(w["used"], self.past[-1][1]) if self.past else w["used"]]]
            try:
                with open(KEPT + ".tmp", "w", encoding="utf-8") as f: json.dump({"t": self.t, "windows": windows, "past": self.past}, f)
                os.replace(KEPT + ".tmp", KEPT)
            except OSError: pass
    def note(self, info):
        """The limits that come along with every answer of a voice. They are rounded down, so they only ever raise the meter, or start a new window."""
        if not self.config.get("ask", True): return
        now, new = time.time(), [dict(w) for w in self.windows]
        for k, key in (("five_hour", "session"), ("seven_day", "week")):
            d = (info.get("unifiedWindows") or {}).get(k)
            if not d or d.get("utilization") is None: continue
            used, resets, have = round(d["utilization"] * 100), d.get("resetsAt"), next((w for w in new if w["key"] == key), None)
            if not have: new.append({"key": key, "name": "Last 5 hours" if key == "session" else "This week", "used": used, "resets": resets, "span": SPAN[key]})
            elif resets and abs((have["resets"] or 0) - resets) > 3600: have.update(used=used, resets=resets)
            else: have["used"] = max(have["used"], used)
        if new != self.windows: self.keep(new)

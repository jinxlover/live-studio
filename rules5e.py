"""The rules at the game table: 5th edition as in the System Reference Document 5.1 (srd.json holds its numbers and the notice its licence asks for).

Everything that is true at the table lives in one plain dict, `g`, that is saved as it is. `World` is the only one that changes it.
A mind asks for something, World does it or says No with the reason in plain words, and everything that came of it is written down twice:
in the log for whoever plays, and in `news` for the minds that have to tell it. No mind ever makes up a number.
"""
import difflib, heapq, json, os, re, secrets

HERE = os.path.dirname(os.path.abspath(__file__))
with open(os.path.join(HERE, "srd.json"), encoding="utf-8") as f: SRD = json.load(f)
ABILITIES = {"str": "Strength", "dex": "Dexterity", "con": "Constitution", "int": "Intelligence", "wis": "Wisdom", "cha": "Charisma"}
SKILLS = {"Acrobatics": "dex", "Animal Handling": "wis", "Arcana": "int", "Athletics": "str", "Deception": "cha", "History": "int", "Insight": "wis", "Intimidation": "cha", "Investigation": "int", "Medicine": "wis", "Nature": "int",
          "Perception": "wis", "Performance": "cha", "Persuasion": "cha", "Religion": "int", "Sleight of Hand": "dex", "Stealth": "dex", "Survival": "wis"}
XP = [0, 300, 900, 2700, 6500, 14000]
OUT = {"unconscious", "asleep", "paralyzed", "stunned", "incapacitated", "petrified", "turned"}       # can't act
HELD = OUT - {"incapacitated", "turned"} | {"restrained", "blinded"}                                    # easier to hit
WALK, SLOW, HIGH, LOW = ".,~/=<", ",~", "#+ ", "T^"                                                    # where you can go, where it takes twice as long, what hides everything, what gives cover
BRIEF = {"dodging", "disengaged", "helped", "reckless", "shielded", "surprised"}    # gone by the beginning of your next turn


class No(Exception):
    """It can't be done, and why, in words anybody at the table understands."""


def die(n): return secrets.randbelow(n) + 1                       # the only place where a number comes from
def mod(score): return (int(score) - 10) // 2
def sign(n): return f"+{n}" if n >= 0 else str(n)
def feet(n): return f"{n} feet"
def listing(names): names = list(names); return " and ".join([", ".join(names[:-1]), names[-1]] if len(names) > 1 else names)
def plain(s): return re.sub(r"[^a-z0-9]+", " ", str(s or "").lower()).strip()


def pick(name, options, key=lambda x: x, close=.72):
    """The one that was meant, however it was spelt."""
    want, options = plain(name), list(options)
    if not want: return None
    for test in (lambda o: o == want, lambda o: o.startswith(want) or want.startswith(o), lambda o: want in o or o in want):
        got = [o for o in options if (p := plain(key(o))) and test(p)]
        if got: return min(got, key=lambda o: abs(len(plain(key(o))) - len(want)))
    best = max(options, key=lambda o: difflib.SequenceMatcher(None, plain(key(o)), want).ratio(), default=None)
    return best if best is not None and difflib.SequenceMatcher(None, plain(key(best)), want).ratio() >= close else None


def pieces(text):
    """"1d8+3 piercing plus 2d6 poison" -> [(1, 8, 3, "piercing"), (2, 6, 0, "poison")]"""
    out = []
    for n, d, s, m, flat, kind in re.findall(r"(?:(\d*)d(\d+)\s*(?:([+-])\s*(\d+)(?!\s*d))?|(?<![\dd])(\d+)(?!\s*d))\s*(acid|bludgeoning|cold|fire|force|lightning|necrotic|piercing|poison|psychic|radiant|slashing|thunder)?", str(text or "").lower()):
        plus = int(m or 0) * (-1 if s == "-" else 1); out.append((0, 0, int(flat), kind) if not d else (0, 0, int(n or 1) + plus, kind) if d == "1" else (int(n or 1), int(d), plus, kind))
    return out


def throw(text, twice=False):
    """Rolls an expression. Gives the dice, the fixed part, the total and the amounts by kind. twice: a critical hit doubles the dice, not the rest."""
    dice, by, plus = [], [], 0
    for n, d, m, kind in pieces(text):
        got = [die(d) for _ in range(n * (2 if twice else 1))] if d else []; dice += [{"d": d, "v": v, "keep": True} for v in got]; plus += m; by.append((max(0, sum(got) + m), kind))
    return {"dice": dice, "mod": plus, "total": sum(a for a, _ in by), "by": by}


def d20(plus, how="", more=(), lucky=False):
    """A d20 test. more: extra dice like the d4 of a blessing, e.g. [("1d4", 1)]. lucky: a halfling rolls a 1 again."""
    v = [die(20) for _ in range(2 if how else 1)]
    if lucky: v = [die(20) if x == 1 else x for x in v]
    keep = max(v) if how == "adv" else min(v) if how == "dis" else v[0]; at = v.index(keep); dice = [{"d": 20, "v": x, "keep": i == at} for i, x in enumerate(v)]; total = keep + plus
    for text, s in more:
        for q in throw(text)["dice"]: dice.append(dict(q, **({"minus": True} if s < 0 else {}))); total += s * q["v"]
    return {"dice": dice, "mod": plus, "total": total, "face": keep}


def reach(text, melee=5):
    """"80/320" -> (80, 320), "reach 10 ft" -> (10, 10), "melee" -> (5, 5)"""
    n = [int(x) for x in re.findall(r"\d+", str(text or ""))]; return (n[0], n[-1]) if n and n[0] else (melee, melee)


# ------------------------------------------------------------------------------------------------------------- people
def klass(b): return pick(re.split(r"[\s(,/]", str(b.get("class") or "").strip())[0], SRD["classes"]) or "fighter"
def prof(b): return 2 + (max(1, b.get("level", 1)) - 1) // 4
def bare(text): return re.sub(r"\s*\(.*?\)|\s*[x\u00d7]\s*\d+$|^\d+\s*x?\s+", "", str(text)).strip()


def fill(b):
    """Completes a character sheet that came from a story or from somebody's own words, and leaves alone what is on it already."""
    k = klass(b); c = SRD["classes"][k]; level = b["level"] = max(1, int(b.get("level") or 1)); race = pick(b.get("race"), SRD["races"], close=.8); r = SRD["races"].get(race, {}); p = prof(b)
    st = b["stats"] = {a: int((b.get("stats") or {}).get(a, 10)) for a in ABILITIES}; m = b["mods"] = {a: mod(v) for a, v in st.items()}
    b["saves"] = {a: int((b.get("saves") or {}).get(a, m[a] + (p if a in c["saves"] else 0))) for a in ABILITIES}
    known = {pick(s, SKILLS): v for s, v in (b.get("skills") or {}).items()} if isinstance(b.get("skills"), dict) else {pick(s, SKILLS): None for s in b.get("skills") or c["skills"][:2]}
    b["skills"] = {s: int(known[s]) if isinstance(known.get(s), (int, float)) else m[a] + (p if s in known else 0) for s, a in SKILLS.items()}
    top = c["die"] + m["con"] + (level - 1) * (c["die"] // 2 + 1 + m["con"]); hp = b.get("hp"); hp = hp if isinstance(hp, list) and len(hp) == 2 else [hp, hp] if hp else [top, top]; b["hp"] = [int(hp[0]), int(hp[1])]
    b["speed"] = int(re.search(r"\d+", str(b.get("speed") or r.get("speed", 30))).group()); b["xp"] = max(int(b.get("xp") or 0), XP[min(level, 6) - 1])
    b["items"] = [i if isinstance(i, str) else str(i.get("name") or i.get("what") or "") + (f" x{i['n']}" if i.get("n", 1) != 1 else "") for i in b.get("items") or []]; b["coins"] = {q: int(v) for q, v in (b.get("coins") or {}).items() if str(v).lstrip("-").isdigit()} or {"gp": 0}
    if not b.get("ac"): b["ac"] = armour(b)
    b["features"] = list(dict.fromkeys([f if isinstance(f, str) else str(f.get("name")) for f in b.get("features") or []] + [f for q in range(1, level + 1) for f in c["gets"].get(str(q), [])] + r.get("features", [])))
    b["attacks"] = [dict(a, hit=int(str(a.get("hit") or 0).replace("+", "") or 0), damage=str(a.get("damage") or "1"), range=str(a.get("range") or "5")) for a in b.get("attacks") or [] if a.get("name")] or [strike(b, w) for w in c["weapons"]]
    cast = c.get("cast"); b["casting"] = {"stat": cast, "hit": m[cast] + p, "dc": 8 + m[cast] + p} if cast else None
    b["spells"] = [(SRD["spells"][s]["name"] if (s := pick(x if isinstance(x, str) else x.get("name"), SRD["spells"], close=.86)) else (x if isinstance(x, str) else str(x.get("name")))) for x in b.get("spells") or []]
    slots = c.get("slots", {}).get(str(level), {}); b["slots"] = {q: list(v) if isinstance(v, list) else [int(v), int(v)] for q, v in (b.get("slots") or {}).items()} or {q: [n, n] for q, n in slots.items()}
    b["uses"] = {n: v for n, v in (b.get("uses") or {}).items()} or uses(b); b["dice"] = b.get("dice") or [level, level]
    b.setdefault("conditions", []); b.setdefault("fx", []); b.setdefault("inspiration", False); b.setdefault("look", ""); b.setdefault("about", ""); b.setdefault("name", b.get("id", "")); b["resist"] = sorted(set(b.get("resist") or []) | set(r.get("resist", [])))
    b["temp"], b["death"] = b.get("temp", 0), b.get("death") or [0, 0]; b["passive"] = 10 + b["skills"]["Perception"]; return b


def uses(b):
    """How often each feature can be used, and what brings it back."""
    out = {}
    for f in b["features"]:
        n = (SRD["features"].get(plain(f)) or {}).get("uses")
        if n: n = {"level": b["level"], "lay": 5 * b["level"], "cha": max(1, b["mods"]["cha"]), "wis": max(1, b["mods"]["wis"]), "rage": 2 if b["level"] < 3 else 3}.get(n, n); out[f] = [n, n]
    return out


def armour(b):
    d, best, shield, k = b["mods"]["dex"], None, 0, klass(b); best = 10 + d + (b["mods"]["con"] if k == "barbarian" else b["mods"]["wis"] if k == "monk" else 0)
    for i in b.get("items") or []:
        a = SRD["armour"].get(pick(bare(i), SRD["armour"], close=.86) or "")
        if not a or plain(bare(i)) not in (plain(a["name"]), plain(a["name"]) + " armor", plain(a["name"]) + " armour"): continue
        if a.get("shield"): shield = 2
        else: best = max(best, a["ac"] + (min(d, a["dex"]) if a["dex"] is not None else d))
    return best + shield


def strike(b, weapon):
    """An attack with a weapon of the SRD, worked out from the sheet."""
    k = pick(bare(weapon), SRD["weapons"]); w = SRD["weapons"][k]; s = b["mods"]["str"]; d = b["mods"]["dex"]; m = max(s, d) if w.get("finesse") or klass(b) == "monk" and not w.get("range") else d if w.get("range") else s
    style = " ".join(b.get("features") or []); hit = m + prof(b) + (2 if "Archery" in style and w.get("range") else 0); m += 2 if "Dueling" in style and not w.get("range") and not w.get("two") else 0
    return {"name": w["name"], "hit": hit, "damage": f"{w['damage'].split()[0]}{sign(m) if m else ''} {w['damage'].split()[1]}", "range": w.get("range") or w.get("thrown") or str(w.get("reach", 5))}


def creature(kind, tid, name, side="foe"):
    """A living thing out of the stat blocks."""
    k = pick(kind, SRD["creatures"], close=.8)
    if not k: raise No(f"There is no creature called \"{kind}\" in the book. There are: " + ", ".join(sorted(SRD["creatures"])))
    c = SRD["creatures"][k]; st = dict(zip(ABILITIES, c["stats"])); hp = max(1, throw(c["hp"])["total"]); m = {a: mod(v) for a, v in st.items()}
    return {"id": tid, "is": k, "name": name or c["name"], "side": side, "look": c.get("look") or k, "x": -1, "y": -1, "size": c.get("size", 1), "hp": [hp, hp], "ac": c["ac"], "speed": c["speed"], "stats": st, "mods": m, "saves": dict(m, **c.get("saves", {})),
            "skills": c.get("skills", {}), "attacks": c["attacks"], "multi": c.get("multi"), "traits": c.get("traits", []), "resist": c.get("resist", []), "immune": c.get("immune", []), "weak": c.get("weak", []), "never": c.get("never", []), "xp": c["xp"], "level": max(1, int(c["cr"])),
            "fx": [], "conditions": [], "temp": 0, "casting": c.get("casting"), "spells": c.get("spells", []), "breath": c.get("breath"), "passive": 10 + c.get("skills", {}).get("Perception", m["wis"])}


def tweak(c, t, n=0):
    """What a story changes about a creature: {"name", "names", "hp", "speed", "ac", "xp", "resist", "immune", "damage", "kind", "race", "note"}."""
    names = t.get("names") or []; c["name"] = names[n] if n < len(names) else t.get("name") or c["name"]
    for k in ("speed", "ac", "xp"): c[k] = int(t.get(k) or c[k])
    if t.get("hp"): c["hp"] = [int(t["hp"])] * 2
    for k in ("resist", "immune", "weak", "never", "traits"): c[k] = list(dict.fromkeys(list(c.get(k) or []) + list(t.get(k) or [])))
    d = str(t.get("damage") or ""); m = re.match(r"(\w+) instead of (\w+)", d)
    if m: c["attacks"] = [dict(a, damage=a["damage"].replace(m[2], m[1])) for a in c["attacks"]]
    elif pieces(d) and pieces(d)[0][1]: c["attacks"] = [dict(a, damage=d) for a in c["attacks"]]
    if "elf" in plain(t.get("race")): c["traits"].append("fey ancestry")
    if t.get("kind"): c["kind"] = t["kind"]
    if t.get("note"): c["note"] = t["note"]
    return c


# ------------------------------------------------------------------------------------------------------------- the world
class World:
    def __init__(self, g, log):
        """log(kind, who, text, **more) writes a line everybody at the table sees."""
        self.g, self.log, self.news = g, log, []
    def tell(self, kind, who, text, fact=None, **more):
        self.news.append(fact or text); return self.log(kind, who, text, **more)
    def rule(self, key):
        """The first time a rule matters, one sentence says how it works. Never again after that."""
        if key in self.g["told"] or key not in SRD["rules"]: return ""
        t = self.g.get("turn")
        if t and t["who"] not in (None, "you"):                    # while the others are at it one card a round is enough, the rest can wait until it comes up again
            if t.get("card") == t["round"]: return ""
            t["card"] = t["round"]
        self.g["told"].append(key); self.log("rule", "dm", SRD["rules"][key]); self.news.append(f"(A card has just explained this rule to the visitor, don't explain it again: {SRD['rules'][key]})"); return SRD["rules"][key]

    # ---- who is who
    def hero(self, i): return next((b for b in self.g["party"] if b["id"] == i), None)
    def tok(self, i): return next((t for t in self.g["tokens"] if t["id"] == i), None)
    def body(self, i):
        b = self.hero(i) or self.tok(i)
        if not b: raise No(f"There is nobody called \"{i}\" here. Here are: " + ", ".join(t["id"] for t in self.g["tokens"]))
        return b
    def find(self, name, among=None):
        """An id for whatever somebody was called."""
        ts = [t for t in self.g["tokens"] if among is None or t["side"] in among]; n = plain(name)
        if n in ("you", "the visitor", "visitor", "me") and self.hero("you"): return "you"
        t = next((t for t in ts if t["id"] == name), None) or pick(name, ts, lambda t: t["id"].replace("-", " "), .9) or pick(name, ts, lambda t: t["name"], .8) or next((t for t in ts if (h := self.hero(t["id"])) and n and n in (plain(h.get("player")), plain(h["name"]).split()[0])), None)
        if t: return t["id"]
        h = next((b for b in self.g["party"] if n and n in (plain(b["id"]), plain(b.get("player")), plain(b["name"]), plain(b["name"]).split()[0])), None)
        if h and among is None: return h["id"]
        raise No(f"There is nobody called \"{name}\" here. Here are: " + ", ".join(f"{t['id']} ({t['name']})" for t in ts))
    def name(self, i):
        b = self.hero(i) or self.tok(i); return b["name"] if b else str(i)
    def side(self, i):
        t = self.tok(i); return "party" if self.hero(i) else t["side"] if t else "foe"
    def hostile(self, a, b): return (self.side(a) == "foe") != (self.side(b) == "foe")
    def up(self, i): return self.body(i)["hp"][0] > 0
    def has(self, b, *names): return any(f["is"] in names for f in b["fx"])
    def able(self, i): b = self.body(i); return b["hp"][0] > 0 and not any(f["is"] in OUT for f in b["fx"])
    def can(self, b, feature): return any(plain(f).startswith(plain(feature)) for f in b.get("features", [])) or plain(feature) in map(plain, b.get("traits", []))

    # ---- what lasts: blessings, poison, being on the floor
    def put(self, i, what, by=None, rounds=None, conc=False, save=None, **more):
        b = self.body(i)
        if what in b.get("never", []) or what == "asleep" and "charmed" in b.get("never", []): self.news.append(f"{b['name']} can't be {what}."); return False
        if rounds and self.turn_of(by): rounds += 1                 # the end of the turn it was made in doesn't count
        b["fx"] = [f for f in b["fx"] if f["is"] != what] + [dict({"is": what, "by": by, "rounds": rounds, "conc": conc, "save": save}, **more)]; self.show(b); return True
    def lift(self, i, *names):
        b = self.body(i); had = [f["is"] for f in b["fx"] if f["is"] in names]; b["fx"] = [f for f in b["fx"] if f["is"] not in names]; self.show(b); return had
    def show(self, b): b["conditions"] = [f["is"] for f in b["fx"] if f["is"] not in ("surprised", "dashing")]
    def let_go(self, i, why=""):
        """Concentration ends, and with it everything that hung on it."""
        gone = [(t, f["is"]) for t in {id(x): x for x in self.g["party"] + self.g["tokens"]}.values() if "fx" in t for f in t["fx"] if f.get("conc") and f.get("by") == i]
        for t, _ in gone: t["fx"] = [f for f in t["fx"] if not (f.get("conc") and f.get("by") == i)]; self.show(t)
        b = self.body(i); spell = b.pop("conc", None)
        if spell and why: self.tell("act", i, f"{b['name']} loses {spell}. {why}")

    # ---- the ground
    def rows(self): m = self.g.get("map"); return m["rows"] if m else None
    def at(self, x, y): r = self.rows(); return r[y][x] if r and 0 <= y < len(r) and 0 <= x < len(r[y]) else " "
    def cells(self, t, x=None, y=None): x, y, s = t["x"] if x is None else x, t["y"] if y is None else y, t.get("size", 1); return [(x + i, y + j) for i in range(s) for j in range(s)]
    def gap(self, a, b):
        """Feet between two on the grid, every square counts 5, diagonals too."""
        a, b = self.tok(a) if isinstance(a, str) else a, self.tok(b) if isinstance(b, str) else b; return 5 * min(max(abs(p[0] - q[0]), abs(p[1] - q[1])) for p in self.cells(a) for q in self.cells(b))
    def line(self, p, q):
        n = max(abs(q[0] - p[0]), abs(q[1] - p[1])); return [(round(p[0] + (q[0] - p[0]) * k / n), round(p[1] + (q[1] - p[1]) * k / n)) for k in range(1, n)] if n > 1 else []
    def sees(self, p, q):
        """Is the way for the eye free? The line is tried from both ends, so that it never works in one direction only."""
        return any(all(self.at(*c) not in HIGH for c in l) and sum(self.at(*c) in "T" for c in l) < 3 for l in (self.line(p, q), self.line(q, p)))
    def cover(self, a, t): a, t = self.tok(a), self.tok(t); l = self.line((a["x"], a["y"]), (t["x"], t["y"])); return 2 if any(self.at(*c) in LOW for c in l) or any(o["id"] not in (a["id"], t["id"]) and o["hp0"] and (o["x"], o["y"]) in l for o in self.standing()) else 0
    def standing(self): return [dict(t, hp0=True) for t in self.g["tokens"] if t["x"] >= 0 and self.up(t["id"])]
    def ways(self, i, far=10 ** 6, doors=False):
        """Everywhere somebody can get to, with what it costs in feet and where they come from. Foes stand in the way, friends slow you down."""
        t = self.tok(i); s = t.get("size", 1); mine = self.side(i) == "foe"; others = {}
        for o in self.g["tokens"]:
            if o["id"] != i and o["x"] >= 0:
                for c in self.cells(o): others[c] = "low" if not self.up(o["id"]) else "wall" if (o["side"] == "foe") != mine and self.g.get("turn") else "friend"
        start = (t["x"], t["y"]); best, back, heap = {start: 0}, {}, [(0, start)]; ground = {(x, y): k for y, r in enumerate(self.rows() or []) for x, k in enumerate(r)}; price = {}
        for q in ground:                                          # what it costs to step onto a square, worked out once
            under = self.cells(t, *q)
            if all((ground.get(u, " ") in WALK or doors and ground[u] == "+") and others.get(u) != "wall" for u in under): price[q] = 10 if any(ground[u] in SLOW or u in others for u in under) else 5
        high = {q for q, k in ground.items() if k in HIGH and not (doors and k == "+")}
        while heap:
            c, p = heapq.heappop(heap)
            if c > best[p]: continue
            for dx, dy in ((-1, -1), (-1, 0), (-1, 1), (0, -1), (0, 1), (1, -1), (1, 0), (1, 1)):
                q = (p[0] + dx, p[1] + dy); step = price.get(q)
                if not step or dx and dy and ((p[0] + dx, p[1]) in high or (p[0], p[1] + dy) in high): continue
                n = c + step
                if n <= far and n < best.get(q, 10 ** 9): best[q] = n; back[q] = p; heapq.heappush(heap, (n, q))
        full = {c for o in self.g["tokens"] if o["id"] != i and o["x"] >= 0 for c in self.cells(o)}      # you can pass a friend but not stop on top of them
        return {q: c for q, c in best.items() if q == start or not any(u in full for u in self.cells(t, *q))}, back
    def look_round(self):
        """What the party can see from where it stands. Gives what has just come into view."""
        m = self.g.get("map")
        if not m: return []
        seen = m.setdefault("seen", ["0" * m["w"] for _ in range(m["h"])]); new = [list(r) for r in seen]; eyes = [(t["x"], t["y"]) for t in self.g["tokens"] if t["side"] == "party" and t["x"] >= 0]; far = m.get("sight", 14)
        for y in range(m["h"]):
            for x in range(m["w"]):
                if new[y][x] == "0" and any(max(abs(x - ex), abs(y - ey)) <= far and self.sees((ex, ey), (x, y)) for ex, ey in eyes): new[y][x] = "1"
        before, m["seen"] = seen, ["".join(r) for r in new]; fresh = lambda x, y: 0 <= y < m["h"] and 0 <= x < m["w"] and new[y][x] == "1" and before[y][x] == "0"
        out = [("door", x, y) for y, r in enumerate(m["rows"]) for x, c in enumerate(r) if c == "+" and fresh(x, y)] + [(p["kind"], p["x"], p["y"]) for p in m.get("props", []) if fresh(int(p["x"]), int(p["y"]))]
        for t in self.g["tokens"]:
            if t["side"] != "party" and t.get("unseen") is None and t["x"] >= 0 and new[t["y"]][t["x"]] == "1" and not t.get("met"): t["met"] = True; out.append((t["name"], t["x"], t["y"]))
        return out
    def free(self, x, y, size=1, near=0):
        """The nearest square where somebody can stand."""
        full = {c for t in self.g["tokens"] if t["x"] >= 0 for c in self.cells(t)}; spots = [(max(abs(a - x), abs(b - y)), abs(a - x) + abs(b - y), a, b) for b in range(self.g["map"]["h"]) for a in range(self.g["map"]["w"]) if all(self.at(*c) in WALK and c not in full for c in self.cells({"x": a, "y": b, "size": size}))]
        spots = [s for s in spots if s[0] >= near] or spots
        if not spots: raise No("There is no room on the map.")
        return min(spots)[2:]

    # ---- a turn and what is left of it
    def turn_of(self, i): t = self.g.get("turn"); return bool(t and t.get("who") == i)
    def left(self, i, need, what="that"):
        """Is there an action left for it? Nothing is used up yet, so that a thing that can't be done costs nothing."""
        t = self.g.get("turn")
        if not t: return
        if need == "reaction":
            if i in t["reacted"]: raise No(f"{self.name(i)} has already used a reaction this round.")
        elif t.get("who") != i: raise No(f"It isn't {self.name(i)}'s turn. It is {self.name(t.get('who'))}'s.")
        elif not t["left"].get(need): raise No(f"{self.name(i)} has no {need if need == 'action' else 'bonus action'} left this turn.")
        if not self.able(i): raise No(f"{self.name(i)} can't act right now.")
    def spend(self, i, need):
        t = self.g.get("turn")
        if t: t["reacted"].append(i) if need == "reaction" else t["left"].update({need: False})

    # ---- checks and saves
    def help_dice(self, b, save=False, hit=False):
        out = []
        if self.has(b, "blessed") and (save or hit): out.append(("1d4", 1))
        if self.has(b, "baned") and (save or hit): out.append(("1d4", -1))
        if self.has(b, "guided by magic") and not save and not hit: out.append(("1d4", 1)); b["fx"] = [f for f in b["fx"] if f["is"] != "guided by magic"]; self.show(b)
        song = next((f for f in b["fx"] if f["is"] == "inspired"), None)
        if song: out.append((song.get("die", "1d6"), 1)); b["fx"].remove(song); self.show(b)
        return out
    def even(self, adv, dis): return "adv" if adv and not dis else "dis" if dis and not adv else ""
    def what(self, text):
        """"dex save", "Stealth", "Strength (Athletics)" -> (label, ability, skill or None, is it a save)"""
        s = str(text or ""); save = bool(re.search(r"\bsav(e|ing)", s, re.I)); bare_ = re.sub(r"\b(saving throw|saves?|saving|check|roll|a|an|make|throw|ability)\b", " ", s, flags=re.I)
        skill = None if save else next((k for k in SKILLS if plain(k) in plain(bare_)), None) or pick(bare_, SKILLS, close=.8)
        ab = next((a for a, l in ABILITIES.items() if re.search(rf"\b({a}|{l})\b", bare_, re.I)), None)
        if save: ab = ab or "dex"; return f"{ABILITIES[ab]} save", ab, None, True
        if skill: return skill, SKILLS[skill], skill, False
        if "initiative" in plain(bare_): return "Initiative", "dex", None, False
        if ab: return ABILITIES[ab], ab, None, False
        raise No(f"\"{text}\" is no skill or ability. Use one of " + ", ".join(SKILLS) + ", an ability, or an ability and \"save\".")
    def test(self, i, text, how="", dry=False):
        """What somebody would roll: (label, plus, how, why). dry only looks."""
        b = self.body(i); label, ab, skill, save = self.what(text); plus = b["saves"].get(ab, b["mods"][ab]) if save else b["skills"].get(skill, b["mods"][ab]) if skill else b["mods"][ab]; adv, dis, why = how == "adv", how == "dis", []
        def add(good, reason):
            nonlocal adv, dis; why.append(reason)
            if good: adv = True
            else: dis = True
        if not save and self.has(b, "poisoned", "frightened"): add(False, "poisoned" if self.has(b, "poisoned") else "frightened")
        if ab == "str" and self.has(b, "raging"): add(True, "raging")
        if save and ab == "dex" and self.has(b, "restrained"): add(False, "restrained")
        if save and ab == "dex" and self.has(b, "dodging"): add(True, "dodging")
        if save and ab == "dex" and self.can(b, "Danger Sense"): add(True, "Danger Sense")
        if skill == "Stealth" and b.get("items") and any((a := SRD["armour"].get(pick(bare(x), SRD["armour"], close=.86) or "")) and a.get("loud") and plain(a["name"]) in plain(x) for x in b["items"]): add(False, "that armour is loud")
        if not save and self.has(b, "helped"): add(True, "somebody helps"); dry or self.lift(i, "helped")
        return label, plus, self.even(adv, dis), why, save
    def check(self, i, text, dc=None, how="", secret=False, against=None, quiet=False, inspired=False):
        """Rolls a check or a save for somebody. Gives (made it?, total)."""
        b = self.body(i); label, plus, h, why, save = self.test(i, text, how)
        if inspired and b.get("inspiration"): b["inspiration"] = False; h = "adv" if h != "dis" else ""
        if save and self.has(b, *OUT) and self.what(text)[1] in ("str", "dex"): self.news.append(f"{b['name']} can't move and fails the {label}."); return False, 0
        r = d20(plus, h, self.help_dice(b, save=save), self.can(b, "Lucky")); vs = None
        if against: o = self.body(against[0]); ol, op, oh, _, _ = self.test(against[0], against[1]); other = d20(op, oh); dc, vs = other["total"] + (0 if self.side(against[0]) == "party" else 0), f"{o['name']}'s {ol} came to {other['total']}"
        good = None if dc is None else r["total"] >= dc; name = b["name"]; public = {k: r[k] for k in ("dice", "mod", "total")}; fact = f"{name}{' (the visitor)' if i == 'you' else ''} rolled {label}: {r['total']}" + (f" (the die showed {r['face']}{', with advantage' if h == 'adv' else ', with disadvantage' if h == 'dis' else ''})") + (f" against {vs}" if vs else f" against difficulty {dc}" if dc is not None else "") + (": success" if good else ": failure" if good is False else "") + (f", by {abs(r['total'] - dc)}" if dc is not None else "") + "."
        if secret: self.log("act", "dm", "The DM rolls something behind the screen."); self.news.append("(Secret, only you know) " + fact)
        elif quiet: self.news.append(fact)
        else: self.tell("roll", i, f"{name} rolls {label}: {r['total']}", fact, roll=dict(public, **{"for": label, "good": good, "how": h}), speak=False)
        if h and not secret: self.rule("advantage" if h == "adv" else "disadvantage")
        return good, r["total"]

    # ---- being hit
    def hurt(self, i, by, source=None, crit=False, why="", kind=None):
        """by: [(amount, kind), ...]. Gives how much really arrived."""
        b = self.body(i); total, notes = 0, []
        for n, k in by:
            if k and k in b.get("immune", []): notes.append(f"{k} does nothing to {b['name']}"); n = 0
            elif k and (k in b.get("resist", []) or k in ("slashing", "piercing", "bludgeoning") and self.has(b, "raging") or self.has(b, "petrified")): notes.append(f"{b['name']} shrugs off half of the {k}"); n //= 2
            if k and k in b.get("weak", []): notes.append(f"{b['name']} is vulnerable to {k}"); n *= 2
            total += n
        was = b["hp"][0]; soak = min(b.get("temp", 0), total); b["temp"] = b.get("temp", 0) - soak; b["hp"][0] = max(0, was - (total - soak)); self.lift(i, "asleep")
        if was and self.g.get("turn"): self.g["turn"].setdefault("struck", []).append(i)
        text = f"{b['name']} takes {total} damage" + (f" ({why})" if why else "") + "."; state = self.state(b); self.tell("act", i, text, f"{text} {'; '.join(notes) + '. ' if notes else ''}" + (f"{b['name']} is {state}" + (f", {b['hp'][0]} of {b['hp'][1]} hit points" if self.hero(i) else "") + "."), amount=total)
        if was > 0 and b["hp"][0] <= 0: self.down(i, source, total - was - soak >= b["hp"][1])
        elif was <= 0 and total and self.hero(i): self.fail(i, 2 if crit else 1, "was hit while down")
        elif total and b.get("conc"):
            if not self.check(i, "con save", max(10, total // 2))[0]: self.rule("concentration"); self.let_go(i, "The blow broke the concentration.")
        return total
    def state(self, b): h = b["hp"][0] / max(1, b["hp"][1]); return "down" if h <= 0 else "badly hurt" if h <= .34 else "hurt" if h < 1 else "fine"
    def down(self, i, source=None, over=False):
        b = self.body(i)
        if self.can(b, "Relentless Endurance") and not b.get("uses", {}).get("Relentless Endurance", [1])[0] == 0 and not over: b.setdefault("uses", {})["Relentless Endurance"] = [0, 1]; b["hp"][0] = 1; self.tell("act", i, f"{b['name']} should be down, and simply isn't. One hit point left."); return
        if b.get("traits") and "undead fortitude" in b["traits"] and not over and self.check(i, "con save", 5 + 5)[0]: b["hp"][0] = 1; self.tell("act", i, f"{b['name']} drops, and gets up again."); return
        self.let_go(i, "Nobody is there to hold it."); b["fx"] = []
        if self.hero(i): b["death"] = [0, 0]; self.put(i, "unconscious"); self.tell("act", i, f"{b['name']} goes down.", f"{b['name']}{' (the visitor)' if i == 'you' else ''} is at 0 hit points, unconscious and dying. Healing of any amount, or a Medicine check of 10, helps."); self.rule("down")
        else: self.show(b); b["conditions"] = ["down"]; self.tell("act", i, f"{b['name']} is out of the fight.", f"{b['name']} is at 0 hit points and out of the fight" + (f", through {self.name(source)}" if source else "") + ".")
    def fail(self, i, n, why):
        b = self.body(i); b["death"][1] += n; self.news.append(f"{b['name']} {why}: {min(3, b['death'][1])} of 3 death saves failed.")
        if b["death"][1] >= 3: self.gone(i)
    def gone(self, i):
        """Three failed death saves. At this table that costs something, not the character, unless the settings say otherwise."""
        b = self.body(i); b["death"] = [0, 0]
        if self.g.get("deadly") and i != "you": b["dead"] = True; self.put(i, "dead"); self.tell("act", i, f"{b['name']} is dead."); return
        self.put(i, "stable"); b["price"] = True; self.tell("act", i, f"{b['name']} almost doesn't come back.", f"{b['name']} failed the third death save. At this table nobody is thrown out of the game for that: {b['name']} is stable and will wake up with 1 hit point after the fight, but it costs something that lasts. Think of a fitting price in the story, and tell it.")
    def death_save(self, i):
        b = self.body(i); r = d20(0, "", self.help_dice(b, save=True), self.can(b, "Lucky")); good = r["total"] >= 10; f = r["face"]; b["death"][0 if good else 1] += 2 if f == 1 else 1
        self.tell("roll", i, f"{b['name']} fights for life: {r['total']}", f"{b['name']} rolled a death save: {r['total']}, {'success' if good else 'failure'}. {b['death'][0]} good, {b['death'][1]} bad so far; three of either decide it.", roll={"for": "Death save", "dice": r["dice"], "mod": 0, "total": r["total"], "good": good, "how": ""})
        if f == 20: b["death"] = [0, 0]; b["hp"][0] = 1; self.lift(i, "unconscious", "stable"); self.tell("act", i, f"{b['name']}'s eyes snap open. One hit point, back in the fight.")
        elif b["death"][0] >= 3: b["death"] = [0, 0]; self.put(i, "stable"); self.tell("act", i, f"{b['name']} is stable, but still out.")
        elif b["death"][1] >= 3: self.gone(i)
        return r
    def heal(self, i, n, source=None, why=""):
        b = self.body(i)
        if b.get("dead"): raise No(f"{b['name']} is dead. That takes more than healing.")
        was = b["hp"][0]; b["hp"][0] = min(b["hp"][1], was + max(0, n)); b["death"] = [0, 0]; got = b["hp"][0] - was
        if was <= 0 and b["hp"][0] > 0: self.lift(i, "unconscious", "stable")
        self.tell("gain", i, f"{b['name']} gets {got} hit points back" + (f" ({why})" if why else "") + ("." if was > 0 else ", and is awake again."), f"{b['name']} regained {got} hit points{f' from {why}' if why else ''} and has {b['hp'][0]} of {b['hp'][1]}" + (", awake again but lying on the ground" if was <= 0 else "") + ".")
        if was <= 0: self.put(i, "prone")
        return got

    # ---- attacking
    def weapon(self, a): return SRD["weapons"].get(pick(bare(a["name"]), SRD["weapons"], close=.86) or "", {})
    def ranged(self, a, gap):
        if a.get("near"): return False
        w = self.weapon(a); far = reach(a.get("range"))[1]; return far > 15 and (not w.get("thrown") and "thrown" not in str(a.get("range")).lower() or gap > max(5, w.get("reach", 5)))
    def best(self, i, t):
        """The attack that does most from where they stand, or None."""
        gap = self.gap(i, t); ok = [a for a in self.body(i)["attacks"] if gap <= reach(a.get("range"))[1]]; close = gap <= 5
        return max(ok, key=lambda a: (sum(n * (d + 1) / 2 + m for n, d, m, _ in pieces(a["damage"])) + a["hit"] / 4 - (4 if gap > reach(a.get("range"))[0] or close and self.ranged(a, gap) else 0)), default=None)
    def odds(self, i, t, a, gap):
        """Advantage and disadvantage, with the reasons."""
        me, it = self.body(i), self.body(t); far = self.ranged(a, gap); adv, dis = [], []; foes = [o["id"] for o in self.g["tokens"] if o["x"] >= 0 and self.hostile(i, o["id"]) and self.able(o["id"])]
        if self.has(it, "prone"): (dis if far or gap > 5 else adv).append("the target is on the ground")
        if (h := next((f["is"] for f in it["fx"] if f["is"] in HELD or f["is"] in ("reckless", "guided", "outlined")), None)): adv.append(f"the target is {h}")
        if self.has(it, "dodging") and self.able(t): dis.append("the target is dodging")
        if self.has(it, "invisible", "hidden"): dis.append("the target can't be seen")
        if self.has(me, "hidden", "invisible"): adv.append("nobody sees it coming")
        if self.has(me, "reckless") and not far: adv.append("reckless")
        if self.has(me, "helped"): adv.append("somebody helps")
        if self.has(me, "inspired by the DM"): adv.append("inspiration")
        for bad in ("blinded", "poisoned", "frightened", "restrained", "prone"):
            if self.has(me, bad): dis.append(bad)
        if any(f["is"] == "mocked" for f in me["fx"]): dis.append("still stung by the mockery")
        if far and any(self.gap(i, f) <= 5 for f in foes): dis.append("a foe is right next to you")
        if far and gap > reach(a.get("range"))[0]: dis.append("it is a long shot")
        if "pack tactics" in me.get("traits", []) and any(o["id"] != i and o["x"] >= 0 and self.side(o["id"]) == self.side(i) and self.able(o["id"]) and self.gap(o["id"], t) <= 5 for o in self.g["tokens"]): adv.append("the pack is with it")
        if "sunlight sensitivity" in me.get("traits", []) and self.g.get("map", {}) and self.g["map"].get("sun"): dis.append("the sun hurts its eyes")
        w = str(self.weapon(a).get("name", ""))
        if "heavy" in self.weapon(a) and plain(me.get("race")).split()[-1:] in (["halfling"], ["gnome"]): dis.append(f"the {w} is too big")
        return adv, dis
    def ac(self, i): b = self.body(i); return max(b["ac"], 13 + b["mods"]["dex"] if self.has(b, "mage armor") else 0, 16 if self.has(b, "barkskin") else 0) + sum(v for k, v in (("shielded", 5), ("shield of faith", 2), ("slowed", -2), ("hasted", 2)) if self.has(b, k))
    def aim(self, i, t, name=None):
        """Can it be done at all? Gives (attack, feet between them, cover)."""
        me = self.body(i)
        if i == t: raise No("Nobody attacks themselves at this table.")
        if self.body(t)["hp"][0] <= 0 and not self.hero(t): raise No(f"{self.name(t)} is already out of the fight.")
        gap = self.gap(i, t); a = pick(name, me["attacks"], lambda a: a["name"], .6) if name else self.best(i, t)
        if name and not a: raise No(f"{me['name']} has no \"{name}\". There is: " + ", ".join(x["name"] for x in me["attacks"]))
        if not a: raise No(f"{self.name(t)} is {feet(gap)} away, too far for " + listing(x["name"].lower() for x in me["attacks"]) + ".")
        if gap > (far := reach(a.get("range"))[1]): raise No(f"{self.name(t)} is {feet(gap)} away, and the {a['name'].lower()} reaches {feet(far)}. Move closer first.")
        p, q = self.tok(i), self.tok(t)
        if not any(self.sees(c, e) for c in self.cells(p) for e in self.cells(q)): raise No(f"There is a wall between {me['name']} and {self.name(t)}.")
        f = next((f for f in me["fx"] if f["is"] == "charmed" and f.get("by") == t), None)
        if f: raise No(f"{me['name']} is charmed by {self.name(t)} and can't attack them.")
        return a, gap, self.cover(i, t)
    def aim_spell(self, i, t, s):
        """Can this spell reach them? Asked before the dice are in anybody's hand."""
        me, it = self.tok(i), self.tok(t)
        if me and it and me["x"] >= 0 and it["x"] >= 0:
            if self.gap(i, t) > max(5, s.get("range", 5)): raise No(f"{self.name(t)} is {feet(self.gap(i, t))} away, and {s['name']} reaches {feet(max(5, s.get('range', 5)))}.")
            if not self.sees((me["x"], me["y"]), (it["x"], it["y"])): raise No(f"{self.name(i)} can't see {self.name(t)} from there.")
    def attack(self, i, t, name=None, how="", free=False, smite=0, gentle=False, spell=None, inspired=False):
        """One attack, all the way: is it possible, does it hit, what does it do. free: a reaction or part of something bigger."""
        if self.g.get("turn"): self.g["turn"]["blow"] = self.g["turn"]["round"]
        me, it = self.body(i), self.body(t); a, gap, cover = (spell, self.gap(i, t), self.cover(i, t)) if spell else self.aim(i, t, name); turn = self.g.get("turn")
        if not free:
            if not turn: raise No("There is no fight yet. Start one with \"fight\", then initiative decides who goes first.")
            if turn.get("swings") and turn["who"] == i: turn["swings"] -= 1
            else: self.left(i, "action"); self.spend(i, "action"); turn["swings"] = (2 if self.can(me, "Extra Attack") else 1) - 1
        adv, dis = self.odds(i, t, a, gap); adv += ["the DM grants it"] if how == "adv" else []; dis += ["the DM says so"] if how == "dis" else []; far = self.ranged(a, gap)
        if inspired and me.get("inspiration"): me["inspiration"] = False; adv.append("inspiration")
        h = self.even(adv, dis); r = d20(a["hit"], h, self.help_dice(me, hit=True), self.can(me, "Lucky")); ac = self.ac(t) + cover; f = r["face"]
        if f != 1 and f != 20 and ac <= r["total"] < ac + 5 and self.shield(t): ac += 5
        sleeping = self.has(it, "unconscious", "asleep", "paralyzed") and gap <= 5; hit = f != 1 and (f == 20 or f == 19 and self.can(me, "Improved Critical") and not spell or r["total"] >= ac); crit = hit and (f == 20 or f == 19 and self.can(me, "Improved Critical") and not spell or sleeping); self.lift(i, "hidden", "invisible", "helped", "mocked"); self.lift(t, "guided")
        reasons = f" ({'with advantage: ' + adv[0] if h == 'adv' else 'with disadvantage: ' + dis[0]})" if h else ""; word = "a critical hit" if crit else "hits" if hit else "a natural 1, misses" if f == 1 else "misses"; name = a["name"]
        self.tell("roll", i, f"{me['name']}, {name} at {it['name']}: {r['total']}", f"{me['name']}{' (the visitor)' if i == 'you' else ''} attacks {it['name']}{' (the visitor)' if t == 'you' else ''} with {name}: {r['total']} against armour class {ac}{reasons}: {word}.", roll={"for": name, "dice": r["dice"], "mod": r["mod"], "total": r["total"], "good": hit, "how": h, "at": t, "crit": crit, "miss": "blocked" if not hit and r["total"] >= 10 + it["mods"]["dex"] else "wide" if not hit else ""}); self.rule("attack")
        if h: self.rule("advantage" if h == "adv" else "disadvantage")
        if crit: self.rule("crit")
        if not hit: return False
        expr, extra = a["damage"], []; w = self.weapon(a); kind = (pieces(expr) or [(0, 0, 0, "")])[0][3]
        if turn and self.can(me, "Sneak Attack") and (w.get("finesse") or w.get("range")) and h != "dis" and i not in turn.setdefault("sneaked", []) and (h == "adv" or any(o["id"] not in (i, t) and o["x"] >= 0 and self.hostile(o["id"], t) and self.able(o["id"]) and self.gap(o["id"], t) <= 5 for o in self.g["tokens"])): turn["sneaked"].append(i); extra.append((f"{(me['level'] + 1) // 2}d6 {kind}", "sneak attack")); self.rule("sneak attack")
        if turn and "martial advantage" in me.get("traits", []) and i not in turn.setdefault("sneaked", []) and any(o["id"] not in (i, t) and o["x"] >= 0 and self.hostile(o["id"], t) and self.able(o["id"]) and self.gap(o["id"], t) <= 5 for o in self.g["tokens"]): turn["sneaked"].append(i); extra.append((f"2d6 {kind}", "a friend at its side"))
        if self.has(me, "raging") and not far and not spell: extra.append((f"2 {kind}", "rage"))
        if turn and self.can(me, "Colossus Slayer") and not spell and it["hp"][0] < it["hp"][1] and i not in turn.setdefault("slew", []): turn["slew"].append(i); extra.append((f"1d8 {kind}", "colossus slayer"))
        if self.has(me, "divine favor") and not spell: extra.append(("1d4 radiant", "divine favor"))
        for f_ in it["fx"]:
            if f_["is"] in ("marked", "hexed") and f_.get("by") == i and (f_["is"] == "hexed" or not spell): extra.append(("1d6 " + (kind if f_["is"] == "marked" else "necrotic"), f_["is"]))
        if smite and self.can(me, "Divine Smite") and not far:
            slot = next((q for q in sorted(me["slots"]) if int(q) >= int(smite) and me["slots"][q][0] > 0), None)
            if slot: me["slots"][slot][0] -= 1; extra.append((f"{int(slot) + 1 + ('undead' in self.kind(it))}d8 radiant", "divine smite"))
        d = throw(" plus ".join([expr] + [x for x, _ in extra]), crit)
        if crit and not far and self.can(me, "Savage Attacks") and (p := pieces(expr)): e = throw(f"1d{p[0][1]} {kind}"); d["dice"] += e["dice"]; d["total"] += e["total"]; d["by"] += e["by"]
        if d["dice"]: self.log("roll", i, f"Damage: {d['total']}" + (f" (with {listing(n for _, n in extra)})" if extra else ""), roll={"for": "Damage", "dice": d["dice"], "mod": d["mod"], "total": d["total"], "good": None, "how": "", "at": t}); self.news.append(f"Damage rolled: {d['total']}" + (f", with {listing(n for _, n in extra)}" if extra else "") + ".")
        was = it["hp"][0]; d["total"] and self.hurt(t, d["by"], i, crit)
        if gentle and not self.hero(t) and it["hp"][0] <= 0 and not far: it["spared"] = True; self.news.append(f"{it['name']} was only knocked out, and lives.")
        if "asleep" in it["conditions"] and it["hp"][0] < was: self.lift(t, "asleep")
        if a.get("then") and it["hp"][0] > 0: self.then(i, t, a["then"], a["name"])
        if a.get("drinks") and me["hp"][0] < me["hp"][1]: me["hp"][0] = min(me["hp"][1], me["hp"][0] + d["total"]); self.news.append(f"{me['name']} looks better for it.")
        return True
    def then(self, i, t, e, name):
        """What comes with a hit: a wolf pulls you down, a spider's bite is poisoned. e: {save, dc, puts, rounds, damage, half}"""
        good = self.check(t, e["save"] + " save", e["dc"])[0] if e.get("save") else False
        if e.get("damage") and (not good or e.get("half")): d = throw(e["damage"]); self.hurt(t, [(n // 2 if good else n, k) for n, k in d["by"]], i, why=name.lower())
        if not good and e.get("puts") and self.up(t): self.put(t, e["puts"], i, e.get("rounds"), save=[e["save"], e["dc"]] if e.get("again") and e.get("save") else None, dc=e.get("escape")) and self.tell("act", t, f"{self.name(t)} is {e['puts']}."); self.rule(e["puts"])
    def shield(self, t):
        """The wizard's reflex: a Shield spell when it turns the hit away. Only for the others and for foes, the visitor is asked by the DM."""
        b, turn = self.body(t), self.g.get("turn"); slot = next((q for q in sorted(b.get("slots") or {}) if b["slots"][q][0] > 0), None)
        if not turn or not slot or t in turn["reacted"] or not self.able(t) or "Shield" not in b.get("spells", []): return False
        b["slots"][slot][0] -= 1; turn["reacted"].append(t); self.put(t, "shielded", t); self.tell("act", t, f"{b['name']} throws up a Shield, just in time."); return True

    # ---- moving
    def walk(self, i, x, y, careful=False):
        """Moves somebody, square by square, along the cheapest way. In a fight it uses up speed and foes get their chance."""
        t, b, turn = self.tok(i), self.body(i), self.g.get("turn"); x, y = int(x), int(y)
        if not t or t["x"] < 0 or not self.rows(): raise No("There is no map here to move on.")
        if not self.able(i): raise No(f"{b['name']} can't move right now.")
        if self.has(b, "grappled", "restrained"): raise No(f"{b['name']} is {'held fast' if self.has(b, 'grappled') else 'restrained'} and has to get free first, that takes an action.")
        if (x, y) == (t["x"], t["y"]): raise No(f"{b['name']} is standing there already.")
        c = self.at(x, y); best, back = self.ways(i)
        if c == "+": raise No("That door is shut. Say how you want to open it.")
        if (x, y) not in best: raise No("Somebody is standing there." if any((x, y) in self.cells(o) and o["x"] >= 0 for o in self.g["tokens"]) else "There is a wall." if c in HIGH else "You can't stand there." if c not in WALK else "There is no way to get there from here.")
        cost = best[(x, y)]
        if turn and turn.get("who") != i: raise No(f"Wait for your turn. {self.name(turn.get('who'))} is up." if turn.get("who") else "Roll for initiative first.")
        if turn:
            stand = b["speed"] // 2 if self.has(b, "prone") else 0; has = turn["left"]["move"]
            if cost + stand > has: raise No(f"That is {feet(cost)}" + (f" and standing up first costs {feet(stand)}" if stand else "") + f", and there are {feet(has)} left this turn." + (" Rough ground counts double." if self.at(x, y) in SLOW else ""))
            if stand: self.lift(i, "prone"); turn["left"]["move"] -= stand
        way, p = [(x, y)], (x, y)
        while p in back and back[p] != (t["x"], t["y"]): p = back[p]; way.append(p)
        way.reverse(); foes = [o for o in self.g["tokens"] if o["x"] >= 0 and self.hostile(i, o["id"]) and self.joins(o)] if turn and not self.has(b, "disengaged") else []; went = []
        for q in way:
            step = 10 if any(self.at(*u) in SLOW for u in self.cells(t, *q)) else 5
            for o in foes:
                far = max([reach(a.get("range"))[1] for a in self.body(o["id"])["attacks"] if reach(a.get("range"))[1] <= 15] or [0])
                if far and self.able(i) and self.able(o["id"]) and o["id"] not in turn["reacted"] and self.gap(o, t) <= far < self.gap(o, dict(t, x=q[0], y=q[1])):
                    turn["reacted"].append(o["id"]); self.rule("opportunity"); self.tell("act", o["id"], f"{o['name'] if not self.hero(o['id']) else self.name(o['id'])} strikes as {b['name']} turns away."); near = [a for a in self.body(o["id"])["attacks"] if reach(a.get("range"))[1] <= 15]; self.attack(o["id"], i, near[0]["name"], free=True)
            if not self.able(i): break
            t["x"], t["y"] = q; went.append(list(q))
            if turn: turn["left"]["move"] = max(0, turn["left"]["move"] - step)
        t["way"] = went; new = self.look_round() if self.side(i) == "party" else []
        if turn: self.news.append(f"{b['name']} moved {feet(5 * len(went))}.")
        return {"cost": cost, "way": went, "new": new}
    def toward(self, i, t, want=5):
        """As close as somebody gets to somebody else this turn. Gives the feet between them afterwards."""
        far = self.g["turn"]["left"]["move"] if self.g.get("turn") else 10 ** 6; far -= self.body(i)["speed"] // 2 if self.has(self.body(i), "prone") else 0
        if self.gap(i, t) <= want or self.has(self.body(i), "grappled", "restrained"): return self.gap(i, t)
        me, it = self.tok(i), self.tok(t); best, _ = self.ways(i); there = {q: c for q, c in best.items() if self.gap(dict(me, x=q[0], y=q[1]), it) <= want and any(self.sees(p, e) for p in self.cells(me, *q) for e in self.cells(it))}
        if not there: return self.gap(i, t)
        goal = min(there, key=lambda q: (there[q], self.at(*q) in SLOW)); q = goal; _, back = self.ways(i)
        while q != (me["x"], me["y"]) and (best.get(q, 10 ** 9) > far): q = back[q]
        if q != (me["x"], me["y"]): self.walk(i, *q)
        return self.gap(i, t)
    def away(self, i, far=None):
        """As far from the foes as the legs go."""
        far = self.g["turn"]["left"]["move"] if self.g.get("turn") else 60; best, _ = self.ways(i, far); foes = [o for o in self.g["tokens"] if o["x"] >= 0 and self.hostile(i, o["id"]) and self.able(o["id"])]; me = self.tok(i)
        q = max(best, key=lambda q: (sum(min(60, self.gap(dict(me, x=q[0], y=q[1]), f)) for f in foes) + 6 * sum(not self.sees(q, (f["x"], f["y"])) for f in foes), -best[q]))
        if q != (me["x"], me["y"]): self.walk(i, *q)
    def door(self, x, y, open_=True):
        m = self.g.get("map")
        if not m: raise No("There is no map here.")
        c = [(max(abs(a - x), abs(b - y)), a, b) for b, r in enumerate(m["rows"]) for a, q in enumerate(r) if q == ("+" if open_ else "/")]
        if not c or min(c)[0] > 2: raise No("There is no " + ("shut" if open_ else "open") + " door there" + (". Shut doors are at " + ", ".join(f"[{a}, {b}]" for _, a, b in c[:6]) if c else "") + ".")
        _, a, b = min(c); m["rows"][b] = m["rows"][b][:a] + ("/" if open_ else "+") + m["rows"][b][a + 1:]; self.news.append(f"The door at [{a}, {b}] is {'open' if open_ else 'shut'} now."); return self.look_round()

    def spot(self, i, t, far):
        """The nearest square to stand on this turn from which somebody can be seen and reached, or None. Where they stand now counts. Never one that costs a free swing on the way."""
        me, it, turn = self.tok(i), self.tok(t), self.g.get("turn"); legs = (turn["left"]["move"] - (self.body(i)["speed"] // 2 if self.has(self.body(i), "prone") else 0) if turn["who"] == i else 0) if turn else 10 ** 6
        if me["x"] < 0 or it["x"] < 0: return (me["x"], me["y"])
        ok = lambda q: self.gap(dict(me, x=q[0], y=q[1]), it) <= far and any(self.sees(p, e) for p in self.cells(me, *q) for e in self.cells(it))
        if ok((me["x"], me["y"])): return (me["x"], me["y"])
        if self.has(self.body(i), "grappled", "restrained") or not self.able(i): return None
        near = [] if self.has(self.body(i), "disengaged") else [o for o in self.g["tokens"] if o["x"] >= 0 and self.hostile(i, o["id"]) and self.joins(o) and self.able(o["id"]) and self.gap(i, o["id"]) <= 5]
        best, _ = self.ways(i); there = [(c, q) for q, c in best.items() if c <= legs and ok(q) and all(self.gap(dict(me, x=q[0], y=q[1]), o) <= 5 for o in near)]; return min(there)[1] if there else None
    def nearer(self, i, t, far):
        """Walks to that square, so that "I hit him" also works for somebody who doesn't count squares."""
        q = self.spot(i, t, far); me = self.tok(i)
        if q and q != (me["x"], me["y"]): self.walk(i, *q)
        return bool(q)
    def through(self, i, t):
        """Somebody with hands opens the door that is in the way to somebody else, if it can be reached this turn."""
        me, it = self.tok(i), self.tok(t); best, back = self.ways(i, doors=True); goal = min((q for q in best if self.gap(dict(me, x=q[0], y=q[1]), it) <= 5), key=lambda q: best[q], default=None); way = []
        while goal and goal != (me["x"], me["y"]): way.append(goal); goal = back[goal]
        way.reverse(); k = next((n for n, q in enumerate(way) if self.at(*q) == "+"), None)
        if k is None or k and best[way[k - 1]] > self.g["turn"]["left"]["move"]: return False
        if k: self.walk(i, *way[k - 1])
        if not self.able(i): return False
        self.door(*way[k]); self.tell("act", i, f"{self.body(i)['name']} opens the door."); return True

    # ---- the other things you can do with a turn
    def act(self, i, what, on=None, **more):
        """dash, dodge, disengage, hide, help, stand, escape, stabilise, or one of your features."""
        b, w, turn = self.body(i), plain(what), self.g.get("turn"); need = "bonus" if turn and w in ("dash", "disengage", "hide") and not turn["left"].get("action") and self.can(b, "Cunning Action") or turn and w in ("disengage", "hide") and "nimble escape" in b.get("traits", []) else "action"
        if w == "dash": self.left(i, need); self.spend(i, need); turn and turn["left"].update(move=turn["left"]["move"] + b["speed"]); self.tell("act", i, f"{b['name']} runs.")
        elif w == "dodge": self.left(i, need); self.spend(i, need); self.put(i, "dodging", i); self.tell("act", i, f"{b['name']} keeps moving and watches every blow."); self.rule("dodge")
        elif w == "disengage": self.left(i, need); self.spend(i, need); self.put(i, "disengaged", i); self.tell("act", i, f"{b['name']} backs off with the guard up."); self.rule("disengage")
        elif w == "hide":
            self.left(i, need); foes = [o for o in self.g["tokens"] if o["x"] >= 0 and self.hostile(i, o["id"]) and self.able(o["id"])]; me = self.tok(i)
            if me["x"] >= 0 and any(self.sees((me["x"], me["y"]), (f["x"], f["y"])) and not self.cover(f["id"], i) for f in foes): raise No(f"{self.name(next(f['id'] for f in foes if self.sees((me['x'], me['y']), (f['x'], f['y'])) and not self.cover(f['id'], i)))} is looking right at {b['name']}. Get something in between first: a tree, a rock, a corner.")
            self.spend(i, need); dc = max([self.body(f["id"]).get("passive", 10) for f in foes] or [10])
            if self.check(i, "Stealth", dc)[0]: self.put(i, "hidden", i); self.rule("hidden")
        elif w == "help": t = self.find(on); self.left(i, need); self.spend(i, need); self.put(t, "helped", i); self.tell("act", i, f"{b['name']} helps {self.name(t)}.", f"{b['name']} helps {self.name(t)}, whose next roll has advantage."); self.rule("help")
        elif w.startswith("open"):                                # a hand on a door costs nothing in 5e
            me = self.tok(i); near = [(max(abs(x - me["x"]), abs(y - me["y"])), x, y) for y, r in enumerate(self.rows() or []) for x, c in enumerate(r) if c == "+"]
            if isinstance(on, (list, tuple)) and len(on) == 2: near = [q for q in near if max(abs(q[1] - on[0]), abs(q[2] - on[1])) <= 1]
            if not near: raise No("There is no shut door there.")
            if min(near)[0] > 1: raise No(f"The door at [{min(near)[1]}, {min(near)[2]}] is {feet(5 * min(near)[0])} away. Get next to it first.")
            if list(min(near)[1:]) in (self.g["map"].get("locked") or []): raise No("That door is locked.")
            self.door(*min(near)[1:]); self.tell("act", i, f"{b['name']} opens the door.")
        elif w in ("stand", "stand up", "get up"):
            if self.has(b, "prone"):
                if turn: self.left(i, "move", "standing up"); turn["left"]["move"] = max(0, turn["left"]["move"] - b["speed"] // 2)
                self.lift(i, "prone"); self.tell("act", i, f"{b['name']} gets up.")
        elif w in ("escape", "break free"):
            f = next((f for f in b["fx"] if f["is"] in ("grappled", "restrained")), None)
            if not f: raise No(f"Nothing is holding {b['name']}.")
            self.left(i, "action"); self.spend(i, "action"); good = self.check(i, "Athletics" if b["skills"].get("Athletics", b["mods"]["str"]) >= b["skills"].get("Acrobatics", b["mods"]["dex"]) else "Acrobatics", f.get("dc") or (f.get("save") or [0, 12])[1])[0]
            if good: self.lift(i, f["is"]); self.tell("act", i, f"{b['name']} breaks free.")
        elif w in ("stabilise", "stabilize", "first aid"):
            t = self.find(on); it = self.body(t)
            if it["hp"][0] > 0 or not self.hero(t): raise No(f"{it['name']} doesn't need that.")
            self.near(i, t); self.left(i, "action"); self.spend(i, "action")
            if self.check(i, "Medicine", 10)[0]: self.put(t, "stable"); it["death"] = [0, 0]; self.tell("act", t, f"{it['name']} is stable.")
        else: return self.feature(i, what, on, **more)
    def near(self, i, t, far=5):
        a, b = self.tok(i), self.tok(t)
        if a and b and a["x"] >= 0 and b["x"] >= 0 and self.gap(i, t) > far: raise No(f"{self.name(t)} is {feet(self.gap(i, t))} away. {self.name(i)} has to get next to them first.")
    def feature(self, i, what, on=None, n=None, **more):
        """Features of the classes, levels 1 to 5."""
        b, turn = self.body(i), self.g.get("turn"); f = pick(what, b.get("features", []), close=.7); key = plain(f or what); info = SRD["features"].get(key)
        if not f: return self.item(i, what, on)
        if not info or not info.get("does"): raise No(f"{f} isn't something you switch on: {(info or {}).get('about') or 'it works by itself'}")
        need = info.get("time", "action"); need != "free" and self.left(i, need); u = b["uses"].get(info.get("pool") or f) or b["uses"].get(f); cost = info.get("cost", 1)
        if u is not None and u[0] < (cost if info["does"] != "lay" else 1): raise No(f"{b['name']} has used {f} up. It comes back after a {info.get('back', 'long')} rest.")
        t = self.find(on) if on else i; does = info["does"]; e = {}
        if does == "heal": e["n"] = throw(info["dice"].replace("level", str(b["level"])))["total"]
        elif does == "lay":
            self.near(i, t); it = self.body(t); amount = min(u[0], int(n) if n else max(1, it["hp"][1] - it["hp"][0]), it["hp"][1] - it["hp"][0])
            if amount < 1: raise No(f"{it['name']} isn't hurt.")
            cost, e["n"] = amount, amount
        elif does == "rage" and self.has(b, "raging"): raise No(f"{b['name']} is raging already.")
        elif does == "surge" and turn and turn["left"]["action"]: raise No(f"{b['name']} still has an action. Use that one first.")
        elif does == "flurry":
            if turn["left"]["action"]: raise No("Flurry of Blows comes right after the Attack action.")
            t = self.find(on, ("foe",)); self.near(i, t)
        elif does == "turn undead" and not any(self.undead(o) for o in self.g["tokens"]): raise No("There is nothing undead here.")
        elif does == "inspire" and t == i: raise No("That is for somebody else, not for yourself.")
        elif does == "breath": return self.breath(i, on, f, info, u, need)
        if u is not None: u[0] -= cost
        if need != "free": self.spend(i, need)
        if does in ("heal", "lay"): self.tell("act", i, f"{b['name']} uses {f}."); self.heal(t, e["n"], i, f)
        elif does == "surge": turn and turn["left"].update(action=True); turn and turn.pop("swings", None); self.tell("act", i, f"{b['name']} finds the strength for one more action.")
        elif does == "rage": self.put(i, "raging", i, 10); self.tell("act", i, f"{b['name']} flies into a rage."); self.rule("rage")
        elif does == "reckless": self.put(i, "reckless", i); self.tell("act", i, f"{b['name']} stops thinking about defence.")
        elif does == "inspire": self.put(t, "inspired", i, die="1d8" if b["level"] >= 5 else "1d6"); self.tell("act", i, f"{b['name']} inspires {self.name(t)}.", f"{b['name']} inspires {self.name(t)}: an extra die on the next attack, check or save."); self.rule("bardic")
        elif does == "flurry": self.tell("act", i, f"{b['name']} strikes twice more."); [self.attack(i, t, "unarmed" if pick("unarmed", [a["name"] for a in b["attacks"]], close=.9) else None, free=True) for _ in range(2) if self.up(t)]
        elif does == "patient": self.put(i, "dodging", i); self.tell("act", i, f"{b['name']} moves like water and dodges.")
        elif does == "step": self.put(i, "disengaged", i); turn and turn["left"].update(move=turn["left"]["move"] + b["speed"]); self.tell("act", i, f"{b['name']} is suddenly much faster.")
        elif does == "turn undead":
            self.tell("act", i, f"{b['name']} holds up the holy symbol.")
            for o in [o for o in self.g["tokens"] if self.undead(o) and self.up(o["id"]) and self.gap(i, o["id"]) <= 30]:
                if not self.check(o["id"], "wis save", b["casting"]["dc"])[0]: self.put(o["id"], "turned", i, 10); self.tell("act", o["id"], f"{o['name']} can't bear it and flees.")
        elif does == "preserve":
            pool = 5 * b["level"]; self.tell("act", i, f"{b['name']} calls on the divine to mend what is broken.")
            for q in sorted([p for p in self.g["party"] if p["hp"][0] < p["hp"][1] // 2], key=lambda p: p["hp"][0]):
                if pool: got = min(pool, q["hp"][1] // 2 - q["hp"][0]); pool -= got; self.heal(q["id"], got, i, f)
        elif does == "recover":
            total = (b["level"] + 1) // 2; back = []
            for q in sorted(b["slots"], reverse=True):
                while int(q) <= total and b["slots"][q][0] < b["slots"][q][1]: b["slots"][q][0] += 1; total -= int(q); back.append(q)
            self.tell("gain", i, f"{b['name']} gets {len(back)} spell slot{'s' if len(back) != 1 else ''} back.")
        elif does == "weapon": self.put(i, "sacred weapon", i, 10); self.tell("act", i, f"{b['name']}'s weapon begins to shine.")
        else: self.tell("act", i, f"{b['name']} uses {f}.", f"{b['name']} uses {f}: {info.get('about')} You decide what comes of it.")
    def kind(self, b): return str(b.get("kind") or SRD["creatures"].get(b.get("is"), {}).get("kind") or "humanoid")
    def undead(self, o): return o["side"] == "foe" and "undead" in self.kind(o) and o["x"] >= 0 and o["hp"][0] > 0
    def breath(self, i, on, f, info, u, need):
        b = self.body(i); kind = next(iter(b.get("resist") or []), "fire"); dc = 8 + b["mods"]["con"] + prof(b); hit = self.area(i, {"area": ["cone", 15], "range": 0}, on)
        if u: u[0] -= 1
        self.spend(i, need); self.tell("act", i, f"{b['name']} breathes {kind}."); d = throw(f"2d6 {kind}")
        for t in hit: good = self.check(t, "dex save", dc)[0]; self.hurt(t, [(n // 2 if good else n, k) for n, k in d["by"]], i, why=f"{kind} breath")

    # ---- magic
    def area(self, i, s, at):
        """Who is caught in it. at: somebody's id, or a square."""
        me = self.tok(i); shape, size = s["area"]; size //= 5; p = (int(at[0]), int(at[1])) if isinstance(at, (list, tuple)) and len(at) == 2 else (lambda t: (t["x"], t["y"]))(self.tok(self.find(at))) if at else (me["x"], me["y"])
        if s.get("range") and self.gap(me, {"x": p[0], "y": p[1], "size": 1}) > s["range"]: raise No(f"That spot is {feet(self.gap(me, {'x': p[0], 'y': p[1], 'size': 1}))} away, and the spell reaches {feet(s['range'])}.")
        if s.get("range") and me["x"] >= 0 and p != (me["x"], me["y"]) and not self.sees((me["x"], me["y"]), p): raise No(f"{self.name(i)} can't see that spot from there, something is in the way.")
        out = []
        for t in self.g["tokens"]:
            if t["x"] < 0 or not self.up(t["id"]) and not self.hero(t["id"]): continue
            for x, y in self.cells(t):
                if s.get("sphere"): hit = max(abs(x - p[0]), abs(y - p[1])) <= size // 2 and self.sees(p, (x, y))
                elif shape == "sphere": hit = (x - p[0]) ** 2 + (y - p[1]) ** 2 <= (size + .3) ** 2 and self.sees(p, (x, y))
                elif shape == "round": hit = t["id"] != i and self.gap(me, t) <= size * 5
                else:
                    dx, dy, vx, vy = x - me["x"], y - me["y"], p[0] - me["x"], p[1] - me["y"]; n = max(1e-6, (vx * vx + vy * vy) ** .5); along = (dx * vx + dy * vy) / n; off = abs(dx * vy - dy * vx) / n
                    hit = t["id"] != i and .3 < along <= size + .5 and off <= ((along / 2 + .5) if shape == "cone" else .6 if shape == "line" else size / 2) and self.sees((me["x"], me["y"]), (x, y))
                if hit: out.append(t["id"]); break
        return out
    def cast(self, i, spell, on=None, at=None, slot=None, anyway=False, scroll=False, inspired=False):
        """on: whom it is for, one or several. at: the square or the one in the middle, for spells that fill a space."""
        b, turn = self.body(i), self.g.get("turn"); meant = pick(spell, SRD["spells"], close=.93); name = pick(spell, b.get("spells") or [], close=.7) or scroll and spell
        if meant and name and not scroll and plain(SRD["spells"][meant]["name"]) not in [plain(x) for x in b.get("spells") or []]: name = None      # Fireball is not a badly spelt Fire Bolt
        if not name: raise No(f"{b['name']} doesn't know \"{spell}\"" + (". Known: " + ", ".join(b["spells"]) if b.get("spells") else " and casts no spells") + ".")
        k = pick(name, SRD["spells"], close=.86); s = SRD["spells"].get(k) or {"name": name, "level": 1, "time": "action", "about": "The DM decides what it does."}; need = s.get("time", "action"); need = need if need in ("action", "bonus", "reaction") else "action"
        if turn and s.get("time") == "long": raise No(f"{s['name']} takes minutes to cast. Not in a fight.")
        if turn: self.left(i, need)
        if turn and need == "action" and turn.get("bonus spell") and s["level"] and turn["who"] == i: raise No("After a bonus action spell, only a cantrip fits into the same turn.")
        level, use = s["level"], None
        if level and not scroll:
            have = sorted(b.get("slots") or {}, key=int); use = next((q for q in have if int(q) >= max(level, int(slot or 0)) and b["slots"][q][0] > 0), None) or next((q for q in have if int(q) >= level and b["slots"][q][0] > 0), None)
            if s.get("keeps") and self.has(b, s["name"].lower()): use = None      # it is still there from an earlier turn, and strikes again for nothing
            elif not use: raise No(f"{b['name']} has no spell slot left for {s['name']}. They come back after a long rest.")
            else: self.rule("slots")
        up = int(use) - level if use else 0; c = b.get("casting") or {"stat": "int", "hit": 5, "dc": 13}; plus = b["mods"][c["stat"]]; grown = 1 + (b["level"] >= 5) if not level and self.hero(i) else 1; targets = [self.find(t) for t in ([on] if isinstance(on, (str, int)) else on or [])]
        dice = lambda e: re.sub(r"^(\d+)d", lambda m: f"{int(m[1]) * grown + up * int((re.match(r'(\d+)d', s.get('up') or '') or [0, 0])[1])}d", e, count=1).replace("+mod", sign(plus))
        if s.get("area"):
            targets = self.area(i, s, at if at is not None else targets[0] if targets else None); mine = [t for t in targets if not self.hostile(i, t) and t != i]
            if s.get("only") == "foes" or mine and self.can(b, "Sculpt Spells") and s.get("damage"): targets = [t for t in targets if self.hostile(i, t)]
            elif mine and not anyway and self.side(i) == "party": raise No(f"{s['name']} would also catch {listing(self.name(t) for t in mine)}. Aim it somewhere else, or say that you accept it (\"anyway\": true).")
            if not targets and (s.get("damage") or s.get("pool") or s.get("puts") and not s.get("good")): raise No(f"Nobody would be caught in {s['name']} there.")
        else:
            most = s.get("targets", 1) + (up if s.get("more") else 0)
            if s.get("self"): targets = [i]
            elif not targets and (s.get("heal") or s.get("good")): targets = [i]
            elif not targets and (s.get("hit") or s.get("damage") or s.get("save") or s.get("bad")): raise No(f"Who is {s['name']} for?")
            targets = targets[:max(most, s.get("shots", 1) + (up if s.get("up") == "shot" else 0))]
            for t in targets:
                if t != i: self.aim_spell(i, t, s)
        if use: b["slots"][use][0] -= 1
        if turn: self.spend(i, need); need == "bonus" and level and turn.update({"bonus spell": True})
        if s.get("conc") and b.get("conc") != s["name"]: self.let_go(i, "Only one such spell at a time."); b["conc"] = s["name"]
        if s.get("keeps"): self.put(i, s["name"].lower(), i, 10, bool(s.get("conc")))
        who = listing(self.name(t) for t in targets if t != i); self.tell("act", i, f"{b['name']} casts {s['name']}" + (f" on {who}" if who and not s.get("area") else "") + ".", spell=s["name"], at=targets); self.lift(i, "hidden") if s.get("hit") or s.get("damage") else None
        if s.get("conc"): self.rule("concentration")
        if s.get("hit"):
            shots = s.get("shots", 1) + (up if s.get("up") == "shot" else 0) if s.get("shots") else grown if s.get("beams") else 1; dmg = dice(s["damage"]) if not s.get("beams") else s["damage"]
            for n in range(shots):
                t = targets[n % len(targets)]
                if not self.up(t) and not self.hero(t): t = next((o for o in targets if self.up(o)), None)
                if t and self.attack(i, t, free=True, spell={"name": s["name"], "hit": c["hit"], "damage": dmg, "range": "5" if s["hit"] == "melee" else str(s.get("range", 60)), "near": s["hit"] == "near", "drinks": s.get("drinks")}, inspired=inspired) and s.get("puts") and self.up(t): self.put(t, s["puts"], i, s.get("rounds", 1), bool(s.get("conc")))
        elif s.get("sure"):                                         # magic missile never misses
            n = s["shots"] + up; hits = [targets[k % len(targets)] for k in range(n)]
            for t in dict.fromkeys(hits):
                d = throw(" plus ".join([s["damage"]] * hits.count(t))); self.log("roll", i, f"Damage: {d['total']}", roll={"for": "Damage", "dice": d["dice"], "mod": d["mod"], "total": d["total"], "good": None, "how": "", "at": t}); self.hurt(t, d["by"], i, why=s["name"])
        elif s.get("pool"):                                         # sleep: the weakest first
            d = throw(dice(s["pool"])); pool = d["total"]; self.log("roll", i, f"{s['name']}: {pool} hit points", roll={"for": s["name"], "dice": d["dice"], "mod": 0, "total": pool, "good": None, "how": ""})
            for t in sorted(targets, key=lambda t: self.body(t)["hp"][0]):
                q = self.body(t)
                if q["hp"][0] <= 0 or "undead" in self.kind(q) or self.can(q, "Fey Ancestry"): continue
                if q["hp"][0] > pool: break
                pool -= q["hp"][0]
                if self.put(t, s.get("puts") or "asleep", i, s.get("rounds", 10)): self.tell("act", t, f"{q['name']} falls asleep." if not s.get("puts") else f"{q['name']} is {s['puts']}.")
        elif s.get("save"):
            d = throw(dice(s["damage"])) if s.get("damage") else None
            if d: self.log("roll", i, f"Damage: {d['total']}", roll={"for": "Damage", "dice": d["dice"], "mod": d["mod"], "total": d["total"], "good": None, "how": ""})
            self.rule("save")
            for t in targets:
                good = self.check(t, s["save"] + " save", c["dc"], "adv" if "magic resistance" in self.body(t).get("traits", []) else "")[0]
                if d and (not good or s.get("half")): self.hurt(t, [(n // 2 if good else n, k) for n, k in d["by"]], i, why=s["name"])
                if not good and s.get("puts") and self.up(t): self.put(t, s["puts"], i, s.get("rounds"), bool(s.get("conc")), [s["save"], c["dc"]] if s.get("again") else None) and self.tell("act", t, f"{self.name(t)} is {s['puts']}.")
                if not good and s.get("push") and self.up(t): self.shove(i, t, s["push"] // 5)
        elif s.get("heal"):
            for t in targets: d = throw(dice(s["heal"])); d["total"] += (2 + int(use or level)) if level and self.can(b, "Disciple of Life") and "d" in s["heal"] else 0; self.log("roll", i, f"{s['name']}: {d['total']}", roll={"for": s["name"], "dice": d["dice"], "mod": d["mod"], "total": d["total"], "good": None, "how": ""}); self.heal(t, d["total"], i, s["name"])
        elif s.get("cures"): [self.tell("gain", t, f"{self.name(t)} is no longer {listing(had)}.") if (had := self.lift(t, *s["cures"])) else self.news.append(f"There was nothing to cure on {self.name(t)}.") for t in targets]
        elif s.get("puts"): [self.put(t, s["puts"], i, s.get("rounds"), bool(s.get("conc"))) for t in targets]; self.news.append(f"{listing(self.name(t) for t in targets) or 'Nobody'}: {s['puts']}. {s.get('about', '')}")
        elif s.get("temp"): b["temp"] = max(b.get("temp", 0), throw(dice(s["temp"]))["total"])
        else: self.news.append(f"What {s['name']} does: {s.get('about')} You decide what comes of it here.")
        if s.get("step") and self.tok(i)["x"] >= 0 and at is not None:
            p = self.free(*[int(v) for v in at]) if isinstance(at, (list, tuple)) else None
            if p and self.gap(self.tok(i), {"x": p[0], "y": p[1], "size": 1}) <= s["step"]: self.tok(i).update(x=p[0], y=p[1]); self.look_round()
        return targets
    def shove(self, i, t, n):
        a, b = self.tok(i), self.tok(t); dx, dy = (b["x"] > a["x"]) - (b["x"] < a["x"]), (b["y"] > a["y"]) - (b["y"] < a["y"]); full = {c for o in self.g["tokens"] if o["id"] != t and o["x"] >= 0 for c in self.cells(o)}
        for _ in range(n):
            q = (b["x"] + dx, b["y"] + dy)
            if any(self.at(*c) not in WALK or c in full for c in self.cells(b, *q)): break
            b["x"], b["y"] = q
        self.news.append(f"{self.name(t)} is pushed back.")

    # ---- things
    def item(self, i, what, on=None):
        b = self.body(i); it = pick(what, b.get("items") or [], bare, .75)
        if not it: raise No(f"{b['name']} has no \"{what}\". In the bag: " + (", ".join(b.get("items") or []) or "nothing") + ". Features: " + (", ".join(b.get("features") or []) or "none") + ".")
        k = pick(bare(it), SRD["items"], close=.86); info = SRD["items"].get(k) or {}; t = self.find(on) if on else i
        if info.get("heal"): self.near(i, t); self.left(i, "action"); self.spend(i, "action"); self.lose(i, it); self.tell("act", i, f"{b['name']} " + (f"drinks a {bare(it).lower()}." if t == i else f"gives {self.name(t)} a {bare(it).lower()}.")); d = throw(info["heal"]); self.log("roll", i, f"{info['name']}: {d['total']}", roll={"for": info["name"], "dice": d["dice"], "mod": d["mod"], "total": d["total"], "good": None, "how": ""}); self.heal(t, d["total"], i, info["name"])
        elif info.get("throw"):
            t = self.find(on, ("foe",)); self.left(i, "action"); self.aim(i, t, None) if self.gap(i, t) <= 5 else None
            if self.gap(i, t) > 20: raise No(f"{self.name(t)} is too far away to throw that.")
            self.spend(i, "action"); self.lose(i, it); self.attack(i, t, free=True, spell={"name": info["name"], "hit": b["mods"]["dex"], "damage": info["throw"], "range": "20/20"})
        else: self.tell("act", i, f"{b['name']} takes out {bare(it).lower()}.", f"{b['name']} uses {it}." + (f" {info['about']}" if info.get("about") else "") + " You decide what comes of it.")
    def lose(self, i, it, n=1):
        b = self.body(i); k = b["items"].index(it); m = re.search(r"(?:x|\u00d7)\s*(\d+)$|^(\d+)\s*x?\s+|\((\d+)\)", it); have = int(next((x for x in (m.groups() if m else ()) if x), 1))
        if have > n: b["items"][k] = bare(it) + (f" x{have - n}" if have - n > 1 else "")
        else: b["items"].pop(k)
    def give(self, i, item=None, n=1, coins=None):
        b = self.hero(i)
        if not b: raise No("Things can only be given to somebody of the party.")
        if item:
            item = str(item)[:60]; old = pick(bare(item), b["items"], bare, .95); m = re.search(r"(?:x|\u00d7)\s*(\d+)$", old or ""); n = max(1, min(200, int(n or 1)))
            if old: b["items"][b["items"].index(old)] = f"{bare(old)} x{(int(m[1]) if m else 1) + n}"
            else: b["items"].append(item + (f" x{n}" if n > 1 else ""))
            self.tell("gain", i, f"{b['name']} gets {item}{f' x{n}' if n > 1 else ''}.")
        got = {c: int(v) for c, v in (coins or {}).items() if c in ("cp", "sp", "ep", "gp", "pp") and str(v).lstrip("-").isdigit() and int(v)}
        for c, v in got.items():
            if b["coins"].get(c, 0) + v < 0: raise No(f"{b['name']} only has {b['coins'].get(c, 0)} {c}.")
            b["coins"][c] = b["coins"].get(c, 0) + v
        if got: self.tell("gain", i, f"{b['name']} {'gets' if all(v > 0 for v in got.values()) else 'pays'} " + listing(f"{abs(v)} {c}" for c, v in got.items()) + ".")
    def take(self, i, item, n=1):
        b = self.hero(i) or self.body(i); it = pick(item, b.get("items") or [], bare, .75)
        if not it: raise No(f"{b['name']} has no \"{item}\".")
        self.lose(i, it, int(n or 1)); self.tell("act", i, f"{b['name']} no longer has {bare(it).lower()}.")

    # ---- a fight
    def place(self, i, x, y, near=0): t = self.tok(i); t["x"], t["y"] = self.free(int(x), int(y), t.get("size", 1), near)
    def add(self, kind, at=None, name=None, side="foe", tid=None):
        k = pick(kind, SRD["creatures"], close=.8) or kind; base = plain(name or k).replace(" ", "-") or "foe"; used = {t["id"] for t in self.g["tokens"]}; n = 1
        while f"{base}-{n}" in used: n += 1
        c = creature(kind, tid or (base if name and base not in used else f"{base}-{n}"), name or None, side); same = [t for t in self.g["tokens"] if t.get("is") == c["is"] and t["name"].split(" ")[0] == c["name"].split(" ")[0]]
        if same and not name:
            for q, t in enumerate(same, 1): t["name"] = f"{SRD['creatures'][c['is']]['name']} {q}"
            c["name"] = f"{c['name']} {len(same) + 1}"
        self.g["tokens"].append(c)
        if self.rows(): self.place(c["id"], *(at or (self.g["map"]["w"] // 2, self.g["map"]["h"] // 3)))
        return c
    def joins(self, o):
        """Heroes and foes are in it. The people of the story keep their heads down, unless the DM says they fight along."""
        return o["side"] != "friend" or bool(o.get("joins"))
    def fight(self, foes=None, surprised="none"):
        """Everybody rolls initiative, the visitor with their own hand: until then the order isn't fixed."""
        if self.g.get("turn"): raise No("The fight is already going on.")
        them = [t for t in self.g["tokens"] if t["side"] == "foe" and self.up(t["id"])]
        if not them: raise No("There are no foes here to fight. Bring them in with \"foes\" first.")
        self.g["turn"] = {"round": 0, "order": [], "who": None, "left": {"move": 0, "action": False, "bonus": False}, "reacted": [], "init": {}, "start": len(them)}
        for t in them: t["met"] = True; t.pop("unseen", None)
        s = plain(surprised); kinds = {}
        for t in self.g["tokens"]:
            b = self.body(t["id"]); side = "foe" if t["side"] == "foe" else "party"
            if b["hp"][0] <= 0 or not self.joins(t): continue
            if s and s != "none" and (s in side or side in s or s == "foes" and side == "foe"): self.put(t["id"], "surprised")
            if t["id"] == "you": continue
            if side == "foe": kinds.setdefault(t["is"], d20(b["mods"]["dex"])["total"]); self.g["turn"]["init"][t["id"]] = [kinds[t["is"]], b["mods"]["dex"]]
            else: r = d20(b["mods"]["dex"]); self.g["turn"]["init"][t["id"]] = [r["total"], b["mods"]["dex"]]; self.log("roll", t["id"], f"{b['name']} rolls Initiative: {r['total']}", roll={"for": "Initiative", "dice": r["dice"], "mod": r["mod"], "total": r["total"], "good": None, "how": ""})
        self.g["phase"] = "fight"; self.news.append("A fight has begun against " + listing(t["name"] for t in them) + (f". Surprised: {surprised}" if s and s != "none" else "") + ".")
        if not self.hero("you") or not self.tok("you") or not self.up("you"): self.order()
    def order(self, mine=None):
        t = self.g["turn"]
        if self.tok("you"): b = self.body("you"); r = mine or d20(b["mods"]["dex"]); t["init"]["you"] = [r["total"], b["mods"]["dex"]]; self.tell("roll", "you", f"{b['name']} rolls Initiative: {r['total']}", roll={"for": "Initiative", "dice": r["dice"], "mod": b["mods"]["dex"], "total": r["total"], "good": None, "how": ""})
        t["order"] = sorted(t["init"], key=lambda i: (-t["init"][i][0], -t["init"][i][1], i != "you")); t["round"] = 1; self.news.append("The order: " + ", ".join(self.name(i) for i in t["order"]) + "."); self.rule("initiative"); self.begin(t["order"][0])
    def begin(self, i):
        t, b = self.g["turn"], self.body(i); t["who"] = i; t["reacted"] = [x for x in t["reacted"] if x != i]; t.pop("swings", None); t.pop("bonus spell", None); t["sneaked"] = []; t["slew"] = []; speed = b["speed"] * (2 if self.has(b, "hasted") else 1)
        for f in list(b["fx"]):
            if f["is"] in BRIEF - {"surprised", "helped"}: b["fx"].remove(f)
        for o in self.g["party"] + self.g["tokens"]:                # what somebody put on others until the beginning of their next turn
            if "fx" in o: o["fx"] = [f for f in o["fx"] if not (f["is"] == "helped" and f.get("by") == i)]; self.show(o)
        if self.has(b, "slowed"): speed //= 2
        t["left"] = {"move": 0 if self.has(b, "restrained", "grappled") else speed, "action": True, "bonus": True}; self.show(b)
        if self.has(b, "surprised"): self.lift(i, "surprised"); t["left"] = {"move": 0, "action": False, "bonus": False}; self.tell("act", i, f"{b['name']} is caught off guard and loses this turn."); self.rule("surprised"); t["skip"] = True
    def end(self):
        """The one whose turn it is has finished: what lasts gets a turn older, and the next one is up."""
        t = self.g["turn"]; i = t["who"]; t.pop("skip", None); b = self.body(i) if self.hero(i) or self.tok(i) else {"fx": [], "hp": [0, 0], "conditions": []}      # it may have run away in its own turn
        for f in list(b["fx"]):
            if f.get("save") and b["hp"][0] > 0 and self.check(i, f["save"][0] + " save", f["save"][1])[0]: b["fx"].remove(f); self.tell("act", i, f"{b['name']} is no longer {f['is']}.")
        if b["fx"] and self.has(b, "raging") and not (set(t.get("struck", [])) & {i}) and t["left"]["action"]: self.lift(i, "raging"); self.tell("act", i, f"{b['name']}'s rage cools down.")
        for o in self.g["party"] + self.g["tokens"]:
            for f in list(o.get("fx", [])):
                if f.get("rounds") and f.get("by") == i:
                    f["rounds"] -= 1
                    if f["rounds"] <= 0: o["fx"].remove(f); self.news.append(f"{o['name']} is no longer {f['is']}.")
            if "fx" in o: self.show(o)
        if self.over(): return self.stop()
        order = [x for x in t["order"] if self.tok(x)]; k = sum(bool(self.tok(x)) for x in t["order"][:t["order"].index(i) + 1]) if i in t["order"] else 0
        for _ in range(len(order) + 1):
            if k >= len(order):
                k = 0; t["round"] += 1
                if t["round"] - t.get("blow", 1) >= 3: t["blow"] = t["round"]; self.news.append("For two rounds nobody has struck anybody: they can't get at each other, or don't want to. Let something change (a door is broken in, somebody calls out, somebody gives up), or end the fight.")
            n = order[k]
            if self.up(n) or self.hero(n) and not self.has(self.body(n), "stable", "dead"): break
            k += 1
        t["order"] = order; self.begin(order[k])
    def over(self): return not any(t["side"] == "foe" and self.up(t["id"]) for t in self.g["tokens"]) or not any(self.up(b["id"]) for b in self.g["party"] if self.tok(b["id"]))
    def stop(self, why=""):
        """The fight is over. Who is down wakes up with one hit point, what only lasts a fight is gone, and everybody learns from it."""
        if not self.g.get("turn"): raise No("There is no fight going on.")
        lost = not any(self.up(b["id"]) for b in self.g["party"] if self.tok(b["id"])); beaten = [t for t in self.g["tokens"] if t["side"] == "foe" and (t["hp"][0] <= 0 or not lost) and not t.get("paid")]; earned = self.g["turn"].get("earned", 0); self.g["turn"] = None; self.g["phase"] = "play"
        for b in self.g["party"]:
            b["fx"] = [f for f in b["fx"] if not (f.get("rounds") or f["is"] in BRIEF | {"hidden", "raging", "grappled"})]
            if b["hp"][0] <= 0 and not b.get("dead"): b["hp"][0] = 1; self.lift(b["id"], "unconscious", "stable"); self.news.append(f"{b['name']} comes round with 1 hit point.")
            self.show(b)
        for t in beaten: t["paid"] = True
        for t in self.g["tokens"]: t.pop("joins", None)
        xp = earned + sum(t["xp"] for t in beaten); self.news.append("The fight is LOST: the whole party went down. They live: decide what the winners did with them (robbed, tied up, carried off, left for dead) and go on from there, kindly." if lost else "The fight is over" + (f": {why}" if why else "") + ". Beaten: " + (listing(t["name"] for t in beaten) or "nobody") + ".")
        if xp and not lost: self.learn(xp)
        return lost

    # ---- growing
    def learn(self, xp):
        """Experience for the whole party, everybody gets the same share."""
        heroes = [b for b in self.g["party"] if not b.get("dead")]; each = max(1, xp // max(1, len(heroes)))
        for b in heroes: b["xp"] += each
        self.tell("gain", "party", f"Everybody gets {each} experience."); self.rule("xp"); ready = [b["name"] for b in heroes if b["level"] < 5 and b["xp"] >= XP[b["level"]]]
        if ready: self.news.append(listing(ready) + " can go up a level at the next rest.")
    def grow(self, b):
        """One level up: hit points, slots, features, and everything that hangs on them."""
        old, c, k = prof(b), SRD["classes"][klass(b)], klass(b); b["level"] += 1; n = c["die"] // 2 + 1 + b["mods"]["con"]; got = [f"{n} more hit points"]; b["hp"] = [b["hp"][0] + n, b["hp"][1] + n]; b["dice"] = [b["dice"][0] + 1, b["dice"][1] + 1]; b["xp"] = max(b["xp"], XP[b["level"] - 1])
        if b["level"] == 4:                                       # the ability that matters most goes up by two
            main = max((a for a in c["main"] if b["stats"][a] < 20), key=lambda a: b["stats"][a], default="con"); was = b["mods"][main]; b["stats"][main] = min(20, b["stats"][main] + 2); b["mods"] = {a: mod(v) for a, v in b["stats"].items()}; up = b["mods"][main] - was; got.append(f"{ABILITIES[main]} goes up to {b['stats'][main]}")
            if up:
                b["saves"][main] += up; b["skills"] = {s: v + (up if SKILLS[s] == main else 0) for s, v in b["skills"].items()}; b["ac"] += up if main == "dex" and armour(b) > b["ac"] else 0
                for a in b["attacks"]:
                    w = self.weapon(a); uses_ = "dex" if w.get("range") or w.get("finesse") and b["mods"]["dex"] - (up if main == "dex" else 0) >= b["mods"]["str"] - (up if main == "str" else 0) else "str"
                    if uses_ == main or not w and main == c.get("cast"): a["hit"] += up; a["damage"] = re.sub(r"(d\d+)\s*(?:([+-])\s*(\d+))?", lambda m: m[1] + (sign(v) if (v := int(m[3] or 0) * (-1 if m[2] == "-" else 1) + up) else ""), a["damage"], count=1)
        if prof(b) > old: b["attacks"] = [dict(a, hit=a["hit"] + 1) for a in b["attacks"]]; b["skills"] = {s: v + (v > b["mods"][SKILLS[s]]) for s, v in b["skills"].items()}; b["saves"] = {a: v + (v > b["mods"][a]) for a, v in b["saves"].items()}; got.append("everything you are trained in gets one better")
        if b.get("casting"): b["casting"] = {"stat": c["cast"], "hit": b["mods"][c["cast"]] + prof(b), "dc": 8 + b["mods"][c["cast"]] + prof(b)}
        elif c.get("cast") and b["level"] >= 2: b["casting"] = {"stat": c["cast"], "hit": b["mods"][c["cast"]] + prof(b), "dc": 8 + b["mods"][c["cast"]] + prof(b)}
        for q, n in c.get("slots", {}).get(str(b["level"]), {}).items():
            had = b["slots"].get(q, [0, 0])
            if n > had[1]: got.append(f"{n - had[1]} more spell slot{'s' if n - had[1] > 1 else ''} of level {q}")
            b["slots"][q] = [had[0] + n - had[1], n]
        if k == "warlock": b["slots"] = {q: v for q, v in b["slots"].items() if q in c["slots"][str(b["level"])]}
        new = [f for f in c["gets"].get(str(b["level"]), []) if f not in b["features"]]; b["features"] += new; got += new; fresh = uses(b); b["uses"] = {f: [min(v[1], b["uses"].get(f, v)[0] + v[1] - b["uses"].get(f, v)[1]), v[1]] for f, v in fresh.items()}
        top = max([int(q) for q in b["slots"]] or [0]); wish = str((b.get("grows") or {}).get(str(b["level"])) or ""); named = [s["name"] for s in SRD["spells"].values() if re.search(rf"\b{re.escape(s['name'])}\b", wish) and 0 < s["level"] <= top]; add = [s for s in named or c.get("learns", {}).get(str(b["level"]), []) if s not in b["spells"]]
        if wish: self.news.append(f"{b['name']}'s own way of growing: {wish}")
        if self.can(b, "Dwarven Toughness"): b["hp"] = [b["hp"][0] + 1, b["hp"][1] + 1]
        if add and top: b["spells"] += add; got.append("new magic: " + listing(add))
        b["passive"] = 10 + b["skills"]["Perception"]; self.tell("gain", b["id"], f"{b['name']} is now level {b['level']}: {listing(got)}."); self.rule("level"); return got
    def rest(self, long=False):
        if self.g.get("turn"): raise No("Nobody rests in the middle of a fight.")
        for b in self.g["party"]:
            if b.get("dead"): continue
            before = b["hp"][0]
            if long: b["hp"][0] = b["hp"][1]; b["dice"][0] = min(b["dice"][1], b["dice"][0] + max(1, b["dice"][1] // 2)); b["temp"] = 0; b["fx"] = []; b["slots"] = {q: [v[1], v[1]] for q, v in b["slots"].items()}; b["uses"] = {f: [v[1], v[1]] for f, v in b["uses"].items()}; b.pop("conc", None)
            else:
                die_ = SRD["classes"][klass(b)]["die"]
                while b["dice"][0] > 0 and b["hp"][0] < b["hp"][1] * .7: b["dice"][0] -= 1; b["hp"][0] = min(b["hp"][1], b["hp"][0] + max(1, throw(f"1d{die_}")["total"] + b["mods"]["con"]))
                for f, v in b["uses"].items():
                    if (SRD["features"].get(plain(f)) or {}).get("back") == "short": v[0] = v[1]
                if klass(b) == "warlock": b["slots"] = {q: [v[1], v[1]] for q, v in b["slots"].items()}
                if self.can(b, "Arcane Recovery") and b["uses"].get("Arcane Recovery", [0])[0] and any(v[0] < v[1] for v in b["slots"].values()): self.feature(b["id"], "Arcane Recovery")
                b["fx"] = [f for f in b["fx"] if f["is"] in ("mage armor", "stable")]
            self.show(b); before != b["hp"][0] and self.news.append(f"{b['name']} has {b['hp'][0]} of {b['hp'][1]} hit points again.")
            while b["level"] < 5 and b["xp"] >= XP[b["level"]]: self.grow(b)
        self.tell("gain", "party", "A long rest: wounds, spells and strength are back." if long else "A short rest: everybody catches their breath and binds their wounds."); self.rule("long rest" if long else "short rest")

    # ---- what a foe, or a friend the DM leads, does with its turn
    def think(self, i):
        """Plain good sense, and the DM's wish if there is one (t["plan"]: flee, hold, shoot, or somebody's id)."""
        t, b, turn = self.tok(i), self.body(i), self.g["turn"]
        if not self.able(i):
            if self.has(b, "turned"): turn["left"].update(action=True); self.lift(i, "asleep"); self.away(i)
            return
        them = [o["id"] for o in self.g["tokens"] if o["x"] >= 0 and self.hostile(i, o["id"]) and (self.joins(o) or t.get("plan") == o["id"]) and self.up(o["id"]) and not self.has(self.body(o["id"]), "hidden")]; plan = t.get("plan")
        if self.has(b, "prone") and not self.has(b, "grappled", "restrained"): self.act(i, "stand")
        if self.has(b, "restrained", "grappled"): self.act(i, "escape"); return
        if not them: return
        if self.scared(i) or plan == "flee":
            if not t.get("fled"): t["fled"] = True; self.tell("act", i, f"{b['name']} has had enough and runs.")
            next((self.gap(i, x) <= 5 for x in them if self.gap(i, x) <= 5), False) and self.act(i, "disengage") or turn["left"]["action"] and self.act(i, "dash"); self.away(i)
            if t["x"] in (0, self.g["map"]["w"] - 1) or t["y"] in (0, self.g["map"]["h"] - 1) or self.at(t["x"], t["y"]) in "</" or not any(self.sees((t["x"], t["y"]), (self.tok(x)["x"], self.tok(x)["y"])) for x in them): self.leave(i)
            return
        if "humanoid" in self.kind(b) and plan != "hold":         # a shut door between them and you doesn't stop somebody with hands
            best, _ = self.ways(i)
            if not any(self.gap(dict(t, x=q[0], y=q[1]), self.tok(x)) <= 5 for x in them for q in best): self.through(i, min(them, key=lambda x: self.gap(i, x)))
            if not self.able(i): return
        best, _ = self.ways(i); legs = turn["left"]["move"]; room = lambda x: min((c for q, c in best.items() if self.gap(dict(t, x=q[0], y=q[1]), self.tok(x)) <= 5), default=10 ** 6); near = {x: room(x) for x in them}
        shoots = [a for a in b["attacks"] if reach(a.get("range"))[1] > 15]; claws = [a for a in b["attacks"] if reach(a.get("range"))[1] <= 15]; spells = self.foe_spell(i, them)
        if spells: return
        if "aggressive" in b["traits"] and turn["left"]["bonus"]: turn["left"]["bonus"] = False; turn["left"]["move"] += b["speed"]; legs = turn["left"]["move"]
        shoots = [a for a in shoots if not a.get("once") or a["name"] not in b.setdefault("cast", {})]; hot = self.g.setdefault("hot", {})       # who has been struck at this round: foes don't all fall upon one
        aim = plan if plan in them else min(them, key=lambda x: (near[x] > legs, near[x] + 15 * (hot.get(x) == turn["round"]), secrets.randbelow(9))); hot[aim] = turn["round"]
        if b.get("breath") and (turn["round"] == 1 and "breath" not in b["cast"] or die(6) >= 5) and self.gap(i, aim) <= b["breath"]["area"][1]:
            q = b["breath"]; hit = [x for x in self.area(i, {"area": q["area"], "range": 0}, aim) if self.hostile(i, x)]
            if hit:
                b["cast"]["breath"] = 1; self.spend(i, "action"); self.tell("act", i, f"{b['name']} breathes {q['kind']}."); d = throw(f"{q['dice']} {q['kind']}"); self.log("roll", i, f"Damage: {d['total']}", roll={"for": "Damage", "dice": d["dice"], "mod": 0, "total": d["total"], "good": None, "how": ""})
                for x in hit: good = self.check(x, q["save"] + " save", q["dc"])[0]; self.hurt(x, [(n // 2 if good else n, k) for n, k in d["by"]], i, why=f"{q['kind']} breath")
                return
        if shoots and (plan in ("hold", "shoot") or not claws or near[aim] > legs):
            clear = [x for x in them if self.gap(i, x) <= reach(shoots[0].get("range"))[1] and self.sees((t["x"], t["y"]), (self.tok(x)["x"], self.tok(x)["y"]))]
            if not clear and plan != "hold": self.toward(i, aim, 60 if reach(shoots[0].get("range"))[0] >= 60 else 25); clear = [x for x in them if self.sees((t["x"], t["y"]), (self.tok(x)["x"], self.tok(x)["y"])) and self.gap(i, x) <= reach(shoots[0].get("range"))[1]]
            if clear:
                mark = aim if aim in clear else min(clear, key=lambda x: self.gap(i, x)); b["cast"][shoots[0]["name"]] = 1; [self.attack(i, mark, shoots[0]["name"], free=True) for _ in range(len(b["multi"]) if b.get("multi") and plain(shoots[0]["name"]) in map(plain, b["multi"]) else 1) if self.up(mark)]; self.spend(i, "action")
                if "nimble escape" in b["traits"] and any(self.gap(i, x) <= 5 for x in them): self.act(i, "disengage"); self.away(i)
                return
        if plan == "hold" and near[aim] > 5: return self.act(i, "dodge")
        if claws and self.toward(i, aim, max(reach(a.get("range"))[1] for a in claws)) <= max(reach(a.get("range"))[1] for a in claws):
            for n in (b.get("multi") or [claws[0]["name"]]):
                if not self.up(aim):                              # they leave somebody who is down alone, and turn to the next
                    aim = next((x for x in them if self.up(x) and self.gap(i, x) <= 5), None)
                if not aim or not self.able(i): break
                try: self.attack(i, aim, n, free=True)
                except No: continue
            self.spend(i, "action"); return
        if turn["left"]["action"] and self.able(i): self.act(i, "dash"); aim and self.toward(i, aim, 5)
    def foe_spell(self, i, them):
        """The first spell on its list that makes sense now."""
        b = self.body(i); used = b.setdefault("cast", {})
        for s in b.get("spells") or []:
            k = pick(s, SRD["spells"], close=.86); q = SRD["spells"].get(k)
            if not q or q["level"] and used.get(k, 0) >= 2 or q.get("time", "action") != "action": continue
            t = self.tok(i); hurt = [o["id"] for o in self.g["tokens"] if o["x"] >= 0 and self.side(o["id"]) == self.side(i) and self.up(o["id"]) and self.body(o["id"])["hp"][0] <= self.body(o["id"])["hp"][1] / 2 and self.gap(i, o["id"]) <= max(5, q.get("range", 5))]
            clear = [x for x in them if self.gap(i, x) <= max(5, q.get("range", 5)) and self.sees((t["x"], t["y"]), (self.tok(x)["x"], self.tok(x)["y"]))]
            try:
                if q.get("heal"):
                    if not hurt: continue
                    self.cast(i, s, hurt[0], scroll=True)
                elif q.get("good") or q.get("self") or not (q.get("damage") or q.get("puts")) or q.get("conc") and b.get("conc"): continue
                elif clear and (q.get("damage") or not any(self.has(self.body(x), q.get("puts")) for x in clear)): self.cast(i, s, clear[0], at=clear[0] if q.get("area") else None, scroll=True, anyway=True)
                else: continue
                used[k] = used.get(k, 0) + 1; return True
            except No: continue
        return False
    def scared(self, i):
        """A living thing that is badly hurt, with half of its friends gone, thinks of its skin. Checked once."""
        t = self.tok(i)
        if t["side"] != "foe" or t.get("steady") or "fearless" in t["traits"] or any(k in self.kind(t) for k in ("undead", "construct", "ooze", "plant")): return False
        left = sum(1 for o in self.g["tokens"] if o["side"] == "foe" and self.up(o["id"]))
        if t.get("fled"): return True
        if left * 2 > self.g["turn"]["start"] or t["hp"][0] * 2 > t["hp"][1] and left > 1 or self.g["turn"]["start"] < 2: return False
        t["steady"] = True; good, _ = self.check(i, "wis save", 10, quiet=True); return not good
    def earn(self, t):
        """Whoever has been got rid of counts, with a sword or without: in a fight at its end, otherwise at once."""
        if t["side"] != "foe" or t.get("paid") or t.get("unseen"): return 0
        t["paid"] = True
        if not self.g.get("turn"): return t.get("xp", 0)
        self.g["turn"]["earned"] = self.g["turn"].get("earned", 0) + t.get("xp", 0); return 0
    def leave(self, i):
        t = self.tok(i); self.earn(t); self.tell("act", i, f"{t['name']} gets away."); self.g["tokens"] = [o for o in self.g["tokens"] if o["id"] != i]
        if self.g.get("turn") and self.g["turn"]["who"] != i: self.g["turn"]["order"] = [x for x in self.g["turn"]["order"] if x != i]


# ------------------------------------------------------------------------------------------------------------- a hero of your own
def born(d):
    """A character out of a few choices: {"name", "race", "class", "first": ["dex", "wis", ...], "skills": [...], "spells": [...], "look", "about"}. The numbers are worked out here."""
    k = pick(d.get("class"), SRD["classes"], close=.5) or "fighter"; c = SRD["classes"][k]; race = pick(d.get("race"), SRD["races"], close=.6) or "human"; r = SRD["races"][race]
    first = [a for a in [plain(x)[:3] for x in d.get("first") or []] if a in ABILITIES]; first = list(dict.fromkeys(c["main"][:1] + first + c["main"] + ["con"] + list(ABILITIES)))[:6]; st = dict(zip(first, (15, 14, 13, 12, 10, 8)))
    for a, n in r.get("plus", {}).items(): st[a] += n
    skills = [s for s in (pick(x, SKILLS, close=.8) for x in d.get("skills") or []) if s in c["skills"]]; skills = list(dict.fromkeys(skills + c["skills"]))[:c["picks"]] + [s for s in r.get("skills", [])]
    known = [SRD["spells"][s]["name"] for s in (pick(x, SRD["spells"], close=.8) for x in d.get("spells") or []) if s and k in SRD["spells"][s].get("for", [])]; can, one = c.get("cantrips", 0), c.get("knows", 0); every = list(dict.fromkeys(known + c.get("start", [])))
    b = {"id": d.get("id") or "you", "player": "you", "name": str(d.get("name") or "Nobody Yet")[:40], "race": r["name"], "class": c["name"], "level": 1, "stats": st, "skills": skills, "items": list(c["gear"]), "coins": {"gp": 10}, "look": d.get("miniature") or c.get("look") or k, "about": str(d.get("about") or "")[:400],
         "spells": [s for s in every if SRD["spells"][pick(s, SRD["spells"])]["level"] == 0][:can] + [s for s in every if SRD["spells"][pick(s, SRD["spells"])]["level"] == 1][:one] if c.get("slots", {}).get("1") else []}
    return fill(b)

"""Guestbook, the data side. Copy this folder to extras/guestbook/ to try it."""
import json, os, time

FILE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "lines.json")
try: lines = json.load(open(FILE, encoding="utf-8"))
except (OSError, ValueError): lines = []

def read():                              # every 2 seconds: a small dictionary, sent to page.js as "mine"
    return {"lines": lines[-6:]}

def post(what, data, studio):            # answers kit.post(what, data)
    if what != "sign": return {"ok": False, "why": "I only know how to sign"}
    lines.append({"t": time.time(), "text": str(data.get("text", ""))[:120]})
    with open(FILE, "w", encoding="utf-8") as f: json.dump(lines, f)
    said = "Written down. Thanks for stopping by."
    return {"ok": True, "say": said, "wav": studio.talk.speak(str(data.get("worker", "")), said)}

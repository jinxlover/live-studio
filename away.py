"""People and projects you put away: work you don't expect to touch for a while.

Somebody who is put away walks out of the hall. They have no desk, no turn in the break room and no line on the "Right now" board, and "everyone" doesn't
reach them. The session itself is not touched. They come back by themselves as soon as something new happens in their session, or when you bring them back.
Kept in rest/away.json on this PC: an id, or "project:NAME", and when it was put away.
"""
import json, os, threading, time
from rest import keep

HERE = os.path.dirname(os.path.abspath(__file__)); ROOM = os.environ.get("STUDIO_REST") or os.path.join(HERE, "rest"); FILE = os.path.join(ROOM, "away.json")
BUSY = ("working", "testing")


class Away:
    def __init__(self, log):
        self.log, self.lock = log, threading.Lock()
        try:
            with open(FILE, encoding="utf-8") as f: self.since = {str(k): float(v) for k, v in json.load(f).items()}
        except Exception: self.since = {}

    def save(self):
        old = sorted(self.since, key=self.since.get)[:-800]
        for k in old: del self.since[k]
        os.makedirs(ROOM, exist_ok=True); keep(FILE, self.since)

    def put(self, keys):
        with self.lock: self.since.update({k: time.time() for k in keys}); self.save()

    def back(self, keys):
        with self.lock:
            had = [k for k in keys if self.since.pop(k, None) is not None]
            if had: self.save()
        return had

    def gone(self, w, last):
        """Is this one put away? last: the newest thing in their own record. Work, or anything newer than the moment you put them away, brings them back."""
        t = self.since.get(w["id"])
        if t is None: return None
        if w["state"] in BUSY or w.get("also") or (last or 0) > t + 1: self.back([w["id"]]); self.log(f"{w['name']} is back: there is new work"); return None
        return t

    def empty(self, project, updated):
        """A project that was put away whole stays away while nobody is in it and its feed says nothing new."""
        t = self.since.get("project:" + project)
        if t is None: return False
        if (updated or 0) > t + 1: self.back(["project:" + project]); return False
        return True

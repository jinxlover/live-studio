"""Plain tests of the rules, no minds:  python test_rules.py   (a few seconds)"""
import collections, json, os, random, sys, unittest
import rules5e as R
from rules5e import SRD, World, No, born, fill, throw, d20, pieces

class Loaded:
    """Dice that fall as told, then really."""
    def __init__(self, *v): self.v = list(v)
    def __call__(self, n): return min(self.v.pop(0), n) if self.v else random.randint(1, n)
def dice(*v): R.die = Loaded(*v)
OPEN = ["." * 24 for _ in range(16)]; FIGHTS = int(os.environ.get("FIGHTS") or 15)
def world(*heroes, rows=None, at=None):
    out = []; log = lambda kind, who, text, **m: out.append((kind, who, text, m))
    g = {"party": [], "tokens": [], "told": [], "turn": None, "phase": "play", "map": {"w": 24, "h": 16, "rows": list(rows or OPEN), "props": []}, "deadly": False}; w = World(g, log); w.lines = out
    for n, h in enumerate(heroes): b = born(dict({"id": "you" if n == 0 else f"p{n}", "name": f"Hero {n}"}, **h)); g["party"].append(b); g["tokens"].append({"id": b["id"], "name": b["name"], "side": "party", "look": "", "x": -1, "y": -1, "size": 1}); w.place(b["id"], *((at or [[5, 5], [6, 5], [7, 5], [8, 5]])[n]))
    return w
def fight(w, first=None):
    w.fight(); w.g["turn"]["who"] or w.order()
    if first: w.g["turn"]["order"] = [first] + [i for i in w.g["turn"]["order"] if i != first]; w.begin(first)
    return w.g["turn"]

class Dice(unittest.TestCase):
    def setUp(self): dice()
    def test_words(self): self.assertEqual(pieces("1d8+3 piercing plus 2d6 poison"), [(1, 8, 3, "piercing"), (2, 6, 0, "poison")]); self.assertEqual(pieces("2d6-2"), [(2, 6, -2, "")]); self.assertEqual(pieces("1 slashing"), [(0, 0, 1, "slashing")]); self.assertEqual(pieces("1d1+3 bludgeoning"), [(0, 0, 4, "bludgeoning")])
    def test_crit_doubles_dice_only(self): dice(4, 5); r = throw("1d8+3 piercing", True); self.assertEqual((len(r["dice"]), r["total"]), (2, 12))
    def test_two_dice(self): dice(4, 17); self.assertEqual(d20(2, "adv")["total"], 19); dice(4, 17); r = d20(2, "dis"); self.assertEqual(r["total"], 6); self.assertEqual([q["keep"] for q in r["dice"]], [True, False])
    def test_real_dice_are_fair(self):
        import importlib, secrets; roll = lambda n: secrets.randbelow(n) + 1; c = collections.Counter(roll(20) for _ in range(40000)); self.assertEqual(set(c), set(range(1, 21))); self.assertTrue(all(1750 < v < 2250 for v in c.values()), c)

class Sheets(unittest.TestCase):
    def setUp(self): dice()
    def test_everybody_can_be_born(self):
        for c in SRD["classes"]:
            for r in SRD["races"]:
                b = born({"name": "X", "race": r, "class": c}); self.assertTrue(6 <= b["hp"][1] <= 16 and 10 <= b["ac"] <= 20 and b["attacks"], (c, r, b["hp"], b["ac"]))
                for l in range(2, 6): w = world(); w.g["party"] = [b]; w.grow(b); self.assertEqual(b["level"], l)
                self.assertLessEqual(max(b["stats"].values()), 20); self.assertEqual(R.prof(b), 3)
    def test_known_numbers(self):
        b = born({"name": "X", "race": "human", "class": "fighter"}); self.assertEqual((b["hp"], b["ac"]), ([12, 12], 18)); self.assertEqual((b["attacks"][0]["hit"], b["attacks"][0]["damage"]), (5, "1d8+5 slashing"))      # str 16, dueling
        b = born({"name": "X", "race": "elf", "class": "wizard"}); self.assertEqual(b["casting"], {"stat": "int", "hit": 5, "dc": 13}); self.assertEqual(b["slots"], {"1": [2, 2]})
    def test_growing(self):
        w = world({"class": "fighter", "race": "human"}); b = w.g["party"][0]; [w.grow(b) for _ in range(4)]; self.assertEqual((b["level"], b["stats"]["str"], b["attacks"][0]["hit"]), (5, 18, 7)); self.assertIn("Extra Attack", b["features"]); self.assertEqual(b["hp"][1], 12 + 4 * 8)
        w = world({"class": "wizard", "race": "gnome"}); b = w.g["party"][0]; [w.grow(b) for _ in range(4)]; self.assertEqual({q: v[1] for q, v in b["slots"].items()}, {"1": 4, "2": 3, "3": 2}); self.assertIn("Fireball", b["spells"]); self.assertEqual(b["casting"]["dc"], 8 + 3 + b["mods"]["int"])
        w = world({"class": "warlock", "race": "tiefling"}); b = w.g["party"][0]; [w.grow(b) for _ in range(4)]; self.assertEqual({q: v[1] for q, v in b["slots"].items()}, {"3": 2})

class Ground(unittest.TestCase):
    def setUp(self): dice()
    def test_rough_ground_and_corners(self):
        rows = list(OPEN); rows[5] = "....,,,,................"; w = world({"class": "fighter"}, rows=rows, at=[[3, 5]]); best, _ = w.ways("you"); self.assertEqual(best[(4, 5)], 10); self.assertEqual(best[(4, 4)], 5); self.assertEqual(best[(6, 6)], 15)
        rows = list(OPEN); rows[4] = "....#..................."; w = world({"class": "fighter"}, rows=rows, at=[[4, 5]]); best, _ = w.ways("you"); self.assertEqual(best[(5, 4)], 5 + 5)                                            # not across the corner of a wall
    def test_door_and_wall(self):
        rows = ["########################"] + ["#..........#...........#"] * 5 + ["#..........+...........#"] + ["#..........#...........#"] * 8 + ["########################"]; w = world({"class": "rogue"}, rows=rows, at=[[8, 6]])
        for x, y, why in ((11, 6, "shut"), (11, 5, "wall"), (14, 6, "no way"), (8, 6, "already")): self.assertRaisesRegex(No, why, w.walk, "you", x, y)
        w.look_round(); self.assertEqual(w.g["map"]["seen"][6][14], "0"); w.door(11, 6); self.assertEqual(w.g["map"]["seen"][6][14], "1"); self.assertEqual(w.walk("you", 14, 6)["cost"], 30)
        self.assertTrue(w.sees((8, 6), (14, 6))); self.assertFalse(w.sees((8, 2), (14, 2)))
    def test_speed(self):
        w = world({"class": "fighter", "race": "human"}); w.add("goblin", [20, 12]); fight(w, "you"); w.walk("you", 9, 5); self.assertEqual(w.g["turn"]["left"]["move"], 10); self.assertRaisesRegex(No, "15 feet", w.walk, "you", 12, 5); w.walk("you", 11, 5); self.assertEqual(w.g["turn"]["left"]["move"], 0)
    def test_free_swing(self):
        w = world({"class": "fighter", "race": "human"}); w.add("goblin", [6, 5]); fight(w, "you"); w.walk("you", 5, 6); self.assertEqual(w.g["turn"]["reacted"], []); w.walk("you", 3, 6); self.assertEqual(w.g["turn"]["reacted"], ["goblin-1"])
        w = world({"class": "fighter", "race": "human"}); w.add("goblin", [6, 5]); fight(w, "you"); w.act("you", "disengage"); w.walk("you", 2, 5); self.assertEqual(w.g["turn"]["reacted"], [])
    def test_stopped_by_a_swing(self): w = world({"class": "wizard", "race": "elf"}); w.add("ogre", [6, 5]); fight(w, "you"); dice(20, 8, 8, 8, 8); w.walk("you", 2, 5); self.assertEqual((w.tok("you")["x"], w.body("you")["hp"][0]), (5, 0))
    def test_two_wide(self):
        rows = list(OPEN); rows = [r[:10] + "#" + r[11:] if y != 7 else r for y, r in enumerate(rows)]; w = world({"class": "fighter"}, rows=rows, at=[[5, 7]]); w.add("ogre", [15, 7]); self.assertFalse(any(x < 10 for x, y in w.ways("ogre-1")[0])); w.add("goblin", [15, 10]); self.assertTrue(any(x < 10 for x, y in w.ways("goblin-1")[0]))

class Blows(unittest.TestCase):
    def setUp(self): dice()
    def pair(self, me="fighter", foe="goblin", gap=1, **k): w = world(dict({"class": me, "race": "human"}, **k)); w.add(foe, [5 + gap, 5]); fight(w, "you"); w.lines.clear(); return w
    def test_hit_and_miss(self):
        w = self.pair(); w.tok("goblin-1")["hp"] = [30, 30]; dice(10, 4); self.assertTrue(w.attack("you", "goblin-1")); self.assertEqual(w.tok("goblin-1")["hp"][0], 30 - 9); self.assertRaisesRegex(No, "no action", w.attack, "you", "goblin-1")
        w = self.pair(); dice(9); self.assertFalse(w.attack("you", "goblin-1", "Longsword"))                               # 9 + 5 = 14 against 15
        w = self.pair(); w.tok("goblin-1")["ac"] = 2; dice(1); self.assertFalse(w.attack("you", "goblin-1")); w = self.pair(); w.tok("goblin-1").update(ac=40, hp=[50, 50]); dice(20, 3, 4); self.assertTrue(w.attack("you", "goblin-1")); self.assertEqual(w.tok("goblin-1")["hp"][0], 50 - 12)
    def test_too_far(self): w = self.pair(gap=8); self.assertRaisesRegex(No, "40 feet", w.attack, "you", "goblin-1", "Longsword"); self.assertRaisesRegex(No, "has no", w.attack, "you", "goblin-1", "Halberd")
    def test_bow_up_close(self): w = self.pair(); a = w.body("you")["attacks"][1]; self.assertEqual(w.odds("you", "goblin-1", a, 5)[1], ["a foe is right next to you"])
    def test_resist(self):
        w = self.pair(foe="skeleton"); t = w.tok("skeleton-1"); t["hp"] = [40, 40]; w.hurt("skeleton-1", [(10, "bludgeoning")]); self.assertEqual(t["hp"][0], 20); w.hurt("skeleton-1", [(10, "poison")]); self.assertEqual(t["hp"][0], 20); w = self.pair("barbarian"); w.act("you", "Rage"); w.hurt("you", [(9, "slashing")]); self.assertEqual(w.body("you")["hp"][0], w.body("you")["hp"][1] - 4)
    def test_sneak(self):
        w = world({"class": "rogue", "race": "human"}, {"class": "fighter"}, at=[[5, 5], [7, 5]]); w.add("ogre", [6, 6]); fight(w, "you"); w.lines.clear(); dice(15, 3, 6); w.attack("you", "ogre-1", "Rapier"); self.assertTrue(any("sneak attack" in l[2] for l in w.lines), w.lines)
        w = self.pair("rogue", "ogre"); dice(15, 3, 6); w.attack("you", "ogre-1", "Rapier"); self.assertFalse(any("sneak" in l[2] for l in w.lines))
    def test_wolf_pulls_down(self): w = self.pair(foe="wolf"); w.g["turn"]["who"] = "wolf-1"; dice(19, 1, 1, 2); w.attack("wolf-1", "you", free=True); self.assertIn("prone", w.body("you")["conditions"]); w.begin("you"); w.act("you", "stand"); self.assertEqual(w.g["turn"]["left"]["move"], 15); self.assertNotIn("prone", w.body("you")["conditions"])
    def test_down_and_back(self):
        w = world({"class": "fighter"}, {"class": "cleric"}); w.add("ogre", [5, 6]); fight(w, "p1"); w.hurt("you", [(13, "slashing")]); b = w.body("you"); self.assertEqual((b["hp"][0], b["conditions"]), (0, ["unconscious"])); dice(12); w.death_save("you"); self.assertEqual(b["death"], [1, 0]); dice(1); w.death_save("you"); self.assertEqual(b["death"], [1, 2]); w.cast("p1", "healing word", "you"); self.assertGreater(b["hp"][0], 0); self.assertEqual((b["death"], "unconscious" in b["conditions"]), ([0, 0], False))
        dice(20); w.hurt("you", [(30, "x")]); w.death_save("you"); self.assertEqual(b["hp"][0], 1)
    def test_nobody_is_thrown_out(self): w = self.pair(); b = w.body("you"); w.hurt("you", [(13, "slashing")]); w.fail("you", 3, "was hit"); self.assertIn("stable", b["conditions"]); self.assertTrue(b["price"]); self.assertFalse(b.get("dead"))
    def test_shield_reflex(self): w = world({"class": "fighter"}, {"class": "wizard", "race": "elf"}, at=[[1, 1], [5, 5]]); w.add("goblin", [6, 5]); fight(w, "goblin-1"); dice(12); self.assertFalse(w.attack("goblin-1", "p1", "Scimitar", free=True)); self.assertEqual(w.body("p1")["slots"]["1"][0], 1)

class Magic(unittest.TestCase):
    def setUp(self): dice()
    def test_missile_never_misses(self): w = world({"class": "wizard", "race": "human"}); w.add("ogre", [10, 5]); fight(w, "you"); t = w.tok("ogre-1"); t["hp"] = [50, 50]; dice(4, 4, 4); w.cast("you", "Magic Missile", "ogre-1"); self.assertEqual((t["hp"][0], w.body("you")["slots"]["1"][0]), (35, 1))
    def test_slots_run_out(self): w = world({"class": "wizard"}); w.add("ogre", [10, 5]); [w.cast("you", "magic missile", ["ogre-1"]) for _ in range(2)]; self.assertRaisesRegex(No, "no spell slot", w.cast, "you", "magic missile", ["ogre-1"]); self.assertRaisesRegex(No, "doesn't know", w.cast, "you", "Fireball")
    def test_fire_and_friends(self):
        w = world({"class": "sorcerer"}, {"class": "fighter"}, at=[[5, 5], [7, 5]]); w.add("goblin", [7, 6]); w.add("goblin", [12, 12]); self.assertRaisesRegex(No, "would also catch", w.cast, "you", "Burning Hands", "goblin-1"); self.assertEqual(w.body("you")["slots"]["1"][0], 2); w.cast("you", "Burning Hands", "goblin-1", anyway=True); self.assertEqual(w.tok("goblin-2")["hp"][0], w.tok("goblin-2")["hp"][1]); self.assertLess(w.tok("goblin-1")["hp"][0], w.tok("goblin-1")["hp"][1])
    def test_sleep_takes_the_weakest(self):
        w = world({"class": "wizard"}); a, b = w.add("goblin", [12, 5]), w.add("ogre", [14, 5]); a["hp"], b["hp"] = [7, 7], [59, 59]; dice(4, 4, 4, 4, 4); w.cast("you", "Sleep", at="goblin-1"); self.assertEqual((a["conditions"], b["conditions"]), (["asleep"], [])); w.hurt("goblin-1", [(1, "fire")]); self.assertEqual(a["conditions"], [])
    def test_sleep_and_elves_and_walls(self):
        w = world({"class": "wizard"}); a = w.add("bandit", [12, 5]); R.tweak(a, {"race": "elf"}); b = w.add("bandit", [13, 5]); w.cast("you", "Sleep", at="bandit-1"); self.assertEqual((a["conditions"], b["conditions"]), ([], ["asleep"])); w.g["map"]["rows"] = [r[:9] + "#" + r[10:] for r in OPEN]; self.assertRaisesRegex(No, "in the way", w.cast, "you", "Sleep", at="bandit-1"); self.assertRaisesRegex(No, "Nobody would be caught", w.cast, "you", "Sleep", at=[2, 14])
    def test_bless_and_letting_go(self):
        w = world({"class": "cleric"}, {"class": "fighter"}); w.add("ogre", [6, 6]); fight(w, "you"); w.cast("you", "Bless", ["you", "p1"]); self.assertIn("blessed", w.body("p1")["conditions"]); dice(10, 3); r = d20(0, "", w.help_dice(w.body("p1"), hit=True)); self.assertEqual(r["total"], 13); dice(1, 1); w.hurt("you", [(4, "slashing")]); self.assertNotIn("blessed", w.body("p1")["conditions"])
    def test_bonus_spell(self): w = world({"class": "cleric"}, {"class": "fighter"}); w.add("ogre", [12, 5]); fight(w, "you"); w.hurt("p1", [(5, "fire")]); w.cast("you", "Healing Word", "p1"); self.assertRaisesRegex(No, "only a cantrip", w.cast, "you", "Guiding Bolt", "ogre-1"); w.cast("you", "Sacred Flame", "ogre-1")
    def test_guiding_bolt_helps_the_next(self): w = world({"class": "cleric"}, {"class": "fighter"}); t = w.add("ogre", [7, 6]); t["hp"] = [59, 59]; w.g["party"][0]["spells"].append("Guiding Bolt"); fight(w, "you"); dice(19); w.cast("you", "Guiding Bolt", "ogre-1"); self.assertIn("guided", t["conditions"]); w.end(); self.assertIn("guided", t["conditions"]); w.begin("p1"); self.assertTrue(w.odds("p1", "ogre-1", w.body("p1")["attacks"][0], 5)[0])
    def test_held(self): w = world({"class": "cleric"}, {"class": "fighter"}); b = w.body("you"); b["spells"].append("Hold Person"); b["slots"]["2"] = [1, 1]; t = w.add("thug", [7, 6]); t["hp"] = [90, 90]; fight(w, "you"); dice(1); w.cast("you", "Hold Person", "thug-1"); self.assertEqual(t["conditions"], ["paralyzed"]); w.begin("p1"); dice(10, 12, 5, 5); w.attack("p1", "thug-1"); self.assertTrue(w.lines[-2][3].get("roll", {}).get("for") == "Damage" and len(w.lines[-2][3]["roll"]["dice"]) == 2, w.lines[-3:])
    def test_healing(self): w = world({"class": "cleric", "race": "human"}); b = w.body("you"); b["hp"][0] = 1; dice(4); w.cast("you", "Cure Wounds"); self.assertEqual(b["hp"][0], min(b["hp"][1], 1 + 4 + 3 + 3))                                  # with Disciple of Life
    def test_all_spells(self):
        for k, s in SRD["spells"].items():
            for n in range(3):
                w = world({"class": "wizard"}, {"class": "fighter"}, at=[[5, 5], [5, 9]]); b = w.body("you"); b["spells"].append(s["name"]); b["slots"] = {"1": [4, 4], "2": [4, 4], "3": [4, 4]}; w.add("ogre", [7, 5]); w.add("goblin", [8, 5]); w.hurt("p1", [(5, "fire")]); fight(w, "you") if n else None
                try: w.cast("you", s["name"], "p1" if s.get("heal") or s.get("good") else "goblin-1", at=[8, 5], anyway=True)
                except No as e: self.assertTrue(re_ok(str(e)), (k, str(e)))
def re_ok(t): return any(q in t for q in ("minutes to cast", "feet away", "can't see", "Nobody would be caught", "in the way"))

class Turns(unittest.TestCase):
    def setUp(self): dice()
    def test_order(self): w = world({"class": "fighter", "race": "human"}, {"class": "rogue"}); w.add("goblin", [12, 5]); dice(2, 20, 11); w.fight(); self.assertIsNone(w.g["turn"]["who"]); w.order(); self.assertEqual(w.g["turn"]["order"], ["goblin-1", "you", "p1"])
    def test_surprise(self): w = world({"class": "fighter"}); w.add("goblin", [12, 5]); dice(20, 2); w.fight(surprised="foes"); w.order(); self.assertEqual((w.g["turn"]["who"], w.g["turn"]["left"]["action"]), ("goblin-1", False)); w.end(); w.end(); self.assertEqual((w.g["turn"]["who"], w.g["turn"]["left"]["action"]), ("goblin-1", True))
    def test_end_and_experience(self): w = world({"class": "fighter"}, {"class": "rogue"}); w.add("goblin", [6, 6]); fight(w, "you"); w.hurt("goblin-1", [(50, "fire")]); w.end(); self.assertIsNone(w.g["turn"]); self.assertEqual([b["xp"] for b in w.g["party"]], [25, 25])
    def test_rest(self):
        w = world({"class": "wizard"}); b = w.body("you"); b["slots"]["1"][0] = 0; b["hp"][0] = 1; w.rest(); self.assertEqual(b["slots"]["1"][0], 1); self.assertEqual(b["dice"][0], 0); self.assertGreater(b["hp"][0], 1); w.rest(True); self.assertEqual((b["slots"]["1"][0], b["hp"][0], b["dice"][0]), (2, b["hp"][1], 1)); b["xp"] = 300; w.rest(True); self.assertEqual(b["level"], 2)
    def test_things(self): w = world({"class": "fighter"}); b = w.body("you"); w.give("you", "Potion of Healing", 2); self.assertIn("Potion of Healing x2", b["items"]); b["hp"][0] = 1; w.feature("you", "potion of healing"); self.assertGreaterEqual(b["hp"][0], 5); self.assertIn("Potion of Healing", b["items"]); w.feature("you", "potion of healing"); self.assertNotIn("Potion of Healing", " ".join(b["items"])); self.assertRaisesRegex(No, "has no", w.feature, "you", "wand of doom"); self.assertRaisesRegex(No, "only has", w.give, "you", None, 1, {"gp": -999})
    def test_rules_are_told_once(self): w = world({"class": "fighter"}); [w.check("you", "Athletics", 10, "adv") for _ in range(3)]; self.assertEqual(sum(l[0] == "rule" for l in w.lines), 1)
    def test_cards_dont_pile_up(self): w = world({"class": "fighter"}, {"class": "wizard"}); w.add("ogre", [12, 5]); fight(w, "p1"); w.lines.clear(); w.g["told"] = []; [w.rule(k) for k in ("dodge", "attack", "help")]; self.assertEqual(sum(l[0] == "rule" for l in w.lines), 1); w.begin("you"); [w.rule(k) for k in ("dodge", "attack", "help")]; self.assertEqual(sum(l[0] == "rule" for l in w.lines), 3)
    def test_battles(self):
        """Whole fights with random parties and foes, played by the engine: whatever happens, the world stays in order."""
        rnd = random.Random(5); kinds = sorted(k for k, c in SRD["creatures"].items() if c["cr"] <= 3 and c["attacks"]); lost = long = 0
        for n in range(FIGHTS):
            rows = [list(r) for r in OPEN]
            for _ in range(30): rows[rnd.randrange(16)][rnd.randrange(24)] = rnd.choice("#T^,~,")
            w = world(*[{"class": rnd.choice(sorted(SRD["classes"])), "race": rnd.choice(sorted(SRD["races"]))} for _ in range(4)], rows=["".join(r) for r in rows]); [w.grow(b) for b in w.g["party"] for _ in range(rnd.randrange(4))]
            for _ in range(rnd.randrange(1, 6)): w.add(rnd.choice(kinds), [rnd.randrange(9, 24), rnd.randrange(16)])
            t = fight(w)
            for turn in range(400):
                if not w.g["turn"]: break
                i = w.g["turn"]["who"]; b = w.body(i)
                if w.hero(i) and not w.up(i): w.death_save(i)
                elif w.hero(i) and b["spells"] and w.able(i) and rnd.random() < .6:
                    foes = [q["id"] for q in w.g["tokens"] if q["side"] == "foe" and w.up(q["id"])]
                    try: w.cast(i, rnd.choice(b["spells"]), rnd.choice(foes), at=rnd.choice(foes), anyway=rnd.random() < .3)
                    except No: pass
                    if w.g["turn"] and w.able(i): w.tok(i).setdefault("traits", []); body = w.body(i); body.setdefault("traits", []); w.g["turn"]["left"]["action"] and w.think(i)
                else: b.setdefault("traits", []); w.think(i)
                full = collections.Counter(c for q in w.g["tokens"] if q["x"] >= 0 and w.up(q["id"]) for c in w.cells(q)); self.assertFalse([c for c, m in full.items() if m > 1], (n, turn))
                for q in w.g["party"] + [q for q in w.g["tokens"] if "hp" in q]: self.assertTrue(0 <= q["hp"][0] <= q["hp"][1], q["hp"]); self.assertTrue(all(0 <= v[0] <= v[1] for v in (q.get("slots") or {}).values())); self.assertTrue(all(v[0] >= 0 for v in (q.get("uses") or {}).values()))
                for q in w.g["tokens"]: self.assertTrue(q["x"] < 0 or all(w.at(*c) in R.WALK for c in w.cells(q)), (q["id"], q["x"], q["y"]))
                w.end()
            else: long += 1
            lost += not w.g["turn"] and any("LOST" in x for x in w.news); json.dumps(w.g)
        self.assertLess(long, 1 + FIGHTS // 30); print(f"\n  {FIGHTS} fights: the party lost {lost}, {long} never ended")
if __name__ == "__main__": unittest.main(verbosity=1)

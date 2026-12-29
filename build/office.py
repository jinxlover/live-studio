"""The overseer's office: a steel and oak cabin over the entrance, with real stairs. hall.py puts it in the hall and bakes its light.
All sizes the app needs are handed over with the anchor "office", so model and app can't disagree. Blender axes: y = -11 is the entrance wall, +y is down the hall."""
import math, random
from mathutils import Vector
from kit import Mod, T, R
from loft import OX0, OX1
F, X0, X1, Y0, Y1 = 3.60, -4.70, 4.70, -11.0, -7.50                      # floor height and the four sides
PX, PW, TILT = 2.72, 3.80, 7.0; PH = PW * 9 / 16; PY, PZ = -7.32, F + 1.075  # the glass everybody's pictures are lit on: middle, width, how far it leans out
SX0, SX1, SY0, SY1, LAND, TREAD, RISE = -9.95, -8.85, -10.95, -9.85, .72, .275, .18   # the stairs' corner; the landing; one step
FOOT = SY1 + 3 * .27                                                     # where the first step starts
def office(h):
    k, g = Mod("office"), Mod("office_glass"); rnd = random.Random(5); up = []; W, H = h["W"], h["H"]
    def block(x0, y0, x1, y1, top, bottom): up.append([round(v, 3) for v in (x0, y0, x1, y1, top, bottom)])
    def held(f):                                                        # furniture up here must not stop people walking under it
        n = len(k.boxes); f(); [block(*b[:4], F + b[4], F - .3) for b in k.boxes[n:]]; del k.boxes[n:]
    # ---- the floor: oak boards on a steel frame, and a warm ceiling for whoever comes in underneath
    n = 25
    for i in range(n): w = (Y1 - Y0) / n; k.box(X1 - X0, w - .006, .045, 0, Y0 + (i + .5) * w, F - .0225, "floorwood", .003, 1)
    k.box(X1 - X0 - .04, Y1 - Y0 - .02, .012, 0, (Y0 + Y1) / 2, F - .053, "dark")          # closes the floor: without it the lit hall shows as a bright line between two boards
    for x in (-4.62, -2.35, 0, 2.35, 4.62): k.box(.09, Y1 - Y0 - .28, .20, x, (Y0 + .28 + Y1) / 2, F - .145, "steel", .006, 1)
    k.box(X1 - X0 + .06, .09, .32, 0, Y1 + .01, F - .15, "steel", .008); k.box(.09, Y1 - Y0, .32, X1 + .0, (Y0 + Y1) / 2, F - .15, "steel", .008); k.box(.09, Y1 - SY1, .32, X0, (SY1 + Y1) / 2, F - .15, "steel", .008); [k.box(X1 - X0 + .10, .11, .028, 0, Y1 + .012, F + z, "orange", .006, 1) for z in (-.305,)]
    for a, b in zip((-4.57, -2.30, .05, 2.40), (-2.40, -.05, 2.30, 4.57)):   # slatted soffit between the beams
        m = int((Y1 - Y0 - .42) / .115); [k.box(b - a, .085, .022, (a + b) / 2, Y0 + .38 + (j + .5) * .115, F - .235, "slat", .004, 1) for j in range(m)]
    for x, y in ((-3.45, -8.5), (-1.15, -8.5), (1.15, -8.5), (3.45, -8.5), (-1.15, -10.1), (1.15, -10.1), (-3.45, -10.1), (3.45, -10.1)): h["downlight"](k, x, y, 62, 96, F - .235)
    # two columns with knees carry the front
    for s in (-1, 1):
        x = s * 4.55; k.box(.17, .17, F - .31, x, Y1 - .02, (F - .31) / 2, "steel", .010); k.box(.34, .34, .02, x, Y1 - .02, .01, "steel", .004); [k.cyl(.014, .03, x + a, Y1 - .02 + b, .03, "raw", 8) for a in (-.13, .13) for b in (-.13, .13)]; k.solid(.24, .24, x, Y1 - .02, 3)
        with k.push(T(x - s * .42, Y1 - .02, F - .74) @ R(0, s * 45, 0)): k.box(.07, .07, 1.20, 0, 0, 0, "steel", .008)
        k.box(.176, .176, .05, x, Y1 - .02, 1.62, "orange", .004, 1)
    # the big meter is the front of the balustrade: read from the whole hall, and up here you lean on the rail above it
    with k.push(T((X0 + PX - PW / 2 - .09) / 2, Y1 + .12, F + .21)):
        k.box(5.38, .10, 1.52, 0, 0, 0, "steel", .02); [k.box(5.42, .13, .045, 0, 0, z, "orange", .008) for z in (-.76, .76)]; k.anchor("title", T(0, .053, 0), w=5.2, h=1.355)
    for i in range(46): k.box(.075, .02, .94, X0 + .12 + i * .1166, Y1 + .045, F + .54, "slat", .005, 1)
    # ---- the lookout: glass to the hip and an oak rail to lean on
    def rail(p, q, panes=True, posts=1.30):
        p, q = Vector((*p, F)), Vector((*q, F)); d = q - p; L = d.length; n = max(1, round(L / posts)); a = math.degrees(math.atan2(d.y, d.x))
        with k.push(T(*p) @ R(0, 0, a)):
            for i in range(n + 1): k.box(.014, .060, 1.05, min(max(L * i / n, .02), L - .02), 0, .525, "steel", .003, 1)
            k.box(L, .10, .055, L / 2, 0, 1.085, "oak", .018, 3); k.box(L, .045, .018, L / 2, 0, 1.050, "steel", .003, 1); k.box(L, .030, .030, L / 2, 0, .075, "steel", .004, 1)
        for i in range(n if panes else 0):
            a_, b_ = p + d * ((i + .04) / n), p + d * ((i + .96) / n); g.quad([(a_.x, a_.y, F + .11), (b_.x, b_.y, F + .11), (b_.x, b_.y, F + 1.0), (a_.x, a_.y, F + 1.0)], "glass")
    rail((X0 + .02, Y1), (PX - PW / 2 - .10, Y1), False); rail((X0, SY1 + .02), (X0, Y1)); block(X0, Y1 - .06, X1, Y1 + .06, F + 1.1, F - .3); block(X0 - .05, SY1, X0 + .05, Y1, F + 1.1, F - .3); block(X1 - .05, Y0, X1 + .05, Y1, F + 2, F - .3)
    # ---- the glass itself: a heavy frame that leans out over the hall
    with k.push(T(PX, PY, PZ) @ R(-TILT, 0, 0)):
        for s in (-1, 1): k.box(.075, .13, PH + .42, s * (PW / 2 + .045), .02, .13, "steel", .010); k.box(.020, .012, PH, s * (PW / 2 + .012), -.052, 0, "brass", .002, 1)
        k.box(PW + .16, .13, .075, 0, .02, PH / 2 + .045, "steel", .010); k.box(PW + .16, .16, .06, 0, .03, -PH / 2 - .034, "steel", .010)
        k.anchor("office_pane", R(0, 0, 180), w=PW, h=PH, tilt=TILT); g.quad([(PX - PW / 2, PY, PZ)] * 3, "glass") if False else None
    c, s_ = math.cos(math.radians(TILT)), math.sin(math.radians(TILT)); P = lambda x, z: (x, PY + z * s_ + .012, PZ + z * c); g.quad([P(PX - PW / 2, -PH / 2), P(PX + PW / 2, -PH / 2), P(PX + PW / 2, PH / 2), P(PX - PW / 2, PH / 2)], "glass")
    # ---- a light roof: a steel frame with oak laths, so the hall's light still falls in
    Z = F + 2.44; YF = -7.10
    for y in (Y0 + .06, YF): k.box(X1 - X0 + .12, .10, .17, 0, y, Z + .085, "steel", .008)
    for x in (X0 - .01, PX - PW / 2 - .045, X1 + .01): k.box(.09, YF - Y0, .17, x, (Y0 + YF) / 2, Z + .085, "steel", .008)
    m = int((X1 - X0) / .165); [k.box(.075, YF - Y0 - .1, .045, X0 + (i + .5) * (X1 - X0) / m, (Y0 + YF) / 2, Z + .195, "timber", .005, 1) for i in range(m)]
    with k.push(T(X0 + .02, Y1 + .03, F) @ R(-TILT, 0, 0)): k.box(.075, .10, 2.52, 0, 0, 1.24, "steel", .010)
    k.pipe([(X0 + .3, Y0 + .1, H - .1), (X0 + .3, YF, Z + .17)], .014, "raw", 8); k.pipe([(X1 - .3, Y0 + .1, H - .1), (X1 - .3, YF, Z + .17)], .014, "raw", 8)
    for x, y, p in ((-3.5, -8.7, 34), (-1.3, -8.7, 34), (-2.4, -10.2, 30), (1.6, -10.1, 34), (3.9, -10.1, 34)): k.cyl(.055, .13, x, y, Z + .10, "steel", 22, bevel=.006); k.cyl(.043, .008, x, y, Z + .034, "tube", 20); k.pipe([(x, y, Z + .16), (x, y, Z + .19)], .010, "steel", 6); k.light("SPOT", p, h["WARM"], .06, T(x, y, Z + .02), angle=92, blend=.8)
    # ---- the wall at the right: oak laths, inside and out
    for a, q in ((-90, -1), (90, 1)):
        with k.push(T(X1 + q * .035, (Y0 + Y1) / 2 - .06, F) @ R(0, 0, a)): h["slats"](k, Y1 - Y0 - .28, 2.20, .10)
    # ---- the console: shallow, so nothing stands between you and the glass
    EY = PY - 2.08; DY = EY + .56
    with k.push(T(PX, DY, F)):
        k.box(2.70, .38, .045, 0, 0, .722, "oak", .014, 3); k.box(2.60, .30, .05, 0, 0, .675, "steel", .008); k.box(2.70, .012, .012, 0, -.19, .700, "brass", .002, 1)
        for s in (-1, 1): k.box(.07, .26, .64, s * 1.12, 0, .33, "steel", .008); k.box(.12, .44, .03, s * 1.12, 0, .015, "steel", .006)
        k.box(2.18, .03, .30, 0, .10, .50, "slat", .006, 1)
        k.box(.40, .135, .016, 0, -.03, .753, "cream", .006); [k.box(.0245, .0225, .009, -.182 + b * .0303, -.074 + a_ * .0285, .765, "white" if (a_, b) not in ((0, 12), (3, 0)) else "orange", .003, 1) for a_ in range(4) for b in range(13)]
        with k.push(T(.40, -.03, .745)): k.cyl(.062, .022, 0, 0, .011, "steel", 26, bevel=.006); k.ball(.034, 0, 0, .030, "orange", 20, 12)      # a trackball
        with k.push(T(.92, .02, .745)): k.cyl(.075, .018, 0, 0, .009, "orange", 24, bevel=.005); k.pipe([(0, 0, .02), (.05, .03, .28), (-.10, -.02, .46)], .008, "steel", 8, .02); k.lathe([(.018, .07), (.03, .062), (.075, 0), (.079, 0)], -.13, -.03, .425, "orange", 24, rot=R(-12, -28, 0)); k.ball(.024, -.127, -.03, .435, "bulb", 12, 8); k.light("SPOT", 7, h["WARM"], .03, T(-.13, -.03, .42) @ R(-8, -18, 0), angle=120, blend=.8)
        with k.push(T(-.52, .03, .745) @ R(0, 0, 40)): h["mug"](k, "orange")
        with k.push(T(-.92, .0, .748) @ R(0, 0, 9)): k.box(.19, .26, .012, 0, 0, .006, "blue", .003, 1); k.box(.18, .25, .004, .004, 0, .014, "paper"); k.cyl(.004, .15, .03, .01, .020, "orange", 6, rot=R(90, 0, 25))
    # ---- the return desk along the laths: turn right in the chair and a computer of its own is in front of you, for whatever somebody asks
    with k.push(T(X1 - .32, DY - .46, F) @ R(0, 0, -90)):                    # local: -y is towards the chair, x runs from the hall to the brick
        k.box(1.34, .50, .045, 0, 0, .722, "oak", .014, 3); k.box(1.24, .42, .05, 0, 0, .675, "steel", .008); k.box(1.34, .012, .012, 0, -.25, .700, "brass", .002, 1)
        for s in (-1, 1): k.box(.07, .36, .64, s * .56, 0, .33, "steel", .008); k.box(.12, .48, .03, s * .56, 0, .015, "steel", .006)
        k.box(1.06, .03, .30, 0, .17, .50, "slat", .006, 1)
        with k.push(T(.04, -.03, 1.15) @ R(-8, 0, 0)):                       # a stout set in a cast housing, once the plotter of some bridge
            hw, hh, z0 = .70, .52, -.030; k.box(hw, .055, hh, 0, .030, z0, "enamel", .022, 3); k.box(hw - .05, .13, hh - .05, 0, .115, z0, "enamel", .030, 3); k.box(hw - .17, .10, hh - .17, 0, .215, z0, "steel", .030, 3, taper=.9)
            k.box(.60, .010, .39, 0, .001, 0, "dark", .004, 1); [k.box(.60, .016, .016, 0, -.004, s * .187, "brass", .005, 2) for s in (-1, 1)]; [k.box(.016, .016, .39, s * .292, -.004, 0, "brass", .005, 2) for s in (-1, 1)]; k.anchor("office_pc", T(0, -.006, 0) @ R(0, 0, 180), w=.56, h=.35)
            h["rivets"](k, [(s * .325, .002, z) for s in (-1, 1) for z in (-.265, -.13, 0, .10, .205)] + [(x, .002, .205) for x in (-.16, .16)], .008, "brass")
            for x, r_ in ((.235, .022), (.170, .016), (.120, .016)): k.lathe([(0, .026), (r_ * .85, .026), (r_, .020), (r_, 0)], x, .004, -.243, "brass", 20, rot=R(90)); k.box(.003, .003, r_ * .8, x, -.023, -.243 + r_ * .45, "dark")
            for i in range(9): k.box(.008, .004, .034, -.29 + .020 * i, .002, -.243, "dark", .001, 1)      # what it speaks through
            for i in range(7): k.box(.30, .010, .006, 0, .075 + .018 * i, .208, "dark")
            for s in (-1, 1): k.box(.022, .10, .10, s * (hw / 2 + .012), .10, -.06, "steel", .006, 1); k.cyl(.026, .030, s * (hw / 2 + .030), .10, -.03, "brass", 16, rot=R(0, 90), bevel=.004)
        for s in (-1, 1): k.box(.022, .07, .36, .04 + s * .362, .085, .930, "steel", .006, 1)
        k.box(.80, .26, .030, .04, .065, .760, "steel", .012, 2); k.box(.74, .10, .06, .04, .085, .790, "steel", .010, 2)
        with k.push(T(.04, .085, 1.392)):                                    # the call lamp: the page lights it when somebody asks. A small bell beside it
            k.lathe([(0, 0), (.044, 0), (.044, .010), (.034, .016), (.032, .030), (0, .030)], mat="brass", n=24); k.ball(.027, 0, 0, .052, "enamelin", 18, 12, (1, 1, 1.15)); [k.pipe([(cos_ * .034, sin_ * .034, .02), (cos_ * .036, sin_ * .036, .055), (cos_ * .022, sin_ * .022, .088), (0, 0, .095)], .0028, "brass", 5) for cos_, sin_ in ((math.cos(a_), math.sin(a_)) for a_ in (0, 1.571, 3.142, 4.712))]; k.anchor("office_pc_lamp", T(0, 0, .052) @ R(0, 0, 180), r=.031)
            k.lathe([(.040, 0), (.038, .010), (.026, .030), (.006, .038), (0, .038)], .15, 0, .010, "brass", 24); k.ball(.007, .15, 0, .050, "steel", 10, 8); k.cyl(.020, .014, .15, 0, .005, "steel", 14)
        k.box(.43, .160, .022, .02, -.155, .757, "steel", .008, 2); [k.cyl(.0118, .012, -.172 + b * .0318 + .008 * (a_ % 2), -.206 + a_ * .0330, .773, "cream" if (a_, b) not in ((0, 11), (3, 0)) else "orange", 12, bevel=.003) for a_ in range(4) for b in range(12)]
        with k.push(T(.53, -.10, .745) @ R(0, 0, -14)): k.box(.15, .21, .008, 0, 0, .004, "oak", .002, 1); k.box(.138, .19, .003, 0, -.004, .010, "paper"); k.box(.05, .014, .010, 0, .094, .013, "brass", .003, 1); k.cyl(.004, .14, .02, .0, .015, "blue", 6, rot=R(90, 0, 24))
        with k.push(T(-.55, -.06, .745) @ R(0, 0, 200)): h["mug"](k, "blue")
    block(X1 - .57, DY - 1.13, X1, DY + .21, F + 1.4, F - .3)
    block(PX - 1.36, DY - .20, PX + 1.36, DY + .20, F + .78, F - .3); k.box(3.3, 2.3, .016, PX, EY + .10, F + .008, "rug", .006, 1); k.box(3.0, 2.0, .018, PX, EY + .10, F + .010, "rug2", .006, 1)
    with k.push(T(PX, EY - .16, F)):                                      # the chair: a turned oak seat with leather on a brass foot
        k.lathe([(0, .02), (.24, .02), (.25, .035), (.10, .06), (.045, .09), (.040, .40), (.07, .43)], mat="brass", n=36); k.lathe([(0, .43), (.20, .43), (.215, .45), (.215, .475), (0, .48)], mat="oak", n=36); k.lathe([(.205, .475), (.215, .50), (.19, .535), (0, .545)], mat="leather", n=36)
        for a_ in range(-60, 61, 20): b = math.radians(a_ - 90); k.pipe([(math.cos(b) * .19, math.sin(b) * .19, .46), (math.cos(b) * .225, math.sin(b) * .225, .80)], .009, "brass", 6)
        ring = [(math.cos(math.radians(a_ - 90)) * .228, math.sin(math.radians(a_ - 90)) * .228, .815) for a_ in range(-68, 69, 8)]; k.pipe(ring, .024, "leather", 10)
    # ---- along the brick: drawers, the plan of the hall, a place to sit
    with k.push(T(2.55, Y0 + .30, F)):
        k.box(3.7, .50, .05, 0, 0, .80, "oak", .012); k.box(3.6, .44, .70, 0, .01, .42, "steel", .010)
        for i in range(4):
            for j in range(3): x = -1.34 + i * .893; z = .20 + j * .225; k.box(.86, .02, .205, x, .235, z, "oak", .006, 1); k.pipe([(x - .10, .262, z), (x + .10, .262, z)], .007, "brass", 8); [k.cyl(.005, .022, x + q * .09, .250, z, "brass", 6, rot=R(90)) for q in (-1, 1)]
        for x, s, w in ((-1.55, 3, .36), (1.52, 12, .42)):
            with k.push(T(x, 0, .825)): h["plant"](k, w, 13, .085, s, .24)
        with k.push(T(-.95, .0, .825)): [k.box(.045, .22, rnd.uniform(.22, .29), -.16 + .05 * i, 0, .13, m, .003, 1) for i, m in enumerate(("red", "paper", "blue", "cream", "enamel", "orange", "paper"))]
        with k.push(T(.55, .02, .825)): k.box(.40, .17, .24, 0, 0, .12, "oak", .02, 3); k.box(.35, .01, .19, 0, .088, .12, "dark", .004, 1); k.cyl(.060, .012, -.09, .094, .12, "steel", 28, rot=R(90)); k.cyl(.016, .02, .08, .098, .155, "brass", 14, rot=R(90)); k.cyl(.016, .02, .13, .098, .155, "brass", 14, rot=R(90)); k.box(.11, .012, .035, .105, .092, .09, "tube")      # a radio
        with k.push(T(1.02, .03, .825) @ R(0, 0, -20)): h["mug"](k, "enamel")
    block(PX - 2.05, Y0, X1, Y0 + .58, F + .85, F - .3)
    with k.push(T(2.55, Y0 + .02, F + 1.62) @ R(0, 0, 180)):              # the hall drawn as a plan: two rows of bays either side of one aisle
        k.box(2.7, .05, 1.06, 0, 0, 0, "oak", .010); k.box(2.56, .02, .92, 0, -.022, 0, "blue");
        def ln(x, z, w, t): k.fine = 6; k.box(w, .006, t, x, -.034, z, "paper"); k.fine = False      # thinner than one point of baked light otherwise, and then some of them stay black
        ln(0, .38, 2.3, .008); ln(0, -.38, 2.3, .008); ln(-1.15, 0, .008, .76); ln(1.15, 0, .008, .76)
        for i in range(6):
            x = -.80 + i * .33
            for s in (-1, 1): ln(x, s * .11, .27, .006); ln(x - .135, s * .245, .006, .27); [k.box(.040, .006, .030, x - .09 + .062 * j, -.034, s * .30, "orange" if (i, j, s) == (1, 2, 1) else "paper") for j in range(4)]
        ln(1.02, 0, .006, .5)
    k.light("AREA", 7, h["WARM"], .4, T(2.55, Y0 + .75, F + 2.36) @ R(-32, 0, 0))
    k.box(3.0, 2.2, .016, -2.0, -8.85, F + .008, "rug2", .006, 1); k.box(2.7, 1.9, .018, -2.0, -8.85, F + .010, "blue", .006, 1)
    # a spotting scope at the rail
    with k.push(T(-3.75, Y1 - .55, F)):
        top = (0, 0, 1.30); [k.pipe([(math.cos(a_) * .30, math.sin(a_) * .30, .01), top], .013, "oak", 8) for a_ in (math.radians(d) for d in (90, 210, 330))]; k.cyl(.035, .09, 0, 0, 1.33, "brass", 18, bevel=.006)
        with k.push(T(0, 0, 1.42) @ R(-98, 0, -14)): k.lathe([(0, -.24), (.020, -.24), (.024, -.20), (.024, -.12), (.034, -.11), (.034, .16), (.050, .20), (.052, .42), (.046, .42), (.044, .38), (0, .38)], mat="brass", n=28); k.lathe([(.036, -.05), (.040, -.05), (.040, .10), (.036, .10)], mat="leather", n=28)
    block(-4.0, Y1 - .85, -3.5, Y1 - .3, F + 1.4, F - .3)
    # ---- the stairs: three steps up to a landing in the window corner, then along the brick
    def tread(x, y, z, sx, sy): k.box(sx, sy, .042, x, y, z - .021, "oak", .008, 2)
    cx, cy = (SX0 + SX1) / 2, (SY0 + SY1) / 2; k.box(SX1 - SX0, SY1 - SY0, .05, cx, cy, LAND - .025, "oak", .008); [k.box(.05, SY1 - SY0, .16, x, cy, LAND - .13, "steel", .006, 1) for x in (SX0 + .03, SX1 - .03)]; [k.box(SX1 - SX0, .05, .16, cx, y, LAND - .13, "steel", .006, 1) for y in (SY0 + .03, SY1 - .03)]; [k.box(.07, .07, LAND - .05, x, y, (LAND - .05) / 2, "steel", .006, 1) for x in (SX0 + .04, SX1 - .04) for y in (SY0 + .04, SY1 - .04)]
    for i in range(3): tread(cx, FOOT - .27 * (i + .5), RISE * (i + 1), SX1 - SX0 - .08, .29)
    beam = lambda p, q, w=.022, d=.24: k.quad([p, q, (q[0], q[1], q[2] - d), (p[0], p[1], p[2] - d)], "steel")
    def string(a, b, d=.25, t=.03):                                       # a sloping steel plate the steps hang in
        a, b = Vector(a), Vector(b); m = (a + b) / 2; v = b - a; L = v.length; yaw = math.degrees(math.atan2(v.y, v.x)); pit = -math.degrees(math.asin(v.z / L)); k.box(L, t, d, *m, "steel", .004, 1, rot=R(0, 0, yaw) @ R(0, pit, 0))
    for x in (SX0 + .02, SX1 - .02): string((x, FOOT + .10, .02), (x, SY1 - .02, LAND - .03))
    n = 16; top = F - LAND
    for i in range(n - 1): tread(SX1 + TREAD * (i + .5), cy, LAND + RISE * (i + 1), TREAD + .02, SY1 - SY0 - .08)
    for y in (SY0 + .02, SY1 - .02): string((SX1 - .10, y, LAND - .10), (X0 + .06, y, F - .12))
    def slope(pts, solid=True):                                           # posts, wires and an oak hand rail along a line of floor points
        P_ = [Vector(p) for p in pts]; k.pipe([p + Vector((0, 0, .95)) for p in P_], .026, "oak", 12, .10)
        for a, b in zip(P_, P_[1:]):
            L = (b - a).length; m = max(1, round(L / 1.05)); [k.pipe([a + (b - a) * (i / m), a + (b - a) * (i / m) + Vector((0, 0, .94))], .014, "steel", 8) for i in range(m + 1)]; [k.pipe([a + Vector((0, 0, z)), b + Vector((0, 0, z))], .005, "raw", 5) for z in (.20, .38, .56, .74)]
    slope([(SX1 - .02, FOOT - .04, RISE * .4), (SX1 - .02, SY1, LAND)]); slope([(SX1, SY1 - .02, LAND), (X0, SY1 - .02, F)])
    ya, a, b = Y0 + .085, Vector((SX1 - .10, 0, LAND + .93)), Vector((X0 - .02, 0, F + .95)); k.pipe([(a.x - .25, Y0, a.z), (a.x - .25, ya, a.z), (a.x, ya, a.z), (b.x, ya, b.z), (b.x + .42, ya, b.z), (b.x + .42, Y0, b.z)], .022, "oak", 12, .07)      # the rail on the brick: both ends turn into the wall, and it hangs on brackets
    for p in [a + Vector((-.12, 0, 0))] + [a.lerp(b, t) for t in (.12, .37, .63, .88)] + [b + Vector((.28, 0, 0))]: k.cyl(.034, .010, p.x, Y0 + .005, p.z - .085, "brass", 18, rot=R(90), bevel=.003); k.pipe([(p.x, Y0, p.z - .085), (p.x, ya, p.z - .085), (p.x, ya, p.z - .018)], .0075, "brass", 8, .04)
    block(SX1 - .04, SY1, SX1 + .04, FOOT, 1.8, 0); block(SX1, SY1 - .04, X0, SY1 + .04, F + 1.1, 0); block(X0 - .28, SY0, X0 - .18, SY1, F - .45, 0)
    # under the stairs: the things that never found a place
    for x, sx, sz, m in ((-5.35, .62, .46, "oak"), (-6.05, .56, .40, "hull"), (-6.72, .50, .34, "oak")):
        with k.push(T(x, -10.42, 0) @ R(0, 0, rnd.uniform(-7, 7))): h["crate"](k, sx, .52, sz, m)
    with k.push(T(-5.35, -10.42, .46) @ R(0, 0, 11)): h["crate"](k, .50, .42, .36, "hull")
    with k.push(T(-5.12, -9.60, 0)): h["plant"](k, 1.15, 16, .19, 44, .45)
    k.solid(.45, .45, -5.12, -9.60, 1); [k.light("AREA", 5, h["WARM"], .5, T(x, -10.3, 1.0 + (x + 8.85) * .60) @ R(0, 0, 0)) for x in (-5.6, -6.8)]
    block(SX0, Y0 - .30, OX0, Y0 + .02, F + 2.2, 1.75); block(OX1, Y0 - .30, X1, Y0 + .02, F + 2.2, 1.75)                       # the brick, for people upstairs: the wall's own solid stops at 3 m and has the way to the break room in it
    # ---- what the app needs to know
    k.anchor("office", T(0, 0, F), floor=F, box=[X0, Y0, X1, Y1], stairs=[SX0, SX1, SY0, SY1, LAND, FOOT, X0], look=[-1.75, -8.02], seat=[PX, EY], open=[-4.2, .3], up=up)
    return k, g

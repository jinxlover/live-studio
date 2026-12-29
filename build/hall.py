"""Builds and bakes the studio hall. Run: blender -b --factory-startup --python-exit-code 1 --python hall.py -- OUT_FOLDER [size] [samples] [preview]
Blender x = across, y = down the hall, z = up. The app turns that into three.js axes (x, z, -y)."""
import bpy, sys, os, math, random, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Mod, T, R
from office import office
from loft import loft, OX0, OX1, OZ0, OZ1
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; OUT = os.path.abspath(A[0]); SIZE = int(A[1]) if len(A) > 1 else 1024; SAMPLES = int(A[2]) if len(A) > 2 else 64; PREVIEW = len(A) > 3
os.makedirs(OUT, exist_ok=True); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; rnd = random.Random(7)
W, H, SEG, FRONT, END = 10.0, 7.2, 9.0, 11.0, 7.0      # half width, height, module lengths

WARM, SUN, SKY = (1.0, .74, .48), (1.0, .86, .70), (.66, .78, 1.0)
#            colour (linear-ish), rough, metal, metres per texture tile
MATS = dict(concrete=((.40, .375, .335), .3, 0, 4.0), brick=((.62, .54, .45), .9, 0, 2.0), plaster=((.70, .66, .58), .85, 0, 3.0), steel=((.040, .044, .050), .45, .3, 1.5), green=((.040, .044, .050), .45, .3, 1.5),
  raw=((.62, .61, .58), .34, .9, 1.2), oak=((.42, .245, .115), .5, 0, 1.2), floorwood=((.36, .205, .10), .45, 0, 2.0), timber=((.40, .26, .145), .7, 0, 1.6), board=((.40, .26, .145), .7, 0, 2.2), slat=((.40, .235, .115), .5, 0, 1.4), hull=((.50, .19, .055), .7, .1, 1.6), white=((.74, .71, .65), .5, 0, 1.5),
  dark=((.022, .023, .025), .5, 0, .8), cream=((.72, .67, .57), .45, 0, .8), felt=((.16, .175, .165), .95, 0, .5), mat=((.055, .058, .062), .9, 0, .35), leather=((.27, .115, .05), .45, 0, .8), brass=((.62, .40, .16), .3, 1, .6),
  enamel=((.045, .12, .105), .25, 0, 1), enamelin=((.9, .86, .76), .4, 0, 1), leaf=((.07, .20, .05), .5, 0, .4), leaf2=((.12, .24, .07), .5, 0, .4), clay=((.50, .23, .13), .85, 0, .5), soil=((.05, .035, .025), 1, 0, .3), rubber=((.03, .03, .03), .9, 0, .5),
  hazard=((.60, .40, .05), .6, 0, .8), rug=((.34, .11, .06), 1, 0, .5), rug2=((.60, .52, .40), 1, 0, .5), paper=((.78, .75, .66), .9, 0, .3), orange=((.66, .20, .03), .45, 0, 1), red=((.45, .05, .03), .5, 0, 1), blue=((.06, .16, .27), .5, 0, 1),
  denim=((.050, .085, .150), .95, 0, .5), moss=((.095, .115, .050), .95, 0, .5), ochre=((.44, .25, .06), .95, 0, .5), wine=((.17, .030, .028), .5, 0, .8),
  wood=((.42, .24, .115), .5, 0, .9), walnut=((.125, .068, .038), .5, 0, .9), smoke=((.115, .078, .050), .7, 0, 2.2), tawny=((.40, .275, .185), .9, 0, 2.0), night=((.022, .040, .054), 1, 0, .5), rust=((.11, .035, .014), .9, 0, 1), oxide=((.40, .105, .022), .5, 0, 1),
  walnut2=((.21, .125, .07), .5, 0, .9), wood2=((.50, .30, .16), .5, 0, .9), steel2=((.10, .10, .105), .45, 0, 1.5))
GLOW = dict(bulb=(WARM, 30), led_L=((.9, .6, .3), 3), led_R=((.9, .6, .3), 3), tube=((1, .85, .65), 9), ember=((1, .30, .05), 5), strip=((1, .62, .30), 5))
def material(n):
    m = bpy.data.materials.get(n)
    if m: return m
    m = bpy.data.materials.new(n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    if n in GLOW: c, e = GLOW[n]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = e
    else: c, r, me, _ = MATS[n]; b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = 0 if me < .7 else .0; m.diffuse_color = (*c, 1)
    return m
SCALE = {k: v[3] for k, v in MATS.items()}

# ------------------------------------------------------------------ props
def plant(k, h=1.1, leaves=16, pot=.2, seed=1, wide=.55, potted=True):
    r = random.Random(seed); lf = "leaf" if seed % 2 else "leaf2"; potted and k.lathe([(0, 0), (pot * .72, 0), (pot, pot * 1.7), (pot * 1.08, pot * 1.7), (pot * 1.08, pot * 1.95), (pot * .95, pot * 1.95), (pot * .92, pot * 1.75), (0, pot * 1.75)], mat=("clay", "white", "steel")[seed % 3], n=22); potted and k.cyl(pot * .9, .02, 0, 0, pot * 1.76, "soil", 18)
    for i in range(leaves):
        a = i * 2.399 + r.uniform(-.3, .3); up = r.uniform(.45, 1) * h; out = wide * r.uniform(.45, 1) * (1.2 - .5 * up / h); base = Vector((math.cos(a) * pot * .25, math.sin(a) * pot * .25, pot * 1.75)); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)); w = r.uniform(.07, .12) * (h / 1.1)
        P = lambda t: base + d * out * t ** 1.5 + Vector((0, 0, up * (1.55 * t - .72 * t * t * t))); k.pipe([P(0), P(.2), P(.42)], .006 + .003 * h, lf, 5)
        ts = [.38, .5, .64, .78, .9, 1]; ww = [.25, .8, 1, .85, .5, .02]
        for (t0, w0), (t1, w1) in zip(zip(ts, ww), list(zip(ts, ww))[1:]):
            dip = Vector((0, 0, .02))
            for sg in (-1, 1):
                q = [P(t0) - dip, P(t0) + s * sg * w * w0, P(t1) + s * sg * w * w1, P(t1) - dip]; k.quad(q if sg < 0 else q[::-1], lf, True)
def mug(k, mat="cream"): k.lathe([(0, 0), (.036, 0), (.04, .005), (.04, .09), (.036, .09), (.034, .012), (0, .012)], mat=mat, n=18); k.pipe([(.038, 0, .072), (.066, 0, .066), (.066, 0, .032), (.038, 0, .022)], .006, mat, 7, .02)
def crate(k, sx=.6, sy=.5, sz=.45, mat="oak"):
    k.box(sx - .04, sy - .04, sz - .02, 0, 0, sz / 2, mat, .004, 1)
    for z in (.05, sz - .05): 
        for y in (-sy / 2, sy / 2): k.box(sx, .025, .08, 0, y, z, mat, .004, 1)
        for x in (-sx / 2, sx / 2): k.box(.025, sy, .08, x, 0, z, mat, .004, 1)
def rivets(k, pts, r=.011, mat="raw"):
    for p in pts: k.ball(r, *p, mat, 6, 4)
def lamp_dome(k, drop, power=95, r=.34):
    k.lathe([(.035, .30), (.05, .29), (.06, .22), (.12, .19), (.24, .13), (r, .015), (r + .012, 0)], mat="enamel", n=36); k.lathe([(r + .012, 0), (r, .008), (.23, .118), (.11, .175), (0, .185)], mat="enamelin", n=36)
    k.ball(.058, 0, 0, .075, "bulb", 16, 10); k.cyl(.03, .07, 0, 0, .15, "brass", 14); k.pipe([(0, 0, .29), (0, 0, drop)], .008, "rubber", 6); k.cyl(.055, .05, 0, 0, drop - .02, "steel", 14)
    k.light("SPOT", power, WARM, .10, T(0, 0, .04), angle=150, blend=.7); k.anchor("lamp", r=r)
def slot(k, x0, x1, y, power, H=H):
    """A line of light let into the ceiling between two joists: nothing hangs, only a thin steel lip shows."""
    c, L = (x0 + x1) / 2, abs(x1 - x0); k.box(L, .13, .012, c, y, H - .028, "tube"); [k.box(L + .05, .022, .035, c, y + q * .076, H - .032, "steel", .004) for q in (-1, 1)]; [k.box(.022, .17, .035, x, y, H - .032, "steel", .004) for x in (x0, x1)]
    k.light("AREA", power, WARM, L, T(c, y, H - .06), size_y=.16, spread=105)
def downlight(k, x, y, power=260, angle=62, H=H):
    """A small round light set flush in the ceiling boards."""
    k.lathe([(.088, -.030), (.112, -.034), (.112, -.018), (.088, -.018)], x, y, H, "steel", 28); k.cyl(.090, .010, x, y, H - .024, "tube", 24); k.light("SPOT", power, WARM, .10, T(x, y, H - .06), angle=angle, blend=.75)
def display(k, w, h, name, **more):
    """A screen facing local -y, centred on the origin."""
    k.box(w + .06, .045, h + .06, 0, .024, 0, "dark", .012); k.box(w * .5, .06, h * .5, 0, .06, 0, "dark", .02); k.anchor(name, T(0, -.0025, 0) @ R(0, 0, 180), w=w, h=h, **more)
def desk(k, side, seed):
    """One work spot on its own mat. Its own module, so a bay has exactly as many as it has workers."""
    r = random.Random(seed); k.box(1.98, 2.25, .022, 0, -.42, .011, "mat", .008, 2); k.box(1.98, .02, .006, 0, -1.53, .022, "led_" + side)
    k.box(1.74, .80, .04, 0, 0, .75, "oak", .012, 3)
    for x in (-.78, .78): k.box(.05, .66, .05, x, 0, .70, "steel", .008); k.box(.05, .70, .05, x, 0, .047, "steel", .008); [k.box(.05, .05, .66, x, y, .37, "steel", .008) for y in (-.30, .30)]
    k.box(1.52, .03, .30, 0, .33, .56, "white", .008)
    k.cyl(.026, 1.05, 0, .33, 1.27, "steel", 14); k.box(.30, .10, .30, 0, .345, 1.70, "steel", .02); k.cyl(.09, .02, 0, .33, .78, "steel", 24, bevel=.005)
    with k.push(T(0, .28, 1.74) @ R(-6, 0, 0)): display(k, 1.40, .7875, "desk_screen", side=side); k.box(1.46, .03, .022, 0, .02, .437, "steel", .006); k.anchor("terminal", T(0, -.004, .437) @ R(0, 0, 180), w=1.40, h=.026, side=side)
    k.box(.46, .165, .016, 0, -.16, .779, "cream", .006); [k.box(.0275, .0255, .010, -.212 + b * .0327, -.222 + a * .0325, .791, "white" if (a, b) not in ((0, 13), (4, 0)) else "orange", .003, 1) for a in range(5) for b in range(14)]
    k.box(.064, .105, .028, .36, -.16, .785, "white", .013); k.box(.86, .34, .003, .08, -.16, .7715, "felt")
    with k.push(T(.66, .04, .70) ): k.box(.19, .46, .43, 0, 0, -.30, "dark", .015); k.box(.010, .012, .34, -.05, -.232, -.30, "led_" + side)
    with k.push(T(-.70, .20, .77)):                       # the desk lamp: a pool of warm light
        k.cyl(.075, .018, 0, 0, .009, "orange", 24, bevel=.005); k.pipe([(0, 0, .02), (-.05, .02, .30), (.10, -.05, .52)], .008, "steel", 8, .02); k.lathe([(.018, .07), (.03, .062), (.075, 0), (.079, 0)], .13, -.075, .485, "orange", 24, rot=R(-22, 28, 0)); k.ball(.024, .125, -.072, .495, "bulb", 12, 8); k.light("SPOT", 9, WARM, .03, T(.13, -.075, .48) @ R(-16, 20, 0), angle=125, blend=.8)
    with k.push(T(-.47 + r.uniform(-.03, .03), -.20, .77) @ R(0, 0, r.uniform(0, 360))): mug(k, r.choice(["orange", "enamel", "red"]))
    with k.push(T(.70, .24, .77)): plant(k, .26, 9, .05, seed, .14)
    with k.push(T(.52, .20, .77) @ R(0, 0, 12)): [k.box(.17, .24, .018, 0, 0, .012 + j * .022, ("blue", "paper", "red")[j], .003, 1, rot=R(0, 0, 7 * j - 6)) for j in range(3)]
    with k.push(T(.56, -.24, .772) @ R(0, 0, -11)): k.box(.17, .24, .004, 0, 0, 0, "paper"); k.cyl(.004, .14, .02, .02, .006, "orange", 6, rot=R(90, 0, 30))
    k.solid(1.78, .95, 0, .05, 1.6); k.anchor("seat", T(0, -.72, 0), side=side); k.anchor("stand", T(0, -1.62, 0), side=side)
def bench(k, side):
    """The test bench: standing height, bright, with gauges, a vice and its own screen."""
    k.box(2.3, 1.7, .02, 0, -.42, .010, "mat", .008); k.box(2.0, .74, .06, 0, 0, .98, "oak", .012); k.box(1.86, .60, .04, 0, 0, .28, "steel", .006)
    for x in (-.92, .92): [k.box(.06, .06, .95, x, y, .475, "orange", .010) for y in (-.28, .28)]
    k.box(2.0, .04, 1.16, 0, .36, 1.60, "white", .012); [k.cyl(.004, .003, -.95 + .1 * a, .338, 1.12 + .1 * b, "dark", 6, rot=R(90)) for a in range(20) for b in range(11) if not (-.86 < -.95 + .1 * a < .42 and 1.25 < 1.12 + .1 * b < 1.95)]
    with k.push(T(-.24, .30, 1.62)): display(k, 1.10, .61875, "bench_screen", side=side)
    for j, z in enumerate((1.86, 1.62, 1.38)): k.cyl(.090, .05, .70, .32, z, "brass", 28, rot=R(90), bevel=.010); k.cyl(.075, .052, .70, .319, z, "paper", 28, rot=R(90)); k.box(.007, .004, .06, .70 + .012, .289, z + .012, "red", rot=R(0, 35 + 40 * j, 0))
    with k.push(T(.60, -.14, 1.01)): k.box(.16, .24, .06, 0, 0, .03, "blue", .01); k.box(.16, .05, .12, 0, -.06, .11, "blue", .008); k.box(.16, .05, .12, 0, .05, .11, "blue", .008); k.cyl(.012, .26, 0, -.16, .10, "raw", 8, rot=R(90)); k.cyl(.007, .2, 0, -.27, .10, "raw", 8, rot=R(0, 90))
    with k.push(T(-.62, -.02, 1.01)): k.box(.36, .26, .13, 0, 0, .065, "cream", .012); [k.cyl(.016, .02, -.1 + .065 * j, -.135, .05, "dark", 10, rot=R(90)) for j in range(4)]; k.box(.18, .006, .035, 0, -.132, .1, "led_" + side)
    with k.push(T(.1, .0, .305)): crate(k, .5, .4, .3)
    k.box(1.9, .10, .05, 0, .20, 2.30, "steel", .01); k.box(1.8, .06, .02, 0, .20, 2.268, "tube"); k.light("AREA", 16, WARM, .5, T(0, .16, 2.24)); [k.box(.04, .04, 1.25, s * .9, .37, 1.7, "steel", .006) for s in (-1, 1)]; [k.box(.04, .2, .04, s * .9, .28, 2.30, "steel", .006) for s in (-1, 1)]
    k.anchor("label", T(0, .155, 2.41) @ R(0, 0, 180), w=1.1, h=.17, side=side); k.box(1.16, .03, .22, 0, .175, 2.41, "steel", .008); k.solid(2.02, .8, 0, 0, 2.0); k.anchor("bench", T(0, -.76, 0), side=side)
def planboard(k, side):
    """The bay's plan: which steps are done, which one is on now."""
    k.box(1.98, .05, 1.40, 0, .03, 1.62, "oak", .014, 3); k.anchor("plan_screen", T(0, -.001, 1.62) @ R(0, 0, 180), w=1.86, h=1.28, side=side); [k.box(.05, .05, 1.0, s * .80, .06, .5, "steel", .008) for s in (-1, 1)]; [k.box(.05, .60, .05, s * .80, .06, .025, "steel", .008) for s in (-1, 1)]; k.box(1.6, .06, .03, 0, -.01, .90, "steel", .006); [k.cyl(.010, .11, -.5 + .09 * j, -.025, .925, ("red", "blue", "dark", "orange")[j], 8, rot=R(0, 90)) for j in range(4)]; k.solid(2.0, .3, 0, .05, 2)
def plinth(k, side):
    k.lathe([(0, .02), (.80, .02), (.80, .06), (.70, .09), (.70, .46), (.74, .48), (.74, .52), (0, .52)], mat="white", n=56); k.lathe([(.745, .485), (.752, .49), (.752, .51), (.745, .515)], mat="led_" + side, n=56); k.cyl(.66, .012, 0, 0, .525, "oak", 48); k.solid(1.4, 1.4, 0, 0, 1.6); k.anchor("plinth", T(0, 0, .532), side=side); k.light("SPOT", 60, WARM, .12, T(0, 0, 3.3), angle=52, blend=.7)
def planter(k, L, seed):
    """Low shelf with plants on top: it makes each bay a room without hiding anything."""
    r = random.Random(seed); n = max(2, round(L / 1.1)); c = L / n
    k.box(L, .36, .035, 0, 0, .10, "oak", .004, 1); k.box(L, .36, .035, 0, 0, .56, "oak", .004, 1); [k.box(.035, .36, .92, -L / 2 + c * i, 0, .55, "oak", .004, 1) for i in range(n + 1)]; k.box(L, .36, .03, 0, 0, .84, "oak", .004, 1); [k.box(L, .03, .22, 0, s * .175, .96, "oak", .004, 1) for s in (-1, 1)]; [k.box(.03, .36, .22, s * (L / 2 - .015), 0, .96, "oak", .004, 1) for s in (-1, 1)]; k.box(L - .06, .32, .02, 0, 0, 1.02, "soil")
    for i in range(n):
        x0 = -L / 2 + c * i + .06
        for z in (.12, .58):
            x = x0
            while x < x0 + c - .26:
                t = r.random(); q = r.uniform(.14, .26)
                with k.push(T(x + q / 2, 0, z)):
                    if t < .55: [k.box(.03, .22, r.uniform(.17, .235), -q / 2 + .02 + .034 * b, 0, .118, r.choice(["red", "paper", "blue", "cream", "orange", "enamel"]), .002, 1) for b in range(int(q / .036))]
                    elif t < .75: k.cyl(q * .40, .20, 0, 0, .10, r.choice(["orange", "cream", "raw", "blue"]), 18, bevel=.01)
                    else: crate(k, q, .28, .19, "oak")
                x += q + r.uniform(.03, .14)
        with k.push(T(-L / 2 + c * (i + .5), 0, .72)): plant(k, r.uniform(.55, .95), 15, .17, seed * 7 + i, .42, False)
    k.solid(L, .4, 0, 0, 1.2)
def shelf(k, seed, w=1.7, h=2.3):
    r = random.Random(seed)
    for x in (-w / 2, w / 2): [k.box(.045, .045, h, x, y, h / 2, "steel", .004, 1) for y in (-.2, .2)]
    for j in range(4):
        z = .16 + j * (h - .3) / 3; k.box(w, .46, .03, 0, 0, z, "oak", .004, 1); x = -w / 2 + .12
        while x < w / 2 - .22:
            t = r.random(); s = r.uniform(.16, .36)
            with k.push(T(x + s / 2, r.uniform(-.03, .03), z + .015) @ R(0, 0, r.uniform(-6, 6))):
                if t < .4: crate(k, s, .32, r.uniform(.16, .34), r.choice(["oak", "hull", "oak"]))
                elif t < .6: k.cyl(s * .36, .26, 0, 0, .13, r.choice(["orange", "cream", "raw", "enamel"]), 20, bevel=.01)
                elif t < .8: [k.box(.035, .24, .27, -s / 2 + .04 + .042 * q, 0, .135, r.choice(["red", "paper", "enamel", "oak", "dark"]), .003, 1) for q in range(int(s / .045))]
                else: k.lathe([(0, 0), (.07, 0), (.10, .08), (.05, .20), (.05, .25), (0, .25)], mat="hull", n=16)
            x += s + r.uniform(.03, .12)
    k.solid(w + .06, .5, 0, 0, h)
def ibeam(k, L, x, y, z, along="x", h=.36, w=.20, mat="green"):
    rot = R(0, 0, 0 if along == "x" else 90)
    with k.push(T(x, y, z) @ rot): k.box(L, .022, h, 0, 0, 0, mat); k.box(L, w, .026, 0, 0, h / 2, mat, .003, 1); k.box(L, w, .026, 0, 0, -h / 2, mat, .003, 1)
GATE, GATEH, REST, RW, RH = 1.8, 2.7, 8.8, 7.2, 3.5              # the opening to the break room, and the room: depth, half width, height
SKYW = 1.9                                                       # half width of the skylight over the aisle
def truss(k, y):
    ibeam(k, 2 * W, 0, y, H - .62, h=.42, w=.24, mat="steel")
    for s in (-1, 1):
        k.pipe([(s * W, y, H - 1.0), (s * 3.2, y, H - 1.62), (0, y, H - 1.62)], .022, "steel", 8); [k.pipe([(s * 3.2, y, H - 1.62), (s * 3.2, y, H - .8)], .030, "steel", 8)]
def windows(k, y0, y1, glass):
    n = round((y1 - y0) / 1.5); st = (y1 - y0) / n; k.box(.34, y1 - y0, .62, -W - .17, (y0 + y1) / 2, .31, "brick"); k.box(.62, y1 - y0, .06, -W - .02, (y0 + y1) / 2, .65, "oak", .014, 3); k.box(.30, y1 - y0, H - 6.15, -W - .15, (y0 + y1) / 2, (H + 6.15) / 2, "white")
    for i in range(n + 1): big = i % 3 == 0; k.box(.20 if big else .07, .12 if big else .045, 5.5, -W - .10, y0 + i * st, 3.42, "steel", .006, 1)
    for z in (2.03, 3.40, 4.77): k.box(.06, y1 - y0, .04, -W - .10, (y0 + y1) / 2, z, "steel", .004, 1)
    for i in range(n):
        for j in range(4): glass.quad([(-W - .10, y0 + (i + 1) * st, .68 + 1.3675 * j), (-W - .10, y0 + i * st, .68 + 1.3675 * j), (-W - .10, y0 + i * st, .68 + 1.3675 * (j + 1)), (-W - .10, y0 + (i + 1) * st, .68 + 1.3675 * (j + 1))], "glass")
def rightwall(k, y0, y1): k.box(.3, y1 - y0, H, W + .15, (y0 + y1) / 2, H / 2, "brick"); k.box(.04, y1 - y0, .16, W - .02, (y0 + y1) / 2, .08, "oak", .006)
def slats(k, w, h, z0=.16):
    """Upright oak slats on a dark backing, front face at y = 0, looking towards -y."""
    k.box(w, .03, h, 0, .05, z0 + h / 2, "dark"); n = int(w / .105); [k.box(.056, .045, h, -w / 2 + (i + .5) * w / n, .012, z0 + h / 2, "slat", .006, 1) for i in range(n)]; k.box(w + .06, .09, .05, 0, .02, z0 + h + .025, "oak", .008); k.box(w + .06, .09, .05, 0, .02, z0 - .025, "oak", .008)
def shell(k, y0, y1, glass=None, wood=False):
    L, c = y1 - y0, (y0 + y1) / 2; xs = [-W, -7, -3.5, 0, 3.5, 7, W]; ny = max(2, int(L / 1.5))
    for a, b in zip(xs, xs[1:]):
        for j in range(ny): y, q = y0 + L * j / ny, y0 + L * (j + 1) / ny; k.quad([(a, y, 0), (b, y, 0), (b, q, 0), (a, q, 0)], "floorwood" if wood and abs((a + b) / 2) > 3.4 else "concrete")
    k.box(2 * W + .6, L, .1, 0, c, -.052, "dark"); rightwall(k, y0, y1); glass and windows(k, y0, y1, glass)
    for s in (-1, 1):                                            # honey boards on joists, open to the sky over the aisle
        k.quad([(s * SKYW, y0, H - .02), (s * SKYW, y1, H - .02), (s * W, y1, H - .02), (s * W, y0, H - .02)][::s], "board"); k.box(W - SKYW + .3, L, .06, s * (W + SKYW + .3) / 2, c, H + .04, "dark")
        k.box(.08, L, .95, s * SKYW, c, H + .30, "white", .006, 1); k.box(.12, L, .10, s * SKYW, c, H - .20, "oak", .01)
    m = round(L / 1.125); [k.box(W - SKYW, .10, .24, s * (W + SKYW) / 2, y0 + (i + .5) * L / m, H - .14, "timber", .006, 1) for i in range(m) for s in (-1, 1)]
    m = round(L / 1.5); [k.box(2 * SKYW, .06, .10, 0, y0 + i * L / m, H + .72, "steel", .004, 1) for i in range(m + 1)]; k.box(.05, L, .08, 0, c, H + .72, "steel", .004, 1)
    if glass: glass.quad([(-SKYW, y1, H + .74), (-SKYW, y0, H + .74), (SKYW, y0, H + .74), (SKYW, y1, H + .74)], "glass")
    m = round(L / 1.125); [slot(k, s * 3.0, s * 9.45, y0 + i * L / m, 62) for i in range(1, m, 2) for s in (-1, 1)]
    # services, kept tidy: one round duct, one cable tray
    k.cyl(.26, L, 6.3, c, H - 1.02, "white", 32, rot=R(90)); [k.cyl(.272, .035, 6.3, y0 + .5 + i, H - 1.02, "white", 32, rot=R(90)) for i in range(int(L))]
    k.box(.30, L, .015, -6.3, c, H - 1.02, "steel"); [k.box(.015, L, .06, -6.3 + q, c, H - .99, "steel") for q in (-.15, .15)]; [k.pipe([(-6.4 + .05 * j, y0, H - .99), (-6.4 + .05 * j, y1, H - .99)], .015, ("rubber", "orange", "rubber", "blue")[j], 6) for j in range(4)]

def bay(k, side):
    """One project's room. Local frame: the aisle is at -y, the desks look at +y, x runs along the hall (0 = middle)."""
    near = -1 if side == "L" else 1; led = "led_" + side           # near = the side you reach first, coming from the door
    k.box(8.5, .035, .010, 0, .06, .004, led); [k.box(.035, 6.2, .010, s * 4.235, 3.14, .004, led) for s in (-1, 1)]   # a line of light round the room
    # gateway with the project's name
    for s in (-1, 1): k.box(.13, .13, 3.62, s * 4.235, .12, 1.81, "steel", .012); k.box(.26, .26, .02, s * 4.235, .12, .01, "steel", .004)
    k.box(8.6, .16, .16, 0, .12, 3.62, "steel", .012); k.box(5.5, .13, .74, 0, .12, 3.10, "steel", .02); [k.box(.05, .05, .2, s * 2.3, .12, 3.5, "steel") for s in (-1, 1)]; [k.anchor("sign", T(0, .12 + q * .067, 3.10) @ R(0, 0, 180 if q < 0 else 0), side=side, w=5.36, h=.62) for q in (-1, 1)]
    k.box(.10, 1.55, .56, near * 4.235, -.76, 3.26, "steel", .014); k.box(.05, 1.6, .05, near * 4.235, -.74, 3.60, "steel", .008); [k.anchor("blade", T(near * 4.235 + q * .052, -.76, 3.26) @ R(0, 0, -90 * q), side=side, w=1.46, h=.48) for q in (-1, 1)]
    # the row of desks goes here (the app sets down as many as there are workers) under one long light
    k.anchor("desk_row", T(0, 4.75, 0), side=side)
    # the project's own big screen
    if side == "L":
        for x in (-1.98, 1.98): k.box(.12, .12, 4.90, x, 6.18, 2.45, "steel", .01); k.box(.30, .30, .02, x, 6.18, .01, "steel", .004)
        k.box(4.1, .10, .10, 0, 6.18, 2.77, "steel", .01); k.box(4.1, .10, .10, 0, 6.18, 4.91, "steel", .01)
        with k.push(T(0, 6.10, 3.85) @ R(-4, 0, 0)): display(k, 3.6, 2.025, "bay_screen", side=side)
        k.solid(4.3, .3, 0, 6.2, 5.0)
    else:
        with k.push(T(0, 6.36, 0)): slats(k, 8.2, 5.35)
        with k.push(T(0, 6.27, 3.85) @ R(-3, 0, 0)): display(k, 3.6, 2.025, "bay_screen", side=side)
        for j, x in enumerate((-3.0, 3.0)):
            with k.push(T(x, 6.31, 3.85)): k.box(1.60, .05, .93, 0, 0, 0, "oak", .012); k.anchor("poster", T(0, -.027, 0) @ R(0, 0, 180), w=1.5, h=.84375, side="R", i=j)
    with k.push(T(near * -3.72, 1.95, 0) @ R(0, 0, 90 * near)): bench(k, side)
    with k.push(T(near * 3.25, 1.05, 0)): plinth(k, side)
    with k.push(T(near * 3.85, 3.05, 0) @ R(0, 0, near * -62)): planboard(k, side)
    with k.push(T(-4.47, 4.75, 0) @ R(0, 0, 90)): planter(k, 2.9, 3 if side == "L" else 4)
    for x, y, h, q in ((3.95, 6.0, 1.9, 5), (-3.85, 5.98 if side == "R" else 6.05, 1.55, 14)):
        with k.push(T(x, y, 0)): plant(k, h, 20, .24, q + (side == "R"), .72); k.solid(.5, .5, 0, 0, 1)

def segment():
    k, g = Mod("seg"), Mod("seg_glass"); shell(k, 0, SEG, g, True)
    for y in (0, SEG / 2): truss(k, y)
    k.box(.30, .30, H, W - .13, 0, H / 2, "steel", .01)
    with k.push(T(-3.5, SEG / 2, 0) @ R(0, 0, 90)): bay(k, "L")
    with k.push(T(3.5, SEG / 2, 0) @ R(0, 0, -90)): bay(k, "R")
    return k, g

def sofa(k, w=2.3, n=3):
    k.box(w, .92, .20, 0, 0, .24, "leather", .05, 3); k.box(w, .22, .62, 0, .40, .56, "leather", .08, 3); [k.box(.24, .94, .42, s * (w / 2 - .05), 0, .44, "leather", .08, 3) for s in (-1, 1)]; c = (w - .5) / n
    for i in range(n): x = -w / 2 + .25 + c * (i + .5); k.box(c - .015, .66, .17, x, -.08, .41, "leather", .055, 3); k.box(c - .03, .16, .42, x, .27, .70, "leather", .06, 3, rot=R(-10)); k.anchor("sofa", T(x, -.12, 0) @ R(0, 0, 180))
    [k.cyl(.025, .14, x, y, .07, "brass", 10) for x in (-w / 2 + .1, w / 2 - .1) for y in (-.36, .36)]; k.solid(w + .1, 1.0, 0, 0, .9)
def front():
    k, g = Mod("front"), Mod("front_glass"); shell(k, -FRONT, 0, g); [truss(k, y) for y in (-FRONT / 2,)]
    k.box(.30, .30, H, W - .13, -FRONT / 2, H / 2, "steel", .01)
    k.box(.325, .325, H - 1.3, W - .13, 0, (H - 1.3) / 2, "steel", .01)          # around the first section's column, whose own light was worked out with a neighbour's shelf beside it
    wall = lambda x0, x1, z0, z1: k.box(x1 - x0, .3, z1 - z0, (x0 + x1) / 2, -FRONT - .15, (z0 + z1) / 2, "brick"); E = W + .3
    wall(-E, -GATE, 0, GATEH); wall(GATE, E, 0, GATEH); wall(-E, E, GATEH, OZ0); wall(-E, OX0, OZ0, OZ1); wall(OX1, E, OZ0, OZ1); wall(-E, E, OZ1, H + 1)      # one way through at the bottom to the break room, one upstairs from the office to the loft
    [k.solid(W - GATE, .3, q * (W + GATE) / 2, -FRONT - .15, 3) for q in (-1, 1)]
    with k.push(T(0, -FRONT, 0)):                               # the old hangar door, rolled up for good
        [k.box(.20, .42, GATEH + .1, q * (GATE + .02), -.12, GATEH / 2, "steel", .012) for q in (-1, 1)]
        for q in (-1, 1):
            for f in (.0925, -.3325):                            # stripes on the front and back of each post, up to hip height
                for i in range(6): z = .10 + i * .20; X = q * (GATE + .02); c = [(X - .095, z), (X + .095, z + .10), (X + .095, z + .20), (X - .095, z + .10)]; k.quad([(x, f, zz) for x, zz in (c[::-1] if f > 0 else c)], "hazard")
        k.box(2 * GATE - .2, .005, .05, 0, .092, GATEH + .04, "hazard"); k.box(2 * GATE + .3, .42, .14, 0, -.12, GATEH + .04, "steel", .01)
        [k.box(2 * GATE - .2, .07, .20, 0, -.10 - .012 * (i % 2), GATEH - .12 - .21 * i, "orange", .03, 1) for i in range(2)]; k.box(2 * GATE - .2, .10, .06, 0, -.10, GATEH - .47, "rubber", .01); rivets(k, [(x, .10, GATEH + .04) for x in (-1.6, -.8, 0, .8, 1.6)])
        with k.push(T(0, .07, GATEH + .42)): k.box(2.5, .05, .46, 0, 0, 0, "steel", .015); k.anchor("rest_sign", T(0, .028, 0), w=2.4, h=.40)
    # lounge by the windows
    with k.push(T(-6.3, -5.2, 0)):
        k.box(4.9, 4.0, .018, 0, 0, .009, "rug2"); k.box(4.3, 3.4, .020, 0, 0, .010, "rug"); 
        with k.push(T(0, 1.55, 0)): sofa(k)
        with k.push(T(0, -1.55, 0) @ R(0, 0, 180)): sofa(k)
        with k.push(T(-2.35, 0, 0) @ R(0, 0, 90)): sofa(k, 1.55, 2)
        k.box(1.25, .70, .05, 0, 0, .40, "oak", .01); [k.box(.05, .60, .38, s * .5, 0, .19, "hull", .006) for s in (-1, 1)]; k.solid(1.3, .75, 0, 0, .4)
        with k.push(T(.3, .1, .425)): mug(k, "orange")
        with k.push(T(-.2, -.15, .425)): mug(k)
        with k.push(T(-.35, .12, .425)): [k.box(.22, .30, .012, 0, 0, .008 + .014 * j, m, .003, 1, rot=R(0, 0, 11 * j)) for j, m in enumerate(("red", "paper", "enamel"))]
        with k.push(T(2.5, 1.9, 0)): plant(k, 1.8, 22, .27, 41, .8); k.solid(.6, .6, 0, 0, 1)
        with k.push(T(-2.75, -2.0, 0)): plant(k, 1.6, 18, .24, 43, .7); k.solid(.5, .5, 0, 0, 1)
    # the live board: every project and who is on what. Built into the wall, filling the gap between the two columns (x = W, y = -5.35 to -.15)
    with k.push(T(W - .20, -FRONT / 4, 0) @ R(0, 0, -90)):
        k.box(5.16, .13, 3.66, 0, .135, 2.02, "dark", .01); slats(k, 5.1, 3.55, .22)
        with k.push(T(0, -.03, 2.05)): display(k, 4.8, 2.7, "live_board")
        k.box(5.16, .36, .05, 0, -.03, 3.93, "oak", .01); k.box(4.9, .05, .02, 0, -.15, 3.90, "tube"); [k.light("AREA", 14, WARM, .4, T(x, -.40, 3.88) @ R(16, 0, 0)) for x in (-1.6, 0, 1.6)]; k.solid(5.16, .36, 0, 0, 3.9)
    for x, y, h, q in ((9.3, -10.25, 2.0, 7), (3.1, -1.25, 1.5, 22)):
        with k.push(T(x, y, 0)): plant(k, h, 20, .27, q, .75); k.solid(.55, .55, 0, 0, 1)
    # the newest pictures from every project, framed
    for i, x in enumerate((5.72, 7.45, 9.18)):
        with k.push(T(x, -FRONT + .03, 3.55) @ R(0, 0, 180)): k.box(1.60, .05, .94, 0, 0, 0, "oak", .012); k.anchor("frame", T(0, -.027, 0) @ R(0, 0, 180), w=1.50, h=.84375, i=i)
        k.light("AREA", 7, WARM, .3, T(x, -FRONT + .62, 4.42) @ R(-34, 0, 0))
    k.box(4.5, .03, .03, 7.45, -FRONT + .62, 4.48, "steel", .004); [k.cyl(.035, .16, x, -FRONT + .60, 4.42, "steel", 14, rot=R(-34)) for x in (5.72, 7.45, 9.18)]; [k.box(.03, .62, .03, x, -FRONT + .31, 4.48, "steel", .004) for x in (5.35, 9.5)]
    with k.push(T(6.6, -FRONT + .32, 0) @ R(0, 0, 180)): shelf(k, 71, 2.0)
    with k.push(T(4.1, -FRONT + .32, 0) @ R(0, 0, 180)): shelf(k, 72, 2.0)
    # the meeting table: somewhere to sit down with a worker and look at one screen together
    with k.push(T(7.1, -7.5, 0)):
        k.box(4.3, 3.5, .018, 0, 0, .009, "rug2"); k.box(3.8, 3.0, .020, 0, 0, .010, "blue")
        k.box(2.1, 1.20, .05, .15, 0, .735, "oak", .02); k.box(1.9, 1.0, .05, .15, 0, .69, "steel", .01)
        for s in (-1, 1): k.box(.07, .74, .05, .15 + s * .72, 0, .045, "steel", .01); k.box(.07, .10, .62, .15 + s * .72, 0, .37, "steel", .01)
        k.solid(2.1, 1.20, .15, 0, .75)
        with k.push(T(.92, .36, .76)): mug(k, "orange")
        with k.push(T(.86, -.40, .76)): mug(k, "enamel")
        with k.push(T(.98, -.05, .76)): [k.box(.22, .30, .012, 0, 0, .008 + .014 * j, m, .003, 1, rot=R(0, 0, 9 * j - 6)) for j, m in enumerate(("paper", "red"))]
        k.anchor("meet_table", T(-.30, 0, .76) @ R(0, 0, 90), w=1.1, d=1.0); k.anchor("meet_seat", T(-1.45, 0, 0) @ R(0, 0, -90)); k.anchor("meet_mate", T(.30, 1.16, 0) @ R(0, 0, 180))
        with k.push(T(W - 7.1 - .10, 0, 1.98) @ R(0, 0, -90)): k.box(3.3, .05, 1.95, 0, .03, 0, "steel", .015); display(k, 3.0, 1.6875, "meet_screen")
        k.light("AREA", 12, WARM, .4, T(W - 7.1 - .5, 0, 3.15) @ R(0, 38, 0))
    downlight(k, 7.0, -6.6, 120); downlight(k, 7.0, -8.8, 110); downlight(k, -6.3, -6.6, 110); downlight(k, -7.0, -8.8, 90)
    k.anchor("start", T(0, -9.0, 0))
    return k, g
def end():
    k, g = Mod("end"), Mod("end_glass"); shell(k, 0, END, g); truss(k, 0); k.box(2 * W + .6, .3, H + 1, 0, END + .15, H / 2 + .5, "brick")
    with k.push(T(0, END - .10, 0)): slats(k, 19.4, 5.9, .30)
    k.box(2 * W, 2.6, .22, 0, END - 1.3, .11, "floorwood", .01); k.box(2 * W, .30, .11, 0, END - 2.74, .055, "floorwood", .01); k.box(2 * W, .02, .02, 0, END - 2.605, .19, "tube")
    # the wall screen
    with k.push(T(0, END - .34, 3.42)):
        display(k, 8.0, 4.5, "wall"); [k.box(.16, .18, 5.0, s * 4.16, .10, -.30, "steel", .012) for s in (-1, 1)]; k.box(8.5, .18, .16, 0, .10, 2.40, "steel", .012); k.box(8.5, .18, .14, 0, .10, -2.38, "steel", .012)
    # film strip: older pictures you can call back
    with k.push(T(0, END - .62, .62) @ R(-24, 0, 0)):
        k.box(8.4, .05, .56, 0, .03, 0, "steel", .012); [k.anchor("strip", T(-3.6 + .8 * i * 1.142857, -.002, 0) @ R(0, 0, 180), w=.80, h=.45, i=i) for i in range(8)]
    k.solid(9.0, .9, 0, END - .4, 3)
    # progress board on the right, portal on the left
    with k.push(T(7.15, END - .30, 2.95)): k.box(4.0, .08, 4.1, 0, .04, 0, "oak", .015); k.box(3.76, .02, 3.86, 0, -.004, 0, "dark"); k.anchor("board", T(0, -.017, 0) @ R(0, 0, 180), w=3.7, h=3.8)
    with k.push(T(-7.15, END - 1.1, .22)):
        k.anchor("portal", T(0, 0, 1.75) @ R(0, 0, 180), r=1.42); k.box(3.7, 1.4, .10, 0, 0, .05, "steel", .015); n = 26
        for i in range(n):
            a = 2 * math.pi * i / n; k.box(.40, .46 if i % 2 else .38, .30 if i % 2 else .22, math.cos(a) * 1.62, 0, 1.78 + math.sin(a) * 1.62, "orange" if i % 2 else "steel", .02, 2, rot=R(0, 90 - math.degrees(a), 0) @ R(0, 0, 0))
        [k.pipe([(s * 1.5, .2, .1), (s * 1.95, .3, .5), (s * 2.0, .5, 2.2), (s * 1.4, .75, 4.6)], .05, "rubber", 8, .25) for s in (-1, 1)]; k.solid(.7, 1.0, -1.65, 0, 2); k.solid(.7, 1.0, 1.65, 0, 2); k.solid(3.0, .5, 0, .55, 2)
        with k.push(T(2.35, -.75, 0)): k.box(.10, .10, 1.05, 0, 0, .52, "steel", .01); k.anchor("portal_note", T(0, -.07, 1.28) @ R(28, 0, 180), w=.82, h=.50); k.box(.90, .05, .58, 0, -.03, 1.28, "steel", .012, rot=R(-28))
    for x in (-7.1, -2.4, 2.4, 7.1):
        downlight(k, x, 7 / 6 * 4, 130, 74)
    return k, g

def porthole(k, x, y0, y1, h, cy, cz, r):
    """A wall across x with one big round window in it, looking towards -x."""
    n = 64; e = r + .16                                             # the wall starts under the ring
    def edge(a):
        c, q = math.cos(a), math.sin(a); t = min(((y1 - cy) if c > 0 else (y0 - cy)) / c if abs(c) > 1e-6 else 1e9, ((h - cz) if q > 0 else -cz) / q if abs(q) > 1e-6 else 1e9); return (c * t, q * t)
    A = sorted({2 * math.pi * i / n for i in range(n)} | {math.atan2(b - cz, a - cy) % (2 * math.pi) for a in (y0, y1) for b in (0, h)})
    for a, b in zip(A, A[1:] + [A[0] + 2 * math.pi]):
        p, q, u, v = (math.cos(a) * e, math.sin(a) * e), (math.cos(b) * e, math.sin(b) * e), edge(b), edge(a); k.quad([(x, cy + p[0], cz + p[1]), (x, cy + v[0], cz + v[1]), (x, cy + u[0], cz + u[1]), (x, cy + q[0], cz + q[1])], "white")
    with k.push(T(x - .09, cy, cz) @ R(0, 90, 0)):
        k.lathe([(r - .01, .16), (r + .16, .17), (r + .20, .14), (r + .20, -.05), (r - .06, -.16), (r - .06, .10), (r - .01, .16)], mat="brass", n=72); rivets(k, [(math.cos(a) * (r + .09), math.sin(a) * (r + .09), .172) for a in (2 * math.pi * i / 24 for i in range(24))], .020, "steel")
    for a in (0, 60, 120): k.pipe([(x - .16, cy + math.cos(math.radians(a)) * r, cz + math.sin(math.radians(a)) * r), (x - .16, cy - math.cos(math.radians(a)) * r, cz - math.sin(math.radians(a)) * r)], .028, "steel", 8)
def gear(k, r, t, teeth, mat="raw"):
    k.lathe([(r * .30, -t / 2), (r, -t / 2), (r, t / 2), (r * .30, t / 2), (r * .30, -t / 2)], mat=mat, n=40); [k.box(r * .22, r * .24, t, math.cos(a) * r * 1.06, math.sin(a) * r * 1.06, 0, mat, .006, 1, rot=R(0, 0, math.degrees(a))) for a in (2 * math.pi * i / teeth for i in range(teeth))]
def rest():
    """The Offcuts: the break room behind the entrance. Built from what the ships left over. y runs from -FRONT (the opening) to -FRONT - REST."""
    k, g = Mod("rest"), Mod("rest_glass"); y0, y1 = -FRONT - REST, -FRONT - .3; c = (y0 + y1) / 2; L = y1 - y0; rnd = random.Random(12)
    for i in range(6):
        for j in range(6): a, b, p, q = -RW + 2 * RW * i / 6, -RW + 2 * RW * (i + 1) / 6, y0 + L * j / 6, y0 + L * (j + 1) / 6; k.quad([(a, p, 0), (b, p, 0), (b, q, 0), (a, q, 0)], "floorwood"); k.quad([(a, p, RH), (a, q, RH), (b, q, RH), (b, p, RH)], "board")
    k.box(2 * RW + .6, L + .8, .1, 0, c, -.06, "dark"); k.box(2 * RW + .6, L + .4, .05, 0, c - .2, RH + .035, "dark")      # thin: the floor of the loft lies on it
    for i in range(9): k.box(2 * RW, .11, .20, 0, y0 + L * (i + .5) / 9, RH - .10, "timber", .006, 1)
    slot(k, -1.9, 1.9, -15.4 - L / 18, 11, RH); slot(k, -1.9, 1.9, -15.4 + L / 18, 11, RH)
    for x, y, p, a in ((-5.35, c + 1.2, 70, 70), (-5.35, c - 2.3, 70, 70), (-3.4, -12.6, 45, 60), (0, -12.4, 60, 66), (3.6, -12.6, 45, 60), (3.4, -17.4, 45, 62), (-2.6, -18.3, 40, 60), (6.1, -18.85, 60, 54), (6.0, -12.6, 50, 60)): downlight(k, x, y, p, a, RH)
    # walls: brick with the board on it, plates cut from hulls, one ship's window
    k.box(2 * RW + .6, .3, RH, 0, y0 - .15, RH / 2, "brick"); [k.box(RW - GATE, .02, RH, q * (RW + GATE) / 2, y1 - .01, RH / 2, "plaster") for q in (-1, 1)]; k.box(2 * GATE, .02, RH - GATEH, 0, y1 - .01, (RH + GATEH) / 2, "plaster"); k.box(2 * GATE, .34, .02, 0, y1 + .13, .005, "steel")
    porthole(k, -RW, y0, y1, RH, c - .55, 1.72, 1.32); DY = -18.85; k.box(.3, y1 - DY - .53, RH, RW + .15, (y1 + DY + .53) / 2, RH / 2, "brick"); k.box(.3, DY - .53 - y0, RH, RW + .15, (y0 + DY - .53) / 2, RH / 2, "brick"); k.box(.3, 1.06, RH - 2.12, RW + .15, DY, (RH + 2.12) / 2, "brick")
    with k.push(T(RW + 1.15, DY, 0)):                            # the passage out: warm light behind the door
        k.box(1.72, 1.06, .02, 0, 0, .0, "steel"); [k.box(1.72, .06, 2.2, 0, q * .56, 1.1, "slat") for q in (-1, 1)]; k.box(1.72, 1.12, .06, 0, 0, 2.16, "timber"); k.box(.06, 1.12, 2.2, .86, 0, 1.1, "hull"); k.box(1.2, .10, .02, 0, 0, 2.12, "tube"); k.light("AREA", 16, WARM, 1.0, T(0, 0, 2.08), size_y=.2, spread=150)
    [k.box(.04, L, .16, q * (RW - .02), c, .08, "oak", .006) for q in (-1, 1)]; k.box(2 * RW, .04, .16, 0, y0 + .02, .08, "oak", .006)
    for q, w in ((-1, 2.1), (1, 2.1)):                          # hull plates either side of the big board
        with k.push(T(q * 5.35, y0 + .03, 1.72)): [k.box(w * .98, .05, 1.02, 0, 0, 1.05 * j, ("hull", "steel", "hull")[j + 1] if q < 0 else ("steel", "hull", "steel")[j + 1], .02, 1) for j in (-1, 0, 1)]; rivets(k, [(x, .03, 1.05 * j + z) for x in (-.92, -.46, 0, .46, .92) for j in (-1, 0, 1) for z in (-.44, .44)], .016)
    # the message board
    with k.push(T(0, y0 + .11, 1.90) @ R(0, 0, 180)):
        k.box(7.0, .07, 2.86, 0, .045, 0, "oak", .02); k.box(6.86, .03, 2.72, 0, .012, 0, "dark"); k.anchor("offcuts", T(0, -.006, 0) @ R(0, 0, 180), w=6.8, h=2.66); k.box(6.8, .16, .04, 0, -.06, -1.45, "oak", .008); [k.cyl(.012, .13, x, -.08, -1.415, m, 8, rot=R(0, 90, 20)) for x, m in ((2.9, "orange"), (3.05, "blue"), (2.75, "red"))]
        [k.light("AREA", 9, WARM, .5, T(x, -.9, 1.5) @ R(-32, 0, 0)) for x in (-2.4, 0, 2.4)]
    for i, x in enumerate((-2.3, 0, 2.3)): k.anchor("rest_board", T(x, y0 + 1.45, 0) @ R(0, 0, 180), i=i)
    # one long table out of a hatch cover, with benches
    with k.push(T(0, -15.4, 0)):
        k.box(3.5, 1.10, .055, 0, 0, .735, "hull", .02); k.box(3.56, .05, .07, 0, .56, .735, "steel", .01); k.box(3.56, .05, .07, 0, -.56, .735, "steel", .01); rivets(k, [(x, y, .764) for x in (-1.6, -.8, 0, .8, 1.6) for y in (-.48, .48)], .014)
        [k.pipe([(x, -.42, .02), (x, 0, .68), (x, .42, .02)], .035, "steel", 10) for x in (-1.35, 1.35)]; k.box(2.7, .05, .05, 0, 0, .50, "steel", .008)
        for q in (-1, 1):
            k.box(3.2, .34, .06, 0, q * 1.02, .43, "oak", .015); [k.box(.06, .28, .40, x, q * 1.02, .20, "steel", .008) for x in (-1.3, 1.3)]; k.solid(3.3, .36, 0, q * 1.02, .45)
            for i, x in enumerate((-1.05, 0, 1.05)): k.anchor("rest_table", T(x, q * 1.00, 0) @ R(0, 0, 0 if q < 0 else 180), i=i, q=q)
        k.solid(3.6, 1.2, 0, 0, .75)
        for x, y, m in ((-1.3, .3, "orange"), (-.75, -.32, "cream"), (.75, .34, "enamel"), (1.25, -.25, "red")):
            with k.push(T(x, y, .765) @ R(0, 0, rnd.uniform(0, 360))): mug(k, m)
        k.anchor("rest_make", T(0, 0, .765))                                                 # whatever one of them built last stands here
    # above it, a slow heavy mobile: gears, a propeller, washers
    with k.push(T(0, -15.4, RH - .2)):
        k.pipe([(0, 0, .2), (0, 0, -.12)], .008, "steel", 6); k.pipe([(-1.15, 0, -.16), (-.5, 0, -.10), (0, 0, -.12), (.5, 0, -.14), (1.1, 0, -.10)], .012, "brass", 8)
        for x, z, m, r in ((-1.15, -.52, "raw", .17), (-.45, -.40, "brass", .11), (.5, -.46, "hull", .13)): k.pipe([(x, 0, -.13), (x, 0, z + r)], .003, "rubber", 5); _ = [gear(kk, r, .03, 10, m) for kk in [k.push(T(x, 0, z) @ R(90, 25, 0))]]; k.stack.pop()
        k.pipe([(1.1, 0, -.10), (1.1, 0, -.44)], .003, "rubber", 5); [k.box(.30, .10, .016, 1.1 + math.cos(a) * .17, math.sin(a) * .17, -.46, "orange", .006, 1, rot=R(16, 0, math.degrees(a))) for a in (0, 2.094, 4.189)]; k.ball(.045, 1.1, 0, -.46, "raw", 14, 8)
    # the corner by the window
    k.box(3.1, 3.9, .018, -5.2, c - .55, .009, "rug2"); k.box(2.7, 3.5, .020, -5.2, c - .55, .010, "rug")
    with k.push(T(-5.35, c + 1.45, 0)): sofa(k, 2.1, 2)
    with k.push(T(-5.35, c - 2.60, 0) @ R(0, 0, 180)): sofa(k, 2.1, 2)
    with k.push(T(-5.35, c - .57, 0)): k.lathe([(0, .02), (.34, .02), (.34, .05), (.06, .07), (.06, .36), (.46, .38), (.46, .42), (0, .42)], mat="oak", n=40); k.solid(.8, .8, 0, 0, .42); _ = [mug(kk, m) for x, y, m in ((-.12, .1, "cream"), (.2, -.1, "orange")) for kk in [k.push(T(x, y, .42))] if not k.stack.pop() is None] if False else None
    with k.push(T(-5.45, c - .47, .42)): mug(k, "cream")
    with k.push(T(-5.18, c - .70, .42)): mug(k, "orange")
    for a in k.anchors.get("sofa", []): k.anchors.setdefault("rest_sofa", []).append(a)
    k.anchors.pop("sofa", None)
    for x, y, h, q in ((-6.6, y1 - .6, 1.7, 7), (-6.55, y0 + .6, 1.4, 22), (6.55, y0 + .65, 1.8, 41), (2.5, y1 - .5, 1.2, 9)):
        with k.push(T(x, y, 0)): plant(k, h, 20, .24, q, .65); k.solid(.5, .5, 0, 0, 1)
    # helmets on their hooks: whoever is in here has taken theirs off
    with k.push(T(-4.5, y1 - .03, 1.72) @ R(0, 0, 0)):
        k.box(3.2, .04, .20, 0, -.01, 0, "oak", .012)
        for i, m in enumerate(("orange", "cream", "orange", "blue", "cream", "red")):
            x = -1.3 + .52 * i; k.pipe([(x, -.03, .02), (x, -.13, .02), (x, -.15, .06)], .010, "brass", 8, .02)
            if i != 4:
                with k.push(T(x, -.07, -.07) @ R(66, 0, rnd.uniform(-6, 6))): k.lathe([(.150, 0), (.146, .05), (.120, .105), (.070, .138), (0, .148)], mat=m, n=28); k.lathe([(.146, -.010), (.186, -.022), (.190, -.012), (.150, .002)], mat=m, n=28); k.box(.030, .22, .022, 0, 0, .137, m, .008, 2)
    # a long lit shelf for what they build
    with k.push(T(4.35, y1 - .17, 1.42)):
        k.box(3.1, .30, .04, 0, 0, 0, "oak", .010); k.box(3.1, .30, .04, 0, 0, .62, "oak", .010); [k.box(.03, .26, .60, x, 0, .31, "steel", .004) for x in (-1.35, 1.35)]
        [k.light("AREA", 3.2, WARM, .3, T(x, -.10, .585)) for x in (-.75, .75)]; k.box(2.5, .02, .008, 0, -.12, .597, "tube")
        [k.anchor("rest_shelf", T(1.08 - .432 * i, -.01, .02), i=i) for i in range(6)]         # empty: it fills with what they build
        for x, z in ((-1.1, .64), (.95, .64)):
            with k.push(T(x, 0, z)): plant(k, .34, 10, .075, 30 + int(x * 3), .20)
        [k.box(.035, .19, rnd.uniform(.20, .27), -.45 + .042 * i, 0, .765, m, .003, 1) for i, m in enumerate(("red", "paper", "blue", "cream", "enamel", "orange", "paper", "red"))]; k.solid(3.1, .36, 0, 0, 1.4)
    # the tray under the board where offcuts are put down
    with k.push(T(0, y0 + .52, 0)):
        k.box(2.3, .52, .05, 0, 0, .40, "steel", .012); [k.box(2.3, .03, .16, 0, q * .26, .47, "steel", .008) for q in (-1, 1)]; [k.box(.03, .52, .16, q * 1.15, 0, .47, "steel", .008) for q in (-1, 1)]; [k.pipe([(x, y, 0), (x, y, .40)], .018, "steel", 8) for x in (-1.05, 1.05) for y in (-.2, .2)]
        for i in range(26):
            m = rnd.choice(["hull", "raw", "blue", "cream", "brass", "red", "orange", "oak"]); x, y, z, r = rnd.uniform(-1.02, 1.02), rnd.uniform(-.17, .17), .455 + .022 * (i % 4), R(rnd.uniform(-14, 14), rnd.uniform(-14, 14), rnd.uniform(0, 180))
            if i % 4 == 0: k.pipe([Vector((x, y, z)) + r.to_3x3() @ Vector(p) for p in ((-.11, 0, 0), (.02, .02, .02), (.10, -.05, .04))], .014, m, 8, .04)
            elif i % 5 == 0:
                with k.push(T(x, y, z) @ r): gear(k, rnd.uniform(.05, .085), .02, 9, m)
            else: k.box(rnd.uniform(.10, .26), rnd.uniform(.06, .16), .010, x, y, z, m, .003, 1, rot=r)
        k.solid(2.4, .56, 0, 0, .55)
    # coffee, against the right wall
    with k.push(T(RW - .36, -13.35, 0) @ R(0, 0, -90)):
        k.box(3.2, .66, .06, 0, 0, .95, "oak", .01); k.box(3.1, .58, .86, 0, .02, .47, "blue", .01); [k.box(.7, .02, .7, x, -.28, .48, "blue", .01) for x in (-1.15, -.38, .38, 1.15)]; [k.pipe([(x, -.30, .72), (x + .14, -.30, .72)], .01, "brass", 8) for x in (-1.2, -.45, .3, 1.08)]
        with k.push(T(-.8, .02, .98)): k.box(.46, .42, .52, 0, 0, .26, "raw", .03, 3); k.box(.36, .1, .10, 0, -.22, .36, "dark", .01); k.box(.36, .2, .02, 0, -.26, .05, "dark"); k.cyl(.05, .1, .1, -.14, .56, "brass", 16); [k.cyl(.02, .1, x, -.28, .27, "raw", 10) for x in (-.09, .09)]
        for j in range(5):
            with k.push(T(.1 + .13 * j, .1, .98) @ R(0, 0, 40 * j)): mug(k, ("cream", "orange", "enamel", "cream", "red")[j])
        k.box(2.6, .26, .04, .1, .2, 1.75, "oak", .006); [k.cyl(.055, .18, x, .2, 1.86, m, 16, bevel=.008) for x, m in ((-1, "brass"), (-.8, "cream"), (-.6, "orange"), (.7, "cream"), (.9, "enamel"))]; k.solid(3.3, .8, 0, 0, 1)

    with k.push(T(RW - .36, -13.35, 0) @ R(0, 0, -90)): k.light("AREA", 7, WARM, .4, T(0, -.1, 1.70)); [k.anchor("rest_coffee", T(x, -.98, 0), i=i) for i, x in enumerate((-.85, .55))]
    # four offcuts in frames, with the label under each
    for i, y in enumerate((-15.75, -17.35)):
        for j, z in enumerate((2.30, 1.10)):
            with k.push(T(RW - .02, y, z) @ R(0, 0, -90)): k.box(1.40, .05, .83, 0, -.005, 0, "oak", .012); k.anchor("rest_frame", T(0, -.034, 0) @ R(0, 0, 180), w=1.30, h=.73125, i=i * 2 + j); k.box(1.2, .03, .17, 0, .0, -.53, "steel", .008); k.anchor("rest_label", T(0, -.018, -.53) @ R(0, 0, 180), w=1.16, h=.135, i=i * 2 + j)
        with k.push(T(RW - .9, y, RH - .3)): k.light("AREA", 6, WARM, .35, R(0, 40, 0))
    # the way out
    with k.push(T(RW - .03, -18.85, 0) @ R(0, 0, -90)):
        [k.box(.10, .14, 2.26, q * .57, 0, 1.13, "steel", .012) for q in (-1, 1)]; k.box(1.24, .14, .13, 0, 0, 2.185, "steel", .012); k.box(.52, .05, .15, 0, -.02, 2.42, "led_L", .02); k.anchor("rest_door", T(-.52, -.02, 0))
        k.anchor("rest_exit", T(0, -.62, 0))
    for i, (x, y, a) in enumerate(((-2.9, -12.7, 200), (3.4, -12.6, 160), (4.3, -15.2, 90), (4.3, -16.7, 60), (-2.9, -17.6, 300), (3.3, -18.0, 40))): k.anchor("rest_spot", T(x, y, 0) @ R(0, 0, a), i=i)
    [k.solid(.4, L, q * (RW + .18), c, 3) for q in (-1, 1)]
    return k, g

# ------------------------------------------------------------------ bake
def deskmod(side):
    k, g = Mod("desk" + side), Mod("desk" + side + "_glass"); desk(k, side, 5 if side == "L" else 9); return k, g
BAY = {"L": T(-3.5, SEG / 2, 0) @ R(0, 0, 90), "R": T(3.5, SEG / 2, 0) @ R(0, 0, -90)}; PITCH = 1.98
mods = {"seg": segment(), "front": front(), "rest": rest(), "office": office(globals()), "loft": loft(globals()), "end": end(), "deskL": deskmod("L"), "deskR": deskmod("R")}; ONLY = os.environ.get("ONLY", "").split(",") if os.environ.get("ONLY") else list(mods)
# Blender numbers the points of a rounded edge differently in every run, and a light map only fits the numbering it was baked with. So the first run keeps the built shapes in OUT, and later runs into the same folder (ONLY=) load them. A new bake starts with an empty folder: final.sh does that.
import pickle
def shapes():
    f = os.path.join(OUT, "shapes.pkl"); N = ("mats", "f", "m", "sm", "fi"); kept = {}; new = os.environ.get("NEW", "").split(",")      # NEW=office: this module was changed, build it afresh and keep the others
    if os.path.exists(f):
        with open(f, "rb") as h: kept = {k: v for k, v in pickle.load(h).items() if k[:-1] not in new}
    for n, k in [(n + str(i), k) for n, two in mods.items() for i, k in enumerate(two)]:
        if n in kept: d = kept[n]; k.v = [Vector(v) for v in d["v"]]; k.fr = [Matrix(m) if m else None for m in d["fr"]]; [setattr(k, x, d[x]) for x in N]
        else: kept[n] = {**{x: getattr(k, x) for x in N}, "v": [tuple(v) for v in k.v], "fr": [tuple(map(tuple, m)) if m else None for m in k.fr]}
    with open(f, "wb") as h: pickle.dump(kept, h)
shapes()
layout = dict(gate=GATE, gateh=GATEH, rest=REST, restw=RW, resth=RH, pitch=PITCH, seg=SEG, front=FRONT, end=END, half=W, height=H, mods={n: dict(anchors=k.anchors, solids=k.boxes) for n, (k, g) in mods.items()})
json.dump(layout, open(os.path.join(OUT, "layout.json"), "w"), separators=(",", ":"))
def glassmat(n):
    m = bpy.data.materials.get(n) or bpy.data.materials.new(n); return m
obs, glass = {}, {}
for n, (k, g) in mods.items():
    obs[n] = k.build(SCALE, material)
    if g.f: glass[n] = g.build({}, glassmat); glass[n].hide_render = True
for n, o in obs.items(): print("MODULE", n, "tris", sum(len(p.vertices) - 2 for p in o.data.polygons), "dims", [round(v, 1) for v in o.dimensions])

sc.render.engine = 'CYCLES'; p = bpy.context.preferences.addons['cycles'].preferences
try: p.compute_device_type = 'OPTIX'; p.get_devices(); [setattr(d, "use", d.type != 'CPU') for d in p.devices]; sc.cycles.device = 'GPU'
except Exception as e: print("CPU bake", e)
sc.cycles.samples = SAMPLES; sc.cycles.use_denoising = True; sc.cycles.max_bounces = 6; sc.cycles.diffuse_bounces = 5; sc.cycles.sample_clamp_indirect = 6; sc.cycles.caustics_reflective = sc.cycles.caustics_refractive = False
w = bpy.data.worlds.new("sky"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (*SKY, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .85
def lights(n, dy, bag, M=None):
    for i, (kind, power, col, size, m, more) in enumerate(mods[n][0].lights):
        d = bpy.data.lights.new("l", kind); d.energy = power; d.color = col
        if kind == "SPOT": d.spot_size = math.radians(more["angle"]); d.spot_blend = more["blend"]; d.shadow_soft_size = size
        if kind == "AREA":
            d.size = size
            if "size_y" in more: d.shape, d.size_y, d.spread = "RECTANGLE", more["size_y"], math.radians(more.get("spread", 180))
        o = bpy.data.objects.new("l", d); o.matrix_world = (M or T(0, dy, 0)) @ m; sc.collection.objects.link(o); bag.append(o)
def ghost(n, dy, bag): o = bpy.data.objects.new("ghost", obs[n].data); o.location.y = dy; sc.collection.objects.link(o); bag.append(o); lights(n, dy, bag)
def cap(y, bag):
    k = Mod("cap"); k.box(2 * W + 2, .1, H + 2, 0, y, H / 2, "plaster"); o = k.build(SCALE, material); bag.append(o)
sun = bpy.data.lights.new("sun", "SUN"); sun.energy = 6.2; sun.color = SUN; sun.angle = math.radians(1.2); so = bpy.data.objects.new("sun", sun); so.rotation_euler = Vector((.80, .33, -.62)).to_track_quat('-Z', 'Y').to_euler(); sc.collection.objects.link(so)
def finer(ob, n):
    """Parts marked as fine (the game table and its chairs, or a number of times: the thin lines on the plan) get more points of baked light than walls and floors."""
    if not any(mods[n][0].fi): return
    import numpy as np
    bpy.ops.object.mode_set(mode='OBJECT'); me = ob.data; uv = me.uv_layers["Light"].uv; a = np.empty(len(me.loops) * 2, 'f'); uv.foreach_get("vector", a); a = a.reshape(-1, 2); tot = np.empty(len(me.polygons), 'i4'); me.polygons.foreach_get("loop_total", tot); a *= np.repeat(np.array([1.7 if v is True else v or 1. for v in mods[n][0].fi], 'f'), tot)[:, None]; uv.foreach_set("vector", a.ravel()); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.select_all(action='SELECT')
def unwrap(n):
    """Gives a module its place in the light map. The first run keeps the result beside its light, and later runs into the same folder (ONLY=) use it again as long as the shape is the same."""
    import hashlib, numpy as np
    ob = obs[n]; size = SIZE // 2 if n.startswith("desk") else SIZE; me = ob.data; co = np.empty(len(me.vertices) * 3, 'f'); me.vertices.foreach_get("co", co); lv = np.empty(len(me.loops), 'i4'); me.loops.foreach_get("vertex_index", lv); f = os.path.join(OUT, f"uv_{n}_{size}_{hashlib.md5(co.tobytes() + lv.tobytes()).hexdigest()[:12]}.npy")
    if os.path.exists(f): lm = me.uv_layers.new(name="Light"); me.uv_layers.active = lm; lm.uv.foreach_set("vector", np.load(f)); return
    cut(ob, n, size); a = np.empty(len(me.loops) * 2, 'f'); me.uv_layers["Light"].uv.foreach_get("vector", a); np.save(f, a)
def cut(ob, n, size):
    lm = ob.data.uv_layers.new(name="Light"); ob.data.uv_layers.active = lm
    for o in bpy.context.view_layer.objects: o.select_set(False)
    ob.select_set(True); bpy.context.view_layer.objects.active = ob; bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.uv.smart_project(angle_limit=math.radians(60), island_margin=0.0, area_weight=0.0, scale_to_bounds=False)
    bpy.ops.uv.select_all(action='SELECT'); bpy.ops.uv.average_islands_scale(); finer(ob, n); bpy.ops.uv.pack_islands(rotate=True, rotate_method='AXIS_ALIGNED', margin_method='FRACTION', margin=1.6 / size, shape_method='AABB'); bpy.ops.object.mode_set(mode='OBJECT')
def bake(n):
    t = time.time(); ob = obs[n]; bag = []; size = SIZE // 2 if n.startswith("desk") else SIZE
    for m, o in obs.items(): o.hide_render = m != n
    if n.startswith("desk"):                                     # baked where it will stand, with a neighbour on each side
        B = BAY[n[-1]] @ T(-PITCH / 2, 4.75, 0); ob.matrix_world = B; lights(n, 0, bag, B); ghost("seg", 0, bag); ghost("seg", -SEG, bag); ghost("seg", SEG, bag); cap(-SEG - 3, bag); cap(2 * SEG + 3, bag)
        for dx in (-PITCH, PITCH): o = bpy.data.objects.new("ghost", ob.data); o.matrix_world = B @ T(dx, 0, 0); sc.collection.objects.link(o); bag.append(o); lights(n, 0, bag, o.matrix_world.copy())
    else: lights(n, 0, bag)
    if n == "seg": ghost("seg", -SEG, bag); ghost("seg", SEG, bag); cap(-SEG - 3, bag); cap(2 * SEG + 3, bag)
    if n == "front": ghost("seg", 0, bag); ghost("rest", 0, bag); ghost("office", 0, bag); ghost("loft", 0, bag); cap(SEG + 3, bag)
    if n == "office": ghost("front", 0, bag); ghost("rest", 0, bag); ghost("loft", 0, bag); ghost("seg", 0, bag); cap(SEG + 3, bag)
    if n == "rest": ghost("front", 0, bag); cap(3, bag)
    if n == "loft": ghost("front", 0, bag); ghost("office", 0, bag); ghost("seg", 0, bag); cap(SEG + 3, bag)
    if n == "end": ghost("seg", -SEG, bag); cap(-SEG - 3, bag)
    bpy.context.view_layer.update(); [o.select_set(False) for o in bpy.context.view_layer.objects]; ob.select_set(True); bpy.context.view_layer.objects.active = ob
    img = bpy.data.images.new("light_" + n, size, size, float_buffer=True, alpha=False); img.colorspace_settings.name = 'Linear Rec.709'
    for s in ob.material_slots:
        nt = s.material.node_tree
        for x in nt.nodes: x.select = False
        t2 = nt.nodes.get("bake") or nt.nodes.new("ShaderNodeTexImage"); t2.name = "bake"; t2.image = img; t2.select = True; nt.nodes.active = t2
    print("unwrapped", n, round(time.time() - t, 1), "s"); r = bpy.ops.object.bake(type='DIFFUSE', pass_filter={'DIRECT', 'INDIRECT'}, margin=4, use_clear=True); assert 'FINISHED' in r
    import numpy as np
    a = np.empty(size * size * 4, 'f'); img.pixels.foreach_get(a); a = a.reshape(size, size, 4); print("light", n, "mean", a[..., :3].mean().round(3), "p99", np.percentile(a[..., :3], 99).round(2), "max", a.max().round(1)); np.clip(a, 0, 24, out=a); img.pixels.foreach_set(a.ravel())
    img.filepath_raw = os.path.join(OUT, "light_" + n + ".hdr"); img.file_format = 'HDR'; img.save()
    for o in bag: bpy.data.objects.remove(o)
    ob.matrix_world = Matrix()
    print("baked", n, round(time.time() - t, 1), "s", flush=True)
for n in obs: unwrap(n)                                         # always all of them, so a bake can be split by light with ONLY=
for n in obs: bake(n) if n in ONLY else None
for n, o in obs.items(): o.data.uv_layers.active_index = 0; o.data.uv_layers["UVMap"].active_render = True
for o in bpy.context.view_layer.objects: o.select_set(o in list(obs.values()) + list(glass.values()))
for o in list(obs.values()) + list(glass.values()): o.hide_render = False; o.hide_set(False); o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "hall.glb"), export_format='GLB', use_selection=True, export_apply=False, export_materials='EXPORT', export_image_format='NONE', export_animations=False, export_yup=True)
print("EXPORTED", os.path.getsize(os.path.join(OUT, "hall.glb")) // 1024, "KB")

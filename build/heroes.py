"""The centrepiece on each bay's plinth. blender -b --factory-startup --python-exit-code 1 --python heroes.py -- OUT"""
import bpy, sys, os, math, random
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Mod, T, R
from mathutils import Matrix, Vector
OUT = os.path.abspath(sys.argv[sys.argv.index("--") + 1]); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; mods = []
def mod(n): k = Mod(n); mods.append(k); return k
def hexring(k, x, r, t, mat, sq=(1, 1), n=8, d=.03):
    P = [(math.cos(math.pi * (2 * i + 1) / n) * r * sq[0], math.sin(math.pi * (2 * i + 1) / n) * r * sq[1]) for i in range(n)]
    for a, b in zip(P, P[1:] + P[:1]):
        L = math.dist(a, b); k.box(d, L + t * .8, t, x, (a[0] + b[0]) / 2, (a[1] + b[1]) / 2, mat, t * .2, 1, rot=R(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))))
    return P
def plate(k, x0, x1, a, b, mat, out=0, t=.012, tilt=None, edge=None):
    L = math.dist(a, b); mid = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2); nrm = Vector((0, mid[0], mid[1])).normalized(); c = Vector(((x0 + x1) / 2, *mid)) + nrm * (out + t); rot = R(math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))); M = tilt @ rot if tilt else rot
    k.box(x1 - x0 - .008, L - .006, t, *c, mat, .003, 1, rot=M)
    if edge: k.box(.006, L * .92, t * 1.1, *(c + M @ Vector(((x1 - x0) / 2, 0, 0))), edge, rot=M)
def bell(k, x, y, z, r, mat="raw"): k.lathe([(r * .35, 0), (r * .5, .03), (r * .85, .10), (r, .16), (r * .93, .16), (r * .75, .10), (r * .3, .03), (0, .03)], x, y, z, mat, 24, rot=R(0, -90)); k.cyl(r * .55, .006, x - .07, y, z, "glowA", 20, rot=R(0, 90))

# a freighter, half taken apart
k = mod("ship"); k.cyl(.16, .02, 0, 0, .01, "steel", 32, bevel=.005); k.cyl(.014, .46, 0, 0, .24, "brass", 12)
with k.push(T(0, 0, .74) @ R(0, -13, 0) @ R(9, 0, 0)):
    xs = [-.34, -.20, -.06, .08, .22, .36]; ring = [hexring(k, x, .215, .020, "steel", (1.05, .92)) for x in xs]; P = ring[0]
    k.box(1.0, .06, .05, .02, 0, -.10, "steel", .008); [k.pipe([(-.36, y, z), (.38, y, z)], .010, m, 8) for y, z, m in ((.07, -.07, "brass"), (-.07, -.07, "orange"), (.0, .06, "raw"))]
    [k.cyl(.075, .13, x, 0, -.01, m, 20, rot=R(0, 90), bevel=.02) for x, m in ((-.13, "white"), (.01, "raw"), (.15, "white"))]
    r = random.Random(4)
    for i in range(5):
        for j in range(8):
            a, b = P[j], P[(j + 1) % 8]; gone = (i in (2, 3) and j in (0, 1, 2, 7)) or (i == 1 and j in (1,)) or (i == 4 and j == 1)
            if not gone: plate(k, xs[i], xs[i + 1], a, b, "hull" if (i + j) % 4 else "white", edge="cut" if (i, j) in ((1, 2), (1, 0), (1, 7), (4, 0)) else None)
    plate(k, .02, .15, P[1], P[2], "hull", .19, tilt=R(18, 12, 9), edge="cut"); plate(k, .13, .25, P[0], P[1], "white", .16, tilt=R(-14, 20, -12), edge="cut"); plate(k, -.10, .02, P[7], P[0], "hull", .23, tilt=R(25, -16, 8), edge="cut")
    k.box(.24, .40, .36, -.47, 0, 0, "hull", .03, 2); k.box(.26, .20, .42, -.47, 0, 0, "steel", .02, 2); [k.box(.18, .05, .10, -.46, s * .23, 0, "white", .012) for s in (-1, 1)]; [bell(k, -.585, y, z, .085) for y, z in ((0, .10), (-.11, -.08), (.11, -.08))]
    k.box(.20, .36, .32, .47, 0, 0, "white", .04, 3); k.box(.16, .27, .20, .62, 0, -.02, "white", .05, 3); k.box(.05, .20, .05, .695, 0, .025, "win", .012); k.box(.10, .37, .03, .46, 0, .06, "orange"); [k.box(.04, .03, .03, .53, s * .185, .02, "win") for s in (-1, 1)]
    k.pipe([(.42, .05, .16), (.42, .05, .30)], .004, "steel", 6); k.pipe([(.40, .05, .27), (.45, .05, .27)], .003, "steel", 6); k.lathe([(0, 0), (.05, .02), (.07, .045)], -.42, 0, .21, "white", 20)

# a beach city with palms
k = mod("city"); k.cyl(.62, .05, 0, 0, .025, "steel", 48, bevel=.01); k.cyl(.60, .014, 0, 0, .057, "water", 48); k.lathe([(0, .10), (.36, .10), (.42, .085), (.47, .064), (.47, .05)], .02, .08, 0, "sand", 40); k.box(.70, .07, .006, 0, -.03, .104, "steel"); [k.box(.03, .006, .002, -.3 + .07 * i, -.03, .108, "white") for i in range(9)]
r = random.Random(11)
for x, y, w, d, h, m, n in ((-.22, .22, .13, .12, .62, "pink", "neonA"), (-.04, .27, .15, .12, .86, "mint", "neonB"), (.14, .22, .12, .13, .52, "cream", "neonA"), (.27, .12, .11, .11, .38, "peach", "neonB"), (-.32, .08, .10, .11, .34, "cream", "neonB"), (.02, .12, .13, .09, .30, "peach", "neonA")):
    with k.push(T(x, y, .10) @ R(0, 0, r.uniform(-6, 6))):
        k.box(w, d, h, 0, 0, h / 2, m, .010, 2); k.box(w * .7, d * .7, h * .14, 0, 0, h * 1.07, m, .008, 2); k.box(w * .28, d * 1.06, h * .92, 0, 0, h * .5, "white", .006, 1); k.box(w * 1.06, d * 1.06, .010, 0, 0, h, "white", .003, 1); k.box(.007, .006, h * .90, 0, -d * .54, h * .52, n); k.cyl(.003, h * .16, 0, 0, h * 1.2, "steel", 6)
        for i in range(int(h / .045)):
            for s in (-1, 1): k.box(w * .24, .004, .018, s * w * .32, -d / 2 - .001, .035 + i * .045, "win" if r.random() < .55 else "glassd")
for x, y, h in ((-.36, -.14, .26), (-.20, -.17, .31), (.0, -.20, .27), (.19, -.16, .33), (.34, -.09, .25), (.40, .16, .24), (-.42, .20, .22)):
    b = r.uniform(-.05, .05); k.pipe([(x, y, .09), (x + b * .4, y, .09 + h * .5), (x + b, y, .09 + h)], .0075, "bark", 7, .06)
    for i in range(9):
        a = 2 * math.pi * i / 9 + r.uniform(-.2, .2); L = r.uniform(.09, .12); c = Vector((x + b, y, .09 + h)); d = Vector((math.cos(a), math.sin(a), 0)); s = Vector((-d.y, d.x, 0)) * .016; p1, p2 = c + d * L * .55 + Vector((0, 0, .030)), c + d * L + Vector((0, 0, -.035))
        for q in ([c, p1 - s, p1], [c, p1, p1 + s], [p1 - s, p2, p1], [p1, p2, p1 + s]): k.quad(q, "leaf"); k.quad(q[::-1], "leaf")
[k.box(.045, .020, .012, x, y, .116, m, .004) for x, y, m in ((-.2, -.045, "red"), (.05, -.015, "white"), (.25, -.045, "blue"))]

# the board: squares at different heights, two sides
k = mod("board"); r = random.Random(3); N = 8; c = .125; k.box(N * c + .09, N * c + .09, .06, 0, 0, .03, "steel", .012); k.box(N * c + .02, N * c + .02, .02, 0, 0, .06, "dark")
hs = {}
for i in range(N):
    for j in range(N):
        d = math.hypot(i - 3.5, j - 3.5); h = .05 + .05 * max(0, round(3.6 - d + r.uniform(-1.2, 1.2))); hs[i, j] = h; x, y = (i - 3.5) * c, (j - 3.5) * c; k.box(c - .010, c - .010, h, x, y, .07 + h / 2, "slate" if (i + j) % 2 else "white", .007, 2)
def disc(i, j, m, gl):
    x, y, z = (i - 3.5) * c, (j - 3.5) * c, .07 + hs[i, j]; k.lathe([(0, 0), (.042, 0), (.046, .006), (.046, .020), (.040, .027), (.030, .024), (0, .022)], x, y, z, m, 28); k.lathe([(.024, .0245), (.030, .0262), (.030, .0268), (.022, .0255)], x, y, z, gl, 28)
for i, j in ((0, 1), (1, 0), (2, 2), (3, 4), (5, 1), (6, 3), (2, 5)): disc(i, j, "blue", "neonB")
for i, j in ((7, 6), (6, 7), (5, 5), (4, 3), (1, 6), (3, 7), (7, 2)): disc(i, j, "red", "neonA")

# the engine: rings inside rings around a hot core
def torus(k, R0, r0, mat, n=64, m=14, sq=1.0):
    k.lathe([(R0 + r0 * math.cos(2 * math.pi * i / m), r0 * sq * math.sin(2 * math.pi * i / m)) for i in range(m + 1)], mat=mat, n=n)
k = mod("engine"); k.lathe([(0, 0), (.30, 0), (.30, .03), (.22, .05), (.10, .06), (.06, .10), (0, .10)], mat="steel", n=40); [k.box(.05, .05, .66, s * .575, 0, .42, "steel", .012, rot=R(0, s * 0)) for s in (-1, 1)]; k.box(1.20, .07, .05, 0, 0, .085, "steel", .012); [k.cyl(.045, .07, s * .555, 0, .70, "brass", 24, rot=R(0, 90), bevel=.008) for s in (-1, 1)]
for n, R0, m, s in (("engine_a", .50, "brass", 6), ("engine_b", .405, "raw", 5), ("engine_c", .31, "tint", 4)):
    k = mod(n); torus(k, R0, .022, m, 72, 12, 1.6); [k.cyl(.020, .10, math.cos(a) * R0, math.sin(a) * R0, 0, "steel", 14, rot=R(0, 90, math.degrees(a)), bevel=.004) for a in (0, math.pi) ]; [k.box(.05, .03, .085, math.cos(a) * R0, math.sin(a) * R0, 0, "steel", .006, rot=R(0, 0, math.degrees(a) + 90)) for a in [2 * math.pi * (i + .5) / s for i in range(s)]]
k = mod("engine_d"); k.ball(.13, 0, 0, 0, "glowA", 32, 20); [k.box(.05, .30, .05, 0, 0, 0, "steel", .01, rot=R(0, 0, a)) for a in (0, 90)]; k.box(.05, .05, .30, 0, 0, 0, "steel", .01); [k.cyl(.158, .016, 0, 0, z, "steel", 40, caps=False) for z in (0,)]; torus(k, .155, .012, "raw", 48, 10)
for i in range(10): a = 2 * math.pi * i / 10; k.box(.03, .05, .06, math.cos(a) * .175, math.sin(a) * .175, 0, "raw", .004, rot=R(0, 0, math.degrees(a)))

# the little quadcopter, on its landing pad
k = mod("drone"); k.cyl(.50, .02, 0, 0, .01, "steel", 48, bevel=.005); k.lathe([(.40, .021), (.43, .023), (.43, .0235), (.40, .022)], mat="glowA", n=56); k.box(.05, .26, .002, -.08, 0, .021, "white"); k.box(.05, .26, .002, .08, 0, .021, "white"); k.box(.14, .05, .002, 0, 0, .021, "white")
k = mod("drone_a"); k.box(.34, .17, .10, 0, 0, 0, "grey", .035, 4); k.box(.24, .13, .05, -.02, 0, .055, "grey", .02, 3); k.box(.07, .10, .09, .19, 0, -.015, "dark", .025, 3); k.ball(.036, .235, 0, -.03, "dark", 20, 12); k.ball(.020, .262, 0, -.03, "glassd", 16, 10); k.box(.05, .09, .008, -.172, 0, .01, "glowA")
for i, (sx, sy) in enumerate(((1, 1), (1, -1), (-1, 1), (-1, -1))): k.pipe([(sx * .11, sy * .07, .02), (sx * .21, sy * .20, .035), (sx * .27, sy * .29, .035)], .018, "grey", 12, .05); k.cyl(.030, .055, sx * .27, sy * .29, .045, "dark", 20, bevel=.006); k.pipe([(sx * .27, sy * .29, .02), (sx * .28, sy * .30, -.085)], .009, "grey", 8); k.ball(.008, sx * .27, sy * .29, .012, "glowA", 8, 6)
k = mod("drone_rotor"); k.cyl(.014, .02, 0, 0, 0, "dark", 12); [k.box(.19, .022, .003, s * .10, 0, .004, "dark", rot=R(8 * s, 0, 0)) for s in (-1, 1)]

# this room, in miniature
k = mod("studio"); k.box(1.05, .78, .05, 0, 0, .025, "steel", .01); k.box(1.0, .73, .012, 0, 0, .056, "concrete"); k.box(1.0, .03, .42, 0, .35, .27, "white", .004); k.box(.03, .73, .42, .485, 0, .27, "white", .004)
[k.box(.012, .012, .40, -.485, -.36 + .09 * i, .26, "steel") for i in range(9)]; [k.box(.010, .72, .010, -.485, 0, .06 + .13 * i, "steel") for i in range(4)]; [k.box(.98, .022, .030, 0, -.30 + .16 * i, .47, "oak", .003) for i in range(5)]
for i, (x, y) in enumerate(((-.28, .16), (-.10, .16), (.08, .16), (-.28, -.10), (.08, -.10), (.28, -.10))):
    k.box(.13, .065, .008, x, y, .125, "oak", .002); [k.box(.006, .05, .06, x + s * .058, y, .092, "steel") for s in (-1, 1)]; k.box(.10, .008, .060, x, y + .028, .175, "dark", .002); k.box(.092, .003, .052, x, y + .0225, .175, ("neonB", "glowA", "win")[i % 3]); k.box(.035, .035, .04, x, y - .055, .085, "tint", .008); k.ball(.017, x, y - .055, .145, "white", 14, 10); k.box(.034, .026, .045, x, y - .055, .112, "tint", .008)
k.box(.44, .008, .20, .02, .328, .33, "dark", .003); k.box(.42, .003, .18, .02, .3225, .33, "glowA"); k.cyl(.05, .006, .36, .20, .066, "rug", 24); [k.ball(.028, x, y, .13, "leaf", 10, 8, (1, 1, 1.4)) for x, y in ((.42, .28), (-.42, .28), (.42, -.30))]; [k.cyl(.018, .04, x, y, .085, "clay", 14) for x, y in ((.42, .28), (-.42, .28), (.42, -.30))]

# anything else: a cube being put together
k = mod("blocks"); k.cyl(.40, .02, 0, 0, .01, "steel", 40, bevel=.005); r = random.Random(8); c = .165
miss = {(2, 2, 2), (1, 2, 2), (2, 1, 2), (2, 2, 1), (0, 0, 2), (2, 0, 2)}
for x in range(3):
    for y in range(3):
        for z in range(3):
            if (x, y, z) not in miss: k.box(c - .008, c - .008, c - .008, (x - 1) * c, (y - 1) * c, .03 + (z + .5) * c, r.choice(["white", "white", "tint", "slate", "oak"]), .012, 2)
k = mod("blocks_a"); [k.box(c - .008, c - .008, c - .008, (x - 1) * c * 1.22 + .02, (y - 1) * c * 1.22 + .02, .03 + (z + .5) * c * 1.12 + .10, m, .012, 2, rot=R(r.uniform(-16, 16), r.uniform(-16, 16), r.uniform(-20, 20))) for (x, y, z), m in zip(sorted(miss), ("tint", "white", "glowA", "white", "tint", "slate"))]

def material(n): return bpy.data.materials.get(n) or bpy.data.materials.new(n)
obs = [k.build({}, material) for k in mods]
sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = 48
w = bpy.data.worlds.new("w"); sc.world = w; w.light_settings.distance = .22
for o in obs: o.hide_render = True
for o in obs:
    if o.name in ("drone_rotor",): continue
    for q in bpy.context.view_layer.objects: q.select_set(False)
    o.data.color_attributes.new("ao", 'BYTE_COLOR', 'CORNER'); o.data.color_attributes.active_color_index = 0; o.data.color_attributes.render_color_index = 0; o.hide_render = False; o.select_set(True); bpy.context.view_layer.objects.active = o
    for s in o.material_slots: s.material.use_nodes = True
    bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); o.hide_render = True; print(o.name, sum(len(p.vertices) - 2 for p in o.data.polygons), "tris", [round(v, 2) for v in o.dimensions])
for o in obs: o.hide_render = False; o.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, "heroes.glb"), export_format='GLB', use_selection=True, export_materials='EXPORT', export_image_format='NONE', export_animations=False, export_yup=True, export_vertex_color='ACTIVE', export_all_vertex_colors=True)
print("EXPORTED", os.path.getsize(os.path.join(OUT, "heroes.glb")) // 1024, "KB")

"""The loft over the break room: the crew's own game room, reached from the overseer's office through the brick. hall.py puts it in the hall and bakes its light.
One rule made it: nobody ever clears this table, so every place is held by what its owner left there. Blender axes; the page is (x, z, -y)."""
import bmesh, math, random
from mathutils import Matrix, Vector
from kit import Mod, T, R
F, X0, X1, Y0, Y1 = 3.60, -7.2, 7.2, -19.6, -11.3                         # floor and the four sides; Y1 is the wall to the office
OX0, OX1, OZ0, OZ1 = -3.35, .40, F, F + 2.36                              # the opening in that wall
YM, EAVE, RIDGE = (Y0 + Y1) / 2, F + 2.60, F + 4.30; SLOPE = math.degrees(math.atan2(RIDGE - EAVE, (Y1 - Y0) / 2)); EAVES = 2.85        # EAVES: the roof goes on this far outside the window and keeps the sun low
CX, CY, TURN = -1.30, -15.70, 104                                         # the middle of the table, and how it is turned: its Dungeon Master sits with the planet over the shoulder
RAD, BACK, TOP, SEATR, DMY = 1.62, .80, .76, 1.96, 1.14                   # the arc, how far the straight side is behind the middle, height, how far out people sit
RAIL, WELL = .13, (.79, .54, -.15)                                        # the padded rail; half width, half depth and middle of the frame round the map
SEATS = (-22, -66, 22, 66)                                                # degrees from straight ahead: the visitor, then the other three
WALL = (-5.45, -18.0, 32, 3.2, 1.8, F + 1.70)                             # the swing board: x, y, which way it looks, width, height, middle
LAMP = (-.10, 1.95, .54)                                                  # the lamp over the table: middle, underside, radius
AT = T(CX, CY, F) @ R(0, 0, TURN)                                         # local: +y towards the Dungeon Master, x to a player's right
cos, sin, pi = math.cos, math.sin, math.pi
LAMPLIGHT, SKY, EMBER = (1.0, .73, .44), (.40, .50, 1.0), (1.0, .34, .07)
def loft(h):
    k, g = Mod("loft"), Mod("loft_glass"); up = []; k.worn = dict(walnut="walnut2", wood="wood2", steel="steel2")
    def block(x0, y0, x1, y1, top=3.0, bottom=-.3): up.append([round(v, 3) for v in (min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1), F + top, F + bottom)])
    shell(k, g, h, block); portal(k, h, block); k.fine = True; table(k, h, block); lamp(k, h); chairs(k, h); k.fine = False; board(k, h, block); shelves(k, h, block); bench(k, h, block); side(k, h, block); lounge(k, h, block); sill(k, h, block); stove(k, h, block)
    k.light("AREA", 20, SKY, 6.4, T(X0 - .30, YM, F + 1.75) @ R(0, -90, 0), size_y=2.2, spread=140)      # the night outside, cool against all the lamps
    k.boxes.clear()                                                       # solids of borrowed furniture would stop people in the break room below
    k.anchor("loft", T(0, 0, F), floor=F, box=[X0, Y0, X1, Y1], door=[OX0, OX1], rugs=[[CX - 2.6, -CY - 2.6, CX + 2.6, -CY + 2.6], [3.85, 13.85, 6.85, 17.45]], up=up); return k, g
# ------------------------------------------------------------------ shapes the kit doesn't have
def rows(k, rr, mat, closed=False, smooth=True, m=None):
    """A skin over rows of points that all have the same number."""
    bm = bmesh.new(); V = [[bm.verts.new(p) for p in r] for r in rr]; n = len(V[0])
    for a, b in zip(V, V[1:]):
        for i in range(n if closed else n - 1): j = (i + 1) % n; bm.faces.new((a[i], a[j], b[j], b[i]))
    k.add(bm, mat, m, smooth)
def prism(k, pts, z0, z1, mat, bevel=0.0, smooth=False, m=None):
    """A flat shape (counter-clockwise from above) with a thickness."""
    bm = bmesh.new(); a, b = [[bm.verts.new((x, y, z)) for x, y in pts] for z in (z0, z1)]; n = len(pts); top = bm.faces.new(b); bm.faces.new(a[::-1]); [bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i])) for i in range(n)]
    if bevel: bmesh.ops.bevel(bm, geom=list(top.edges), offset=bevel, segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
    k.add(bm, mat, m, bool(bevel) or smooth)
def torus(k, r, t, x=0, y=0, z=0, mat="brass", n=40, m=8, rot=None): k.lathe([(r + t * cos(a), t * sin(a)) for a in (2 * pi * i / m for i in range(m + 1))], x, y, z, mat, n, rot)
def turned(k, a, b, prof, mat="wood", n=10):
    """A turned leg or spindle from a to b: prof is (share of the way, radius)."""
    a, b = Vector(a), Vector(b); d = b - a; k.lathe([(r, t * d.length) for t, r in prof], *a, mat, n, d.to_track_quat('Z', 'Y').to_matrix().to_4x4())
def bow(k, pts, r, mat="wood", n=10, steps=6):
    """A pipe on a smooth curve through the points."""
    P = [Vector(p) for p in pts]; P = [2 * P[0] - P[1]] + P + [2 * P[-1] - P[-2]]; out = []
    for a, b, c, d in zip(P, P[1:], P[2:], P[3:]): out += [.5 * ((2 * b) + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3) for t in (i / steps for i in range(steps))]
    k.pipe(out + [P[-2]], r, mat, n)
def sheet(k, rr, mat, t=.004):
    """A cloth: the same skin on both sides, moved apart along its own normals."""
    P = [[Vector(p) for p in r] for r in rr]; a, b = len(P), len(P[0]); N = [[(P[i][min(j + 1, b - 1)] - P[i][max(j - 1, 0)]).cross(P[min(i + 1, a - 1)][j] - P[max(i - 1, 0)][j]).normalized() * t for j in range(b)] for i in range(a)]
    rows(k, [[p + n for p, n in zip(r, m)] for r, m in zip(P, N)], mat); rows(k, [[p - n for p, n in zip(r, m)] for r, m in zip(P, N)][::-1], mat)
def chips(k, a, b, side, n, seed, big=1.0, lift=.0016, m=None):
    """Paint knocked off along an edge from a to b (side: which way the plate lies): that is where paint goes, never in the middle of a plate."""
    r = random.Random(seed); a, b, side = Vector(a), Vector(b), Vector(side).normalized(); d = b - a; L = d.length; d /= L; at = 0
    for i in range(n):
        at = r.uniform(0, L) if i % 3 == 0 else min(L, max(0, at + r.gauss(0, .06))); w, e = big * r.uniform(.010, .055), big * r.uniform(.006, .020); q = r.randint(5, 8); cut = [(at - w / 2 + w * j / q, 0 if j in (0, q) else e * r.uniform(.45, 1) * sin(pi * j / q) ** .5) for j in range(q + 1)]
        for grow, mt, z in ((1.35, "rust", lift), (.78, "raw", lift + .0012)):
            p = [a + d * min(L, max(0, at + (u - at) * grow)) + side * v * grow for u, v in cut]; f = [(*v, z) for v in p]; area = sum(x1 * y2 - x2 * y1 for (x1, y1, _), (x2, y2, _) in zip(f, f[1:] + f[:1])); f = f if area > 0 else f[::-1]
            if abs(area) > 2e-6: k.quad([tuple((m or Matrix()) @ Vector(v)) for v in f], mt)
def cull(k, n0, test):
    """Takes away faces nobody can ever see (from the n0th on), so they don't eat baked light."""
    keep = [i for i in range(len(k.f)) if i < n0 or not test(sum((k.v[v] for v in k.f[i]), Vector()) / len(k.f[i]), (k.v[k.f[i][1]] - k.v[k.f[i][0]]).cross(k.v[k.f[i][2]] - k.v[k.f[i][0]]).normalized())]
    for n in ("f", "m", "sm", "fr", "fi"): l = getattr(k, n); setattr(k, n, [l[i] for i in keep])
def book(k, x, z, r, y=0, hh=None, d=.20, w=None, mats=("red", "paper", "blue", "cream", "enamel", "orange", "leather", "leather", "moss", "dark")):
    w = w or r.uniform(.022, .052); hh = hh or r.uniform(.21, .30); m = r.choice(mats); k.box(w, d, hh, x + w / 2, y, z + hh / 2, m, .004, 1)
    if w > .034: [k.box(w + .002, .004, .010, x + w / 2, y + d / 2 + .0005, z + hh * q, "brass" if m in ("leather", "red", "enamel", "moss", "blue") else "dark") for q in ((.18, .80) if r.random() < .6 else (.72, .80))]
    return w
def books(k, x0, x1, z, r, top=.34, **more):
    x = x0
    while x < x1 - .05: x += book(k, x, z, r, hh=r.uniform(.21, min(.31, top - .03)), **more) + .002
# ------------------------------------------------------------------ the room
def shell(k, g, h, block):
    n0 = len(k.f)
    for i in range(42):
        w = (Y1 - Y0) / 42; y = Y0 + (i + .5) * w; cut = [X0, X0 + 2.4 + (i * 3.7) % 4.2, X0 + 8.2 + (i * 2.3) % 4.1, X1]; [k.box(b - a - .003, w - .003, .03, (a + b) / 2, y, F - .015, "floorwood", .002, 1) for a, b in zip(cut, cut[1:])]
    cull(k, n0, lambda c, n: n.z < .3); k.quad([(X0, Y0, F - .012), (X1, Y0, F - .012), (X1, Y1, F - .012), (X0, Y1, F - .012)], "dark")
    q = lambda *p: k.quad(p, "tawny"); q((X0, Y0, F), (X0, Y0, EAVE), (X1, Y0, EAVE), (X1, Y0, F)); q((X1, Y0, F), (X1, Y0, EAVE), (X1, YM, RIDGE), (X1, Y1, EAVE), (X1, Y1, F))
    for a, b, z0, z1 in ((X0, OX0, F, EAVE), (OX1, X1, F, EAVE), (OX0, OX1, OZ1, EAVE)): q((a, Y1 - .012, z0), (b, Y1 - .012, z0), (b, Y1 - .012, z1), (a, Y1 - .012, z1))
    # the roof: boards on rafters, held together by thin steel ties; it reaches out over the window
    L = (Y1 - Y0) / 2 / cos(math.radians(SLOPE)); out = X0 - EAVES
    for s, ye in ((-1, Y0), (1, Y1)):
        c = [(out, ye, EAVE), (X1, ye, EAVE), (X1, YM, RIDGE), (out, YM, RIDGE)]; k.quad(c[::-1] if s < 0 else c, "smoke")
        for i in range(17): x = X1 - .55 - i * 1.0; k.box(.075, L, .17, x, (ye + YM) / 2, (EAVE + RIDGE) / 2 - .085 / cos(math.radians(SLOPE)), "walnut", .006, 1, rot=R(-s * SLOPE, 0, 0)) if x > out else None
        k.box(X1 - X0, .07, .20, 0, ye - s * .035, EAVE - .10, "walnut", .006, 1)
    k.box(X1 - out, .13, .30, (X1 + out) / 2, YM, RIDGE - .20, "walnut", .008, 1)
    for x in (-5.35, -2.35, 1.65, 4.65):
        z = F + 2.86; k.pipe([(x, Y0 + .02, EAVE - .04), (x, YM, z), (x, Y1 - .02, EAVE - .04)], .013, "steel", 8); k.pipe([(x, YM, z - .05), (x, YM, RIDGE - .34)], .013, "steel", 8); k.lathe([(0, -.06), (.03, -.05), (.045, 0), (.03, .05), (0, .06)], x, YM, z, "orange", 16)
        for ye in (Y0, Y1): s = 1 if ye > YM else -1; k.box(.16, .015, .16, x, ye - s * .078, EAVE - .06, "steel", .004, 1)
    # the end wall is one window up to the ridge
    B, S = .32, F + .42; pts = [(Y0 + B, S), (Y1 - B, S), (Y1 - B, EAVE - .06), (YM, RIDGE - .36), (Y0 + B, EAVE - .06)]; top = lambda y: EAVE - .06 + (RIDGE - EAVE - .30) * (1 - abs(y - YM) / (Y1 - B - YM)); X = X0 - .10
    q((X0, Y1, F), (X0, Y1, S), (X0, Y0, S), (X0, Y0, F)); g.quad([(X - .02, y, z) for y, z in pts], "glass")
    for ye, s in ((Y0, 1), (Y1, -1)): c = [(X0, ye, S), (X0, ye + s * B, S), (X0, ye + s * B, EAVE - .02), (X0, ye, EAVE)]; k.quad(c[::-1] if s > 0 else c, "tawny"); k.quad([(X0, ye + s * B, S), (X0 - .3, ye + s * B, S), (X0 - .3, ye + s * B, EAVE), (X0, ye + s * B, EAVE)][::s], "tawny")
    for a, b in zip(pts[2:4], pts[3:5]): k.quad([(X0, *a), (X0, *b), (X0, b[0], b[1] + .36), (X0, a[0], a[1] + .30)][::-1], "dark")
    k.box(.42, Y1 - Y0 - 2 * B + .1, .05, X0 - .07, YM, S - .005, "walnut", .012, 2)
    for a, b in zip(pts, pts[1:] + pts[:1]): a, b = Vector((X, *a)), Vector((X, *b)); d = b - a; k.box(d.length + .06, .13, .075, *((a + b) / 2), "steel", .008, 1, rot=d.to_track_quat('X', 'Z').to_matrix().to_4x4())
    for i in range(1, 6): y = Y0 + B + i * (Y1 - Y0 - 2 * B) / 6; k.box(.11 if i == 3 else .075, .06 if i == 3 else .045, top(y) - S, X, y, (top(y) + S) / 2, "steel", .006, 1)
    k.box(.06, Y1 - Y0 - 2 * B, .045, X, YM, S + 1.22, "steel", .006, 1); w = (Y1 - B - YM) * .72; k.box(.06, 2 * w, .045, X, YM, top(YM + w) - .01, "steel", .006, 1)
    for y0, y1 in ((OX0 - .02, X0), (X1, OX1 + .02)): k.box(abs(y1 - y0), .025, .14, (y0 + y1) / 2, Y1 - .013, F + .07, "walnut", .005, 1)
    k.box(.025, Y1 - Y0, .14, X1 - .013, YM, F + .07, "walnut", .005, 1)
    for x0, y0, x1, y1 in ((X0 - 1, Y0 - 1, X1 + 1, Y0), (X1, Y0, X1 + 1, Y1), (X0 - 1, Y0, X0, Y1), (X0, Y1, OX0, Y1 + .3), (OX1, Y1, X1, Y1 + .3)): block(x0, y0, x1, y1)
def portal(k, h, block):
    """The way through: a steel frame let into the brick, and the piece of hull that closes it, rolled aside on its rail."""
    m, w, ym = (OX0 + OX1) / 2, OX1 - OX0, Y1 + .15
    for x, s in ((OX0, 1), (OX1, -1)): k.box(.05, .40, OZ1 - F, x + s * .025, ym, (F + OZ1) / 2, "steel", .006, 1); [k.box(.14, .03, OZ1 - F + .12, x - s * .045, ym + q * .195, (F + OZ1) / 2 + .06, "steel", .006, 1) for q in (-1, 1)]; [h["rivets"](k, [(x - s * .06, ym + q * .212, F + .18 + .31 * i) for i in range(8)], .012) for q in (-1, 1)]
    k.box(w, .40, .05, m, ym, OZ1 - .025, "steel", .006, 1); [k.box(w + .28, .03, .20, m, ym + q * .195, OZ1 + .06, "steel", .006, 1) for q in (-1, 1)]; k.box(w + .28, .05, .022, m, ym + .20, OZ1 + .17, "orange", .005, 1); k.box(w - .10, .02, .010, m, ym, OZ1 - .055, "strip"); k.light("AREA", 6, h["WARM"], w - .3, T(m, ym, OZ1 - .07), size_y=.05, spread=120)
    k.box(w, .36, .022, m, ym, F - .006, "steel", .003, 1); [k.box(w, .012, .006, m, ym + q * .165, F + .004, "brass") for q in (-1, 1)]
    # the door: hull plate in a steel frame, on two wheels
    y = Y1 - .13; W, H = 3.72, 2.44; c = X0 + .10 + W / 2; z = F + .03 + H / 2; rail = F + H + .15; k.box(OX1 - X0 + .1, .022, .085, (OX1 + X0) / 2 + .1, y + .015, rail, "steel", .004, 1); [k.box(.05, .11, .05, x, y + .07, rail, "steel", .004, 1) for x in (X0 + .3, X0 + 2.1, OX0 + .1, OX0 + 1.9, OX1 - .1)]
    cols = [("orange", 1.30), ("oxide", .98), ("orange", 1.36)]; x = c - W / 2 + .04
    for i, (mt, cw) in enumerate(cols):
        for j, (z0, z1) in enumerate(((-1.18, -.36 + .22 * (i % 2)), (-.36 + .22 * (i % 2), 1.18))): k.box(cw - .006, .030 + .008 * ((i + j) % 2), z1 - z0 - .006, x + cw / 2, y, z + (z0 + z1) / 2, mt, .006, 1); h["rivets"](k, [(x + cw * q / 6, y - .020 - .004 * ((i + j) % 2), z + zz) for q in (.5, 1.5, 2.5, 3.5, 4.5, 5.5) for zz in (z0 + .05, z1 - .05)], .011, "steel")
        x += cw
    P = lambda zz=0.0: T(c, y - .0195 - zz, z) @ R(90, 0, 0); X = c - W / 2 + .04 - c      # worn where it is touched: along the seams, at the bottom, round the handle
    for i, (mt, cw) in enumerate(cols):
        zz = -.36 + .22 * (i % 2); hi = .004 * (i % 2); lo = .004 * ((i + 1) % 2); chips(k, (X, -1.14), (X + cw, -1.14), (0, 1), 26, 30 + i, 1.5, .0015, P(hi)); chips(k, (X, zz - .004), (X + cw, zz - .004), (0, -1), 10, 40 + i, 1.0, .0015, P(hi)); chips(k, (X, zz + .004), (X + cw, zz + .004), (0, 1), 8, 50 + i, 1.0, .0015, P(lo)); chips(k, (X + cw - .004, -1.1), (X + cw - .004, zz), (-1, 0), 9, 60 + i, 1.1, .0015, P(hi)); chips(k, (X + cw - .004, zz), (X + cw - .004, 1.1), (-1, 0), 9, 70 + i, 1.0, .0015, P(lo)); X += cw
    for s in (-1, 1): k.box(.09, .07, H, c + s * (W / 2 - .045), y, z, "steel", .008, 1); k.box(W, .07, .09, c, y, z + s * (H / 2 - .045), "steel", .008, 1)
    with k.push(T(c, y - .041, z)): stroke(k, [(-1.75, -.95), (1.75, .35)], .20, "cream", rot=R(90)); stroke(k, [(-1.75, -1.24), (1.75, .06)], .05, "cream", rot=R(90))
    for x in (c - 1.35, c + 1.35): k.cyl(.105, .03, x, y - .012, rail + .045, "orange", 28, rot=R(90), bevel=.006); k.cyl(.03, .05, x, y - .014, rail + .045, "brass", 14, rot=R(90)); k.box(.07, .014, .34, x, y - .034, rail - .10, "steel", .004, 1)
    k.pipe([(c + W / 2 - .20, y - .04, z - .22), (c + W / 2 - .20, y - .11, z - .22), (c + W / 2 - .20, y - .11, z + .22), (c + W / 2 - .20, y - .04, z + .22)], .014, "brass", 10, .03); block(X0, Y1 - .20, OX0, Y1)
def stroke(k, pts, w, mat, rot=None, lift=0.0):
    """A painted line: flat, w wide, along the points in the x-y plane."""
    P = [Vector((*p, 0)) for p in pts]; L, Q = [], []
    for i, p in enumerate(P):
        a, b = (P[i] - P[i - 1]).normalized() if i else None, (P[i + 1] - P[i]).normalized() if i < len(P) - 1 else None; d = ((a or b) + (b or a)).normalized(); n = Vector((-d.y, d.x, 0)) * w / 2 / max(.5, d.dot(a or b)); L.append(p + n); Q.append(p - n)
    rows(k, [[(*v[:2], lift) for v in Q], [(*v[:2], lift) for v in L]], mat, smooth=False, m=rot)
# ------------------------------------------------------------------ the table
def outline(off=0.0, r=RAD, back=BACK, rc=.16, n=44, a0=0.0, a1=pi):
    """The table's edge from above, counter-clockwise from the right end of the straight side, moved in or out by off."""
    c = rc + off; R_, b = r - rc, back - rc; arc = lambda x, y, q, t0, t1, m: [(x + q * cos(t0 + (t1 - t0) * i / m), y + q * sin(t0 + (t1 - t0) * i / m)) for i in range(m + 1)]
    return arc(-R_, b, c, pi / 2, pi, 6) + arc(0, 0, r + off, pi, 2 * pi, n) + arc(R_, b, c, 0, pi / 2, 6)
def hit(poly, a):
    """Where a ray from the middle leaves the shape."""
    d = Vector((cos(a), sin(a))); best = None
    for p, q in zip(poly, poly[1:] + poly[:1]):
        p, e = Vector(p), Vector(q) - Vector(p); den = d.x * e.y - d.y * e.x
        if abs(den) < 1e-9: continue
        t = (p.x * e.y - p.y * e.x) / den; u = (p.x * d.y - p.y * d.x) / den
        if t > 0 and -1e-6 <= u <= 1 + 1e-6: best = max(best or 0, t)
    return d * best
def table(k, h, block):
    rnd = random.Random(4); WARM = h["WARM"]; wx, wy, wm = WELL
    with k.push(AT):
        # the foot: the bell of an engine, cooling pipes and all, standing on its wide end
        bell = [(.015, .640), (.06, .625), (.14, .575), (.22, .505), (.30, .415), (.37, .325), (.42, .270), (.46, .245), (.50, .250), (.55, .300), (.60, .380), (.64, .430)]; k.lathe([(0, .012), (.74, .012), (.74, .030), (.70, .036), (0, .036)], 0, -.05, 0, "steel", 56)
        with k.push(T(0, -.05, .02)):
            k.lathe([(r - .010, z) for z, r in bell], mat="dark", n=48); N = 54
            for i in range(N): a = 2 * pi * i / N; k.pipe([(cos(a) * r, sin(a) * r, z) for z, r in bell], .0135, "raw", 5)
            for z, r, t in ((.02, .650, .016), (.255, .478, .011), (.46, .258, .014)): torus(k, r, t, z=z, mat="steel", n=56, m=8)
            torus(k, .620, .034, z=.140, mat="brass", n=56, m=12); [k.pipe([(cos(a) * .618, sin(a) * .618, .165), (cos(a) * .60, sin(a) * .60, .235), (cos(a) * .505, sin(a) * .505, .262)], .011, "brass", 7, .03) for a in (2 * pi * i / 9 for i in range(9))]
            a = math.radians(-118); k.pipe([(cos(a) * .62, sin(a) * .62, .14), (cos(a) * .78, sin(a) * .78, .14), (cos(a) * .80, sin(a) * .80, .40), (cos(a) * .46, sin(a) * .46, .60)], .022, "brass", 10, .07); torus(k, .036, .009, cos(a) * .795, sin(a) * .795, .30, "steel", 16, 6)
            k.lathe([(.44, .635), (.50, .640), (.50, .665), (0, .665)], mat="steel", n=48); h["rivets"](k, [(cos(a) * .47, sin(a) * .47, .637) for a in (2 * pi * i / 18 for i in range(18))], .012)
        for i in range(11):                                              # arms that carry the top
            a = pi + pi * i / 10; e = 1.44; p, q = Vector((cos(a) * .42, sin(a) * .42 - .05, 0)), Vector((cos(a) * e, sin(a) * e, 0)); d = q - p; n = Vector((-d.y, d.x, 0)).normalized() * .009; rows(k, [[p + n * s + Vector((0, 0, z)) for s, z in ((-1, .68), (-1, .60), (1, .60), (1, .68))], [q + n * s + Vector((0, 0, z)) for s, z in ((-1, .68), (-1, .655), (1, .655), (1, .68))]], "steel", True, False)
        for x in (-1.1, -.38, .38, 1.1): k.box(.018, .98, .06, x, .30, .655, "steel")
        for s in (-1, 1): k.box(.07, .07, .66, s * 1.22, .60, .33, "steel", .008, 1); k.box(.16, .16, .016, s * 1.22, .60, .012, "steel", .003, 1); k.pipe([(s * 1.22, .60, .13), (s * .60, .12, .13)], .014, "steel", 8)
        # a rail for your feet, as at a good bar
        A = [pi + math.radians(14) + (pi - math.radians(28)) * i / 40 for i in range(41)]; k.pipe([(cos(a) * 1.20, sin(a) * 1.20, .15) for a in A], .019, "brass", 12)
        for i in (0, 8, 16, 24, 32, 40): a = A[i]; k.pipe([(cos(a) * 1.20, sin(a) * 1.20, .15), (cos(a) * 1.10, sin(a) * 1.10, .10), (cos(a) * 1.08, sin(a) * 1.08, .01)], .010, "steel", 8, .03); k.cyl(.035, .010, cos(a) * 1.08, sin(a) * 1.08, .010, "steel", 14); k.ball(.024, cos(a) * 1.20, sin(a) * 1.20, .15, "brass", 10, 8)
        # the body under the top: a ring of oak staves with a line of light below it
        O = outline(-.035); prism(k, outline(-.05), .672, .735, "dark"); L = [0]; [L.append(L[-1] + (Vector(q) - Vector(p)).length) for p, q in zip(O, O[1:])]; n = int(L[-1] / .058); j = 0; k.loc = True
        for i in range(n):
            t = (i + .5) * L[-1] / n
            while L[j + 1] < t: j += 1
            p, q = Vector(O[j]), Vector(O[j + 1]); d = q - p; c = p + d * ((t - L[j]) / d.length); a = math.degrees(math.atan2(d.y, d.x)); k.box(.108, .020, .050, c.x, c.y, .690, "walnut", .005, 1, rot=R(0, 0, a) @ R(0, 90, 0))
        for i in range(24): x = -1.40 + i * 2.8 / 23; k.box(.108, .020, .114, x, BACK - .035, .690, "walnut", .005, 1, rot=R(0, 90, 0)) if not (.42 < abs(x) < 1.12) else None
        k.loc = False
        for s in (-1, 1):                                                # two drawers on the Dungeon Master's side
            k.box(.70, .03, .108, s * .77, BACK - .028, .690, "wood", .006, 1); k.pipe([(s * .77 - .09, BACK - .010, .69), (s * .77 - .09, BACK + .016, .69), (s * .77 + .09, BACK + .016, .69), (s * .77 + .09, BACK - .010, .69)], .006, "brass", 8, .012); k.box(.10, .004, .032, s * .77 - .22, BACK - .011, .70, "brass", .001, 1)
        rows(k, [[(x, y, z) for x, y in outline(o)] for o, z in ((-.062, .6345), (-.080, .6345))], "tube", smooth=False)
        for a in SEATS: a = math.radians(a - 90); k.light("AREA", 1.1, WARM, .5, T(cos(a) * 1.5, sin(a) * 1.5, .62), size_y=.05, spread=150)
        # the top: oak laid like the slices of a cake, a hair of brass between them, round the well for the map
        inner = outline(-RAIL + .01); well = [(-wx, wm - wy), (wx, wm - wy), (wx, wm + wy), (-wx, wm + wy)]; c0 = math.atan2(wm + wy, wx); S = 2 * pi - pi + 2 * c0; N = 18; prism(k, outline(-.02), .735, .7555, "brass")
        corner = [math.atan2(y, x) % (2 * pi) for x, y in well]
        for i in range(N):
            a, b = pi - c0 + S * i / N, pi - c0 + S * (i + 1) / N; e = .0016; m = (a + b) / 2; aa = [a] + [c for c in (corner[0], corner[1]) if a + 1e-3 < c < b - 1e-3] + [b]; ii = [hit(well, t) for t in aa]; oo = [hit(inner, t) for t in sorted([a + (b - a) * j / 4 for j in range(5)] + [t for p in inner if p[1] > .3 for t in [math.atan2(p[1], p[0]) + (2 * pi if p[0] > 0 else 0)] if a + 1e-3 < t < b - 1e-3])]
            t = Vector((-sin(m), cos(m))); poly = ii + oo[::-1]; cen = sum(poly, Vector((0, 0))) / len(poly); poly = [p - t * (e if (p - cen).dot(t) > 0 else -e) for p in poly]
            if sum(p.x * q.y - q.x * p.y for p, q in zip(poly, poly[1:] + poly[:1])) < 0: poly = poly[::-1]
            k.loc = True; M = R(0, 0, math.degrees(m)); inv = M.inverted(); prism(k, [(inv @ Vector((*p, 0))).to_2d() for p in poly], .74, TOP, "wood", .0016, m=M); k.loc = False
        # the Dungeon Master's side: a desk of its own with a leather top
        dm = [(-wx, wm + wy), (wx, wm + wy)] + [tuple(p) for p in outline(-.004) if p[1] > wm + wy and p[0] > 0 and p[1] / p[0] > math.tan(c0)] + [tuple(p) for p in outline(-.004) if p[1] > wm + wy and p[0] < 0 and p[1] / -p[0] > math.tan(c0)]
        e = [hit(outline(-.004), t) for t in (c0, pi - c0)]; dm = [(-wx, wm + wy), (wx, wm + wy), tuple(e[0])] + dm[2:] + [tuple(e[1])]; k.loc = True; prism(k, [(x, y) for x, y in dm], .74, TOP, "wood", .003); k.loc = False
        for s in (-1, 1):                                                # the short piece between the end of the padded rail and that desk
            t = c0 if s > 0 else pi - c0; side = lambda o: sorted([p for p in outline(o) if p[0] * s > .5 and p[1] > .31 and p[1] < abs(p[0]) * math.tan(c0)], key=lambda p: p[1]); a_, b_ = side(-.004), side(-RAIL + .01); poly = [(s * (RAD - RAIL + .01), .31), (s * (RAD - .004), .31)] + a_ + [tuple(hit(outline(-.004), t)), tuple(hit(inner, t))] + b_[::-1]
            k.loc = True; prism(k, poly if s > 0 else poly[::-1], .74, TOP + .0004, "walnut", .002); k.loc = False
        k.box(1.10, .26, .006, 0, .640, TOP + .002, "leather", .003, 1); k.box(1.12, .28, .003, 0, .640, TOP + .001, "brass", .001, 1)
        # the well: brass lip, dark bed. The map itself is put in by the page
        b = .762; [k.box(.028, 2 * wy + .010, .020, s * (wx - .012), wm, TOP - .006, "brass", .004, 2) for s in (-1, 1)]; [k.box(2 * wx + .010, .028, .020, 0, wm + s * (wy - .012), TOP - .006, "brass", .004, 2) for s in (-1, 1)]
        k.quad([(-.77, wm - .52, TOP - .0035), (.77, wm - .52, TOP - .0035), (.77, wm + .52, TOP - .0035), (-.77, wm + .52, TOP - .0035)], "mat"); [k.lathe([(0, .012), (.010, .011), (.013, .006), (.013, 0)], sx * (wx - .012), wm + sy * (wy - .012), TOP + .003, "steel", 12) for sx in (-1, 1) for sy in (-1, 1)]
        k.anchor("game_map", T(0, wm, TOP - .001) @ R(90, 0, 180), w=1.5, h=1.0); k.anchor("game_table", T(0, 0, TOP), r=RAD, top=TOP, back=BACK)
        # the rail: oak outside, padded leather to lean on, brass where it ends
        E = [p for p in range(len(O)) if O[p][1] < .30]; seg = lambda o: [(-RAD - o, .30)] + [outline(o)[i] for i in E] + [(RAD + o, .30)]; prof = ((0, .740), (.004, .775), (-.004, .792), (-.020, .797), (-.024, .800), (-.040, .812), (-.066, .817), (-.092, .812), (-.108, .800), (-.112, .797), (-.122, .795), (-RAIL, .788), (-RAIL, .752))
        for a, b, m in ((0, 5, "walnut"), (4, 10, "leather"), (9, 13, "walnut")): rows(k, [[(x, y, z) for x, y in seg(o)] for o, z in prof[a:b]], m)
        for s in (-1, 1): k.box(RAIL + .012, .016, .085, s * (RAD - RAIL / 2), .304, .778, "brass", .006, 2)
        cups = ("orange", "blue", "cream", "enamel")
        for i, s in enumerate(SEATS):
            with k.push(R(0, 0, s)):
                k.anchor("game_seat", T(0, -SEATR, 0), i=i, seat=.47); k.anchor("game_tray", T(0, -1.27, TOP + .006) @ R(90, 0, 180), w=.40, h=.25, i=i); m = ("brass", "steel", "wood", "orange")[i]
                k.box(.424, .274, .006, 0, -1.27, TOP + .002, "felt"); [k.box(.014, .30, .026, x * .217, -1.27, TOP + .013, m, .004, 1) for x in (-1, 1)]; [k.box(.448, .014, .026, 0, -1.27 + y * .143, TOP + .013, m, .004, 1) for y in (-1, 1)]; k.box(.030, .004, .012, 0, -1.4205, TOP + .013, "brass" if i else "cream", .001, 1)
            with k.push(R(0, 0, s + 13.5) @ T(0, -(RAD - .062), 0)):     # a cup holder let into the rail at every right hand
                k.lathe([(.056, .800), (.056, .822), (.050, .826), (.045, .822), (.045, .800)], mat="brass", n=28); k.cyl(.045, .004, 0, 0, .817, "dark", 24)
                with k.push(T(0, 0, .775) @ R(0, 0, 40 + 70 * i)): h["mug"](k, cups[i])
        # what they left lying: nobody clears this table
        def place(s, x, y, a=0): return k.push(R(0, 0, s) @ T(x, -1.27 + y, TOP) @ R(0, 0, a))
        with place(-66, -.36, .05, 14): k.box(.17, .23, .022, 0, 0, .012, "leather", .004, 1); k.box(.162, .222, .016, .003, 0, .012, "paper"); k.box(.012, .24, .024, .05, 0, .0125, "orange", .002, 1); k.cyl(.004, .15, .01, .01, .027, "blue", 6, rot=R(90, 0, 25))
        with place(-66, .33, .06, -20): k.lathe([(0, 0), (.045, 0), (.062, .030), (.066, .046), (.061, .046), (.055, .028), (0, .010)], mat="enamel", n=24); [k.ball(.011, cos(q * 2.4) * .026, sin(q * 2.4) * .026, .030 + .004 * (q % 3), "clay", 8, 6) for q in range(9)]
        with place(22, .34, .07, -9): [k.box(.11, .16, .004, .004 * q, .003 * q, .003 + .005 * q, "paper", rot=R(0, 0, 4 * q)) for q in range(4)]; k.cyl(.004, .14, -.10, 0, .006, "red", 6, rot=R(90, 0, 8))
        with place(22, -.34, .06, 0): k.cyl(.036, .10, 0, 0, .05, "raw", 20, bevel=.004); [k.cyl(.0035, .15, .012 * cos(q * 1.3), .012 * sin(q * 1.3), .11, ("orange", "blue", "red", "wood", "wood")[q], 6, rot=R(8 * cos(q * 2.1), 9 * sin(q * 1.7), 0)) for q in range(5)]
        with place(66, -.36, .06, 24): [k.box(.12, .17, .030, 0, 0, .015 + .031 * q, ("red", "blue")[q], .004, 1, rot=R(0, 0, 8 * q)) for q in range(2)]
        with place(66, .33, .04, 0): k.lathe([(0, 0), (.030, 0), (.034, .012), (.012, .020), (.010, .050), (.026, .062), (.030, .080), (.026, .080), (.022, .066), (0, .060)], mat="brass", n=20)      # a small lamp made of a valve
        with place(-22, -.35, .07, 10): k.box(.150, .205, .005, 0, 0, .003, "wood", .002, 1); k.box(.138, .190, .002, 0, -.002, .0065, "paper"); k.box(.05, .014, .010, 0, .094, .009, "brass", .003, 1); k.cyl(.004, .14, .10, 0, .005, "orange", 6, rot=R(90, 0, -6))      # a clean sheet and a sharp pencil: yours
        # the screen: three plates of hull on brass hinges
        k.anchor("game_screen", T(0, .428, TOP + .142) @ R(0, 0, 180), w=.80, h=.25); k.box(.84, .012, .29, 0, .437, TOP + .145, "steel", .004, 1); [k.box(.86, .020, .016, 0, .437, TOP + z, "wood", .005, 1) for z in (.008, .286)]; [k.box(.016, .020, .29, s * .424, .437, TOP + .147, "wood", .005, 1) for s in (-1, 1)]
        for s in (-1, 1):
            with k.push(T(s * .436, .440, TOP) @ R(0, 0, s * 38)):
                k.box(.36, .012, .26, s * .19, 0, .134, "orange", .004, 1); k.box(.376, .020, .014, s * .19, 0, .007, "wood", .005, 1); k.box(.376, .020, .014, s * .19, 0, .268, "wood", .005, 1); k.box(.014, .020, .27, s * .376, 0, .137, "wood", .005, 1); h["rivets"](k, [(s * x, -.007, z) for x in (.04, .19, .34) for z in (.035, .235)], .006); chips(k, (s * .19 - .17, .017), (s * .19 + .17, .017), (0, 1), 7, 5 + s, .45, .0004, T(0, -.0062, 0) @ R(90, 0, 0)); chips(k, (s * .19 - .17, .258), (s * .19 + .17, .258), (0, -1), 6, 15 + s, .45, .0004, T(0, -.0062, 0) @ R(90, 0, 0))
            [k.cyl(.007, .05, s * .432, .441, TOP + z, "brass", 10) for z in (.07, .21)]
        k.box(.30, .004, .20, -.16, .449, TOP + .145, "paper"); k.box(.20, .004, .20, .17, .449, TOP + .145, "cream")
        # the Dungeon Master's things
        k.anchor("game_dm", T(0, DMY, 0) @ R(0, 0, 180), seat=.47)
        with k.push(T(.86, .60, TOP) @ R(0, 0, -16)): [k.box(.23, .30, t, .006 * q, 0, z + t / 2, m, .005, 1, rot=R(0, 0, 5 * q)) for q, (z, t, m) in enumerate(((0, .036, "red"), (.037, .030, "leather"), (.068, .034, "blue")))]
        with k.push(T(-.88, .60, TOP) @ R(0, 0, 12)):                    # a box of cards with a brass pull
            k.box(.34, .22, .10, 0, 0, .05, "wood", .008, 2); k.box(.30, .18, .02, 0, 0, .098, "dark"); [k.box(.022, .165, .09, -.13 + .026 * q, 0, .085 + .006 * (q % 3), ("paper", "cream", "paper", "orange")[q % 4 if q % 5 else 3]) for q in range(11)]; k.pipe([(-.04, .112, .05), (-.04, .130, .05), (.04, .130, .05), (.04, .112, .05)], .004, "brass", 6, .008)
        with k.push(T(-.46, .68, TOP)): h["mug"](k, "red")
    c = lambda x, y: (AT @ Vector((x, y, 0))).to_2d()                     # what can't be walked through: boxes can't be turned, so the table is a few of them
    for x, y, r in ((0, 0, .95), (0, -.75, .75), (-.9, -.35, .6), (.9, -.35, .6), (-1.0, .35, .5), (1.0, .35, .5), (0, .35, .5)): p = c(x, y); block(p.x - r, p.y - r, p.x + r, p.y + r, 1.2)
    for s in SEATS: p = (AT @ R(0, 0, s) @ Vector((0, -SEATR - .05, 0))); block(p.x - .27, p.y - .27, p.x + .27, p.y + .27, 1.2)
    p = AT @ Vector((0, DMY + .05, 0)); block(p.x - .32, p.y - .32, p.x + .32, p.y + .32, 1.2)
    # the rug: round and dark as the sky outside, so the lit table stands out against it
    for r, z, m in ((2.92, .008, "rug2"), (2.86, .011, "night"), (2.50, .0125, "orange"), (2.475, .014, "night")): k.cyl(r, .016, CX, CY, F + z - .008, m, 72)
def lamp(k, h):
    """One shade in the shape of the table, a bulb for each of the five who sit there, hanging from a chain hoist."""
    y, z, r = LAMP; WARM = h["WARM"]; O = lambda q, zz: [(x, yy, zz) for x, yy in outline(0, r * q, r * .52 * q, .10 * q, 36)]
    with k.push(AT @ T(0, y, 0)):
        lo, hi = z, z + .235; out = [(1, lo), (.985, lo + .035), (.90, lo + .10), (.76, lo + .165), (.62, lo + .205), (.50, hi), (.001, hi + .012)]; rows(k, [O(q, zz) for q, zz in out], "orange", True); rows(k, [O(q - .012 if q > .1 else q, zz - .012) for q, zz in out][::-1], "enamelin", True); rows(k, [O(q, zz) for q, zz in ((1.0, lo + .004), (1.014, lo + .002), (1.014, lo - .008), (.975, lo - .008), (.975, lo + .004))], "brass", True)
        for a in [math.radians(s - 90) for s in SEATS] + [pi / 2]: q = .33 if a != pi / 2 else .15; x_, y_ = cos(a) * q, sin(a) * q; k.cyl(.020, .07, x_, y_, hi - .09, "brass", 14, bevel=.004); k.ball(.036, x_, y_, hi - .150, "bulb", 16, 12, (1, 1, 1.12)); k.cyl(.007, .06, x_, y_, hi - .03, "brass", 8)
        k.lathe([(0, .0), (.10, 0), (.10, .03), (.04, .05), (.03, .10), (0, .10)], 0, -.06, hi + .008, "steel", 24)
        for a in (90, 210, 330): k.pipe([(cos(math.radians(a)) * .22, sin(math.radians(a)) * .22 - .06, hi + .01), (0, -.06, hi + .42)], .005, "steel", 6)
        k.anchor("game_lamp", T(0, 0, z) @ R(90, 0, 180), r=r); k.light("AREA", 34, LAMPLIGHT, r * 1.1, T(0, -.04, lo - .012), spread=110); k.light("SPOT", 210, LAMPLIGHT, .07, T(0, -.06, hi - .17), angle=122, blend=.55)
    p = AT @ Vector((0, y - .06, z + .235 + .42)); top = RIDGE - .36; q = Vector((p.x, p.y, F + 3.15)); links = int((q.z - .12 - p.z) / .045)
    k.pipe([(p.x, p.y, p.z + .03), (p.x, p.y, q.z)], .004, "steel", 5); [torus(k, .014, .0042, p.x, p.y, p.z + .02 + .045 * i, "steel", 10, 5, rot=R(90, 0, 90 * (i % 2))) for i in range(links)]; k.pipe([(p.x + cos(t) * .02, p.y, p.z - .01 + sin(t) * .026) for t in (pi * (.5 + 1.5 * i / 8) for i in range(9))], .006, "brass", 7)
    k.box(.17, .12, .17, q.x, q.y, q.z, "orange", .02, 3); k.cyl(.055, .14, q.x, q.y, q.z, "steel", 20, rot=R(90)); k.pipe([(q.x + .05, q.y, q.z - .06), (q.x + .06, q.y, q.z - .55), (q.x + .11, q.y, q.z - .60), (q.x + .13, q.y, q.z - .40), (q.x + .075, q.y, q.z - .06)], .004, "raw", 6, .06)
    e = EAVE + (RIDGE - EAVE) * (1 - abs(q.y - YM) / (Y1 - YM)) - .18; k.pipe([(q.x, q.y, q.z + .08), (q.x, q.y, e - .10)], .010, "steel", 8); k.box(1.15, .09, .12, -.85, q.y, e - .05, "steel", .006, 1)
# ------------------------------------------------------------------ five chairs, no two alike; the seat's front is +y, its top at .47
def chairs(k, h):
    r = random.Random(3); legs = ((0, .017), (.12, .021), (.30, .024), (.55, .018), (.60, .024), (.65, .018), (.85, .022), (1, .015)); spin = ((0, .008), (.45, .0125), (1, .008))
    k.loc = True
    with k.push(AT @ R(0, 0, SEATS[0]) @ T(0, -SEATR, 0)):               # yours: a bow-backed armchair, new leather, nothing on it
        k.box(.52, .48, .045, 0, 0, .418, "wood", .020, 3); k.box(.46, .42, .045, 0, .005, .450, "leather", .020, 3)
        for x in (-1, 1):
            for y in (-1, 1): turned(k, (x * .18, y * .17, .40), (x * .255, y * .235, .03), legs); k.lathe([(.015, .04), (.019, .036), (.017, 0), (0, 0)], x * .262, y * .242, 0, "brass", 12)
            k.pipe([(x * .222, .205, .22), (x * .222, -.205, .22)], .011, "wood", 8)
        k.pipe([(-.222, 0, .22), (.222, 0, .22)], .011, "wood", 8); arm = [(-.315, .20, .665), (-.318, .05, .672), (-.285, -.14, .684), (-.16, -.262, .694), (0, -.292, .698), (.16, -.262, .694), (.285, -.14, .684), (.318, .05, .672), (.315, .20, .665)]; bow(k, arm, .021, "wood", 12); [k.ball(.030, x * .315, .205, .665, "wood", 14, 10, (1, 1.2, .8)) for x in (-1, 1)]
        bow(k, [(-.262, -.185, .70), (-.225, -.275, .88), (-.12, -.325, .985), (0, -.335, 1.005), (.12, -.325, .985), (.225, -.275, .88), (.262, -.185, .70)], .016, "wood", 12)
        for i in range(-4, 5): x = i * .045; top = 1.0 - .012 * i * i * .55; turned(k, (x, -.205, .43), (x * 1.18, -.33 + .002 * i * i, top), spin, n=8)
        for x in (-1, 1): turned(k, (x * .225, .15, .43), (x * .315, .16, .665), legs, n=10); [turned(k, (x * .232, y, .43), (x * (.318 - .06 * q), y - .015, .674), spin, n=8) for q, y in ((0, .05), (.35, -.06))]
        k.box(.10, .006, .034, 0, -.232, .418, "brass", .002, 1)
    with k.push(AT @ R(0, 0, SEATS[1]) @ T(0, -SEATR, 0)):               # a tall ladder-back with somebody's blanket over it
        for x in (-1, 1):
            turned(k, (x * .215, -.20, 0), (x * .225, -.30, 1.17), ((0, .017), (.2, .020), (.38, .021), (.97, .018), (1, .012))); k.ball(.024, x * .2255, -.302, 1.185, "walnut", 12, 8); turned(k, (x * .225, .20, 0), (x * .215, .195, .475), ((0, .015), (.15, .021), (.9, .021), (1, .017)))
            for z in (.13, .27): k.pipe([(x * .222, .20, z), (x * .216, -.21, z + .02)], .011, "walnut", 8)
        for y, z in ((.20, .20), (-.215, .24)): k.pipe([(-.222, y, z), (.222, y, z)], .011, "walnut", 8)
        for i in range(4):                                               # a woven seat: four fields of cord that meet in the middle
            with k.push(T(0, 0, .458) @ R(0, 0, 90 * i)): rows(k, [[(-.235, -.225, -.022), (.235, -.225, -.022)], [(-.228, -.225, .004), (.228, -.225, .004)], [(-.150, -.150, .012), (.150, -.150, .012)], [(-.004, -.004, .006), (.004, -.004, .006)]], "rug2")
        for i, z in enumerate((.62, .77, .92, 1.07)): y = -.20 - .1 * z / 1.17 - .012; w = .195; rows(k, [[(x, y - .030 * (1 - (x / w) ** 2) + t, z + zz + .012 * (1 - (x / w) ** 2) * (zz > 0)) for x in (-w, -w * .6, -w * .2, w * .2, w * .6, w)] for t, zz in ((.006, -.032), (.006, .034), (-.006, .034), (-.006, -.032), (.006, -.032))], "walnut")
        cloth = []
        for t in range(15):
            u = t / 14; front = u < .40; s = (u / .40) if front else (u - .46) / .54; row = []
            for j in range(13):
                v = j / 12 - .5; f = .010 * sin(v * 19 + 1) * (.4 + 1.2 * abs(u - .43)); wide = .37 + .03 * sin(u * 5)
                if front: row.append((v * wide + .02, -.268 + f - .02 * (1 - s), 1.128 - (1 - s) * .34 + .010 * sin(v * 7)))
                elif u <= .46: row.append((v * wide + .02, -.312, 1.150 + .008 * sin(v * 9)))
                else: row.append((v * wide + .02 + .02 * s, -.352 - .03 * s + f * 1.5, 1.135 - s * .56 + .02 * sin(v * 6 + 2) * s))
            cloth.append(row)
        sheet(k, cloth, "denim", .005); [sheet(k, [cloth[i], [Vector(p).lerp(Vector(q), .35) for p, q in zip(cloth[i], cloth[i + 1])]], "cream", .0062) for i in (9, 11, 12)]
    with k.push(AT @ R(0, 0, SEATS[2]) @ T(0, -SEATR, 0)):               # bent tube and hull plate, with a tool bag on it
        for x in (-1, 1): k.pipe([(x * .20, -.285, .93), (x * .205, -.215, .47), (x * .205, .215, .43), (x * .225, .245, .014), (x * .225, -.25, .014)], .0135, "steel", 10, .10)
        k.pipe([(-.225, -.25, .014), (.225, -.25, .014)], .0135, "steel", 10); k.pipe([(-.20, -.285, .93), (.20, -.285, .93)], .0135, "steel", 10)
        rows(k, [[(x * .235, y, z - .045 * (1 - x * x) * q) for x in (-1, -.8, -.4, 0, .4, .8, 1)] for y, z, q in ((.262, .425, .1), (.255, .452, .2), (.20, .468, .3), (0, .470, .35), (-.17, .468, .3), (-.21, .478, .2))][::-1], "leather"); rows(k, [[(x * .235, y, z - .012 - .045 * (1 - x * x) * q) for x in (-1, -.8, -.4, 0, .4, .8, 1)] for y, z, q in ((.262, .425, .1), (.255, .452, .2), (.20, .468, .3), (0, .470, .35), (-.17, .468, .3), (-.21, .478, .2))], "leather")
        bk = [[(x * .225, y + .028 * (1 - x * x) * -1, z) for x in (-1, -.7, -.35, 0, .35, .7, 1)] for y, z in ((-.222, .62), (-.232, .66), (-.262, .86), (-.270, .90))]; rows(k, bk, "orange"); rows(k, [[(x, y - .008, z) for x, y, z in q] for q in bk][::-1], "orange"); h["rivets"](k, [(s * .20, -.226 - .02 * q, .66 + .10 * q) for s in (-1, 1) for q in (0, 1, 2)], .008, "brass")
        with k.push(T(.05, -.345, .62) @ R(7, 0, 0)): k.box(.30, .095, .24, 0, 0, 0, "ochre", .030, 3); k.box(.31, .105, .13, 0, -.002, .065, "ochre", .028, 3); [k.box(.022, .112, .17, s * .08, -.003, .03, "leather", .004, 1) for s in (-1, 1)]; [k.box(.030, .010, .026, s * .08, -.060, -.02, "brass", .003, 1) for s in (-1, 1)]; bow(k, [(-.145, .0, .10), (-.12, .035, .26), (0, .055, .325), (.12, .035, .26), (.145, 0, .10)], .009, "leather", 8)
    with k.push(AT @ R(0, 0, SEATS[3]) @ T(0, -SEATR, 0)):               # built for somebody large, out of shipping crates
        for x in (-1, 1): k.box(.045, .52, .075, x * .305, -.01, .375, "timber", .006, 1); k.box(.045, .52, .075, x * .305, -.01, .10, "timber", .006, 1); [k.box(.050, .085, .66 if y < 0 else .60, x * .300, y, .33 if y < 0 else .30, "timber", .006, 1, rot=R(-4 if y < 0 else 0, 0, 0)) for y in (-.235, .205)]; k.box(.075, .50, .030, x * .300, -.01, .622, "wood", .010, 2)
        [k.box(.60, .088, .024, 0, -.20 + .098 * i, .412, "timber", .005, 1) for i in range(5)]; [k.box(.655, .024, .105, 0, -.262 - .020 * i, .535 + .118 * i, "timber", .006, 1, rot=R(9, 0, 0)) for i in range(3)]; [k.box(.05, .03, .42, x * .24, -.300, .62, "timber", .005, 1, rot=R(9, 0, 0)) for x in (-1, 1)]
        [k.lathe([(0, .004), (.007, .003), (.008, 0)], x * .24, -.250 - .020 * i, .535 + .118 * i, "raw", 8, rot=R(-90 + 9)) for x in (-1, 1) for i in range(3)]; k.box(.52, .46, .065, 0, .005, .452, "moss", .030, 3); k.box(.50, .10, .30, 0, -.212, .640, "moss", .045, 3, rot=R(9)); [k.ball(.011, x, .005, .486, "moss", 8, 6, (1, 1, .5)) for x in (-.13, .13)]
        k.box(.20, .006, .07, 0, -.318, .771, "cream", rot=R(9)); k.box(.06, .008, .04, .05, -.319, .771, "orange", rot=R(9))
    with k.push(AT @ T(0, DMY, 0) @ R(0, 0, 180)):                       # the Dungeon Master's: high, deep and worn, on a turning foot
        k.lathe([(0, .02), (.28, .02), (.29, .036), (.11, .07), (.050, .10), (.045, .31), (.09, .345), (0, .345)], mat="brass", n=40); k.box(.60, .56, .05, 0, -.01, .372, "walnut", .018, 2)
        for i in range(4): k.box(.136, .54, .085, -.204 + .136 * i, .005, .430, "wine", .034, 3)
        for i in range(4): x = -.204 + .136 * i; [k.box(.136, .085, .285, x, -.262 - .034 * q, .575 + .262 * q, "wine", .036, 3, rot=R(7, 0, 0)) for q in range(3)]
        with k.push(T(0, -.325, .84) @ R(7, 0, 0)): k.box(.60, .035, .92, 0, -.035, -.02, "walnut", .016, 2); k.box(.64, .075, .05, 0, -.005, .455, "walnut", .018, 3); [k.box(.040, .10, .90, s * .300, .005, -.01, "walnut", .014, 2) for s in (-1, 1)]; [k.lathe([(0, .010), (.012, .007), (.014, 0)], s * .300, .056, .43 - .108 * q, "brass", 10, rot=R(-90)) for s in (-1, 1) for q in range(8)]
        for s in (-1, 1): k.pipe([(s * .315, -.26, .66), (s * .325, .19, .655), (s * .315, .20, .42), (s * .29, .17, .375)], .016, "steel", 10, .06); k.box(.075, .40, .035, s * .325, -.03, .682, "wine", .016, 3)
    k.loc = False
# ------------------------------------------------------------------ the board that swings out of the wall
def board(k, h, block):
    x, y, a, w, hh, z = WALL; W, H = w + .22, hh + .22
    with k.push(T(x, y, z) @ R(0, 0, a + 90)):                            # local: -y looks at the table
        k.box(w + .06, .02, hh + .06, 0, .012, 0, "dark", .004, 1); k.anchor("game_wall", T(0, 0, 0) @ R(0, 0, 180), w=w, h=hh); [k.box(W, .07, .10, 0, .020, s * (H / 2 - .045), "walnut", .014, 2) for s in (-1, 1)]; [k.box(.10, .07, H - .17, s * (W / 2 - .05), .020, 0, "walnut", .014, 2) for s in (-1, 1)]
        for sx in (-1, 1):
            for sz in (-1, 1): X, Z = sx * (W / 2 - .075), sz * (H / 2 - .07); k.box(.17, .008, .13, X, -.018, Z, "brass", .003, 1); h["rivets"](k, [(X + p, -.023, Z + q) for p in (-.055, .055) for q in (-.035, .035)], .007, "steel")
        k.box(W, .03, .05, 0, .075, 0, "steel", .006, 1); [k.box(.06, .05, H, q, .08, 0, "steel", .006, 1) for q in (-1.2, 0, 1.2)]; [k.box(math.hypot(1.2, H - .2), .02, .045, q, .085, 0, "steel", .004, 1, rot=R(0, s * math.degrees(math.atan2(H - .2, 1.2)), 0)) for q, s in ((-.6, 1), (.6, -1))]; n = 26; [k.box(.095, .014, H - .20, -W / 2 + .13 + (W - .26) * i / (n - 1), .050, 0, "slat", .003, 1) for i in range(n)]
        k.box(W - .3, .09, .022, 0, -.045, -H / 2 + .012, "walnut", .006, 1); [k.cyl(.010, .10, q, -.05, -H / 2 + .034, m, 8, rot=R(0, 90, 12 * i)) for i, (q, m) in enumerate(((.9, "cream"), (1.06, "orange"), (1.2, "cream")))]; k.box(.13, .05, .035, .62, -.05, -H / 2 + .04, "felt", .008, 1)
        k.box(W - .5, .05, .045, 0, -.20, H / 2 + .10, "steel", .010, 1); k.box(W - .6, .022, .008, 0, -.205, H / 2 + .076, "strip"); [k.box(.03, .24, .03, q, -.09, H / 2 + .10, "steel", .005, 1) for q in (-1.2, 1.2)]; k.light("AREA", 5, h["WARM"], W - .7, T(0, -.235, H / 2 + .05) @ R(-14, 0, 0), size_y=.05, spread=130)
        hx = W / 2 + .06; k.cyl(.045, z - F + H / 2 + .22, hx, .03, -(z - F) / 2 + H / 4 + .11, "steel", 18); [k.cyl(.060, .16, hx, .03, q, "brass", 20, bevel=.008) for q in (-.70, .70)]; [k.box(.16, .035, .11, hx - .09, .045, q, "steel", .006, 1) for q in (-.70, .70)]
        ox = -W / 2 + .10; k.box(.07, .06, z - F - H / 2 - .06, ox, .03, -(z - F) + (z - F - H / 2) / 2 + .05, "steel", .008, 1); k.cyl(.060, .035, ox, .03, -(z - F) + .064, "rubber", 24, rot=R(90)); k.cyl(.030, .040, ox, .03, -(z - F) + .064, "brass", 14, rot=R(90))
        hinge, far = k.M @ Vector((hx, .03, 0)), k.M @ Vector((ox, .03, 0))
    r = math.hypot(far.x - hinge.x, far.y - hinge.y); t0 = math.atan2(far.y - hinge.y, far.x - hinge.x); arc = [(hinge.x + r * cos(t), hinge.y + r * sin(t)) for t in (t0 + math.radians(d) for d in range(-26, 47, 3))]; arc = [p for p in arc if p[0] > X0 + .75 and p[1] > Y0 + .1]
    rows(k, [[(hinge.x + (r + o) * cos(math.atan2(py - hinge.y, px - hinge.x)), hinge.y + (r + o) * sin(math.atan2(py - hinge.y, px - hinge.x)), F + zz) for px, py in arc] for o, zz in ((-.035, 0), (-.030, .006), (.030, .006), (.035, 0))], "brass", smooth=False)
    for q in (F + .25, F + 2.55): k.box(.10, abs(Y0 - hinge.y) + .02, .06, hinge.x, (Y0 + hinge.y) / 2, q, "steel", .006, 1); k.box(.22, .02, .20, hinge.x, Y0 + .012, q, "steel", .004, 1)
    c, s = cos(math.radians(a + 90)), sin(math.radians(a + 90)); [block(x + c * t - .24, y + s * t - .24, x + c * t + .24, y + s * t + .24, 3) for t in (-1.5, -1.1, -.7, -.3, .1, .5, .9, 1.3, 1.6)]
# ------------------------------------------------------------------ the long shelf: what a crew needs for a game that never ends
def shelves(k, h, block):
    r = random.Random(21); W, WARM, CW = 5.60, h["WARM"], 1.12
    with k.push(T(-1.15, Y0, F) @ R(0, 0, 180)):                          # local: -y looks into the room, x to the left as you look at it
        n0 = len(k.f)
        for i in range(6): k.box(.045, .34, 1.74, -W / 2 + CW * i, -.17, 1.61, "walnut", .004, 1)
        k.box(W + .10, .50, .05, 0, -.25, .745, "walnut", .010, 2); k.box(W + .06, .37, .05, 0, -.185, 2.485, "walnut", .010, 2); k.box(W, .44, .62, 0, -.22, .40, "steel", .006, 1); k.box(W - .1, .38, .09, 0, -.20, .045, "dark")
        for i in range(5):                                               # wide flat drawers for maps, deeper ones for boxes
            x = -W / 2 + CW * (i + .5); d = (5, 3, 3, 3, 5)[i]; zh = .60 / d
            for j in range(d):
                z = .105 + zh * (j + .5); k.box(CW - .05, .022, zh - .016, x, -.447, z, "walnut", .005, 1); [k.pipe([(x + s * .28 - .05, -.456, z), (x + s * .28 - .05, -.476, z), (x + s * .28 + .05, -.476, z), (x + s * .28 + .05, -.456, z)], .005, "brass", 6, .01) for s in (-1, 1)]; k.box(.11, .004, .042, x, -.460, z, "brass", .001, 1); k.box(.095, .002, .030, x, -.4625, z, "paper")
        levels = {0: (1.18, 1.62, 2.05), 1: (1.18, 1.62, 2.05), 2: (1.62, 2.05), 3: (1.18, 1.62, 2.05), 4: (2.05,)}
        for i, zz in levels.items(): x = -W / 2 + CW * (i + .5); [k.box(CW - .045, .32, .030, x, -.165, z, "walnut", .004, 1) for z in zz]
        def lit(i, z, p=1.4): x = -W / 2 + CW * (i + .5); k.box(CW - .10, .014, .008, x, -.300, z - .020, "strip"); k.light("AREA", p, WARM, CW - .2, T(x, -.285, z - .03) @ R(-24, 0, 0), size_y=.03, spread=150)
        for i in range(5): lit(i, 2.462); lit(i, 2.05, 1.8)
        lit(2, 1.62, 4); lit(1, 1.62, 1.6); lit(3, 1.62, 1.6); lit(0, 1.62, 1.6)
        def boxes(x0, x1, z, top):                                       # games in flat boxes, lying on top of each other
            x = x0
            while x < x1 - .26:
                w = r.uniform(.24, .32); zz = z
                while zz < top - .07: t = r.uniform(.045, .075); k.box(w, .25, t, x + w / 2 + r.uniform(-.01, .01), -.17, zz + t / 2, r.choice(("red", "blue", "cream", "orange", "enamel", "moss", "wine", "ochre", "dark")), .004, 1, rot=R(0, 0, r.uniform(-4, 4))); zz += t + .001
                x += w + r.uniform(.03, .06)
        def cases(x0, x1, z):                                            # boxes for miniatures: oak with a brass label, a few made of hull
            x = x0
            while x < x1 - .20: w = r.uniform(.21, .27); hh = r.uniform(.17, .25); m = r.choice(("wood", "leather", "orange", "steel")); k.box(w, .27, hh, x + w / 2, -.17, z + hh / 2, m, .006, 1); k.box(w + .008, .278, .022, x + w / 2, -.17, z + hh * .74, "dark" if m != "steel" else "orange", .002, 1); k.box(.07, .004, .035, x + w / 2, -.308, z + hh * .40, "brass", .001, 1); k.box(.030, .016, .034, x + w / 2, -.312, z + hh * .74, "brass", .003, 1); x += w + r.uniform(.015, .04)
        B = lambda i: (-W / 2 + CW * i + .045, -W / 2 + CW * (i + 1) - .045); bk = lambda i, z, top, a=0, b=1: (lambda x0, x1: books(k, x0 + (x1 - x0) * a, x0 + (x1 - x0) * b, z, r, top - z, y=-.17))(*B(i))
        bk(0, .772, 1.17); cases(*B(0), 1.197); bk(0, 1.637, 2.04, .34, 1); bk(0, 2.067, 2.45, 0, .6)
        cases(*B(1), .772); bk(1, 1.197, 1.61, 0, .72); boxes(*B(1), 1.637, 2.0); bk(1, 2.067, 2.45, .3, 1)
        bk(2, 1.637, 2.04, 0, .62); boxes(*B(2), 2.067, 2.42)
        boxes(*B(3), .772, 1.12); bk(3, 1.197, 1.61, .2, 1); cases(*B(3), 1.637); bk(3, 2.067, 2.45, 0, .8)
        with k.push(T(B(1)[1] - .17, -.17, 1.197)): h["plant"](k, .30, 10, .06, 9, .16)
        with k.push(T(B(0)[0] + .16, -.17, 1.637)): globe(k)
        with k.push(T(B(2)[1] - .18, -.18, 1.637)): h["plant"](k, .33, 11, .07, 24, .20)
        with k.push(T(B(4)[0] + .20, -.17, 2.067)): h["plant"](k, .36, 12, .08, 13, .26)
        cases(B(4)[0] + .45, B(4)[1], 2.067)
        # rolled maps, in a lattice
        x0, x1 = B(4); z0, z1 = .772, 2.03; n = 4; c = (x1 - x0) / n; m = round((z1 - z0) / c); cz = (z1 - z0) / m
        for i in range(n):
            for j in range(m + 1):
                X, Z = x0 + c * (i + .5), z0 + cz * j; L = math.hypot(c, cz) / 2; q = math.degrees(math.atan2(cz, c))
                for s in (-1, 1):
                    for d in ((1,) if j == 0 else (-1,) if j == m else (-1, 1)): k.box(L, .28, .012, X + s * c / 4, -.17, Z + d * cz / 4, "walnut", .002, 1, rot=R(0, s * d * q, 0))
        for i in range(n):
            for j in range(m):
                for q in range(r.choice((1, 2, 3, 3))):
                    X, Z = x0 + c * (i + .5) + ((q % 2) * 2 - 1) * .030 * (q < 2) , z0 + cz * (j + .5) - .075 + .046 * (q > 1); rr = r.uniform(.020, .029); y = r.uniform(-.24, -.15); k.lathe([(rr, -.17), (rr, .17), (rr * .55, .17), (rr * .5, .12), (0, .12)], X, y, Z, r.choice(("paper", "paper", "cream", "blue", "rug2")), 12, rot=R(90)); k.cyl(rr + .002, .014, X, y - r.uniform(.05, .13), Z, r.choice(("red", "brass", "orange", "leather")), 12, rot=R(90)) if r.random() < .8 else None
        with k.push(T(-W / 2 + CW * 2.5, -.17, .772)): towers(k, h)
        with k.push(T(W / 2 - .30, -.26, .772) @ R(0, 0, 15)): k.box(.30, .22, .035, 0, 0, .018, "wine", .005, 1); k.box(.27, .20, .035, .01, 0, .053, "moss", .005, 1, rot=R(0, 0, -9))
        cull(k, n0, lambda c, n: n.y < -.98 and c.y < Y0 + .05)
    block(-1.15 - W / 2 - .05, Y0, -1.15 + W / 2 + .05, Y0 + .50, 2.5); k.anchor("loft_shelf", T(-1.15, Y0 + .9, F) @ R(0, 0, 180))
def globe(k):
    """The planet outside, as somebody turned it out of wood."""
    k.lathe([(0, 0), (.075, 0), (.075, .012), (.02, .022), (.012, .05)], mat="oak", n=24); k.ball(.082, 0, 0, .165, "clay", 28, 18); torus(k, .096, .004, 0, 0, .165, "brass", 32, 6, rot=R(90, 0, 0) @ R(0, 0, 0)); torus(k, .0835, .0022, 0, 0, .165, "cream", 32, 5, rot=R(22, 0, 0)); k.pipe([(0, 0, .05), (0, 0, .075)], .005, "brass", 8)
def towers(k, h):
    """Five dice towers, each made of whatever the ship had: a die goes in at the top and rolls out at the front."""
    def tray(x, m="steel"): k.box(.135, .115, .010, x, -.060, .009, m, .003, 1); [k.box(.008, .115, .022, x + s * .064, -.060, .020, m, .002, 1) for s in (-1, 1)]; k.box(.135, .008, .022, x, -.116, .020, m, .002, 1); k.box(.118, .100, .003, x, -.060, .0150, "felt")
    k.box(.96, .27, .012, 0, 0, .006, "oak", .003, 1); xs = [-.395, -.20, 0, .20, .395]
    with k.push(T(xs[0], 0, .012)):                                      # elbows out of a cooling loop
        tray(0); k.pipe([(0, .05, .56), (0, .05, .44), (.035, .05, .40), (.035, .05, .33), (-.035, .05, .28), (-.035, .05, .21), (0, .05, .16), (0, .02, .06), (0, -.03, .045)], .030, "brass", 14, .05); k.lathe([(.030, .54), (.050, .60), (.054, .60), (.054, .595), (.034, .54)], 0, .05, 0, "brass", 20); [torus(k, .032, .006, 0, .05, z, "steel", 18, 6) for z in (.44, .16)]
    with k.push(T(xs[1], 0, .012)):                                      # the core of a heat exchanger
        tray(0, "raw"); k.box(.12, .11, .055, 0, .055, .095, "steel", .004, 1); [k.box(.132, .122, .005, 0, .055, .135 + .0155 * i, "raw", .001, 1) for i in range(21)]; k.box(.090, .080, .33, 0, .055, .29, "dark"); [k.pipe([(s * .052, .055 + q * .046, .06), (s * .052, .055 + q * .046, .485)], .007, "brass", 7) for s in (-1, 1) for q in (-1, 1)]; k.lathe([(.040, .46), (.070, .53), (.074, .53), (.044, .46)], 0, .055, 0, "steel", 4, rot=R(0, 0, 45)); [k.box(.012, .012, .07, s * .05, .10, .035, "steel") for s in (-1, 1)]
    with k.push(T(xs[2], 0, .012)):                                      # a steering jet on three legs, a spiral of tube under it
        tray(0, "orange"); k.lathe([(.075, .60), (.070, .555), (.052, .505), (.030, .465), (.026, .44), (.034, .42), (.034, .40), (.028, .40), (.022, .44), (.026, .465), (.047, .505), (.066, .555), (.071, .60), (.075, .60)], 0, .05, 0, "raw", 28); torus(k, .056, .006, 0, .05, .505, "brass", 24, 6)
        k.pipe([(cos(t) * .046, .05 + sin(t) * .046, .40 - .30 * t / (2 * pi * 3.25)) for t in (2 * pi * 3.25 * i / 64 for i in range(65))] + [(-.0, -.03, .06)], .011, "hull", 8); [k.pipe([(cos(t) * .060, .05 + sin(t) * .060, .46), (cos(t) * .066, .05 + sin(t) * .066, .005)], .005, "steel", 7) for t in (.5, 2.6, 4.7)]; [torus(k, .064, .004, 0, .05, z, "steel", 24, 5) for z in (.18, .36)]
    with k.push(T(xs[3], 0, .012)):                                      # a valve with its hand wheel
        tray(0); k.cyl(.040, .40, 0, .05, .25, "blue", 20, bevel=.004); [k.cyl(.058, .018, 0, .05, z, "blue", 20, bevel=.003) for z in (.06, .28, .445)]; h["rivets"](k, [(cos(t) * .050, .05 + sin(t) * .050, z) for z in (.071, .291) for t in (2 * pi * i / 6 for i in range(6))], .006, "brass"); k.cyl(.026, .09, 0, -.005, .36, "blue", 16, rot=R(90)); torus(k, .050, .006, 0, -.055, .36, "red", 24, 7, rot=R(90)); [k.pipe([(-cos(t) * .05, -.055, .36 - sin(t) * .05), (cos(t) * .05, -.055, .36 + sin(t) * .05)], .004, "red", 6) for t in (.4, 1.45, 2.5)]; k.lathe([(.034, .45), (.052, .50), (.056, .50), (.038, .45)], 0, .05, 0, "brass", 20); k.box(.062, .05, .05, 0, .0, .045, "dark", .004, 1)
    with k.push(T(xs[4], 0, .012)):                                      # offcuts of hull, riveted like a small chimney
        tray(0, "brass"); [k.box(.105 - .012 * i, .092 - .008 * i, .150, 0, .05, .085 + .148 * i, ("hull", "steel", "hull")[i], .004, 1, rot=R(0, 0, (-3, 5, -4)[i])) for i in range(3)]; h["rivets"](k, [(s * (.040 - .005 * i), .002 + .004 * i, .03 + .148 * i + z) for i in range(3) for s in (-1, 1) for z in (0, .11)], .005, "brass"); k.lathe([(.034, .52), (.052, .575), (.056, .575), (.038, .52)], 0, .05, 0, "steel", 6); k.box(.055, .05, .045, 0, .012, .042, "dark", .004, 1)
# ------------------------------------------------------------------ where the miniatures get their colours
def bench(k, h, block):
    r = random.Random(8); L = 2.30
    with k.push(T(3.62, Y0, F) @ R(0, 0, 180)):                           # local: -y looks into the room
        k.box(L, .62, .055, 0, -.31, .795, "wood", .010, 2); k.box(L - .1, .52, .06, 0, -.30, .735, "steel", .006, 1)
        for s in (-1, 1): [k.box(.05, .05, .72, s * (L / 2 - .10), y, .36, "steel", .006, 1) for y in (-.52, -.08)]; k.box(.05, .48, .05, s * (L / 2 - .10), -.30, .10, "steel", .006, 1)
        k.box(.52, .46, .60, L / 2 - .42, -.29, .40, "orange", .008, 1); [(k.box(.47, .015, .125, L / 2 - .42, -.525, .18 + .145 * i, "steel", .004, 1), k.pipe([(L / 2 - .48, -.535, .18 + .145 * i), (L / 2 - .48, -.552, .18 + .145 * i), (L / 2 - .36, -.552, .18 + .145 * i), (L / 2 - .36, -.535, .18 + .145 * i)], .005, "brass", 6, .01)) for i in range(4)]
        k.box(.62, .42, .006, -.10, -.33, .826, "felt", .001, 1); k.box(.30, .22, .010, -.10, -.36, .833, "cream", .002, 1)
        for j in range(3):                                               # a stepped rack of paint pots
            k.box(.86, .055, .012, -.62, -.055 - .055 * j, .835 + .055 * (2 - j), "wood", .002, 1); [k.box(.012, .19, .13 - .02 * j, -.62 + s * .43, -.10, .88, "wood", .002, 1) for s in (-1, 1)] if j == 0 else None
            for i in range(17): m = r.choice(("red", "blue", "orange", "cream", "enamel", "moss", "ochre", "brass", "dark", "white", "wine", "denim", "leaf", "clay")); x = -1.02 + .050 * i; z = .841 + .055 * (2 - j); k.cyl(.0165, .034, x, -.055 - .055 * j, z + .017, m, 10); k.cyl(.0150, .014, x, -.055 - .055 * j, z + .041, "white" if r.random() < .8 else "dark", 10)
        with k.push(T(.34, -.20, .824)): k.lathe([(0, 0), (.034, 0), (.036, .09), (.032, .09), (.031, .006), (0, .006)], mat="enamel", n=18); [k.pipe([(.010 * cos(i * 1.7), .010 * sin(i * 1.7), .01), (.034 * cos(i * 1.7), .034 * sin(i * 1.7), .19 + .012 * (i % 3))], .0028, ("wood", "red", "dark", "orange", "wood", "blue")[i], 5) for i in range(6)]
        with k.push(T(.20, -.38, .824)): h["mug"](k, "white")
        with k.push(T(-.36, -.12, .824)):                                # the lens on an arm, with a white light round it: true colours need it
            k.cyl(.07, .020, 0, 0, .010, "steel", 24, bevel=.004); k.pipe([(0, 0, .02), (-.02, 0, .30), (.18, -.10, .46), (.24, -.16, .37)], .008, "steel", 8, .03); q = R(28, 0, 0); torus(k, .085, .013, .25, -.21, .345, "cream", 32, 8, rot=q); k.lathe([(.092, -.013), (.078, -.013)], .25, -.21, .345, "strip", 32, rot=q); k.lathe([(0, .002), (.074, 0)], .25, -.21, .345, "enamelin", 28, rot=q); k.light("SPOT", 13, (1.0, .92, .80), .06, T(.25, -.215, .325) @ R(14, 0, 0), angle=125, blend=.7)
        # on the wall: tools on their pegs, and a sheet of colour tries
        k.box(1.60, .03, .72, .20, -.018, 1.48, "wood", .008, 1); [k.cyl(.005, .004, -.52 + .08 * a, -.034, 1.20 + .08 * b, "dark", 6, rot=R(90)) for a in range(19) for b in range(8)]
        for i, (x, l, m) in enumerate(((-.46, .20, "orange"), (-.38, .23, "red"), (-.30, .17, "wood"), (-.20, .24, "blue"), (-.12, .19, "orange"))): k.cyl(.012, l * .45, x, -.055, 1.70 - l * .22, m, 10, bevel=.003); k.cyl(.0035, l * .6, x, -.055, 1.70 - l * .72, "raw", 6); k.pipe([(x, -.03, 1.715), (x, -.07, 1.715), (x, -.075, 1.725)], .003, "brass", 5)
        torus(k, .055, .010, .04, -.055, 1.62, "steel", 24, 6, rot=R(90)); torus(k, .040, .012, .18, -.055, 1.63, "ochre", 24, 6, rot=R(90)); k.box(.30, .004, .40, .46, -.037, 1.46, "paper", rot=R(0, 2, 0)); [k.box(.050, .003, .050, .36 + .066 * (i % 4), -.041, 1.60 - .066 * (i // 4), ("red", "orange", "ochre", "moss", "enamel", "blue", "denim", "wine", "clay", "leather", "cream", "brass", "leaf", "orange", "dark", "white")[i]) for i in range(16)]; k.box(.22, .004, .28, .80, -.037, 1.52, "cream", rot=R(0, -3, 0)); [k.box(.13, .003, .006, .80, -.041, 1.62 - .035 * i, "dark") for i in range(6)]
        with k.push(T(L / 2 - .30, -.22, .824)): k.box(.36, .26, .20, 0, 0, .10, "wood", .008, 1); k.box(.368, .268, .02, 0, 0, .15, "dark", .002, 1); k.box(.034, .018, .04, 0, -.136, .15, "brass", .003, 1); [k.box(.022, .28, .204, s * .13, 0, .102, "leather", .003, 1) for s in (-1, 1)]
    with k.push(T(3.75, Y0 + 1.02, F) @ R(0, 0, 24)): k.lathe([(0, .02), (.21, .02), (.215, .032), (.05, .06), (.026, .09), (.024, .56), (.06, .59), (0, .59)], mat="steel", n=32); k.lathe([(0, .585), (.165, .585), (.180, .600), (.180, .625), (.165, .645), (0, .650)], mat="leather", n=32); torus(k, .14, .010, z=.24, mat="brass", n=32, m=7); [k.pipe([(cos(a) * .14, sin(a) * .14, .24), (cos(a) * .024, sin(a) * .024, .27)], .006, "brass", 6) for a in (0, 2.09, 4.19)]
    block(3.62 - L / 2, Y0, 3.62 + L / 2, Y0 + .64, 1.0); block(3.55, Y0 + .82, 3.95, Y0 + 1.22, .7); k.anchor("loft_bench", T(3.75, Y0 + 1.75, F) @ R(0, 0, 180))
# ------------------------------------------------------------------ the wall to the office: coats, then something to drink
def coat(k, m, L=.98, w=.44, seed=1, hood=False):
    """A coat on its hook, against the wall behind it (+y); its collar is at 0."""
    r = random.Random(seed); p = r.uniform(0, 6); prof = ((0, .055, .040), (-.03, .085, .052), (-.075, .165, .060), (-.12, .195, .062), (-.24, .190, .066), (-.45, .195, .070), (-.72, .225, .078), (-L, .250, .086)); rr = []
    for z, a, b in prof:
        f = min(1, -z / L * 1.4); row = []
        for i in range(33): t = pi * i / 32; e = 1 + f * .16 * sin(t * 9 + p) * (.35 + .65 * f); row.append((-cos(t) * a * w / .44, .055 - sin(t) * b * e * 1.35, z + .012 * f * sin(t * 5 + p)))
        rr.append(row)
    rows(k, rr[::-1], m); rows(k, [[(x * .97, y + .012, z) for x, y, z in q] for q in rr], "dark")
    for s in (-1, 1): bow(k, [(s * .165 * w / .44, .010, -.10), (s * .235 * w / .44, -.005, -.22), (s * .262 * w / .44, .000, -.42), (s * .255 * w / .44, -.012, -.62)], .050, m, 12, 4); k.cyl(.052, .05, s * .255 * w / .44, -.012, -.60, m, 12, rot=R(-4, 0, 0))
    k.box(.010, .010, L * .80, .012, -.062, -L * .52, "dark", rot=R(-3.5, 0, 0)); [k.lathe([(0, .005), (.012, .003), (.013, 0)], .035, -.060 - .062 * q, -.18 - .16 * i, "brass", 10, rot=R(90)) for i, q in enumerate((0, .03, .10, .18, .30))]
    k.lathe([(.055, -.045), (.068, -.010), (.066, .030), (.052, .040), (.048, .0), (.040, -.045)], 0, .012, .005, m, 20) if not hood else k.ball(.105, 0, -.005, -.07, m, 18, 12, (1, .62, 1.05))
def side(k, h, block):
    WARM = h["WARM"]
    with k.push(T(1.58, Y1, F)):                                          # local: -y looks into the room, x to the right as you look at it
        k.box(1.78, .035, .15, 0, -.018, 1.72, "walnut", .010, 2); k.box(1.78, .24, .035, 0, -.12, 1.98, "walnut", .008, 1); [k.box(.03, .20, .16, s * .80, -.10, 1.88, "steel", .004, 1) for s in (-1, 1)]
        for i in range(5):                                               # five hooks. One is free, and there is a new tag above it
            x = -.70 + .35 * i; k.pipe([(x, -.03, 1.70), (x, -.10, 1.685), (x, -.125, 1.72), (x, -.120, 1.745)], .008, "brass", 8, .025); k.ball(.013, x, -.120, 1.750, "brass", 10, 8); k.box(.12, .005, .034, x, -.038, 1.765, "brass" if i != 1 else "cream", .001, 1)
        for i, m, L, w, s, hd in ((0, "denim", 1.02, .44, 3, False), (2, "ochre", .84, .46, 5, True), (3, "moss", 1.12, .50, 8, False), (4, "wine", .92, .42, 11, False)):
            with k.push(T(-.70 + .35 * i, -.115, 1.655)): coat(k, m, L, w, s, hd)
        for x, m, a in ((-.55, "orange", 8), (.18, "cream", -12), (.58, "blue", 5)):
            with k.push(T(x, -.13, 2.00) @ R(0, 0, a)): k.lathe([(.150, 0), (.146, .05), (.120, .105), (.070, .138), (0, .148)], mat=m, n=26); k.lathe([(.146, .012), (.186, .000), (.190, .010), (.150, .022)], mat=m, n=26); k.box(.030, .22, .022, 0, 0, .137, m, .008, 2)
        for x, m, a in ((-.74, "leather", 6), (-.60, "leather", -4), (.36, "dark", 9), (.50, "dark", 2)): k.box(.105, .27, .075, x, -.17, .040, m, .030, 3, rot=R(0, 0, a)); k.lathe([(.050, .06), (.054, .13), (.058, .24), (.050, .24), (.046, .13)], x, -.10, 0, m, 14)      # boots
        k.box(1.70, .36, .014, 0, -.20, .007, "rubber", .003, 1)
    block(.72, Y1 - .34, 2.45, Y1, 2.1)
    with k.push(T(4.30, Y1, F)):                                          # the sideboard
        W = 2.70; k.box(W, .56, .05, 0, -.28, .90, "walnut", .012, 2); k.box(W - .10, .48, .74, 0, -.26, .50, "steel", .008, 1); k.box(W - .2, .40, .10, 0, -.24, .06, "dark"); [k.box((W - .16) / 3 - .02, .024, .68, (i - 1) * (W - .16) / 3, -.512, .50, "denim" if i == 1 else "walnut", .008, 1) for i in range(3)]; [k.box(.018, .020, .26, (i - 1) * (W - .16) / 3 + .30, -.532, .56, "brass", .004, 1) for i in range(3)]
        with k.push(T(-1.02, -.27, .925)):                               # a boiler that used to warm a cockpit
            k.lathe([(0, .02), (.115, .02), (.120, .035), (.120, .30), (.112, .325), (.060, .355), (.030, .36), (.026, .385), (0, .39)], mat="brass", n=36); [torus(k, .121, .005, z=z, mat="steel", n=36, m=6) for z in (.06, .28)]; k.pipe([(0, -.115, .10), (0, -.175, .10), (0, -.180, .06)], .012, "steel", 9, .02); k.box(.008, .008, .05, 0, -.150, .13, "orange", .002, 1); k.cyl(.022, .012, .0, -.122, .21, "cream", 18, rot=R(90)); [k.cyl(.010, .02, cos(a) * .09, sin(a) * .09, .01, "steel", 8) for a in (0, 2.09, 4.19)]
        for i, m in enumerate(("cream", "orange", "enamel", "blue", "red", "cream")):
            with k.push(T(-.68 + .135 * (i % 3) + .03 * (i // 3), -.16 - .16 * (i // 3), .925) @ R(0, 0, 57 * i)): h["mug"](k, m)
        k.box(.46, .32, .014, -.05 + .10, -.29, .932, "walnut", .004, 1); [k.lathe([(0, 0), (.040, 0), (.041, .13), (.016, .18), (.015, .23), (.018, .232), (.018, .245), (0, .245)], -.05 + x, y, .939, m, 18) for x, y, m in ((-.02, -.22, "enamel"), (.09, -.20, "leather"), (.20, -.23, "enamel"))]; k.lathe([(0, 0), (.06, 0), (.105, .045), (.115, .075), (.108, .075), (.098, .048), (0, .014)], .10, -.36, .939, "cream", 26); [k.ball(.034, .10 + .045 * cos(a), -.36 + .045 * sin(a), .985 + .012 * (i % 2), m, 12, 9) for i, (a, m) in enumerate(((0, "red"), (1.4, "orange"), (2.7, "red"), (4.0, "ochre"), (5.2, "orange")))]
        with k.push(T(.62, -.24, .925)): k.box(.34, .20, .20, 0, 0, .10, "wine", .020, 3); k.box(.30, .010, .15, 0, -.100, .10, "ochre", .003, 1); k.cyl(.030, .014, .10, -.108, .10, "brass", 20, rot=R(90)); k.pipe([(-.13, 0, .20), (-.12, 0, .245), (.12, 0, .245), (.13, 0, .20)], .008, "leather", 8, .03)      # a radio
        with k.push(T(1.12, -.24, .925)): k.lathe([(0, 0), (.075, 0), (.078, .012), (.030, .030), (.018, .07), (.022, .12), (.016, .22), (.012, .26)], mat="brass", n=26); k.lathe([(.150, .24), (.100, .40), (.096, .40), (.146, .24)], mat="cream", n=36); k.ball(.030, 0, 0, .29, "bulb", 14, 10); k.light("SPOT", 13, WARM, .05, T(0, 0, .30), angle=150, blend=.7); k.light("SPOT", 5, WARM, .05, T(0, 0, .34) @ R(180, 0, 0), angle=70, blend=.6)
        k.box(2.10, .22, .035, -.10, -.11, 1.62, "walnut", .008, 1); [k.box(.025, .18, .14, x, -.09, 1.54, "steel", .004, 1) for x in (-1.0, .80)]; k.pipe([(-1.08, -.12, 1.52), (.86, -.12, 1.52)], .008, "brass", 8)
        for i, m in enumerate(("orange", "cream", "blue", "enamel", "red", "cream", "ochre")):
            x = -.92 + .25 * i; k.pipe([(x, -.12, 1.515), (x, -.12, 1.485), (x + .018, -.12, 1.475), (x + .024, -.12, 1.49)], .004, "brass", 6, .01)
            with k.push(T(x + .015, -.12, 1.416) @ R(0, 72, 0) @ T(0, 0, -.045)): h["mug"](k, m)
        for x, m, q in ((-1.0, "brass", .19), (-.84, "cream", .16), (-.68, "orange", .19), (-.45, "enamel", .14), (.55, "cream", .18), (.70, "ochre", .15)): k.cyl(.058, q, x, -.11, 1.638 + q / 2, m, 18, bevel=.008); k.cyl(.060, .014, x, -.11, 1.638 + q, "steel", 18, bevel=.003)
        with k.push(T(.06, -.11, 1.638)): h["plant"](k, .30, 11, .065, 17, .22)
    block(2.92, Y1 - .58, 5.68, Y1, 1.7); k.anchor("loft_sideboard", T(4.3, Y1 - 1.2, F))
# ------------------------------------------------------------------ the warm end: the sofa from the office, and a number from the first ship
def lounge(k, h, block):
    WARM = h["WARM"]; r = random.Random(2); sy = YM - .20
    k.box(3.0, 3.6, .016, 5.35, sy, F + .008, "rug2", .006, 1); k.box(2.74, 3.34, .018, 5.35, sy, F + .010, "rug", .006, 1); [k.box(2.74, .10, .019, 5.35, sy + q, F + .0105, "rug2", .002, 1) for q in (-1.30, 1.30)]
    with k.push(T(X1 - .66, sy, F) @ R(0, 0, -90)): h["sofa"](k, 2.3, 2)
    k.anchors["loft_sofa"] = k.anchors.pop("sofa"); block(X1 - 1.16, sy - 1.22, X1, sy + 1.22, .9)
    k.loc = True
    with k.push(T(X1 - .66, sy - .72, F + .60) @ R(0, 0, -90) @ R(-26, 9, 8)): k.box(.44, .15, .42, 0, .04, .06, "ochre", .065, 3)
    with k.push(T(X1 - .60, sy + .78, F + .60) @ R(0, 0, -90) @ R(-24, -8, -6)): k.box(.40, .14, .38, 0, .04, .05, "wine", .060, 3)
    k.loc = False
    with k.push(T(5.05, sy + .05, F)):                                    # a hatch for a table
        k.lathe([(0, .395), (.40, .395), (.43, .400), (.44, .415), (.43, .432), (.405, .436), (.39, .428), (0, .428)], mat="orange", n=44); torus(k, .30, .010, z=.430, mat="steel", n=40, m=6); [k.pipe([(cos(a) * .16, sin(a) * .16, .395), (cos(a) * .34, sin(a) * .34, .012)], .015, "steel", 8) for a in (.6, 2.7, 4.8)]; torus(k, .27, .008, z=.14, mat="steel", n=32, m=6)
        with k.push(T(.12, -.18, .430)): h["mug"](k, "cream")
        with k.push(T(-.12, .10, .430) @ R(0, 0, 22)): k.box(.24, .32, .018, 0, 0, .010, "blue", .003, 1); k.box(.20, .28, .016, .01, 0, .028, "cream", .003, 1, rot=R(0, 0, 14))
    block(4.65, sy - .35, 5.45, sy + .45, .45)
    with k.push(T(6.55, sy - 1.68, F)):                                   # a lamp to read by
        k.cyl(.15, .025, 0, 0, .013, "steel", 32, bevel=.006); bow(k, [(0, 0, .02), (.01, 0, .80), (-.02, .02, 1.45), (-.20, .16, 1.78), (-.42, .30, 1.66)], .012, "brass", 10); k.lathe([(.030, .12), (.05, .11), (.15, 0), (.156, 0)], -.44, .315, 1.52, "orange", 32, rot=R(-8, -14, 0)); k.lathe([(.152, .002), (.048, .105), (0, .110)], -.44, .315, 1.52, "enamelin", 32, rot=R(-8, -14, 0)); k.ball(.036, -.435, .312, 1.56, "bulb", 14, 10); k.light("SPOT", 34, WARM, .06, T(-.44, .315, 1.54) @ R(-8, -14, 0), angle=128, blend=.7)
    block(6.35, sy - 1.88, 6.75, sy - 1.48, 1.6)
    with k.push(T(6.52, Y1 - .72, F)): h["plant"](k, 1.9, 24, .28, 41, .80)
    block(6.2, Y1 - 1.05, 6.85, Y1 - .4, 1)
    # two sheets of the first hull, cut out with a torch, and the number that was on them
    with k.push(T(X1 - .05, sy, F + 2.16) @ R(0, 0, -90) @ R(90, 0, 0)):    # x along the wall, y up, z out of the wall
        def ragged(x0, x1, y0, y1, s): q = random.Random(s); return [(x0 + (x1 - x0) * i / 16, y0 + q.uniform(-.018, .018)) for i in range(16)] + [(x1 + q.uniform(-.018, .018), y0 + (y1 - y0) * i / 9) for i in range(9)] + [(x1 - (x1 - x0) * i / 16, y1 + q.uniform(-.018, .018)) for i in range(16)] + [(x0 + q.uniform(-.018, .018), y1 - (y1 - y0) * i / 9) for i in range(9)]
        prism(k, ragged(-1.55, .32, -.78, .82, 4), 0, .022, "orange", .003); prism(k, ragged(.22, 1.55, -.84, .74, 9), .022, .044, "oxide", .003); h["rivets"](k, [(x, y, .024) for y in (-.66, .70) for x in (-1.42, -1.14, -.86, -.58, -.30, -.02)] + [(.30, y, .046) for y in (-.72, -.48, -.24, 0, .24, .48, .64)] + [(x, y, .046) for y in (-.72, .62) for x in (.58, .86, 1.14, 1.42)], .016, "steel")
        for q in range(4): chips(k, ((-1.55, -.76), (-1.55, .80), (.34, -.82), (.34, .72))[q], ((.20, -.76), (.20, .80), (1.55, -.82), (1.55, .72))[q], (0, 1 - 2 * (q % 2)), 20, 80 + q, 1.5, .0232 if q < 2 else .0452)
        two = [(-.36 * cos(t), .22 + .30 * sin(t)) for t in (math.radians(a) for a in range(8, 181, 12))] + [(.355, .17), (.26, -.02), (-.34, -.50)]; two = [(x - .72, y + .02) for x, y in two]; stroke(k, two[:9], .17, "cream", lift=.0235); stroke(k, two[9:], .17, "cream", lift=.0235); stroke(k, [(-1.13, -.555), (-.80, -.555)], .17, "cream", lift=.0235); stroke(k, [(-.755, -.555), (-.29, -.555)], .17, "cream", lift=.0235)
        for s in (-1, 1): stroke(k, [(.88 + s * (.04 + .315 * sin(t)), -.04 + .515 * -cos(t)) for t in (math.radians(a) for a in range(0, 181, 10))], .17, "cream", lift=.0455)
        for x in (-1.0, 0, 1.0): k.cyl(.012, .10, x, .90, .08, "brass", 8); k.box(.05, .03, .16, x, .95, .10, "steel", .004, 1)
    k.box(.045, 2.4, .045, X1 - .30, sy, F + 3.13, "steel", .010, 1); k.box(.020, 2.3, .008, X1 - .295, sy, F + 3.105, "strip"); [k.box(.26, .03, .03, X1 - .16, sy + q, F + 3.13, "steel", .005, 1) for q in (-1, 1)]; k.light("AREA", 11, WARM, 2.2, T(X1 - .32, sy, F + 3.08) @ R(0, -24, 90), size_y=.05, spread=120)
# ------------------------------------------------------------------ the window seat
def sill(k, h, block):
    y0, y1 = -16.30, Y1 - .55; L = y1 - y0; m = (y0 + y1) / 2; r = random.Random(6)
    k.box(.60, L, .045, X0 + .31, m, F + .395, "walnut", .010, 2); k.box(.52, L - .06, .34, X0 + .27, m, F + .20, "slat", .004, 1); n = 5; w = L / n
    for i in range(n): y = y0 + w * (i + .5); k.box(.018, w - .06, .27, X0 + .535, y, F + .215, "walnut", .006, 1); k.pipe([(X0 + .545, y - .07, F + .30), (X0 + .565, y - .07, F + .30), (X0 + .565, y + .07, F + .30), (X0 + .545, y + .07, F + .30)], .005, "brass", 6, .01)
    k.loc = True
    for i in range(3): k.box(.56, L / 3 - .02, .09, X0 + .32, y0 + L / 3 * (i + .5), F + .455, "leather", .035, 3)
    for y, mt, a, t in ((y1 - .25, "wine", 6, 20), (y1 - .66, "ochre", -10, 24), (y0 + .28, "denim", 4, 22)): k.box(.13, .40, .38, X0 + .16, y, F + .68, mt, .055, 3, rot=R(a, -t, 0))
    k.loc = False
    with k.push(T(X0 + .36, y0 + 1.75, F + .50) @ R(0, 0, 70)): k.box(.17, .24, .022, 0, 0, .012, "moss", .004, 1); k.box(.165, .23, .016, .004, 0, .012, "paper")
    with k.push(T(X0 + .45, Y1 - .30, F)): h["plant"](k, 1.55, 20, .23, 7, .55)
    with k.push(T(X0 + .42, Y0 + .55, F)): h["plant"](k, 1.25, 16, .20, 43, .5)
    block(X0, y0, X0 + .62, Y1, .55); block(X0, Y0, X0 + .7, Y0 + .85, 1); [k.anchor("loft_window", T(X0 + .36, y0 + L * q, F) @ R(0, 0, -90), i=i, seat=.50) for i, q in enumerate((.25, .6))]
# ------------------------------------------------------------------ a stove, once the pressure tank of something faster
def stove(k, h, block):
    x, y = X1 - .92, Y0 + .92; top = EAVE + (RIDGE - EAVE) * (y - Y0) / (YM - Y0)
    with k.push(T(x, y, F) @ R(0, 0, -135)):                               # local: -y is its door, towards the table
        k.lathe([(.58, 0), (.58, .008), (.56, .014), (0, .014)], mat="steel", n=48); h["rivets"](k, [(cos(a) * .54, sin(a) * .54, .015) for a in (2 * pi * i / 24 for i in range(24))], .010, "raw")
        for a in (45, 135, 225, 315): a = math.radians(a); k.pipe([(cos(a) * .22, sin(a) * .22, .34), (cos(a) * .31, sin(a) * .31, .22), (cos(a) * .31, sin(a) * .31, .02)], .020, "steel", 10, .05); k.cyl(.036, .012, cos(a) * .31, sin(a) * .31, .020, "brass", 14)
        k.lathe([(0, .26), (.14, .27), (.25, .31), (.30, .38), (.30, 1.02), (.25, 1.09), (.14, 1.135), (.085, 1.145), (.085, 1.18), (0, 1.18)], mat="dark", n=48); [torus(k, .302, .010, z=z, mat="steel", n=48, m=8) for z in (.40, 1.00)]; h["rivets"](k, [(cos(a) * .302, sin(a) * .302, z) for z in (.43, .97) for a in (2 * pi * i / 30 for i in range(30))], .007, "steel")
        k.pipe([(0, 0, 1.15), (0, 0, top - F - .01)], .074, "steel", 24); [torus(k, .076, .008, z=z, mat="brass", n=28, m=8) for z in (1.20, 1.78, 2.36)]; k.lathe([(.16, 0), (.15, -.02), (.078, -.05), (.076, -.05)], 0, 0, top - F - .035, "steel", 28)
        # the door: a thick ring, a pane with bars, the fire behind it
        with k.push(T(0, -.292, .70) @ R(90, 0, 0)):                     # x to the right, y up, z out of the stove
            torus(k, .185, .024, z=.012, mat="steel", n=44, m=10); k.lathe([(.172, .012), (0, .012)], mat="ember", n=40)
            r = random.Random(5)
            for i in range(5): a = r.uniform(-.09, .09); k.pipe([(-.12 + .05 * i, -.135 + .014 * (i % 2), .016), (-.08 + .05 * i + a, -.045 + .03 * (i % 3), .018)], .016, "dark", 8)
            [k.box(.010, 2 * math.sqrt(.17 ** 2 - q * q), .010, q, 0, .024, "steel", .002, 1) for q in (-.085, 0, .085)]; k.box(.34, .010, .010, 0, 0, .026, "steel", .002, 1)
            for s in (-1, 1): k.cyl(.014, .060, -.222, s * .09, .010, "brass", 12, rot=R(90)); k.box(.05, .034, .010, -.200, s * .09, .030, "steel", .003, 1)
            k.pipe([(.205, 0, .025), (.225, 0, .060), (.225, -.13, .070)], .009, "brass", 10, .02); k.lathe([(0, .03), (.013, .024), (.016, 0), (0, -.01)], .225, -.13, .070, "wood", 14, rot=R(90))
        k.box(.26, .10, .012, 0, -.33, .43, "steel", .003, 1); k.cyl(.036, .030, .0, -.300, .955, "brass", 24, rot=R(90), bevel=.004); k.cyl(.030, .004, .0, -.317, .955, "cream", 22, rot=R(90)); k.box(.003, .003, .024, .006, -.321, .962, "red", rot=R(0, 35, 0))
        with k.push(T(.13, .05, 1.10)): k.lathe([(0, 0), (.075, 0), (.085, .02), (.080, .075), (.045, .105), (.030, .11), (0, .11)], mat="enamel", n=28); k.ball(.010, 0, 0, .118, "brass", 10, 8); k.pipe([(.075, 0, .035), (.115, 0, .065), (.130, 0, .10)], .010, "enamel", 9, .02); bow(k, [(-.06, 0, .09), (-.045, 0, .165), (.045, 0, .165), (.06, 0, .09)], .005, "walnut", 8)
        k.light("AREA", 16, EMBER, .24, T(0, -.345, .70) @ R(-90, 0, 0), spread=165); k.light("SPOT", 5, EMBER, .10, T(0, -.42, .62) @ R(-35, 0, 0), angle=150, blend=.8)
    # what it burns: offcuts of the floor, in a cradle
    with k.push(T(x - 1.02, y - .50, F) @ R(0, 0, 4)):
        r = random.Random(12); [k.pipe([(s * .24, -.15, .02), (s * .24, -.15, .44), (s * .24, .15, .44), (s * .24, .15, .02), (s * .24, -.15, .02)], .010, "steel", 8, .03) for s in (-1, 1)]; [k.pipe([(-.24, yy, .05), (.24, yy, .05)], .010, "steel", 8) for yy in (-.13, .13)]; k.loc = True
        for j in range(6):
            for i in range(4): k.box(r.uniform(.44, .60), .062, .052, r.uniform(-.02, .02), -.100 + .067 * i, .088 + .056 * j, r.choice(("wood", "walnut", "timber", "timber")), .004, 1, rot=R(r.uniform(-4, 4), 0, 0))
        k.loc = False
    block(x - .42, y - .42, x + .42, y + .42, 1.5); block(x - 1.35, y - .70, x - .70, y - .28, .6); k.anchor("loft_stove", T(x, y, F + .70) @ R(0, 0, -135) @ T(0, -.36, 0) @ R(0, 0, 180), r=.17)

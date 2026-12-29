"""What else lies about on the table on games night. Millimetres."""
from body import *
def bit(name, use, **o): return Fig(name, use, **{**dict(ground=True), **o})
BRASS, WORN, PAPER, INK = 'm#c9964a', 'm#e2bd78', '#efe6cf', '#4a443c'
def turn_marker():                                                  # the bell off a tug that is no more; it goes to whoever is up
    f = bit('turn_marker', "a small ship's bell in brass: stands by whoever's turn it is"); f.cyl(17, 3.4, 0, 0, 1.7, '#5a3520', 32, bevel=.8); f.hoop(14.6, 1.2, .9, 0, 0, 3.8, BRASS, 24)
    for s in (-1, 1): f.box(3.0, 4.6, 33, s * 14.2, 0, 19.4, BRASS, .7, 1); f.cyl(3.0, 2.2, s * 15.4, 0, 31, WORN, 12, rot=R(0, 90, 0), bevel=.4)
    f.box(31.4, 4.6, 3.2, 0, 0, 36.6, BRASS, .9, 1); f.ball(2.6, 0, 0, 40, WORN, 12, 8)
    f.lathe([(0, 33.2), (3.2, 33.0), (6.0, 31.4), (7.2, 28.2), (7.7, 22.0), (8.6, 17.0), (10.4, 12.8), (12.0, 11.0), (12.0, 9.8), (10.9, 9.6), (9.4, 11.8), (7.6, 16.6), (6.6, 22.0), (6.0, 28.0), (0, 30.4)][::-1], 0, 0, 0, BRASS, 24); [f.hoop(r, .9, .45, 0, 0, z, WORN, 24) for r, z in ((7.5, 25.6), (7.8, 21.4), (11.4, 11.4))]
    f.rod((0, 0, 30), (0, 0, 10.4), .7, IRON, 6); f.ball(2.3, 0, 0, 9.4, IRON, 10, 7); f.pipe([(0, 0, 8), (1.0, -.6, 6.4), (.4, -1.4, 4.9), (2.6, -3.4, 4.6)], .8, '#c23b2e', 6); return f
def condition_ring():
    f = bit('condition_ring', 'ring that drops over a miniature; white, so that material.color gives it its colour', wash=.35, light=.2); f.lathe([(18.2, 1.5), (18.8, .3), (20.2, 0), (21.6, .3), (22.2, 1.5), (21.6, 2.7), (20.2, 3.1), (18.8, 2.7), (18.2, 1.5)], 0, 0, 0, '#ffffff', 44); [f.ball(1.0, 20.2 * math.cos(a), 20.2 * math.sin(a), 2.9, '#ffffff', 8, 5) for a in np.linspace(0, 2 * math.pi, 6, endpoint=False)]; return f
def sand_timer():
    f = bit('sand_timer', 'small sand timer, about a minute'); W_, G, S = '#7a4a26', '#c9dcd8', '#e2a85a'
    for z in (2.2, 57.8): f.cyl(16, 4.4, 0, 0, z, W_, 28, bevel=1.1); f.hoop(15.9, 1.1, .5, 0, 0, z, BRASS, 28)
    for a in (90, 210, 330): x, y = 12.6 * math.cos(math.radians(a)), 12.6 * math.sin(math.radians(a)); f.lathe([(1.1, 4.4), (1.9, 7), (1.2, 10), (1.7, 20), (2.2, 30), (1.7, 40), (1.2, 50), (1.9, 53), (1.1, 55.6)], x, y, 0, W_, 8)
    f.lathe([(0, 4.4), (9.2, 4.4), (10.2, 8), (10.0, 13.4), (0, 17.6)], 0, 0, 0, S, 24); f.lathe([(10.0, 13.4), (8.4, 19), (4.6, 24.6), (1.7, 28.4), (1.4, 30), (1.7, 31.6), (3.2, 34.0)], 0, 0, 0, G, 24)
    f.lathe([(1.7, 31.6), (4.6, 35.4), (8.4, 41.0), (0, 40.0)], 0, 0, 0, S, 24); f.lathe([(8.4, 41.0), (10.2, 46.6), (10.2, 52), (9.2, 55.6), (0, 55.6)], 0, 0, 0, G, 24); f.hoop(1.5, 2.0, 1.0, 0, 0, 30, BRASS, 14)
    for a, z0, z1 in ((-118, 44, 52), (-118, 9.4, 17), (-104, 46, 50)): f.pipe([((np.interp(z, (8, 13.4, 19, 41, 46.6, 52), (10.3, 10.1, 8.6, 8.6, 10.4, 10.4)) + .1) * math.cos(math.radians(a)), (np.interp(z, (8, 13.4, 19, 41, 46.6, 52), (10.3, 10.1, 8.6, 8.6, 10.4, 10.4)) + .1) * math.sin(math.radians(a)), z) for z in np.linspace(z0, z1, 5)], .32, 'g#ffffff', 4)
    return f
def pencil():                                                       # a carpenter's: flat, so that it stays where you put it, and pointed with a knife
    f = bit('pencil', "a carpenter's pencil, lies along x"); q = random.Random(4); w, t, z = 7.4, 4.8, 2.4; P = [(-w / 2 + 1.4, -t / 2), (w / 2 - 1.4, -t / 2), (w / 2, 0), (w / 2 - 1.4, t / 2), (-w / 2 + 1.4, t / 2), (-w / 2, 0)]
    def tube(rows, col, cap_=(True, True)):
        bm = bmesh.new(); R_ = [[bm.verts.new((x, y * k + dy, z + h * k2)) for y, h in P] for x, k, k2, dy in rows]
        for a, b in zip(R_, R_[1:]): [bm.faces.new((a[i], a[(i + 1) % 6], b[(i + 1) % 6], b[i])) for i in range(6)]
        if cap_[0]: bm.faces.new(R_[0][::-1])
        if cap_[1]: bm.faces.new(R_[-1])
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); f.add(bm, col, None, False)
    tube([(-58, 1, 1, 0), (-50, 1, 1, 0)], '#26272c'); tube([(-50, 1, 1, 0), (-48.6, 1, 1, 0)], '#e8d9b0'); tube([(-48.6, 1, 1, 0), (-10, 1, 1, 0), (32, 1, 1, 0)], '#c2321f'); tube([(32, 1, 1, 0), (37, .86, .90, .1), (44, .60, .72, 0), (50, .36, .50, .1)], '#d9b27c'); tube([(50, .36, .50, .1), (54, .20, .32, 0), (56.4, .05, .10, 0)], '#2b2a2e')
    for i in range(6): a = i * math.pi / 3; f.plate([(30.6 + q.uniform(-.6, .6), -1.3), (30.6, 1.3), (33.4 + q.uniform(-1, 1.4), .1)], .2, '#c2321f', 0, T(0, 0, z) @ R(math.degrees(a), 0, 0) @ T(0, -t / 2 - .02, 0)) if i in (0, 3) else None
    [f.box(1.2, .2, 2.4, x, -t / 2 - .06, z, '#e8d9b0', 0) for x in (-44, -40.6, -37.2)]; return f
def character_sheet():                                              # folded once, opened and shut a hundred times
    f = bit('character_sheet', 'a character sheet, folded in half, slightly open', wash=.5, light=.4); L, H_ = 105, 148; q = random.Random(9); top = lambda u, v: V(-L / 2 + L * u, (v - .5) * H_, 1.0 + 15 * u ** 1.7 * (1 - .12 * math.sin(v * 3.2)) + .5 * math.sin(v * 9) * u); low = lambda u, v: V(-L / 2 + L * u, (v - .5) * H_, .45 + 1.6 * u ** 3 * abs(v - .5)); f.sheet(low, 7, 5, .5, PAPER, PAPER); f.sheet(top, 13, 11, .5, PAPER, '#e4d8ba'); fold = [(-L / 2, (v - .5) * H_, .8) for v in np.linspace(0, 1, 7)]; f.pipe(fold, .55, '#d8caa6', 5)
    def ink(u0, v0, u1, v1, col=INK, o=.42):                        # a printed area that lies on the bent page
        n = max(2, int(abs(u1 - u0) * 12) + 1); m = max(2, int(abs(v1 - v0) * 10) + 1); bm = bmesh.new(); g = [[bm.verts.new(top(u0 + (u1 - u0) * i / (n - 1), v0 + (v1 - v0) * j / (m - 1)) + V(-.12, 0, o)) for i in range(n)] for j in range(m)]; [bm.faces.new((g[j][i], g[j][i + 1], g[j + 1][i + 1], g[j + 1][i])) for j in range(m - 1) for i in range(n - 1)]; f.add(bm, col)
    def frame_(u0, v0, u1, v1, w=.007, col=INK): x = w * H_ / L; [ink(*r, col) for r in ((u0, v0, u1, v0 + w), (u0, v1 - w, u1, v1), (u0, v0 + w, u0 + x, v1 - w), (u1 - x, v0 + w, u1, v1 - w))]
    ink(.10, .90, .92, .945, '#7a2a22'); ink(.10, .865, .62, .872); ink(.68, .865, .92, .872); [frame_(.10, .70 - i * .118, .30, .80 - i * .118) for i in range(6)]; [ink(.15, .725 - i * .118, .15 + .10 * q.uniform(.5, 1), .755 - i * .118, '#6a6f86') for i in range(6)]; [frame_(.37 + i * .19, .70, .53 + i * .19, .82) for i in range(3)]; [ink(.41 + i * .19, .735, .49 + i * .19, .775, '#6a6f86') for i in range(3)]
    [ink(.37, .655 - i * .041, .37 + .53 * q.uniform(.55, 1), .661 - i * .041, '#8a8478') for i in range(7)]; frame_(.37, .11, .91, .35); [ink(.41, .30 - i * .045, .41 + .45 * q.uniform(.4, 1), .312 - i * .045, '#6a6f86') for i in range(4)]
    ps = [top(u, v) + V(0, 0, .30) for u, v in ((.70 + .15 * math.cos(a), .50 + .106 * math.sin(a)) for a in np.linspace(.5, 5.9, 20))]; strip_(f, ps, .9, '#b08a5a'); return f
def strip_(f, P, w, col):
    bm = bmesh.new(); vs = []
    for i, p in enumerate(P): d = unit(P[min(i + 1, len(P) - 1)] - P[max(i - 1, 0)]); s = unit(np.cross(V(0, 0, 1), d)) * w / 2; vs.append((bm.verts.new(p + s), bm.verts.new(p - s)))
    [bm.faces.new((a[1], b[1], b[0], a[0])) for a, b in zip(vs, vs[1:])]; f.add(bm, col)
def coin():                                                         # a washer that has been promoted
    f = bit('coin', 'gold piece, punched out of a brass washer'); f.lathe([(0, .35), (10.4, .35), (10.8, 0), (12.6, 0), (13, .4), (13, 1.8), (12.6, 2.2), (10.8, 2.2), (10.4, 1.85), (0, 1.85)], 0, 0, 0, 'm#d9a83e', 36)
    for z, m in ((1.85, R(-90)), (.35, R(90) )):
        with f.push(T(0, 0, z) @ m): f.plate([(-.8, -6.6), (.8, -6.6), (.8, 4.2), (-.8, 4.2)], 0.57, WORN, .1); f.plate([(-3.2, 2.2), (3.2, 2.2), (3.2, 3.5), (-3.2, 3.5)], 0.64, WORN, .1); f.plate([(1.8 * math.cos(a), 6 + 1.8 * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 12, endpoint=False)], 0.71, WORN, .1); A = [(6.6 * math.cos(a), -.6 + 6.6 * math.sin(a)) for a in np.radians(np.linspace(200, 340, 11))]; B = [(4.9 * math.cos(a), .2 + 5.2 * math.sin(a)) for a in np.radians(np.linspace(340, 200, 11))]; f.plate(A + B, 0.78, WORN, .0); [f.plate([(s * 4.0, -2.4), (s * 7.6, -3.6), (s * 7.0, .6)][::s], 0.85, WORN, 0) for s in (-1, 1)]
    for a in np.linspace(0, 2 * math.pi, 24, endpoint=False): f.box(.5, 1.0, .5, 11.7 * math.cos(a), 11.7 * math.sin(a), 2.15, 'm#8a6424', 0, rot=R(0, 0, math.degrees(a) + 90))
    return f
MAKE = dict(turn_marker=turn_marker, condition_ring=condition_ring, sand_timer=sand_timer, pencil=pencil, character_sheet=character_sheet, coin=coin)

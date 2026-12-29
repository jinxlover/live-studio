"""What the four others put on for games night: made at home out of what lies around in a shipbreakers' workshop. Drawn in centimetres around a point next to the
bone (HEAD: 1.5 m, CHEST: 1.2 m over the floor), fitted to the worker by asking its own surface where it is."""
import json, os, struct
from body import *
from mathutils.bvhtree import BVHTree
import bpy
HERE = os.path.dirname(os.path.abspath(__file__)); GLB = os.path.join(HERE, '..', '..', 'dev', 'assets', 'worker.glb')
ORIGIN = dict(Head=(0, 0, 1.5), Spine2=(0, 0, 1.2)); C = V(0, 1.2, 22.5); LAMP = V(10.5, -4.5, 38.2);      # the middle of the helmet, and the worker's own lamp on it
RH = 18.6; _bvh = {}
def worker(bone):
    """The worker's skin in rest, in this file's centimetres."""
    if bone in _bvh: return _bvh[bone]
    b = open(GLB, 'rb').read(); n = struct.unpack('<I', b[12:16])[0]; j = json.loads(b[20:20 + n]); bin_ = b[28 + n:]
    def acc(i): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; t = {5126: '<f4', 5123: '<u2', 5125: '<u4', 5121: 'u1'}[a['componentType']]; w = dict(SCALAR=1, VEC2=2, VEC3=3, VEC4=4, MAT4=16)[a['type']]; return np.frombuffer(bin_, t, a['count'] * w, v.get('byteOffset', 0) + a.get('byteOffset', 0)).reshape(-1, w)
    P, I, at = [], [], 0
    for p in j['meshes'][0]['primitives']: v = acc(p['attributes']['POSITION']); P.append(v); I.append(acc(p['indices']).reshape(-1, 3).astype(int) + at); at += len(v)
    P = np.concatenate(P); P = (np.stack([P[:, 0], -P[:, 2], P[:, 1]], 1) - V(ORIGIN[bone])) * 100; t = BVHTree.FromPolygons(P.tolist(), np.concatenate(I).tolist()); s = j['skins'][0]; k = next(i for i, x in enumerate(s['joints']) if j['nodes'][x]['name'].endswith(':' + bone)); M = acc(s['inverseBindMatrices'])[k].reshape(4, 4).T.astype(float); o = ORIGIN[bone]; D = np.eye(4); D[:3, 3] = (o[0], o[2], -o[1]); _bvh[bone] = t, (M @ D).T.ravel().round(6).tolist(), j['nodes'][s['joints'][k]]['name']; return _bvh[bone]
def wear(name, use, bone='Head', **o):
    f = Fig(name, use, **{**dict(scale=.01, reach=8, ground=False), **o}); t, m, full = worker(bone); f.more.update(bone=full.replace(':', ''), matrix=m, boned=True); f.fit = lambda p, d, off=.6, far=30: fit(t, p, d, off, far); return f
def fit(t, p, d, off, far):
    """From outside towards p: where the suit begins, a little in front of it."""
    d = unit(d); h = t.ray_cast(Vector(V(p) + d * far), Vector(-d), far + 14); return (V(h[0]) if h[0] else V(p)) + d * off
def strip(f, pts, nrm, w, col, th=.35, inner=None):
    """A band along points, each with the way it faces."""
    P, N = [V(p) for p in pts], [unit(n) for n in nrm]; m = len(P); W = [w] * m if np.isscalar(w) else w
    def fn(u, v): x = u * (m - 1); i = min(int(x), m - 2); k = x - i; p = P[i] + (P[i + 1] - P[i]) * k; n = unit(N[i] + (N[i + 1] - N[i]) * k); t = unit(P[min(i + 1, m - 1)] - P[max(i, 0)]); s = unit(np.cross(n, t)); return p + s * (v - .5) * (W[i] + (W[i + 1] - W[i]) * k)
    f.sheet(fn, m, 2, th, col, inner or col)
CARD, CARD2, TAPE, INK = '#b98d5c', '#a67c4e', '#aab0b6', '#26272c'
def cardboard_helmet():                                             # two boxes, one roll of tape, a whole evening
    f = wear('cardboard_helmet', 'helmet of cardboard and tape'); q = random.Random(2); H_ = T(*C) @ R(-15); f.hoop(4.7, 10.5, .55, LAMP[0], LAMP[1] - 1.2, LAMP[2] + .2, CARD, 16, R(90, 0, 0)); f.hoop(5.2, 1.8, .3, LAMP[0], LAMP[1] - 4.6, LAMP[2] + .2, TAPE, 16, R(90, 0, 0)); f.stack.append(f.M @ H_); prof = [(19.6, 4.6), (20.2, 10.0), (17.4, 15.2), (10.6, 19.4), (3.0, 21.2)]; n = 8; A = [2 * math.pi * (i + .5) / n for i in range(n)]
    for i in range(n):                                              # eight cut pieces that nearly meet
        a, b = A[i], A[(i + 1) % n]; col = CARD if i % 2 else CARD2; g = .045
        def fn(u, v, a=a, b=b if b > a else b + 2 * math.pi): x = v * (len(prof) - 1); k = min(int(x), len(prof) - 2); r, z = V(prof[k]) + (V(prof[k + 1]) - V(prof[k])) * (x - k); t = a + (b - a) * (g + u * (1 - 2 * g)); w = math.cos((b - a) / 2) / math.cos(t - (a + b) / 2); return V(r * w * math.cos(t), r * w * math.sin(t), z + .5 * math.sin(i * 2.1))
        f.sheet(fn, 5, 5, .55, col, '#8a6540')
        P = [V(r * math.cos(a), r * math.sin(a), z) * 1.018 for r, z in prof]; strip(f, P, [V(math.cos(a), math.sin(a), .1 + .35 * k) for k in range(5)], 2.7, TAPE, .3)
    f.cyl(3.6, .7, 0, 0, 21.3, TAPE, 10, bevel=.2); [strip(f, [V(19.9 * math.cos(t), 19.9 * math.sin(t), 4.9 + .5 * math.sin(t * 3)) for t in np.linspace(a0, a1, 7)], [V(math.cos(t), math.sin(t), 0) for t in np.linspace(a0, a1, 7)], 4.6, CARD2, .6) for a0, a1 in ((-2.95, -.2), (.0, 2.7))]
    for i, a in enumerate(np.radians((-150, -128, -52, -30))):     # runes, felt pen, spelling uncertain
        with f.push(T(20.4 * math.cos(a), 20.4 * math.sin(a), 5) @ R(0, 0, math.degrees(a) + 90)): [f.box(.42, .3, L, x, 0, z, INK, 0, rot=R(0, r, 0)) for x, z, L, r in ((((-.8, 0, 3, 0), (.2, .7, 2.2, 50), (.2, -.6, 2.2, -50)), ((0, 0, 3, 0), (.6, .8, 1.6, 40), (-.6, .8, 1.6, -40)), ((-.7, 0, 3, 0), (.7, 0, 3, 0), (0, 0, 2.2, 40)), ((0, 0, 3, 14), (0, 0, 3, -30)))[i])]
    nose = [(-2.5, 6.2), (2.5, 6.2), (2.1, -1.5), (1.2, -4.4), (-1.2, -4.4), (-2.1, -1.5)][::-1]; f.plate(nose, .6, CARD, .1, T(0, -20.5, 0) @ R(4)); f.plate([(-3.0, 1.0), (3.0, 1.4), (3.0, -1.0), (-3.0, -1.4)][::-1], .4, TAPE, 0, T(0, -21.0, 5.0))
    for s in (-1, 1):
        a = math.radians(-90 + s * 68); f.plate([(-3.8, 0), (3.8, 0), (3.2, -9), (0, -12), (-3.2, -9)], .6, CARD2 if s < 0 else CARD, .1, T(20.6 * math.cos(a), 20.6 * math.sin(a), 5) @ R(0, 0, math.degrees(a) + 90) @ R(-7)); f.plate([(-3, 1.1), (3, 1.1), (3, -1.1), (-3, -1.1)][::-1], .4, TAPE, 0, T(21.1 * math.cos(a), 21.1 * math.sin(a), 4.4) @ R(0, 0, math.degrees(a) + 90) @ R(0, s * 7, 0))
        Q = curve([(s * 16.6, 1, 11), (s * 24, 0, 13.6), (s * 29.4, -2, 20), (s * 29, -4.6, 28.4)], 3); m = len(Q); bm_pipe(f, [(*p, 4.6 * (1 - i / m) ** .8 + .25) for i, p in enumerate(Q)], CARD, 8, False)
        for i in (1, 4, 7): d = unit(Q[i + 1] - Q[i - 1]); r = 4.6 * (1 - i / m) ** .8 + .45; f.hoop(r, 1.6, .25, 0, 0, 0, TAPE, 8, aim(Q[i], Q[i] + d))
    return f
def beard():                                                        # red wool, two plaits, and M16 nuts for beads
    f = wear('beard', 'false beard, hooked over the ears', budget=2300); red, dk = '#a4481e', '#6e2a12'; c = f.clay(red, 1500, .75, 1, 1.4); arc = lambda a, z, o=1.5: V(C[0] + (RH * math.cos(math.asin(np.clip((z - C[2]) / RH, -1, 1))) + o) * math.sin(math.radians(a)), C[1] - (RH * 1.04 * math.cos(math.asin(np.clip((z - C[2]) / RH, -1, 1))) + o) * math.cos(math.radians(a)), z); c.add(chain([(*arc(a, z), r) for a, z, r in ((-84, 19, 1.4), (-66, 13, 2.6), (-42, 9.6, 3.6), (-18, 8.0, 4.2), (0, 7.6, 4.4), (18, 8.0, 4.2), (42, 9.6, 3.6), (66, 13, 2.6), (84, 19, 1.4))], 3), 0)
    c.add(chain([(0, -15.6, 7, 6.0), (0, -20.0, -2, 6.4), (0, -21.6, -11, 4.6), (0, -21.6, -18, .8)], 3), 3); c.add(chain([(8, -13.4, 7.6, 4.0), (9.0, -18.0, -1, 3.6), (8.0, -20.4, -8, .9)], 3), 2, mir=True); c.push(lambda x, y, z: .75 * np.sin(x * 1.5 + 1.2 * np.sin(z * .30)) * smooth(17, 8, z) + .3 * np.sin(x * 3.1 + z * .4)); m = f.clay(red, 420, .6, 1, 1.4); m.add(chain([(.6, -20.6, 12.6, 1.5), (5.4, -20.0, 11.6, 2.0), (11.0, -17.6, 13.0, 1.5), (14.4, -16.4, 16.4, .4)], 3), .6, mir=True); m.push(lambda x, y, z: .3 * np.sin((np.abs(x) - z) * 2.2)); m.tint('#d9743a', lambda x, y, z: .6 * smooth(12, 14, z)); c.tint(dk, lambda x, y, z: .5 * smooth(-6, -16, z))
    for s in (-1, 1):
        p = f.clay('#b9562a', 230, .6, 1, 1.4); P = curve([(s * 5.4, -20.4, -4, 1), (s * 6.4, -22.6, -12, 1), (s * 6.0, -22.8, -21, 1)], 4); [p.add(ball((x + s * (.7 if i % 2 else -.7), y, z), (1.75, 1.6, 1.7)), .5) for i, (x, y, z, _) in enumerate(P)]; f.cyl(2.3, 1.7, s * 6.0, -22.8, -22.6, 'm#c08a3e', 6, bevel=.3); p.add(chain([(s * 6.0, -22.8, -23, 1.4), (s * 6.0, -22.8, -27.4, .3)]), 0)
        f.pipe([tuple(arc(s * 82, 18.4, 1.6)), (s * 21.4, -3.4, 22), (s * 22.4, 2.0, 27.6), (s * 21.4, 6.6, 25.4), (s * 20.4, 7.4, 21.6)], .42, 'm#8d949c', 6)
    return f
FELT, LICHEN = '#4a3f63', '#b7c7a0'
def pointed_hat():
    f = wear('pointed_hat', 'pointed felt hat', budget=2700); q = random.Random(5); f.stack.append(f.M @ T(*C) @ R(-15, 3, 0)); c = f.clay(FELT, 1700, .9, 1, 1.3); c.add(spin([(0, 7.0), (33.4, 5.2), (34.4, 6.0), (33.8, 7.0), (18.4, 9.6), (0, 9.6)], .5), 0); c.add(chain([(0, 0, 9, 18.2), (0, .6, 17, 15.2), (.4, 2.0, 27, 11.0), (1.6, 4.2, 38, 7.2), (5.0, 8.0, 48, 4.4), (11.6, 11.4, 54, 2.6), (18.0, 12.6, 53, .8)], 4), 1.6); lamp = (T(*C) @ R(-15, 3, 0)).inverted() @ Vector(LAMP); c.add(ball((lamp[0], lamp[1] - .6, lamp[2] + 1.9), (4.8, 5.8, 4.0)), 1.6); c.cut(ball((0, 0, 0), (19.0, 19.7, 18.7)), .2); c.push(lambda x, y, z: -.0024 * x * x * smooth(18, 27, np.hypot(x, y)) + .4 * np.sin(np.arctan2(y, x) * 4 + .6) * smooth(18, 32, np.hypot(x, y)) + .55 * np.sin(z * .62 + x * .12) * smooth(22, 30, z)); c.tint('#6e5f8a', lambda x, y, z: .5 * smooth(.2, .8, noise(x, y, z, 5)))
    f.hoop(17.9, 4.0, 1.5, 0, .2, 11.4, LICHEN, 28, None, -1.0); f.box(5.6, 1.2, 5.6, 6.4, -18.0, 11.6, 'm#c08a3e', .4, 1, rot=R(0, 0, 20)); f.box(3.2, 1.5, 3.2, 6.4, -18.0, 11.6, LICHEN, .1, 1, rot=R(0, 0, 20))
    def on(a, z, o=.2): r = np.interp(z, (9, 17, 27, 38), (18.2, 15.4, 11.2, 7.4)) * 1.085 + o + .25; return T(r * math.sin(math.radians(a)) + np.interp(z, (9, 27, 38), (0, .4, 1.6)), -r * math.cos(math.radians(a)) + np.interp(z, (9, 27, 38), (0, 2.0, 4.2)), z) @ R(0, 0, a) @ R(-22)
    f.plate([(2.6 * math.cos(t), 2.6 * math.sin(t)) for t in np.linspace(-2.2, 2.2, 9)] + [(1.5 * math.cos(t) + .9, 1.9 * math.sin(t)) for t in np.linspace(1.9, -1.9, 7)], .6, '#e6dfb8', 0, on(-24, 24, 1.0)); [f.plate(star(5, r, r * .42), .5, '#e6dfb8', 0, on(a, z)) for a, z, r in ((16, 21, 2.0), (52, 29, 1.7), (-70, 19, 2.0), (120, 24, 2.4), (-140, 26, 2.2), (170, 18, 2.0), (6, 34, 1.3))]
    with f.push(on(38, 18.6, .3)): f.plate([(-2.6, -2.4), (2.4, -2.8), (2.8, 2.2), (-2.2, 2.6)][::-1], .5, '#8a5a4a', 0); [f.rod((x, -.4, z), (x * 1.32, -.4, z * 1.32), .16, '#e6dfb8', 4) for x, z in ((-2.4, -1), (-2.3, 1), (2.4, -1), (2.5, 1), (-1, -2.4), (1, -2.5), (-1, 2.3), (1, 2.2))]
    return f
def spectacles():                                                   # two hose clamps and a paper clip
    f = wear('spectacles', 'round spectacles'); br = 'm#d0964a'
    for s in (-1, 1):
        a = s * 21.5; p = V(math.sin(math.radians(a)), -math.cos(math.radians(a)), 0) * 21.2 + C; m = T(*p) @ R(0, 0, a) @ R(90)
        with f.push(m): f.lathe([(5.5, -.5), (6.3, -.5), (6.5, 0), (6.3, .5), (5.5, .5), (5.3, 0), (5.5, -.5)], 0, 0, 0, br, 26); f.box(2.4, 1.6, 1.8, s * 6.6, 0, 0, br, .3, 1)
        f.pipe([(s * 13.8, -16.4, 22.6), (s * 19.8, -7.0, 23.6), (s * 21.8, 2, 28.2), (s * 21.6, 8.4, 26.0), (s * 20.8, 9.2, 22.4)], .42, br, 6); [f.rod(p + V(math.cos(math.radians(a)) * x, math.sin(math.radians(a)) * x, z) + V(0, -.75, 0), p + V(math.cos(math.radians(a)) * (x + 1.7), math.sin(math.radians(a)) * (x + 1.7), z + 2.6) + V(0, -.75, 0), .16, 'g#ffffff', 4) for x, z in ((1.4, .8), (2.8, .4))]
    f.pipe([(-2.3, -20.2, 23), (-1.2, -20.8, 24.6), (1.2, -20.8, 24.6), (2.3, -20.2, 23)], .42, br, 6); f.cyl(1.05, 1.7, 0, -20.8, 24.6, TAPE, 10, rot=R(0, 90, 0), bevel=.2); return f
def vial_strap():
    f = wear('vial_strap', 'leather strap with vials', 'Spine2'); lea, dk = '#7a4c2a', '#4a2c18'; G = [((13.5, 11, 30), (.35, .3, 1)), ((13.0, 4, 31), (.35, 0, 1)), ((12.2, -4, 30), (.25, -.4, 1)), ((10.4, -10, 26), (.2, -1, .45)), ((7.0, -14, 21), (.1, -1, .1)), ((2.4, -14, 16), (0, -1, 0)), ((-2.4, -14, 11), (0, -1, 0)), ((-7.4, -13, 6), (-.15, -1, 0)), ((-12.4, -10, 1.6), (-.6, -1, 0)), ((-16, -4, -2), (-1, -.4, 0)), ((-17, 4, -4.4), (-1, .1, 0)), ((-15, 12, -5.4), (-1, .7, 0))]; P = [f.fit(p, d, 1.0) for p, d in G]; N = [unit(d) for _, d in G]
    for _ in range(2): P = [P[0]] + [b * .5 + (a + c) * .25 if ((a + c) / 2 - b) @ n < 0 else np.maximum(0, 1) * b * .5 + (a + c) * .25 for a, b, c, n in zip(P, P[1:], P[2:], N[1:])] + [P[-1]]
    P = [V(p) + n * max(0, (f.fit(g[0], g[1], .9) - p) @ n) for p, n, g in zip(P, N, G)]; strip(f, P, N, 5.4, lea, .8, dk); [strip(f, [p + n * .15 for p, n in zip(P, N)], N, w, c, 1.0) for w, c in ((4.6, '#8a5a34'),)]
    q = random.Random(3); cols = ('g#7fe06a', 'g#5fc4f0', 'g#ff8a3a', 'g#e85a9a', 'g#f0d04a')
    for i, col in zip((3.55, 4.55, 5.5, 6.45, 7.4), cols):
        k = int(i); t = i - k; p = P[k] + (P[k + 1] - P[k]) * t; n = unit(N[k] + (N[k + 1] - N[k]) * t); up = unit(V(.18, 0, 1) + n * -.1); m = frame(p + n * 1.7, -n, up); h = q.uniform(.55, .85)
        with f.push(m): f.lathe([(0, -4.4), (1.3, -4.1), (1.65, -3.2), (1.65, -4.2 + 6.4 * h), (0, -4.2 + 6.4 * h)], 0, 0, 0, col, 10); f.lathe([(1.7, -4.2 + 6.4 * h), (1.7, 2.6), (1.0, 3.6), (1.0, 4.4), (1.35, 4.8), (1.35, 5.2), (0, 5.2)], 0, 0, 0, '#cfe0dc', 10); f.cyl(.95, 1.9, 0, 0, 5.8, '#c49a62', 8, r2=1.15, bevel=.2); [f.hoop(1.7, .95, .4, 0, 0, z, dk, 10) for z in (-2.2, 1.2)]
        [f.ball(.42, *(p + n * .8 + V(math.cos(a) * 2.2, 0, 0) + up * z), 'm#d0964a', 6, 4) for a in (0, math.pi) for z in (-2.2, 1.2)]
    k = 2; m = frame((P[2] + P[3]) / 2 + unit(N[2] + N[3]) * .9, -unit(N[2] + N[3]), P[2] - P[3])
    with f.push(m): f.pipe([(-3.1, 0, -2.2), (3.1, 0, -2.2), (3.1, 0, 2.2), (-3.1, 0, 2.2), (-3.1, 0, -2.2)], .45, 'm#d0964a', 6); f.rod((0, -.3, -2.2), (0, -.5, 2.4), .35, 'm#d0964a', 5)
    return f
def paper_crown():                                                  # cut with the good scissors; one tooth is bent
    f = wear('paper_crown', 'paper crown with gems'); f.stack.append(f.M @ T(*C) @ R(-11, 5, 0)); gold, back = '#e8b83a', '#f2e6c4'; n = 9; r0, r1 = 17.6, 19.4
    def edge(t): x = (t * n) % 1; return 8.6 + 6.4 * (1 - abs(2 * x - 1)) * (1.12 if int(t * n) == n // 2 else 1)
    def fn(u, v): t = u; a = 2 * math.pi * t - math.pi / 2 - math.pi / n + math.pi; top = edge(min(t, .99999)); z = 6.2 + v * (top - 0); k = v * top / 15; bend_ = 2.6 * max(0, v - .55) * (int(t * n) == 6); r = r0 + (r1 - r0) * k + bend_; return V(r * math.cos(a), r * 1.03 * math.sin(a), z)
    f.sheet(fn, 4 * n + 1, 5, .32, gold, back); at = lambda i, z: 2 * math.pi * (i + .5) / n - math.pi / 2 - math.pi / n + math.pi
    for i in range(n):
        a = at(i, 0); big = i % 2 == 0; r = r0 + .9; m = T(r * math.cos(a), r * 1.03 * math.sin(a), 11.2) @ R(0, 0, math.degrees(a) + 90) @ R(-6)
        with f.push(m): f.plate([(2.1 * math.cos(t) * (1 if big else .8), 2.6 * math.sin(t) * (1 if big else .8)) for t in np.linspace(0, 2 * math.pi, 6 if big else 4, endpoint=False) + (0 if big else math.pi / 4)], .9, ('#e8603c', '#1f7f83', '#8a3f8f')[i % 3], .4); f.plate([(-.9, .4), (-.2, 1.2), (.1, .9), (-.6, .1)], .3, '#fff6e6', 0, T(0, -.52, .3))
        f.ball(1.0, (r1 + .1) * math.cos(a), (r1 + .1) * 1.03 * math.sin(a), 6.2 + edge((i + .5) / n) + .2, '#1f5f63' if big else '#e8603c', 8, 5, (1, 1, 1))
    for k in range(2 * n): a = 2 * math.pi * (k + .25) / (2 * n) + .1; f.box(1.5, .3, .7, (r0 + .5) * math.cos(a), (r0 + .5) * 1.03 * math.sin(a), 7.4, '#e8603c' if k % 2 else '#1f5f63', 0, rot=R(0, 0, math.degrees(a) + 90))
    [f.box(1.8, .3, .3, 1.5, 19.3, z, 'm#c4ccd4', 0) for z in (8, 11)]; return f
def hood():
    f = wear('hood', 'hood with a torn edge', budget=1900); c = f.clay('#56603c', 1700, .85, 1, 1.3); c.add(ball(C + V(0, 1.4, .4), (22.6, 23.2, 22.6)), 0); c.add(chain([(0, 12, 38, 9), (0, 22, 37, 5.6), (1.5, 31, 30, 2.6), (2.0, 34.6, 22, .7)], 4), 6); c.add(ball(LAMP + V(.6, -.6, .6), (6.4, 7.4, 6.2)), 5); c.add(ball((0, 3, 3.4), (22.4, 23, 8)), 5); c.cut(ball(C, (20.4, 21.0, 20.4)), .3); c.cut(ball(C + V(0, -17, .6), (17.4, 21, 15.6)), 1.2); c.cut(ball((0, 1.2, 1), (17.6, 16.2, 12)), .6); c.cut(box((0, 0, -10), (90, 90, 18), .1), .2); c.push(lambda x, y, z: .7 * np.sin(z * .55 + np.abs(x) * .28 + y * .12) * smooth(34, 12, z) + .5 * np.sin(np.arctan2(y, x) * 13) * smooth(4, -1, z)); c.tint('#3a4228', lambda x, y, z: .7 * smooth(21.4, 20.6, np.sqrt((x / 1.0) ** 2 + ((y - 1.2) / 1.03) ** 2 + (z - 22.5) ** 2))); c.tint('#7d8a56', lambda x, y, z: .4 * smooth(.2, .8, noise(x, y, z, 5)))
    [f.rod(p, V(p) + V(.2, -.5, -5.4), .5, '#c9a86a', 6) for p in ((-4.6, -18.4, 3.6), (4.2, -18.6, 3.6))]; [f.ball(1.1, *p, '#c9a86a', 7, 5) for p in ((-4.4, -18.9, -2.2), (4.4, -19.1, -2.2))]; return f
WOOL, GILT = '#2b2f3a', '#d9b46a'
def dm_cloak():                                                     # the blanket from the sofa, with a valve wheel for a clasp
    f = wear('dm_cloak', "the game master's cloak", 'Spine2', budget=4200); blue, lin_ = '#35405e', '#7a2a32'; O = 44
    def edge(a, v, off=0):
        """a: degrees from the back, v: 0 at the neck, 1 at the hem"""
        t = math.radians(a); k = v ** .62 if v < .22 else None; X = np.interp(v, (0, .07, .16, .26, .5, 1), (12.6, 17.5, 25.0, 30.2, 32.6, 36.6)); Y = np.interp(v, (0, .07, .16, .26, .5, 1), (12.0, 15.0, 19.0, 21.6, 23.6, 27.0)); cy = np.interp(v, (0, .12, .3, 1), (3.0, 6.0, 9.4, 9.8)); z = np.interp(v, (0, .07, .16, .26, .5, 1), (36.8, 35.6, 32.6, 27.0, 9.0, -31.0)); w = (2.4 * smooth(.2, .9, v)) * math.sin(t * 9 + .7 * math.sin(t * 3)) + .8 * smooth(.3, 1, v) * math.sin(t * 17 + 1); ff = np.interp(abs(a), (0, 110, 180 - O), (1, 1, .80)); return V((X * ff + w + off) * math.sin(t), cy + (Y + w + off) * math.cos(t), z + 1.6 * v * math.cos(t * 5))
    span = 180 - O; fn = lambda u, v: edge(-span + 2 * span * u, v); f.sheet(fn, 41, 13, 1.0, blue, lin_)
    for lo_, hi_ in ((.925, .965),): f.sheet(lambda u, v: edge(-span + 2 * span * u, lo_ + (hi_ - lo_) * v, .75), 41, 2, .3, GILT, GILT)
    for s in (-1, 1): f.sheet(lambda u, v, s=s: edge(s * (span - 1.0 - 4.2 * (v if s > 0 else 1 - v)), .08 + .88 * u, .75), 12, 2, .3, GILT, GILT)
    c = f.clay('#46526f', 640, .8, 1, 1.4); c.add(chain([(*(V(13.6 * math.sin(t), 2.4 - 13.0 * math.cos(t), 34.6 + 2.6 * (1 - math.cos(t)) - 1.2 * math.cos(t))), 3.4 + .5 * math.sin(t * 5)) for t in np.linspace(.42, 2 * math.pi - .42, 22)]), 0); c.push(lambda x, y, z: .55 * np.sin(np.arctan2(y - 2, x) * 11 + z * .9))
    p = V(0, -14.6, 29.6)
    with f.push(T(*p) @ R(80)): f.lathe([(3.5, -.5), (4.4, -.6), (4.7, 0), (4.4, .6), (3.5, .5), (3.3, 0), (3.5, -.5)], 0, 0, 0, 'm#d9a552', 20); f.cyl(1.3, 1.6, 0, 0, 0, 'm#d9a552', 10, bevel=.3); [f.rod((1 * math.cos(a), 1 * math.sin(a), 0), (3.8 * math.cos(a), 3.8 * math.sin(a), 0), .5, 'm#d9a552', 6) for a in np.linspace(.3, .3 + 2 * math.pi, 5, endpoint=False)]
    for s in (-1, 1): e = edge(s * span, .16, .4); f.pipe([tuple(p + V(s * 4.4, 0, .6)), tuple(p * .5 + e * .5 + V(0, -2.2, -1.2)), tuple(e + V(0, -.4, 0))], .55, 'm#d9a552', 6); f.ball(1.5, *e, 'm#d9a552', 8, 6)
    q = random.Random(8)
    for a, v, r in ((-14, .42, 3.6), (22, .55, 2.8), (-46, .60, 2.6), (54, .36, 2.4), (6, .74, 3.2), (-30, .80, 2.4), (40, .80, 2.6), (-72, .40, 2.2), (78, .62, 2.6), (-88, .76, 2.6), (100, .44, 2.2), (-108, .56, 2.2)): x = edge(a, v, .9); d = unit(V(math.sin(math.radians(a)), math.cos(math.radians(a)), .05)); f.plate(star(5 if r < 3 else 8, r, r * .4, q.uniform(0, 70)), .4, GILT, 0, frame(x, -d, (0, 0, 1)))
    return f
def visor():                                                        # a card dealer's eyeshade, bottle green
    f = wear('visor', "the game master's green eyeshade"); f.stack.append(f.M @ T(*C) @ R(-16)); gr = '#2f8a5a'
    f.hoop(18.7, 3.4, .9, 0, 0, 6.2, '#2b2f3a', 30); f.hoop(19.55, .7, .25, 0, 0, 7.4, 'm#d9b46a', 30); f.hoop(19.55, .7, .25, 0, 0, 5.0, 'm#d9b46a', 30); fn = lambda u, v: (lambda a, k: V((19.0 + 12.6 * k) * math.sin(a), -(19.2 + 13.4 * k) * math.cos(a), 6.0 + 1.2 * k - 7.4 * k * abs(math.sin(a)) ** 1.6))(math.radians(-74 + 148 * u), v * math.sin(math.pi * min(1, max(0, u))) ** .55); f.sheet(fn, 25, 6, .5, gr, '#1f6a44'); f.pipe([tuple(fn(u, 1)) for u in np.linspace(.0, 1, 21)], .55, 'm#d9b46a', 6); f.box(5, 1.4, 2.6, 0, 19.4, 6.2, 'm#c4ccd4', .3, 1); return f
MAKE = dict(cardboard_helmet=cardboard_helmet, beard=beard, pointed_hat=pointed_hat, spectacles=spectacles, vial_strap=vial_strap, paper_crown=paper_crown, hood=hood, dm_cloak=dm_cloak, visor=visor)

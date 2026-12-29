"""Bodies, faces, clothes and weapons for the miniatures, in millimetres for a person of 58 mm. The front is -y; R is their own right hand (-x)."""
import math, random, bmesh
import numpy as np
from mathutils import Matrix, Vector
from sculpt import Fig, V, unit, T, R, frame, aim, curve, cap, chain, ball, box, slab, spin, ring, noise, smooth
SIDE = dict(R=-1, L=1); UP = (0, 0, 1)
def bend(a, b, l1, l2, hint):
    """Where the elbow or knee goes."""
    a, b = V(a), V(b); d = b - a; L = min(np.linalg.norm(d), (l1 + l2) * .998); u = unit(d); k = (l1 * l1 - l2 * l2 + L * L) / (2 * L); h = V(hint); h = h - u * (h @ u); return a + u * k + unit(h) * math.sqrt(max(0, l1 * l1 - k * k))
class Man:
    def __init__(s, f, hip=(0, 0, 29), lean=(0, 0), twist=0, R=(-13, -4, 28), L=(13, -4, 28), eR=(-.5, 1, -.6), eL=(.5, 1, -.6), fR=(-5, 0, 0), fL=(5, 0, 0), kR=(-.25, -1, 0), kL=(.25, -1, 0), look=(0, 0, 0), sw=8.4, hw=3.7, th=15.5, neck=6.2, arm=(11.6, 10.8), leg=(13.4, 13.2), turn=0, footz=(0, 0), shrug=(0, 0)):
        s.f = f; P = Vector(hip); C = T(*P) @ rot(lean[0], lean[1], twist); s.C = C; s.P = T(*P) @ rot(0, 0, turn); s.hip = P; s.th = th; c3 = lambda *a: np.array(C @ Vector(a)); s.top = c3(0, 0, th)
        s.sh = dict(R=c3(-sw, 0, th + shrug[0]), L=c3(sw, 0, th + shrug[1])); s.hand = dict(R=V(R), L=V(L)); s.sw = sw
        for k in 'RL':                                              # a hand too far away comes closer
            d = s.hand[k] - s.sh[k]; m = sum(arm) * .985; n = np.linalg.norm(d); s.hand[k] = s.sh[k] + d * min(1, m / n)
        s.el = {k: bend(s.sh[k], s.hand[k], *arm, h) for k, h in (('R', eR), ('L', eL))}; s.hj = {k: np.array(s.P @ Vector((SIDE[k] * hw, 0, -.5))) for k in 'RL'}; s.foot = dict(R=fR, L=fL); s.fz = dict(R=footz[0], L=footz[1])
        s.ank = {k: V(s.foot[k][0], s.foot[k][1], 2.9 + s.fz[k]) for k in 'RL'}; s.kn = {k: bend(s.hj[k], s.ank[k], *leg, h) for k, h in (('R', kR), ('L', kL))}; s.H = T(*c3(0, -.6, th + neck)) @ rot(look[1], look[2], look[0])
        s.wr = {k: s.hand[k] - unit(s.hand[k] - s.el[k]) * 2.0 for k in 'RL'}
    def legs(s, c, a=4.3, b=3.2, d=2.2, calf=1.0, k=1.2):
        f = s.f; c.add(ball((0, .6, .3), (5.4, 4.2, 3.8)), k, s.P)
        for q in 'RL':
            h, n, an = s.hj[q], s.kn[q], s.ank[q]; c.add(cap(h, n, a, b), k); c.add(cap(n, an, b * .92, d), k)
            if calf: back = unit(np.cross(np.cross(an - n, V(0, -1, 0)), an - n)) * -1; back = back if back[1] > -.2 else -back; c.add(ball(n + (an - n) * .3 + back * .9, (b * .85 * calf, b * .85 * calf, 3.4), aim(n, an)), 1.0)
        return c
    def torso(s, c, w=1, belly=1, chest=1, k=1.6):
        c.add(ball((0, .3, 5), (5.2 * w * belly, 3.8 * belly, 5.4)), k, s.C); c.add(ball((0, 0, 11), (6.9 * w, 4.6 * chest, 5.4)), k, s.C); [c.add(cap(s.sh[q], np.array(s.C @ Vector((SIDE[q] * 2, .8, s.th + 1.4))), 3.0, 2.6), k) for q in 'RL']; return c
    def arms(s, c, a=3.0, b=2.4, w=1.7, delt=3.5, k=1.0, which='RL'):
        for q in which: c.add(ball(s.sh[q], delt), k); c.add(cap(s.sh[q], s.el[q], a, b), k); c.add(cap(s.el[q], s.wr[q], b * 1.05, w), k)
        return c
    def fist(s, c, q, axis, r=1.0):
        """A hand closed around something that runs along the axis."""
        h = s.hand[q]; ax = unit(axis); fore = unit(h - s.el[q]); out = np.cross(ax, fore); out = unit(out) if np.linalg.norm(out) > .1 else unit(np.cross(ax, V(0, 0, 1) if abs(ax[2]) < .8 else V(0, 1, 0))); fwd = unit(np.cross(out, ax)); fwd = fwd if fwd @ fore > 0 else -fwd; m = Matrix(((*(out), 0), (*(fwd), 0), (*(ax), 0), (0, 0, 0, 1))).transposed().to_3x3().to_4x4(); c.add(ball(h, (2.2 * r, 2.3 * r, 2.5 * r), m), .6); c.add(cap(s.wr[q], h, 1.7 * r, 1.9 * r), .8)
        for i in range(4): p = h + ax * (1.75 - i * 1.15) * r; c.add(cap(p + out * 1.5 * r + fwd * .9 * r, p - out * 1.3 * r + fwd * 1.7 * r, .72 * r, .68 * r), .15)
        c.add(cap(h + ax * 1.9 * r + out * .4 * r - fwd * .4 * r, h + ax * 2.0 * r - out * 1.1 * r + fwd * 1.1 * r, .8 * r, .65 * r), .2); return c
    def open(s, c, q, dirn, palm, r=1.0, spread=.35, curl=.0):
        """A flat hand: fingers along dirn, palm facing palm."""
        h = s.hand[q]; d = unit(dirn); p = V(palm); p = unit(p - d * (p @ d)); side = np.cross(d, p); m = Matrix(((*side, 0), (*d, 0), (*p, 0), (0, 0, 0, 1))).transposed().to_3x3().to_4x4(); c.add(ball(h, (2.1 * r, 2.5 * r, 1.2 * r), m), .6); c.add(cap(s.wr[q], h, 1.6 * r, 1.7 * r), .8); th = SIDE[q] * (1 if (np.cross(d, p) @ V(1, 0, 0)) > 0 else 1)
        for i in range(4): a = (i - 1.5); b0 = h + side * a * .95 * r + d * 1.7 * r; mid = b0 + (d + side * a * spread * .5) * 2.1 * r + p * curl * r; c.add(chain([(*b0, .72 * r), (*mid, .66 * r), (*(mid + (d + side * a * spread * .5) * 1.5 * r + p * curl * 2.2 * r), .5 * r)]), .3)
        t = side * (1 if (side @ (V(0, 0, 1) + V(0, -.5, 0))) > 0 else -1); c.add(chain([(*(h + t * 1.5 * r), .8 * r), (*(h + t * 2.9 * r + d * 1.4 * r + p * .5 * r), .62 * r)]), .3); return c
    def boots(s, c, r=1.0, tall=.45, cuff=True, k=.8, long=1.0, shin=2.6):
        for q in 'RL':
            m = T(s.ank[q][0], s.ank[q][1], s.fz[q]) @ rot(0, 0, s.foot[q][2]); L = long
            c.add(chain([(0, 1.7, 1.9, 1.9 * r), (0, -1.5, 1.8, 2.15 * r), (0, -5.2 * L, 1.35, 1.9 * r), (0, -6.6 * L, 1.25, 1.35 * r)]), k, m); up = s.ank[q] + (s.kn[q] - s.ank[q]) * tall; c.add(cap(s.ank[q] - V(0, 0, .8), up, 2.4 * r, shin * r), k)
            if cuff: c.add(ring(shin * r, .75), .3, aim(up, s.kn[q]))
            c.cut(box((0, -2, -2.6), (12, 24, 5)), .2, m)
        return c
    def head(s, col, tris=620, **kw): return face(s.f, s.H, col, tris, **kw)
    def cape(s, col, inner=None, long=34, wide=1.25, flow=5, sway=0, folds=3, amp=1.7, th=.8, nu=17, nv=9, ph=.6, drop=1.6, lift=0):
        C, w = s.C, s.sw
        def fn(u, v): a = u * 2 - 1; p = np.array(C @ Vector((w * 1.02 * a, 2.6 + (1 - a * a) * 1.9, s.th + drop + 1.0 - abs(a) ** 1.6 * 2.2))); g = v ** 1.35; return p + V(a * w * (wide - 1) * 1.6 * v + sway * g, flow * g + 1.6 * math.sin(math.pi * min(1, v * 1.4)) + amp * v ** .8 * math.sin(a * math.pi * folds + ph), -long * v + lift * g * g + 1.2 * v * math.cos(a * math.pi * folds + ph))
        s.f.sheet(fn, nu, nv, th, col, inner); return fn
def rot(pitch=0, roll=0, yaw=0): return R(0, 0, yaw) @ R(pitch, 0, 0) @ R(0, roll, 0)

def eyes(f, x=1.62, y=-3.95, z=.42, r=.66, white='#f4efe2', dark='#15100e', glow=None, pr=.4, look=0):
    for s in (-1, 1):
        if glow: f.ball(r * .95, s * x, y, z, 'g' + glow, 6, 4, (1.1, .7, .8)); f.ball(r * .42, s * x + look, y - r * .42, z, '#1a0d08', 5, 4, (.6, .6, 1.1)); continue
        f.ball(r, s * x, y, z, white, 6, 4, (1.1, .7, .82)); f.ball(r * pr / .5, s * x + look, y - r * .34, z, dark, 5, 4, (.62, .6, .72))
def face(f, M, skin, tris=620, jaw=1, chin=0, nose=1, hook=0, brow=1, ear='round', cheek=1, mouth='shut', eye=True, neck=True, long=1, lips=None, blush='#b5543f', stubble=None, thin=0, nw=1, soft=1, eyekw={}, socket=1, neck_to=(0, 1.8, -9), nr=1, vox=.3, crown=1):
    with f.push(M):
        c = f.clay(skin, tris, vox, soft, 1.15); c.add(ball((0, .6, 1.2), (4.1, 4.7, 4.3 * crown))); c.add(ball((0, -1.0, -2.5 * long), (3.2 * jaw - thin * .5, 3.4, 3.0 * long)), 1.6); c.add(ball((0, -3.4 - chin, -4.3 * long), (1.5 * jaw, 1.2, 1.2)), 1.2); c.add(ball((2.2, -2.7, -.7), (1.35 * cheek, 1.4, 1.1)), .9, mir=True)
        if thin: c.cut(ball((3.4, -3.2, -2.4), (1.4, 1.8, 1.5)), 1.2, mir=True)
        c.add(cap((.35, -4.25, 1.45), (2.7, -3.2, 1.7), .72 * brow, .55 * brow), .5, mir=True); c.cut(ball((1.68, -4.75, .4), (1.2, 1.15, .82)), .5, mir=True) if socket else None
        c.add(chain([(0, -4.2, 1.2, .55 * nw), (0, -4.9 - .5 * nose + hook * .5, .2, .62 * nw), (0, -4.6 - 1.05 * nose, -.8 - hook, .82 * nw)]), .4); c.add(ball((.68 * nw, -4.35 - .5 * nose, -1.0 - hook * .5), .55 * nw), .4, mir=True)
        if mouth == 'shut': c.cut(cap((-1.25, -4.65, -2.5 * long), (1.25, -4.65, -2.5 * long), .34), .15); c.add(cap((-.8, -4.05, -3.15 * long), (.8, -4.05, -3.15 * long), .5), .3)
        elif mouth in ('open', 'roar'): b = 1 if mouth == 'open' else 1.5; c.cut(ball((0, -4.6, -2.9 * long), (1.35 * b, 1.9, 1.0 * b)), .3); f.box(2.0 * b, .5, .55, 0, -4.15, -2.35 * long + .3 * b, '#efe6cf')
        elif mouth == 'grin': c.cut(chain([(-1.7, -4.35, -1.95 * long, .3), (0, -4.75, -2.65 * long, .42), (1.7, -4.35, -1.95 * long, .3)]), .15)
        if ear == 'round': c.add(ball((4.15, .5, 0), (.75, 1.2, 1.7)), .4, mir=True)
        elif ear: n = float(ear); c.add(chain([(4.0, .4, -.6, .95), (4.6 + n * .3, .8 + n * .25, .7 + n * .12, .85), (4.4 + n, 1.6 + n * .55, 1.6 + n * .55, .22)]), .4, mir=True)
        if neck: c.add(cap((0, 1.0, -3), neck_to, 2.6 * nr, 3.0 * nr), 1.0)
        c.tint(blush, lambda x, y, z: .5 * np.exp(-(((np.abs(x) - 2.5) / 1.3) ** 2 + ((z + 1) / 1.1) ** 2)) * (y < -1) + .45 * np.exp(-((x / 1.1) ** 2 + ((z + .9) / .8) ** 2)) * (y < -4.6)); c.tint(lips or '#8c3c34', lambda x, y, z: np.exp(-((x / 1.3) ** 4 + ((z + 2.75 * long) / .62) ** 2)) * (y < -3) * (.75 if lips else .4)); c.tint('#2a1614', lambda x, y, z: .85 * np.exp(-(((np.abs(x) - 1.68) / 1.25) ** 4 + ((z - .5) / .75) ** 2)) * (y < -2.4))
        if stubble: c.tint(stubble, lambda x, y, z: .5 * smooth(-1.2, -2.6, z) * (y < .5) * (z > -6))
        if mouth in ('open', 'roar'): c.tint('#3a0c10', lambda x, y, z: smooth(1.25, .8, np.sqrt((x / 1.35) ** 2 + ((z + 2.9 * long) / 1.1) ** 2) / (1 if mouth == 'open' else 1.45)) * (y < -2) * (y > -4.4))
        if eye: eyes(f, **eyekw)
    return c

# ------------------------------------------------------------------ bases
RIM = dict(hero=('m#d9a552', 'm#a3742f'), folk=('#c9b48a', '#a98f63'), foe=('m#4a4d52', 'm#35373b'), scene=('#3a332c', '#3a332c'))
GROUND = dict(earth=('#5a4632', '#6f5a3e'), grass=('#4d5b2c', '#6b7a38'), stone=('#6d6a66', '#85817a'), cave=('#4a4650', '#5e5a66'), wood=('#7a5530', '#8c6638'), snow=('#dfe6ea', '#ffffff'), swamp=('#3e4430', '#55603a'))
def base(f, kind='hero', r=23.5, h=3.4, top='earth', seed=1, stones=4, tufts=4, n=28):
    a, b = RIM[kind]; q = random.Random(seed); f.lathe([(0, 0), (r - .4, 0), (r, .4), (r, 1.2), (r - 1.5, h - .15), (r - 2.1, h - .1), (r - 2.3, h - .7)], mat=a, n=n); g, g2 = GROUND[top]; bm = bmesh.new(); rs = [0, .3, .62, .9, 1.0]; rings = []
    for k, w in enumerate(rs): m = 1 if not k else 18; rings.append([bm.verts.new((w * (r - 1.5) * math.cos(t), w * (r - 1.5) * math.sin(t), h - .1 + (-.75 if k == 4 else (.55 + .75 * q.random()) * (1 if k < 3 else .6)))) for t in (2 * math.pi * i / m for i in range(m))])
    for x, y in zip(rings, rings[1:]):
        for i in range(18): j = (i + 1) % 18; bm.faces.new((x[0], y[i], y[j]) if len(x) == 1 else (x[i], y[i], y[j], x[j]))
    f.add(bm, g, None, True); f.stack.append(f.M @ T(0, 0, h + .55))
    if top in ('stone', 'cave'):                                    # flagstones, some missing
        for i in range(7):
            t = i * 2 * math.pi / 6 + q.uniform(-.1, .1); d = .55 * r if i < 6 else 0; w = r * .27; P = [(d * math.cos(t) + w * q.uniform(.8, 1.12) * math.cos(a + .5), d * math.sin(t) + w * q.uniform(.8, 1.12) * math.sin(a + .5)) for a in (2 * math.pi * k / 6 for k in range(6))]
            if q.random() < .8: f.plate(P, 1.5, g2 if q.random() < .5 else g, .35, T(0, 0, q.uniform(-.5, -.1)) @ R(q.uniform(-3, 3), q.uniform(-3, 3), 0) @ R(-90) @ R(0, 0, 0) @ Matrix.Diagonal((1, 1, -1, 1)))
    for i in range(stones): t = q.uniform(0, 6.28); d = q.uniform(.5, .82) * r; stone(f, d * math.cos(t), d * math.sin(t), q.uniform(1.0, 2.4), q, g2 if top in ('stone', 'cave') else '#8a837a')
    for i in range(tufts): t = q.uniform(0, 6.28); d = q.uniform(.55, .85) * r; tuft(f, d * math.cos(t), d * math.sin(t), q.uniform(2.6, 4.2), q, dict(earth='#8a8a3c', grass='#7f9a3a', swamp='#6e7d34').get(top, '#7c7a45'))
def stone(f, x, y, r, q, col, z=-.3, flat=.7, n=12):
    bm = bmesh.new(); [bm.verts.new(unit((q.gauss(0, 1), q.gauss(0, 1), q.gauss(0, 1))) * V(r, r, r * flat) * q.uniform(.85, 1.1)) for _ in range(n)]; e = bmesh.ops.convex_hull(bm, input=bm.verts[:]); bmesh.ops.delete(bm, geom=[v for v in bm.verts if not v.link_faces], context='VERTS'); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); f.add(bm, col, T(x, y, z), False)
def tuft(f, x, y, h, q, col, n=6):
    for i in range(n): a = q.uniform(0, 6.28); d = q.uniform(.15, .5) * h; bm = bmesh.new(); w = .42; b = Vector((x + math.cos(a) * .5, y + math.sin(a) * .5, -.4)); s = Vector((-math.sin(a), math.cos(a), 0)) * w; o = Vector((math.cos(a), math.sin(a), 0)); v = [bm.verts.new(p) for p in (b - s, b + s, b + o * d + Vector((0, 0, h * q.uniform(.7, 1.1))), b - o * w)]; [bm.faces.new([v[k] for k in t]) for t in ((0, 1, 2), (1, 3, 2), (3, 0, 2))]; f.add(bm, col, None, False)

# ------------------------------------------------------------------ things to hold: made along z, the hand is at 0
STEEL, IRON, GOLD, WOOD, LEATHER, BONE = 'm#c4ccd4', 'm#7d838a', 'm#e0ae52', '#7a4f2a', '#6b4326', '#e2d6b4'
def sword(f, m, L=31, w=3.7, t=1.3, col=STEEL, hilt=GOLD, grip='#4a2a1c', guard=9.5, curved=0, taper=.72, tip=.2, belly=0, glow=None):
    with f.push(m):
        f.cyl(.75, 6.4, 0, 0, 0, grip, 7); f.ball(1.25, 0, 0, -3.9, hilt, 8, 6, (1, 1, .9))
        if guard: f.box(guard, 1.5, 1.4, 0, 0, 3.3, hilt, .4, 1)
        with f.push(T(0, 0, 3.6)): f.blade(L, w, t, col, tip, None, taper, curved, 6 if curved else 3, belly)
def dagger(f, m, L=13, **k): sword(f, m, L, **{**dict(w=2.6, t=1.1, guard=5), **k})
def haft(f, m, a, b, r=.85, col=WOOD, ends=IRON):
    with f.push(m): f.cyl(r, b - a, 0, 0, (a + b) / 2, col, 8); f.cyl(r * 1.45, 1.6, 0, 0, a + .6, ends, 8, bevel=.3) if ends else None
def axe(f, m, top=24, low=-16, two=True, col=STEEL, size=1.0, wood=WOOD):
    haft(f, m, low, top, 1.0, wood)
    with f.push(m @ T(0, 0, top - 4)):
        f.cyl(1.7, 5.4, 0, 0, 0, IRON, 10, bevel=.4); P = [(1.0, -1.6), (4.5, -2.6), (8.8, -6.6), (10.2, -2.6), (10.4, 1.8), (8.8, 6.4), (4.5, 2.6), (1.0, 1.9)]; P = [(x * size, z * size) for x, z in P]; f.plate(P, 1.7, col, .75); f.spike((0, 0, 2.4), (0, 0, 7), 1.2, col, 6)
        if two: f.plate([(-x, z) for x, z in P[::-1]], 1.7, col, .75)
        else: f.spike((-1, 0, 0), (-6.5 * size, 0, -1.2), 1.4, col, 5)
def spear(f, m, top=34, low=-24, head=9, w=3.6, col=STEEL, wood=WOOD, bind='#a03326'):
    haft(f, m, low, top, .8, wood, None)
    with f.push(m @ T(0, 0, top - .5)): f.cyl(1.15, 2.4, 0, 0, 0, bind, 8, bevel=.3); f.blade(head, w, 1.3, col, .5, T(0, 0, .8), 1.25, 0, 2, .3)
def bow(f, m, h=21, bend_=7, col='#8a5a2c', pull=0, tips='#e8d9b0', r=.95):
    """The grip is at 0, the arrow flies along -y of the frame."""
    with f.push(m):
        P = [(0, bend_ * .55 * 0 + (abs(t) ** 1.8) * bend_ - (1.6 if abs(t) > .97 else 0), t * h) for t in np.linspace(-1, 1, 13)]; bm_pipe(f, [(0, y, z, r * (1.15 - .6 * abs(z) / h)) for _, y, z in P], col, 7); f.cyl(1.25, 5, 0, 0, 0, LEATHER, 8, bevel=.3); y1 = P[0][1]; s = (0, max(y1, pull), 0) if pull else (0, y1, 0)
        f.rod((0, y1, P[0][2]), s, .16, '#efe7d2', 4); f.rod(s, (0, y1, P[-1][2]), .16, '#efe7d2', 4)
def arrow(f, a, b, col='#d8c7a0', head=STEEL, fl='#c23b2e', r=.38):
    f.rod(a, b, r, col, 5); f.spike(b, V(b) + unit(V(b) - V(a)) * 3.0, 1.0, head, 4); m = aim(a, b)
    for k in range(3): f.plate([(.2, .6), (1.4, .2), (1.4, 3.6), (.2, 5)], .25, fl, 0, m @ R(0, 0, 120 * k))
def bm_pipe(f, pts, col, n=8, smooth_=True):
    """A pipe whose thickness changes: (x, y, z, radius)."""
    pts = [V(p) for p in pts]; bm = bmesh.new(); prev = None; up = None
    for i, p in enumerate(pts):
        d = Vector(unit(pts[min(i + 1, len(pts) - 1)][:3] - pts[max(i - 1, 0)][:3])); up = d.orthogonal() if up is None else up; up = (up - d * up.dot(d)).normalized(); s = d.cross(up); rg = [bm.verts.new(Vector(p[:3]) + (up * math.cos(a) + s * math.sin(a)) * p[3]) for a in (2 * math.pi * k / n for k in range(n))]
        if prev: [bm.faces.new((prev[k], prev[(k + 1) % n], rg[(k + 1) % n], rg[k])) for k in range(n)]
        else: bm.faces.new(rg[::-1])
        prev = rg
    bm.faces.new(prev); f.add(bm, col, None, smooth_)
def round_shield(f, m, r=11, col='#9c2f2a', rim=STEEL, boss=STEEL, wood=True, art=None, n=28):
    """Its front looks along -y of the frame."""
    with f.push(m):
        f.lathe([(r - .9, .35), (r * .5, 1.35), (0, 1.7)], mat=col, n=n, rot=R(90)); f.lathe([(r - 1.4, .1), (r - 1.2, -.75), (r + .1, -.2), (r, .75), (r - .9, 1.0), (r - 1.4, .1)], mat=rim, n=n, rot=R(90)); f.lathe([(0, .95), (r * .5, .6), (r - .8, -.5)], mat='#5b3b22', n=n, rot=R(90)); f.lathe([(3.3, 1.2), (3.3, 1.9), (2.5, 2.1), (2.2, 3.1), (1.2, 3.8), (0, 4.0)], mat=boss, n=16, rot=R(90)); art and [f.plate(q, .5, c, 0, T(0, -1.45, 0)) for q, c in art]
        for k in range(8): a = math.pi * (k + .5) / 4; f.ball(.55, (r - .5) * math.cos(a), -1.05, (r - .5) * math.sin(a), boss, 6, 4)
def shield(f, m, P, col, rim=STEEL, t=1.3, curve_=.014, art=None):
    """A shield cut from an outline (x, z), bent backwards at its sides; its front looks along -y."""
    c = V(np.mean(P, 0)); big = [(c + (V(p) - c) * 1.10) for p in P]
    with f.push(m): f.plate(big, t, rim, .35, dome=curve_); f.plate(P, t, col, .25, T(0, -.55, 0), dome=curve_); art and [f.plate(q, .6, a, .12, T(0, -1.35, 0), dome=curve_) for q, a in art]
def star(n, r, r2, ph=90): return [((r if i % 2 == 0 else r2) * math.cos(math.radians(ph + 180 * i / n)), (r if i % 2 == 0 else r2) * math.sin(math.radians(ph + 180 * i / n))) for i in range(2 * n)]
def belt(m, c, z=2.2, r=(5.7, 4.6), t=.9):
    """A belt goes into a lump as a flat ring around the waist."""
    return c.add((lambda x, y, zz: np.maximum(np.abs(np.sqrt((x / r[0]) ** 2 + (y / r[1]) ** 2) - 1) * min(r) - t, np.abs(zz - z) - 1.0), V(-r[0] - 2, -r[1] - 2, z - 1.5), V(r[0] + 2, r[1] + 2, z + 1.5)), .3, m.C)
def horn(f, pts, r, col, n=8, k=8): Q = curve(pts, k); bm_pipe(f, [(*p[:3], max(.12, r * (1 - i / (len(Q) - 1)) ** .8)) for i, p in enumerate(Q)], col, n)
def pouch(f, m, s=1.0, col=LEATHER): f.push(m); f.box(3.4 * s, 2.0 * s, 3.4 * s, 0, 0, 0, col, .7, 2); f.box(3.6 * s, 2.3 * s, 1.4 * s, 0, 0, 1.1 * s, '#4e3019', .5, 1); f.ball(.42 * s, 0, -1.25 * s, .6 * s, GOLD, 6, 4); f.stack.pop()

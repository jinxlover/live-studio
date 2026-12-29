"""What you meet on the road, and two plain pieces for everything else."""
from body import *
from heroes5e import skull, flame, gem
def foe(name, use, k=1.05, budget=3800, **o): f = Fig(name, use, budget=budget, **o); f.stack[0] = Matrix.Scale(k, 4); return f
def tufts(c, items, k=.4):
    """Locks of fur: (root, tip, thickness)."""
    [c.add(cap(a, b, r, .12), k) for a, b, r in items]; return c
def claws(f, h, dirn, side, n=3, L=3.2, r=.55, col=BONE, w=1.1):
    d, s = unit(dirn), unit(side); [f.spike(V(h) + s * (i - (n - 1) / 2) * w + d * .4, V(h) + s * (i - (n - 1) / 2) * w * 1.3 + d * (L + .4), r, col, 4) for i in range(n)]
def goblin_body(f, skin='#8c9c36', cloth='#6a3f26', **kw):
    m = Man(f, **{**dict(hip=(0, 2, 13.2), lean=(30, 0), sw=6.6, hw=3.4, th=11, neck=5.0, arm=(9.4, 9.2), leg=(8.4, 8.2), fR=(-7, 5, 40), fL=(6.5, -5, -16), kR=(-.9, -1, 0), kL=(.6, -1, 0)), **kw}); c = f.clay(skin, 900, .38, 1, 1.2); m.legs(c, 3.2, 2.7, 1.8); m.torso(c, .85, 1.1, .85); m.arms(c, 2.3, 2.1, 1.6, 2.7); m.boots(c, 1.15, .2, False, shin=1.8, long=1.15); [c.add(ball(m.el[q], 2.3), .3) for q in 'RL']; [c.add(ball(m.kn[q] + V(0, -.6, .3), 2.5), .3) for q in 'RL']; [c.add(chain([(s * 1.3, -6.4, 1.2, 1.0), (s * 1.9, -9.6, .9, .55)]), .3, T(m.ank[q][0], m.ank[q][1], m.fz[q]) @ rot(0, 0, m.foot[q][2])) for q in 'RL' for s in (-1, 0, 1)]; c.tint('#5c7a35', lambda x, y, z: .55 * smooth(-.1, .7, noise(x, y, z, 1.7))); c.tint('#c08a4a', lambda x, y, z: .4 * smooth(4, 1, z)); t = f.clay(cloth, 480, .38); t.add(ball((0, 0, 7.5), (6.0, 5.1, 6.2)), 0, m.C); t.add(spin([(0, 2), (5.0, 2), (7.0, -5.5), (0, -5.5)]), 1, m.C @ rot(-24)); t.folds((0, 2), 7, .9, 16, 9); t.cut(ball((7.2, 0, 10.5), (3.3, 6, 5)), .4, m.C, True); t.cut(ball((0, -4.5, 12), (2.6, 3, 4)), .4, m.C); belt(m, f.clay('#3a2413', 150, .38), 1.6, (6.0, 5.1), .9); return m
def goblin_head(f, m, skin='#8c9c36', k=1.28, mouth='grin', **kw):
    m.H = m.H @ Matrix.Scale(k, 4); c = m.head(skin, 640, **{**dict(ear='6.4', jaw=1.15, chin=.9, nose=2.0, nw=1.15, hook=1.3, brow=1.7, mouth=mouth, thin=.2, crown=.86, cheek=1.2, eyekw=dict(glow='#ffd23c', z=.35, r=.8), lips='#5a2a14', blush='#b5532c'), **kw}); 
    c.tint('#c0703c', lambda x, y, z: .6 * smooth(5.2, 9, np.abs(x)))
    with f.push(m.H): [f.spike((x, -4.5 + abs(x) * .28, -2.1 + abs(x) * .3), (x * 1.05, -5.0 + abs(x) * .28, -3.6 + abs(x) * .3), .34, '#f4ecd0', 4) for x in (-1.4, -.5, .5, 1.4)]
    return c
def goblin():                                                       # all ears, elbows and a notched blade
    f = foe('goblin', 'goblin with a scimitar', 1.12); base(f, 'foe', 20, top='earth', seed=41, stones=4, tufts=3); m = goblin_body(f, R=(-15.5, 1, 31), L=(9, -12.5, 16), eR=(-1, .6, -.2), eL=(1, .3, -.6), look=(-4, -8, 6), twist=14); h = f.clay('#8c9c36', 240, .34); m.fist(h, 'R', (.3, .2, 1), 1.12); m.fist(h, 'L', (1, 0, .3), 1.1); goblin_head(f, m)
    with f.push(frame(m.hand['R'], (0, 1, 0), (.45, .30, .84))): sword(f, R(0, 0, 0), 21, 4.8, 1.2, IRON, '#5a4326', guard=6, curved=-5.5, taper=1.1, tip=.28, belly=.35)
    with f.push(T(*(m.hand['L'] + V(0, -2.2, 0))) @ R(-8, 0, 16)): round_shield(f, Matrix(), 7.6, '#7a4a26', IRON, IRON, n=18, art=[([(-6, 1.2), (6, 2.4), (6, 3.2), (-6, 2.0)], '#4a2a16'), ([(-6, -3), (6, -2.4), (6, -1.6), (-6, -2.2)], '#4a2a16')])
    with f.push(m.H): c = f.clay('#7c2f22', 200, .36); c.add(ball((0, 1.6, 3.4), (4.5, 5.0, 3.0)), 0); c.add(chain([(0, 5, 3.4, 2.0), (0, 9.4, 1.4, .8)]), 1.2); c.cut(box((0, 0, 0), (20, 20, 5.4), .1), .2)
    return f
def goblin_archer():
    f = foe('goblin_archer', 'goblin with a short bow', 1.12); base(f, 'foe', 20, top='earth', seed=42, stones=5, tufts=4); a = unit((-.86, -.48, .16)); S = V(0, -3.5, 22.5); m = goblin_body(f, cloth='#4f5a34', hip=(1, 2, 12.5), lean=(20, 4), twist=62, R=S - a * 3 + V(0, 0, 1), L=S + a * 17.5 + V(0, 0, 1.5), eR=(1, .4, .3), eL=(0, .2, -1), fR=(8, 5, 40), fL=(-6.5, -4, -50), look=(-58, -4, 0)); h = f.clay('#8c9c36', 240, .34); m.fist(h, 'R', (0, 0, 1), 1.05); m.fist(h, 'L', (0, 0, 1), 1.08); goblin_head(f, m, mouth='shut')
    with f.push(m.H): c = f.clay('#7a5a2c', 340, .36); c.add(ball((0, 1.2, 1.6), (5.4, 5.6, 5.4)), 0); c.add(chain([(0, 4.6, 4.4, 2.6), (0, 9.2, 5.4, .9)]), 1.6); c.cut(ball((0, -4.2, -.6), (4.6, 5.8, 5.2)), .4); c.cut(ball((0, .4, 0), (4.3, 4.6, 4.8)), .1); c.cut(box((0, 0, -4.6), (20, 20, 6), .1), .3)
    p = V(m.hand['L']); s = V(m.hand['R']); bow(f, frame(p, -a, (.0, .0, 1)), 15.5, 7, '#6a4426', pull=float((s - p) @ -a)); arrow(f, s + a * .5, p + a * 4 + V(0, 0, 1), fl='#d8d0b0', head=IRON); q = random.Random(4)
    with f.push(m.C @ T(1.5, 5.6, 7) @ R(10, 22, 0)): f.cyl(2.1, 10, 0, 0, 0, '#4a2c18', 10, r2=2.5, bevel=.3); [(f.rod((x, y, 3), (x * 1.3, y * 1.3, 8.6), .3, '#d8c7a0', 4), f.plate([(-.9, 6.4), (.9, 6.4), (.9, 9.2), (-.9, 9.2)], .3, '#d8d0b0', 0, T(x * 1.3, y * 1.3, 0) @ R(0, 0, q.uniform(0, 180)))) for x, y in ((-1, 0), (.9, .7), (.6, -1))]
    return f
def limb(c, *pts, k=.6, n=0): c.add(chain([V(p) for p in pts], n), k); return c
def wolf(name='wolf', use='wolf', k=1.08, top='earth', r=22, cols=('#7d7f86', '#3c3d44', '#c9c4b8'), eye='g#ffc23c', budget=3800, **o):      # low head, high shoulders, every hair up
    f = foe(name, use, k, budget, **o); base(f, 'foe', r, top=top, seed=43, stones=3, tufts=6 if top != 'snow' else 0); fur, dark, pale = cols
    c = f.clay(fur, 2300, .45, 1, 1.35); c.add(chain([(0, 13, 18.5, 4.6), (0, 6, 19.2, 4.6), (0, -3, 19.5, 6.2), (0, -9, 20.5, 5.6), (0, -14, 21.5, 4.2)], 3), 1.5); c.add(ball((0, 11, 17.5), (4.9, 5.4, 5.6)), 1.5); c.add(ball((0, -5, 17.5), (5.8, 6.4, 6.6)), 1.5)
    limb(c, (3.4, 12, 16, 4.4), (4.8, 8.6, 10, 2.7), (4.8, 14.6, 6.6, 1.55), (4.8, 13.4, 1.6, 1.5), (4.8, 11.2, 1.1, 1.6)); limb(c, (-3.4, 13, 16, 4.4), (-4.8, 11.6, 10, 2.7), (-4.8, 18.8, 7.6, 1.55), (-4.8, 18.4, 1.6, 1.5), (-4.8, 16.2, 1.1, 1.6)); limb(c, (4.2, -6, 16.5, 3.9), (5.4, -4.4, 9.6, 2.5), (5.2, -7.6, 4.8, 1.6), (5.2, -8.2, 1.5, 1.6), (5.2, -10.2, 1.1, 1.65)); limb(c, (-4.2, -8, 16.5, 3.9), (-5.2, -11, 9.8, 2.4), (-5.0, -15.6, 5.8, 1.6), (-5.0, -17.4, 1.6, 1.6), (-5.0, -19.4, 1.1, 1.65))
    c.add(chain([(0, 15.5, 20, 2.4), (.6, 20, 21.5, 2.7), (1.6, 24.5, 20, 2.5), (2.4, 28.5, 16.5, .5)], 3), 1.0); q = random.Random(1)
    tufts(c, [((x, -13 + 3.0 * i, 24.6 - .25 * i), (x * 1.8 + q.uniform(-.6, .6), -8.6 + 3.0 * i, 29.4 - .7 * i), 1.7) for i in range(8) for x in ((-1.6, 1.5) if i < 4 else (0,))]); tufts(c, [((s * 4.8, -12, 19 - 3 * i), (s * 7.0, -8.2, 16.4 - 3 * i), 1.7) for s in (-1, 1) for i in range(3)]); tufts(c, [((x, -11.5, 14.5), (x * 1.4, -9.5, 9.4), 1.8) for x in (-2, 0, 2)]); tufts(c, [((s * 4.6, 11 + i, 9 + 2 * i), (s * 5.0, 15.6 + i, 7.4 + 2 * i), 1.3) for s in (-1, 1) for i in (0, 2)])
    H = T(0, -18.5, 21.0) @ rot(6, 0, -16)
    with f.push(H):
        c.add(ball((0, 0, 0), (4.2, 4.4, 3.8)), 1.2); c.add(chain([(0, -2.4, .4, 2.7), (0, -8.4, -.2, 1.7), (0, -9.6, 0, 1.45)]), .8); c.add(chain([(0, -1.8, -3.0, 2.0), (0, -7.0, -4.6, 1.15)]), .5); c.add(ball((3.4, .6, -1.4), (2.0, 2.4, 2.8)), .8, mir=True); c.add(cap((.8, -3.6, 2.0), (3.0, -2.8, 2.6), .8, .6), .4, mir=True); f.ball(1.15, 0, -10.9, .5, '#17151a', 8, 6, (1.1, .8, .85)); f.ball(1.1, 0, -6.2, -2.9, '#b0384a', 8, 5, (1.0, 2.2, .5))
        for s in (-1, 1): f.ball(.62, s * 1.95, -3.5, 1.1, eye, 6, 4, (1, .6, .7)); f.plate([(-1.5, 0), (1.7, 0), (.5, 5.4)], 1.0, dark, .25, T(s * 2.7, 1.2, 2.4) @ R(24, s * 16, s * 20)); [f.spike((s * (1.25 - .02 * k), -9.2 + 1.9 * k, -.9), (s * 1.3, -9.4 + 1.9 * k, -2.9 + .5 * k), .42, '#f6efd8', 4) for k in range(3)]; [f.spike((s * .85, -7.0 + 1.6 * k, -3.6), (s * .9, -7.2 + 1.6 * k, -2.2), .36, '#f6efd8', 4) for k in range(2)]
    c.tint(dark, lambda x, y, z: smooth(21, 25, z - .12 * y * (y > 0)) * .85); c.tint(pale, lambda x, y, z: smooth(15.5, 11.5, z) * (np.abs(x) < 4.4) * .8 + smooth(6, 3, z) * .55 + .7 * (y < -24) * (z < 21.5)); [claws(f, p, (0, -1, -.35), (1, 0, 0), 3, 1.5, .4, '#1c1a1c', .95) for p in ((4.8, 9.9, 1.2), (-4.8, 14.9, 1.2), (5.2, -11.5, 1.2), (-5.0, -20.7, 1.2))]; return f
def skeleton():                                                     # you can see the table through it
    f = foe('skeleton', 'skeleton with sword and shield'); base(f, 'foe', 21, top='cave', seed=44, stones=3, tufts=0); m = Man(f, hip=(0, 1.5, 26.5), lean=(12, -5), twist=20, R=(-17, 5, 47), L=(11, -12, 34), eR=(-1, .8, -.3), eL=(1, .4, -.8), fR=(-7, 8, 35), fL=(6, -8, -8), look=(-16, -6, -10), sw=7.6, hw=3.4)
    c = f.clay(BONE, 2300, .36, 1, 1.3); C = m.C; sp = [C @ Vector(p) for p in ((0, 1.6, 0), (0, 1.0, 4), (0, 1.4, 8), (0, 2.0, 12), (0, 1.4, 16), (0, .6, 19.5))]; [c.add(ball(p, 1.35), .5) for p in curve([tuple(p) for p in sp], 2)]; c.add(chain([(*p, .85) for p in sp]), .4)
    with f.push(C):
        for i, (z, r, d) in enumerate(((6.4, 4.7, 3.4), (8.7, 5.6, 4.0), (11.0, 5.9, 4.2), (13.3, 5.3, 3.8))): c.add(((lambda x, y, zz, r=r, d=d: SQ_((SQ_((x / r) ** 2 + (y / d) ** 2) - 1) ** 2 * (r * d) + (zz - .28 * y) ** 2) - .62), V(-r - 1, -d - 1, -2.4), V(r + 1, d + 1, 2.4)), .15, T(0, .2, z)); c.cut(box((0, -4.8, z - 1), (1.6 if i > 1 else 3.6, 4, 3.4), .2), .2) if i < 2 else None
        c.add(box((0, -3.9, 11.6), (1.7, 1.0, 5.4), .4), .3); [c.add(cap((s * .8, -3.0, 15.4), (s * m.sw, 0, m.th), .75, .85), .3) for s in (-1, 1)]; [c.add(slab([(0, 0), (3.4, .4), (1.4, -5.2)] if s > 0 else [(0, 0), (-3.4, .4), (-1.4, -5.2)], .9, .3), .2, T(s * 2.6, 3.6, 14.6)) for s in (-1, 1)]
    c.add(ball((0, .4, .6), (4.8, 2.7, 2.6)), .4, m.P); c.cut(ball((0, -2.4, 1.6), (2.0, 2.4, 1.5)), .4, m.P)
    for q in 'RL':
        for a, b, r in ((m.sh[q], m.el[q], .95), (m.hj[q], m.kn[q], 1.15)): c.add(cap(a, b, r), .3); c.add(ball(a, r * 1.65), .4); c.add(ball(b, r * 1.55), .4)
        for a, b, r in ((m.el[q], m.wr[q], .62), (m.kn[q], m.ank[q], .8)): u = unit(b - a); s = unit(np.cross(u, V(.3, 1, .1))) * r * 1.05; c.add(cap(a + s, b + s * .7, r), .1); c.add(cap(a - s, b - s * .7, r * .85), .1); c.add(ball(b, r * 1.7), .4)
        g = T(m.ank[q][0], m.ank[q][1], m.fz[q]) @ rot(0, 0, m.foot[q][2]); [c.add(chain([(0, .6, 1.9, .9), (s * .9, -3.2, 1.6, .65), (s * 1.6, -6.2, .8, .6)]), .3, g) for s in (-1, 0, 1)]; c.add(cap((0, 0, 1.6), (0, 1.9, 1.0), 1.1, .9), .4, g)
    m.fist(c, 'R', (.3, .1, 1), .86); m.fist(c, 'L', (1, 0, .1), .86); m.H = m.H @ Matrix.Scale(1.12, 4); skull(f, m.H); 
    with f.push(m.H): [f.ball(.5, s * 1.65, -2.9, .5, 'g#7dff9a', 5, 4) for s in (-1, 1)]; h = f.clay('m#6b5a3c', 340, .36); h.add(spin([(0, 1.6), (4.9, 1.6), (5.0, 2.8), (3.6, 5.6), (0, 6.6)]), 0, T(0, .8, 0) @ Matrix.Diagonal((1, 1.1, 1, 1))); h.cut(ball((0, .8, 1), (4.3, 5.0, 4.8)), 0); h.cut(ball((4.4, 1.5, 3.8), 1.9), .2); f.spike((0, .8, 6.4), (0, .8, 10.4), .9, 'm#6b5a3c', 6)
    def rag(u, v): a = (u - .5) * 2.1; p = m.P @ Vector((4.9 * math.sin(a), -.2 - 3.3 * math.cos(a), 1.2)); return V(p) + V(1.4 * v * math.sin(u * 17), -1.2 * v, -v * (8.5 + 3.5 * math.sin(u * 23)))
    f.sheet(rag, 11, 5, .6, '#6b2430', '#3c161d'); belt(m, f.clay('#33210f', 160, .38), 1.0, (4.8, 3.1), .8)
    sword(f, frame(m.hand['R'], (0, 1, 0), (.42, .38, .82)), 26, 3.8, 1.2, 'm#8d8a80', 'm#7a6238', taper=.85, tip=.12); round_shield(f, T(*(m.hand['L'] + V(0, -2.2, 0))) @ R(-4, 0, 16), 9.4, '#54606a', 'm#6b5a3c', 'm#6b5a3c', n=20, art=[([(-6.5, 2.2), (6.5, 4.6), (6.7, 5.6), (-6.7, 3.2)], '#2a2f36')]); return f
SQ_ = np.sqrt
def inset(P, d): from dice import shrink; return [tuple(p) for p in shrink([V(p) for p in P], d)]
def friend():                                                       # cut from ship's plate with a torch, enamelled on both sides
    f = Fig('friend', 'any friend without a miniature of their own', budget=None, wash=.8); base(f, 'folk', 20, top='wood', stones=0, tufts=0); f.cyl(17.6, .8, 0, 0, .2, '#8c6638', 36);
    P = [(-11, 1.5), (11, 1.5), (12.4, 14), (10.4, 24), (7.2, 30.5), (3.9, 33.4)] + [(7.4 * math.cos(math.radians(a)), 41 + 7.6 * math.sin(math.radians(a))) for a in range(-40, 221, 26)] + [(-3.9, 33.4), (-7.2, 30.5), (-10.4, 24), (-12.4, 14)]; tok(f, P, 'm#d9a552', '#2f6fb2'); f.plate([(3.0 * math.cos(2 * math.pi * i / 16), 3.0 * math.sin(2 * math.pi * i / 16)) for i in range(16)], 5.6, 'm#d9a552', .4, T(0, 0, 19)); f.box(9, 6.4, 4.4, 0, 0, 1.6, 'm#7d838a', .9, 2); return f
def tok(f, P, rim, col):
    f.plate(P, 3.6, rim, .6); [f.plate(inset(P, 1.5), 1.0, col, .3, T(0, y, 0)) for y in (-1.75, 1.75)]
def foe_token():
    f = Fig('foe', 'any foe without a miniature of its own', wash=.8); base(f, 'foe', 20, top='cave', stones=0, tufts=0); H = [(9.5, 1.5), (10.6, 11), (16, 16.5), (12.4, 19.6), (15.4, 27), (10, 32.6), (5.4, 34.4), (7.8, 38.4), (7.4, 43), (10.6, 46.2), (12.6, 53.6), (6.6, 49), (2.6, 50)]; P = H + [(-x, z) for x, z in H[::-1]]; tok(f, P, 'm#5a5d62', '#b0291f')
    for y, s in ((-2.5, 1), (2.5, -1)): [f.plate([(1.2, 40.2), (5.4, 43.2), (4.8, 39.6)] if k > 0 else [(-1.2, 40.2), (-4.8, 39.6), (-5.4, 43.2)], .5, 'g#ffd23c', .0, T(0, y, 0)) for k in (-1, 1)]
    f.box(9, 6.4, 4.4, 0, 0, 1.6, 'm#7d838a', .9, 2); return f
def winter_wolf(): return wolf('winter_wolf', 'winter wolf, two squares wide', 1.66, 'snow', 31, ('#c9d3dc', '#8fa3b5', '#f7fafc'), 'g#7fe3ff', 3000, size=2)
MAKE = dict(winter_wolf=winter_wolf, goblin=goblin, goblin_archer=goblin_archer, wolf=wolf, skeleton=skeleton, friend=friend, foe=foe_token)

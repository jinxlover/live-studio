"""Seven dice cast by people who take ships apart: brass edges, a pane of dark enamel in every face, numbers cut through it and filled with pale paint.
Every kind has a colour of its own, so that somebody new can be told 'the green one'."""
import bpy, bmesh, math, itertools
import numpy as np
from mathutils import Vector, Matrix
from mathutils.geometry import delaunay_2d_cdt
from sculpt import Fig, V, unit
G = (1 + 5 ** .5) / 2; BRASS, PAINT = 'm#d9a552', '#f6ead0'
COLOURS = dict(d4=('m#8e2f1c', 'red'), d6=('m#1d4a86', 'blue'), d8=('m#1f6b3c', 'green'), d10=('m#6d3489', 'purple'), d100=('m#1b6f78', 'teal'), d12=('m#a8590f', 'orange'), d20=('m#1b1a22', 'black'))
def planes(kind):
    if kind == 'd4': n = [(1, 1, 1), (1, -1, -1), (-1, 1, -1), (-1, -1, 1)]; d = 24 / (2 * 6 ** .5)
    elif kind == 'd6': n = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]; d = 8.8
    elif kind == 'd8': n = list(itertools.product((1, -1), repeat=3)); d = 8.6
    elif kind == 'd12': n = [v for a in (1, -1) for b in (1, -1) for v in ((0, a, b * G), (a, b * G, 0), (b * G, 0, a))]; d = 10.2
    elif kind == 'd20': n = list(itertools.product((1, -1), repeat=3)) + [v for a in (1, -1) for b in (1, -1) for v in ((0, a / G, b * G), (a / G, b * G, 0), (b * G, 0, a / G))]; d = 10.8
    else: t = math.radians(47); n = [(math.cos(a) * math.cos(t) * s, math.sin(a) * math.cos(t) * s, math.sin(t) * s) for s in (1, -1) for a in (2 * math.pi * i / 5 for i in range(5))]; d = 8.9
    return [unit(v) for v in n], d
def corners(N, d):
    P = []
    for a, b, c in itertools.combinations(range(len(N)), 3):
        m = np.array([N[a], N[b], N[c]])
        if abs(np.linalg.det(m)) < 1e-6: continue
        p = np.linalg.solve(m, V(d, d, d))
        if all(n @ p < d + 1e-6 for n in N) and not any(np.linalg.norm(p - q) < 1e-5 for q in P): P.append(p)
    return P
def outline(text, size, fat):
    """The closed lines around the figures of a number, middle at 0."""
    cu = bpy.data.curves.new('t', 'FONT'); cu.body = text; cu.size = size; cu.offset = fat; cu.resolution_u = 3; cu.fill_mode = 'BOTH'; cu.space_character = 1.04; ob = bpy.data.objects.new('t', cu); bpy.context.scene.collection.objects.link(ob); me = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=size * .004); nx, loops = {}, []
    for e in bm.edges:
        if e.is_boundary: l = e.link_loops[0]; nx[l.vert.index] = l.link_loop_next.vert.index
    co = {v.index: (v.co.x, v.co.y) for v in bm.verts}; bm.free(); bpy.data.objects.remove(ob); bpy.data.curves.remove(cu)
    while nx:
        a = next(iter(nx)); L = []
        while a in nx: L.append(co[a]); a = nx.pop(a)
        loops.append(L)
    if text in ('6', '9'): w = size * .30; loops.append([(co_ + x, y) for co_, x, y in ((size * .29, -w * .72, -size * .16), (size * .29, w * .72, -size * .16), (size * .29, w * .72, -size * .07), (size * .29, -w * .72, -size * .07))])
    A = np.array([p for l in loops for p in l]); c = (A.min(0) + A.max(0)) / 2; return [[(x - c[0], y - c[1]) for x, y in l] for l in loops]
def inring(p, L):
    r = False
    for (x0, y0), (x1, y1) in zip(L, L[1:] + L[:1]):
        if (y0 > p[1]) != (y1 > p[1]) and p[0] < (x1 - x0) * (p[1] - y0) / (y1 - y0) + x0: r = not r
    return r
def shrink(P, d):
    """An outline (going round to the left) moved inwards."""
    n = len(P); L = []
    for i in range(n): a, b = V(P[i]), V(P[(i + 1) % n]); u = unit(b - a); m = V(-u[1], u[0]); L.append((m, m @ a + d))
    return [np.linalg.solve(np.array([L[i - 1][0], L[i][0]]), V(L[i - 1][1], L[i][1])) for i in range(n)]
def widest(P):
    """The middle of the largest circle that fits, a little flatter than a circle because numbers are wide."""
    A = np.array(P); best = None
    for x in np.linspace(A[:, 0].min(), A[:, 0].max(), 25):
        for y in np.linspace(A[:, 1].min(), A[:, 1].max(), 25):
            r = min(unit((-(q - p)[1], (q - p)[0])) @ (V(x, y) - p) for p, q in zip(A, np.roll(A, -1, 0)))
            if best is None or r > best[0] + 1e-6: best = (r, V(x, y))
    return best[1]
def number(kind, N, d, C):
    """Which number each face carries. Opposite faces: 21 on a d20, 13 on a d12, 9 on d8 and d10, 7 on a d6."""
    n = len(N); opp = [min(range(n), key=lambda j: N[i] @ N[j]) for i in range(n)]
    if kind == 'd20':
        nb = {20: (2, 8, 14), 1: (7, 13, 19), 2: (12, 18, 20), 3: (16, 17, 19), 4: (11, 14, 18), 5: (13, 15, 18), 6: (9, 14, 16), 7: (1, 15, 17), 8: (10, 16, 20), 9: (6, 11, 19), 10: (8, 12, 17), 11: (4, 9, 13), 12: (2, 10, 15), 13: (1, 5, 11), 14: (4, 6, 20), 15: (5, 7, 12), 16: (3, 6, 8), 17: (3, 7, 10), 18: (2, 4, 5), 19: (1, 3, 9)}
        adj = [sorted(range(n), key=lambda j: -(N[i] @ N[j]))[1:4] for i in range(n)]
        def go(at):
            if len(at) == n: return at if all(at[opp[i]] == 21 - at[i] for i in at) else None
            i, j = next((i, j) for i in at for j in adj[i] if j not in at)
            for k in nb[at[i]]:
                if k not in at.values() and all(at[m] in nb[k] for m in adj[j] if m in at):
                    r = go({**at, j: k})
                    if r: return r
        at = go({0: 20}); return [at[i] for i in range(n)]
    out = {}; order = sorted(range(n), key=lambda i: (-round(N[i][2], 3), round(math.atan2(N[i][1], N[i][0]), 3)))
    if kind in ('d10', 'd100'):
        top = [i for i in order if N[i][2] > 0]
        for i, k in zip(top, (0, 6, 2, 8, 4)): out[i] = k; out[opp[i]] = 9 - k
        return [out[i] for i in range(n)]
    hi = iter(dict(d6=(6, 5, 4), d8=(8, 2, 6, 4), d12=(12, 2, 9, 5, 10, 6), d4=(1, 2, 3, 4))[kind])
    for i in order:
        if i not in out: k = next(hi); out[i] = k; out[opp[i]] = n + 1 - k if kind != 'd4' else out.get(opp[i], 0)
    return [out[i] for i in range(n)]
def die(kind):
    f = Fig(kind, 'die', wash=.55, light=1.1, reach=1.6, ground=False); N, d = planes(kind); C = corners(N, d); nums = number(kind, N, d, C) if kind != 'd4' else [1, 2, 3, 4]; bev, rim, deep, cut = .95, (.75 if kind != 'd20' else .6), .22, .38; col = COLOURS[kind][0]
    bm = bmesh.new(); bmesh.ops.convex_hull(bm, input=[bm.verts.new(c) for c in C]); bmesh.ops.dissolve_limit(bm, angle_limit=.02, verts=bm.verts, edges=bm.edges); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bmesh.ops.bevel(bm, geom=bm.edges[:], offset=bev, segments=2, profile=.5, affect='EDGES'); big = {}
    for fc in bm.faces:
        i = max(range(len(N)), key=lambda i: N[i] @ np.array(fc.normal))
        if N[i] @ np.array(fc.normal) > .99999: big[i] = fc if i not in big or fc.calc_area() > big[i].calc_area() else big[i]
    loops = {i: [np.array(v.co) for v in fc.verts] for i, fc in big.items()}; bmesh.ops.delete(bm, geom=list(big.values()), context='FACES_ONLY'); f.add(bm, BRASS); up, read = {}, {}
    for i, n in enumerate(N):
        P = loops[i]; mid = n * d
        if kind == 'd4': y = unit(next(c for c in C if abs(c @ n - d) < 1e-4) - mid)
        elif kind in ('d10', 'd100'): pole = V(0, 0, 1 if n[2] > 0 else -1) * max(abs(c[2]) for c in C); y = pole - mid; y = unit(y - n * (y @ n))
        elif kind == 'd6': y = V(*((0, 0, 1) if abs(n[2]) < .5 else (0, 1, 0)))
        else: near = [c for c in C if abs(c @ n - d) < 1e-4]; y = near[0] - mid; y = unit(y - n * (y @ n))
        x = np.cross(y, n); A = [((p - mid) @ x, (p - mid) @ y) for p in P]
        if sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(A, A[1:] + A[:1])) < 0: A = A[::-1]
        A = [a for a, p, q in zip(A, A[-1:] + A[:-1], A[1:] + A[:1]) if abs((a[0] - p[0]) * (q[1] - a[1]) - (a[1] - p[1]) * (q[0] - a[0])) > 1e-3]
        B = shrink(A, rim); W = lambda q, h=0: Vector(mid + x * q[0] + y * q[1] + n * h); m = len(A)
        b2 = bmesh.new(); va, vb, vc = [b2.verts.new(W(a)) for a in A], [b2.verts.new(W(b)) for b in B], [b2.verts.new(W(b, -deep)) for b in B]
        for k in range(m): j = (k + 1) % m; b2.faces.new((va[k], va[j], vb[j], vb[k])); b2.faces.new((vb[k], vb[j], vc[j], vc[k]))
        f.add(b2, BRASS); E = [tuple(b) for b in B]; marks = []
        if kind == 'd4':
            for v in sorted((c for c in C if abs(c @ n - d) < 1e-4), key=lambda c: c[0]):
                k = 1 + next(j for j, c in enumerate(C) if c is v); t = V((v - mid) @ x, (v - mid) @ y); r = np.linalg.norm(t); t = t / r; marks += [[(t[0] * r * .47 + px * t[1] + py * t[0], t[1] * r * .47 - px * t[0] + py * t[1]) for px, py in l] for l in outline(str(k), 6.6, .14)]
        else:
            k = nums[i]; text = str(k) if kind != 'd100' else f'{k}0'; size = dict(d6=13.5, d8=9.6, d10=8.4, d100=7.4, d12=9.0, d20=6.6)[kind] * (.84 if len(text) > 1 and kind != 'd100' else 1); c = np.mean(B, 0) if kind not in ('d10', 'd100') else widest(B); marks = [[(p + c[0], q + c[1]) for p, q in l] for l in outline(text, size, .02 * size)]
            up[(k or 10) if kind == 'd10' else k * 10 if kind == 'd100' else k] = n; read[(k or 10) if kind == 'd10' else k * 10 if kind == 'd100' else k] = y
        pts, ed = [Vector(p) for p in E], [(j, (j + 1) % len(E)) for j in range(len(E))]
        for l in marks: s = len(pts); pts += [Vector(p) for p in l]; ed += [(s + j, s + (j + 1) % len(l)) for j in range(len(l))]
        vo, _, fo, *_ = delaunay_2d_cdt(pts, ed, [], 1, 1e-5); pane, ink = bmesh.new(), bmesh.new(); vp, vi = [pane.verts.new(W(v, -deep)) for v in vo], [ink.verts.new(W(v, -deep - cut)) for v in vo]
        for t in fo:
            c = sum((vo[j] for j in t), Vector((0, 0))) / 3; on = sum(inring(c, l) for l in marks) % 2 == 1; a = vo[t[0]], vo[t[1]], vo[t[2]]; t = t if (a[1] - a[0]).cross(a[2] - a[0]) > 0 else t[::-1]
            if on: ink.faces.new([vi[j] for j in t])
            elif inring(c, E): pane.faces.new([vp[j] for j in t])
        [bmesh.ops.delete(b, geom=[v for v in b.verts if not v.link_faces], context='VERTS') for b in (pane, ink)]; f.add(pane, col, smooth=False); f.add(ink, PAINT, smooth=False); wall = bmesh.new()
        for l in marks:
            top, low = [wall.verts.new(W(p, -deep)) for p in l], [wall.verts.new(W(p, -deep - cut)) for p in l]
            for j in range(len(l)): q = (j + 1) % len(l); wall.faces.new((top[j], top[q], low[q], low[j]))
        f.add(wall, PAINT, smooth=False)
    if kind == 'd4':
        for j, c in enumerate(C): n = unit(c); up[j + 1] = n; q = next(i for i in range(4) if abs(N[i] @ c - d) < 1e-4); y = n - N[q] * (n @ N[q]); read[j + 1] = -unit(N[q] - n * (N[q] @ n))
    full = dict(d4=range(1, 5), d6=range(1, 7), d8=range(1, 9), d10=range(1, 11), d100=range(0, 100, 10), d12=range(1, 13), d20=range(1, 21))[kind]; assert sorted(up) == sorted(read) == list(full), f'{kind}: every number once, but got {sorted(nums)}'
    pair = dict(d6=7, d8=9, d12=13, d20=21); assert kind not in pair or all(up[k] @ up[pair[kind] - k] < -.9999 for k in up), f'{kind}: opposite faces do not add up'
    turn = lambda v: [round(float(a), 5) + 0. for a in (v[0], v[2], -v[1])]
    def quat(u, t):      # brings the number up, its top away from somebody who sits at +z
        u, t = Vector(turn(u)), Vector(turn(t)); m = Matrix((u.cross(-t), u, -t)); q = m.to_quaternion(); return [round(a, 5) for a in (q.x, q.y, q.z, q.w)]
    f.more.update(die=int(kind[1:]), colour=COLOURS[kind][1], sharp=24, up={str(k): turn(v) for k, v in sorted(up.items())}, top={str(k): turn(read[k]) for k in sorted(read)}, q={str(k): quat(up[k], read[k]) for k in sorted(up)}, rest=round((d if kind != 'd4' else d) / 1000, 5)); return f
MAKE = {k: (lambda k=k: die(k)) for k in COLOURS}

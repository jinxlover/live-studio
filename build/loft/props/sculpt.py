"""Sculpting kit for the things on the game table. A figure is made in millimetres: soft forms are distance fields melted together and cut down to a few
thousand triangles, hard forms (blades, shields, planks) are the studio's own kit. Then everything is painted like a miniature: base coat, dark wash in the
creases, light on the edges and from above. A colour is '#rrggbb', with m in front for metal and g for something that glows."""
import bpy, bmesh, math, os, sys, json, struct
import numpy as np, openvdb
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, os.path.join(HERE, '..', '..'))
from kit import Mod, T, R
F = np.float32; SQ = np.sqrt
def V(*a): return np.array(a[0] if len(a) == 1 else a, float)
def unit(v): v = V(v); return v / max(1e-9, math.sqrt(v @ v))
def lin(h): c = [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]; return np.array([x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c])
def smooth(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def frame(o, y=(0, 1, 0), z=(0, 0, 1)):
    """A place with its z along z and its y as near to y as it can be."""
    z = Vector(z).normalized(); y = Vector(y); y = y - z * y.dot(z); y = (y if y.length > 1e-4 else z.orthogonal()).normalized(); x = y.cross(z); return Matrix(((x.x, y.x, z.x, o[0]), (x.y, y.y, z.y, o[1]), (x.z, y.z, z.z, o[2]), (0, 0, 0, 1)))
def aim(a, b, y=(0, -1, 0)): return frame(a, y, V(b) - V(a))
def curve(pts, n=6):
    """Catmull-Rom through points of any width (places, or places with a radius)."""
    P = [V(p) for p in pts]; out = []
    for i in range(len(P) - 1):
        a, b, c, d = P[max(i - 1, 0)], P[i], P[i + 1], P[min(i + 2, len(P) - 1)]
        for k in range(n): t = k / n; out.append(.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t ** 3))
    return out + [P[-1]]

# ------------------------------------------------------------------ forms: (distance function, low corner, high corner)
def cap(a, b, ra, rb=None):
    a, b = V(a), V(b); rb = ra if rb is None else rb; u = b - a; L = max(1e-9, u @ u)
    def f(x, y, z):
        px, py, pz = x - a[0], y - a[1], z - a[2]; t = np.clip((px * u[0] + py * u[1] + pz * u[2]) / L, 0, 1); return SQ((px - t * u[0]) ** 2 + (py - t * u[1]) ** 2 + (pz - t * u[2]) ** 2) - (ra + (rb - ra) * t)
    return f, np.minimum(a - ra, b - rb), np.maximum(a + ra, b + rb)
def chain(pts, n=0):
    """A rope of round cones through (x, y, z, radius)."""
    P = curve(pts, n) if n else [V(p) for p in pts]; cs = [cap(p[:3], q[:3], p[3], q[3]) for p, q in zip(P, P[1:])]
    def f(x, y, z):
        d = cs[0][0](x, y, z)
        for c in cs[1:]: d = np.minimum(d, c[0](x, y, z))
        return d
    return f, np.min([c[1] for c in cs], 0), np.max([c[2] for c in cs], 0)
def ball(c, r, rot=None):
    c = V(c); r = V(r, r, r) if np.isscalar(r) else V(r); m = np.array(rot.to_3x3()) if rot else np.eye(3); e = SQ((m ** 2) @ (r ** 2))
    def f(x, y, z):
        x, y, z = x - c[0], y - c[1], z - c[2]; X, Y, Z = (m[0, i] * x + m[1, i] * y + m[2, i] * z for i in range(3))
        a = SQ((X / r[0]) ** 2 + (Y / r[1]) ** 2 + (Z / r[2]) ** 2); b = SQ((X / r[0] ** 2) ** 2 + (Y / r[1] ** 2) ** 2 + (Z / r[2] ** 2) ** 2); return a * (a - 1) / np.maximum(b, 1e-6)
    return f, c - e, c + e
def box(c, s, r=.5, rot=None):
    c, h = V(c), V(s) / 2; m = np.array(rot.to_3x3()) if rot else np.eye(3); e = np.abs(m) @ h
    def f(x, y, z):
        x, y, z = x - c[0], y - c[1], z - c[2]; q = [np.abs(m[0, i] * x + m[1, i] * y + m[2, i] * z) - h[i] + r for i in range(3)]
        return SQ(np.maximum(q[0], 0) ** 2 + np.maximum(q[1], 0) ** 2 + np.maximum(q[2], 0) ** 2) + np.minimum(np.maximum(np.maximum(q[0], q[1]), q[2]), 0) - r
    return f, c - e, c + e
def flat(P, x, y):
    """Distance to a closed outline in the plane."""
    P = [V(p) for p in P]; d = np.full(np.broadcast(x, y).shape, 1e9, F); s = np.ones(d.shape, F)
    for a, b in zip(P, P[-1:] + P[:-1]):
        ex, ey = b - a; wx, wy = x - a[0], y - a[1]; t = np.clip((wx * ex + wy * ey) / max(ex * ex + ey * ey, 1e-9), 0, 1); d = np.minimum(d, (wx - ex * t) ** 2 + (wy - ey * t) ** 2)
        c = np.stack([y >= a[1], y < b[1], ex * wy > ey * wx]); s = np.where(c.all(0) | (~c).all(0), -s, s)
    return s * SQ(d)
def spin(prof, r=.3):
    """A turned form around z from an outline of (radius, height)."""
    q = [(max(0, a), b) for a, b in prof]; full = q + [(-a, b) for a, b in q[::-1]]; m = max(a for a, _ in q); lo, hi = min(b for _, b in q), max(b for _, b in q)
    return (lambda x, y, z: flat(full, SQ(x * x + y * y), z) - r), V(-m - r, -m - r, lo - r), V(m + r, m + r, hi + r)
def slab(P, t, r=.3, edge=0):
    """An outline in x and z, t thick along y. edge > 0 thins it towards its rim like a leaf or a blade."""
    A = np.array(P, float)
    def f(x, y, z):
        d = flat(P, x, z); h = np.minimum(t / 2, np.maximum(-d, 0) * edge + r) if edge else t / 2; q = np.abs(y) - h + r; return np.minimum(np.maximum(d + r, q), 0) + SQ(np.maximum(d + r, 0) ** 2 + np.maximum(q, 0) ** 2) - r
    return f, V(A[:, 0].min(), -t / 2, A[:, 1].min()), V(A[:, 0].max(), t / 2, A[:, 1].max())
def ring(R0, r, sq=1):
    return (lambda x, y, z: SQ((SQ(x * x + y * y) - R0) ** 2 + (z / sq) ** 2) - r), V(-R0 - r, -R0 - r, -r * sq), V(R0 + r, R0 + r, r * sq)
def noise(x, y, z, s=1.0):
    x, y, z = x / s, y / s, z / s; return (np.sin(x * 1.7 + np.sin(y * 1.3 + 1.1)) + np.sin(y * 1.9 + np.sin(z * 1.5 + 2.3)) + np.sin(z * 1.6 + np.sin(x * 1.4 + .7))) / 3

class Clay:
    """One lump of one colour: forms go in one after the other."""
    def __init__(self, fig, col, tris, vox, soft, hi): self.fig, self.col, self.tris, self.vox, self.soft, self.hi, self.ops, self.dis, self.tints, self.box = fig, col, tris, vox, soft, hi, [], [], [], None
    def add(self, form, k=1.0, m=None, mir=False, op='+'): M = self.fig.M @ m if m else self.fig.M; self.ops.append((op, form, k, M.copy(), mir)); return self
    def cut(self, form, k=.4, m=None, mir=False): return self.add(form, k, m, mir, '-')
    def keep(self, form, k=.4, m=None): return self.add(form, k, m, False, '&')
    def local(self, fn, scaled=False):
        M = self.fig.M; I = np.array(M.inverted(), F); k = M.to_scale()[0] if scaled else 1; return lambda x, y, z: fn(*(I[i, 0] * x + I[i, 1] * y + I[i, 2] * z + I[i, 3] for i in range(3))) * k
    def push(self, fn): self.dis.append(self.local(fn, True)); return self
    def folds(self, c, n, amp, z0, z1, ph=0, sharp=1.0):
        """Cloth that hangs: waves around the point c that grow from z0 down to z1."""
        def fn(x, y, z):
            a = np.arctan2(y - c[1], x - c[0]); b = a + .10 * np.sin(z * .22 + a * 3); w = 1 - 2 * np.abs(np.sin(b * n / 2 + ph + .35 * np.sin(a * 2 + ph))) ** (.75 * sharp); w2 = np.sin(b * n * 1.5 + ph * 2 + z * .12); return amp * (1.05 * w + .28 * w2) * np.clip((z0 - z) / (z0 - z1), 0, 1.15) ** .8
        return self.push(fn)
    def tint(self, col, where, on=1.0): self.tints.append((lin(col[-7:]), self.local(where), on)); return self
    def mesh(self):
        B = []
        for op, (f, lo, hi), k, M, mir in self.ops:
            C = [np.array(M @ Vector((s * (lo[0], hi[0])[i], (lo[1], hi[1])[j], (lo[2], hi[2])[l]))) for s in ((1, -1) if mir else (1,)) for i in (0, 1) for j in (0, 1) for l in (0, 1)]; B.append((np.min(C, 0), np.max(C, 0)))
        plus = [b for b, o in zip(B, self.ops) if o[0] == '+']; h = self.vox; pad = 5 * h + 1.0; lo = np.min([b[0] for b in plus], 0) - pad; hi = np.max([b[1] for b in plus], 0) + pad; n = np.ceil((hi - lo) / h).astype(int) + 1; g = np.full(n, 50, F); ax = [(lo[i] + h * np.arange(n[i])).astype(F) for i in range(3)]
        for (op, (f, _, _), k, M, mir), (a, b) in zip(self.ops, B):
            m = k + 4 * h; i0 = np.zeros(3, int) if op == '&' else np.clip(((a - m - lo) / h).astype(int), 0, n); i1 = n if op == '&' else np.clip(((b + m - lo) / h).astype(int) + 2, 0, n)
            if (i1 <= i0).any(): continue
            s = tuple(slice(p, q) for p, q in zip(i0, i1)); X, Y, Z = np.meshgrid(*[ax[i][s[i]] for i in range(3)], indexing='ij', sparse=True); I = np.array(M.inverted(), F); sc = M.to_scale()[0]
            x, y, z = (I[i, 0] * X + I[i, 1] * Y + I[i, 2] * Z + I[i, 3] for i in range(3)); d = f(np.abs(x) if mir else x, y, z).astype(F) * sc; o = g[s]
            if op == '+': q = np.clip(.5 + .5 * (o - d) / k, 0, 1) if k else (d < o); g[s] = o + (d - o) * q - (k * q * (1 - q) if k else 0)
            else: d = -d if op == '-' else d; q = np.clip(.5 - .5 * (o - d) / k, 0, 1) if k else (d > o); g[s] = o + (d - o) * q + (k * q * (1 - q) if k else 0)
        if self.dis:
            X, Y, Z = np.meshgrid(*ax, indexing='ij'); near = np.abs(g) < 4
            for fn in self.dis: g[near] += fn(X[near], Y[near], Z[near])
        for _ in range(round(self.soft)):
            for i in range(3): g = (np.roll(g, 1, i) + 2 * g + np.roll(g, -1, i)) / 4
        self.g, self.lo, self.n = g, lo, n; vg = openvdb.FloatGrid(50.0); vg.copyFromArray(np.clip(g, -50, 50)); P, Q = vg.convertToQuads(0.0); P = P * h + lo; Q = Q.astype(int)
        me = bpy.data.meshes.new('c'); me.from_pydata(P.tolist(), [], Q.tolist()); ob = bpy.data.objects.new('c', me); bpy.context.scene.collection.objects.link(ob); md = ob.modifiers.new('d', 'DECIMATE'); md.ratio = min(1, self.tris / (2 * len(Q))); md.use_collapse_triangulate = True
        e = ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh(); e.calc_loop_triangles(); P = np.empty(len(e.vertices) * 3); e.vertices.foreach_get('co', P); P = P.reshape(-1, 3); t = np.empty(len(e.loop_triangles) * 3, int); e.loop_triangles.foreach_get('vertices', t); t = t.reshape(-1, 3); bpy.data.objects.remove(ob); bpy.data.meshes.remove(me)
        G = np.stack(np.gradient(g, h), -1); L = (sum(np.roll(g, 1, i) + np.roll(g, -1, i) for i in range(3)) - 6 * g) / h / h
        for _ in range(2): d = self.at(g, P); N = self.at(G, P); P = P - N * (np.clip(d, -h, h) / np.maximum((N * N).sum(1), .2))[:, None]
        N = self.at(G, P); N /= np.maximum(np.linalg.norm(N, axis=1), 1e-6)[:, None]; fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]])
        if (fn * N[t].mean(1)).sum() < 0: t = t[:, ::-1]; fn = -fn
        area = np.linalg.norm(fn, axis=1); ok = area > 1e-5; t, fn = t[ok], fn[ok] / area[ok][:, None]; CN = N[t]; dot = (CN * fn[:, None]).sum(2); CN = np.where((dot < .35)[..., None], CN * .3 + fn[:, None], CN); CN /= np.linalg.norm(CN, axis=2)[..., None]
        w = np.clip(g, -3, 3); n = max(1, int((1.5 / h) ** 2 * 2 / 3 * 3 / 4 * 2))
        for _ in range(min(n, 24)):
            for i in range(3): w = (np.roll(w, 1, i) + 2 * w + np.roll(w, -1, i)) / 4
        return P, t, CN, np.stack([np.clip(self.at(L, P) * .5, -1, 1), np.clip(self.at(w, P) / .8, -1, 1)], 1)
    def at(self, g, P):
        q = np.clip((P - self.lo) / self.vox, 0, np.array(self.n) - 1.001); i = q.astype(int); f = q - i; out = 0
        for a in (0, 1):
            for b in (0, 1):
                for c in (0, 1): w = np.abs(1 - a - f[:, 0]) * np.abs(1 - b - f[:, 1]) * np.abs(1 - c - f[:, 2]); v = g[i[:, 0] + a, i[:, 1] + b, i[:, 2] + c]; out = out + (v * w if v.ndim == 1 else v * w[:, None])
        return out
    def inside(self, P): q = (P - self.lo) / self.vox; ok = ((q > 0) & (q < np.array(self.n) - 1.001)).all(1); d = np.full(len(P), 9.); d[ok] = self.at(self.g, P[ok]); return d

TRIM = dict(heroes5e=.92, foes=.78, foes2=.76, beasts=.78, creatures=.74, folk=.78, costumes=.84, scenery=.86, bits=.8)
class Fig(Mod):
    """One thing on the table. Hard forms through the kit's own calls (the colour is the material), soft ones through clay()."""
    def __init__(self, name, use='', size=None, scale=.001, wash=1.0, light=1.0, reach=9.0, ground=True, budget=None): super().__init__(name); self.use, self.size, self.scale, self.wash, self.light_, self.reach, self.ground, self.lumps, self.more, self.budget = name and use, size, scale, wash, light, reach, ground, [], {}, budget
    def clay(self, col, tris=600, vox=.45, soft=1, hi=1.0): c = Clay(self, col, tris, vox, soft, hi); self.lumps.append(c); return c
    def sheet(self, fn, nu, nv, th, col, inner=None, close=False):
        """Cloth: fn(u, v) for u, v in 0..1 gives its middle; it gets a thickness, an inner side and a rim."""
        P = np.array([[V(fn(i / (nu if close else nu - 1), j / (nv - 1))) for i in range(nu)] for j in range(nv)]); du = np.gradient(P, axis=1) if not close else np.roll(P, -1, 1) - np.roll(P, 1, 1); N = np.cross(du, np.gradient(P, axis=0)); N /= np.maximum(np.linalg.norm(N, axis=2), 1e-6)[..., None]
        for side, c in ((1, col), (-1, inner or col)):
            bm = bmesh.new(); vs = [[bm.verts.new(P[j, i] + N[j, i] * side * th / 2) for i in range(nu)] for j in range(nv)]
            for j in range(nv - 1):
                for i in range(nu if close else nu - 1): k = (i + 1) % nu; q = (vs[j][i], vs[j][k], vs[j + 1][k], vs[j + 1][i]); bm.faces.new(q if side > 0 else q[::-1])
            self.add(bm, c)
        rim = [(j, i) for i in range(nu) for j in (0,)] + [(j, nu - 1) for j in range(1, nv)] + [(nv - 1, i) for i in range(nu - 2, -1, -1)] + [(j, 0) for j in range(nv - 2, 0, -1)]; bm = bmesh.new(); A = [bm.verts.new(P[r] + N[r] * th / 2) for r in rim]; B = [bm.verts.new(P[r] - N[r] * th / 2) for r in rim]
        for i in range(len(rim)):
            j = (i + 1) % len(rim)
            if close and {rim[i][1], rim[j][1]} == {0, nu - 1}: continue
            bm.faces.new((A[j], A[i], B[i], B[j]))
        self.add(bm, col)
    def plate(self, P, t, col, bevel=.3, m=None, seg=1, dome=0):
        """A flat piece cut from an outline in x and z, t thick along y."""
        bm = bmesh.new(); f = bm.faces.new([bm.verts.new((x, -t / 2, z)) for x, z in P]); e = bmesh.ops.extrude_face_region(bm, geom=[f]); [setattr(v.co, 'y', t / 2) for v in e['geom'] if isinstance(v, bmesh.types.BMVert)]; bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
        if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.y - e.verts[1].co.y) < 1e-6], offset=bevel, segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        if dome:                                                     # a bent sheet needs points inside it to bend at
            w = max(abs(x) for x, _ in P)
            for k in (-.66, -.33, 0, .33, .66): bmesh.ops.bisect_plane(bm, geom=bm.verts[:] + bm.edges[:] + bm.faces[:], plane_co=(k * w, 0, 0), plane_no=(1, 0, 0), dist=1e-4)
        if dome: [setattr(v.co, 'y', v.co.y + dome * v.co.x ** 2) for v in bm.verts]
        bmesh.ops.triangulate(bm, faces=[f for f in bm.faces if len(f.verts) > 4], ngon_method='EAR_CLIP'); self.add(bm, col, m)
    def blade(self, L, w, t, col, tip=.25, m=None, taper=.75, curve_=0, n=4, belly=0):
        """Along z from 0 to L, w wide along x, with a ridge down the middle. curve_ bends it towards +x."""
        bm = bmesh.new(); rows = []
        for i in range(n + 1): s = i / n * (1 - tip); h = w / 2 * (1 + (taper - 1) * s + belly * math.sin(math.pi * s)); dx = curve_ * s * s; rows.append([bm.verts.new(p) for p in ((dx - h, 0, s * L), (dx, -t / 2, s * L), (dx + h, 0, s * L), (dx, t / 2, s * L))])
        top = bm.verts.new((curve_, 0, L)); [bm.faces.new((a[k], a[(k + 1) % 4], b[(k + 1) % 4], b[k])) for a, b in zip(rows, rows[1:]) for k in range(4)]; [bm.faces.new((rows[-1][k], rows[-1][(k + 1) % 4], top)) for k in range(4)]; bm.faces.new(rows[0][::-1]); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); self.add(bm, col, m, False)
    def hoop(self, r, h, t, x=0, y=0, z=0, col='#5a4326', n=20, rot=None, flare=0):
        """A band around something: closed all round, so that nobody sees into it."""
        k = min(t, h) * .28; self.lathe([(r, -h / 2), (r + t - k, -h / 2), (r + t, -h / 2 + k), (r + t + flare, h / 2 - k), (r + t - k + flare, h / 2), (r + flare, h / 2), (r, -h / 2)], x, y, z, col, n, rot)
    def spike(self, a, b, r, col, n=6, r2=0): L = (V(b) - V(a)); d = float(np.linalg.norm(L)); m = aim(a, b); self.cyl(r, d, 0, 0, d / 2, col, n, r2=r2) if False else self._at(m, lambda: self.cyl(r, d, 0, 0, d / 2, col, n, r2=max(r2, .02)))
    def _at(self, m, fn): self.push(m); fn(); self.stack.pop()
    def rod(self, a, b, r, col, n=8, r2=None, bevel=0): d = float(np.linalg.norm(V(b) - V(a))); self._at(aim(a, b), lambda: self.cyl(r, d, 0, 0, d / 2, col, n, r2=r2, bevel=bevel))

    # ---- to painted triangles
    def finish(self):
        out = []                                                     # corner places, normals, colour, edge light, class
        if self.f:
            me = bpy.data.meshes.new('h'); me.from_pydata([tuple(v) for v in self.v], [], self.f); me.polygons.foreach_set('use_smooth', self.sm); me.polygons.foreach_set('material_index', self.m); me.update(); me.set_sharp_from_angle(angle=math.radians(self.more.get('sharp', 38))); me.calc_loop_triangles(); nv = len(me.vertices)
            P = np.empty(nv * 3); me.vertices.foreach_get('co', P); P = P.reshape(-1, 3); t = np.empty(len(me.loop_triangles) * 3, int); me.loop_triangles.foreach_get('vertices', t); l = np.empty_like(t); me.loop_triangles.foreach_get('loops', l); mi = np.empty(len(me.loop_triangles), int); me.loop_triangles.foreach_get('material_index', mi); CN = np.empty(len(me.loops) * 3); me.corner_normals.foreach_get('vector', CN); CN = CN.reshape(-1, 3)[l].reshape(-1, 3, 3); t = t.reshape(-1, 3)
            E = np.empty(len(me.edges) * 2, int); me.edges.foreach_get('vertices', E); E = E.reshape(-1, 2); S, n, le = np.zeros((nv, 3)), np.zeros(nv), np.zeros(nv)
            for a, b in ((0, 1), (1, 0)): np.add.at(S, E[:, a], P[E[:, b]]); np.add.at(n, E[:, a], 1); np.add.at(le, E[:, a], np.linalg.norm(P[E[:, 0]] - P[E[:, 1]], axis=1))
            VN = np.empty(nv * 3); me.vertices.foreach_get('normal', VN); VN = VN.reshape(-1, 3); n = np.maximum(n, 1); le = np.maximum(le / n, 1e-6); cu = ((P - S / n[:, None]) * VN).sum(1); cu = np.clip(cu / le * 1.3 + np.clip(cu / le ** 2 * 1.6, -.8, .8), -1, 1); cu = np.stack([cu, cu * .5], 1); bpy.data.meshes.remove(me)
            for i, name in enumerate(self.mats): w = mi == i; out.append([P, t[w], CN[w], cu, name, None, 1.0]) if w.any() else None
        if self.lumps:                                               # the soft forms share what the hard ones leave; TRIM keeps the whole box under its limit
            hard, soft = sum(len(o[1]) for o in out), sum(c.tris for c in self.lumps); k = ((self.budget or hard + soft * .88) * TRIM.get(self.more.get('group'), 1) - hard) / .88 / soft
            if k < .42: print('  STARVED', self.name, 'hard forms leave only', round(k, 2), 'of what the soft ones ask for')
            for c in self.lumps: c.tris = int(c.tris * min(max(k, .36), 1.6))
        for c in self.lumps: P, t, CN, cu = c.mesh(); out.append([P, t, CN, cu, c.col, c, c.hi])
        for o in out:                                                # what lies inside another lump is never seen
            for c in self.lumps:
                if c is o[5] or not len(o[1]): continue
                d = c.inside(o[0]); gone = (d[o[1]] < -.3).all(1) & (c.inside(o[0][o[1]].mean(1)) < -.3); o[1], o[2] = o[1][~gone], o[2][~gone]
        base = 0; AV, AT = [], []; self.parts_ = [o[1] for o in out]; self.names_ = [f'{k}{o[4]}' for k, o in enumerate(out)]
        for o in out: AV.append(o[0]); AT.append(o[1] + base); base += len(o[0])
        AV, AT = np.concatenate(AV), np.concatenate(AT); lo = AV[np.unique(AT)].min(0); hi = AV[np.unique(AT)].max(0); tree = BVHTree.FromPolygons(AV.tolist(), AT.tolist())
        g = np.arange(40) + .5; ph = g * math.pi * (3 - 5 ** .5); rr = SQ(g / 40); D = np.stack([rr * np.cos(ph), rr * np.sin(ph), SQ(1 - g / 40)], 1); res = {c: [] for c in 'pmg'}; reach = self.reach
        for P, t, CN, cu, col, clay, hi_ in out:
            fn = np.cross(P[t[:, 1]] - P[t[:, 0]], P[t[:, 2]] - P[t[:, 0]]); ar = np.linalg.norm(fn, axis=1); ok = ar > 1e-6; t, CN, fn = t[ok], np.nan_to_num(CN[ok]), fn[ok] / ar[ok][:, None]; bad = np.linalg.norm(CN, axis=2) < .5; CN = np.where(bad[..., None], fn[:, None], CN)
            if not len(t): continue
            key, inv = np.unique(np.round(np.concatenate([P[t].reshape(-1, 3), CN.reshape(-1, 3)], 1), 3), axis=0, return_inverse=True); inv = inv.reshape(-1, 3); first = np.empty(len(key), int); first[inv.ravel()] = np.arange(inv.size); q = key[:, :3]; n = key[:, 3:]; vi = t.reshape(-1)[first]; cl = col[0] if col[0] in 'mg' else 'p'; b = lin(col[-7:])
            a = np.empty(len(q)); s = np.where(np.abs(n[:, 2:3]) < .9, [[0, 0, 1.]], [[1., 0, 0]]); tx = np.cross(s, n); tx /= np.linalg.norm(tx, axis=1)[:, None]; ty = np.cross(n, tx); W = tx[:, None] * D[None, :, 0:1] + ty[:, None] * D[None, :, 1:2] + n[:, None] * D[None, :, 2:3]; O = q + n * reach * .012; cast = tree.ray_cast
            for i in range(len(q)):
                s = 0; o = O[i].tolist()
                for w in W[i].tolist():
                    h = cast(o, w, reach)[3]
                    if h is not None: s += 1 - .6 * h / reach
                    elif self.ground and w[2] < 0 and (o[2] - lo[2]) / -w[2] < reach: s += .35
                a[i] = 1 - s / 40
            col3 = np.repeat(b[None], len(q), 0)
            if clay:
                for tc, fn, on in clay.tints: w = np.clip(fn(q[:, 0], q[:, 1], q[:, 2]), 0, 1)[:, None] * on; col3 = col3 * (1 - w) + tc * w
            c, wide = cu[vi].T
            if cl != 'g':
                # like a painter: deep shade in the hollows, base coat, a lighter layer on what stands out or looks up, a thin pale line on the edges
                up = np.clip(n[:, 2] * .5 + .5 - n[:, 1] * .15, 0, 1); hid = 1 - smooth(.10, .95, a); seen_ = hid < .5; mid_ = np.median(wide[seen_]) if clay and seen_.any() else 0; tone = np.clip(1.5 * (wide - mid_), -.9, .42) + np.clip(.6 * (c - .5 * mid_), -.45, .5) * hi_ + .80 * (up - .62) - 1.3 * hid ** 1.2 + .07 * noise(q[:, 0] + 40, q[:, 1], q[:, 2], 2.2); tone = tone * (self.wash * .5 + .5)
                m_ = cl == 'm'; deep = col3 ** 1.35 * (V(.10, .06, .11) if not m_ else V(.05, .045, .05)); shade = col3 ** 1.15 * (V(.42, .34, .42) if not m_ else V(.30, .28, .30)); pale = np.minimum(1, col3 * V(1.62, 1.55, 1.40) + V(.022, .020, .014)); edge = np.minimum(1, col3 * V(2.5, 2.35, 2.1) + V(.12, .11, .085)); stops = [(-1.0, deep), (-.42, shade), (-.02, col3 * .92), (.36, pale), (.85, edge)]; col4 = stops[0][1].copy()
                for (t0, c0), (t1, c1) in zip(stops, stops[1:]): w = np.clip((tone - t0) / (t1 - t0), 0, 1)[:, None]; w = w * w * (3 - 2 * w) * .5 + w * .5; on = (tone >= t0)[:, None]; col4 = np.where(on, c0 + (c1 - c0) * w, col4)
                col3 = col3 * (1 - self.wash) + col4 * self.wash
            inv = inv[np.linalg.norm(np.cross(q[inv[:, 1]] - q[inv[:, 0]], q[inv[:, 2]] - q[inv[:, 0]]), axis=1) > 1e-4]; res[cl].append((q, n, np.clip(col3, 0, 1), inv))
        self.check(AV, AT, tree); final = {}
        for cl, L in res.items():
            if not L: continue
            k = np.cumsum([0] + [len(x[0]) for x in L]); final[cl] = dict(v=np.concatenate([x[0] for x in L]) * self.scale, n=np.concatenate([x[1] for x in L]), c=np.concatenate([x[2] for x in L]), t=np.concatenate([x[3] + a for x, a in zip(L, k)]))
        tris = sum(len(x['t']) for x in final.values()); info = dict(name=self.name, use=self.use, tris=tris, lo=(lo * self.scale).round(5).tolist(), hi=(hi * self.scale).round(5).tolist(), **{k: v for k, v in self.more.items() if k not in ('sharp', 'open')})
        np.savez_compressed(os.path.join(HERE, 'cache', self.name + '.npz'), info=json.dumps(info), **{cl + k: v for cl, x in final.items() for k, v in x.items()}); print('MADE', self.name, tris, 'tris', [round(float(x), 1) for x in hi - lo], flush=True); return info

def _check(self, AV, AT, tree):
    """Look at it from 50 places. A face that is seen from behind is a hole in the page: say where."""
    lo, hi = AV[np.unique(AT)].min(0), AV[np.unique(AT)].max(0); c = (lo + hi) / 2; r = np.linalg.norm(hi - lo) / 2; bad, seen = {}, 0; N = np.cross(AV[AT[:, 1]] - AV[AT[:, 0]], AV[AT[:, 2]] - AV[AT[:, 0]]); owner = np.concatenate([[k] * len(o) for k, o in enumerate(self.parts_)]).astype(int)
    for i in range(50):
        z = 1 - (i + .5) / 50 * (1 if self.ground else 2); a = i * 2.39996; d = V(math.sqrt(max(0, 1 - z * z)) * math.cos(a), math.sqrt(max(0, 1 - z * z)) * math.sin(a), z); u = unit(np.cross(d, V(.1, .2, 1))); v = np.cross(d, u); D = (-d).tolist()
        for x in np.linspace(-.92, .92, 46):
            for y in np.linspace(-.92, .92, 46):
                p, _, f, _ = tree.ray_cast((c + u * x * r + v * y * r + d * r * 1.5).tolist(), D)
                if f is None: continue
                seen += 1
                if N[f] @ d < -1e-7: bad.setdefault(self.names_[owner[f]], []).append(tuple(round(q / self.stack[0].to_scale()[0], 1) for q in p))
    n = sum(map(len, bad.values())); self.more['open'] = round(n / max(1, seen) * 1000, 2)
    if n: print('  SEEN FROM BEHIND', self.name, n, 'of', seen, {k: (len(v), v[len(v) // 2]) for k, v in sorted(bad.items(), key=lambda kv: -len(kv[1]))[:5]}, flush=True)
Fig.check = _check

# ------------------------------------------------------------------ one file for the page
MATS = dict(p=('table_paint', .80, 0, None), m=('table_metal', .34, .92, None), g=('table_glow', .5, 0, [1, .62, .28]))
def drop_unseen(path):
    """Takes out the faces nobody can ever see: joints between stones, the underside of what stands on the table, the inside of a band. A face stays as soon as one of 160 rays gets away from it."""
    z = dict(np.load(path)); info = json.loads(str(z['info'])); u = 1 / {'costumes': .01}.get(info['group'], .001)
    if 'seen' in z or info['group'] == 'dice': return
    cls = [c for c in 'pmg' if c + 'v' in z]; base, AV, AT = 0, [], []
    for c in cls: AV.append(z[c + 'v'] * u); AT.append(z[c + 't'] + base); base += len(AV[-1])
    if info['group'] == 'scenery': lo = min(v[:, 2].min() for v in AV) - .02; AV.append(V((-900, -900, lo), (900, -900, lo), (900, 900, lo), (-900, 900, lo)).reshape(4, 3)); AT.append(np.array([(0, 1, 2), (0, 2, 3)]) + base)
    elif info.get('bone', '').endswith('Head'):                     # the head it sits on
        n = 24; g = [(18.3 * math.sin(a) * math.cos(b), 1.2 + 19.0 * math.sin(a) * math.sin(b), 22.5 + 17.9 * math.cos(a)) for a in np.linspace(0, math.pi, 13) for b in np.linspace(0, 2 * math.pi, n, endpoint=False)]; AV.append(np.array(g)); AT.append(np.array([t for i in range(12) for k in range(n) for t in ((i * n + k, (i + 1) * n + k, (i + 1) * n + (k + 1) % n), (i * n + k, (i + 1) * n + (k + 1) % n, i * n + (k + 1) % n))]) + base)
    tree = BVHTree.FromPolygons(np.concatenate(AV).tolist(), np.concatenate(AT).tolist()); g = np.arange(40) + .5; ph = g * math.pi * (3 - 5 ** .5); rr = np.sqrt(g / 40); D = np.stack([rr * np.cos(ph), rr * np.sin(ph), np.sqrt(1 - g / 40)], 1); was = info['tris']; info['tris'] = 0
    for c in cls:
        v, t = z[c + 'v'] * u, z[c + 't']; p = v[t]; n = np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0]); n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]; mid = p.mean(1); keep = np.ones(len(t), bool)
        for i in range(len(t)):
            w = n[i]; a = np.cross(w, (1, 0, 0) if abs(w[0]) < .7 else (0, 1, 0)); a /= np.linalg.norm(a); d = D[:, :1] * a + D[:, 1:2] * np.cross(w, a) + D[:, 2:] * w; dirs = [Vector(x) for x in d.tolist()]; keep[i] = any(tree.ray_cast(Vector(o + w * .004), x)[0] is None for o in (mid[i], *(mid[i] * .2 + p[i] * .8)) for x in dirs)
        z[c + 't'] = t[keep]; info['tris'] += int(keep.sum())
        if not keep.any(): [z.pop(c + k) for k in 'vnct']
    z['info'] = json.dumps(info); z['seen'] = 1; np.savez_compressed(path, **z); print('UNSEEN', info['name'], was, '->', info['tris'])
def write_glb(path, names):
    """Whole numbers instead of floats: a place to a thirtieth of a millimetre, a direction to half a degree, a colour in 8 bits. Colours are linear, so a piece that is mostly near black gets 16 bits, or it would show steps."""
    KIND = dict(pos=(5122, 'VEC3', 8, 34962), nor=(5120, 'VEC3', 4, 34962), c16=(5123, 'VEC4', 8, 34962), c8=(5121, 'VEC4', 4, 34962), idx=(5123, 'SCALAR', 0, 34963)); pool = {k: [] for k in KIND}; at = dict.fromkeys(KIND, 0); acc, meshes, nodes, facts = [], [], [], {}
    def put(k, a, norm=False, mm=False):
        comp, typ, stride, _ = KIND[k]; w = a if not stride or a.shape[1] * a.itemsize == stride else np.concatenate([a, np.zeros((len(a), stride // a.itemsize - a.shape[1]), a.dtype)], 1); b = w.tobytes(); d = dict(bufferView=list(KIND).index(k), componentType=comp, count=len(a), type=typ, **({'byteOffset': at[k]} if at[k] else {})); pool[k].append(b); at[k] += len(b)
        if norm: d['normalized'] = True
        if mm: d['min'], d['max'] = a.min(0).tolist(), a.max(0).tolist()
        acc.append(d); return len(acc) - 1
    for n in names:
        z = np.load(os.path.join(HERE, 'cache', n + '.npz')); info = json.loads(str(z['info'])); facts[n] = info; prims = []; total = 0; turn = lambda a: np.stack([a[:, 0], a[:, 2], -a[:, 1]], 1); stands = info['group'] not in ('dice', 'costumes'); box = []
        for i, cl in enumerate('pmg'):
            if cl + 'v' not in z: continue
            v, t, col, nr = turn(z[cl + 'v']), z[cl + 't'], np.clip(z[cl + 'c'], 0, 1), turn(z[cl + 'n']); assert np.abs(v).max() < 1, n; nr = nr / np.maximum(np.linalg.norm(nr, axis=1), 1e-9)[:, None]; fine = (col[np.unique(t)].max(1) < .012).mean() > .10; top = 65535 if fine else 255
            if stands: t = t[~(v[t][:, :, 1] < 2e-5).all(1) | (np.ptp(v[t][:, :, 1], axis=1) < 1e-6) & (v[t][:, 0, 1] > -1e-4)]; v[:, 1] = np.maximum(v[:, 1], 0)      # nothing hangs down into the table
            row = np.concatenate([np.round(v * 32767), np.round(nr * 127), np.round(col * top)], 1).astype(np.int64); row, inv = np.unique(row, axis=0, return_inverse=True); t = inv.reshape(-1)[t]; p = row[:, :3][t]; t = t[np.abs(np.cross(p[:, 1] - p[:, 0], p[:, 2] - p[:, 0])).max(1) > 0]
            if not len(t): continue
            first = np.full(len(row), 1 << 40); np.minimum.at(first, t.ravel(), np.arange(t.size)); order = np.argsort(first, kind='stable')[:int((first < 1 << 40).sum())]; new = np.zeros(len(row), int); new[order] = np.arange(len(order)); row, t = row[order], new[t]; assert len(row) < 65536, n; box.append(row[:, :3])
            prims.append(dict(attributes=dict(POSITION=put('pos', row[:, :3].astype('<i2'), True, True), NORMAL=put('nor', row[:, 3:6].astype('i1'), True), COLOR_0=put('c16' if fine else 'c8', np.concatenate([row[:, 6:], np.full((len(row), 1), top)], 1).astype('<u2' if fine else 'u1'), True)), indices=put('idx', t.astype('<u2').ravel()), material=i)); total += len(t)
        b = np.concatenate(box) / 32767; lo, hi = b.min(0), b.max(0); info.update(tris=total, lo=[lo[0], -hi[2], lo[1]], hi=[hi[0], -lo[2], hi[1]]); meshes.append(dict(name=n, primitives=prims)); nodes.append(dict(name=n, mesh=len(meshes) - 1, **({'matrix': info['matrix']} if 'matrix' in info else {})))
    views, off, blob = [], 0, b''
    for k, (_, _, stride, target) in KIND.items(): b = b''.join(pool[k]); b += b'\0' * (-len(b) % 4); views.append(dict(buffer=0, byteOffset=off, byteLength=len(b), target=target, **({'byteStride': stride} if stride else {}))); off += len(b); blob += b
    assert all(len(pool[k]) for k in KIND); mats = [dict(name=n, pbrMetallicRoughness=dict(baseColorFactor=[1, 1, 1, 1], roughnessFactor=r, metallicFactor=m), **({'extensions': {'KHR_materials_unlit': {}}} if e else {})) for n, r, m, e in MATS.values()]
    js = json.dumps(dict(asset=dict(version='2.0', generator='minis.py'), extensionsUsed=['KHR_materials_unlit', 'KHR_mesh_quantization'], extensionsRequired=['KHR_mesh_quantization'], scene=0, scenes=[dict(nodes=list(range(len(nodes))))], nodes=nodes, meshes=meshes, materials=mats, accessors=acc, bufferViews=views, buffers=[dict(byteLength=off)]), separators=(',', ':')).encode(); js += b' ' * (-len(js) % 4); tmp = path + '.part'
    with open(tmp, 'wb') as f: f.write(struct.pack('<III', 0x46546C67, 2, 28 + len(js) + off)); f.write(struct.pack('<II', len(js), 0x4E4F534A) + js); f.write(struct.pack('<II', off, 0x004E4942)); f.write(blob)
    os.replace(tmp, path); return facts, os.path.getsize(path)

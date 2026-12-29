"""Small modelling kit for the studio's Blender scripts: everything goes into one mesh per module, with metres-true texture coordinates."""
import bpy, bmesh, math, random
from mathutils import Matrix, Vector, Euler

def T(x=0, y=0, z=0): return Matrix.Translation((x, y, z))
def R(x=0, y=0, z=0): return Euler((math.radians(x), math.radians(y), math.radians(z))).to_matrix().to_4x4()

class Mod:
    """One module. Parts are added with a matrix; materials are kept by name."""
    worn = {}
    def __init__(self, name):
        self.name, self.mats, self.v, self.f, self.m, self.sm = name, [], [], [], [], []; self.fr, self.loc, self.fi, self.fine = [], False, [], False      # loc: the wood grain follows the part, however it is turned; fine: this part gets more of the baked light's points
        self.stack, self.boxes, self.anchors, self.lights = [Matrix()], [], {}, []
    @property
    def M(self): return self.stack[-1]
    def push(self, m): self.stack.append(self.M @ m); return self
    def __enter__(self): return self
    def __exit__(self, *a): self.stack.pop()
    def mat(self, name):
        if name not in self.mats: self.mats.append(name)
        return self.mats.index(name)
    def add(self, bm, mat, m=None, smooth=True, worn=None):
        m = self.M @ m if m else self.M; i = self.mat(mat); base = len(self.v); bm.verts.ensure_lookup_table(); bm.verts.index_update()
        flip = m.determinant() < 0; fr = m.to_3x3().normalized().transposed() if self.loc else None
        self.v += [m @ v.co for v in bm.verts]
        for f in bm.faces:
            ids = [base + v.index for v in f.verts]; self.f.append(ids[::-1] if flip else ids); self.m.append(i if worn is None or max(map(abs, f.normal)) > .985 else self.mat(worn)); self.sm.append(smooth); self.fr.append(fr); self.fi.append(self.fine)
        bm.free()
    # --- shapes
    def box(self, sx, sy, sz, x=0, y=0, z=0, mat="steel", bevel=0.0, seg=2, rot=None, taper=None):
        bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
        for v in bm.verts:
            k = taper if taper and v.co.z > 0 else 1; v.co = Vector((v.co.x * sx * k, v.co.y * sy * k, v.co.z * sz))
        if bevel: bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(bevel, .45 * min(sx, sy, sz)), segments=seg, profile=.5, affect='EDGES', clamp_overlap=True)
        bm.normal_update(); self.add(bm, mat, T(x, y, z) @ rot if rot else T(x, y, z), bool(bevel), self.worn.get(mat) if bevel >= .002 and not taper else None)      # worn: the colour where hands and feet have rounded the edges
    def cyl(self, r, h, x=0, y=0, z=0, mat="steel", n=20, r2=None, rot=None, bevel=0.0, caps=True):
        bm = bmesh.new(); bmesh.ops.create_cone(bm, cap_ends=caps, segments=n, radius1=r, radius2=r if r2 is None else r2, depth=h)
        if bevel: bmesh.ops.bevel(bm, geom=[e for e in bm.edges if abs(e.verts[0].co.z - e.verts[1].co.z) < 1e-6], offset=bevel, segments=2, profile=.5, affect='EDGES', clamp_overlap=True)
        self.add(bm, mat, T(x, y, z) @ rot if rot else T(x, y, z))
    def ball(self, r, x=0, y=0, z=0, mat="steel", u=20, v=12, s=(1, 1, 1)):
        bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r); self.add(bm, mat, T(x, y, z) @ Matrix.Diagonal((*s, 1)))
    def lathe(self, prof, x=0, y=0, z=0, mat="steel", n=28, rot=None):
        bm = bmesh.new(); rings = [[bm.verts.new((r * math.cos(a), r * math.sin(a), h)) for a in (2 * math.pi * i / n for i in range(n))] if r > 1e-5 else [bm.verts.new((0, 0, h))] for r, h in prof]
        for a, b in zip(rings, rings[1:]):
            for i in range(n):
                j = (i + 1) % n
                if len(a) == 1 and len(b) == 1: continue
                if len(a) == 1: bm.faces.new((a[0], b[j], b[i]))
                elif len(b) == 1: bm.faces.new((a[i], a[j], b[0]))
                else: bm.faces.new((a[i], a[j], b[j], b[i]))
        self.add(bm, mat, T(x, y, z) @ rot if rot else T(x, y, z))
    def pipe(self, pts, r, mat="steel", n=10, smooth=0):
        pts = [Vector(p) for p in pts]
        if smooth:
            out = [pts[0]]
            for a, b, c in zip(pts, pts[1:], pts[2:]):
                d = min(smooth, (b - a).length * .45, (c - b).length * .45); p, q = b + (a - b).normalized() * d, b + (c - b).normalized() * d
                out += [(1 - t) ** 2 * p + 2 * t * (1 - t) * b + t * t * q for t in (0, .25, .5, .75, 1)]
            pts = out + [pts[-1]]
        bm = bmesh.new(); prev = None; up = None
        for i, p in enumerate(pts):
            d = ((pts[min(i + 1, len(pts) - 1)] - pts[max(i - 1, 0)])).normalized()
            if up is None: up = d.orthogonal().normalized()
            up = (up - d * up.dot(d)).normalized(); side = d.cross(up)
            ring = [bm.verts.new(p + (up * math.cos(a) + side * math.sin(a)) * r) for a in (2 * math.pi * k / n for k in range(n))]
            if prev: [bm.faces.new((prev[k], prev[(k + 1) % n], ring[(k + 1) % n], ring[k])) for k in range(n)]
            else: bm.faces.new(ring[::-1])
            prev = ring
        bm.faces.new(prev); self.add(bm, mat)
    def quad(self, pts, mat, smooth=False):
        bm = bmesh.new(); bm.faces.new([bm.verts.new(p) for p in pts]); self.add(bm, mat, None, smooth)
    # --- facts for the app
    def solid(self, sx, sy, x=0, y=0, h=1.0, z=0):
        """Something you can't walk through."""
        c = [self.M @ Vector((x + a * sx / 2, y + b * sy / 2, 0)) for a in (-1, 1) for b in (-1, 1)]
        self.boxes.append([round(v, 3) for v in (min(p.x for p in c), min(p.y for p in c), max(p.x for p in c), max(p.y for p in c), h)])
    def anchor(self, name, m=None, **more):
        m = self.M @ m if m else self.M; p = m.translation; f = m.to_3x3() @ Vector((0, 1, 0)); u = m.to_3x3() @ Vector((0, 0, 1))
        self.anchors.setdefault(name, []).append(dict(p=[round(a, 4) for a in p], f=[round(a, 4) for a in f], u=[round(a, 4) for a in u], **more))
    def light(self, kind, power, colour, size=.2, m=None, **more): self.lights.append((kind, power, colour, size, (self.M @ m if m else self.M).copy(), more))
    # --- to Blender
    def build(self, scale, materials, skip=()):
        me = bpy.data.meshes.new(self.name); me.from_pydata([tuple(v) for v in self.v], [], self.f)
        for n in self.mats: me.materials.append(materials(n))
        me.polygons.foreach_set("material_index", self.m); me.polygons.foreach_set("use_smooth", self.sm); me.update()
        me.set_sharp_from_angle(angle=math.radians(38))
        uv = me.uv_layers.new(name="UVMap").data; vs = me.vertices
        for p in me.polygons:
            fr = self.fr[p.index]; n = fr @ p.normal if fr else p.normal; a = max(range(3), key=lambda i: abs(n[i])); s = scale.get(self.mats[p.material_index], 1.0)
            for li in p.loop_indices:
                c = vs[me.loops[li].vertex_index].co; c = fr @ c if fr else c; u, v = ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a]; uv[li].uv = (u / s, v / s)
        ob = bpy.data.objects.new(self.name, me); bpy.context.scene.collection.objects.link(ob); return ob

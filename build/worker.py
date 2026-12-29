"""The salvage worker: one body on Mixamo's skeleton, with the clips the studio needs. blender -b --factory-startup --python-exit-code 1 --python worker.py -- OUT_FOLDER"""
import bpy, bmesh, sys, os, glob, math, random
from mathutils import Vector, Matrix, Quaternion
OUT = sys.argv[sys.argv.index("--") + 1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene; sc.render.fps = 30; MX = 'mixamorig:'
CLIPS = dict(idle='0763', shift='0831:1:300', walk='0554', sit='0792', chat='0853', sofa='0774:1:420', lounge='0776', signal='0976', hello='0858', slump='0838', bench='0924', rise='0757', talk='0886', drink='0970', jog='0599', cooler='0946:1:480', write='0854', sittalk='0777:1:480', sitpoint='0779', salute='0860')
def fbx(n):
    had = set(bpy.data.objects); bpy.ops.import_scene.fbx(filepath=glob.glob(f'E:/Mixamo/incoming/{n}__*.fbx')[0]); return [o for o in bpy.data.objects if o not in had and o.type == 'ARMATURE'][0]
rig = fbx('0763'); rig.name = rig.data.name = 'rig'; rig.animation_data_clear()

# ------------------------------------------------------------------ body
V, F, M, UV, WT = [], [], [], {}, []; MATS = ['suit', 'joint', 'shell', 'trim', 'visor', 'glow', 'sole', 'strap']
def vert(p, w): V.append(Vector(p)); WT.append(w if isinstance(w, dict) else {w: 1}); return len(V) - 1
def face(ids, m): F.append(ids); M.append(MATS.index(m))
def loft(rings, m, n=20, caps=(True, True), flip=False):
    """rings: (centre, u axis, v axis, ru, rv, squareness, weights)"""
    R = []
    for c, u, v, ru, rv, e, w in rings:
        c, u, v = Vector(c), Vector(u), Vector(v); ring = []
        for k in range(n): a = 2 * math.pi * k / n; ca, sa = math.cos(a), math.sin(a); f = lambda t: math.copysign(abs(t) ** (2 / e), t); ring.append(vert(c + u * ru * f(ca) + v * rv * f(sa), w))
        R.append(ring)
    for a, b in zip(R, R[1:]):
        for k in range(n): q = [a[k], a[(k + 1) % n], b[(k + 1) % n], b[k]]; face(q[::-1] if flip else q, m)
    for on, ring, s in ((caps[0], R[0], 1), (caps[1], R[-1], 0)):
        if on: q = ring[::-1] if s else ring[:]; face(q[::-1] if flip else q, m)
X, Y, Z = (1, 0, 0), (0, 1, 0), (0, 0, 1)
def rbox(c, sx, sy, sz, m, w, r=.02, rot=None, seg=3):
    bm = bmesh.new(); bmesh.ops.create_cube(bm, size=1)
    for v in bm.verts: v.co = Vector((v.co.x * sx, v.co.y * sy, v.co.z * sz))
    bmesh.ops.bevel(bm, geom=bm.edges[:], offset=min(r, .48 * min(sx, sy, sz)), segments=seg, profile=.5, affect='EDGES', clamp_overlap=True); add(bm, c, m, w, rot)
def add(bm, c, m, w, rot=None):
    bm.verts.index_update(); base = len(V); T = Matrix.Translation(c) @ (rot.to_matrix().to_4x4() if rot else Matrix())
    for v in bm.verts: p = T @ v.co; vert(p, w(p) if callable(w) else w)
    for f in bm.faces: face([base + v.index for v in f.verts], m)
    bm.free()
def ball(c, r, m, w, s=(1, 1, 1), u=22, v=14):
    bm = bmesh.new(); bmesh.ops.create_uvsphere(bm, u_segments=u, v_segments=v, radius=r); [setattr(q, 'co', Vector((q.co.x * s[0], q.co.y * s[1], q.co.z * s[2]))) for q in bm.verts]; add(bm, c, m, w)
def tube(pts, r, m, w, n=10):
    pts = [Vector(p) for p in pts]; out = []
    for i in range(len(pts) - 1):
        p0, p1, p2, p3 = pts[max(i - 1, 0)], pts[i], pts[i + 1], pts[min(i + 2, len(pts) - 1)]
        for t in (0, .2, .4, .6, .8): out.append(.5 * ((2 * p1) + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3))
    out.append(pts[-1]); up = Vector((.3, .2, 1)); R = []
    for i, p in enumerate(out):
        d = (out[min(i + 1, len(out) - 1)] - out[max(i - 1, 0)]).normalized(); u = (up - d * up.dot(d)).normalized(); up = u; R.append((p, u, d.cross(u), r if not callable(r) else r(i / (len(out) - 1)), r if not callable(r) else r(i / (len(out) - 1)), 2, w(i / (len(out) - 1)) if callable(w) else w))
    loft(R, m, n)
def ringy(c, axis, r, h, m, w, n=28, lip=.006):
    a = Vector(axis).normalized(); u = a.orthogonal().normalized(); v = a.cross(u); c = Vector(c); loft([(c + a * t * h, u, v, q, q, 2, w) for t, q in ((-.5, r - lip), (-.42, r), (.42, r), (.5, r - lip))], m, n)

S1, S2 = 'Spine1', 'Spine2'
loft([((0, y, z), X, Y, rx, ry, e, w) for z, rx, ry, y, e, w in ((.885, .07, .07, .012, 2.2, 'Hips'), (.915, .135, .108, .012, 2.4, 'Hips'), (.96, .168, .126, .01, 2.5, 'Hips'), (1.03, .172, .128, .008, 2.5, 'Hips'), (1.10, .160, .120, .01, 2.4, {'Hips': .55, 'Spine': .45}), (1.17, .160, .118, .013, 2.4, {'Hips': .1, 'Spine': .9}), (1.245, .172, .124, .018, 2.4, {'Spine': .5, S1: .5}), (1.32, .188, .134, .024, 2.5, {S1: .7, S2: .3}), (1.395, .194, .136, .03, 2.5, {S1: .15, S2: .85}), (1.455, .176, .126, .035, 2.4, S2), (1.50, .135, .112, .04, 2.2, S2), (1.535, .108, .102, .04, 2, S2))], 'suit', 32)
for s, L in ((1, 'Left'), (-1, 'Right')):
    A, FA, H, U, G, FT, TB = L + 'Arm', L + 'ForeArm', L + 'Hand', L + 'UpLeg', L + 'Leg', L + 'Foot', L + 'ToeBase'; fl = s < 0
    # leg, boot
    loft([((s * x, y, z), X, Y, r, r * k, 2.2, w) for z, x, r, k, y, w in ((1.0, .085, .070, 1.15, .012, {'Hips': .8, U: .2}), (.94, .092, .098, 1.12, .012, {'Hips': .35, U: .65}), (.86, .094, .100, 1.08, .013, U), (.74, .092, .092, 1.06, .013, U), (.63, .09, .083, 1.05, .013, U), (.575, .089, .080, 1.06, .012, {U: .8, G: .2}), (.532, .089, .079, 1.08, .012, {U: .5, G: .5}), (.49, .089, .078, 1.06, .015, {U: .2, G: .8}), (.40, .088, .080, 1.05, .022, G), (.30, .087, .076, 1.03, .03, G), (.21, .086, .074, 1.0, .036, G))], 'suit', 22, flip=True)
    loft([((s * .086, y, z), X, Y, r, r * 1.08, 2.3, w) for z, r, y, w in ((.265, .074, .034, G), (.262, .088, .034, G), (.235, .091, .035, G), (.16, .080, .04, G), (.115, .074, .042, {G: .5, FT: .5}), (.08, .078, .035, FT))], 'shell', 24, flip=True)
    toe = lambda y: FT if y > -.05 else TB if y < -.10 else {FT: .5, TB: .5}
    loft([((s * (.086 + (.006 if y < 0 else 0)), y, z), X, Z, rx, rz, 2.6, toe(y)) for y, z, rx, rz in ((.125, .062, .030, .030), (.115, .064, .055, .048), (.07, .072, .070, .062), (0, .074, .073, .066), (-.07, .062, .077, .052), (-.14, .054, .079, .044), (-.20, .048, .070, .036), (-.232, .042, .045, .022))], 'shell', 24, flip=not True)
    loft([((s * (.086 + (.006 if y < 0 else 0)), y, .012), X, Z, rx, .020, 5, toe(y)) for y, rx in ((.132, .045), (.115, .068), (.0, .079), (-.10, .084), (-.18, .082), (-.225, .062), (-.242, .035))], 'sole', 20)
    rbox((s * .089, -.078, .545), .098, .045, .125, 'shell', {U: .45, G: .55}, .02); rbox((s * .089, -.098, .545), .05, .02, .07, 'trim', {U: .45, G: .55}, .008)
    # arm, cuff, glove
    loft([((s * x, y, z), Y, Z, r, r, 2.1, w) for x, r, y, z, w in ((.095, .070, .055, 1.445, S2), (.135, .082, .066, 1.443, {S2: .5, L + 'Shoulder': .3, A: .2}), (.18, .080, .071, 1.441, {L + 'Shoulder': .2, A: .8}), (.26, .071, .071, 1.441, A), (.35, .064, .071, 1.441, A), (.40, .061, .071, 1.441, {A: .8, FA: .2}), (.43, .060, .071, 1.441, {A: .5, FA: .5}), (.46, .060, .071, 1.441, {A: .2, FA: .8}), (.54, .062, .071, 1.441, FA), (.62, .056, .071, 1.441, FA), (.665, .052, .071, 1.441, FA))], 'suit', 20, flip=not fl)
    ball((s * .185, .071, 1.462), .096, 'shell', {A: .75, L + 'Shoulder': .25}, (1.0, 1.02, .82)); ringy((s * .295, .071, 1.441), X, .074, .022, 'strap', A); ringy((s * .673, .071, 1.441), X, .064, .052, 'shell', FA); ringy((s * .705, .071, 1.441), X, .054, .02, 'trim', {FA: .4, H: .6})
    rbox((s * .43, .128, 1.441), .10, .045, .085, 'shell', {A: .5, FA: .5}, .02)
    loft([((s * x, y, 1.439), Y, Z, ry, rz, 2.6, w) for x, y, ry, rz, w in ((.698, .073, .036, .032, H), (.725, .075, .043, .034, H), (.765, .078, .052, .033, H), (.80, .079, .054, .029, H), (.825, .079, .047, .022, H))], 'joint', 18, flip=not fl)
    def finger(name, r, n=10):
        bs = [rig.data.bones[MX + L + 'Hand' + name + str(i)] for i in (1, 2, 3)]; P = [rig.matrix_world @ b.head_local for b in bs]; P.append(rig.matrix_world @ rig.data.bones[MX + L + 'Hand' + name + '4'].head_local); d = (P[-1] - P[0]).normalized(); u = Vector((0, 1, 0)) if name != 'Thumb' else d.cross(Vector((0, 0, 1))).normalized(); u = (u - d * u.dot(d)).normalized(); v = d.cross(u); N = [L + 'Hand' + name + str(i) for i in (1, 2, 3)]; e = P[3] - d * .004
        loft([(P[0] - d * .018, u, v, r * .9, r * .9, 2, H), (P[0], u, v, r, r, 2, {H: .5, N[0]: .5}), (P[0].lerp(P[1], .5), u, v, r * 1.03, r * 1.03, 2, N[0]), (P[1], u, v, r, r, 2, {N[0]: .5, N[1]: .5}), (P[1].lerp(P[2], .5), u, v, r, r, 2, N[1]), (P[2], u, v, r * .97, r * .97, 2, {N[1]: .5, N[2]: .5}), (P[2].lerp(e, .6), u, v, r * .95, r * .95, 2, N[2]), (e + d * .008, u, v, r * .72, r * .72, 2, N[2]), (e + d * .014, u, v, r * .25, r * .25, 2, N[2])], 'joint', n, flip=False)
    for f, r in (('Index', .0150), ('Middle', .0155), ('Ring', .0150), ('Pinky', .0138), ('Thumb', .0165)): finger(f, r)
    # straps over the shoulders, belt pouches
    tube([(s * .085, -.112, 1.255), (s * .098, -.122, 1.36), (s * .104, -.088, 1.475), (s * .102, .03, 1.512), (s * .10, .135, 1.46), (s * .10, .16, 1.36)], .0135, 'strap', lambda t: S2 if t > .2 else {S1: .5, S2: .5}, 8); rbox((s * .172, -.055, 1.0), .055, .095, .105, 'strap', 'Hips', .016); rbox((s * .176, -.055, 1.045), .058, .1, .035, 'joint', 'Hips', .012)
loft([((0, .009, z), X, Y, rx, ry, 2.5, 'Hips') for z, rx, ry in ((1.025, .170, .127), (1.028, .182, .138), (1.072, .180, .136), (1.075, .164, .122))], 'strap', 32); rbox((0, -.134, 1.05), .07, .022, .05, 'trim', 'Hips', .008)
rbox((0, -.118, 1.365), .165, .055, .115, 'shell', S2, .024); rbox((0, -.147, 1.385), .10, .012, .035, 'glow', S2, .005); [rbox((x, -.147, 1.337), .022, .014, .018, m, S2, .005) for x, m in ((-.035, 'trim'), (0, 'trim'), (.035, 'trim'))]
rbox((0, .205, 1.33), .27, .115, .32, 'shell', S2, .045, seg=4); rbox((0, .262, 1.34), .16, .03, .20, 'trim', S2, .012); [ringy((x, .215, 1.185), Z, .052, .13, 'trim', {S1: .5, S2: .5}, 20) for x in (-.075, .075)]; ringy((0, .215, 1.50), Z, .03, .05, 'strap', S2, 16)
# helmet: a big round shell, a dark visor that is a small screen, a lamp
HC = Vector((0, .012, 1.725)); HS = (1.0, 1.04, .98); ball(HC, .186, 'shell', 'Head', HS, 36, 22); ringy((0, .035, 1.548), Z, .128, .042, 'trim', {'Neck': .5, S2: .5}, 32); ringy((0, .03, 1.578), Z, .118, .03, 'joint', {'Neck': .6, 'Head': .4}, 28)
base = len(V); nu, nv = 24, 16; az, el = math.radians(60), math.radians(33)
def visor(u, v, k=1.022):
    a, b = (u * 2 - 1), (v * 2 - 1); q = (abs(a) ** 4.5 + abs(b) ** 4.5) ** (1 / 4.5); m = max(abs(a), abs(b)); g = m / q if q > 1e-6 else 1; a, b = a * g, b * g; th, ph = a * az, b * el - math.radians(3); return HC + Vector((math.sin(th) * math.cos(ph) * HS[0], -math.cos(th) * math.cos(ph) * HS[1], math.sin(ph) * HS[2])) * .186 * k
for j in range(nv + 1):
    for i in range(nu + 1): UV[vert(visor(i / nu, j / nv), 'Head')] = (i / nu, j / nv)
for j in range(nv):
    for i in range(nu): a = base + j * (nu + 1) + i; face([a, a + 1, a + nu + 2, a + nu + 1], 'visor')
edge = [visor(i / 24, 0, 1.012) for i in range(24)] + [visor(1, j / 16, 1.012) for j in range(16)] + [visor(1 - i / 24, 1, 1.012) for i in range(24)] + [visor(0, 1 - j / 16, 1.012) for j in range(16)]; n = len(edge); R = []
for i, p in enumerate(edge):
    o = (p - HC).normalized(); d = (edge[(i + 1) % n] - edge[i - 1]).normalized(); u = d.cross(o).normalized(); R.append([vert(p + (o * math.sin(a) * .013 + u * math.cos(a) * .015), 'Head') for a in (2 * math.pi * k / 8 for k in range(8))])
for i in range(n): a, b = R[i], R[(i + 1) % n]; [face([a[k], b[k], b[(k + 1) % 8], a[(k + 1) % 8]], 'trim') for k in range(8)]
for s in (-1, 1): ringy((s * .184, .02, 1.72), X, .056, .04, 'trim', 'Head', 26); ringy((s * .206, .02, 1.72), X, .034, .016, 'strap', 'Head', 20)
rbox((.105, -.045, 1.882), .062, .085, .05, 'trim', 'Head', .014, Quaternion((0, 1, 0), .5)); ringy((.105, -.092, 1.882), Y, .023, .012, 'glow', 'Head', 18); tube([(-.19, .04, 1.75), (-.205, .055, 1.86), (-.198, .06, 1.99)], .005, 'trim', 'Head', 6); ball((-.198, .06, 1.995), .013, 'glow', 'Head', u=10, v=8)
tube([(.09, .22, 1.47), (.16, .23, 1.55), (.175, .15, 1.63), (.12, .14, 1.68)], .016, 'joint', lambda t: S2 if t < .4 else {S2: .5, 'Head': .5} if t < .7 else 'Head', 10)

me = bpy.data.meshes.new('body'); me.from_pydata([tuple(v) for v in V], [], F); [me.materials.append(bpy.data.materials.new(m)) for m in MATS]; me.polygons.foreach_set('material_index', M); me.polygons.foreach_set('use_smooth', [True] * len(F))
uv = me.uv_layers.new(name='UVMap').data
for p in me.polygons:
    a = max(range(3), key=lambda i: abs(p.normal[i]))
    for li in p.loop_indices: vi = me.loops[li].vertex_index; c = V[vi]; uv[li].uv = UV[vi] if vi in UV else (((c.y, c.z), (c.x, c.z), (c.x, c.y))[a][0] * 3, ((c.y, c.z), (c.x, c.z), (c.x, c.y))[a][1] * 3)
body = bpy.data.objects.new('body', me); sc.collection.objects.link(body); bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = body; body.select_set(True); bpy.ops.object.mode_set(mode='EDIT'); bpy.ops.mesh.select_all(action='SELECT'); bpy.ops.mesh.normals_make_consistent(inside=False); bpy.ops.object.mode_set(mode='OBJECT'); me.set_sharp_from_angle(angle=math.radians(50))
groups = {}
for i, w in enumerate(WT):
    t = sum(w.values())
    for b, k in w.items():
        g = groups.get(b) or groups.setdefault(b, body.vertex_groups.new(name=MX + b)); g.add([i], k / t, 'REPLACE')
# shading in the creases, kept in the corners' colours
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = .35; me.color_attributes.new('AO', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = me.color_attributes['AO']
sc.render.bake.target = 'VERTEX_COLORS'; print('ao', bpy.ops.object.bake(type='AO', target='VERTEX_COLORS')); me.color_attributes.render_color_index = 0
body.parent = rig; body.matrix_parent_inverse = rig.matrix_world.inverted(); mod = body.modifiers.new('rig', 'ARMATURE'); mod.object = rig; print('WORKER tris', sum(len(p.vertices) - 2 for p in me.polygons), 'verts', len(V))

# ------------------------------------------------------------------ clips
from bpy_extras import anim_utils
rig.animation_data_create(); facts = {}
def curves(ac): return ac.layers[0].strips[0].channelbags[0].fcurves
def stash(ac, name, s, e):
    ac.name = name; ac.use_fake_user = True; ac.use_frame_range = True; ac.frame_start, ac.frame_end = s, e; t = rig.animation_data.nla_tracks.new(); t.name = name; st = t.strips.new(name, 0, ac); st.name = name
    if hasattr(st, 'action_slot') and st.action_slot is None: st.action_slot = ac.slots[0]
    st.action_frame_start, st.action_frame_end = s, e; t.mute = True
def take(n):
    o = fbx(n); ac = o.animation_data.action; ac = ac.copy(); bpy.data.objects.remove(o); return ac
for name, spec in CLIPS.items():
    n, *cut = spec.split(':'); ac = take(n); s, e = ([int(c) for c in cut] if cut else [int(v) for v in ac.frame_range]); fc = curves(ac); hips = [c for c in fc if c.data_path.endswith('Hips"].location')]
    if name in ('rise', 'walk', 'jog'):   # keep them on the spot: the app moves the body
        for c in hips:
            if c.array_index == 1: continue
            a, b = c.evaluate(s), c.evaluate(e)
            for k in c.keyframe_points: q = (k.co.x - s) / max(1, e - s); k.co.y -= a + (b - a) * q if name in ('walk', 'jog') else (k.co.y if name == 'rise' else a)
            c.update()
    if name == 'lounge': 
        for c in hips:
            if c.array_index == 1: [setattr(k.co, 'y', k.co.y + 6) for k in c.keyframe_points]
    stash(ac, name, s, e)
# typing and reading are made here: Mixamo has no typing clip. Hands are placed on the desk's own keyboard.
def desk_clip(name, frames, typing, seed):
    ac = take('0792'); ac.name = 'src'; rig.animation_data.action = ac; rig.animation_data.action_slot = ac.slots[0]; r = random.Random(seed); pb = rig.pose.bones; hx = [c for c in curves(ac) if c.data_path.endswith('Hips"].location')]
    base = {c.array_index: c.evaluate(1) for c in hx}
    for c in hx: [setattr(k.co, 'y', k.co.y - base[c.array_index] + (63.5 - 104.3 if c.array_index == 1 else 0)) for k in c.keyframe_points]
    emp = {}
    for s, L in ((1, 'Left'), (-1, 'Right')):
        t = bpy.data.objects.new('t' + L, None); sc.collection.objects.link(t); rest = (rig.matrix_world @ rig.data.bones[MX + L + 'Hand'].matrix_local).to_quaternion(); mouse = not typing and s < 0; t.rotation_mode = 'QUATERNION'; t.rotation_quaternion = Quaternion((1, 0, 0), math.radians(14)) @ Quaternion((0, 0, 1), math.radians(-s * (90 - 14))) @ rest; emp[L] = (t, Vector((-.36 if mouse else s * .118, -.475, .862 if not mouse else .855)))
        ik = pb[MX + L + 'ForeArm'].constraints.new('IK'); ik.target = t; ik.chain_count = 2; ik.use_stretch = False; cr = pb[MX + L + 'Hand'].constraints.new('COPY_ROTATION'); cr.target = t
        pole = bpy.data.objects.new('p' + L, None); pole.location = (s * .75, .10, .75); sc.collection.objects.link(pole); ik.pole_target = pole; ik.pole_angle = 0; best = None
        for ang in range(-180, 180, 30):                     # find the pole angle that puts the elbow down and out
            ik.pole_angle = math.radians(ang); t.location = emp[L][1]; sc.frame_set(1); bpy.context.view_layer.update(); el = rig.matrix_world @ pb[MX + L + 'ForeArm'].head; d = (el - Vector((s * .33, -.12, .93))).length
            if best is None or d < best[0]: best = (d, ang)
        ik.pole_angle = math.radians(best[1]); print(name, L, 'elbow off by', round(best[0], 3), 'hand off by', round((rig.matrix_world @ pb[MX + L + 'Hand'].head - t.location).length, 3))
    keys = {}; order = []; f = 3
    while typing and f < frames - 6:
        L = r.choice(('Left', 'Right')); order.append((f, L, r.choice(('Index', 'Middle', 'Ring', 'Pinky', 'Index', 'Middle')))); f += r.choice((2, 2, 3, 3, 4, 7 if r.random() < .3 else 3))
    fr = lambda q: q / frames * 2 * math.pi
    out = bpy.data.actions.new(name + '_f'); 
    for q in range(0, frames + 1, 1):
        sc.frame_set(1 + q)
        for s, L in ((1, 'Left'), (-1, 'Right')):
            t, p = emp[L]; w = Vector((s * .012 * math.sin(fr(q) * 2 + s), .012 * math.sin(fr(q) * 3 + 2 * s), .004 * math.sin(fr(q) * 5 + s))) if typing else Vector((.02 * math.sin(fr(q) * 2), .014 * math.sin(fr(q) * 3), 0)) if s < 0 else Vector((0, 0, 0)); t.location = p + w; t.keyframe_insert('location', frame=1 + q)
            for fi, nm in enumerate(('Index', 'Middle', 'Ring', 'Pinky', 'Thumb')):
                tap = max([max(0, 1 - abs(q - a) / 2.2) for a, l, k in order if l == L and k == nm] or [0])
                for i in (1, 2, 3):
                    b = pb[MX + L + 'Hand' + nm + str(i)]; bone = b.bone; ax = Vector((0, s, 0)) if nm != 'Thumb' else Vector((.3 * s, .6 * s, .4)); la = (bone.matrix_local.to_3x3().inverted() @ (rig.matrix_world.to_3x3().inverted() @ ax)).normalized(); ang = ((16, 26, 20)[i - 1] + tap * (17, 7, 4)[i - 1] - (5 if i == 1 else 0) + 2 * math.sin(fr(q) * 2 + fi)) if nm != 'Thumb' else (8, 12, 8)[i - 1]
                    b.rotation_mode = 'QUATERNION'; keys.setdefault((b.name, 1 + q), Quaternion(la, math.radians(ang)))
    for c in [c for c in curves(ac) if 'HandIndex' in c.data_path or 'HandMiddle' in c.data_path or 'HandRing' in c.data_path or 'HandPinky' in c.data_path or 'HandThumb' in c.data_path]: curves(ac).remove(c)
    for (bn, q), rot in keys.items(): pb[bn].rotation_quaternion = rot; pb[bn].keyframe_insert('rotation_quaternion', frame=q)
    for bn, up in (('Neck', -4), ('Head', 0)):                # eyes up to the screen, not down at paper
        for c in [c for c in curves(ac) if f'"{MX}{bn}"' in c.data_path and 'rotation' in c.data_path]: curves(ac).remove(c)
        b = pb[MX + bn]; la = (b.bone.matrix_local.to_3x3().inverted() @ (rig.matrix_world.to_3x3().inverted() @ Vector((1, 0, 0)))).normalized(); lz = (b.bone.matrix_local.to_3x3().inverted() @ (rig.matrix_world.to_3x3().inverted() @ Vector((0, 0, 1)))).normalized()
        for q in range(0, frames + 1, 4): b.rotation_quaternion = Quaternion(la, math.radians(up + 2.5 * math.sin(fr(q) * 2))) @ Quaternion(lz, math.radians(3.5 * math.sin(fr(q)))); b.keyframe_insert('rotation_quaternion', frame=1 + q)
    bpy.ops.object.select_all(action='DESELECT'); bpy.context.view_layer.objects.active = rig; rig.select_set(True); bpy.ops.object.mode_set(mode='POSE'); bpy.ops.pose.select_all(action='SELECT'); bpy.ops.nla.bake(frame_start=1, frame_end=frames + 1, only_selected=False, visual_keying=True, clear_constraints=True, use_current_action=False, bake_types={'POSE'}); bpy.ops.object.mode_set(mode='OBJECT')
    done = rig.animation_data.action; rig.animation_data.action = None; stash(done, name, 1, frames + 1); [bpy.data.objects.remove(o) for o in list(bpy.data.objects) if o.type == 'EMPTY']
desk_clip('type', 90, True, 3); desk_clip('read', 120, False, 5)
for t in rig.animation_data.nla_tracks: t.mute = False
for b in rig.pose.bones: b.matrix_basis = Matrix()
sc.frame_set(0); bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); body.select_set(True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath(os.path.join(OUT, 'worker.blend')))
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'worker.glb'), export_format='GLB', use_selection=True, export_animation_mode='NLA_TRACKS', export_force_sampling=True, export_optimize_animation_size=True, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_def_bones=False, export_skins=True)
print('EXPORTED worker', os.path.getsize(os.path.join(OUT, 'worker.glb')) // 1024, 'KB')

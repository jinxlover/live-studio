"""Pictures of what is in tabletop.glb, on the processor (CACHE=1: of what was built last). ... --python look.py -- OUT.jpg WIDTH HEIGHT COLUMNS CELL_mm name name ...
name@30 turns it, d20!17 is a die with 17 on top; TABLE=1 stands them on a table under a lamp, each as far apart as it is wide, '+' starts the next row towards you."""
import bpy, sys, os, math, json
import numpy as np
from mathutils import Matrix, Vector, Quaternion
HERE = os.path.dirname(os.path.abspath(__file__)); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
def mat(k, r, m, glow=0):
    x = bpy.data.materials.new(k); x.use_nodes = True; n = x.node_tree.nodes; b = next(q for q in n if q.type == 'BSDF_PRINCIPLED'); c = n.new('ShaderNodeVertexColor'); c.layer_name = 'c'; x.node_tree.links.new(c.outputs[0], b.inputs['Base Color']); b.inputs['Roughness'].default_value = r; b.inputs['Metallic'].default_value = m
    if glow: x.node_tree.links.new(c.outputs[0], b.inputs['Emission Color']); b.inputs['Emission Strength'].default_value = 1.6
    o = next(q for q in n if q.type == 'OUTPUT_MATERIAL'); e = n.new('ShaderNodeEmission'); e.inputs[0].default_value = (1, 0, 1, 1); e.inputs[1].default_value = 2; g = n.new('ShaderNodeNewGeometry'); mx = n.new('ShaderNodeMixShader'); L = x.node_tree.links; L.new(g.outputs['Backfacing'], mx.inputs[0]) if os.environ.get('CHECK') else setattr(mx.inputs[0], 'default_value', 0); L.new(b.outputs[0], mx.inputs[1]); L.new(e.outputs[0], mx.inputs[2]); L.new(mx.outputs[0], o.inputs[0])      # a face seen from behind is bright pink, with CHECK=1
    return x
M = dict(p=mat('p', .80, 0), m=mat('m', .34, .92), g=mat('g', .5, 0, 1))
GLB, _glb = os.path.join(HERE, 'tabletop.glb'), {}
def shipped(n):
    """A thing the way it is in the file, turned back to Blender's axes."""
    if not _glb: b = open(GLB, 'rb').read(); k = int.from_bytes(b[12:16], 'little'); _glb.update(j=json.loads(b[20:20 + k]), b=b[28 + k:], i=json.load(open(os.path.join(HERE, 'props.json'), encoding='utf-8'))['items'])
    j, blob = _glb['j'], _glb['b']; o = next((o for o in j['nodes'] if o['name'] == n), None)
    if not o or os.environ.get('CACHE'): return None
    def acc(i, w, s, typ, top): a = j['accessors'][i]; v = j['bufferViews'][a['bufferView']]; return np.ndarray((a['count'], w), typ, blob, v['byteOffset'] + a.get('byteOffset', 0), (s, np.dtype(typ).itemsize)).astype(float) / top
    z = {}; yup = lambda a: np.stack([a[:, 0], -a[:, 2], a[:, 1]], 1)
    for p in j['meshes'][o['mesh']]['primitives']: c = 'pmg'[p['material']]; A = p['attributes']; deep = j['accessors'][A['COLOR_0']]['componentType'] == 5123; I = j['accessors'][p['indices']]; z.update({c + 'v': yup(acc(A['POSITION'], 3, 8, '<i2', 32767)), c + 'n': yup(acc(A['NORMAL'], 3, 4, 'i1', 127)), c + 'c': acc(A['COLOR_0'], 3, 8 if deep else 4, '<u2' if deep else 'u1', 65535 if deep else 255), c + 't': np.frombuffer(blob, '<u2', I['count'], j['bufferViews'][I['bufferView']]['byteOffset'] + I.get('byteOffset', 0)).reshape(-1, 3).astype(int)})
    i = dict(_glb['i'][n]); P = np.concatenate([z[c + 'v'] for c in 'pmg' if c + 'v' in z]); i.update(lo=P.min(0).tolist(), hi=P.max(0).tolist(), group='costumes' if i['kind'] == 'costume' else i['kind']); return z, i
def load(n):
    z, info = shipped(n) or (lambda z: (z, json.loads(str(z['info']))))(np.load(os.path.join(HERE, 'cache', n + '.npz'))); obs = []
    for cl in 'pmg':
        if cl + 'v' not in z: continue
        me = bpy.data.meshes.new(n); v = z[cl + 'v'].astype(float); t = z[cl + 't']; t = t[np.linalg.norm(np.cross(v[t[:, 1]] - v[t[:, 0]], v[t[:, 2]] - v[t[:, 0]]), axis=1) > 1e-11]; me.from_pydata(v.tolist(), [], t.tolist()); me.materials.append(M[cl]); ca = me.color_attributes.new('c', 'FLOAT_COLOR', 'POINT'); ca.data.foreach_set('color', np.concatenate([z[cl + 'c'], np.ones((len(z[cl + 'c']), 1))], 1).astype(np.float32).ravel()); me.polygons.foreach_set('use_smooth', [True] * len(t)); me.normals_split_custom_set_from_vertices(z[cl + 'n'].tolist()); ob = bpy.data.objects.new(n, me); sc.collection.objects.link(ob); obs.append(ob)
    return obs, info
def shoot(sc, out, w, h): sc.render.engine = 'CYCLES'; sc.cycles.device = 'CPU'; sc.cycles.samples = int(os.environ.get('SPP', 20)); sc.cycles.use_denoising = True; sc.cycles.denoising_use_gpu = False; sc.cycles.max_bounces = 3; sc.render.threads_mode = 'FIXED'; sc.render.threads = 6; sc.render.resolution_x, sc.render.resolution_y = w, h; sc.view_settings.view_transform = 'AgX'; sc.view_settings.look = 'AgX - Medium High Contrast'; sc.view_settings.exposure = float(os.environ.get('EXP', 0)); sc.render.image_settings.file_format = 'JPEG'; sc.render.image_settings.quality = 92; sc.render.filepath = os.path.abspath(out); bpy.ops.render.render(write_still=True)
def world(sc, c, k=1): wd = bpy.data.worlds.new('w'); sc.world = wd; wd.use_nodes = True; bg = next(q for q in wd.node_tree.nodes if q.type == 'BACKGROUND'); bg.inputs[0].default_value = (*c, 1); bg.inputs[1].default_value = k
def table(sc, out, w, h, obs, tilt):
    """A dark oak table, one warm lamp over it, a little cold light from the window behind."""
    m = bpy.data.materials.new('oak'); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(q for q in N if q.type == 'BSDF_PRINCIPLED'); tc, mp, no, rp, bp = (N.new(k) for k in ('ShaderNodeTexCoord', 'ShaderNodeMapping', 'ShaderNodeTexNoise', 'ShaderNodeValToRGB', 'ShaderNodeBump')); mp.inputs['Scale'].default_value = (3.4, 62, 1); no.inputs['Scale'].default_value = 1.6; no.inputs['Detail'].default_value = 7; no.inputs['Roughness'].default_value = .62; rp.color_ramp.elements[0].position, rp.color_ramp.elements[1].position = .34, .72; rp.color_ramp.elements[0].color, rp.color_ramp.elements[1].color = (.016, .010, .007, 1), (.066, .037, .022, 1); bp.inputs['Strength'].default_value = .12; bp.inputs['Distance'].default_value = .001
    for a, c in ((tc.outputs['Object'], mp.inputs[0]), (mp.outputs[0], no.inputs['Vector']), (no.outputs[0], rp.inputs[0]), (rp.outputs[0], b.inputs['Base Color']), (no.outputs[0], bp.inputs['Height']), (bp.outputs[0], b.inputs['Normal'])): L.new(a, c)
    b.inputs['Roughness'].default_value = .46; me = bpy.data.meshes.new('t'); me.from_pydata([(-3, -3, 0), (3, -3, 0), (3, 3, 0), (-3, 3, 0)], [], [(0, 1, 2, 3)]); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('t', me))
    P = np.concatenate([np.array([o.matrix_world @ v.co for v in o.data.vertices]) for o in obs]); mid = Vector(((P.min(0) + P.max(0)) / 2).tolist()); size = float(np.linalg.norm(np.ptp(P[:, :2], axis=0)))
    def lamp(at, e, s, c): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = mid + Vector(at) * size; o.rotation_euler = Vector(at).to_track_quat('Z', 'Y').to_euler()
    k = size * size; lamp((-.62, -.62, 1.05), 21 * k, .34 * size, (1, .80, .56)); lamp((.95, .85, .55), 9 * k, .5 * size, (.50, .70, 1)); lamp((.5, -1.2, .5), 2.6 * k, .9 * size, (1, .90, .80)); world(sc, (.030, .034, .044))
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.angle = math.radians(20); cam.data.clip_start = .01; view = Matrix.Rotation(math.radians(90 - tilt), 3, 'X'); I = np.array(view.transposed()); Q = (P - np.array(mid)) @ I.T; tx = math.tan(math.radians(10)); ty = tx * h / w; m_ = 1.05; lo, hi = -5., 5.          # as near as everything still fits
    fit = lambda a, t: max(((s * Q[:, a] * m_ - o) / t + Q[:, 2]).max() for s, o in ((1, 0), (-1, 0))); d = max(fit(0, tx), fit(1, ty)); cam.matrix_world = Matrix.Translation(mid + view @ Vector((0, 0, d))) @ view.to_4x4(); cam.data.dof.use_dof = True; cam.data.dof.focus_distance = d; cam.data.dof.aperture_fstop = float(os.environ.get('F', 9)); shoot(sc, out, w, h)
def studio(sc, out, w, h):
    def lamp(d, e, s, c): l = bpy.data.lights.new('l', 'SUN'); l.energy = e; l.angle = s; l.color = c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.rotation_euler = Vector(d).to_track_quat('Z', 'Y').to_euler()
    lamp((-.55, -.55, 1), 4.2, .12, (1, .90, .74)); lamp((.9, .5, .45), 1.5, .3, (.62, .78, 1)); world(sc, (.105, .115, .135)); shoot(sc, out, w, h)
if __name__ == '__main__':
    a = sys.argv[sys.argv.index('--') + 1:]; out, w, h, cols, cell = a[0], int(a[1]), int(a[2]), int(a[3]), float(a[4]) / 1000; names = a[5:]; tilt = float(os.environ.get('TILT', 22))
    flat, all_ = os.environ.get('TABLE'), []; rows = math.ceil(len(names) / cols); view = Matrix.Rotation(math.radians(90 - tilt), 4, 'X'); right, upv, back = (view.to_3x3() @ Vector(v) for v in ((1, 0, 0), (0, 1, 0), (0, 0, 1)))
    if flat:                                                         # rows, from the back to the front
        rows_, place, y, gap = ' '.join(names).split(' + '), [], 0., float(os.environ.get('GAP', 7)) / 1000; names = [n for n in names if n != '+']; before = None
        for row in rows_:
            it = [shipped(n.split('!')[0].split('@')[0])[1]['size'] for n in row.split()]; wide = [max(a[0], a[2] * .6) if a[1] else a[0] for a in it]; deep = max(min(a[2], a[0] * 1.2) for a in it) * float(os.environ.get('DEEP', 1)); y -= (before / 2 + deep / 2 + gap) if before else 0; before = deep; x = -(sum(wide) + gap * (len(it) - 1)) / 2
            for a in wide: place.append((x + a / 2, y)); x += a + gap
    for i, s in enumerate(names):
        s, _, num = s.partition('!'); n, _, yaw = s.partition('@'); obs, info = load(n); r, c = divmod(i, cols); at = right * ((c + .5 - cols / 2) * cell) + upv * ((rows / 2 - r - .5) * cell * (h / rows) / (w / cols)); lo, hi = Vector(info['lo']), Vector(info['hi']); mid = Vector((0, 0, lo.z + (hi.z - lo.z) * float(os.environ.get('FOCUS', .5)))) if info['group'] not in ('costumes',) else (lo + hi) / 2
        spin = Matrix.Rotation(math.radians(float(yaw or (0 if num else -20))), 4, 'Z')
        if num: x, y, z, w_ = info['q'][num]; spin, mid = spin @ Quaternion((w_, x, -z, y)).to_matrix().to_4x4(), Vector()          # a die with this number on top, turned by the numbers the page gets
        if flat: at = Vector((*place[i], info['rest'] if num else 0)); mid = Vector() if num else Vector((0, 0, lo.z))
        for o in obs: o.matrix_world = Matrix.Translation(at) @ spin @ Matrix.Translation(-mid)
        all_ += obs
    if flat: bpy.context.view_layer.update(); table(sc, out, w, h, all_, tilt); sys.exit()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.ortho_scale = max(cols * cell, 0); cam.data.sensor_fit = 'HORIZONTAL'; cam.matrix_world = Matrix.Translation(back * 2) @ view; cam.data.clip_start = .01
    studio(sc, out, w, h)

"""The costumes on the worker, on the processor. ... --python fitting.py -- OUT.jpg W H POSE FRAME "name+name#colour@yaw" ...   POSE is a movement in worker.glb, or 'rest'"""
import sys, os; A = sys.argv[sys.argv.index('--') + 1:]; OUT, W_, H_, POSE, FRAME = A[0], int(A[1]), int(A[2]), A[3], float(A[4]); WHO = A[5:]; HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import bpy, math, json
import numpy as np
from mathutils import Matrix, Vector
import look
from sculpt import lin
from costumes import ORIGIN, GLB
sc = look.sc; gap = float(os.environ.get('GAP', 1.0)); n = len(WHO)
for i, w in enumerate(WHO):
    w, _, yaw = w.partition('@'); w, _, col = w.partition('#'); old = set(bpy.data.objects); acts = set(bpy.data.actions); bpy.ops.import_scene.gltf(filepath=GLB); new = [o for o in bpy.data.objects if o not in old]; arm = next(o for o in new if o.type == 'ARMATURE'); body = next(o for o in new if o.type == 'MESH' and len(o.data.vertices) > 500); [bpy.data.objects.remove(o) for o in new if o.type == 'MESH' and o is not body]
    if POSE != 'rest': act = next(a for a in bpy.data.actions if a not in acts and a.name.split('.')[0].split('_')[0] == POSE); arm.animation_data_create(); [setattr(t, 'mute', True) for t in arm.animation_data.nla_tracks]; arm.animation_data.action = act; act.slots and setattr(arm.animation_data, 'action_slot', act.slots[0]); sc.frame_set(int(act.frame_range[0] + FRAME * (act.frame_range[1] - act.frame_range[0])))
    else: arm.animation_data and [setattr(t, 'mute', True) for t in arm.animation_data.nla_tracks]; arm.data.pose_position = 'REST'
    m = bpy.data.materials.new('suit'); m.use_nodes = True; b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); c = lin('#' + (col or '8a8f96')) * 1.25; b.inputs['Base Color'].default_value = (*c, 1); b.inputs['Roughness'].default_value = .7
    dark = bpy.data.materials.new('glass'); dark.use_nodes = True; d = next(q for q in dark.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); d.inputs['Base Color'].default_value = (.012, .014, .018, 1); d.inputs['Roughness'].default_value = .15; body.data.materials.clear(); body.data.materials.append(m); body.data.materials.append(dark)
    for p in body.data.polygons: q = p.center; x = body.matrix_world @ q; e = Vector((x.x, x.y - .012, x.z - 1.725)); p.material_index = int(1.4 < x.z and e.length > .12 and abs(math.degrees(math.atan2(e.x, -e.y))) < 60 and abs(math.degrees(math.atan2(e.z, math.hypot(e.x, e.y)))) < 33 and e.y < 0)
    bpy.context.view_layer.update(); root = Matrix.Translation(((i + .5 - n / 2) * gap, 0, 0)) @ Matrix.Rotation(math.radians(float(yaw or 0)), 4, 'Z'); top = arm
    while top.parent: top = top.parent
    top.matrix_world = root @ top.matrix_world; bpy.context.view_layer.update()
    for name in w.split('+'):
        if not name: continue
        obs, info = look.load(name); bone = info['bone'].replace('mixamorig', ''); pb = next(b for b in arm.pose.bones if b.name.endswith(':' + bone)); aw = arm.matrix_world; D = (aw @ pb.matrix @ pb.bone.matrix_local.inverted() @ aw.inverted() if POSE != 'rest' else Matrix()) @ root @ Matrix.Translation(ORIGIN[bone])
        for o in obs: o.matrix_world = D
zc, tilt = float(os.environ.get('ZC', 1.05)), float(os.environ.get('TILT', 8)); view = Matrix.Rotation(math.radians(90 - tilt), 4, 'X'); back = view.to_3x3() @ Vector((0, 0, 1)); cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.type = 'ORTHO'; cam.data.sensor_fit = 'HORIZONTAL'; cam.data.ortho_scale = n * gap; cam.matrix_world = Matrix.Translation(Vector((0, 0, zc)) + back * 6) @ view
if os.environ.get('STAGE'):                                          # photographed: a dark wall, a warm lamp, a cold one from behind
    def lamp(at, e, s, c): l = bpy.data.lights.new('l', 'AREA'); l.energy = e; l.size = s; l.color = c; o = bpy.data.objects.new('l', l); sc.collection.objects.link(o); o.location = at; o.rotation_euler = (Vector(at) - Vector((0, 0, zc))).to_track_quat('Z', 'Y').to_euler()
    m = bpy.data.materials.new('wall'); m.use_nodes = True; b = next(q for q in m.node_tree.nodes if q.type == 'BSDF_PRINCIPLED'); b.inputs['Base Color'].default_value = (.045, .036, .032, 1); b.inputs['Roughness'].default_value = .9; me = bpy.data.meshes.new('wall'); me.from_pydata([(-6, 1.6, -2), (6, 1.6, -2), (6, 1.6, 5), (-6, 1.6, 5)], [], [(0, 1, 2, 3)]); me.materials.append(m); sc.collection.objects.link(bpy.data.objects.new('wall', me))
    lamp((-1.7, -2.6, 3.1), 175, .7, (1, .82, .60)); lamp((3.4, .9, 2.2), 95, .9, (.50, .70, 1)); lamp((1.4, -3.4, 1.2), 34, 1.6, (1, .92, .84)); look.world(sc, (.05, .055, .07)); look.shoot(sc, OUT, W_, H_)
else: look.studio(sc, OUT, W_, H_)

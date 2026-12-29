"""Movements the bodies know on a break, one small file each, so that a worker's own mind can pick one by name and the page only loads what is used.
blender -b --factory-startup --python-exit-code 1 --python moves.py -- OUT_FOLDER
Add a line to MOVES and run it again: the engine reads the names from the files, nothing else has to change."""
import bpy, sys, os, glob
OUT = sys.argv[sys.argv.index("--") + 1]; os.makedirs(OUT, exist_ok=True)
MOVES = {'point at something': '0850', 'point far ahead': '0864', 'beckon somebody over': '0867', 'wave': '0861', 'swagger on the spot': '0862', 'wipe your forehead': '0849', 'look around nervously': '0667', 'look around': '0855', 'yell': '0879', 'throw your arms up in victory': '0882', 'be bitterly disappointed': '0876',
         'cower in terror': '0870', 'jump for joy': '0503', 'jump rope': '0515', 'do squats': '0822', 'curl your biceps': '0828', 'jump with crossed legs': '0815', 'twirl through the air': '0964', 'kneel and look closely': '0618', 'pray': '0874', 'throw dice': '0432', 'throw a frisbee': '0427', 'pull a lever': '0930', 'push a button': '0924',
         'pick fruit from a tree': '0720', 'water plants': '0991', 'check the sole of your shoe': '0163', 'pick at your suit': '0401', 'salute': '0860', 'dance on quick feet': '0829', 'sway as if dizzy': '0769', 'roar': '0980', 'throw a fireball': '0974', 'pick something up': '0304', 'lift a lid and look inside': '0305', 'tinker with something small': '0307',
         'duck': '0944', 'lift something heavy': '0640', 'pull on a rope': '0931', 'milk a cow': '0992', 'dodge': '0165', 'honk a horn': '0975', 'drink from a fountain': '0982', 'dig a hole': '0725', 'plant something': '0626', 'hang your head': '0838', 'think with your hand on your chin': '0983', 'swing on the spot': '0979'}
def curves(ac): return [c for l in ac.layers for s in l.strips for b in s.channelbags for c in b.fcurves]
for name, n in MOVES.items():
    bpy.ops.wm.read_factory_settings(use_empty=True); f = glob.glob(f'E:/Mixamo/incoming/{n}__*.fbx')[0]; bpy.context.scene.render.fps = 30; bpy.ops.import_scene.fbx(filepath=f); rig = next(o for o in bpy.data.objects if o.type == 'ARMATURE'); ac = rig.animation_data.action; s, e = (int(v) for v in ac.frame_range); e = min(e, s + 420)
    for c in curves(ac):
        if c.data_path.endswith('Hips"].location') and c.array_index != 1:     # on the spot: whoever does it stays where they stand
            a, b = c.evaluate(s), c.evaluate(e); [setattr(k.co, 'y', k.co.y - (a + (b - a) * max(0, min(1, (k.co.x - s) / max(1, e - s))))) for k in c.keyframe_points]; c.update()
    for o in [o for o in bpy.data.objects if o is not rig]: bpy.data.objects.remove(o)
    ac.use_frame_range = True; ac.frame_start, ac.frame_end = s, e; ac.name = name; p = os.path.join(OUT, name.replace(' ', '_') + '.glb'); bpy.ops.export_scene.gltf(filepath=p, export_format='GLB', export_animation_mode='ACTIVE_ACTIONS', export_force_sampling=True, export_frame_range=False, export_optimize_animation_size=True, export_def_bones=False); print('MOVE', name, os.path.basename(f), round((e - s) / 30, 1), 's', os.path.getsize(p) // 1024, 'KB')

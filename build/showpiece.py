"""One worker at its desk on a round oak plinth: a small model of its own, for a shelf, a page or an exhibit.
   blender -b --factory-startup --python-exit-code 1 --python showpiece.py -- out.glb monitor.jpg [texture size, samples]
Everything sits on one texture with its colour and soft shadow in it. The pose is a still: no skeleton and no movements are in the file."""
import bpy, bmesh, math, os, sys, random
from mathutils import Matrix, Vector
A = sys.argv[sys.argv.index("--") + 1:]; OUT, SHOT = os.path.abspath(A[0]), os.path.abspath(A[1]); SIZE = int(A[2]) if len(A) > 2 else 1024; SAMPLES = int(A[3]) if len(A) > 3 else 32
HERE = os.path.dirname(os.path.abspath(__file__)); AS = os.path.join(HERE, "..", "app", "assets"); bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
src = open(os.path.join(HERE, "hall.py"), encoding="utf-8").read(); a = src.index("MATS = dict("); MATS = eval(src[a + 7:src.index("\nGLOW = ", a)], {"dict": dict})
SUIT = {"suit": (.66, .22, .045, .8, 0), "joint": (.030, .032, .036, .78, 0), "shell": (.66, .63, .56, .42, 0), "trim": (.105, .115, .125, .38, .7), "visor": (.006, .007, .009, .12, 0), "glow": (1, .8, .5, .4, 0), "sole": (.02, .02, .02, .9, 0), "strap": (.17, .095, .045, .7, 0), "seat": (.36, .12, .025, .7, 0), "chairframe": (.05, .055, .06, .6, .3)}
def mat(n):
    m = bpy.data.materials.get("s_" + n)
    if m: return m
    m = bpy.data.materials.new("s_" + n); m.use_nodes = True; b = m.node_tree.nodes["Principled BSDF"]
    if n.startswith("led"): c, r, me, e = (1, .62, .25), .4, 0, 4
    elif n in ("glow", "bulb", "tube"): c, r, me, e = (1, .8, .5), .4, 0, 5
    elif n in SUIT: *c, r, me = SUIT[n]; e = 0
    else: c, r, me, _ = MATS.get(n, MATS["steel"]); e = 0
    b.inputs["Base Color"].default_value = (*c, 1); b.inputs["Roughness"].default_value = r; b.inputs["Metallic"].default_value = me
    if e: b.inputs["Emission Color"].default_value = (*c, 1); b.inputs["Emission Strength"].default_value = e
    return m
def load(f):
    had = set(bpy.data.objects); bpy.ops.import_scene.gltf(filepath=os.path.join(AS, f)); return [o for o in bpy.data.objects if o not in had]
def still(o, M, rename=None):
    """The mesh as it looks right now, placed at M, with plain materials."""
    dg = bpy.context.evaluated_depsgraph_get(); me = bpy.data.meshes.new_from_object(o.evaluated_get(dg), depsgraph=dg); me.transform(M @ o.matrix_world); n = bpy.data.objects.new("part", me); sc.collection.objects.link(n)
    for i, m in enumerate(me.materials):
        k = m.name.split(".")[0]; me.materials[i] = mat((rename or {}).get(k, k))
    for a in list(me.color_attributes): me.color_attributes.remove(a)
    return n
parts = []
hall = load("hall.glb"); desk = next(o for o in hall if o.name.startswith("deskR")); parts.append(still(desk, Matrix()))
prop = load("props.glb"); print([o.name for o in prop]); chairs = [o for o in prop if o.type == "MESH" and "chair" in (o.name + (o.parent.name if o.parent else "")).lower()]
turn = Matrix.Translation((0, -.72, 0)) @ Matrix.Rotation(math.pi, 4, "Z")
for o in chairs: parts.append(still(o, turn, {"suit": "chairframe"}))
crew = load("worker.glb"); arm = next(o for o in crew if o.type == "ARMATURE"); body = next(o for o in crew if o.type == "MESH"); ac = next(a for a in bpy.data.actions if a.name.split("_")[0] == "type"); print([a.name for a in bpy.data.actions][:30], tuple(ac.frame_range))
arm.animation_data_create()
for t in list(arm.animation_data.nla_tracks): arm.animation_data.nla_tracks.remove(t)
arm.animation_data.action = ac; arm.animation_data.action_slot = ac.slots[0]; sc.frame_set(int(sum(ac.frame_range) * .37)); bpy.context.view_layer.update(); parts.append(still(body, turn))
def lathe(prof, m, n=96):
    bm = bmesh.new(); rings = [[bm.verts.new((r * math.cos(2 * math.pi * i / n), -.45 + r * math.sin(2 * math.pi * i / n), z)) for i in range(n)] for r, z in prof]
    for a, b in zip(rings, rings[1:]):
        for i in range(n): bm.faces.new((a[i], a[(i + 1) % n], b[(i + 1) % n], b[i]))
    if prof[-1][0] < .02: pass
    me = bpy.data.meshes.new("ring"); bm.to_mesh(me); bm.free(); me.materials.append(mat(m)); o = bpy.data.objects.new("part", me); sc.collection.objects.link(o); [setattr(p, "use_smooth", True) for p in me.polygons]; me.set_sharp_from_angle(angle=math.radians(35)); parts.append(o)
R = 1.72
lathe([(R + .03, -.20), (R + .03, -.045), (R + .015, -.03), (R - .015, -.03)], "steel"); lathe([(R - .015, -.045), (R - .015, -.012), (R - .045, -.012), (R - .045, -.02)], "led_R"); lathe([(R - .045, -.02), (R - .05, -.002), (R - .06, 0), (.01, 0)], "floorwood")
for o in hall + prop + crew: bpy.data.objects.remove(o)
bpy.context.view_layer.update()
for o in list(bpy.context.view_layer.objects): o.select_set(o in parts)
bpy.context.view_layer.objects.active = parts[0]; bpy.ops.object.join(); ob = bpy.context.view_layer.objects.active; ob.name = "worker_at_desk"; me = ob.data
# light: one warm window from the front left, a soft sky, the lamp on the desk is its own
def area(p, to, size, e, c): l = bpy.data.lights.new("l", "AREA"); l.size = size; l.energy = e; l.color = c; o = bpy.data.objects.new("l", l); o.location = p; o.rotation_euler = (Vector(to) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); sc.collection.objects.link(o)
area((-3.2, -3.6, 4.4), (0, -.4, .8), 2.4, 330, (1, .86, .70)); area((3.4, -2.2, 3.0), (0, -.4, .8), 2.0, 90, (1, .74, .48)); w = bpy.data.worlds.new("w"); sc.world = w; w.use_nodes = True; w.node_tree.nodes["Background"].inputs[0].default_value = (.95, .93, 1, 1); w.node_tree.nodes["Background"].inputs[1].default_value = .85
face_uv = me.uv_layers[0].name; bake = me.uv_layers.new(name="Bake"); me.uv_layers.active = bake
for o in list(bpy.context.view_layer.objects): o.select_set(o is ob)
bpy.ops.object.mode_set(mode="EDIT"); bpy.ops.mesh.select_all(action="SELECT"); bpy.ops.uv.smart_project(angle_limit=math.radians(62), island_margin=0); bpy.ops.uv.select_all(action="SELECT"); bpy.ops.uv.average_islands_scale(); bpy.ops.uv.pack_islands(rotate=True, margin_method="FRACTION", margin=2 / SIZE, shape_method="AABB"); bpy.ops.object.mode_set(mode="OBJECT")
img = bpy.data.images.new("colour", SIZE, SIZE, alpha=False)
for s in ob.material_slots: nt = s.material.node_tree; t = nt.nodes.new("ShaderNodeTexImage"); t.name = "bake"; t.image = img; [setattr(x, "select", False) for x in nt.nodes]; t.select = True; nt.nodes.active = t; m = nt.nodes["Principled BSDF"].inputs["Metallic"]; s.material["metal"] = m.default_value; m.default_value = 0
sc.render.engine = "CYCLES"; sc.cycles.samples = SAMPLES; sc.cycles.device = "CPU"; sc.view_settings.view_transform = "Standard"; bpy.ops.object.bake(type="DIFFUSE", pass_filter={"COLOR", "DIRECT", "INDIRECT"}, margin=6, use_clear=True)
import numpy as np
px = np.empty(SIZE * SIZE * 4, "f"); img.pixels.foreach_get(px); px = px.reshape(-1, 4); px[:, :3] = np.clip(px[:, :3] * .95, 0, 1) ** .92; img.pixels.foreach_set(px.ravel()); img.filepath_raw = os.path.splitext(OUT)[0] + "_colour.jpg"; img.file_format = "JPEG"; sc.render.image_settings.quality = 88; img.save()
def tex(m, path, uv, emit=0):
    nt = m.node_tree; b = nt.nodes["Principled BSDF"]; t = nt.nodes.new("ShaderNodeTexImage"); t.image = path if not isinstance(path, str) else bpy.data.images.load(path); u = nt.nodes.new("ShaderNodeUVMap"); u.uv_map = uv; nt.links.new(u.outputs[0], t.inputs[0]); nt.links.new(t.outputs[0], b.inputs["Base Color"]) if emit != 2 else None
    if emit: nt.links.new(t.outputs[0], b.inputs["Emission Color"]); b.inputs["Emission Strength"].default_value = 1
for s in ob.material_slots:
    m = s.material; nt = m.node_tree; nt.nodes.remove(nt.nodes["bake"]); nt.nodes["Principled BSDF"].inputs["Metallic"].default_value = min(.4, m["metal"])
    if m.name == "s_visor":                                      # two lit eyes, drawn the way the hall draws them
        import struct
        n = 256; yy, xx = np.mgrid[0:n, 0:n]; e = np.zeros((n, n), "f")
        for q in (-1, 1): dx = np.abs((xx / n - .5) * 2 - q * .33) - .115 + .085; dy = np.abs((yy / n - .5) * 1.15 - .06) - .165 + .085; d = np.hypot(np.maximum(dx, 0), np.maximum(dy, 0)) + np.minimum(np.maximum(dx, dy), 0) - .085; e = np.maximum(e, np.clip(.5 - d * 90, 0, 1))
        f = bpy.data.images.new("eyes", n, n, alpha=False); c = np.ones((n, n, 4), "f"); c[..., :3] = e[..., None] * np.array((1, .86, .64)); f.pixels.foreach_set(c.ravel()); f.pack(); tex(m, f, face_uv, 2)
    elif not nt.nodes["Principled BSDF"].inputs["Emission Strength"].default_value: tex(m, img, "Bake")
# the monitor, showing a real picture
w_, h_ = 1.4, .7875; c = Vector((0, .2775 - .004, 1.7403)); u = Vector((0, .1045, .9945)); r = Vector((1, 0, 0)); sm = bpy.data.meshes.new("monitor"); sm.from_pydata([c - r * w_ / 2 - u * h_ / 2, c + r * w_ / 2 - u * h_ / 2, c + r * w_ / 2 + u * h_ / 2, c - r * w_ / 2 + u * h_ / 2], [], [(0, 1, 2, 3)]); uv = sm.uv_layers.new(name="UVMap"); [setattr(uv.data[i], "uv", p) for i, p in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
mm = bpy.data.materials.new("monitor"); mm.use_nodes = True; b = mm.node_tree.nodes["Principled BSDF"]; b.inputs["Base Color"].default_value = (0, 0, 0, 1); b.inputs["Roughness"].default_value = .25; tex(mm, SHOT, "UVMap", 2); sm.materials.append(mm); so = bpy.data.objects.new("monitor", sm); sc.collection.objects.link(so)
for o in list(bpy.context.view_layer.objects): o.select_set(o in (ob, so))
bpy.ops.export_scene.gltf(filepath=OUT, export_format="GLB", use_selection=True, export_apply=False, export_image_format="JPEG", export_image_quality=86, export_animations=False, export_skins=False, export_yup=True, export_materials="EXPORT")
print("MODEL", os.path.getsize(OUT) // 1024, "KB", len(me.polygons), "faces")
# a look at it
cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam")); sc.collection.objects.link(cam); sc.camera = cam; cam.data.lens = 42; sc.render.resolution_x, sc.render.resolution_y = 900, 900; sc.cycles.samples = 24
for i, p in enumerate(((-3.6, -4.2, 2.5), (3.3, 1.2 - 4.6, 1.9))): cam.location = p; cam.rotation_euler = (Vector((0, -.4, .85)) - Vector(p)).to_track_quat("-Z", "Y").to_euler(); sc.render.filepath = os.path.splitext(OUT)[0] + f"_{i}.png"; bpy.ops.render.render(write_still=True)

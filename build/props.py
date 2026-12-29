"""Things that move: chair, helper drone, bat, foam blaster and dart. blender -b --factory-startup --python-exit-code 1 --python props.py -- OUT_FOLDER"""
import bpy, sys, os, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from kit import Mod, T, R
OUT = sys.argv[sys.argv.index("--") + 1]; bpy.ops.wm.read_factory_settings(use_empty=True); sc = bpy.context.scene
c = Mod('chair')      # sits at the origin, its back towards +y (the worker faces -y)
c.lathe([(0, .10), (.03, .10), (.03, .40), (.022, .40), (.022, .455), (0, .455)], mat='trim', n=16); c.box(.50, .47, .075, 0, -.02, .485, 'seat', .032, 4); c.box(.42, .40, .03, 0, -.02, .44, 'joint', .01)
for i in range(5):
    with c.push(R(0, 0, 72 * i + 18)): c.box(.30, .05, .035, .16, 0, .10, 'trim', .012); c.cyl(.03, .022, .30, .014, .032, 'sole', 14, rot=R(90)); c.cyl(.03, .022, .30, -.014, .032, 'sole', 14, rot=R(90)); c.cyl(.01, .05, .30, 0, .07, 'trim', 8)
c.pipe([(0, .15, .44), (0, .28, .47), (0, .30, .62), (0, .275, .80)], .02, 'trim', 10, .08)
with c.push(T(0, .262, .80) @ R(-6, 0, 0)): c.box(.44, .055, .48, 0, 0, 0, 'seat', .026, 4); c.box(.36, .03, .40, 0, .035, 0, 'joint', .012)
for s in (-1, 1): c.pipe([(s * .24, .05, .46), (s * .31, .05, .48), (s * .31, .05, .66)], .013, 'trim', 8, .04); c.box(.06, .27, .03, s * .31, 0, .675, 'joint', .012)
d = Mod('drone'); d.ball(.115, 0, 0, 0, 'shell', 28, 18); d.lathe([(.119, -.012), (.123, -.008), (.123, .008), (.119, .012)], mat='trim', n=32); d.cyl(.062, .05, 0, -.092, .012, 'trim', 26, rot=R(90), bevel=.008); d.cyl(.047, .012, 0, -.119, .012, 'glow', 26, rot=R(90))
for s in (-1, 1): d.cyl(.05, .055, s * .155, .01, .01, 'suit', 22, bevel=.01); d.cyl(.038, .06, s * .155, .01, .01, 'joint', 18); d.box(.06, .03, .02, s * .115, .01, .01, 'trim', .005); d.pipe([(s * .05, -.02, -.10), (s * .062, -.05, -.155), (s * .04, -.10, -.18)], .008, 'trim', 7, .02); d.box(.012, .035, .02, s * .036, -.112, -.186, 'strap', .004)
d.pipe([(0, .05, .10), (0, .07, .19)], .004, 'trim', 6); d.ball(.011, 0, .07, .195, 'glow', 10, 8)
b = Mod('bat'); b.lathe([(0, 0), (.026, 0), (.028, .008), (.020, .022), (.0145, .05), (.0145, .26), (.018, .38), (.028, .52), (.0335, .64), (.034, .78), (.030, .825), (.016, .842), (0, .845)], mat='wood', n=24); b.lathe([(.0155, .05), (.0170, .055), (.0170, .245), (.0155, .25)], mat='strap', n=20); b.lathe([(.0345, .66), (.0352, .663), (.0352, .69), (.0345, .693)], mat='trim', n=24)
g = Mod('blaster')    # points towards +y, grip at the origin
g.box(.045, .20, .075, 0, .06, .075, 'suit', .014, 3); g.cyl(.024, .20, 0, .22, .085, 'shell', 20, rot=R(90), bevel=.004); g.cyl(.030, .035, 0, .315, .085, 'suit', 22, rot=R(90), bevel=.005); g.cyl(.017, .006, 0, .333, .085, 'joint', 18, rot=R(90)); g.box(.036, .05, .12, 0, -.008, -.005, 'joint', .012, 3, rot=R(-14)); g.cyl(.046, .075, 0, .12, .055, 'shell', 24, rot=R(90), bevel=.008)
for i in range(6): a = i * math.pi / 3; g.cyl(.0095, .078, math.cos(a) * .029, .12, .055 + math.sin(a) * .029, 'dart', 10, rot=R(90))
g.box(.016, .06, .022, 0, -.02, .125, 'strap', .006); g.box(.012, .02, .018, 0, .29, .122, 'strap', .004); g.pipe([(0, .03, .035), (0, .055, .0), (0, .025, -.02)], .004, 'trim', 6, .015); g.box(.05, .05, .02, 0, .10, .118, 'trim', .006)
q = Mod('dart'); q.cyl(.0085, .062, 0, 0, 0, 'dart', 12, rot=R(90)); q.ball(.0105, 0, .033, 0, 'suit', 12, 8, (1, .8, 1))
sc.render.engine = 'CYCLES'; sc.cycles.samples = 48; w = bpy.data.worlds.new('w'); sc.world = w; w.light_settings.distance = .3
for i, k in enumerate((c, d, b, g, q)):
    o = k.build({}, lambda n: bpy.data.materials.get(n) or bpy.data.materials.new(n)); me = o.data; me.color_attributes.new('AO', 'BYTE_COLOR', 'CORNER'); me.color_attributes.active_color = me.color_attributes['AO']
    for x in bpy.data.objects: x.hide_render = x is not o; x.select_set(x is o)
    bpy.context.view_layer.objects.active = o; bpy.ops.object.bake(type='AO', target='VERTEX_COLORS'); print('PROP', k.name, 'tris', sum(len(p.vertices) - 2 for p in me.polygons))
for x in bpy.data.objects: x.hide_render = False; x.select_set(True)
bpy.ops.export_scene.gltf(filepath=os.path.join(OUT, 'props.glb'), export_format='GLB', use_selection=True, export_materials='EXPORT', export_image_format='NONE', export_vertex_color='ACTIVE', export_all_vertex_colors=False, export_animations=False); print('EXPORTED props')

"""Everything that lies on the game table. blender -b --factory-startup --python-exit-code 1 --python minis.py [-- names, parts of names, or 'join']"""
import bpy, sys, os, json, subprocess, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.dont_write_bytecode = True
import importlib, sculpt
ORDER = {}
for m in ('dice', 'heroes5e', 'folk', 'foes', 'foes2', 'beasts', 'creatures', 'party', 'scenery', 'costumes', 'bits'):
    if os.path.exists(os.path.join(HERE, m + '.py')): ORDER.update({k: (m, fn) for k, fn in importlib.import_module(m).MAKE.items()})
want = sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []; os.makedirs(os.path.join(HERE, 'cache'), exist_ok=True)
def make(names):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for n in names: f = ORDER[n][1](); f.more['group'] = ORDER[n][0]; f.finish(); sculpt.drop_unseen(os.path.join(HERE, 'cache', n + '.npz'))
def join():
    names = [n for n in ORDER if os.path.exists(os.path.join(HERE, 'cache', n + '.npz'))]; facts, size = sculpt.write_glb(os.path.join(HERE, 'tabletop.glb'), names); import listing; listing.write(facts); tris = sum(f['tris'] for f in facts.values()); print('JOINED', len(names), 'things', tris, 'triangles', round(size / 1e6, 2), 'MB; not made yet:', [n for n in ORDER if n not in names])
if want == ['join']: join()
elif want[:1] == ['trim']:
    if len(want) > 1: [sculpt.drop_unseen(os.path.join(HERE, 'cache', n + '.npz')) for n in want[1:]]
    else: names = list(ORDER); run = [subprocess.Popen([bpy.app.binary_path, '-b', '--factory-startup', '--python-exit-code', '1', '--python', os.path.abspath(__file__), '--', 'trim', *names[i::4]]) for i in range(4)]; sys.exit(1 if sum(p.wait() != 0 for p in run) else 0)
elif want: make([n for n in ORDER if any(w == n or (w.endswith('*') and n.startswith(w[:-1])) or w == ORDER[n][0] for w in want)])
else:                                                                # all of it: four at a time, then one file
    names = list(ORDER); packs = [names[i::4] for i in range(4)]; run = [subprocess.Popen([bpy.app.binary_path, '-b', '--factory-startup', '--python-exit-code', '1', '--python', os.path.abspath(__file__), '--', *p]) for p in packs if p]; bad = sum(p.wait() != 0 for p in run); join(); sys.exit(1 if bad else 0)

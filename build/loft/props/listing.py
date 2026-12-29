"""props.json: every thing in tabletop.glb, how big it is and what it is for."""
import json, os
HERE = os.path.dirname(os.path.abspath(__file__))
GROUPS = dict(dice='dice', heroes5e='hero', folk='folk', foes='foe', foes2='foe', beasts='foe', creatures='foe', party='hero', scenery='scenery', costumes='costume', bits='table')
BIG = {'sabre_tooth', 'winter_wolf', 'ogre', 'owlbear', 'young_dragon', 'giant_toad', 'remorhaz', 'griffon', 'giant_octopus', 'gelatinous_cube', 'shield_guardian', 'rug_of_smothering'}
ABOUT = dict(file='tabletop.glb', units='metres', up='+y', front='+z: a figure looks towards +z when it isn\'t turned', origin='on the table under the middle of the base; dice around their own middle', square=.0625,
    materials=dict(table_paint='matte, colours in the corners', table_metal='brass, steel and enamel, colours in the corners', table_glow='flames, eyes and gems: drawn without light, colours in the corners'),
    use="glb.scene.getObjectByName('goblin').clone(); a thing with two or three materials is a group with one mesh for each",
    looks='which figure stands for a creature of the rule book that has none under its own name; not in the list: the foe or friend token', squares='how many squares wide the base is: scale a figure by the size of the creature divided by this',
    costume='bone: hang it there; matrix: its place on that bone, 16 numbers, column by column',
    dice='q[number] turns the die so that this number is on top and can be read from +z; up[number] is the direction that has to point up, top[number] the upper edge of the figures, rest the height of the middle over the table. d4: the number at the top corner counts. d10 is numbered 0 to 9, 0 counts as 10; d100 is 00 to 90.')
def write(facts):
    items = {}
    for n, f in facts.items():
        lo, hi = f['lo'], f['hi']; d = dict(use=f['use'], kind=GROUPS[f['group']], size=[round(hi[0] - lo[0], 4), round(hi[2] - lo[2], 4), round(hi[1] - lo[1], 4)], tris=f['tris']); d.update(squares=2 if n in BIG else 1) if d['kind'] in ('hero', 'folk', 'foe') and n not in ('foe', 'friend') else None; d.update({k: v for k, v in f.items() if k not in ('name', 'use', 'group', 'tris', 'lo', 'hi')}); items[n] = d
    extra = json.load(open(os.path.join(HERE, 'extra.json'), encoding='utf-8')) if os.path.exists(os.path.join(HERE, 'extra.json')) else {}
    text = json.dumps(dict(about=ABOUT, **extra, items='@'), indent=1, ensure_ascii=False); rows = ',\n'.join('  ' + json.dumps(n) + ': ' + json.dumps(d, ensure_ascii=False, separators=(', ', ': ')) for n, d in items.items())
    open(os.path.join(HERE, 'props.json'), 'w', encoding='utf-8').write(text.replace('"@"', '{\n' + rows + '\n }'))

"""Check event pictures, the chronicle events and the origin records of the photographs."""
import glob, os, re, struct, sys

import chronicle

R = sys.argv[1] if len(sys.argv) > 1 else chronicle.ROOT + '/november_dawn'
errors = []


def read(path):
    with open(path, encoding='utf-8-sig') as f:
        return re.sub(r'#.*', '', f.read())


sprites = {}
for path in glob.glob(R + '/interface/*.gfx'):
    sprites.update(re.findall(r'name = "(GFX_nd_(?:news|report)_\w+)"\s+texturefile = "([^"]+)"', read(path)))
for name, texture in sprites.items():
    with open(f'{R}/{texture}', 'rb') as f:
        head = f.read(128)
    height, width = struct.unpack('<II', head[12:20])
    bits = struct.unpack('<I', head[88:92])[0]
    if head[:4] != b'DDS ' or (width, height) != chronicle.SIZES[name.split('_')[2]] or bits != 32:
        errors.append(f'{name}: {width}x{height}, {bits} bit')

events = {}
for path in glob.glob(R + '/events/*.txt'):
    for kind, body in re.findall(r'^(country|news)_event = \{\n(.*?)^\}', read(path), re.M | re.S):
        events[re.search(r'\bid = ([\w.]+)', body)[1]] = kind, body
used = set()
for name, (kind, body) in events.items():
    found = re.findall(r'^\tpicture = (\w+)', body, re.M)
    used.update(found)
    if len(found) > 1 or any(p not in sprites or f'_{"news" if kind == "news" else "report"}_' not in p for p in found):
        errors.append(f'{name}: picture {found}')
if used != set(sprites):
    errors.append(f'sprites without events: {set(sprites) - used}')

mine = {name for name in events if name.startswith('nd_chron.')}
rest = ''.join(read(p) for d in ('common', 'events') for p in glob.glob(f'{R}/{d}/**/*.txt', recursive=True))
fired = set(re.findall(r'_event = \{ id = (nd_chron\.\d+)', rest))
if mine != fired:
    errors.append(f'defined and fired events differ: {mine ^ fired}')
keys = set(re.findall(r'^ ([\w.]+):', read(R + '/localisation/russian/nd_chronicle_l_russian.yml'), re.M))
needed = {k for name in mine for k in re.findall(r'(?:title|desc|name) = (nd_chron\S+)', events[name][1])}
if keys != needed:
    errors.append(f'localisation: {keys ^ needed}')
focuses = set(re.findall(r'^\t\tid = (ND_RUS_\w+)', read(R + '/common/national_focus/nd_rus_focus.txt'), re.M))
for n, event in chronicle.EVENTS.items():
    errors += [f'{n}: no focus {f}' for f in re.findall(r'has_completed_focus = (\w+)', event[3]) if f not in focuses]
    errors += [f'{n}: flag {f} is never set' for f in re.findall(r'has_country_flag = (\w+)', event[3])
               if f'set_country_flag = {f}' not in rest]

table = chronicle.pictures()
files = {f for f in os.listdir(chronicle.DATA) if f != 'sources.csv'}
if files != {row['file'] for row in table.values()}:
    errors.append('data/chronicle and sources.csv differ')
for key, row in table.items():
    free = row['status'].startswith(('Public domain', 'No restrictions', 'No known restrictions'))
    if not free or not row['source'].startswith('https://') or not row['caption']:
        errors.append(f'{key}: origin or status is missing')
if set(table) != {name.split('_', 3)[3] for name in sprites}:
    errors.append(f'unused photographs: {set(table) - {name.split("_", 3)[3] for name in sprites}}')
print(len(mine), 'chronicle events,', len(sprites), 'pictures; errors:', errors)
if errors:
    sys.exit(1)

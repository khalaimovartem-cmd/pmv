"""Checks the built technologies: links, window, icons, texts, starting sets of every country."""
import collections
import glob
import os
import re
import struct
import sys

from neutrals import TEMPLATES as NEUTRAL_TEMPLATES
from oob import TEMPLATES
from tech import GAME
from tech_tree import FOLDERS, START, T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/november_dawn'
errors = []


def parse(path):
    text = re.sub(r'#[^\n]*', '', open(path, encoding='utf-8-sig').read())
    tokens = re.findall(r'"[^"]*"|[{}]|[<>=]+|[^\s{}<>="]+', text)
    position = 0

    def block(top=False):
        nonlocal position
        out = []
        while position < len(tokens) and tokens[position] != '}':
            key = tokens[position]
            position += 1
            if position < len(tokens) and tokens[position] in ('=', '<', '>'):
                position += 1
                if tokens[position] == '{':
                    position += 1
                    out.append((key, block()))
                else:
                    out.append((key, tokens[position].strip('"')))
                    position += 1
            else:
                out.append((key, None))
        if not top:
            if position >= len(tokens):
                errors.append(f'{path}: open brace')
            position += 1
        return out
    result = block(True)
    if position < len(tokens):
        errors.append(f'{path}: extra brace')
    return result


def get(block, key):
    return [v for k, v in block if k == key]


def first(block, key, default=None):
    return (get(block, key) or [default])[0]


def words(block):
    return [k for k, v in block or [] if v is None]


# ---- technologies
techs, seen = {}, collections.Counter()
for path in glob.glob(MOD + '/common/technologies/*.txt'):
    for key, body in first(parse(path), 'technologies'):
        techs[key] = body
        seen[key] += 1
errors += [f'technology twice: {k}' for k, n in seen.items() if n > 1]
own = {k: v for k, v in techs.items() if k in T}
if set(own) != set(T):
    errors.append('technologies missing in the build')
stubs = set(techs) - set(own)
if stubs != set(open(GAME + '/technology_ids.txt').read().split()):
    errors.append('stubs differ from the base game list')

# ---- equipment
equipment = {}
for path in glob.glob(MOD + '/common/units/equipment/*.txt'):
    for key, body in first(parse(path), 'equipments'):
        if key in equipment:
            errors.append(f'equipment twice: {key}')
        equipment[key] = body
        for item in first(body, 'resources', []):
            if item[0] not in ('steel', 'oil', 'rubber'):
                errors.append(f'{key} needs {item[0]}, the map has none')

# The game resolves an archetype and a parent while it reads: they must stand in an earlier file or above.
defined = {k: (f, 0) for k, f in (line.split() for line in open(GAME + '/equipment_archetypes.txt'))}
for path in glob.glob(MOD + '/common/units/equipment/*.txt'):
    for number, (key, _) in enumerate(first(parse(path), 'equipments')):
        defined[key] = (os.path.basename(path), number)
for key, body in equipment.items():
    for link in ('archetype', 'parent'):
        name = first(body, link)
        if name and name != 'gw_armored_car_equipment' and (name not in defined or defined[name] >= defined[key]):
            errors.append(f'{key}: {link} {name} is read later or missing')

categories = {w for w in words(first(parse(MOD + '/common/technology_tags/00_technology.txt'), 'technology_categories'))}
unlocked_equipment, unlocked_units = collections.defaultdict(list), collections.defaultdict(list)
parents = collections.defaultdict(set)
places = collections.defaultdict(list)
for key, body in own.items():
    for name in [w for b in get(body, 'enable_equipments') for w in words(b)]:
        unlocked_equipment[name].append(key)
        if name not in equipment and name != 'gw_armored_car_equipment':  # that one stays in the base game file
            errors.append(f'{key}: no equipment {name}')
    for name in [w for b in get(body, 'enable_subunits') for w in words(b)]:
        unlocked_units[name].append(key)
    for path in get(body, 'path'):
        parents[first(path, 'leads_to_tech')].add(key)
    for name, _ in first(body, 'dependencies', []):
        parents[key].add(name)
    for name in words(first(body, 'categories', [])):
        if name not in categories:
            errors.append(f'{key}: no category {name}')
    for folder in get(body, 'folder'):
        cell = first(folder, 'position')
        places[first(folder, 'name')].append((first(cell, 'x'), first(cell, 'y'), key))
    if not 1914 <= int(first(body, 'start_year')) <= 1922:
        errors.append(f'{key}: year')
for key, before in parents.items():
    for parent in before:
        if parent not in own or key not in own:
            errors.append(f'{parent} -> {key}: unknown technology')
        elif int(first(own[parent], 'start_year')) > int(first(own[key], 'start_year')):
            errors.append(f'{parent} -> {key}: later technology comes first')
for folder, cells in places.items():
    if len({c[:2] for c in cells}) != len(cells):
        errors.append(f'{folder}: two technologies in one cell')
nd_equipment = {k for k, b in equipment.items() if k.startswith('nd_') and not get(b, 'is_archetype')}
errors += [f'nobody unlocks {k}' for k in nd_equipment - set(unlocked_equipment)]

# ---- window: every line needs a grid with the name of its first technology in every folder
gui = parse(MOD + '/interface/countrytechtreeview.gui')
view = next(b for b in get(first(gui, 'guiTypes'), 'containerWindowType') if first(b, 'name') == 'countrytechtreeview')
boxes = {first(b, 'name'): b for b in get(view, 'containerWindowType')}
with_line = {first(p, 'leads_to_tech') for b in own.values() for p in get(b, 'path')}
for folder, cells in places.items():
    grids = {first(b, 'name') for b in get(boxes[folder], 'gridboxtype')}
    wanted = {f'{key}_tree' for *_, key in cells if key not in with_line}
    if grids != wanted:
        errors.append(f'{folder}: grids {grids ^ wanted}')
if set(places) != {g for games, *_ in FOLDERS.values() for g in games}:
    errors.append('folders')

# ---- icons and texts
sprites = {}
for block in first(parse(MOD + '/interface/nd_technologies.gfx'), 'spriteTypes'):
    sprites[first(block[1], 'name')] = first(block[1], 'texturefile') or first(block[1], 'textureFile')
texts = {}
for path in glob.glob(MOD + '/localisation/russian/**/*.yml', recursive=True):
    texts.update(re.findall(r'^ ([\w.]+): "(.*)"$', open(path, encoding='utf-8-sig').read(), re.M))
for key in list(own) + list(unlocked_equipment):
    file = sprites.get(f'GFX_{key}_medium')
    if not file:
        errors.append(f'{key}: no icon')
        continue
    height, width = struct.unpack('<II', open(f'{MOD}/{file}', 'rb').read(20)[12:20])
    want = (144, 50) if key in unlocked_equipment or get(own.get(key, []), 'enable_equipments') else (64, 64)
    if (width, height) != want:
        errors.append(f'{key}: icon {width}x{height}')
    errors += [f'{key}: no text {key + end}' for end in ('', '_desc') if not texts.get(key + end)]
for text in re.findall(r'text = "(ND_\w+)"', open(MOD + '/interface/countrytechtreeview.gui').read()):
    if text not in texts:
        errors.append(f'window: no text {text}')

# ---- own support companies: unlocked, named, with a counter, and their equipment is known by then
companies = dict(first(parse(MOD + '/common/units/nd_support_companies.txt'), 'sub_units'))
letters = [first(b, 'abbreviation') for b in companies.values()]
if len(set(letters)) != len(letters):
    errors.append('two companies share letters')
for key, body in companies.items():
    errors += [f'{key}: no text {key + end}' for end in ('', '_desc') if key + end not in texts]
    errors += [f'{key}: no counter {end}' for end in ('', '_white') if f'GFX_unit_{key}_icon_medium{end}' not in sprites]
    if not unlocked_units.get(key):
        errors.append(f'{key}: nobody unlocks it')
        continue
    year = min(int(first(own[k], 'start_year')) for k in unlocked_units[key])
    for need, _ in first(body, 'need'):
        models = [k for k, b in equipment.items() if first(b, 'archetype') == need and unlocked_equipment.get(k)]
        if not models or min(int(first(equipment[k], 'year')) for k in models) > year:
            errors.append(f'{key}: needs {need}, which comes later or never')
errors += [f'{k}: no such company' for k in unlocked_units if k.startswith('nd_') and k not in companies]

# ---- starting technologies against regiments, stockpiles and production lines
histories = {}
for path in glob.glob(MOD + '/history/countries/*.txt'):
    body = parse(path)
    tag = os.path.basename(path)[:3]
    if get(body, 'set_technology'):
        histories[tag] = body
if set(histories) != set(START):
    errors.append(f'countries without technologies: {set(START) ^ set(histories)}')
ALWAYS = {'cavalry', 'artillery', 'artillery_brigade'}  # active without a technology in the base game
for tag, body in histories.items():
    known = {k for k, _ in first(body, 'set_technology')}
    for key in known:
        if key not in own:
            errors.append(f'{tag}: {key} is not ours')
        elif int(first(own[key], 'start_year')) > 1914:
            errors.append(f'{tag}: {key} is from the future')
        errors += [f'{tag}: {key} without {p}' for p in parents[key] - known]
    things = {e for e, by in unlocked_equipment.items() if known & set(by)}
    units = {u for u, by in unlocked_units.items() if known & set(by)} | ALWAYS
    if tag in TEMPLATES or tag in NEUTRAL_TEMPLATES:
        for need in ('infantry_equipment_0', 'artillery_equipment_1', 'support_equipment_1'):
            if need not in things:
                errors.append(f'{tag}: regiments need {need}')
        if 'infantry' not in units:
            errors.append(f'{tag}: no infantry')
        for name, (_, _, _, support) in (TEMPLATES | NEUTRAL_TEMPLATES)[tag].items():
            errors += [f'{tag} {name}: {u} is not unlocked' for u in support if u not in units]
    stock = [first(b, 'type') for b in get(body, 'add_equipment_to_stockpile')]
    oob = f'{MOD}/history/units/ND_{tag}_1914.txt'
    if os.path.exists(oob):
        lines = get(first(parse(oob), 'instant_effect', []), 'add_equipment_production')
        stock += [first(first(line, 'equipment'), 'type') for line in lines]
    errors += [f'{tag}: {e} is not unlocked' for e in stock if e not in things]
    for effects in glob.glob(MOD + '/common/scripted_effects/*.txt'):
        for block in re.findall(r'\t' + tag + r' = \{ add_equipment_to_stockpile = \{ type = (\w+)', open(effects, encoding='utf-8').read()):
            if block not in things:
                errors.append(f'{tag}: {block} is not unlocked')

# ---- the rest of the mod: technology names and bonuses in focuses, events and decisions
covered = {c for b in own.values() for c in words(first(b, 'categories'))}
for path in glob.glob(MOD + '/**/*.txt', recursive=True):
    if '/technologies/' in path.replace(os.sep, '/') or '/map/' in path.replace(os.sep, '/'):
        continue
    text = open(path, encoding='utf-8-sig').read()
    for bonus in re.findall(r'add_tech_bonus = \{(.*?)\n\s*\}', text, re.S):
        for kind, name in re.findall(r'(category|technology) = (\w+)', bonus):
            if name not in (covered if kind == 'category' else own):
                errors.append(f'{os.path.basename(path)}: bonus for {name}, nothing to research')
    if os.path.basename(path) in ('nuclear_projects.txt', 'raid_categories.txt'):
        continue  # base game files, they may ask for technologies that are locked here
    for name in re.findall(r'has_tech = (\w+)', text):
        if name not in own:
            errors.append(f'{os.path.basename(path)}: has_tech {name}')
    for name in re.findall(r'\btype = (\w+_equipment_\w+)', text) if '/equipment/' not in path.replace(os.sep, '/') else ():
        if name not in unlocked_equipment:
            errors.append(f'{os.path.basename(path)}: {name} cannot be unlocked')

print(f'{len(own)} technologies, {len(stubs)} closed ones, {len(unlocked_equipment)} kinds of equipment, {len(histories)} countries')
if errors:
    sys.exit('errors:\n' + '\n'.join(sorted(set(errors))))
print('OK')

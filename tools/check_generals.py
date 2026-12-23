"""Checks data/nd_1914_generals.csv and that the mod contains exactly these people."""
import collections
import os
import re
import sys

import civil_war
import generals
import portraits
from build_map import CAPITALS
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/november_dawn'
# Vanilla trait ids, https://hoi4commands.com/trait
TRAITS = set('''brave brilliant_strategist career_officer cavalry_leader cavalry_officer engineer_officer
fortress_buster harsh_leader hill_fighter inflexible_strategist infantry_leader infantry_officer
irregulars_officer old_guard organizer politically_connected ranger swamp_fox trait_cautious
trait_engineer trait_mountaineer trait_reckless trickster war_hero winter_specialist'''.split())
OPPOSITE = [{'trait_cautious', 'trait_reckless'}, {'brilliant_strategist', 'inflexible_strategist'}]

errors = []
keys = collections.Counter(person['key'] for person in generals.PEOPLE)
errors += [f'{key} twice' for key, count in keys.items() if count > 1]
errors += [f'unknown country {person["tag"]}' for person in generals.PEOPLE if person['tag'] not in CAPITALS]
for tag in CAPITALS:
    roles = collections.Counter(person['role'] for person in generals.of(tag))
    if roles['lead'] != 1 or not roles['gen']:
        errors.append(f'{tag} {dict(roles)}')
for person in generals.PEOPLE:
    key, traits = person['key'], person['traits'].split()
    if person['role'] == 'lead':
        continue
    if person['role'] not in generals.ROLES:
        errors.append(f'{key} role')
        continue
    skill, values = int(person['skill']), [int(person[name]) for name in generals.SKILLS]
    # A commander of level n has about 3n + 1 points, as in the base game.
    if not 1 <= skill <= 5 or min(values) < 1 or abs(sum(values) - 3 * skill - 1) > 1:
        errors.append(f'{key} skill {skill} {values}')
    if set(traits) - TRAITS or len(traits) != len(set(traits)) or any(pair <= set(traits) for pair in OPPOSITE):
        errors.append(f'{key} traits {traits}')


def read(path):
    with open(f'{MOD}/{path}', encoding='utf-8-sig') as file:
        return file.read()


characters = read('common/characters/nd_1914_characters.txt') + read('common/characters/nd_rus_characters.txt')
# leaders who come with the events of a focus tree
trees = ''.join(read('common/characters/' + name) for name in sorted(os.listdir(MOD + '/common/characters')) if re.fullmatch(r'nd_(ger|aus|rom|bul|ita|civil_war)_characters\.txt', name))
blocks = dict(re.findall(r'^\t(ND_\w+) = \{\n(.*?)^\t\}', characters + trees, re.M | re.S))
names = dict(re.findall(r'^ (ND_\w+): "([^"]*)"', read('localisation/russian/nd_1914_l_russian.yml')
                        + read('localisation/russian/nd_rus_focus_l_russian.yml'), re.M))
histories = {name[:3]: read('history/countries/' + name) for name in os.listdir(MOD + '/history/countries')}
for person in generals.PEOPLE:
    key, block = person['key'], blocks.get(person['key'], '')
    if names.get(key) != person['name']:
        errors.append(f'{key} name')
    if histories[person['tag']].count(f'recruit_character = {key}\n') != 1:
        errors.append(f'{key} not recruited once')
    if person['role'] == 'lead':
        good = 'country_leader = {' in block
    else:
        role = generals.military_role(person)
        good = re.sub(r'\s+', ' ', role) in re.sub(r'\s+', ' ', block) and 'army = {' in block
    if not good:
        errors.append(f'{key} character')

# People of the civil war: a leader or a commander gets the role from an event, so here only the name and the recruiting.
new = read('localisation/russian/replace/nd_civil_war_countries_l_russian.yml')
for person in civil_war.PEOPLE:
    key = person['key']
    if key in keys or key not in blocks or f' {key}: "{person["name"]}"' not in new:
        errors.append(f'{key} character')
    if histories[person['tag']].count(f'recruit_character = {key}\n') != 1:
        errors.append(f'{key} not recruited once')

files = {name[:-4] for name in os.listdir(portraits.FOLDER) if name.endswith('.jpg')}
if files != set(portraits.SOURCES):
    errors.append(f'portraits without a source or file {files ^ set(portraits.SOURCES)}')
sprites = read('interface/nd_sprites.gfx')
for key, source in portraits.SOURCES.items():
    if key not in keys and key not in blocks:
        errors.append(f'{key} portrait of nobody')
    if not source['page'].startswith('https://') or not source['status']:
        errors.append(f'{key} portrait source')
    if f'large = {portraits.sprite(key)} ' not in blocks.get(key, ''):
        errors.append(f'{key} portrait not used')
    for size, shape in (('', portraits.LARGE), ('_small', portraits.SMALL)):
        texture = portraits.path(key, size)
        if f'"{texture}"' not in sprites or Image.open(f'{MOD}/{texture}').size != shape:
            errors.append(f'{key} {texture}')

# Commanders must cover every regiment of the three scenarios with half of the places left for growth.
cap = int(re.search(r'CORPS_COMMANDER_DIVISIONS_CAP = (\d+)', read('common/defines/nd_army_scale.lua'))[1])
units = {}
for year in (1914, 1916, 1917):
    count = units[year] = collections.Counter()
    for block in re.split(r'^(?=nd_\w+ = \{)', read(f'common/scripted_effects/nd_{year}_units.txt'), flags=re.M):
        # Reinforcements are written twice: for their state and for the fallback capital.
        copies = 2 if 'else = {' in block else 1
        for tag, number in re.findall(r'create_unit = \{.*?owner = (\w+).*?count = (\d+)', block):
            count[tag] += int(number) / copies
for tag in CAPITALS:
    corps = sum(person['role'] == 'gen' for person in generals.of(tag))
    peak = max(count[tag] for count in units.values())
    if peak:
        print(f'{tag} {peak:.0f} units, {-(-peak // cap):.0f} armies of {cap}, {corps} generals')
    if peak > corps * cap / 2:
        errors.append(f'{tag} too few generals for {peak:.0f} units')

print(len(portraits.SOURCES), 'portraits')
print(', '.join(f'{tag} {sum(p["role"] != "lead" for p in generals.of(tag))}' for tag in CAPITALS))
print(sum(p['role'] != 'lead' for p in generals.PEOPLE), 'commanders; errors:', errors)
sys.exit(bool(errors))

"""Check trenches, nuclear lockout, starting trains, resources and the coal balance of each country."""
import re
import sys
from collections import Counter
from pathlib import Path

from PIL import Image

import civil_war
from off_map import FACTORIES, RECRUITS, RESOURCES, spirit

ROOT = Path(__file__).resolve().parents[1]
MOD = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'november_dawn'


def read(path):
    return re.sub(r'#[^\n]*', '', (MOD / path).read_text(encoding='utf-8-sig'))


def block(text, name):
    start = re.search(rf'(?m)^\s*{name}\s*=\s*\{{', text).end()
    depth, i = 1, start
    while depth:
        depth += {'{': 1, '}': -1}.get(text[i], 0)
        i += 1
    return text[start:i-1]


def number(body, key):
    return float(re.search(rf'\b{key} = (-?[\d.]+)', body)[1])


buildings = read('common/buildings/00_buildings.txt')
projects = read('common/special_projects/projects/nuclear_projects.txt')
raids = read('common/raids/categories/raid_categories.txt')
for text in (buildings, projects, raids):
    assert text.count('{') == text.count('}')
penalty = number(read('common/defines/nd_trenches.lua'), r'BASE_FORT_PENALTY')
trench, fort = block(buildings, 'nd_trench'), block(buildings, 'bunker')
assert abs(penalty * number(trench, 'land_fort') + .05) < 1e-9
assert abs(penalty * number(fort, 'land_fort') + .15) < 1e-9
assert number(trench, 'base_cost') < number(fort, 'base_cost')
assert number(trench, 'per_level_extra_cost') < number(fort, 'per_level_extra_cost')
for name in ('nuclear_reactor', 'nuclear_reactor_heavy_water', 'commercial_nuclear_reactor', 'nuclear_facility'):
    body = block(buildings, name)
    assert body.count('is_buildable = no') == body.count('only_display_if_exists = yes') == 1, name
assert len(re.findall(r'allowed = \{\s*always = no\s*\}', projects)) == len(re.findall(r'(?m)^sp_\w+ = \{', projects)) == 6
assert 'visible = { always = no }' in block(raids, 'nuclear_raids')

frames = int(re.search(r'building_icon_strip\.dds"\s*noOfFrames = (\d+)', read('interface/countrystateview.gfx'))[1])
with Image.open(MOD / 'gfx/interface/buildings/building_icon_strip.dds') as strip:
    assert strip.width == frames * strip.height
assert max(map(int, re.findall(r'icon_frame = (\d+)', buildings))) == frames
names = read('localisation/russian/nd_buildings_l_russian.yml')
assert all(f' {key}: ' in names for key in ('nd_trench', 'nd_trench_plural', 'nd_trench_desc'))

supply, factories = {}, Counter()
for path in (MOD / 'history/states').glob('*.txt'):
    text = read(path.relative_to(MOD))
    owner = re.search(r'owner = (\w+)', text)[1]
    supply.setdefault(owner, Counter())
    if 'resources = {' in text:
        for kind, amount in re.findall(r'(\w+) = (\d+)', block(text, 'resources')):
            assert kind in ('steel', 'coal', 'oil'), kind
            supply[owner][kind] += int(amount)
    factories[owner] += sum(map(int, re.findall(r'(?:arms_factory|industrial_complex) = (\d+)', text)))

# Lands beyond the map: the spirit gives resources, the setup adds factories without a state.
ideas, setup = read('common/ideas/nd_off_map_ideas.txt'), read('common/scripted_effects/nd_off_map_effects.txt')
assert 'nd_off_map_setup = yes' in read('common/scripted_effects/nd_1914_effects.txt')
names = read('localisation/russian/nd_off_map_l_russian.yml')
for tag, extra in RESOURCES.items():
    body, start = block(ideas, spirit(tag)), block(setup, tag)
    assert {k: int(n) for k, n in re.findall(r'country_resource_(\w+) = (\d+)', body)} == extra
    assert ('weekly_manpower' in body) == (tag in RECRUITS)
    assert f'add_ideas = {spirit(tag)}' in start and f' {spirit(tag)}_desc: ' in names
    built = re.findall(r'add_offsite_building = \{ type = (\w+) level = (\d+) \}', start)
    assert sorted(built) == sorted((k, str(FACTORIES[tag])) for k in ('arms_factory', 'industrial_complex') if tag in FACTORIES)
    supply[tag].update(extra)
    factories[tag] += sum(int(n) for _, n in built)
assert factories['GER'] > factories['AUS']

trains = {}
for path in (MOD / 'history/countries').glob('*.txt'):
    text = read(path.relative_to(MOD))
    tag = path.name[:3]
    if tag in civil_war.COUNTRIES:  # they have no states at the start of a game
        continue
    assert text.index('nd_trains_1914 = 1') < text.index('type = train_equipment_1')
    trains[tag] = int(re.search(r'type = train_equipment_1 amount = (\d+)', text)[1])
assert trains.keys() == supply.keys() and min(trains.values()) > 0
for tag in sorted(supply, key=lambda t: -factories[t]):
    # NProduction in the base game: energy per factory grows with their number, one coal gives 9.
    n = factories[tag]
    coal = max(0, n * min(6.6, .25 + .0225*n) - 10) / 9
    print(f'{tag}: {n} factories, needs {coal:.0f} coal, trains {trains[tag]},', dict(supply[tag]))
    # Half of the output may go to the market under the default trade law.
    assert supply[tag]['coal'] / 2 >= coal, tag
print('OK')

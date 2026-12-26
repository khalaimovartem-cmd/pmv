"""Checks data/nd_1914_advisors.csv and what build.py made of it."""
import os
import re
import sys

import advisors
from build_map import CAPITALS
from PIL import Image

MOD = sys.argv[1] if len(sys.argv) > 1 else os.path.dirname(advisors.DATA) + '/november_dawn'
# Modifier names of the base game, https://hoi4.paradoxwikis.com/List_of_modifiers
MODIFIERS = set('''conscription_factor consumer_goods_factor drift_defence_factor industrial_capacity_factory
local_resources_factor political_power_factor production_factory_max_efficiency_factor
production_speed_arms_factory_factor production_speed_buildings_factor production_speed_infrastructure_factor
production_speed_rail_way_factor stability_factor trade_opinion_factor war_support_factor'''.split())


def read(path):
    with open(f'{MOD}/{path}', encoding='utf-8-sig') as file:
        return file.read()


errors = []
keys = [person['key'] for person in advisors.PEOPLE]
errors += [f'{key} twice' for key in set(keys) if keys.count(key) > 1]
errors += [f'{tag} has no advisors' for tag in CAPITALS if not advisors.of(tag)]
characters = read('common/characters/nd_advisors.txt')
traits = read('common/country_leader/nd_advisor_traits.txt')
words = read('localisation/russian/nd_advisors_l_russian.yml')
sprites = read('interface/nd_advisors.gfx')
focuses = ''.join(read('common/national_focus/' + name) for name in os.listdir(MOD + '/common/national_focus'))
histories = {name[:3]: read('history/countries/' + name) for name in os.listdir(MOD + '/history/countries')}
for person in advisors.PEOPLE:
    key = person['key']
    if set(name for name, _ in advisors.modifiers(person)) - MODIFIERS:
        errors.append(f'{key} modifiers')
    if any(abs(float(value)) > .3 for _, value in advisors.modifiers(person)) or not 25 <= int(person['cost']) <= 250:
        errors.append(f'{key} values')
    if advisors.character(person) not in characters or advisors.trait(person) not in traits:
        errors.append(f'{key} not in the mod')
    for tag, history in histories.items():
        if history.count(f'recruit_character = ND_adv_{key}\n') != (tag == person['tag']):
            errors.append(f'{key} recruited wrongly by {tag}')
    for word in (f'ND_adv_{key}', f'nd_adv_{key}', f'nd_adv_{key}_desc', f'nd_adv_{key}_idea'):
        if f' {word}: "' not in words:
            errors.append(f'{word} has no text')
    if f'"{advisors.sprite(key)}"' not in sprites:
        errors.append(f'{key} sprite')
    for focus in re.findall(r'has_completed_focus = (\w+)', person['available']):
        if f'id = {focus}\n' not in focuses:
            errors.append(f'{key} focus {focus}')
for texture in re.findall(r'texturefile = "([^"]+)"', sprites):
    if Image.open(f'{MOD}/{texture}').size != advisors.SIZE:
        errors.append(texture)
photos = {name[:-4] for name in os.listdir(advisors.FOLDER) if name.endswith('.jpg')}
if photos != set(advisors.SOURCES) or photos - set(keys):
    errors.append(f'photographs {photos ^ set(advisors.SOURCES)}')
print(', '.join(f'{tag} {len(advisors.of(tag))}' for tag in CAPITALS))
print(len(keys), 'advisors,', len(photos), 'photographs; errors:', errors)
sys.exit(bool(errors))

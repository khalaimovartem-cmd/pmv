"""Checks the commander abilities: names, technologies, equipment, pictures and texts exist.

python tools/check_abilities.py [mod folder]
"""
import os
import re
import sys

from PIL import Image

from abilities import ABILITIES, FOLDER

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/november_dawn'
# Names from documentation/modifiers_documentation.md of game 1.20.
MODIFIERS = {'offence', 'breakthrough_factor', 'str_damage_multiplier', 'army_artillery_attack_factor', 'fortification_damage',
             'supply_consumption_factor', 'org_loss_when_moving', 'land_night_attack', 'recon_factor', 'dont_lose_dig_in_on_attack',
             'modifier_army_sub_unit_cavalry_speed_factor', 'cavalry_attack_factor', 'army_retreat_speed_factor', 'casualty_trickleback'}
errors = []


def read(path):
    return open(f'{MOD}/{path}', encoding='utf-8-sig').read()


def folder(path):
    return '\n'.join(read(f'{path}/{n}') for n in sorted(os.listdir(f'{MOD}/{path}')) if n.endswith('.txt'))


text = read('common/abilities/nd_leader_abilities.txt')
gfx = read('interface/nd_abilities.gfx')
keys = re.findall(r'^ (\w+): "[^"]+"$', read('localisation/russian/nd_abilities_l_russian.yml'), re.M)
techs, equipment = folder('common/technologies'), folder('common/units/equipment')
for name, body in (('abilities', text), ('gfx', gfx)):
    if body.count('{') != body.count('}'):
        errors.append(f'{name}: braces')
if re.findall(r'^\t(\w+) = \{', text, re.M) != list(ABILITIES):
    errors.append('list of abilities')
for tech in re.findall(r'has_tech = (\w+)', text):
    if not re.search(rf'^\t{tech} = \{{', techs, re.M):
        errors.append(f'no technology {tech}')
for kind in re.findall(r'has_equipment = \{ (\w+)', text) + re.findall(r'type = (nd_\w+)', text):
    if not re.search(rf'^\t{kind} = \{{', equipment, re.M):
        errors.append(f'no equipment {kind}')
for key in re.findall(r'\t(?:name|desc) = (\w+)', text):
    if key not in keys:
        errors.append(f'no text {key}')
for key, a in ABILITIES.items():
    if set(a['modifiers']) - MODIFIERS:
        errors.append(f'{key}: modifiers {set(a["modifiers"]) - MODIFIERS}')
    for name in (f'GFX_ability_{key}', f'GFX_ability_{key}_animated'):
        if f'"{name}"' not in gfx:
            errors.append(f'no sprite {name}')
    if Image.open(f'{MOD}/{FOLDER}/{key}.dds').size != (33, 33):
        errors.append(f'{key}: icon size')
print('\n'.join(errors) or f'{len(ABILITIES)} abilities, no errors')
sys.exit(bool(errors))

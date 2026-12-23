"""Check the source tables of the Western Front: armies, commanders, portraits and event pictures."""
import os
import re
import sys
from collections import Counter

from PIL import Image

import portraits
import west_oob

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SKILLS = ('attack', 'defense', 'planning', 'logistics')
# The same list as in check_generals.py, which cannot be imported: it runs its checks on import.
with open(ROOT + '/tools/check_generals.py', encoding='utf-8') as file:
    TRAITS = set(re.search(r"TRAITS = set\('''(.*?)'''", file.read(), re.S)[1].split())
OPPOSITE = [{'trait_cautious', 'trait_reckless'}, {'brilliant_strategist', 'inflexible_strategist'}]
CAP = 36  # divisions of one general, tools/build.py writes it for the Eastern Front

errors = west_oob.check()
people = west_oob.table('nd_1914_generals.csv')
errors += [f'{key} twice' for key, count in Counter(p['key'] for p in people).items() if count > 1]
for tag in {p['tag'] for p in people}:
    if sum(p['tag'] == tag and p['role'] == 'lead' for p in people) != 1:
        errors.append(f'{tag}: head of state')
for person in people:
    if person['role'] == 'lead':
        continue
    skill, traits = int(person['skill']), set(person['traits'].split())
    values = [int(person[name]) for name in SKILLS]
    if person['role'] not in ('fm', 'gen') or not 1 <= skill <= 5 or min(values) < 1 or abs(sum(values) - 3 * skill - 1) > 1:
        errors.append(f'{person["key"]}: role or skills')
    if traits - TRAITS or any(pair <= traits for pair in OPPOSITE):
        errors.append(f'{person["key"]}: traits')
units = Counter(unit['tag'] for unit in west_oob.units())
for tag, count in units.items():
    generals = sum(p['tag'] == tag and p['role'] == 'gen' for p in people)
    # Countries at war need half of the places free for growth.
    if count > generals * CAP / (1 if tag in ('HOL', 'SWI') else 2):
        errors.append(f'{tag}: {generals} generals for {count} units')

keys = {p['key'] for p in people} | {'ND_clemenceau', 'ND_lloyd_george'}  # these two come with the focus trees
found = set()
for kind, column in (('portraits', 'key'), ('chronicle', 'file')):
    folder = f'{west_oob.DATA}/{kind}'
    rows = west_oob.table(f'{kind}/sources.csv')
    named = {row[column] + ('.jpg' if kind == 'portraits' else '') for row in rows}
    if named != {name for name in os.listdir(folder) if name != 'sources.csv'}:
        errors.append(f'{kind}: files and sources.csv differ')
    for row in rows:
        free = row['status'].startswith(('Public domain', 'No restrictions', 'No known restrictions'))
        if not free or not row['page' if kind == 'portraits' else 'source'].startswith('https://'):
            errors.append(f'{row["key"]}: source')
    if kind == 'portraits':
        found = {row['key'] for row in rows}
        errors += [f'{key}: portrait of nobody' for key in found - keys]
        errors += [f'{key}: portrait size' for key in found if Image.open(f'{folder}/{key}.jpg').size != (416, 560)]
    else:
        print(len(rows), 'event pictures')
missing = sorted(keys - found - set(portraits.SOURCES))
print(len(people), 'people,', len(keys) - len(missing), 'with a portrait; without:', ', '.join(missing))
print('errors:', errors)
sys.exit(bool(errors))

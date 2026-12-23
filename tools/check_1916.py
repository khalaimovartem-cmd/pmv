"""The second scenario: states, regiments, technologies, stocks and dated events. The focus trees are
compared with the historical course by check_conditions.py and check_trees.py."""
import datetime
import glob
import os
import re
import sys
from collections import Counter

import scenario_1916 as s
from tech_tree import START, T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = (sys.argv[1] if len(sys.argv) > 1 else ROOT + '/november_dawn') + '/'
errors = []


def read(path):
    with open(MOD + path, encoding='utf-8-sig') as source:
        return source.read()


def get(block, key, default=None):
    return next((v for k, _, v in block if k == key), default)


def every(block, key):
    return [v for k, _, v in block if k == key]


# ---- who owns and who holds every province on 1 January 1916
owner, holder, place = {}, {}, {}
for path in glob.glob(MOD + 'history/states/*.txt'):
    state = get(s.parse(read(os.path.relpath(path, MOD))), 'state')
    sid, history = get(state, 'id'), get(state, 'history')
    provinces = [k for k, _, _ in get(state, 'provinces')]
    dated = get(history, s.HISTORY, [])
    master = get(dated, 'owner', get(history, 'owner'))
    owner[sid] = master
    for p in provinces:
        place[p], holder[p] = sid, get(dated, 'controller', master)
    for tag, _, body in dated:
        if tag in s.ENEMY:
            for p in every(body, 'set_province_controller'):
                if place.get(p) != sid:
                    errors.append(f'state {sid}: province {p} is not here')
                holder[p] = tag
for sid, tag in owner.items():
    if tag not in s.ENEMY and any(holder[p] != tag for p in holder if place[p] == sid):
        errors.append(f'state {sid} of a neutral country is occupied')
occupied = Counter(holder[p] for p in holder if holder[p] != owner[place[p]])

# ---- regiments
script = read('common/scripted_effects/nd_1916_units.txt')
units = re.findall(r'^\t(\d+) = \{.*?create_unit = \{ division = "(?:name = \\"([^"\\]+)\\" )?division_template = \\"([^"\\]+)\\".*?owner = (\w+) '
                   r'prioritize_location = (\d+)', script, re.M)
if len(units) != script.count('create_unit = {'):
    errors.append('a regiment that the script cannot read')
for sid, name, template, tag, p in units:
    friends = {tag} | {t for t in s.ENEMY if tag in s.ENEMY and t not in s.ENEMY[tag]}  # a neutral stays at home
    if place.get(p) != sid:
        errors.append(f'{tag} {name or template}: province {p} is not in state {sid}')
    if holder.get(p) not in friends:
        errors.append(f'{tag} {name or template}: province {p} belongs to {holder.get(p)}')
for (tag, name), n in Counter((u[3], u[1]) for u in units if u[1]).items():
    if n > 1:
        errors.append(f'{tag}: {name} stands on the map {n} times')
crowd = Counter((u[3], u[4]) for u in units).most_common(1)[0]

# ---- wars stand in the history of Russia, otherwise the game gives the occupied states back
effects = {k: v for path in glob.glob(MOD + 'common/scripted_effects/*.txt') for k, _, v in s.parse(read(os.path.relpath(path, MOD)))}


def wars(block):
    found = set()
    for item in every(block, 'if'):
        found |= wars(item) | {(tag, get(war, 'target')) for tag, _, body in item if tag in s.ENEMY for war in every(body, 'declare_war_on')}
    return found


dated = get(s.parse(read('history/countries/' + next(n for n in os.listdir(MOD + 'history/countries') if n.startswith('SOV')))), s.HISTORY)
for name, block in (('history of Russia', dated), ('nd_1916_wars', effects['nd_1916_wars'])):
    if wars(block) != {(a, b) for a in s.CENTRAL for b in s.ENTENTE}:
        errors.append(f'{name}: wars {wars(block)}')
# The spare effect works with whole states. 0.9.3 froze at the start with hundreds of provinces here.
result = {sid: tag for sid, tag in owner.items()}
for item in every(effects['nd_1916_control'], 'if'):
    for tag, _, body in item:
        if tag in s.ENEMY:
            result[get(body, 'set_state_controller')] = tag
for sid, tag in result.items():
    dated_holder = Counter(holder[p] for p in holder if place[p] == sid)
    if tag not in dated_holder:
        errors.append(f'nd_1916_control: state {sid} goes to {tag}')
if 'set_province_controller' in read('common/scripted_effects/nd_1916_effects.txt'):
    errors.append('set_province_controller in the effects of 1916')
steps = [k for k, _, _ in get(effects['nd_setup_1916'], 'if')]
if not steps.index('nd_1916_wars') < steps.index('nd_1916_units'):
    errors.append('wars, units: wrong order')


# create_unit works only in a state: a number, capital_scope or a loop over states
def scopes(block, here, path):
    for key, _, value in block:
        if key == 'create_unit' and not here:
            errors.append(f'{path}: create_unit outside a state')
        if isinstance(value, list):
            inside = key.isdigit() or key == 'capital_scope' or key.endswith('_state')
            scopes(value, inside or here and not re.fullmatch('[A-Z]{3}|ROOT|FROM|PREV|overlord', key), path)


for folder in ('common', 'events'):
    for path in glob.glob(f'{MOD}{folder}/**/*.txt', recursive=True):
        if 'create_unit' in (text := read(os.path.relpath(path, MOD))):
            scopes(s.parse(text), False, os.path.basename(path))

# ---- countries
for path in glob.glob(MOD + 'history/countries/*.txt'):
    tag, body = os.path.basename(path)[:3], s.parse(read(os.path.relpath(path, MOD)))
    dated = get(body, s.HISTORY, [])
    known = {k for k, _, _ in get(body, 'set_technology', [])} | {k for k, _, _ in get(dated, 'set_technology', [])}
    if tag in START:
        for k in known:
            errors += [f'{tag}: {k} without {need}' for need in T[k]['after'] + T[k]['needs'] if need not in known]
            if T[k]['year'] > 1915:
                errors.append(f'{tag}: {k} is from the future')
    if oob := get(dated, 'set_oob'):
        if not os.path.exists(f'{MOD}history/units/{oob[1:-1]}.txt'):
            errors.append(f'no file {oob}')
    stock = Counter()
    for block in (body, dated):
        for item in every(block, 'add_equipment_to_stockpile'):
            stock[get(item, 'type')] += int(get(item, 'amount'))
    errors += [f'{tag}: {n} of {kind} in stock' for kind, n in stock.items() if n < 0]

# ---- events: everything dated is still ahead, nothing is lost


def schedule(name):
    found = {}

    def walk(block):
        for key, _, value in block:
            if key == 'country_event':
                found[get(value, 'id')] = int(get(value, 'days', 0))
            elif isinstance(value, list):
                walk(value)
    walk(effects[name])
    return found


for old, new in (('nd_1914_schedule', 'nd_1916_schedule'), ('nd_rus_schedule_1914', 'nd_rus_schedule_1916'),
                 ('nd_chronicle_schedule', 'nd_chronicle_schedule_1916')):
    begin = datetime.date(1914, 8, 6)
    passed = (s.START_DATE - begin).days
    ahead = {k: d - passed for k, d in schedule(old).items() if d >= passed}
    if ahead != schedule(new):
        errors.append(f'{new}: {ahead} expected')
if max(schedule('nd_1914_neutrals_schedule').values()) >= passed:
    errors.append('a neutral enters after 1 January 1916, add its event')

texts = read('localisation/russian/nd_1916_l_russian.yml')
errors += [f'no text {k}' for k in re.findall(r'\bND_1916_\w+|ND_BOOKMARK_1916_\w+', read('common/bookmarks/nd_1916_january.txt')) if f' {k}:' not in texts]

print('occupied provinces', dict(occupied))
print('regiments', dict(Counter(u[3] for u in units)), 'largest stack', crowd)
print('errors:', errors)
sys.exit(bool(errors))

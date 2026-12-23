"""The third scenario: states, regiments, technologies, wars, dated events, and the civil war that follows October 1917.

The start is compared with the files, the trees with the historical course (check_conditions.py, check_trees.py).
Here simulator.py plays Russia, the Whites, Ukraine and the Central Powers together until the end of 1921.
"""
import csv
import datetime
import glob
import os
import re
import sys
from collections import Counter

import civil_war
import portraits
import scenario_1916 as base
import scenario_1917 as s
from tech_tree import START, T

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if len(sys.argv) < 2:
    sys.argv.append(ROOT + '/november_dawn')
MOD = sys.argv[1] + '/'
errors = []


def read(path):
    with open(MOD + path, encoding='utf-8-sig') as source:
        return source.read()


def get(block, key, default=None):
    return next((v for k, _, v in block if k == key), default)


def every(block, key):
    return [v for k, _, v in block if k == key]


# ---- who owns and who holds every province on 1 March 1917: the dated blocks add up
owner, holder, place, centre = {}, {}, {}, {}
for path in glob.glob(MOD + 'history/states/*.txt'):
    state = get(base.parse(read(os.path.relpath(path, MOD))), 'state')
    sid, history = get(state, 'id'), get(state, 'history')
    provinces = [k for k, _, _ in get(state, 'provinces')]
    owner[sid] = get(history, 'owner')
    centre[sid] = max((v for v in every(history, 'victory_points')), key=lambda v: int(v[1][0]))[0][0]
    place |= {p: sid for p in provinces}
    holder |= {p: owner[sid] for p in provinces}
    blocks = [v for k, _, v in history if re.fullmatch(r'\d+\.\d+\.\d+', k)]
    if len(blocks) > 2:
        errors.append(f'state {sid}: {len(blocks)} dated blocks')
    for dated in blocks:
        owner[sid] = get(dated, 'owner', owner[sid])
        if master := get(dated, 'controller', get(dated, 'owner')):
            holder |= {p: master for p in provinces}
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
CITY = {n: str(i) for n, i in civil_war.CITIES.items()}
for names, tag in (('Рига Двинск Минск Тарнополь Черновицы Яссы', 'ER'), ('Митава Вильно Барановичи Ковель Львов Бухарест Констанца Белград', 'CB'), ('Гориция', 'I')):
    side = {'ER': {'SOV', 'ROM'}, 'CB': {'GER', 'AUS', 'BUL'}, 'I': {'ITA'}}[tag]
    for name in names.split():
        if holder[centre[CITY[name]]] not in side:
            errors.append(f'{name} is held by {holder[centre[CITY[name]]]}')

# ---- regiments
script = read('common/scripted_effects/nd_1917_units.txt')
units = re.findall(r'^\t(\d+) = \{.*?create_unit = \{ division = "(?:name = \\"([^"\\]+)\\" )?division_template = \\"([^"\\]+)\\".*?owner = (\w+) '
                   r'prioritize_location = (\d+)', script, re.M)
if len(units) != script.count('create_unit = {'):
    errors.append('a regiment that the script cannot read')
for sid, name, template, tag, p in units:
    friends = {tag} | {t for t in s.ENEMY if tag in s.ENEMY and t not in s.ENEMY[tag]}
    if place.get(p) != sid:
        errors.append(f'{tag} {name or template}: province {p} is not in state {sid}')
    if holder.get(p) not in friends:
        errors.append(f'{tag} {name or template}: province {p} belongs to {holder.get(p)}')
for (tag, name), n in Counter((u[3], u[1]) for u in units if u[1]).items():
    if n > 1:
        errors.append(f'{tag}: {name} stands on the map {n} times')
crowd = Counter((u[3], u[4]) for u in units).most_common(1)[0]

# ---- wars stand in the history of Russia, each scenario has its own block and only one of them works
effects = {k: v for path in glob.glob(MOD + 'common/scripted_effects/*.txt') for k, _, v in base.parse(read(os.path.relpath(path, MOD)))}


def wars(block):
    found = set()
    for item in every(block, 'if'):
        found |= wars(item) | {(tag, get(war, 'target')) for tag, _, body in item if tag in s.ENEMY for war in every(body, 'declare_war_on')}
    return found


russia = base.parse(read('history/countries/' + next(n for n in os.listdir(MOD + 'history/countries') if n.startswith('SOV'))))
for name, block in (('history of Russia', get(russia, s.HISTORY)), ('nd_1917_wars', effects['nd_1917_wars'])):
    if wars(block) != {(a, b) for a in s.CENTRAL for b in s.ENTENTE}:
        errors.append(f'{name}: wars {wars(block)}')
early = get(russia, base.HISTORY)
if any(k in ('create_faction_from_template', 'GER', 'declare_war_on') for k, _, _ in early) or get(get(get(early, 'if'), 'limit'), 'has_start_date') != '1917.1.1':
    errors.append('the wars of 1916 are not limited to the scenario of 1916')
if 'set_province_controller' in read('common/scripted_effects/nd_1917_effects.txt'):
    errors.append('set_province_controller in the effects of 1917, 0.9.3 froze because of it')
steps = [k for k, _, _ in get(effects['nd_setup_1917'], 'if')]
if not steps.index('nd_1917_wars') < steps.index('nd_1917_units'):
    errors.append('wars, units: wrong order')
startup = read('common/on_actions/nd_on_actions.txt')
if [startup.count(f'nd_setup_{y} = yes') for y in (1914, 1916, 1917)] != [1, 1, 1]:
    errors.append('on_startup does not call every scenario once')

# ---- countries
for path in glob.glob(MOD + 'history/countries/*.txt'):
    tag, body = os.path.basename(path)[:3], base.parse(read(os.path.relpath(path, MOD)))
    blocks = [body, *(get(body, day, []) for day in (base.HISTORY, s.HISTORY))]
    known = [k for b in blocks for t in every(b, 'set_technology') for k, _, _ in t]
    for k in known if tag in START else ():
        errors += [f'{tag}: {k} without {need}' for need in T[k]['after'] + T[k]['needs'] if need not in known]
        if T[k]['year'] > 1916:
            errors.append(f'{tag}: {k} is from the future')
    if len(set(known)) != len(known):
        errors.append(f'{tag}: a technology is given twice')
    if (oob := get(blocks[2], 'set_oob')) and not os.path.exists(f'{MOD}history/units/{oob[1:-1]}.txt'):
        errors.append(f'no file {oob}')
    stock = Counter()
    for block in blocks:
        for item in every(block, 'add_equipment_to_stockpile'):
            stock[get(item, 'type')] += int(get(item, 'amount'))
    errors += [f'{tag}: {n} of {kind} in stock' for kind, n in stock.items() if n < 0]


# ---- dated events: what is ahead stays, what is over does not come again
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


passed = (s.START_DATE - datetime.date(1914, 8, 6)).days
for old, new in (('nd_1914_schedule', 'nd_1917_schedule'), ('nd_rus_schedule_1914', 'nd_rus_schedule_1917'), ('nd_chronicle_schedule', 'nd_chronicle_schedule_1917')):
    ahead = {k: d - passed for k, d in schedule(old).items() if d >= passed}
    if ahead != schedule(new):
        errors.append(f'{new}: {ahead} expected')
texts = ''.join(read(os.path.relpath(p, MOD)) for p in glob.glob(MOD + 'localisation/russian/**/*.yml', recursive=True))
errors += [f'no text {k}' for k in re.findall(r'\bND_1917_\w+|ND_BOOKMARK_1917_\w+', read('common/bookmarks/nd_1917_february.txt')) if f' {k}:' not in texts]

# ---- people: everybody has a photograph
for p in [r['key'] for r in civil_war.PEOPLE] + ['ND_lenin', 'ND_kerensky', 'ND_lvov']:
    if p not in portraits.SOURCES:
        errors.append(f'{p}: no photograph')
    if f' {p}:' not in texts:
        errors.append(f'{p}: no name')
roles = Counter((r['tag'], 'lead' if r['role'] == 'lead' else 'gen') for r in civil_war.PEOPLE)
for tag in civil_war.COUNTRIES:
    if not roles[tag, 'lead'] or not roles[tag, 'gen']:
        errors.append(f'{tag}: no leader or no general')

# ================================================================ the course after March 1917
from simulator import D, EFFECT, EVENT, FOCUS, HISTORY, LOW, START, START_1917, World  # noqa: E402  reads the mod again, so it comes last

ALL = ('SOV', 'GER', 'AUS', 'ROM', 'BUL', 'ITA', 'WRS', 'UKR')
names = lambda text: text.split(', ')
AHEAD = [x for x in HISTORY if x[0] > START_1917 and x[1] not in ('flag', 'peace', 'SER', 'ITA', 'free')]
FAUST = [(D(1918, 2, 25), 'GER', names('Двинск, Минск, Ревель, Юрьев, Псков'))]
REDS = AHEAD + FAUST + [
    (D(1919, 2, 5), 'SOV', names('Киев, Полтава, Екатеринослав')), (D(1919, 6, 25), 'WRS', names('Харьков, Бахмут, Екатеринослав')), (D(1919, 10, 13), 'WRS', names('Курск, Орёл')),
    (D(1919, 12, 1), 'SOV', names('Курск, Орёл, Харьков')), (D(1920, 1, 8), 'SOV', names('Екатеринослав, Бахмут, Юзовка')), (D(1920, 2, 1), 'SOV', names('Винница')),
    (D(1920, 11, 14), 'SOV', names('Мариуполь, Севастополь, Симферополь, Керчь'))]
WHITES = AHEAD + FAUST + [(D(1919, 6, 25), 'WRS', names('Харьков, Бахмут, Курск')), (D(1919, 10, 20), 'WRS', names('Орёл, Тула')), (D(1919, 11, 20), 'WRS', names('Москва, Санкт-Петербург'))]
UNITED = AHEAD + [(D(1919, 3, 1), 'UKR', names('Юзовка, Мариуполь'))]  # Ukraine holds out
COURSE = {'the Reds win': REDS, 'the Whites win': WHITES, 'Ukraine holds out': UNITED}
reached, seen = {t: set() for t in ALL}, set()
for name, course in COURSE.items():
    course = [(d, tag, [n for n in cities if n in CITY] if isinstance(cities, list) else cities) for d, tag, cities in course]
    w = World(course, start=START_1917, tags=ALL).play(D(1921, 12, 31))
    dates = {e: d for d, e in reversed(w.log)}
    seen |= set(dates)
    for t in ALL:
        reached[t] |= set(w.done[t])
    print(f'\n{name}: ' + ', '.join(f'{e[3:]} {d:%d.%m.%y}' for d, e in w.log if e[:6] in ('nd_civ', 'nd_rus')))
    print('  countries at the end:', dict(Counter(w.owner.values()).most_common()), 'wars', [' '.join(sorted(x)) for x in w.wars])
    for t in ('SOV', 'WRS', 'UKR'):
        print(f'  {t}: {len([d for d in w.done[t].values() if d > START_1917])} focuses, idle {w.idle[t]} days', ', '.join(f'{k.split("_", 2)[2]} {d:%m.%y}' for k, d in w.done[t].items() if d > START_1917))
    for id, first, last in (('nd_rus.20', D(1917, 3, 8), D(1917, 4, 1)), ('nd_civ.1', D(1917, 11, 7), D(1918, 1, 1)), ('nd_civ.2', D(1917, 11, 7), D(1918, 1, 1)), ('nd_civ.20', D(1917, 12, 1), D(1918, 4, 1))):
        if not first <= dates.get(id, D.max) <= last:
            errors.append(f'{name}: {id} on {dates.get(id)}')
    if w.at_war('SOV', 'GER') or w.at_war('SOV', 'AUS'):
        errors.append(f'{name}: no peace of Brest-Litovsk')
    if w.owner[CITY['Варшава']] != 'POL' or w.owner[CITY['Ревель']] != 'EST':
        errors.append(f'{name}: no new states, Warsaw belongs to {w.owner[CITY["Варшава"]]}')
    end = {t: w.exists(t) for t in ('SOV', 'WRS', 'UKR')}
    if name == 'the Reds win' and (end['WRS'] or not end['SOV']) or name == 'the Whites win' and (end['SOV'] or not end['WRS']) or name == 'Ukraine holds out' and not end['UKR']:
        errors.append(f'{name}: {end}')
silent = {e for e in EVENT if e.startswith('nd_civ') and get(EVENT[e], 'hidden') != 'yes'} - seen
print('\nevents that never came:', sorted(silent))
for t in ('SOV', 'WRS', 'UKR'):
    print(f'{t}: not taken', sorted(set(FOCUS[t]) - reached[t]))

print('\noccupied provinces', dict(occupied))
print('regiments', dict(Counter(u[3] for u in units)), 'largest stack', crowd)
print('errors:', errors)
sys.exit(bool(errors))

"""Compares the strength of the armies in both scenarios.

Strength of a unit is the square root of its attack times its staying power:
attack = soft attack of the weapons, staying power = strength x organisation x defence.
Experience, equipment and the spirits a country starts with are counted, generals, terrain, supply,
trenches and timed spirits are not. Statistics of battalions are those of the base game.
A model for comparing armies with each other, not a forecast of battles.
"""
import re
import sys
from collections import defaultdict
from datetime import date
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / 'november_dawn'
# strength, organisation, rifles or guns -> soft attack
LINE = {'infantry': (25, 60, 3, 0), 'cavalry': (25, 70, 3, 0), 'artillery_brigade': (.6, 0, 0, 26)}
SUPPORT = {'artillery': (.2, 0, 0, 15.6), 'engineer': (2, 20, 0, 0)}
KEYS = ('army_attack_factor', 'army_artillery_attack_factor', 'army_defence_factor', 'army_org_factor')


def read(path):
    return re.sub(r'#[^\n]*', '', (MOD / path).read_text(encoding='utf-8-sig'))


def body(text, name):
    start = re.search(rf'(?<![\w.]){name} = \{{', text).end()
    depth, i = 1, start
    while depth:
        depth += {'{': 1, '}': -1}.get(text[i], 0)
        i += 1
    return text[start:i-1]


ideas = '\n'.join(read(p.relative_to(MOD)) for p in (MOD / 'common/ideas').glob('*.txt'))
effects = '\n'.join(read(p.relative_to(MOD)) for p in (MOD / 'common/scripted_effects').glob('nd_*.txt'))


def spirits(tag, low, late):
    """Bonuses of the spirits given at the start; a removed or replaced one does not count."""
    script = body(effects, f'nd_{low}_setup') + (body(effects, f'nd_scenario_1916_{tag.lower()}') if late else '')
    has = {}
    for m in re.finditer(r'(add_ideas|remove_ideas) = (?:\{([^}]*)\}|(\w+))|remove_idea = (\w+) add_idea = (\w+)', script):
        if m[4]:
            if has.pop(m[4], None): has[m[5]] = True
            continue
        for name in (m[2] or m[3]).split():
            if m[1] == 'add_ideas': has[name] = True
            else: has.pop(name, None)
    total = dict.fromkeys(KEYS, 0)
    for name in has:
        if re.search(rf'\b{name} = \{{', ideas):
            for key in KEYS:
                total[key] += sum(map(float, re.findall(rf'\b{key} = (-?[\d.]+)', body(ideas, name))))
    return total


def templates(tag, year):
    out = {}
    for part in read(f'history/units/ND_{tag}_{year}.txt').split('division_template = {')[1:]:
        support = body(part, 'support') if 'support = {' in part else ''
        out[re.search(r'name = "([^"]+)"', part)[1]] = (re.findall(r'(\w+) = \{', body(part, 'regiments')), re.findall(r'(\w+) = \{', support))
    return out


def strength(unit, experience, equipment, bonus):
    line, support = unit
    parts = [LINE[k] for k in line] + [SUPPORT[k] for k in support]
    hp, rifles, guns = (sum(p[i] for p in parts) for i in (0, 2, 3))
    organisation = sum(p[1] for p in parts) / len(parts)
    skill = .75 if experience < .1 else 1 if experience < .3 else 1.25
    attack = (rifles + guns * (1 + bonus['army_artillery_attack_factor'])) * (skill + bonus['army_attack_factor']) * equipment
    staying = hp * organisation * (1 + bonus['army_org_factor']) * (skill + bonus['army_defence_factor']) * equipment
    return (attack * staying) ** .5 / 100


UNIT = re.compile(r'division_template = \\"([^"\\]+)\\" start_experience_factor = ([\d.]+) start_equipment_factor = ([\d.]+)" owner = (\w+)(?: prioritize_location = \d+ allow_spawning_on_enemy_provs = yes)? count = (\d+)')
LOW = {'GER': 'ger', 'AUS': 'aus', 'SOV': 'rus'}


def army(script, year):
    """tag -> [units, strength]"""
    known = {t: (templates(t, year), spirits(t, low, year == 1916)) for t, low in LOW.items()}
    total = defaultdict(lambda: [0, 0])
    for template, experience, equipment, tag, count in UNIT.findall(script):
        if tag in LOW:
            units, bonus = known[tag]
            total[tag][0] += int(count)
            total[tag][1] += int(count) * strength(units[template], float(experience), float(equipment), bonus)
    return total


def add(*parts):
    total = defaultdict(lambda: [0, 0])
    for part in parts:
        for tag, (n, s) in part.items():
            total[tag][0] += n
            total[tag][1] += s
    return total


def arrivals(prefix, tag, until):
    """Later waves, each once: the script repeats every unit for the fallback capital."""
    out = []
    schedule = body(effects, 'nd_1914_schedule')
    for event, days in re.findall(r'id = nd_1914\.(\d+) days = (\d+)', schedule):
        number = int(event) - (30 if prefix == 'nd_1914_ger_arrivals' else 10)
        name = f'{prefix}_{number + 1}'
        if 0 <= number < 20 and int(days) <= (until - date(1914, 8, 6)).days and f'{name} = {{' in effects:
            out.append({t: [n // 2, s / 2] for t, (n, s) in army(body(effects, name), 1914).items()})
    return add(*out)


def main():
    schleswig = {t: [n // 2, s / 2] for t, (n, s) in army(read('events/nd_1914_events.txt'), 1914).items()}
    start = add(army(body(effects, 'nd_1914_units_east') + body(effects, 'nd_1914_units_other_fronts'), 1914), schleswig)
    moments = {'1914-08-06': start}
    for day in (date(1914, 8, 31), date(1914, 12, 31), date(1915, 5, 31)):
        moments[str(day)] = add(start, arrivals('nd_1914_reinforcements', 'SOV', day), arrivals('nd_1914_ger_arrivals', 'GER', day))
    moments['1916-01-01'] = army(body(effects, 'nd_1916_units'), 1916)
    errors = []
    for day, total in moments.items():
        g, a, r = (total[t] for t in ('GER', 'AUS', 'SOV'))
        print(f'{day}: ' + ', '.join(f'{t} {total[t][0]} units, strength {total[t][1]:.0f}' for t in LOW)
              + f'; GER/AUS {g[1]/a[1]:.2f}, central/Russia {(g[1]+a[1])/r[1]:.2f}')
        if g[1] < 1.1 * a[1]:
            errors.append(f'{day}: Germany is not clearly stronger than Austria-Hungary')
        if g[1] + a[1] < 1.1 * r[1]:
            errors.append(f'{day}: Russia outweighs the Central Powers')
    print('errors:', errors)
    return bool(errors)


if __name__ == '__main__':
    sys.exit(main())

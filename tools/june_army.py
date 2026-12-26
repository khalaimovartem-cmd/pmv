"""Troops of 22 June 1941 for the separate mod june_front.

One unit is a regiment or a brigade, as in November Dawn. The table names a town for every
formation. It stands in the district of the nearest city of the country that holds the town,
on the provinces of that district closest to the town itself. Everybody present on the first
day is in history/units, the rest arrive by date through hidden events.

The builder of the map rewrites history/countries, so june_front.py calls write() after it.
Run `python tools/june_army.py` to write the files, with `check` to check them.
"""
import csv
import math
import re
import sys
from collections import Counter, OrderedDict, defaultdict
from datetime import date
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import numpy as np

import geography as geo
import ww2_oob

if geo.WEST != 9:  # june_front.py sets the frame of the map
    import june_front  # noqa: F401
import check_map
import map_grid

MOD = geo.ROOT / 'june_front'
TAGS = list(ww2_oob.TEMPLATES)
NSB = 'No Step Back'
CROWD = 6  # units in one province while the district has room
# German divisions stand on the provinces next to the Soviet Union, only the guards of the rear stay behind.
CROWD_KM = 5  # a province is this much less attractive for every unit already there
GUARDS = ('Sicherungs-Regiment',)
# Later arrivals come only on the historical focus setting: a test without it was balanced as it stood.
HISTORICAL = '1941-08-01'
# The AI rebuilds every other unit after its general templates
LOCKED = ('SS-Panzer-Regiment', 'SS-Panzergrenadier-Regiment')
BEGIN, END = '# army: begin, written by tools/june_army.py\n', '# army: end\n'
# Mechanised corps that had enough T-34 for a battalion in each regiment, Annex 5.2.3 of the statistical digest
T34 = {4, 6, 8, 15}
MIXED = 'Tankovyi Polk T-34'
FULL_CORPS = 1031  # tanks of a mechanised corps at full strength
# Countries that let foreign troops stand on their soil
ACCESS = {'FIN': ['GER'], 'ROM': ['GER', 'ITA']}

# Reserves behind the regiments, round estimates: trains carry supply, the rest replaces losses.
STOCK = {
    'GER': (400, 6000, 30000, 1500, 2000), 'SOV': (600, 3000, 40000, 2000, 1500), 'ROM': (80, 300, 5000, 200, 200),
    'FIN': (50, 200, 5000, 150, 200), 'HUN': (60, 300, 3000, 150, 150), 'SLO': (20, 100, 1500, 50, 50), 'ITA': (100, 800, 5000, 300, 300),
}
STOCK_TYPES = 'train_equipment_1 motorized_equipment_1 infantry_equipment_1 artillery_equipment_1 support_equipment_1'.split()

# Conscription law and the share of the population it calls up. The game mans the units from this
# reserve: under the default law it ran dry and German regiments started at less than half strength.
LAW = {
    'GER': ('service_by_requirement', .1), 'SOV': ('extensive_conscription', .05), 'FIN': ('service_by_requirement', .1),
    'ROM': ('service_by_requirement', .1), 'HUN': ('extensive_conscription', .05), 'SLO': ('extensive_conscription', .05),
    'ITA': ('extensive_conscription', .05),
}

# Grand doctrine and subdoctrines with their mastery. A reward costs 60 to 100 points.
DOCTRINE = {
    'GER': ('new_mobile_warfare', {'mobile_infantry': 300, 'armored_spearhead': 300, 'fire_concentration': 200, 'mission_type_tactics': 300}),
    'SOV': ('mass_assault', {'large_unit_tactics': 100, 'fire_concentration': 100}),
}

BASE = 'infantry_weapons infantry_weapons1 tech_support tech_engineers tech_recon gw_artillery interwar_artillery interwar_antitank tech_trucks motorised_infantry basic_train'
MOUNTAIN = ' tech_special_forces tech_mountaineers'
TECH = {
    'GER': BASE + MOUNTAIN + ' infantry_weapons2 support_weapons artillery1 antitank1 interwar_antiair antiair1 paratroopers',
    'SOV': BASE + MOUNTAIN + ' infantry_weapons2 support_weapons artillery1 antitank1 interwar_antiair antiair1 paratroopers',
    'FIN': BASE + ' support_weapons', 'ROM': BASE + MOUNTAIN, 'HUN': BASE + MOUNTAIN, 'SLO': BASE,
    'ITA': BASE + ' support_weapons',
}
# Technologies of tanks: with the tank designer and without it
TANK_TECH = {
    'GER': ('gwtank_chassis basic_light_tank_chassis improved_light_tank_chassis basic_medium_tank_chassis armor_tech_1 engine_tech_1',
            'gwtank basic_light_tank improved_light_tank basic_medium_tank'),
    'SOV': ('gwtank_chassis basic_light_tank_chassis improved_light_tank_chassis basic_medium_tank_chassis improved_medium_tank_chassis armor_tech_1 engine_tech_1',
            'gwtank basic_light_tank improved_light_tank basic_medium_tank improved_medium_tank'),
    'ROM': ('gwtank_chassis basic_light_tank_chassis improved_light_tank_chassis armor_tech_1 engine_tech_1', 'gwtank basic_light_tank improved_light_tank'),
}
# battalion -> name, chassis, gun, turret, suspension, armour, engine. A unit needs a finished design when the designer is on.
DESIGNS = {
    'GER': {'light_armor': ('Panzer 38(t)', 'light_tank_chassis_2', 'tank_small_cannon', 'tank_light_two_man_tank_turret',
                            'tank_bogie_suspension', 'tank_riveted_armor', 'tank_gasoline_engine'),
            'medium_armor': ('Panzer III', 'medium_tank_chassis_1', 'tank_small_cannon', 'tank_medium_three_man_tank_turret',
                             'tank_torsion_bar_suspension', 'tank_welded_armor', 'tank_gasoline_engine')},
    'SOV': {'light_armor': ('Т-26', 'light_tank_chassis_2', 'tank_small_cannon', 'tank_light_two_man_tank_turret',
                            'tank_bogie_suspension', 'tank_riveted_armor', 'tank_gasoline_engine'),
            'medium_armor': ('Т-34', 'medium_tank_chassis_2', 'tank_medium_cannon', 'tank_medium_two_man_tank_turret',
                             'tank_christie_suspension', 'tank_welded_armor', 'tank_diesel_engine')},
    'ROM': {'light_armor': ('R-2', 'light_tank_chassis_2', 'tank_small_cannon', 'tank_light_two_man_tank_turret',
                            'tank_bogie_suspension', 'tank_riveted_armor', 'tank_gasoline_engine')},
}


def templates(tag):
    kinds = dict(ww2_oob.TEMPLATES[tag])
    if tag == 'SOV':
        kinds[MIXED] = ({'light_armor': 1, 'medium_armor': 2}, kinds['Tankovyi Polk'][1])
    return kinds


def km(a, b):
    return math.hypot((a[0]-b[0]) * 111.2 * math.cos(math.radians((a[1]+b[1]) / 2)), (a[1]-b[1]) * 111.2)


@cache
def districts():
    """state -> [(province, (lon, lat))], from the exported map."""
    _, grid = check_map.read_grid(MOD / 'map')
    size = np.maximum(np.bincount(grid.ravel()), 1)
    rows, columns = np.indices(grid.shape, 'float32')
    lat, lon = geo.degrees()
    x = np.bincount(grid.ravel(), columns.ravel()) / size
    y = np.bincount(grid.ravel(), rows.ravel()) / size
    lons = np.interp(x, np.arange(geo.WIDTH), lon.ravel())
    lats = np.interp(y, np.arange(geo.HEIGHT), lat.ravel())
    result = {}
    for path in (MOD / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        sid = int(re.search(r'\bid\s*=\s*(\d+)', body)[1])
        provinces = map(int, re.search(r'provinces\s*=\s*\{([^}]+)', body)[1].split())
        result[sid] = [(p, (float(lons[p]), float(lats[p]))) for p in provinces]
    return result


@cache
def borders(tag, enemy):
    """Provinces of a country that touch the enemy, with their states."""
    _, grid = check_map.read_grid(MOD / 'map')
    owner, state = np.zeros(grid.max() + 1, 'U3'), {}
    for path in (MOD / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        provinces = [int(p) for p in re.search(r'provinces\s*=\s*\{([^}]+)', body)[1].split()]
        owner[provinces] = re.search(r'owner\s*=\s*(\w+)', body)[1]
        state |= dict.fromkeys(provinces, int(re.search(r'\bid\s*=\s*(\d+)', body)[1]))
    found = set()
    for a, b in ((grid[:, :-1], grid[:, 1:]), (grid[:-1], grid[1:])):
        for ours, theirs in ((a, b), (b, a)):
            found |= set(np.unique(ours[(owner[ours] == tag) & (owner[theirs] == enemy)]).tolist())
    return {province: state[province] for province in sorted(found)}


@cache
def places():
    """town -> (its coordinates, state, owner of the state)"""
    towns = list(map_grid.table('cities.csv'))
    result = {}
    for row in ww2_oob.table('nd_1941_places.csv'):
        spot = float(row['lon']), float(row['lat'])
        own = [town for town in towns if town['owner'] == row['owner']]
        nearest = min(own, key=lambda town: km(spot, (float(town['lon']), float(town['lat']))))
        result[row['place']] = spot, int(nearest['id']), row['owner']
    return result


def assault(divisions):
    """German divisions -> a province that touches the Soviet Union, spread along all of the border."""
    crowd, result = Counter(), {}
    lines = {}
    for owner in ('GER', 'ROM', 'FIN'):
        border = borders(owner, 'SOV')
        lines[owner] = {p: (spot, state) for state in set(border.values()) for p, spot in districts()[state] if p in border}
    reach = []
    for key, group in divisions.items():
        spot, _, owner = places()[group[0]['place']]
        if key[0] == 'GER' and date.fromisoformat(group[0]['arrival']) == ww2_oob.START and group[0]['template'] not in GUARDS:
            reach.append((min(km(spot, point) for point, _ in lines[owner].values()), key, spot, owner, len(group)))
    for _, key, spot, owner, size in sorted(reach):
        points = lines[owner]
        province = min(points, key=lambda p: km(spot, points[p][0]) + CROWD_KM * crowd[p])
        crowd[province] += size
        result[key] = province, points[province][1]
    # Nobody chose the empty provinces: the nearest division of a crowded neighbour takes each of them.
    for province, (point, state) in lines['GER'].items():
        if not crowd[province]:
            spare = [key for key, (where, _) in result.items() if where in lines['GER'] and crowd[where] > len(divisions[key])]
            key = min(spare, key=lambda k: km(point, lines['GER'][result[k][0]][0]))
            crowd[result[key][0]] -= len(divisions[key])
            crowd[province] += len(divisions[key])
            result[key] = province, state
    return result


@cache
def units():
    """Every regiment with its state, province and share of equipment. A division is never split."""
    tanks = {(r['tag'], r['division']): re.match(r'(\d+)-й мехкорпус: (\d+)', r['note'] or '') for r in ww2_oob.table('nd_1941_oob_divisions.csv')}
    divisions = OrderedDict()
    for unit in ww2_oob.units():
        divisions.setdefault((unit['tag'], unit['division']), []).append(unit)
    crowd = Counter()
    result = []
    line = assault(divisions)
    for key, group in divisions.items():
        spot, state, owner = places()[group[0]['place']]
        near = sorted(districts()[state], key=lambda item: km(spot, item[1]))
        when = group[0]['arrival']
        province = next((p for p, _ in near if crowd[when, p] + len(group) <= CROWD), None)
        province = province or min(near, key=lambda item: crowd[when, item[0]])[0]
        province, state = line.get(key, (province, state))
        crowd[when, province] += len(group)
        for unit in group:
            template, equipment, corps = unit['template'], float(unit['strength']), tanks[key]
            if template == 'Tankovyi Polk' and corps:
                equipment = round(min(1, max(.1, int(corps[2]) / FULL_CORPS)), 2)
                template = MIXED if int(corps[1]) in T34 and 'танковая' in unit['division'] else template
            result.append({**unit, 'template': template, 'state': state, 'province': province, 'owner': owner, 'equipment': equipment})
    return result


def at_start(tag):
    return [u for u in units() if u['tag'] == tag and u['arrival'] == str(ww2_oob.START)]


def waves():
    result = OrderedDict()
    for unit in sorted(units(), key=lambda u: (u['arrival'], TAGS.index(u['tag']))):
        if unit['arrival'] != str(ww2_oob.START):
            result.setdefault((unit['tag'], unit['arrival']), []).append(unit)
    return result


def template(name, spec):
    battalions, support = spec
    cells, x = [], 0
    for kind, count in battalions.items():
        for start in range(0, count, 3):
            cells += [(kind, x, y) for y in range(min(3, count-start))]
            x += 1
    text = f'division_template = {{\n\tname = "{name}"\n' + ('\tis_locked = yes\n' if name in LOCKED else '') + '\tregiments = {\n'
    text += ''.join(f'\t\t{kind} = {{ x = {x} y = {y} }}\n' for kind, x, y in cells) + '\t}\n'
    if support:
        text += '\tsupport = {\n' + ''.join(f'\t\t{kind} = {{ x = 0 y = {y} }}\n' for y, kind in enumerate(support)) + '\t}\n'
    return text + '}\n'


def variants(unit):
    """Names of the tank designs, required when the tank designer is on."""
    kinds = templates(unit['tag'])[unit['template']][0]
    return ''.join(f'{DESIGNS[unit["tag"]][kind][1]} = {{ owner = "{unit["tag"]}" version_name = "{DESIGNS[unit["tag"]][kind][0]}" }} '
                   for kind in kinds if kind.endswith('_armor'))


def factors(unit):
    return (f'start_experience_factor = {unit["start_experience"]} start_equipment_factor = {unit["equipment"]} '
            f'start_manpower_factor = {unit["strength"]}')


def oob(tag, designer):
    text = '# Written by tools/june_army.py from data/ww2/nd_1941_oob_divisions.csv\n'
    text += '\n'.join(template(name, spec) for name, spec in templates(tag).items()) + '\nunits = {\n'
    army = None
    for unit in at_start(tag):
        if unit['army'] != army:
            army = unit['army']
            text += f'\t# {army}\n'
        design = variants(unit) if designer else ''
        text += (f'\tdivision = {{ name = "{unit["unit"]}" location = {unit["province"]} division_template = "{unit["template"]}" {factors(unit)}'
                 + (f' force_equipment_variants = {{ {design}}}' if design else '') + ' }\n')
    return text + '}\n'


def create(unit):
    division = f'name = \\"{unit["unit"]}\\" division_template = \\"{unit["template"]}\\" {factors(unit)}'
    line = lambda design: f'create_unit = {{ division = "{division}{design}" owner = {unit["tag"]} prioritize_location = {unit["province"]} count = 1 }}\n'
    design = variants(unit).replace('"', '\\"')
    if not design:
        return line('')
    return (f'if = {{\nlimit = {{ has_dlc = "{NSB}" }}\n' + line(f' force_equipment_variants = {{ {design}}}') + f'}}\nelse = {{\n{line("")}}}\n')


def indent(text):
    depth, out = 0, []
    for line in text.splitlines():
        line = line.strip()
        out.append('\t' * (depth - line.startswith('}')) + line if line else '')
        depth += line.count('{') - line.count('}')
    assert not depth
    return '\n'.join(out) + '\n'


def arrivals():
    """A district that is lost sends its troops to the capital."""
    text = '# Written by tools/june_army.py. Reinforcements by date\n'
    for number, ((tag, when), group) in enumerate(waves().items(), 1):
        text += f'\n# {tag}, {when}\njf_army_wave_{number} = {{\n'
        # An order for a template that the player deleted makes nothing.
        for name in dict.fromkeys(u['template'] for u in group):
            text += f'if = {{\nlimit = {{ NOT = {{ has_template = "{name}" }} }}\n{template(name, templates(tag)[name])}}}\n'
        by_state = OrderedDict()
        for unit in group:
            by_state.setdefault((unit['state'], unit['owner']), []).append(unit)
        for (state, owner), several in by_state.items():
            body = ''.join(map(create, several))
            friends = ' '.join(f'tag = {t}' for t in dict.fromkeys((tag, owner)))
            text += (f'if = {{\nlimit = {{ {state} = {{ CONTROLLER = {{ OR = {{ {friends} is_in_faction_with = {tag} }} }} }} }}\n{state} = {{\n{body}}}\n}}\n'
                     f'else = {{\ncapital_scope = {{\n' + re.sub(r' prioritize_location = \d+', '', body) + '}\n}\n')
        text += '}\n'
    return indent(text)


def events():
    text = '# Written by tools/june_army.py\nadd_namespace = jf_army\n'
    for number, (tag, when) in enumerate(waves(), 1):
        order = f'jf_army_wave_{number} = yes\n'
        if when >= HISTORICAL:
            enemy = 'GER' if tag == 'SOV' else 'SOV'
            order = f'if = {{\nlimit = {{\nis_historical_focus_on = yes\nhas_war_with = {enemy}\n}}\n{order}}}\n'
        text += (f'\ncountry_event = {{\nid = jf_army.{number}\nhidden = yes\nis_triggered_only = yes\nimmediate = {{\n'
                 f'{order}}}\n}}\n')
    return indent(text)


def on_actions():
    orders = ''.join(f'{tag} = {{ country_event = {{ id = jf_army.{number} days = {(date.fromisoformat(when) - ww2_oob.START).days} }} }}\n'
                     for number, (tag, when) in enumerate(waves(), 1))
    return indent('# Written by tools/june_army.py\non_actions = {\non_startup = {\neffect = {\nif = {\nlimit = { NOT = { has_global_flag = jf_army_scheduled } }\n'
                  f'set_global_flag = jf_army_scheduled\n{orders}}}\n}}\n}}\n}}\n')


def country(tag):
    learn = lambda names: 'set_technology = {\n' + ''.join(f'{name} = 1\n' for name in names.split()) + 'popup = no\n}\n'
    text = f'add_ideas = {LAW[tag][0]}\n' + learn(TECH[tag]) + ''.join(f'give_military_access = {guest}\n' for guest in ACCESS.get(tag, []))
    text += ''.join(f'add_equipment_to_stockpile = {{ type = {kind} amount = {amount} producer = {tag} }}\n' for kind, amount in zip(STOCK_TYPES, STOCK[tag]))
    if tag in DOCTRINE:
        grand, branches = DOCTRINE[tag]
        text += f'set_grand_doctrine = {grand}\n'
        for name, mastery in branches.items():
            text += f'set_sub_doctrine = {name}\nadd_mastery = {{\namount = {mastery}\nsub_doctrine = {name}\n}}\n'
    if tag not in TANK_TECH:
        return BEGIN + indent(text + f'set_oob = "JF_{tag}_1941"\n') + END
    modern, plain = TANK_TECH[tag]
    text += f'if = {{\nlimit = {{ has_dlc = "{NSB}" }}\n{learn(modern)}'
    for name, chassis, gun, turret, suspension, armour, engine in DESIGNS[tag].values():
        text += (f'create_equipment_variant = {{\nname = "{name}"\ntype = {chassis}\nmodules = {{\nmain_armament_slot = {gun}\nturret_type_slot = {turret}\n'
                 f'suspension_type_slot = {suspension}\narmor_type_slot = {armour}\nengine_type_slot = {engine}\n}}\n'
                 'upgrades = {\ntank_nsb_engine_upgrade = 2\ntank_nsb_armor_upgrade = 2\n}\n}\n')
    text += f'set_oob = "JF_{tag}_1941_nsb"\n}}\nif = {{\nlimit = {{ NOT = {{ has_dlc = "{NSB}" }} }}\n{learn(plain)}set_oob = "JF_{tag}_1941"\n}}\n'
    return BEGIN + indent(text) + END


def outputs():
    files = {f'history/units/JF_{tag}_1941.txt': oob(tag, False) for tag in TAGS}
    files |= {f'history/units/JF_{tag}_1941_nsb.txt': oob(tag, True) for tag in TANK_TECH}
    files['common/scripted_effects/jf_army.txt'] = arrivals()
    files['events/jf_army.txt'] = events()
    files['common/on_actions/jf_army.txt'] = on_actions()
    files['common/defines/jf_army_scale.lua'] = '''-- One unit is a regiment or a brigade. The same numbers as in November Dawn.
NDefines.NMilitary.CORPS_COMMANDER_DIVISIONS_CAP = 36
NDefines.NMilitary.FIELD_MARSHAL_DIVISIONS_CAP = 36
NDefines.NMilitary.COMBAT_STACKING_START = 24
NDefines.NMilitary.COMBAT_STACKING_EXTRA = 12
'''
    return files


def write(mod=MOD):
    for name, text in outputs().items():
        path = mod / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
    for tag in TAGS:
        path = mod / f'history/countries/{tag} - June.txt'
        body = re.sub(re.escape(BEGIN) + '.*?' + re.escape(END), '', path.read_text(encoding='utf-8'), flags=re.S)
        path.write_text(body.rstrip('\n') + '\n' + country(tag), encoding='utf-8', newline='\n')
    check(mod)


def check(mod=MOD):
    assert not ww2_oob.check()
    for name, text in outputs().items():
        assert (mod / name).read_text(encoding='utf-8') == text, f'{name}: run tools/june_army.py'
        plain = re.sub(r'\\"|"[^"]*"|#.*', '', text)
        assert plain.count('{') == plain.count('}'), name
    known = set((geo.ROOT / 'data/game/technology_ids.txt').read_text(encoding='utf-8').split())
    for names in (*TECH.values(), *(' '.join(pair) for pair in TANK_TECH.values())):
        assert not set(names.split()) - known, set(names.split()) - known
    owner, state, people = {}, {}, Counter()
    for path in (mod / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        sid = int(re.search(r'\bid\s*=\s*(\d+)', body)[1])
        owner[sid] = re.search(r'owner\s*=\s*(\w+)', body)[1]
        people[owner[sid]] += int(re.search(r'manpower\s*=\s*(\d+)', body)[1])
        state |= {int(p): sid for p in re.search(r'provinces\s*=\s*\{([^}]+)', body)[1].split()}
    placed = Counter()
    for tag in TAGS:
        body = (mod / f'history/countries/{tag} - June.txt').read_text(encoding='utf-8')
        assert body.count(country(tag)) == 1 and body.count('capital =') == 1, tag
        for suffix in ('', '_nsb') if tag in TANK_TECH else ('',):
            text = (mod / f'history/units/JF_{tag}_1941{suffix}.txt').read_text(encoding='utf-8')
            made = set(re.findall(r'^\tname = "([^"]+)"', text, re.M))
            orders = re.findall(r'location = (\d+) division_template = "([^"]+)"', text)
            assert len(orders) == len(at_start(tag)) and {kind for _, kind in orders} <= made, tag
            for province, _ in orders:
                holder = owner[state[int(province)]]
                assert holder == tag or tag in ACCESS.get(holder, []), (tag, province, holder)
                placed[tag, int(province)] += not suffix
    line = borders('GER', 'SOV')
    front = [u for u in at_start('GER') if u['template'] not in GUARDS]
    near = set(line) | set(borders('ROM', 'SOV')) | set(borders('FIN', 'SOV'))
    assert all(u['province'] in near for u in front) and set(line) <= {u['province'] for u in front}
    print(f'German units on the border: {len(front)} of {len(at_start("GER"))}, no empty province of {len(line)}')
    for unit in units():
        assert owner[unit['state']] == unit['owner'] and state[unit['province']] == unit['state'], unit
    far = defaultdict(float)
    points = {p: spot for group in districts().values() for p, spot in group}
    for unit in units():
        far[unit['place']] = max(far[unit['place']], km(places()[unit['place']][0], points[unit['province']]))
    for tag in TAGS:
        sizes = {name: ww2_oob.men(*spec) for name, spec in templates(tag).items()}
        start, total = (sum(sizes[u['template']] * float(u['strength']) for u in group)
                        for group in (at_start(tag), [u for u in units() if u['tag'] == tag]))
        reserve = people[tag] * LAW[tag][1]
        # The rest is left to the air force, the fleet and replacements.
        assert reserve > total * 1.3, (tag, reserve, total)
        print(f'{tag}: {start/1000:.0f} thousand men on the first day, {total/1000:.0f} with reinforcements, {reserve/1000:.0f} called up')
    print('units:', {tag: len(at_start(tag)) for tag in TAGS}, 'later:', {f'{t} {w}': len(g) for (t, w), g in waves().items()})
    print('most units in a province:', max(placed.values()), 'on', len(placed), 'provinces')
    print('far from the town, km:', {name: round(d) for name, d in sorted(far.items(), key=lambda i: -i[1]) if d > 40})


if __name__ == '__main__':
    check() if sys.argv[1:] == ['check'] else write()

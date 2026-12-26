"""Build or check only June Front naval OOBs. Leave army and air history intact."""
import csv
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
CONVOYS = dict(SOV=110, GER=90, ITA=140, ENG=80, FIN=20, ROM=16, BUL=8, SWE=55, TUR=28)
# HOI4 definition, modular hull, battery
TYPES = {
    'SS': ('submarine', 'submarine', None),
    'TB': ('destroyer', 'light', 'light'),
    'DD': ('destroyer', 'light', 'light'),
    'CL': ('light_cruiser', 'cruiser', 'light_medium'),
    'CA': ('heavy_cruiser', 'cruiser', 'medium'),
    'CD': ('heavy_cruiser', 'cruiser', 'heavy'),
    'BB': ('battleship', 'heavy', 'heavy'),
}
BEGIN = '# BEGIN June Front navy'
END = '# END June Front navy'


def load(mod, data):
    ports = {}
    with (data/'province_ids.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f, delimiter=';'):
            body = (mod/f"history/states/{row['state_id']}-ND.txt").read_text(encoding='utf8')
            match = re.search(r'(\d+)\s*=\s*\{\s*naval_base\s*=\s*[1-9]', body)
            if match:
                owner = re.search(r'owner\s*=\s*(\w+)', body)[1]
                assert match[1] in re.search(r'provinces\s*=\s*\{([^}]+)', body)[1].split()
                ports[owner, row['name']] = match[1]
    countries, seen = {}, set()
    with (data/'navy.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f, delimiter=';'):
            assert all(v and not re.search(r'["{}#]', v) for v in row.values()), row
            tag, name, group, code = (row[k] for k in ('tag', 'fleet', 'group', 'class'))
            assert code[:2] in TYPES and code[2:] in ('1', '2'), code
            base, port = (ports[tag, row[k]] for k in ('base', 'port'))
            fleets = countries.setdefault(tag, {})
            home, groups = fleets.setdefault(name, (base, {}))
            location, ships = groups.setdefault(group, (port, []))
            assert (base, port) == (home, location), row
            for ship in row['ships'].split('|'):
                assert ship.strip() and (tag, ship) not in seen, ship
                seen.add((tag, ship))
                ships.append((code, ship))
    assert countries.keys() == CONVOYS.keys()
    print(f'OK: {len(seen)} ships, {sum(map(len, countries.values()))} fleets, {len(countries)} navies')
    return countries


def hull(code, mtg):
    kind, family, _ = TYPES[code[:2]]
    if not mtg:
        return f'{kind}_{code[2]}'
    if code == 'CD1':
        return 'ship_hull_cruiser_coastal_defense_ship'
    return f'ship_hull_{family}_{code[2]}'


def design(code):
    key, n = code[:2], code[2]
    _, family, gun = TYPES[key]
    engine = 'sub' if family == 'submarine' else family
    slots = {'engine': f'{engine}_ship_engine_{n}'}
    custom = {}
    if key == 'SS':
        slots['torpedo'] = f'ship_torpedo_sub_{n}'
    else:
        slots['battery'] = f'ship_{gun}_battery_{n}'
        if key != 'TB':
            slots.update(anti_air='ship_anti_air_1', fire_control_system='ship_fire_control_system_0')
        if family == 'light':
            slots['torpedo'] = f'ship_torpedo_{n}'
            if key == 'DD':
                custom['rear_1_custom_slot'] = 'ship_depth_charge_1'
        else:
            slots['armor'] = f'ship_armor_bb_{n}' if key == 'BB' else 'ship_armor_cruiser_1'
            if key in ('CD', 'BB'):
                slots['secondaries'] = 'ship_secondaries_1'
            if key != 'CD':
                custom['rear_1_custom_slot'] = slots['battery']
    modules = {f'fixed_ship_{k}_slot': v for k, v in slots.items()}
    modules.update(custom)
    lines = ['    create_equipment_variant = {', f'        name = "JF {code}"',
             f'        type = {hull(code, True)}', '        parent_version = 0', '        modules = {']
    lines.extend(f'            {k} = {v}' for k, v in modules.items())
    return lines + ['        }', '    }']


def tech(codes, mtg):
    names = {'mtg_transport', 'basic_battery', 'basic_torpedo'} if mtg else {'transport'}
    for code in codes:
        kind, family, _ = TYPES[code[:2]]
        suffix = 'ship_hull_' + family if mtg else kind
        names.add('early_' + suffix)
        if code.endswith('2'):
            names.add('basic_' + suffix)
    if mtg:
        if 'CD1' in codes:
            names.add('coastal_defense_ships')
        if any(c.startswith('DD') for c in codes):
            names.add('basic_depth_charges')
        if codes & {'DD2', 'SS2'}:
            names.add('improved_ship_torpedo_launcher')
        if codes & {'DD2', 'CL2'}:
            names.add('basic_light_battery')
        if codes & {'BB2', 'CA2'}:
            names.add('basic_heavy_battery')
        if 'BB2' in codes:
            names.add('basic_heavy_armor_scheme')
    return ['    set_technology = {'] + [f'        {t} = 1' for t in sorted(names)] + ['    }']


def oob(tag, fleets, mtg):
    lines = ['units = {']
    for name, (base, groups) in fleets.items():
        lines += ['    fleet = {', f'        name = "{name}"', f'        naval_base = {base}']
        for group, (port, ships) in groups.items():
            lines += ['        task_force = {', f'            name = "{group}"', f'            location = {port}']
            for code, ship in ships:
                version = f' version_name = "JF {code}"' if mtg else ''
                lines.append(f'            ship = {{ name = "{ship}" definition = {TYPES[code[:2]][0]} '
                             f'equipment = {{ {hull(code, mtg)} = {{ amount = 1 owner = {tag}{version} }} }} }}')
            lines.append('        }')
        lines.append('    }')
    return '\n'.join(lines + ['}', ''])


def run(mod, data, write=False):
    units = mod/'history/units'
    if write:
        units.mkdir(exist_ok=True)
    for tag, fleets in load(mod, data).items():
        codes = {code for _, groups in fleets.values() for _, ships in groups.values() for code, _ in ships}
        lines = [BEGIN, f'set_convoys = {CONVOYS[tag]}']
        for mtg, mode in ((True, 'mtg'), (False, 'legacy')):
            stem = f'JF_{tag}_naval_{mode}'
            path = units/f'{stem}.txt'
            body = oob(tag, fleets, mtg)
            if write:
                path.write_text(body, encoding='utf8')
            assert path.read_text(encoding='utf8') == body, path
            condition = 'has_dlc = "Man the Guns"'
            if not mtg:
                condition = 'NOT = { ' + condition + ' }'
            lines += ['if = {', '    limit = { ' + condition + ' }'] + tech(codes, mtg)
            if mtg:
                for code in sorted(codes):
                    lines += design(code)
            lines += [f'    set_naval_oob = "{stem}"', '}']
        block = '\n'.join(lines + [END, ''])
        path = mod/f'history/countries/{tag} - June.txt'
        history = path.read_text(encoding='utf8')
        assert history.count(BEGIN) == history.count(END) <= 1, path
        before, _, rest = history.partition(BEGIN)
        after = rest.partition(END)[2].removeprefix('\n')
        assert 'set_naval_oob' not in before + after, path
        expected = before.rstrip('\n') + '\n' + block + after
        if write and history != expected:
            path.write_text(expected, encoding='utf8')
        assert path.read_text(encoding='utf8') == expected, path


if __name__ == '__main__':
    if sys.argv[1:] not in (['build'], ['check']):
        raise SystemExit('usage: python tools/june_navy.py build|check')
    run(ROOT/'june_front', ROOT/'data/map_ww2', sys.argv[1] == 'build')

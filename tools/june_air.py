"""Build the June 1941 air forces independently of land and naval orders."""
from collections import Counter, defaultdict
import csv
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1]
FIELDS = {'Киркенес', 'Коувола', 'Миккели', 'Йоэнсуу', 'Прешов', 'Валлетта'}
# Modular airframe, legacy equipment, legacy tech prefix
ROLES = {
    'F': ('small_plane', 'fighter', 'fighter'),
    'A': ('small_plane_cas', 'CAS', 'CAS'),
    'B': ('medium_plane', 'tac_bomber', 'tactical_bomber'),
    'N': ('small_plane_naval_bomber', 'nav_bomber', 'naval_bomber'),
    'H': ('medium_plane_fighter', 'heavy_fighter', 'heavy_fighter'),
    'T': (None, 'transport_plane', None),
}
BEGIN = '# BEGIN June Front air'
END = '# END June Front air'


def equipment(code, bba):
    role, level = code
    frame, kind, _ = ROLES[role]
    if bba and frame:
        return f'{frame}_airframe_{level}'
    return f'{kind}_equipment_{max(1 if role == "A" else 0, int(level))}'


def modules(code):
    role, level = code
    main = dict(F='light_mg_2x' if level == '0' else 'light_mg_4x',
                A='bomb_locks', B='medium_bomb_bay', N='torpedo_mounting', H='light_mg_4x')
    engines = 2 if role in 'BH' else 1
    parts = dict(fixed_main_weapon_slot=main[role],
                 engine_type_slot=f'engine_{int(level)+1}_{engines}x')
    if code in ('F2', 'H1'):
        parts['fixed_auxiliary_weapon_slot_1'] = 'aircraft_cannon_1_2x'
    if role == 'B':
        parts['special_type_slot_1'] = 'lmg_defense_turret_2x'
        if level == '2':
            parts['fixed_auxiliary_weapon_slot_1'] = 'medium_bomb_bay'
    if code == 'A1':
        parts['special_type_slot_1'] = 'dive_brakes_small'
    if code == 'A2':
        parts['special_type_slot_1'] = 'armor_plate_small'
        parts['fixed_auxiliary_weapon_slot_1'] = 'small_bomb_bay'
    return parts


def technology(codes, bba):
    tech = set()
    for code in codes:
        role, level = code[0], int(code[1])
        if role == 'T':
            tech.add('bba_early_transport_plane' if bba else 'early_transport_plane')
        elif bba:
            size = ROLES[role][0].split('_')[0]
            for i in range(level + 1):
                tech.add(f'{("iw", "basic", "improved")[i]}_{size}_airframe')
                tech.add(f'engines_{i+1}')
            tech.update(['aa_lmg', 'aircraft_construction'])
            if role in 'ABN':
                tech.add('early_bombs')
            if code in ('H1', 'F2'):
                tech.add('aa_cannon_1')
            if role == 'N':
                tech.add('air_torpedoe_1')
            if code == 'A2':
                tech.add('survivability_studies')
        else:
            if role in 'FB':
                tech.add('early_fighter' if role == 'F' else 'early_bomber')
            for i in range(1, max(1, level) + 1):
                tech.add(ROLES[role][2] + str(i))
    return ['    set_technology = {'] + [f'        {k} = 1' for k in sorted(tech)] + ['    }']


def history(tag, models):
    lines = [BEGIN]
    for bba, mode in ((True, 'bba'), (False, 'legacy')):
        condition = 'has_dlc = "By Blood Alone"'
        if not bba:
            condition = 'NOT = { ' + condition + ' }'
        lines += ['if = {', '    limit = { ' + condition + ' }']
        lines += technology(set(models.values()), bba)
        if bba:
            for name, code in sorted(models.items()):
                if code == 'T1':
                    continue
                lines += ['    create_equipment_variant = {', f'        name = "{name}"',
                          f'        type = {equipment(code, True)}', '        modules = {']
                lines += [f'            {key} = {value}' for key, value in modules(code).items()]
                lines += ['        }', '    }']
        lines += [f'    set_air_oob = "JF_{tag}_air_{mode}"', '}']
    return '\n'.join(lines + [END, ''])


def oob(tag, bases, bba):
    lines = ['air_wings = {']
    for sid, wings in sorted(bases.items()):
        lines.append(f'    {sid} = {{')
        for command, name, code, count in wings:
            version = f' version_name = "{name}"' if bba and code != 'T1' else ''
            lines.append(f'        {equipment(code, bba)} = {{ owner = "{tag}"{version} amount = {count} }}'
                         f' # {command} / {name}')
        lines.append('    }')
    return '\n'.join(lines + ['}', ''])


def run(mod, data, write=False):
    def sync(path, body):
        if write and (not path.exists() or path.read_text(encoding='utf8') != body):
            path.write_text(body, encoding='utf8')
        assert path.read_text(encoding='utf8') == body, path

    with (data/'province_ids.csv').open(encoding='utf-8-sig') as f:
        states = {r['name']: int(r['state_id']) for r in csv.DictReader(f, delimiter=';')}
    forces = defaultdict(lambda: defaultdict(list))
    models = defaultdict(dict)
    totals, districts = Counter(), Counter()
    with (data/'air.csv').open(encoding='utf-8-sig') as f:
        for row in csv.DictReader(f, delimiter=';'):
            tag, command, city = (row[k] for k in ('tag', 'command', 'base'))
            sid = states[city]
            path = mod/f'history/states/{sid}-ND.txt'
            body = path.read_text(encoding='utf8')
            assert re.search(r'owner\s*=\s*(\w+)', body)[1] == tag, row
            if city in FIELDS and 'air_base =' not in body:
                body = body.replace('buildings = {', 'buildings = {\n            air_base = 2', 1)
                sync(path, body)
            capacity = int(re.search(r'air_base\s*=\s*(\d+)', body)[1]) * 200
            wings = forces[tag][sid]
            for item in row['aircraft'].split('|'):
                code, name, amount = item.split(':')
                assert code in 'F0 F1 F2 A0 A1 A2 B1 B2 H1 N1 T1'.split(), code
                assert name and not re.search(r'["{}#]', name) and int(amount) > 0
                previous = models[tag].setdefault(name, code)
                assert previous == code, name
                totals[tag] += int(amount)
                districts[command] += int(amount)
                count = (int(amount) + 99) // 100
                size, extra = divmod(int(amount), count)
                for i in range(count):
                    wings.append((command, name, code, size + (i < extra)))
            assert len(wings)*100 <= capacity, (city, capacity, wings)
    for tag, bases in forces.items():
        for bba, mode in ((True, 'bba'), (False, 'legacy')):
            sync(mod/f'history/units/JF_{tag}_air_{mode}.txt', oob(tag, bases, bba))
        path = mod/f'history/countries/{tag} - June.txt'
        old = path.read_text(encoding='utf8')
        assert old.count(BEGIN) == old.count(END) <= 1, tag
        before, _, rest = old.partition(BEGIN)
        after = rest.partition(END)[2].removeprefix('\n')
        assert 'set_air_oob' not in before + after, tag
        sync(path, before.rstrip('\n') + '\n' + history(tag, models[tag]) + after)
    print('Aircraft:', dict(totals), sum(totals.values()))
    print('Commands:', dict(districts))
    print('Bases:', sum(map(len, forces.values())), 'wings:', sum(len(w) for b in forces.values() for w in b.values()))


if __name__ == '__main__':
    if sys.argv[1:] not in (['build'], ['check']):
        raise SystemExit('usage: python tools/june_air.py build|check')
    run(ROOT/'june_front', ROOT/'data/map_ww2', sys.argv[1] == 'build')

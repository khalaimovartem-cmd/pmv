"""Check that splitting divisions into regiments loses no battalions and no units."""
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

from oob import DATA, FIELDS, units

# Battalions (infantry, cavalry) of the source formations.
STRENGTH = {
    'Pekhotnaya Diviziya': (16, 0), 'Strelkovaya Brigada': (8, 0),
    'Kavaleriyskaya Diviziya': (0, 4), 'Kavaleriyskaya Brigada': (0, 2),
    'Infanterie-Division': (12, 0), 'Reserve-Division': (12, 0), 'Landwehr-Division': (12, 0),
    'Landwehr-Brigade': (6, 0), 'Kavallerie-Division': (0, 4),
}


def check(mod):
    import csv
    table = units()
    with open(DATA / 'nd_1914_oob_units.csv', encoding='utf-8-sig') as file:
        saved = list(csv.DictReader(file))
    assert saved == [{k: str(r[k]) for k in FIELDS} for r in table], 'run tools/oob.py'
    with open(DATA / 'nd_1914_oob_divisions.csv', encoding='utf-8-sig') as file:
        source = {(r['tag'], r['division']): r['template'] for r in csv.DictReader(file)}
    totals = defaultdict(lambda: [0, 0])
    for r in table:
        if r['wave'] == '3':
            assert r['infantry'] == 3 or r['cavalry'] == 2, r
            continue
        totals[r['tag'], r['division']][0] += r['infantry']
        totals[r['tag'], r['division']][1] += r['cavalry']
    assert totals.keys() == source.keys()
    for key, value in totals.items():
        if key[0] != 'AUS':
            assert tuple(value) == STRENGTH[source[key]], (key, value)
    # Austria-Hungary follows the regimental table, rounded to 3 or 4 battalions.
    with open(DATA / 'nd_1914_ah_regiments.csv', encoding='utf-8-sig') as file:
        regiments = [r for r in csv.DictReader(file) if r['strength_unit'] == 'батальоны']
    listed = sum(int(r['strength']) for r in regiments)
    actual = sum(r['infantry'] for r in table if r['tag'] == 'AUS')
    assert abs(actual - listed) <= listed*.02, (actual, listed)
    assert max(Counter((r['tag'], r['unit']) for r in table).values()) == 1
    owner = {}
    for path in (mod / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        owner[int(re.search(r'\bid\s*=\s*(\d+)', body)[1])] = re.search(r'owner\s*=\s*(\w+)', body)[1]
    assert all(owner[r['state_id']] == r['tag'] for r in table)
    script = ''.join((mod / p).read_text(encoding='utf-8') for p in
                     ('common/scripted_effects/nd_1914_units.txt', 'events/nd_1914_events.txt'))
    placed = Counter(re.findall(r'name = \\"([^"\\]+)\\" division_template = \\"([^"\\]+)', script))
    # Reinforcements are written twice: for their state and for the fallback capital.
    late = {(r['tag'], r['unit']) for r in table if r['wave'] != '1' or r['division'] == '1. Landwehr-Division'}
    assert placed == Counter({(r['unit'], r['template']): 1 + ((r['tag'], r['unit']) in late) for r in table})
    print(f'OK: {len(source)} formations, {len(table)} units, Austro-Hungarian battalions {actual} of {listed}')


if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv) > 1 else DATA.parent / 'november_dawn')

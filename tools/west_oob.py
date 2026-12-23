"""Order of battle of the Western Front in August 1914, by regiment.

data/west/nd_1914_oob_divisions.csv names a town for every division, not a state: the map
of the Western Front has its own numbers. data/west/nd_1914_places.csv holds the coordinates
of these towns. Running this file checks both tables and prints the strength of each country.
"""
import csv
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'west'
START = date(1914, 8, 6)

# name -> (infantry battalions, cavalry battalions, support companies)
TEMPLATES = {
    'GER': {'Infanterie-Regiment': (3, 0, ['artillery', 'engineer']),
            'Reserve-Regiment': (3, 0, ['artillery', 'engineer']),
            'Landwehr-Regiment': (3, 0, ['artillery']),
            'Ersatz-Brigade': (4, 0, ['artillery']),
            'Kavallerie-Brigade': (0, 2, ['artillery'])},
    'FRA': {'Regiment d Infanterie': (3, 0, ['artillery', 'engineer']),
            'Regiment Colonial': (3, 0, ['artillery', 'engineer']),
            'Regiment d Afrique': (3, 0, ['artillery', 'engineer']),
            'Groupe de Chasseurs': (3, 0, ['engineer']),
            'Regiment de Reserve': (2, 0, ['artillery']),
            'Regiment Territorial': (3, 0, []),
            'Brigade de Cavalerie': (0, 2, ['artillery'])},
    'ENG': {'Infantry Brigade': (4, 0, ['artillery', 'engineer']),
            'Cavalry Brigade': (0, 3, ['artillery'])},
    'BEL': {'Regiment de Ligne': (3, 0, ['artillery']),
            'Regiment de Forteresse': (3, 0, []),
            'Brigade de Cavalerie': (0, 2, ['artillery'])},
    'HOL': {'Regiment Infanterie': (3, 0, ['artillery']), 'Cavaleriebrigade': (0, 3, [])},
    'SWI': {'Infanterieregiment': (3, 0, ['artillery'])},
}


def table(name):
    with open(DATA / name, encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def units():
    """One row for each regiment or brigade that appears on the map."""
    result = []
    for row in table('nd_1914_oob_divisions.csv'):
        for part in row['units'].split('; '):
            template, name = part.split('=')
            infantry, cavalry, _ = TEMPLATES[row['tag']][template]
            result.append({**{key: row[key] for key in ('tag', 'army', 'corps', 'division', 'place', 'arrival', 'start_experience')},
                           'unit': name, 'template': template, 'infantry': infantry, 'cavalry': cavalry})
    return result


def check():
    errors = []
    divisions, places = table('nd_1914_oob_divisions.csv'), {row['place']: row for row in table('nd_1914_places.csv')}
    listed = units()
    for what, counts in (('division', Counter((r['tag'], r['division']) for r in divisions)),
                         ('unit', Counter((r['tag'], r['unit']) for r in listed))):
        errors += [f'{what} twice: {key}' for key, count in counts.items() if count > 1]
    # The British and a few reinforcements land on allied soil, everybody else starts at home.
    for row in divisions:
        if row['place'] not in places:
            errors.append(f'{row["division"]}: unknown place {row["place"]}')
        elif row['tag'] != 'ENG' and places[row['place']]['owner'] != row['tag']:
            errors.append(f'{row["division"]}: {row["place"]} is foreign')
        if date.fromisoformat(row['arrival']) < START or not 0 <= float(row['start_experience']) <= .5:
            errors.append(f'{row["division"]}: arrival or experience')
        if {row['confidence'], row['place_confidence']} - set('ABC'):
            errors.append(f'{row["division"]}: confidence')
    errors += [f'unused place {name}' for name in places.keys() - {row['place'] for row in divisions}]
    for name, place in places.items():
        if not (0 <= float(place['lon']) <= 9 and 46 <= float(place['lat']) <= 53):
            errors.append(f'{name}: coordinates')
    total = defaultdict(Counter)
    for unit in listed:
        when = 'start' if unit['arrival'] == str(START) else 'later'
        total[unit['tag']].update({when: 1, 'infantry': unit['infantry'], 'cavalry': unit['cavalry']})
    for tag, count in total.items():
        print(tag, dict(count))
    print(len(divisions), 'formations,', len(listed), 'units; errors:', errors)
    return errors


if __name__ == '__main__':
    sys.exit(bool(check()))

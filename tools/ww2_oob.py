"""Order of battle of the Eastern Front on 22 June 1941, by regiment and brigade.

data/ww2/nd_1941_oob_divisions.csv names a town for every formation, not a state: the
Second World War mod has its own map. data/ww2/nd_1941_places.csv holds the coordinates of
these towns. strength is the share of the full establishment (men and equipment) at the start.
Running this file checks both tables and prints the strength of each country.
"""
import csv
import sys
from collections import Counter, defaultdict
from datetime import date
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data' / 'ww2'
START = date(1941, 6, 22)
# Countries that let the others start on their soil.
ALLIES = {'GER', 'FIN', 'ROM', 'HUN', 'SLO', 'ITA'}

# name -> ({battalion type: number}, support companies)
TEMPLATES = {
    'GER': {'Infanterie-Regiment': ({'infantry': 3}, ['artillery', 'engineer', 'anti_tank']),
            'Infanterie-Regiment (mot)': ({'motorized': 3}, ['artillery', 'engineer', 'anti_tank']),
            'SS-Infanterie-Regiment (mot)': ({'motorized': 3}, ['artillery', 'engineer', 'anti_tank']),
            'Panzer-Regiment': ({'light_armor': 1, 'medium_armor': 1}, ['engineer', 'recon']),
            'Schützen-Regiment': ({'motorized': 2}, ['artillery', 'engineer']),
            'Jäger-Regiment': ({'infantry': 3}, ['artillery', 'engineer', 'recon']),
            'Gebirgsjäger-Regiment': ({'mountaineers': 3}, ['artillery', 'engineer']),
            'Reiter-Brigade': ({'cavalry': 4}, ['artillery', 'recon']),
            'Sicherungs-Regiment': ({'infantry': 3}, [])},
    'SOV': {'Strelkovyi Polk': ({'infantry': 3}, ['artillery', 'anti_tank']),
            'Gornostrelkovyi Polk': ({'mountaineers': 2}, ['artillery']),
            'Motostrelkovyi Polk': ({'motorized': 3}, ['artillery']),
            'Tankovyi Polk': ({'light_armor': 2}, ['engineer']),
            'Kavaleriyskaya Brigada': ({'cavalry': 4}, ['artillery']),
            'Vozdushno-desantnaya Brigada': ({'paratrooper': 4}, [])},
    'FIN': {'Jalkaväkirykmentti': ({'infantry': 3}, ['artillery']),
            'Jääkäriprikaati': ({'infantry': 3}, ['engineer', 'recon']),
            'Ratsuväkiprikaati': ({'cavalry': 3}, ['artillery'])},
    'ROM': {'Regiment de Infanterie': ({'infantry': 3}, ['artillery']),
            'Brigada Munte': ({'mountaineers': 4}, ['artillery']),
            'Brigada de Cavalerie': ({'cavalry': 3}, ['artillery']),
            'Brigada de Fortificatii': ({'infantry': 4}, []),
            'Regiment Care de Lupta': ({'light_armor': 2}, []),
            'Vanatori Moto': ({'motorized': 2}, ['artillery'])},
    'HUN': {'Gépkocsizó Dandár': ({'motorized': 3}, ['artillery']),
            'Lovasdandár': ({'cavalry': 4}, ['artillery']),
            'Hegyi Dandár': ({'mountaineers': 4}, ['artillery'])},
    'SLO': {'Rychla Brigada': ({'motorized': 2}, ['artillery']),
            'Pesi Pluk': ({'infantry': 3}, ['artillery'])},
    'ITA': {'Reggimento Fanteria': ({'infantry': 3}, ['artillery']),
            'Reggimento Bersaglieri': ({'motorized': 3}, ['artillery']),
            'Reggimento Cavalleria': ({'cavalry': 2}, [])},
}


def table(name):
    with open(DATA / name, encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def units():
    """One row for each regiment or brigade that appears on the map."""
    result = []
    for row in table('nd_1941_oob_divisions.csv'):
        for part in row['units'].split('; '):
            template, name = part.split('=')
            battalions, _ = TEMPLATES[row['tag']][template]
            result.append({**{key: row[key] for key in ('tag', 'army', 'corps', 'division', 'place', 'arrival',
                                                        'start_experience', 'strength')},
                           'unit': name, 'template': template, 'battalions': battalions})
    return result


def check():
    errors = []
    divisions = table('nd_1941_oob_divisions.csv')
    places = {row['place']: row for row in table('nd_1941_places.csv')}
    listed = units()
    for what, counts in (('division', Counter((r['tag'], r['division']) for r in divisions)),
                         ('unit', Counter((r['tag'], r['unit']) for r in listed))):
        errors += [f'{what} twice: {key}' for key, count in counts.items() if count > 1]
    for row in divisions:
        name = row['division']
        if row['place'] not in places:
            errors.append(f'{name}: unknown place {row["place"]}')
        else:
            owner = places[row['place']]['owner']
            if owner != row['tag'] and not {owner, row['tag']} <= ALLIES:
                errors.append(f'{name}: {row["place"]} belongs to the enemy')
        if date.fromisoformat(row['arrival']) < START:
            errors.append(f'{name}: arrival')
        if not 0 <= float(row['start_experience']) <= .5 or not 0 < float(row['strength']) <= 1:
            errors.append(f'{name}: experience or strength')
        if {row['confidence'], row['place_confidence']} - set('ABC'):
            errors.append(f'{name}: confidence')
    errors += [f'unused place {name}' for name in places.keys() - {row['place'] for row in divisions}]
    for name, place in places.items():
        if not (18 <= float(place['lon']) <= 41 and 44 <= float(place['lat']) <= 70):
            errors.append(f'{name}: coordinates')
    total = defaultdict(Counter)
    for unit in listed:
        when = 'start' if unit['arrival'] == str(START) else 'later'
        total[unit['tag']].update({when: 1, **unit['battalions']})
    for tag, count in total.items():
        print(tag, dict(count))
    print(len(divisions), 'formations,', len(listed), 'units; errors:', errors)
    return errors


if __name__ == '__main__':
    sys.exit(bool(check()))

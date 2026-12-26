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
    # German regiments carry their share of the divisional artillery, reconnaissance and replacement battalion.
    # A panzer regiment fights with its motorcycle and rifle battalions: tanks alone have no organisation to attack for long.
    'GER': {'Infanterie-Regiment': ({'infantry': 4, 'artillery_brigade': 1}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Infanterie-Regiment (mot)': ({'motorized': 4}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'SS-Infanterie-Regiment (mot)': ({'motorized': 4}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Panzer-Regiment': ({'light_armor': 2, 'medium_armor': 2, 'motorized': 3}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'SS-Panzer-Regiment': ({'medium_armor': 3, 'motorized': 3}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'SS-Panzergrenadier-Regiment': ({'motorized': 5, 'artillery_brigade': 1}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Schützen-Regiment': ({'motorized': 3}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Jäger-Regiment': ({'infantry': 4, 'artillery_brigade': 1}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Gebirgsjäger-Regiment': ({'mountaineers': 4, 'artillery_brigade': 1}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Reiter-Brigade': ({'cavalry': 5}, ['artillery', 'engineer', 'recon']),
            'Sicherungs-Regiment': ({'infantry': 6}, ['artillery']),
            'Heerestruppen': ({'infantry': 2, 'artillery_brigade': 4}, ['engineer', 'anti_tank'])},
    'SOV': {'Strelkovyi Polk': ({'infantry': 3, 'artillery_brigade': 1}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Gornostrelkovyi Polk': ({'mountaineers': 2}, ['artillery']),
            'Motostrelkovyi Polk': ({'motorized': 3}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Tankovyi Polk': ({'light_armor': 3}, ['engineer', 'recon']),
            'Kavaleriyskaya Brigada': ({'cavalry': 4}, ['artillery']),
            'Vozdushno-desantnaya Brigada': ({'paratrooper': 3}, []),
            'Korpusnye Chasti': ({'infantry': 1, 'artillery_brigade': 4}, ['engineer', 'recon']),
            'Protivotankovaya Brigada': ({'infantry': 1, 'anti_tank_brigade': 3, 'artillery_brigade': 2}, ['engineer']),
            'Garnizon Ukrepraiona': ({'infantry': 2, 'artillery_brigade': 1}, []),
            'Pogranichnyi Otryad': ({'infantry': 2}, [])},
    'FIN': {'Jalkaväkirykmentti': ({'infantry': 3, 'artillery_brigade': 1}, ['artillery', 'engineer']),
            'Jääkäriprikaati': ({'infantry': 4}, ['engineer', 'recon']),
            'Ratsuväkiprikaati': ({'cavalry': 3}, ['artillery'])},
    'ROM': {'Regiment de Infanterie': ({'infantry': 3, 'artillery_brigade': 1}, ['artillery', 'engineer']),
            'Brigada Munte': ({'mountaineers': 5, 'artillery_brigade': 1}, ['artillery', 'engineer']),
            'Brigada de Cavalerie': ({'cavalry': 4}, ['artillery', 'recon']),
            'Brigada de Fortificatii': ({'infantry': 4}, []),
            'Regiment Care de Lupta': ({'light_armor': 2}, []),
            'Vanatori Moto': ({'motorized': 2}, ['artillery'])},
    'HUN': {'Gépkocsizó Dandár': ({'motorized': 4}, ['artillery', 'engineer', 'recon']),
            'Lovasdandár': ({'cavalry': 4}, ['artillery', 'recon']),
            'Hegyi Dandár': ({'mountaineers': 4}, ['artillery', 'engineer']),
            'Gyalogdandár': ({'infantry': 4, 'artillery_brigade': 1}, ['artillery', 'engineer'])},
    'SLO': {'Rychla Brigada': ({'motorized': 2}, ['artillery']),
            'Pesi Pluk': ({'infantry': 4, 'artillery_brigade': 1}, ['artillery', 'engineer'])},
    'ITA': {'Reggimento Fanteria': ({'infantry': 4, 'artillery_brigade': 1}, ['artillery', 'engineer', 'anti_tank', 'recon']),
            'Reggimento Bersaglieri': ({'motorized': 4}, ['artillery', 'engineer']),
            'Reggimento Cavalleria': ({'cavalry': 2}, [])},
}
# Men in a battalion and in a support company of the game
MEN = {kind: 1000 for kind in ('infantry', 'motorized', 'mountaineers', 'cavalry', 'paratrooper')}
MEN |= {kind: 500 for kind in ('light_armor', 'medium_armor', 'artillery_brigade', 'anti_tank_brigade')}
COMPANY = {'artillery': 500, 'recon': 500, 'engineer': 300, 'anti_tank': 300}


def men(battalions, support):
    return sum(MEN[kind] * count for kind, count in battalions.items()) + sum(COMPANY[kind] for kind in support)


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
        if not (16 <= float(place['lon']) <= 41 and 44 <= float(place['lat']) <= 70):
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

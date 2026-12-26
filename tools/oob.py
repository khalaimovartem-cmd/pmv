"""Split the divisional order of battle of August 1914 into regiments.

Infantry fights as regiments, cavalry as brigades. Russian and German divisions
are split evenly; Austro-Hungarian ones follow data/nd_1914_ah_regiments.csv.
Later German arrivals (wave 3) come from data/nd_1914_ger_arrivals.csv.
Reads data/nd_1914_oob_divisions.csv, build.py uses units(); running this file
refreshes data/nd_1914_oob_units.csv.
"""
import csv
import re
from collections import Counter, defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / 'data'
FIELDS = ['tag', 'army', 'corps', 'division', 'unit', 'template', 'state_id', 'city',
          'wave', 'arrival', 'start_experience', 'infantry', 'cavalry']

# name -> (infantry columns, cavalry columns, artillery battalions, support companies)
TEMPLATES = {
    'SOV': {'Pekhotnyi Polk': ([4], [], 0, ['artillery']),
            'Strelkovyi Polk': ([2, 2], [], 0, ['artillery']),
            'Kavaleriyskaya Brigada': ([], [2], 0, ['artillery'])},
    # Balance: more guns than the real 72 field and 16 heavy guns of two regimental pairs. A regiment without its
    # own guns was weaker here than an Austrian one, see check_balance.py.
    'GER': {'Infanterie-Regiment': ([3], [], 1, ['artillery', 'engineer']),
            'Reserve-Regiment': ([3], [], 0, ['artillery', 'engineer']),
            'Landwehr-Regiment': ([3], [], 0, ['artillery']),
            'Kavallerie-Brigade': ([], [2], 0, ['artillery'])},
    'AUS': {'Infanterieregiment': ([4], [], 0, ['artillery']),
            'Infanterieregiment zu 3 Bataillonen': ([3], [], 0, ['artillery']),
            'Landwehr-Honved-Regiment': ([3], [], 0, ['artillery']),
            'Landsturm-Regiment': ([3], [], 0, []),
            'Landsturm-Regiment zu 4 Bataillonen': ([4], [], 0, []),
            'Kavalleriebrigade': ([], [2], 0, ['artillery'])},
    'TUR': {'Piyade Alayi': ([3], [], 0, ['artillery']),
            'Suvari Tugayi': ([], [2], 0, [])},
    'ROM': {'Regiment de Infanterie': ([3], [], 0, ['artillery']),
            'Brigada de Cavalerie': ([], [2], 0, ['artillery'])},
    'SER': {'Pesadijski Puk': ([3], [], 0, ['artillery'])},
}
TEMPLATES['MNT'] = TEMPLATES['SER']

# Divisional name in the source table -> its regiments or brigades.
SPLIT = {
    'Pekhotnaya Diviziya': ['Pekhotnyi Polk'] * 4,
    'Strelkovaya Brigada': ['Strelkovyi Polk'] * 2,
    'Kavaleriyskaya Diviziya': ['Kavaleriyskaya Brigada'] * 2,
    'Kavaleriyskaya Brigada': ['Kavaleriyskaya Brigada'],
    'Infanterie-Division': ['Infanterie-Regiment'] * 4,
    'Reserve-Division': ['Reserve-Regiment'] * 4,
    'Landwehr-Division': ['Landwehr-Regiment'] * 4,
    'Landwehr-Brigade': ['Landwehr-Regiment'] * 2,
    'Kavallerie-Division': ['Kavallerie-Brigade'] * 2,
    'Infanterietruppendivision': ['Infanterieregiment', 'Infanterieregiment zu 3 Bataillonen'] * 2,
    'Landwehr-Honved-Division': ['Landwehr-Honved-Regiment'] * 4,
    'Kavallerietruppendivision': ['Kavalleriebrigade'] * 2,
    'Landsturm-Brigade': ['Landsturm-Regiment'] * 2,
    'Divizie de Infanterie': ['Regiment de Infanterie'] * 4,
    'Divizie de Cavalerie': ['Brigada de Cavalerie'] * 2,
    'Pesadijska Divizija': ['Pesadijski Puk'] * 4,
}

# Table district -> game state, used when no corps rule below applies.
DISTRICTS = {
    45: 175, 88: 151, 89: 162, 91: 158, 764: 176, 5: 5, 67: 139, 86: 130, 188: 116,
    763: 118, 807: 128, 909: 5, 10: 10, 11: 11, 90: 80, 92: 82, 93: 87, 94: 68, 95: 56,
    97: 69, 98: 73, 111: 22, 195: 18, 199: 93, 814: 55, 78: 112, 189: 50, 192: 108, 231: 82, 808: 12,
}
# (tag, table district, corps) -> assembly area. Estimates after the notes in the table.
CORPS = {
    ('SOV', 814, 'IV'): 54, ('SOV', 814, 'Армейские части'): 54,
    ('SOV', 97, 'II'): 70, ('SOV', 97, 'VI'): 71, ('SOV', 98, 'XV'): 71, ('SOV', 98, 'Конница'): 72,
    ('SOV', 92, 'XIV'): 81, ('SOV', 92, 'XXV'): 83, ('SOV', 92, 'XIX'): 83,
    ('SOV', 93, 'V'): 85, ('SOV', 93, 'XVII'): 85, ('SOV', 93, 'XXI'): 86, ('SOV', 93, 'XI'): 86,
    ('SOV', 93, 'X'): 88, ('SOV', 199, 'VIII'): 94,
    ('GER', 5, 'XVII'): 123, ('GER', 5, 'I резервный'): 120,
    ('AUS', 88, 'I'): 152, ('AUS', 88, 'V'): 154, ('AUS', 88, 'Конница'): 154,
    ('AUS', 91, 'X'): 155, ('AUS', 91, 'XVII'): 155, ('AUS', 91, 'II'): 156, ('AUS', 91, 'IX'): 156,
    ('AUS', 89, 'Ландштурм'): 164, ('AUS', 91, 'VI'): 157, ('AUS', 91, 'XIV'): 161, ('AUS', 89, 'Конница'): 160,
}
# Single formations whose place differs from the rest of their corps.
PLACES = {
    '1-я кавалерийская дивизия': 54, '2-я пехотная дивизия': 74,
    '7-я кавалерийская дивизия': 85, '1-я Донская казачья дивизия': 85,
    '4-я Донская казачья дивизия': 85, '5-я Донская казачья дивизия': 85,
    '2-я отдельная кавалерийская бригада': 85, '3-я отдельная кавалерийская бригада': 85,
    '61-я пехотная дивизия': 85, '9-я кавалерийская дивизия': 88,
    '10-я кавалерийская дивизия': 88, '11-я кавалерийская дивизия': 88,
    '1. Infanterie-Division': 119, '2. Infanterie-Division': 117, '1. Kavallerie-Division': 119,
    '41. Infanterie-Division': 122, '3. Reserve-Division': 129, '6. Landwehr-Brigade': 120,
    '70. Landwehr-Brigade': 123, 'Ersatz-Brigade Graudenz': 127,
    # Eastern reserve, see check_balance.py
    '9. Infanterie-Division': 130, '10. Infanterie-Division': 128, '9. Reserve-Division': 130,
    '11. Infanterie-Division': 138, '12. Infanterie-Division': 139, '11. Reserve-Division': 139, '12. Reserve-Division': 139,
    '23. Infanterie-Division': 140, '32. Infanterie-Division': 140, '23. Reserve-Division': 129, '24. Reserve-Division': 129,
    '24. Infanterie-Division': 124, '40. Infanterie-Division': 127, '7. Infanterie-Division': 126, '8. Infanterie-Division': 126,
    '7. Reserve-Division': 127, '22. Reserve-Division': 5,
    '5. Bayerische Infanterie-Division': 140, '6. Bayerische Infanterie-Division': 139,
    '4. Ersatz-Division': 126, '8. Ersatz-Division': 124, '10. Ersatz-Division': 130, '19. Ersatz-Division': 138,
    'Korps Posen': 130, 'Korps Breslau': 139, 'Landwehr-Division Bredow': 128, 'Division Menges': 140,
    '11. Infanterietruppendivision': 237, '43. Landwehr-Infanterietruppendivision': 160,
    '20. Honvéd-Infanteriedivision': 163, '11. Honvéd-Kavalleriedivision': 157,
    '6. Kavallerietruppendivision': 157,
}

# https://en.wikipedia.org/wiki/German_Army_order_of_battle_(1914) and the division articles.
GERMAN = {
    '1. Infanterie-Division': (['Grenadier-Regiment Nr. 1', 41, 'Grenadier-Regiment Nr. 3', 43], 'Infanterie-Regiment'),
    '2. Infanterie-Division': (['Grenadier-Regiment Nr. 4', 44, 'Füsilier-Regiment Nr. 33', 45], 'Infanterie-Regiment'),
    '35. Infanterie-Division': ([21, 61, 141, 176], 'Infanterie-Regiment'),
    '36. Infanterie-Division': ([129, 175, 'Grenadier-Regiment Nr. 5', 128], 'Infanterie-Regiment'),
    '37. Infanterie-Division': ([147, 151, 146, 150], 'Infanterie-Regiment'),
    '41. Infanterie-Division': ([18, 59, 148, 152], 'Infanterie-Regiment'),
    '1. Reserve-Division': ([1, 3, 18, 59], 'Reserve-Infanterie-Regiment'),
    '3. Reserve-Division': ([2, 9, 34, 49], 'Reserve-Infanterie-Regiment'),
    '36. Reserve-Division': ([21, 61, 'Infanterie-Regiment Nr. 54', 5], 'Reserve-Infanterie-Regiment'),
    '35. Reserve-Division': ([2, 9, 19, 107], 'Landwehr-Infanterie-Regiment'),
    '9. Infanterie-Division': ([19, 395, 'Grenadier-Regiment Nr. 7', 154], 'Infanterie-Regiment'),
    '10. Infanterie-Division': (['Grenadier-Regiment Nr. 6', 47, 50, 398], 'Infanterie-Regiment'),
    '11. Infanterie-Division': (['Grenadier-Regiment Nr. 10', 'Füsilier-Regiment Nr. 38', 'Grenadier-Regiment Nr. 11', 51], 'Infanterie-Regiment'),
    '12. Infanterie-Division': ([23, 62, 63, 157], 'Infanterie-Regiment'),
    '23. Infanterie-Division': (['Grenadier-Regiment Nr. 100', 'Grenadier-Regiment Nr. 101', 'Schützen-Regiment Nr. 108', 182], 'Infanterie-Regiment'),
    '32. Infanterie-Division': ([102, 103, 177, 178], 'Infanterie-Regiment'),
    '24. Infanterie-Division': ([139, 179, 106, 107], 'Infanterie-Regiment'),
    '40. Infanterie-Division': ([104, 181, 133, 134], 'Infanterie-Regiment'),
    '7. Infanterie-Division': ([26, 27, 66, 165], 'Infanterie-Regiment'),
    '8. Infanterie-Division': (['Füsilier-Regiment Nr. 36', 93, 72, 153], 'Infanterie-Regiment'),
    '5. Bayerische Infanterie-Division': ([7, 14, 19, 21], 'Kgl. Bayer. Infanterie-Regiment'),
    '6. Bayerische Infanterie-Division': ([6, 10, 11, 13], 'Kgl. Bayer. Infanterie-Regiment'),
    '7. Reserve-Division': ([27, 36, 66, 72], 'Reserve-Infanterie-Regiment'),
    '9. Reserve-Division': ([6, 7, 19, 98], 'Reserve-Infanterie-Regiment'),
    '11. Reserve-Division': ([10, 11, 'Infanterie-Regiment Nr. 156', 155], 'Reserve-Infanterie-Regiment'),
    '12. Reserve-Division': ([22, 23, 38, 51], 'Reserve-Infanterie-Regiment'),
    '22. Reserve-Division': ([32, 71, 82, 94], 'Reserve-Infanterie-Regiment'),
    '23. Reserve-Division': (['Reserve-Grenadier-Regiment Nr. 100', 101, 102, 103], 'Reserve-Infanterie-Regiment'),
    '24. Reserve-Division': ([104, 106, 107, 133], 'Reserve-Infanterie-Regiment'),
}
GUARDS = {
    '1-я гвардейская пехотная дивизия': ['Преображенский', 'Семёновский', 'Измайловский', 'Егерский'],
    '2-я гвардейская пехотная дивизия': ['Московский', 'Гренадерский', 'Павловский', 'Финляндский'],
    '3-я гвардейская пехотная дивизия': ['Литовский', 'Кексгольмский', 'Санкт-Петербургский', 'Волынский'],
}
GRENADIERS = ['Екатеринославский', 'Ростовский', 'Перновский', 'Несвижский', 'Киевский', 'Таврический',
              'Самогитский', 'Московский', 'Сибирский', 'Малороссийский', 'Фанагорийский', 'Астраханский']


def names(division, count):
    """Historical names of the parts. Numbers follow the pattern 4N-3 ... 4N."""
    if division in GERMAN:
        numbers, kind = GERMAN[division]
        return [n if isinstance(n, str) else f'{kind} Nr. {n}' for n in numbers]
    if division in GUARDS:
        return [f'Л.-гв. {n} полк' for n in GUARDS[division]]
    if match := re.fullmatch(r'(\d+)-я гренадерская дивизия', division):
        first = 4*int(match[1]) - 4
        return [f'{first+i+1}-й гренадерский {GRENADIERS[first+i]} полк' for i in range(4)]
    if match := re.fullmatch(r'(\d+)-я пехотная дивизия', division):
        first = 4*int(match[1]) - 3
        return [f'{first+i}-й пехотный полк' for i in range(4)]
    if match := re.fullmatch(r'(?:(\d+)-я |Гвардейская )(Финляндская )?стрелковая бригада', division):
        first = 4*int(match[1] or 1) - 3
        kind = 'Финляндские стрелковые' if match[2] else 'стрелковые' if match[1] else 'л.-гв. стрелковые'
        return [f'{first+i}-й и {first+i+1}-й {kind} полки' for i in (0, 2)]
    if count == 1:
        return [division]
    kind = 'бригада' if 'кавалер' in division or 'казач' in division or 'aval' in division else 'полк'
    return [f'{division}, {i}-{"я" if kind == "бригада" else "й"} {kind}' for i in range(1, count+1)]


def austrian():
    """Division -> [(unit, template)] from the regimental table.

    Single battalions join the weakest regiment of their brigade, three or more
    form their own unit. Units keep 3 or 4 battalions, larger regiments are halved.
    """
    brigades = defaultdict(list)
    with open(DATA / 'nd_1914_ah_regiments.csv', encoding='utf-8-sig') as file:
        for r in csv.DictReader(file):
            division = r['division']
            # The two Landsturm divisions are listed by brigades in the main table.
            if division.endswith('Landsturm-Division'):
                division += f", {r['brigade'].split()[0]} бригада"
            brigades[division, r['brigade']].append((r['unit'], int(r['strength']), r['strength_unit']))
    result = defaultdict(list)
    for (division, brigade), parts in brigades.items():
        if parts[0][2] == 'эскадроны':
            result[division].append((f'{brigade}. Kavalleriebrigade', 'Kavalleriebrigade'))
            continue
        regiments = [[name, n] for name, n, _ in parts if n > 1]
        singles = [name for name, n, _ in parts if n == 1]
        if len(singles) > 2:
            for i in range(0, len(singles), 3):
                group = singles[i:i+3]
                numbers = ', '.join(name.split('Nr. ')[1] for name in group)
                regiments.append([f'k.u.k. Feldjägerbataillone Nr. {numbers}', len(group)])
        else:
            for _ in singles:
                min(regiments, key=lambda r: r[1])[1] += 1
        listed = {name: n for name, n, _ in parts}
        for name, n in regiments:
            if listed.get(name, 0) > 4:
                halves = [(f'{name}, I–III батальоны', 3), (f'{name}, с IV батальона', n-3)]
            else:
                halves = [(name, n)]
            for unit, size in halves:
                four = size > 3
                if 'Landsturm' in unit:
                    template = 'Landsturm-Regiment zu 4 Bataillonen' if four else 'Landsturm-Regiment'
                elif four:
                    template = 'Infanterieregiment'
                elif 'Landwehr' in unit or 'Honvéd' in unit:
                    template = 'Landwehr-Honved-Regiment'
                else:
                    template = 'Infanterieregiment zu 3 Bataillonen'
                result[division].append((unit, template))
    return result


def place(row):
    district = int(row['state_id'])
    return PLACES.get(row['division'],
                      CORPS.get((row['tag'], district, row['corps']), DISTRICTS.get(district)))


def units():
    with open(DATA / 'map/cities.csv', encoding='utf-8-sig') as file:
        towns = {int(r['id']): r['city'] for r in csv.DictReader(file, delimiter=';')}
    with open(DATA / 'nd_1914_oob_divisions.csv', encoding='utf-8-sig') as file:
        divisions = list(csv.DictReader(file))
    regiments = austrian()
    result = []
    for row in divisions:

        state = place(row)
        if row['tag'] == 'AUS':
            parts = regiments[row['division']]
        else:
            templates = SPLIT[row['template']]
            parts = list(zip(names(row['division'], len(templates)), templates, strict=True))
        assert parts, row['division']
        for name, template in parts:
            infantry, cavalry, *_ = TEMPLATES[row['tag']][template]
            result.append({
                **{k: row[k] for k in ('tag', 'army', 'corps', 'division', 'wave', 'arrival', 'start_experience')},
                'unit': name, 'template': template, 'state_id': state, 'city': towns[state],
                'infantry': sum(infantry), 'cavalry': sum(cavalry)})
    return result + arrivals(towns)


def arrivals(towns):
    """German divisions moved from the Western Front, listed by regiment."""
    result = []
    position = Counter()
    with open(DATA / 'nd_1914_ger_arrivals.csv', encoding='utf-8-sig') as file:
        for r in csv.DictReader(file):
            pattern = SPLIT[r['template']]
            template = pattern[position[r['division']] % len(pattern)]
            position[r['division']] += 1
            infantry, cavalry, *_ = TEMPLATES['GER'][template]
            result.append({
                **{k: r[k] for k in ('corps', 'division', 'unit', 'arrival', 'start_experience')},
                'tag': 'GER', 'army': 'С Западного фронта', 'wave': '3', 'template': template,
                'state_id': int(r['state_id']), 'city': towns[int(r['state_id'])],
                'infantry': sum(infantry), 'cavalry': sum(cavalry)})
    return result


if __name__ == '__main__':
    table = units()
    with open(DATA / 'nd_1914_oob_units.csv', 'w', encoding='utf-8-sig', newline='') as file:
        writer = csv.DictWriter(file, FIELDS, lineterminator='\n')
        writer.writeheader()
        writer.writerows(table)
    print(len(table), 'units')

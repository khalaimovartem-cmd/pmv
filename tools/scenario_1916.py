"""The second scenario: 1 January 1916.

Everything that differs from August 1914 is here: the line of the front, occupied states, armies, completed
focuses, technologies and stocks. The base (map, countries, trees, events) is shared with the first scenario.

- FRONT and ISONZO are lines on the map in degrees. Provinces west of FRONT belong to the Central Powers, so the
  scenario survives any change of the province grid.
- Armies come from data/nd_1916_corps.csv: corps stand in the order from north to south, SECTORS gives
  every army its part of the line. Codes of the divisions are explained in FORMATIONS.
- FOCUSES lists what every country has completed. The game marks them without a reward (unlock_national_focus),
  and the lasting part of the reward (spirits, factories, flags) is copied from the trees by lasting().

build.py calls country() while it writes the history files, states() from build_map.py, write() at the end.
"""
import csv
import datetime
import math
import re
import textwrap
from collections import Counter, defaultdict

import numpy as np

from conditions import CITIES, ROOT
from geography import pixel
from map_grid import TAGS
from oob import DATA, SPLIT as SPLIT_1914, TEMPLATES, austrian, names
from tech import AIR_BASES
from tech_tree import START, T

START_DATE = datetime.date(1916, 1, 1)
HISTORY = '1915.12.31'  # dated blocks of the history files; not later than the bookmark
FLAG = 'nd_scenario_1916'
FOCUS_DIR = ROOT + '/build/focus/november_dawn/common/national_focus'

# ---------------------------------------------------------------- the front
# North to south: Gulf of Riga, the Dvina, Dvinsk, lakes, Smorgon, Baranovichi, Pinsk, the Styr, Ikva and Strypa, Bukovina.
FRONT = [(23.50, 57.85), (23.50, 56.97), (23.80, 56.87), (23.95, 56.80), (24.55, 56.75), (25.16, 56.62), (25.45, 56.50),
         (25.90, 56.41), (26.20, 56.22), (26.40, 55.97), (26.40, 55.82), (26.60, 55.60), (26.68, 55.40), (26.88, 55.10),
         (26.82, 54.85), (26.34, 54.48), (26.32, 54.31), (26.05, 53.90), (26.12, 53.60), (26.20, 53.13), (25.98, 52.70),
         (25.90, 52.50), (26.25, 52.12), (26.05, 51.85), (25.90, 51.30), (25.70, 51.10), (25.75, 50.72), (25.85, 50.42),
         (25.62, 50.15), (25.42, 49.87), (25.35, 49.60), (25.32, 49.32), (25.42, 49.06), (25.45, 48.86), (25.72, 48.64),
         (25.98, 48.52), (26.08, 48.37), (26.16, 48.20)]
# Italy holds Caporetto, Cormons and Monfalcone. The part west of 13.5 is the old frontier in the Alps.
ISONZO = [(12.45, 46.68), (13.00, 46.62), (13.45, 46.55), (13.55, 46.42), (13.60, 46.25), (13.64, 46.08), (13.56, 45.94), (13.58, 45.78), (13.57, 45.70)]
AUSTRIAN_ZONE = 'Люблин Кельцы Радом Ивангород Холм Замостье Сандомир Ковель Луцк Дубно Ровно Сарны'.split()
# Whole states: city -> (owner or None, controller). The remnants of the Serbian army and its government are in
# Scutari; the Albanian principality has fallen apart, and the rest of the Albanian coast is off the map.
WHOLE = {'Белград': (None, 'AUS'), 'Крагуевац': (None, 'AUS'), 'Ужице': (None, 'AUS'),
         'Ниш': (None, 'BUL'), 'Приштина': (None, 'BUL'), 'Шкодер': ('SER', 'SER')}
CENTRAL, ENTENTE = ('GER', 'AUS', 'TUR', 'BUL'), ('SOV', 'SER', 'MNT', 'ITA')
ENEMY = {**dict.fromkeys(CENTRAL, ENTENTE), **dict.fromkeys(ENTENTE, CENTRAL)}

# army -> (side, latitudes of its part of the line)
SECTORS = {
    '12-я армия': (57.00, 56.60), '5-я армия': (56.60, 55.68), '1-я армия': (55.68, 55.25), '2-я армия': (55.25, 54.38),
    '10-я армия': (54.38, 53.75), '4-я армия': (53.75, 52.95), '3-я армия': (52.95, 51.60), '8-я армия': (51.60, 50.30),
    '11-я армия': (50.30, 49.60), '7-я армия': (49.60, 48.86), '9-я армия': (48.86, 48.20)}
SECTORS_CENTRAL = {
    '8-я армия': (57.00, 56.35), 'Группа Шольца': (56.35, 55.45), '10-я армия': (55.45, 54.25), '12-я армия': (54.25, 53.75),
    '9-я армия': (53.75, 53.35), 'Группа Войрша': (53.35, 52.55), 'Бугская армия': (52.55, 51.75),
    'Группа Линзингена': (51.75, 51.05), '4-я армия': (51.05, 50.50), '1-я армия': (50.50, 50.15), '2-я армия': (50.15, 49.60),
    'Южная армия': (49.60, 49.10), '7-я армия': (49.10, 48.20)}

# ---------------------------------------------------------------- formations
SPLIT = SPLIT_1914 | {'Strelkovaya Diviziya': ['Strelkovyi Polk 1916'] * 4, 'Latyshskaya Brigada': ['Strelkovyi Polk 1916'] * 2,
                      'Infanterie-Division zu 3 Regimentern': ['Infanterie-Regiment'] * 3,
                      'Landwehr-Division zu 3 Regimentern': ['Landwehr-Regiment'] * 3, 'Legion': ['Landwehr-Honved-Regiment']}
NEW_TEMPLATES = {'SOV': {'Strelkovyi Polk 1916': ([3], [], 0, ['artillery', 'engineer'])}}
# code pattern -> (name, kind)
FORMATIONS = {
    'SOV': [(r'(\d+)', '{}-я пехотная дивизия', 'Pekhotnaya Diviziya'), (r'(\d)г', '{}-я гренадерская дивизия', 'Pekhotnaya Diviziya'),
            (r'(\d)гв', '{}-я гвардейская пехотная дивизия', 'Pekhotnaya Diviziya'),
            (r'(\d+)сс', '{}-я Сибирская стрелковая дивизия', 'Pekhotnaya Diviziya'),
            (r'(\d)ф', '{}-я Финляндская стрелковая дивизия', 'Strelkovaya Diviziya'), (r'(\d)с', '{}-я стрелковая дивизия', 'Strelkovaya Diviziya'),
            (r'(\d)з', '{}-я Заамурская пограничная дивизия', 'Strelkovaya Diviziya'), (r'(\d)лат', '{}-я Латышская стрелковая бригада', 'Latyshskaya Brigada'),
            (r'(\d+)к', '{}-я кавалерийская дивизия', 'Kavaleriyskaya Diviziya'), (r'(\d)кк', '{}-я Кубанская и Терская казачья дивизия', 'Kavaleriyskaya Diviziya'),
            (r'(\d)дк', '{}-я Донская казачья дивизия', 'Kavaleriyskaya Diviziya'), (r'дик', 'Кавказская туземная конная дивизия', 'Kavaleriyskaya Diviziya')],
    'GER': [(r'(\d+)', '{}. Infanterie-Division', None), (r'(\d)B', '{}. Bayerische Infanterie-Division', 'Infanterie-Division'), (r'(\d+)G', '{}. Garde-Infanterie-Division', None),
            (r'(\d+)R', '{}. Reserve-Division', 'Reserve-Division'), (r'(\d+)L', '{}. Landwehr-Division', 'Landwehr-Division zu 3 Regimentern'),
            (r'(\d)K', '{}. Kavallerie-Division', 'Kavallerie-Division')],
    'AUS': [(r'(\d+)', '{}. Infanterietruppendivision', 'Infanterietruppendivision'), (r'(\d+)H', '{}. Honvéd-Infanteriedivision', 'Landwehr-Honved-Division'),
            (r'(\d+)S', '{}. Landwehr-Infanterietruppendivision', 'Landwehr-Honved-Division'), (r'(\d+)K', '{}. Kavallerietruppendivision', 'Kavallerietruppendivision'),
            (r'(\d+)HK', '{}. Honvéd-Kavalleriedivision', 'Kavallerietruppendivision'), (r'(\d)leg', '{}. Brigade der Polnischen Legion', 'Legion')],
}
KINDS = {'Сибирская': 'й Сибирский стрелковый полк', 'Финляндская': 'й Финляндский стрелковый полк', 'Заамурская': 'й Заамурский пограничный полк',
         'я стрелковая': 'й стрелковый полк', 'Латышская': 'й Латышский стрелковый полк'}
# Fronts without a table of corps: (tag, place, template, experience, number). @TAG means the frontier with that country.
ESTIMATES = [
    ('ITA', '@Изонцо', 'Reggimento di Fanteria', .2, 84), ('ITA', 'Удине', 'Brigata di Cavalleria', .1, 6), ('ITA', 'Венеция', 'Reggimento di Fanteria', .1, 8),
    ('BUL', '@SER', 'Pehoten Polk', .35, 6), ('BUL', 'Приштина', 'Pehoten Polk', .35, 10), ('BUL', 'Ниш', 'Pehoten Polk', .35, 6),
    ('BUL', 'София', 'Pehoten Polk', .3, 10), ('BUL', 'София', 'Konna Brigada', .3, 2), ('BUL', 'Пловдив', 'Pehoten Polk', .3, 10),
    ('BUL', 'Русе', 'Pehoten Polk', .3, 8), ('BUL', 'Варна', 'Pehoten Polk', .3, 6), ('BUL', 'Видин', 'Pehoten Polk', .3, 4), ('BUL', 'Бургас', 'Pehoten Polk', .3, 4),
    # Neutral until August 1916: the frontier with Hungary and with Bulgaria, two divisions towards the Prut.
    ('ROM', '@AUS', 'Regiment de Infanterie', .1, 32), ('ROM', '@BUL', 'Regiment de Infanterie', .1, 20), ('ROM', 'Бухарест', 'Regiment de Infanterie', .1, 12),
    ('ROM', 'Бухарест', 'Brigada de Cavalerie', .1, 4), ('ROM', 'Яссы', 'Regiment de Infanterie', .1, 8), ('ROM', 'Плоешти', 'Regiment de Infanterie', .1, 8),
    ('TUR', 'Странджа', 'Piyade Alayi', .3, 9), ('TUR', 'Странджа', 'Suvari Tugayi', .3, 1), ('TUR', 'Синоп', 'Piyade Alayi', .2, 3),
    ('MNT', '@AUS', 'Pesadijski Puk', .3, 12), ('SER', 'Шкодер', 'Pesadijski Puk', .5, 10)]
EQUIPMENT = {'SOV': .85, 'AUS': .95, 'SER': .35, 'MNT': .5}  # share of the weapons in the regiments, 1 for the others

# ---------------------------------------------------------------- countries
# stability, war support, laws, rifles, guns, trains, factories on rifles and guns
C = {
    'SOV': (.40, .55, 'extensive_conscription war_economy', 6000, 300, 450, (14, 8)),
    'GER': (.70, .75, 'extensive_conscription war_economy', 45000, 2500, 750, (26, 16)),
    'AUS': (.42, .55, 'extensive_conscription war_economy', 15000, 500, 420, (10, 7)),
    'ITA': (.50, .55, 'extensive_conscription war_economy', 8000, 200, 150, (4, 3)),
    'TUR': (.40, .55, 'extensive_conscription war_economy', 5000, 100, 60, (2, 1)),
    'BUL': (.55, .65, 'extensive_conscription war_economy', 8000, 150, 80, (3, 1)),
    'ROM': (.60, .50, 'limited_conscription partial_economic_mobilisation', 9000, 200, 120, (3, 2)),
}
# Technologies on top of START; earlier models of the same row are added by themselves.
TECH = {
    'SOV': 'nd_grenades_1915 nd_cavalry_1915 nd_engineers_1915 nd_masks_1915 nd_fighter_1915 nd_war_science_1915 nd_armoured_train_1915 nd_shells_1915',
    'GER': 'nd_grenades_1915 nd_machine_guns_1915 nd_trench_raids_1915 nd_engineers_1915 nd_signals_1915 nd_logistics_1915 nd_shells_1915 nd_siege_mortars_1915 '
           'nd_gas_1915 nd_masks_1915 nd_fighter_1915 nd_synchroniser_1915 nd_radio_intercept_1915 nd_trench_lines_1915 nd_war_science_1915 nd_shell_lines_1915 nd_war_industry_1915',
    'AUS': 'nd_grenades_1915 nd_machine_guns_1915 nd_engineers_1915 nd_shells_1915 nd_siege_mortars_1915 nd_masks_1915 nd_fighter_1915 nd_trench_lines_1915 nd_shell_lines_1915',
    'ITA': 'nd_grenades_1915 nd_engineers_1915 nd_shells_1915 nd_fighter_1915 nd_shell_lines_1915',
    'BUL': 'nd_grenades_1915 nd_machine_guns_1915 nd_masks_1915', 'TUR': 'nd_grenades_1915 nd_machine_guns_1915',
    'ROM': 'nd_grenades_1915', 'SER': 'nd_grenades_1915',
}
AEROPLANES = {'SOV': (250, 60), 'GER': (200, 80), 'AUS': (120, 30), 'ITA': (120, 20), 'ROM': (40, 0), 'BUL': (20, 0), 'TUR': (10, 0)}  # scouts, fighters
AIRFIELDS = {**AIR_BASES, 'SOV': [CITIES[n] for n in ('Двинск', 'Минск', 'Ровно', 'Киев')], 'GER': [CITIES[n] for n in ('Кёнигсберг', 'Ковно', 'Вильно', 'Варшава')],
             'AUS': [CITIES[n] for n in ('Краков', 'Львов', 'Луцк')], 'ITA': [CITIES['Удине']]}

# ---------------------------------------------------------------- focus trees
FOCUSES = {
    'SOV': '''general_mobilization sacred_union galicia_first war_economy warsaw_ivangorod prohibition caucasus_front foreign_orders carpathian_battle
              private_industry straits great_retreat special_council prorogue_duma tsar_stavka''',
    'GER': '''mobilisation defend_prussia burgfrieden raw_materials ninth_army haber_bosch east_first war_loans gorlice bread_cards vilna_pincers silesian_mines
              constantinople ober_ost krupp_artillery siege_law gas_regiments''',
    'AUS': '''general_mobilisation second_army_galicia krasnik hold_przemysl polish_legions punitive_expedition carpathian_winter emperors_manifesto may_offensive
              war_service_law rule_by_decree skoda_works isonzo_line black_yellow_offensive landsturm steyr_rifles fourth_invasion serbian_government alpine_troops''',
    'SER': '''third_call cer government_in_nish kragujevac french_shells raid_srem abandon_belgrade nish_declaration foreign_hospitals danube_convoys coalition_cabinet
              yugoslav_committee trust_allies danube_line ox_carts albanian_golgotha''',
    'ITA': '''neutrality sacred_egoism empty_depots terni_steel talks_with_london talks_with_vienna fiat_ansaldo radiant_days national_loan treaty_of_london
              war_on_austria isonzo industrial_mobilisation cadorna_hammer censorship white_war english_coal heavy_guns''',
    'BUL': '''strict_neutrality personal_rule tobacco berlin_loan sofia_arsenal radoslavov_majority entente_notes pernik_coal two_auctions macedonian_volunteers
              danube_road secret_convention strike_serbia jail_the_tribune morava nation_in_greatcoats''',
    'ROM': '''crown_council bratianu_cabinet russian_accord prahova_oil new_king watchful_waiting grain_to_berlin bucharest_arsenal latin_sisters national_action
              czernin_offers new_regiments cultural_league landlords_first moldavian_railways''',
}
TREE = {'SOV': 'nd_rus', 'GER': 'nd_ger', 'AUS': 'nd_aus', 'SER': 'nd_ser', 'ITA': 'nd_ita', 'BUL': 'nd_bul', 'ROM': 'nd_rom'}
PREFIX = {'SOV': 'ND_RUS_'} | {t: f'ND_{t}_' for t in TREE if t != 'SOV'}
# Events that have already happened.
FLAGS = {'SOV': 'lvov_taken shell_crisis sarikamish salient_broken duma_crisis warsaw_lost rail_crisis command_crisis', 'GER': 'front_dispute shell_crisis',
         'AUS': 'galicia_lost food_crisis', 'SER': 'kolubara typhus sofia retreat army_lives', 'ITA': 'chosen mobilised', 'BUL': 'chosen mobilised', 'ROM': 'new_king_crowned'}
MONTHS = {'ITA': 7, 'BUL': 2, 'ROM': 0}  # full months of war, counted by the trees; 16 for the others
# Values of the national scales. check_1916.py compares them with a historical game that starts in 1914.
SCALES = {'SOV': {'nd_rus_tension': 45, 'nd_rus_army_trust': 38}, 'GER': {'nd_ger_exhaustion': 15}, 'AUS': {'nd_aus_discord': 50}, 'SER': {'nd_ser_spirit': 50},
          'ITA': {'nd_ita_weariness': 39, 'nd_ita_europe_months': 16}, 'BUL': {'nd_bul_hardship': 34, 'nd_bul_europe_months': 16},
          'ROM': {'nd_rom_resolve': 65, 'nd_rom_europe_months': 16}}
CHRONICLE_TOLD = (2, 8, 13)  # undated chronicle events of 1914 and 1915

LOC = {
    'ND_BOOKMARK_1916_NAME': 'Январь 1916',
    'ND_BOOKMARK_1916_DESC': 'Польша, Литва и Курляндия заняты, Сербия раздавлена, фронт от Риги до Черновиц зарылся в землю. Обе стороны копят снаряды для решающего года.',
    'ND_1916_SOV_DESC': 'Великое отступление кончилось, царь сам возглавил Ставку. Снаряды наконец пошли на фронт, но тыл устаёт быстрее, чем крепнет армия.',
    'ND_1916_GER_DESC': 'На востоке взяты Варшава, Ковно и Вильно, но Россия не вышла из войны. Фалькенхайн смотрит на Верден, Людендорф хочет добить русских.',
    'ND_1916_AUS_DESC': 'Галиция возвращена, Сербия занята, Италия стоит на Изонцо. Армия держится на германской помощи и на последних резервах.',
    'ND_1916_ITA_DESC': 'Четыре сражения на Изонцо стоили десятков тысяч жизней и дали несколько километров камня. До Триеста всё ещё рукой подать.',
    'ND_1916_ROM_DESC': 'Обе стороны обещают земли и требуют ответа. Румыния торгует хлебом и нефтью и готовит армию к выбору.',
    'ND_1916_SER_DESC': 'Страна занята. Армия перешла албанские горы и собирается в Скутари, у самого моря. Королевство живёт, пока живы его солдаты.',
    'ND_1916_BUL_DESC': 'Македония и Ниш заняты. Теперь нужно удержать взятое и не упустить Добруджу, если Румыния сделает ошибку.',
    'ND_1916_OTHER_DESC': 'Другие страны на карте Восточного фронта в начале 1916 года.',
}


# ================================================================ geometry
def points(line):
    return np.array([pixel(*p) for p in line], float)


def along(line, x, y):
    """Position of the nearest point of the line, in pixels from its northern end."""
    a, b = line[:-1], line[1:]
    step = b - a
    length = np.hypot(*step.T)
    t = np.clip((([x, y] - a) * step).sum(1) / length**2, 0, 1)
    k = np.argmin(np.hypot(*(a + step * t[:, None] - [x, y]).T))
    return length[:k].sum() + t[k] * length[k]


def west(line, x, y):
    return x < np.interp(y, line[:, 1], line[:, 0])


def controllers(world):
    """Province -> country that holds it, only where it is not the owner."""
    front, isonzo = points(FRONT), points(ISONZO)[3:]
    whole = {CITIES[n]: holder for n, (_, holder) in WHOLE.items()}
    austrian_zone = {CITIES[n] for n in AUSTRIAN_ZONE}
    result = {}
    for p in np.flatnonzero(world.state):
        p, sid = int(p), int(world.state[p])
        owner, (x, y) = world.towns[sid].tag, world.points[p]
        if sid in whole:
            result[p] = whole[sid]
        elif owner == 'SOV' and front[0, 1] < y < front[-1, 1] and west(front, x, y):
            result[p] = 'AUS' if sid in austrian_zone else 'GER'
        elif owner == 'AUS' and front[0, 1] < y < front[-1, 1] and not west(front, x, y):
            result[p] = 'SOV'
        elif owner == 'AUS' and isonzo[0, 1] < y < isonzo[-1, 1] and west(isonzo, x, y):
            result[p] = 'ITA'
    return result


def states(world):
    """Dated blocks for the state files. The holder of the main city controls the state."""
    held = controllers(world)
    world.held, blocks = held, {}
    owners = {CITIES[n]: owner for n, (owner, _) in WHOLE.items() if owner}
    for sid, city in world.towns.items():
        ids = [int(p) for p in np.flatnonzero(world.state == sid)]
        master = held.get(world.hubs[sid], city.tag)
        others = defaultdict(list)
        for p in ids:
            if (holder := held.get(p, city.tag)) != master:
                others[holder].append(p)
        body = ''
        if sid in owners:
            body += f'            owner = {owners[sid]}\n'
        if master != city.tag:
            body += f'            controller = {master}\n'
        for tag, provinces in others.items():
            body += f'            {tag} = {{\n' + ''.join(f'                set_province_controller = {p}\n' for p in provinces) + '            }\n'
        if body:
            blocks[sid] = f'        {HISTORY} = {{\n{body}        }}\n'
    return blocks


def control(world):
    """Used only if the game did not keep the dated blocks of the state files. Whole states: hundreds of
    set_province_controller during a war stand where 0.9.3 froze at the start."""
    out = '# Spare way, see nd_setup_1916.\nnd_1916_control = {\n'
    for sid, city in world.towns.items():
        master = world.held.get(world.hubs[sid], city.tag)
        if master != city.tag and master != 'SER':
            out += f'\tif = {{ limit = {{ {sid} = {{ NOT = {{ is_controlled_by = {master} }} }} }} {master} = {{ set_state_controller = {sid} }} }}\n'
    return out + '}\n\n'


# ================================================================ armies
def german_names():
    result = defaultdict(list)
    with open(DATA / 'nd_1914_ger_arrivals.csv', encoding='utf-8-sig') as file:
        for r in csv.DictReader(file):
            result[r['division']].append(r['unit'])
    return result


def formation(tag, code, german, austro, formations=FORMATIONS, splits=SPLIT):
    """Name of a division and its [(unit, template)]."""
    for pattern, name, kind in formations[tag]:
        if match := re.fullmatch(pattern, code):
            break
    else:
        raise ValueError((tag, code))
    division = name.format(*match.groups())
    if tag == 'AUS' and austro.get(division):
        return division, austro[division]
    if tag == 'GER' and german.get(division):
        parts = german[division]
        kind = kind or 'Infanterie-Division'
        pattern = splits[kind]
        return division, [(unit, pattern[i % len(pattern)]) for i, unit in enumerate(parts)]
    if kind is None:  # the old divisions kept four regiments, the new ones have three
        kind = 'Infanterie-Division' if int(match[1]) < 50 else 'Infanterie-Division zu 3 Regimentern'
    templates = splits[kind]
    for mark, regiment in KINDS.items():
        if mark in division:
            first = len(templates) * (int(match[1]) - 1) + 1
            return division, [(f'{first + i}-{regiment}', t) for i, t in enumerate(templates)]
    return division, list(zip(names(division, len(templates)), templates, strict=True))


def table():
    german, austro, result = german_names(), austrian(), []
    with open(DATA / 'nd_1916_corps.csv', encoding='utf-8') as file:
        for r in csv.DictReader(file, delimiter=';'):
            for code in r['divisions'].split():
                division, parts = formation(r['tag'], code, german, austro)
                result.append(dict(tag=r['tag'], army=r['army'], corps=r['corps'], place=r['place'], experience=float(r['experience']),
                                   division=division, parts=parts))
    return result


class Deployment:
    """Gives every regiment a province. The least crowded of the nearest front provinces is taken."""

    def __init__(self, world):
        self.world, self.load = world, Counter()
        self.lines = {'': points(FRONT), 'Изонцо': points(ISONZO)}
        self.holder = {int(p): world.held.get(int(p), world.towns[int(world.state[p])].tag) for p in np.flatnonzero(world.state)}
        shkoder = CITIES['Шкодер']
        for p in self.holder:
            if world.state[p] == shkoder:
                self.holder[p] = 'SER'

    def frontier(self, tag, enemies):
        return sorted(p for p, t in self.holder.items() if t == tag and any(self.holder.get(q) in enemies for q in self.world.neighbours[p]))

    def along(self, tag, line, start=None, stop=None):
        """[(position, province)] of the country's front along a line."""
        shape = self.lines[line]
        enemies = ENEMY[tag] if line == '' else ('ITA', 'AUS')
        found = []
        for p in self.frontier(tag, [e for e in enemies if e != tag]):
            x, y = self.world.points[p]
            if self.world.state[p] and self.near(shape, x, y):
                found.append((along(shape, x, y), p))
        return sorted(found)

    @staticmethod
    def near(shape, x, y):
        a, b = shape[:-1], shape[1:]
        step = b - a
        t = np.clip((([x, y] - a) * step).sum(1) / (step**2).sum(1), 0, 1)
        return np.hypot(*(a + step * t[:, None] - [x, y]).T).min() < 60

    def pick(self, candidates, distance, width=4):
        chosen = min(sorted(candidates, key=distance)[:width], key=lambda c: (self.load[c[1]], distance(c)))
        self.load[chosen[1]] += 1
        return chosen[1]


def deploy(world):
    """[(tag, province, name, template, experience)]"""
    d, units, rows = Deployment(world), [], table()
    line = d.lines['']
    # Divisions of one army stand side by side; allies share a sector in the order of the table.
    sectors = defaultdict(list)
    for r in rows:
        side = 'E' if r['tag'] == 'SOV' else 'C'
        if not r['place']:
            sectors[side, r['army']].append(r)
    cache = {}

    def provinces(tag, name):
        if (tag, name) not in cache:
            cache[tag, name] = d.along(tag, name)
        return cache[tag, name]

    for (side, army), group in sectors.items():
        latitudes = (SECTORS if side == 'E' else SECTORS_CENTRAL)[army]
        xs = [np.interp(-lat, [-p[1] for p in FRONT], [p[0] for p in FRONT]) for lat in latitudes]
        start, stop = (along(line, *pixel(x, lat)) for x, lat in zip(xs, latitudes))
        for i, r in enumerate(group):
            r['position'] = start + (stop - start) * (i + .5) / len(group)
    isonzo = {t: [r for r in rows if r['place'] == '@Изонцо' and r['tag'] == t] for t in ('AUS',)}
    for tag, group in isonzo.items():
        reach = provinces(tag, 'Изонцо')
        for i, r in enumerate(group):
            r['position'] = reach[0][0] + (reach[-1][0] - reach[0][0]) * (i + .5) / len(group)
    for r in rows:
        tag, place = r['tag'], r['place']
        for i, (name, template) in enumerate(r['parts']):
            if 'position' in r:
                # Germans and Austrians hold parts of one line: an ally's ground is used where there is no own front.
                own = provinces(tag, place.lstrip('@'))
                if not place and tag in ('GER', 'AUS'):
                    own = own + provinces('AUS' if tag == 'GER' else 'GER', '')
                p = d.pick(own, lambda c: abs(c[0] - r['position']))
            else:
                p = spot(d, world, tag, place)
            units.append((tag, p, name, template, r['experience']))
    for tag, place, template, experience, count in ESTIMATES:
        for i in range(count):
            if place == '@Изонцо':
                reach = provinces(tag, 'Изонцо')
                goal = reach[0][0] + (reach[-1][0] - reach[0][0]) * (i + .5) / count
                p = d.pick(reach, lambda c: abs(c[0] - goal))
            else:
                p = spot(d, world, tag, place)
            units.append((tag, p, '', template, experience))
    return d, units


def spot(d, world, tag, place):
    if place.startswith('@'):
        options = d.frontier(tag, [place[1:]])
        assert options, (tag, place)
        p = min(options, key=lambda q: (d.load[q], q))
        d.load[p] += 1
        return p
    # A city takes four regiments, the others stand around it: the game refused the last three of ten in Scutari.
    hub, sid = world.hubs[CITIES[place]], CITIES[place]
    held = [int(p) for p in np.flatnonzero(world.state == sid) if d.holder[int(p)] == tag]
    x, y = world.points[hub]
    p = min(held or [hub], key=lambda q: (d.load[q] // 4, np.hypot(world.points[q][0] - x, world.points[q][1] - y)))
    d.load[p] += 1
    return p


# ================================================================ focus rewards
def parse(text):
    """[(key, operator, value)]; the value is a word or a block, a bare word has neither."""
    tokens = re.findall(r'"[^"]*"|[{}=<>]|[^\s{}=<>"]+', re.sub(r'#.*', '', text))[::-1]

    def block():
        out = []
        while tokens and (key := tokens.pop()) != '}':
            if not tokens or tokens[-1] not in '=<>':
                out.append((key, None, None))
                continue
            op, value = tokens.pop(), tokens.pop()
            out.append((key, op, block() if value == '{' else value))
        return out
    return block()


def show(items, depth=1):
    out = ''
    for key, op, value in items:
        body = '' if op is None else f' {op} ' + (f'{{\n{show(value, depth + 1)}{chr(9) * depth}}}' if isinstance(value, list) else value)
        out += '\t' * depth + key + body + '\n'
    return out


SIMPLE = {'add_ideas', 'remove_ideas', 'swap_ideas', 'add_popularity', 'set_country_flag'}
IN_STATE = {'add_extra_state_shared_building_slots', 'add_building_construction', 'add_claim_by', 'add_core_of'}


def lasting(items):
    """The part of a reward that is still felt in 1916: no equipment, no temporary spirits, no old forts."""
    kept = []
    for key, op, value in items:
        if key in SIMPLE:
            kept.append((key, op, value))
        elif key.isdigit():
            if ('type', '=', 'bunker') not in [x for k, _, v in value if k == 'add_building_construction' for x in v]:
                kept.append((key, op, [x for x in value if x[0] in IN_STATE]))
        elif key == 'if':
            rest = lasting([x for x in value if x[0] != 'limit'])
            if rest:
                kept.append((key, op, [x for x in value if x[0] == 'limit'] + rest))
    return kept


def rewards(tag):
    with open(f'{FOCUS_DIR}/{TREE[tag]}_focus.txt', encoding='utf-8') as file:
        text = file.read()
    result = {}
    for part in re.split(r'\n(?=\tfocus = \{)', text)[1:]:
        depth, start = 0, part.index('completion_reward = {') + len('completion_reward = {')
        for end in range(start, len(part)):
            depth += {'{': 1, '}': -1}.get(part[end], 0)
            if depth < 0:
                break
        result[re.search(r'\bid = (\w+)', part)[1]] = part[start:end]
    return result


def focuses(tag):
    """The country as it stands after sixteen months of war."""
    p, low, reward = PREFIX[tag], TREE[tag], rewards(tag)
    out = f'# {tag}: completed focuses, their lasting effects, events that have happened, national scales\n{FLAG}_{tag.lower()} = {{\n'
    out += f'\t{low}_setup = yes\n'
    for key in FOCUSES[tag].split():
        out += f'\tunlock_national_focus = {p}{key}\n' + show(lasting(parse(reward[p + key])))
    out += ''.join(f'\tset_country_flag = {low}_{flag}\n' for flag in FLAGS[tag].split())
    if tag == 'SOV':
        out += (f'\tif = {{ limit = {{ has_idea = {p}shell_hunger_1 }} swap_ideas = {{ remove_idea = {p}shell_hunger_1 add_idea = {p}shell_hunger_2 }} }}\n'
                f'\tswap_ideas = {{ remove_idea = {p}rail_crisis_1 add_idea = {p}rail_crisis_2 }}\n\tnd_rus_schedule_1916 = yes\n\tnd_staff_setup_1916 = yes\n')
    if tag == 'SER':
        out += f'\tadd_ideas = {p}scutari\n'
    if tag == 'ROM':
        out += '\tpromote_character = ND_ferdinand_of_romania # King Carol died in October 1914\n'
    out += ''.join(f'\tset_variable = {{ {name} = {value} }}\n' for name, value in {**SCALES[tag], f'{low}_war_months': MONTHS.get(tag, 16)}.items())
    zero = ('nd_tension_change', 'nd_trust_change') if tag == 'SOV' else (f'{low}_change',)
    out += ''.join(f'\tset_temp_variable = {{ {name} = 0 }}\n' for name in zero) + f'\t{low}_change_crisis = yes\n'
    return out + '}\n\n'


# ================================================================ files
def technologies(tag):
    """START_1914, the additions and everything that stands before them in the same rows."""
    known, wanted = set(START[tag]), set(TECH.get(tag, '').split())
    for key in list(wanted):
        me = T[key]
        wanted |= {k for k, v in T.items() if (v['folder'], v['row']) == (me['folder'], me['row']) and v['year'] < me['year']}
        wanted |= set(me['after'] + me['needs'])
    return [k for k in T if k in wanted - known]


def diplomacy(indent, entente=ENTENTE, central=CENTRAL):
    """Alliances and wars. The history of Russia declares them: the game keeps the occupation written in the
    state files only between countries at war (vanilla does the same for China in 1939)."""
    out = ''
    for tags, template in ((entente, 'faction_template_nd_entente'), (central, 'faction_template_nd_central_powers')):
        out += (f'if = {{\n\tlimit = {{ {tags[0]} = {{ is_in_faction = no }} }}\n\t{tags[0]} = {{\n\t\tcreate_faction_from_template = {template}\n'
                + ''.join(f'\t\tadd_to_faction = {t}\n' for t in tags[1:]) + '\t}\n}\n')
    out += '# Every pair is named, so no country waits for a call to arms.\n'
    for a in central:
        for b in entente:
            out += (f'if = {{\n\tlimit = {{ {a} = {{ NOT = {{ has_war_with = {b} }} }} }}\n'
                    f'\t{a} = {{ declare_war_on = {{ target = {b} type = annex_everything }} }}\n}}\n')
    return ''.join(indent + line + '\n' for line in out.splitlines())


def country(tag):
    """Dated block for the history file of a country."""
    out = f'\n# Second scenario, 1 January 1916: tools/scenario_1916.py\n{HISTORY} = {{\n'
    if new := technologies(tag):
        out += '\tset_technology = {\n' + ''.join(f'\t\t{k} = 1\n' for k in new) + '\t}\n'
    if tag in C:
        stability, support, laws, rifles, guns, trains, _ = C[tag]
        # The stocks of 1914 are already in the undated part, so only the difference is added.
        out += f'\tset_oob = "ND_{tag}_1916"\n\tset_stability = {stability}\n\tset_war_support = {support}\n'
        if laws := ' '.join(k for k in laws.split() if k not in STOCK[tag][3].split()):
            out += f'\tadd_ideas = {{ {laws} }}\n'
        for kind, amount, before in ((k, a, b) for k, a, b in (('infantry_equipment_0', rifles, STOCK[tag][0]), ('artillery_equipment_1', guns, STOCK[tag][1]),
                                                               ('train_equipment_1', trains, STOCK[tag][2])) if a != b):
            out += f'\tadd_equipment_to_stockpile = {{ type = {kind} amount = {amount - before} producer = {tag} }}\n'
    if tag == 'GER':  # gas regiments of 1915, enough for several attacks by commanders, see abilities.py
        out += '\tadd_equipment_to_stockpile = { type = nd_gas_equipment_1 amount = 600 producer = GER }\n'
    if tag == 'SOV':  # a later scenario has other allies and runs this block too
        out += '\tif = {\n\t\tlimit = { has_start_date < 1917.1.1 }\n' + diplomacy('\t\t') + '\t}\n'
    if tag == 'SER':
        out += f'\tcapital = {CITIES["Шкодер"]}\n'
    return out + '}\n' if out.count('\n') > 3 else ''


STOCK = {}  # tag -> rifles, guns, trains and laws of 1914, filled by build.py


def early(w, tpl, templates):
    """Files that do not need the map: bookmark, production."""
    flavour = ''.join(f'\t\t{t} = {{ history = ND_1916_{t}_DESC ideology = neutrality }}\n' for t in ('SOV', 'GER', 'AUS', 'ITA', 'ROM', 'SER', 'BUL'))
    w('common/bookmarks/nd_1916_january.txt', f'''
# Written by tools/scenario_1916.py
bookmarks = {{
	bookmark = {{
		name = ND_BOOKMARK_1916_NAME
		desc = ND_BOOKMARK_1916_DESC
		date = 1916.1.1.12
		picture = GFX_select_date_1939 # vanilla picture, placeholder
		default_country = SOV

{flavour}
		"---" = {{ history = ND_1916_OTHER_DESC }}

		effect = {{ randomize_weather = 19160101 }}
	}}
}}
''')
    for tag, (*_, factories) in C.items():
        oob_file(w, tpl, tag, 1916, templates[tag] | NEW_TEMPLATES.get(tag, {}), factories)


def oob_file(w, tpl, tag, year, templates, factories):
    """Templates and production of a country at the start of a later scenario."""
    lines = ''.join(f'''	add_equipment_production = {{
		equipment = {{ type = {kind} creator = "{tag}" }}
		requested_factories = {n}
		progress = 0.1
		efficiency = 70
	}}
''' for kind, n in zip(('infantry_equipment_0', 'artillery_equipment_1'), factories))
    w(f'history/units/ND_{tag}_{year}.txt', f'# Templates and production. Divisions are placed in common/scripted_effects/nd_{year}_units.txt\n\n'
      + '\n'.join(tpl(n, s) for n, s in templates.items()) + '\nunits = {\n}\n\ninstant_effect = {\n' + lines + '}\n')


def setup():
    out = f'''# Written by tools/scenario_1916.py. 1 January 1916.
# nd_scenario_1914 stays the common mark of the mod: the trees, the General Staff window and the AI look at it.
nd_setup_1916 = {{
	if = {{
		limit = {{ NOT = {{ has_global_flag = nd_scenario_1914 }} }}
		log = "ND 1916: start"
		nd_1916_wars = yes # already declared by the history of Russia, this is a spare way
		log = "ND 1916: wars"
		if = {{
			limit = {{ {CITIES['Вильно']} = {{ is_controlled_by = SOV }} }}
			log = "ND 1916: the game dropped the occupation, setting it again"
			nd_1916_control = yes
		}}
		# On 0.9.4 all ten Serbian regiments were refused here: "Not allowed on enemy provinces".
		if = {{
			limit = {{ {CITIES['Шкодер']} = {{ NOT = {{ is_controlled_by = SER }} }} }}
			if = {{ limit = {{ {CITIES['Шкодер']} = {{ is_controlled_by = ALB }} }} log = "ND 1916: Scutari was held by ALB" }}
			if = {{ limit = {{ {CITIES['Шкодер']} = {{ is_controlled_by = AUS }} }} log = "ND 1916: Scutari was held by AUS" }}
			if = {{ limit = {{ {CITIES['Шкодер']} = {{ is_controlled_by = GER }} }} log = "ND 1916: Scutari was held by GER" }}
			if = {{ limit = {{ {CITIES['Шкодер']} = {{ is_controlled_by = BUL }} }} log = "ND 1916: Scutari was held by BUL" }}
			if = {{ limit = {{ {CITIES['Шкодер']} = {{ is_controlled_by = MNT }} }} log = "ND 1916: Scutari was held by MNT" }}
			if = {{ limit = {{ {CITIES['Шкодер']} = {{ is_controlled_by = ITA }} }} log = "ND 1916: Scutari was held by ITA" }}
			SER = {{ transfer_state = {CITIES['Шкодер']} }}
			log = "ND 1916: Scutari given to Serbia"
		}}
		if = {{ limit = {{ SER = {{ has_capitulated = yes }} }} log = "ND 1916: Serbia has capitulated already" }}
		log = "ND 1916: control"
		set_global_flag = nd_scenario_1914
		set_global_flag = {FLAG}
		SER = {{ nd_minor_army_setup = yes }}
		MNT = {{ nd_minor_army_setup = yes }}
		nd_load_focus_trees = yes
		log = "ND 1916: trees"
''' + ''.join(f'\t\t{t} = {{ {FLAG}_{t.lower()} = yes }}\n' for t in FOCUSES) + '''		nd_1916_units = yes
		log = "ND 1916: units"
		nd_1916_trenches = yes
		log = "ND 1916: trenches"
		nd_1916_occupation = yes
		log = "ND 1916: occupation"
		nd_1916_aviation = yes
		log = "ND 1916: aviation"
		nd_1916_schedule = yes
		log = "ND 1916: schedule"
		nd_off_map_setup = yes
		log = "ND 1916: done"
	}
}

nd_1916_wars = {
''' + diplomacy('\t')
    return out + '}\n\n' + aviation(1916, AEROPLANES, AIRFIELDS) + ''.join(focuses(t) for t in FOCUSES)


def aviation(year, aeroplanes, airfields):
    out = f'nd_{year}_aviation = {{\n'
    capitals = {'SOV': 18, 'GER': 1, 'AUS': 2, 'ITA': 13, 'ROM': 3, 'BUL': 7, 'TUR': 16}
    for tag, (scouts, fighters) in aeroplanes.items():
        out += ''.join(f'\t{s} = {{ add_building_construction = {{ type = air_base level = 2 instant_build = yes }} }}\n' for s in [capitals[tag]] + airfields.get(tag, []))
        out += f'\t{tag} = {{\n'
        for kind, n in (('nd_recon_plane_1914_equipment', scouts), ('nd_fighter_1915_equipment', fighters), ('nd_bomber_1914_equipment', 20 if tag == 'SOV' else 0)):
            if n:
                out += f'\t\tadd_equipment_to_stockpile = {{ type = {kind} amount = {n} producer = {tag} }}\n'
        out += '\t}\n'
    return out + '}\n\n'


def unit_script(world, units, year, equipment):
    out = (f'# Written by tools/scenario_{year}.py from data/nd_{year}_corps.csv. The game accepts create_unit only inside a state.\n'
           f'nd_{year}_units = {{\n')
    before = None
    for tag, p, name, template, experience in units:
        if tag != before:
            out += f'\tlog = "ND {year}: regiments of {tag}"\n'
            before = tag
        title = f'name = \\"{name}\\" ' if name else ''
        out += (f'\t{world.state[p]} = {{ create_unit = {{ division = "{title}division_template = \\"{template}\\" start_experience_factor = {experience} '
                f'start_equipment_factor = {equipment.get(tag, 1)}" owner = {tag} prioritize_location = {p} count = 1 }} }}\n')
    return out + '}\n'


def write(w, loc, world, arrivals):
    """arrivals: event id -> date of the events of the first scenario that are still ahead."""
    d, units = deploy(world)
    w('common/scripted_effects/nd_1916_units.txt', unit_script(world, units, 1916, EQUIPMENT))

    out = setup() + control(world) + '# The front has stood still since autumn, both sides have dug in.\nnd_1916_trenches = {\n'
    trenches = {}
    for tag, line, level in (('SOV', '', 2), ('GER', '', 3), ('AUS', '', 3), ('ITA', 'Изонцо', 2), ('AUS', 'Изонцо', 3)):
        trenches.update({p: level for _, p in d.along(tag, line)})
    for p, level in sorted(trenches.items()):
        out += f'\t{world.state[p]} = {{ add_building_construction = {{ type = nd_trench level = {level} instant_build = yes province = {p} }} }}\n'
    out += '}\n\n# Months of military rule: some order, some hatred.\nnd_1916_occupation = {\n'
    for sid, city in world.towns.items():
        holder = world.held.get(world.hubs[sid], city.tag)
        if holder != city.tag and holder != 'SER':
            out += f'\t{sid} = {{ set_compliance = 15 set_resistance = 10 }}\n'
    out += '}\n\n# Dated events of the first scenario that are still ahead\nnd_1916_schedule = {\n'
    for event, (tag, date) in arrivals.items():
        if date > START_DATE:
            out += f'\t{tag} = {{ country_event = {{ id = {event} days = {(date - START_DATE).days} }} }} # {date}\n'
    w('common/scripted_effects/nd_1916_effects.txt', out + '}\n')

    shkoder = CITIES['Шкодер']
    w('common/on_actions/nd_1916_on_actions.txt', f'''# Written by tools/scenario_1916.py. Serbia fights on while it holds Scutari.
on_actions = {{
	on_state_control_changed = {{
		effect = {{
			if = {{
				limit = {{
					has_global_flag = {FLAG}
					SER = {{
						has_idea = ND_SER_scutari
						NOT = {{ controls_state = {shkoder} }}
					}}
				}}
				SER = {{ remove_ideas = ND_SER_scutari }}
			}}
		}}
	}}
}}
''')
    loc('localisation/russian/nd_1916_l_russian.yml', LOC)
    count = Counter(u[0] for u in units)
    print('1916:', dict(count), 'held provinces', dict(Counter(world.held.values())), 'trenches', len(trenches))
    return d, units

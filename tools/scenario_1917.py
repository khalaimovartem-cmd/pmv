"""The third scenario: 1 March 1917, a week before the revolution in Petrograd.

Built like scenario_1916.py and on top of it: the game applies every dated block up to the start, so the blocks
here hold only what changed after January 1916. Fronts, sectors, codes of divisions and lists of completed
focuses have the same meaning as there.

- FRONT now runs from the Gulf of Riga to the mouth of the Danube: Romania has lost Wallachia and Dobruja.
- Serbia and Montenegro are occupied completely. Their cores stay, the countries can return after the war.
- Armies come from data/nd_1917_corps.csv. The order of battle is approximate, see the note in README.md.

build.py calls country() while it writes the history files, states() from build_map.py, write() at the end.
"""
import csv
import datetime
from collections import Counter, defaultdict

import numpy as np

import scenario_1916 as base
from conditions import CITIES
from geography import pixel
from oob import DATA
from scenario_1916 import along, lasting, parse, points, rewards, show, spot, west
from tech_tree import T

START_DATE = datetime.date(1917, 3, 1)
HISTORY = '1917.2.28'
FLAG = 'nd_scenario_1917'

# ---------------------------------------------------------------- the front
# Riga, Jakobstadt, Dvinsk, Smorgon, Baranovichi and Pinsk as in 1916. Then the Stokhod, the line of the
# Brusilov offensive west of Lutsk, Brody and Stanislau, the Carpathian frontier, the Trotus, the Siret and the Danube.
FRONT = [p for p in base.FRONT if p[1] > 52.0] + [
    (25.70, 51.90), (25.50, 51.77), (25.15, 51.50), (25.00, 51.20), (24.95, 50.95), (24.80, 50.87), (24.75, 50.70), (24.80, 50.50),
    (24.95, 50.08), (25.15, 49.67), (24.95, 49.45), (24.80, 49.20), (24.73, 49.12), (24.60, 48.92), (24.40, 48.70), (24.45, 48.30),
    (24.80, 47.90), (25.13, 47.57), (25.35, 47.35), (25.75, 46.95), (26.10, 46.40), (26.40, 46.10), (26.60, 45.95),
    (27.10, 45.80), (27.60, 45.57), (28.00, 45.37), (28.80, 45.17), (29.70, 45.00)]
# Gorizia fell in August 1916, the Carso line moved a few kilometres east.
ISONZO = [(12.45, 46.68), (13.00, 46.62), (13.45, 46.55), (13.55, 46.42), (13.60, 46.25), (13.65, 46.08), (13.68, 45.94), (13.66, 45.78), (13.64, 45.70)]
AUSTRIAN_ZONE = base.AUSTRIAN_ZONE
# Whole states: city -> (owner or None, holder). Occupied Romania keeps its owner, as occupied Poland does.
WHOLE = {'Белград': ('AUS', 'AUS'), 'Крагуевац': ('AUS', 'AUS'), 'Ужице': ('AUS', 'AUS'), 'Цетине': ('AUS', 'AUS'), 'Шкодер': ('AUS', 'AUS'),
         'Ниш': ('BUL', 'BUL'), 'Приштина': ('BUL', 'BUL'),
         'Бухарест': (None, 'GER'), 'Плоешти': (None, 'GER'), 'Крайова': (None, 'GER'), 'Турну-Северин': (None, 'GER'),
         'Констанца': (None, 'BUL'), 'Тулча': (None, 'BUL'), 'Силистрия': (None, 'BUL')}
CENTRAL, ENTENTE = ('GER', 'AUS', 'TUR', 'BUL'), ('SOV', 'ROM', 'ITA')
ENEMY = {**dict.fromkeys(CENTRAL, ENTENTE), **dict.fromkeys(ENTENTE, CENTRAL)}

SECTORS = {
    '12-я армия': (57.00, 56.68), '1-я армия': (56.68, 56.45), '5-я армия': (56.45, 55.55), '3-я армия': (55.55, 54.65), '10-я армия': (54.65, 53.95),
    '2-я армия': (53.95, 52.20), 'Особая армия': (52.20, 50.65), '11-я армия': (50.65, 49.75), '7-я армия': (49.75, 49.05), '8-я армия': (49.05, 47.40),
    '9-я армия': (47.40, 46.25), '2-я румынская армия': (46.25, 45.95), '4-я армия': (45.95, 45.70), '6-я армия': (45.70, 45.15)}
SECTORS_CENTRAL = {
    '8-я армия': (57.00, 56.30), 'Группа D': (56.30, 55.30), '10-я армия': (55.30, 54.20), 'Группа Войрша': (54.20, 52.70), 'Группа Гронау': (52.70, 52.00),
    'Группа Линзингена': (52.00, 51.20), '4-я армия': (51.20, 50.55), '2-я армия': (50.55, 49.75), 'Южная армия': (49.75, 49.15), '3-я армия': (49.15, 48.45),
    '7-я армия': (48.45, 47.25), '1-я армия': (47.25, 46.15), '9-я армия': (46.15, 45.70), 'Дунайская армия': (45.70, 45.35)}

# ---------------------------------------------------------------- formations
# The winter reform took the fourth battalion from the Russian regiments; by 1917 a German division had three.
SPLIT = {'Pekhotnaya Diviziya': ['Pekhotnyi Polk 1917'] * 4, 'Osmanli Firkasi': ['Piyade Alayi'] * 3,
         'Divizie de Infanterie': ['Regiment de Infanterie'] * 4, 'Divizie de Cavalerie': ['Brigada de Cavalerie'] * 2}
NEW_TEMPLATES = {'SOV': base.NEW_TEMPLATES['SOV'] | {'Pekhotnyi Polk 1917': ([3], [], 0, ['artillery'])}}
FORMATIONS = base.FORMATIONS | {
    'GER': [(r'(\d+)B', '{}. Bayerische Infanterie-Division', 'Infanterie-Division'), (r'(\d+)BR', '{}. Bayerische Reserve-Division', 'Reserve-Division'),
            (r'Alp', 'Alpenkorps', 'Infanterie-Division')] + base.FORMATIONS['GER'],
    'ROM': [(r'(\d+)', 'Divizia {} Infanterie', 'Divizie de Infanterie'), (r'(\d)к', 'Divizia {} Cavalerie', 'Divizie de Cavalerie')],
    'TUR': [(r'(\d+)', '{}. Piyade Firkasi', 'Osmanli Firkasi')]}
ESTIMATES = [
    ('ITA', '@Изонцо', 'Reggimento di Fanteria', .3, 108), ('ITA', 'Удине', 'Brigata di Cavalleria', .2, 6), ('ITA', 'Венеция', 'Reggimento di Fanteria', .15, 12),
    ('BUL', 'Тулча', 'Pehoten Polk', .35, 10), ('BUL', 'Констанца', 'Pehoten Polk', .35, 4), ('BUL', 'Констанца', 'Konna Brigada', .3, 2),
    ('BUL', 'Приштина', 'Pehoten Polk', .35, 14), ('BUL', 'Ниш', 'Pehoten Polk', .3, 6), ('BUL', 'София', 'Pehoten Polk', .3, 8),
    ('BUL', 'Пловдив', 'Pehoten Polk', .3, 8), ('BUL', 'Русе', 'Pehoten Polk', .3, 4), ('BUL', 'Варна', 'Pehoten Polk', .3, 4), ('BUL', 'Бургас', 'Pehoten Polk', .3, 4),
    ('TUR', 'Странджа', 'Piyade Alayi', .3, 6), ('TUR', 'Странджа', 'Suvari Tugayi', .3, 1), ('TUR', 'Синоп', 'Piyade Alayi', .2, 3)]
EQUIPMENT = {'AUS': .9, 'ROM': .8, 'TUR': .9, 'BUL': .95}


# ================================================================ geometry
def controllers(world):
    """Province -> country that holds it, only where it is not the owner of August 1914."""
    front, isonzo = points(FRONT), points(ISONZO)[3:]
    whole = {CITIES[n]: holder for n, (_, holder) in WHOLE.items()}
    austrian_zone = {CITIES[n] for n in AUSTRIAN_ZONE}
    result = {}
    for p in np.flatnonzero(world.state):
        p, sid = int(p), int(world.state[p])
        owner, (x, y) = world.towns[sid].tag, world.points[p]
        behind = front[0, 1] < y and west(front, x, y)  # on the side of the Central Powers
        if sid in whole:
            result[p] = whole[sid]
        elif owner == 'SOV' and behind and y < front[-1, 1]:
            result[p] = 'AUS' if sid in austrian_zone else 'GER'
        elif owner == 'ROM' and y > pixel(0, 46.05)[1] and (behind or y > front[-1, 1]):  # further north it is the old frontier
            result[p] = 'GER'
        elif owner == 'AUS' and not behind and front[0, 1] < y < pixel(0, 47.45)[1]:
            result[p] = 'SOV'  # further south the front follows the frontier
        elif owner == 'AUS' and isonzo[0, 1] < y < isonzo[-1, 1] and west(isonzo, x, y):
            result[p] = 'ITA'
    return result


def states(world):
    """The blocks of 1916 with the changes of 1916 added after them."""
    blocks = base.states(world)
    before, now = world.held, controllers(world)
    world.held_1917 = now
    whole = {CITIES[n]: owner for n, (owner, _) in WHOLE.items()}
    for sid, city in world.towns.items():
        ids = [int(p) for p in np.flatnonzero(world.state == sid)]
        if all(before.get(p) == now.get(p) for p in ids) and not whole.get(sid):
            continue
        master = now.get(world.hubs[sid], city.tag)
        body = f'            owner = {whole[sid]}\n' if whole.get(sid) else ''
        body += f'            controller = {master}\n'
        # A province that belonged to somebody else in 1916 is named too: it is not known whether "controller" clears it.
        others = defaultdict(list)
        for p in ids:
            holder = now.get(p, city.tag)
            if holder != master or before.get(p, city.tag) != before.get(world.hubs[sid], city.tag):
                others[holder].append(p)
        for tag, provinces in others.items():
            body += f'            {tag} = {{\n' + ''.join(f'                set_province_controller = {p}\n' for p in provinces) + '            }\n'
        blocks[sid] = blocks.get(sid, '') + f'        {HISTORY} = {{\n{body}        }}\n'
    return blocks


# ================================================================ armies
class Deployment(base.Deployment):
    def __init__(self, world):
        super().__init__(world)
        self.lines = {'': points(FRONT), 'Изонцо': points(ISONZO)}
        self.holder = {int(p): world.held_1917.get(int(p), world.towns[int(world.state[p])].tag) for p in np.flatnonzero(world.state)}

    def front(self, tags, line):
        """[(position, province)] of an alliance along a line."""
        shape, found = self.lines[line], []
        for tag in tags:
            for p in self.frontier(tag, ENEMY[tag]):
                x, y = self.world.points[p]
                if self.near(shape, x, y):
                    found.append((along(shape, x, y), p))
        return sorted(found)


def table():
    """Rows of nd_1917_corps.csv with the parts of every division."""
    german, austro, result = base.german_names(), base.austrian(), []
    with open(DATA / 'nd_1917_corps.csv', encoding='utf-8') as file:
        for r in csv.DictReader(file, delimiter=';'):
            for code in r['divisions'].split():
                division, parts = base.formation(r['tag'], code, german, austro, FORMATIONS, base.SPLIT | SPLIT)
                result.append(dict(r, experience=float(r['experience']), division=division, parts=parts))
    return result


def deploy(world):
    """[(tag, province, name, template, experience)]"""
    d, units, rows = Deployment(world), [], table()
    line, sectors = d.lines[''], defaultdict(list)
    ground = {'E': d.front(('SOV', 'ROM'), ''), 'C': d.front(CENTRAL, '')}
    isonzo = {t: d.front((t,), 'Изонцо') for t in ('AUS', 'ITA')}
    for r in rows:
        if not r['place']:
            sectors['E' if r['tag'] in ENTENTE else 'C', r['army']].append(r)
    for (side, army), group in sectors.items():
        latitudes = (SECTORS if side == 'E' else SECTORS_CENTRAL)[army]
        start, stop = (along(line, *pixel(np.interp(-lat, [-p[1] for p in FRONT], [p[0] for p in FRONT]), lat)) for lat in latitudes)
        for i, r in enumerate(group):
            r['position'], r['ground'] = start + (stop - start) * (i + .5) / len(group), ground[side]
    group = [r for r in rows if r['place'] == '@Изонцо']
    reach = isonzo['AUS']
    for i, r in enumerate(group):
        r['position'], r['ground'] = reach[0][0] + (reach[-1][0] - reach[0][0]) * (i + .5) / len(group), reach
    for r in rows:
        for name, template in r['parts']:
            p = d.pick(r['ground'], lambda c: abs(c[0] - r['position'])) if 'position' in r else spot(d, world, r['tag'], r['place'])
            units.append((r['tag'], p, name, template, r['experience']))
    for tag, place, template, experience, count in ESTIMATES:
        for i in range(count):
            if place == '@Изонцо':
                reach = isonzo[tag]
                goal = reach[0][0] + (reach[-1][0] - reach[0][0]) * (i + .5) / count
                p = d.pick(reach, lambda c: abs(c[0] - goal))
            else:
                p = spot(d, world, tag, place)
            units.append((tag, p, '', template, experience))
    return d, units


# ================================================================ countries
# stability, war support, laws, rifles, guns, trains, factories on rifles and guns
C = {
    'SOV': (.22, .38, 'extensive_conscription war_economy', 18000, 1400, 380, (16, 12)),
    'GER': (.55, .62, 'extensive_conscription war_economy', 50000, 3500, 700, (28, 20)),
    'AUS': (.30, .42, 'extensive_conscription war_economy', 14000, 900, 380, (11, 8)),
    'ITA': (.42, .48, 'extensive_conscription war_economy', 12000, 500, 170, (6, 5)),
    'TUR': (.35, .45, 'extensive_conscription war_economy', 4000, 100, 50, (2, 1)),
    'BUL': (.45, .50, 'extensive_conscription war_economy', 7000, 200, 80, (3, 1)),
    'ROM': (.35, .55, 'extensive_conscription war_economy', 6000, 200, 60, (1, 1)),
}
# Technologies on top of 1916; earlier models of the same row are added by themselves.
TECH = {
    'SOV': 'nd_rifles_1916 nd_trench_mortars_1916 nd_ski_1916 nd_engineers_1916 nd_masks_1916 nd_field_guns_1916 nd_fighter_1916 nd_recon_plane_1916 '
           'nd_bomber_1916 nd_armoured_car_1916 nd_war_industry_1916 nd_trench_raids_1915 nd_signals_1915 nd_siege_mortars_1915 nd_gas_1915 nd_shell_lines_1915 nd_trench_lines_1915',
    'GER': 'nd_rifles_1916 nd_trench_mortars_1916 nd_assault_troops_1916 nd_mountain_troops_1916 nd_engineers_1916 nd_recon_1916 nd_hospital_1916 nd_logistics_1916 '
           'nd_field_guns_1916 nd_drumfire_1916 nd_gas_1916 nd_masks_1916 nd_recon_plane_1916 nd_fighter_1916 nd_bomber_1916 nd_pillboxes_1916 nd_standard_parts_1916 '
           'nd_war_industry_1916 nd_construction_1916 nd_mining_1916 nd_women_workers_1915',
    'AUS': 'nd_rifles_1916 nd_trench_mortars_1916 nd_mountain_troops_1916 nd_engineers_1916 nd_field_guns_1916 nd_masks_1916 nd_recon_plane_1916 nd_fighter_1916 '
           'nd_gas_1915 nd_signals_1915 nd_logistics_1915 nd_war_industry_1915 nd_women_workers_1915 nd_mining_1916',
    'ITA': 'nd_rifles_1916 nd_trench_mortars_1916 nd_mountain_troops_1916 nd_engineers_1916 nd_masks_1916 nd_bomber_1916 nd_fighter_1916 nd_machine_guns_1915 nd_siege_mortars_1915 nd_war_industry_1915',
    'BUL': 'nd_engineers_1915 nd_shells_1915 nd_fighter_1915 nd_trench_lines_1915', 'TUR': 'nd_engineers_1915 nd_masks_1915 nd_fighter_1915',
    'ROM': 'nd_machine_guns_1915 nd_engineers_1915 nd_masks_1915 nd_shells_1915 nd_fighter_1915 nd_trench_lines_1915',
}
AEROPLANES = {'SOV': (320, 140), 'GER': (260, 160), 'AUS': (180, 80), 'ITA': (200, 100), 'ROM': (50, 20), 'BUL': (25, 10), 'TUR': (15, 5)}  # scouts, fighters
AIRFIELDS = {**base.AIRFIELDS, 'SOV': [CITIES[n] for n in ('Двинск', 'Минск', 'Ровно', 'Тарнополь', 'Кишинёв')], 'ROM': [CITIES['Яссы']],
             'GER': [CITIES[n] for n in ('Кёнигсберг', 'Ковно', 'Вильно', 'Варшава', 'Бухарест')], 'AUS': [CITIES[n] for n in ('Краков', 'Львов', 'Ковель')]}
CAPITAL = {'ROM': CITIES['Яссы']}  # the government has left Bucharest

# ---------------------------------------------------------------- focus trees
# The lists follow the historical course that check_conditions.py and check_trees.py play through from 1914.
FOCUSES = {
    'SOV': base.FOCUSES['SOV'] + ''' shell_program rebuild_army sturmer_cabinet rail_order brusilov evacuate_industry zemgor arkhangelsk_port murman_railway
              turkestan_draft remove_rasputin''',
    'GER': base.FOCUSES['GER'] + ''' eastern_railways flying_corps unrestricted_uboats kingdom_of_poland third_ohl hindenburg_programme mackensen_romania
              auxiliary_service ploesti_oil ersatz''',
    'AUS': base.FOCUSES['AUS'] + ''' volhynia_line spring_offensive csepel suspect_regiments skoda_mortars food_office tisza galician_railways transylvania
              german_credit emperor_karl amnesty drohobych_oil''',
    'ITA': base.FOCUSES['ITA'] + ''' catholics women_at_work altipiani boselli caproni gorizia war_on_germany bread_cards battisti mountain_roads valona neither_support''',
    'BUL': base.FOCUSES['BUL'] + ''' new_lands greek_border doiran german_batteries food_directorate plovdiv_workshops women_in_fields bor_copper dobruja_revenge
              tutrakan kolev_cavalry crna_bend flying_school grain_for_ally''',
    'ROM': base.FOCUSES['ROM'] + ''' rifles_abroad transylvanian_refugees turtucaia queen_marie french_manuals treaty_of_bucharest constanta_port cross_carpathians
              mountain_batteries flying_corps hypothesis_z mountain_passes flamanda battle_of_arges burn_the_oil capital_in_jassy''',
}
FLAGS = {'SOV': base.FLAGS['SOV'] + ' bread_crisis', 'GER': base.FLAGS['GER'] + ' command_crisis uboat_dispute turnip_winter',
         'AUS': base.FLAGS['AUS'] + ' emperor_dead peace_voices', 'ITA': base.FLAGS['ITA'], 'BUL': base.FLAGS['BUL'], 'ROM': base.FLAGS['ROM'] + ' chosen jassy'}
IDEAS = {'SOV': 'ND_RUS_food_crisis'}  # bread queues: the revolution of March grows out of them
MONTHS = {'SOV': 30, 'GER': 30, 'AUS': 30, 'ITA': 21, 'BUL': 16, 'ROM': 6}  # full months of war, counted by the trees
SCALES = {'SOV': {'nd_rus_tension': 94, 'nd_rus_army_trust': 37}, 'GER': {'nd_ger_exhaustion': 36}, 'AUS': {'nd_aus_discord': 60},
          'ITA': {'nd_ita_weariness': 33, 'nd_ita_europe_months': 30}, 'BUL': {'nd_bul_hardship': 40, 'nd_bul_europe_months': 30},
          'ROM': {'nd_rom_resolve': 56, 'nd_rom_europe_months': 30}}
CHRONICLE_TOLD = (2, 8, 13, 15, 18, 20, 21)  # undated chronicle events of 1914-1916

LOC = {
    'ND_BOOKMARK_1917_NAME': 'Февраль 1917',
    'ND_BOOKMARK_1917_DESC': 'Третья военная зима. Фронт тянется от Риги до устья Дуная, Румыния потеряла столицу, у петроградских булочных с ночи стоят очереди. До революции остаётся неделя.',
    'ND_1917_SOV_DESC': 'Снарядов теперь хватает, не хватает хлеба и веры. Гарнизон Петрограда ненадёжен, в Думе ждут перемен. Впереди отречение, двоевластие, Октябрь и гражданская война.',
    'ND_1917_GER_DESC': 'Гинденбург и Людендорф держат в руках всю страну. Подводные лодки топят суда без предупреждения, и Америка готова вступить в войну. Нужно закончить дело на востоке.',
    'ND_1917_AUS_DESC': 'Старый император умер, Карл ищет мира. Хлеба меньше, чем в прошлую зиму, и каждая народность империи уже думает о своём.',
    'ND_1917_ITA_DESC': 'Гориция взята, до Триеста остались камни Карсо и армия Бороевича. Кадорна готовит десятое наступление на Изонцо.',
    'ND_1917_ROM_DESC': 'Бухарест потерян, правительство и двор в Яссах. Остатки армии переформируются за Серетом рядом с русскими войсками, которые сами на краю.',
    'ND_1917_BUL_DESC': 'Македония, Ниш и Добруджа в болгарских руках. Крестьяне в окопах спрашивают, за что ещё воевать.',
    'ND_1917_OTHER_DESC': 'Другие страны на карте Восточного фронта накануне русской революции.',
}


def focuses(tag):
    """The country as it stands after thirty months of war."""
    p, low, reward = base.PREFIX[tag], base.TREE[tag], rewards(tag)
    out = f'# {tag}: completed focuses, their lasting effects, events that have happened, national scales\n{FLAG}_{tag.lower()} = {{\n'
    out += f'\t{low}_setup = yes\n'
    for key in FOCUSES[tag].split():
        out += f'\tunlock_national_focus = {p}{key}\n' + show(lasting(parse(reward[p + key])))
    out += ''.join(f'\tset_country_flag = {low}_{flag}\n' for flag in FLAGS[tag].split())
    out += ''.join(f'\tadd_ideas = {idea}\n' for idea in IDEAS.get(tag, '').split())
    out += EXTRA.get(tag, '')
    out += ''.join(f'\tset_variable = {{ {name} = {value} }}\n' for name, value in {**SCALES[tag], f'{low}_war_months': MONTHS[tag]}.items())
    zero = ('nd_tension_change', 'nd_trust_change') if tag == 'SOV' else (f'{low}_change',)
    out += ''.join(f'\tset_temp_variable = {{ {name} = 0 }}\n' for name in zero) + f'\t{low}_change_crisis = yes\n'
    return out + '}\n\n'


EXTRA = {'SOV': '\tnd_rus_schedule_1917 = yes\n\tnd_staff_setup_1917 = yes\n',
         'GER': '\tcountry_event = { id = nd_ger.8 days = 36 } # the United States declare war on 6 April 1917\n',
         'AUS': '\tpromote_character = ND_emperor_karl # Franz Joseph died in November 1916\n',
         'ROM': '\tpromote_character = ND_ferdinand_of_romania\n'}


# ================================================================ files
def technologies(tag):
    """Additions to 1916 and everything that stands before them in the same rows."""
    known = set(base.START[tag]) | set(base.technologies(tag))
    wanted, queue = set(), TECH.get(tag, '').split()
    while queue:
        key = queue.pop()
        if key in wanted:
            continue
        wanted.add(key)
        me = T[key]
        queue += [k for k, v in T.items() if (v['folder'], v['row']) == (me['folder'], me['row']) and v['year'] < me['year']] + me['after'] + me['needs']
    return [k for k in T if k in wanted - known]


def diplomacy(indent):
    return base.diplomacy(indent, ENTENTE, CENTRAL)


def country(tag):
    """Dated block for the history file of a country."""
    if tag not in C:
        return ''
    out = f'\n# Third scenario, 1 March 1917: tools/scenario_1917.py\n{HISTORY} = {{\n'
    if new := technologies(tag):
        out += '\tset_technology = {\n' + ''.join(f'\t\t{k} = 1\n' for k in new) + '\t}\n'
    stability, support, laws, *stock, _ = C[tag]
    out += f'\tset_oob = "ND_{tag}_1917"\n\tset_stability = {stability}\n\tset_war_support = {support}\n'
    held = base.STOCK[tag][3].split() + base.C[tag][2].split()
    if laws := ' '.join(k for k in laws.split() if k not in held):
        out += f'\tadd_ideas = {{ {laws} }}\n'
    # The stocks of 1916 are already there, so only the difference is added.
    for kind, amount, before in zip(('infantry_equipment_0', 'artillery_equipment_1', 'train_equipment_1'), stock, base.C[tag][3:6]):
        if amount != before:
            out += f'\tadd_equipment_to_stockpile = {{ type = {kind} amount = {amount - before} producer = {tag} }}\n'
    if tag in CAPITAL:
        out += f'\tcapital = {CAPITAL[tag]}\n'
    if tag == 'SOV':
        out += diplomacy('\t')
    return out + '}\n'


def early(w, tpl, templates):
    """Files that do not need the map: bookmark, production."""
    flavour = ''.join(f'\t\t{t} = {{ history = ND_1917_{t}_DESC ideology = neutrality }}\n' for t in ('SOV', 'GER', 'AUS', 'ROM', 'ITA', 'BUL'))
    w('common/bookmarks/nd_1917_february.txt', f'''
# Written by tools/scenario_1917.py
bookmarks = {{
	bookmark = {{
		name = ND_BOOKMARK_1917_NAME
		desc = ND_BOOKMARK_1917_DESC
		date = 1917.3.1.12
		picture = GFX_select_date_1939 # vanilla picture, placeholder
		default_country = SOV

{flavour}
		"---" = {{ history = ND_1917_OTHER_DESC }}

		effect = {{ randomize_weather = 19170301 }}
	}}
}}
''')
    for tag, (*_, factories) in C.items():
        base.oob_file(w, tpl, tag, 1917, templates[tag] | base.NEW_TEMPLATES.get(tag, {}) | NEW_TEMPLATES.get(tag, {}), factories)


def setup():
    out = f'''# Written by tools/scenario_1917.py. 1 March 1917.
# nd_scenario_1914 stays the common mark of the mod: the trees, the General Staff window and the AI look at it.
nd_setup_1917 = {{
	if = {{
		limit = {{ NOT = {{ has_global_flag = nd_scenario_1914 }} }}
		log = "ND 1917: start"
		nd_1917_wars = yes # already declared by the history of Russia, this is a spare way
		log = "ND 1917: wars"
		if = {{
			limit = {{ OR = {{ {CITIES['Вильно']} = {{ is_controlled_by = SOV }} {CITIES['Бухарест']} = {{ is_controlled_by = ROM }} }} }}
			log = "ND 1917: the game dropped the occupation, setting it again"
			nd_1917_control = yes
		}}
		if = {{ limit = {{ country_exists = SER }} log = "ND 1917: Serbia is still on the map" }}
		if = {{ limit = {{ country_exists = MNT }} log = "ND 1917: Montenegro is still on the map" }}
		if = {{ limit = {{ ROM = {{ has_capitulated = yes }} }} log = "ND 1917: Romania has capitulated already" }}
		log = "ND 1917: control"
		set_global_flag = nd_scenario_1914
		set_global_flag = {FLAG}
		nd_load_focus_trees = yes
		log = "ND 1917: trees"
''' + ''.join(f'\t\t{t} = {{ {FLAG}_{t.lower()} = yes }}\n' for t in FOCUSES) + '''		log = "ND 1917: focuses"
		nd_1917_units = yes
		log = "ND 1917: units"
		nd_1917_trenches = yes
		log = "ND 1917: trenches"
		nd_1917_occupation = yes
		log = "ND 1917: occupation"
		nd_1917_aviation = yes
		log = "ND 1917: aviation"
		nd_1917_schedule = yes
		log = "ND 1917: schedule"
		nd_off_map_setup = yes
		log = "ND 1917: done"
	}
}

nd_1917_wars = {
''' + diplomacy('\t')
    return out + '}\n\n' + base.aviation(1917, AEROPLANES, AIRFIELDS) + ''.join(focuses(t) for t in FOCUSES)


def control(world):
    """Whole states, used only if the game did not keep the dated blocks of the state files."""
    out = '# Spare way, see nd_setup_1917.\nnd_1917_control = {\n'
    for sid, city in world.towns.items():
        master = world.held_1917.get(world.hubs[sid], city.tag)
        if master != city.tag:
            out += f'\tif = {{ limit = {{ {sid} = {{ NOT = {{ is_controlled_by = {master} }} }} }} {master} = {{ set_state_controller = {sid} }} }}\n'
    return out + '}\n\n'


def write(w, loc, world, arrivals):
    """arrivals: event id -> date of the events of the first scenario that are still ahead."""
    d, units = deploy(world)
    w('common/scripted_effects/nd_1917_units.txt', base.unit_script(world, units, 1917, EQUIPMENT))
    out = setup() + control(world) + '# Trenches of two winters. The line in Romania is new.\nnd_1917_trenches = {\n'
    trenches, moldavia = {}, pixel(0, 47.4)[1]
    for tags, line, level in ((('SOV', 'ROM'), '', 2), (('GER', 'AUS', 'BUL'), '', 3), (('ITA',), 'Изонцо', 2), (('AUS',), 'Изонцо', 3)):
        trenches.update({p: 1 if line == '' and world.points[p][1] > moldavia else level for _, p in d.front(tags, line)})
    for p, level in sorted(trenches.items()):
        out += f'\t{world.state[p]} = {{ add_building_construction = {{ type = nd_trench level = {level} instant_build = yes province = {p} }} }}\n'
    out += '}\n\n# Months of military rule: some order, some hatred.\nnd_1917_occupation = {\n'
    whole = {CITIES[n] for n in WHOLE}
    for sid, city in world.towns.items():
        holder = world.held_1917.get(world.hubs[sid], city.tag)
        if holder != city.tag:
            old = world.held.get(world.hubs[sid], city.tag) != city.tag and sid not in whole
            out += f'\t{sid} = {{ set_compliance = {30 if old else 10} set_resistance = {15 if old else 25} }}\n'
    out += '}\n\n# Dated events of the first scenario that are still ahead\nnd_1917_schedule = {\n'
    for event, (tag, date) in arrivals.items():
        if date > START_DATE:
            out += f'\t{tag} = {{ country_event = {{ id = {event} days = {(date - START_DATE).days} }} }} # {date}\n'
    w('common/scripted_effects/nd_1917_effects.txt', out + '}\n')
    loc('localisation/russian/nd_1917_l_russian.yml', LOC)
    print('1917:', dict(Counter(u[0] for u in units)), 'held provinces', dict(Counter(world.held_1917.values())), 'trenches', len(trenches))
    return d, units

"""Behaviour of the computer players: fronts, production, unit templates and trenches.

descriptor.mod switches off common/ai_strategy and common/ai_templates of the base game, they are
about 1936. Everything the AI needs comes from here:

- GENERAL strategies replace the useful part of the base game's default.txt, they always work;
- CAMPAIGNS is the calendar of historical offensives, it works only with historical focuses on;
- between offensives a front holds its line, see HOLD;
- a country that lost one of the cities in LAST_LINE is off the historical path: the calendar
  no longer holds it back and the game's own judgement decides where to attack.
"""
import csv
import datetime
import os
from collections import namedtuple

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(ROOT + '/data/map/cities.csv', encoding='utf-8-sig') as source:
    CITIES = {r['city']: int(r['id']) for r in csv.DictReader(source, delimiter=';')}

TAGS = ('GER', 'AUS', 'SOV', 'SER', 'MNT', 'ITA', 'ROM', 'BUL', 'TUR')
WAR_ENDS = '1918.3.3'  # Brest-Litovsk; later the calendar holds only the Italian front
ITALY_ENDS = '1918.11.4'

# Parts of the front, districts of both sides.
SECTORS = {
    'prussia': 'Алленштейн Инстербург Гумбиннен Лётцен Лык Ортельсбург Танненберг',
    'konigsberg': 'Кёнигсберг Тильзит Инстербург',
    'narew': 'Млава Ломжа Осовец Белосток Модлин',
    'neman': 'Сувалки Мариамполь Гродно Ковно',
    'courland': 'Либава Тауроген Шавли Митава Виндава',
    'vilna': 'Ковно Вильно Поневеж Молодечно Лида',
    'vistula': 'Варшава Ивангород Радом Кельцы Седлец',
    'lodz': 'Лодзь Калиш Плоцк Ченстохов',
    'silesia': 'Ченстохов Калиш Катовиц Бреслау Позен',
    'brest': 'Брест-Литовск Седлец Белосток Барановичи Пинск',
    'baranovichi': 'Барановичи Слуцк Лида',
    'riga': 'Рига Митава Якобштадт',
    'dvina': 'Рига Венден Двинск Псков Ревель',
    'belarus': 'Минск Молодечно Борисов Могилёв Бобруйск',
    'ukraine': 'Киев Житомир Ровно Бердичев Проскуров',
    'lublin': 'Люблин Холм Замостье Сандомир',
    'galicia_east': 'Львов Тарнополь Броды Рава-Русская Станиславов Теребовля',
    'san': 'Перемышль Ярослав Жешув Рава-Русская',
    'krakow': 'Краков Тарнов Горлице Кельцы',
    'gorlice': 'Горлице Тарнов Жешув Дукла Перемышль',
    'carpathians': 'Дукла Перемышль Стрый Унгвар Мукачево Кашша',
    'volhynia': 'Луцк Ковель Ровно Дубно',
    'bukovina': 'Черновицы Станиславов Коломыя Каменец-Подольский',
    'tarnopol': 'Тарнополь Теребовля Станиславов Броды',
    'drina': 'Сараево Ужице Нови-Сад Белград',
    'belgrade': 'Белград Крагуевац Панчево Нови-Сад',
    'morava': 'Ниш Приштина Видин',
    'isonzo': 'Триест Удине Лайбах',
    'venetia': 'Удине Венеция',
    'tyrol': 'Зальцбург Клагенфурт Венеция Удине',
    'transylvania': 'Кронштадт Германштадт Марошвашархей',
    'wallachia': 'Бухарест Крайова Плоешти Турну-Северин',
    'dobruja': 'Силистрия Констанца Тулча Русе',
    'moldavia': 'Фокшаны Галац Яссы Бакэу',
    'donbass': 'Юзовка Мариуполь Бахмут Купянск',
    'moscow_road': 'Харьков Белгород Курск Орёл Тула',
    'crimea': 'Мелитополь Симферополь Севастополь Керчь',
    'dnieper': 'Полтава Чернигов Киев Екатеринослав Кременчуг',
    'podolia': 'Винница Проскуров Каменец-Подольский Житомир',
}

# execution: careful attacks only with good odds, balanced is a normal offensive,
# rush keeps going with tired troops, as in the great breakthroughs.
Campaign = namedtuple('Campaign', 'key tag enemies start end execution sectors note')
CAMPAIGNS = [Campaign(*row) for row in (
    # Germany
    ('tannenberg', 'GER', 'SOV', '1914.8.23', '1914.9.15', 'balanced', 'prussia', 'Tannenberg and the Masurian Lakes'),
    ('vistula', 'GER', 'SOV', '1914.9.28', '1914.10.27', 'balanced', 'vistula lodz', 'Warsaw and Ivangorod'),
    ('lodz', 'GER', 'SOV', '1914.11.11', '1914.12.17', 'balanced', 'lodz', 'Lodz'),
    ('masuria', 'GER', 'SOV', '1915.2.7', '1915.2.28', 'balanced', 'neman prussia', 'Winter battle in Masuria'),
    ('gorlice', 'GER', 'SOV', '1915.4.27', '1915.7.12', 'rush', 'gorlice san galicia_east courland', 'Gorlice, Galicia, Courland'),
    ('great_advance', 'GER', 'SOV', '1915.7.13', '1915.9.7', 'rush', 'narew vistula neman brest lublin', 'Warsaw, Kovno, Brest-Litovsk'),
    ('vilna', 'GER', 'SOV', '1915.9.8', '1915.10.2', 'balanced', 'vilna', 'Vilna and Sventsiany'),
    ('serbia_1915', 'GER', 'SER MNT', '1915.10.6', '1915.12.5', 'rush', 'belgrade morava', 'Mackensen in Serbia'),
    ('romania_1916', 'GER', 'ROM', '1916.9.18', '1917.1.10', 'rush', 'transylvania wallachia', 'Falkenhayn and Mackensen in Romania'),
    ('zlochow', 'GER', 'SOV', '1917.7.19', '1917.8.5', 'rush', 'tarnopol bukovina', 'Counterstroke at Tarnopol'),
    ('marasesti', 'GER', 'ROM', '1917.8.6', '1917.9.3', 'balanced', 'moldavia', 'Marasesti'),
    ('riga', 'GER', 'SOV', '1917.9.1', '1917.9.21', 'rush', 'riga', 'Riga and Jakobstadt'),
    ('caporetto', 'GER', 'ITA', '1917.10.24', '1917.11.30', 'rush', 'isonzo venetia', 'Caporetto'),
    ('faustschlag', 'GER', 'SOV', '1918.2.18', '1918.3.3', 'rush', 'dvina belarus ukraine', 'Operation Faustschlag'),
    # Austria-Hungary
    ('krasnik', 'AUS', 'SOV', '1914.8.20', '1914.9.11', 'balanced', 'lublin galicia_east', 'Krasnik and Komarow'),
    ('cer', 'AUS', 'SER MNT', '1914.8.12', '1914.8.24', 'balanced', 'drina', 'First invasion of Serbia'),
    ('drina', 'AUS', 'SER MNT', '1914.9.7', '1914.10.4', 'balanced', 'drina', 'Second invasion of Serbia'),
    ('san', 'AUS', 'SOV', '1914.10.1', '1914.11.2', 'balanced', 'san vistula', 'The San and Ivangorod'),
    ('kolubara', 'AUS', 'SER MNT', '1914.11.6', '1914.12.2', 'rush', 'drina belgrade', 'Third invasion, Belgrade falls'),
    ('limanowa', 'AUS', 'SOV', '1914.12.1', '1914.12.17', 'balanced', 'krakow', 'Limanowa'),
    ('carpathian_winter', 'AUS', 'SOV', '1915.1.23', '1915.3.31', 'balanced', 'carpathians', 'Relief of Przemysl'),
    ('gorlice', 'AUS', 'SOV', '1915.5.2', '1915.8.26', 'rush', 'gorlice san galicia_east lublin', 'Gorlice and Lemberg'),
    ('rovno', 'AUS', 'SOV', '1915.8.27', '1915.10.14', 'balanced', 'volhynia tarnopol', 'Lutsk and Rovno'),
    ('serbia_1915', 'AUS', 'SER MNT', '1915.10.6', '1916.1.25', 'rush', 'belgrade drina', 'Fourth invasion, Montenegro'),
    ('trentino', 'AUS', 'ITA', '1916.5.15', '1916.6.10', 'balanced', 'tyrol', 'Trentino'),
    ('romania_1916', 'AUS', 'ROM', '1916.9.18', '1917.1.10', 'balanced', 'transylvania wallachia', 'Romania'),
    ('zlochow', 'AUS', 'SOV', '1917.7.19', '1917.8.5', 'balanced', 'tarnopol bukovina', 'Return to Bukovina'),
    ('caporetto', 'AUS', 'ITA', '1917.10.24', '1917.11.30', 'rush', 'isonzo venetia', 'Caporetto'),
    ('faustschlag', 'AUS', 'SOV', '1918.2.18', '1918.3.3', 'rush', 'ukraine volhynia', 'Operation Faustschlag'),
    ('piave', 'AUS', 'ITA', '1918.6.15', '1918.6.29', 'balanced', 'venetia', 'Piave'),
    # Russia
    ('prussia', 'SOV', 'GER', '1914.8.12', '1914.9.5', 'balanced', 'prussia konigsberg', 'Gumbinnen, Rennenkampf and Samsonov'),
    ('galicia', 'SOV', 'AUS', '1914.8.18', '1914.9.26', 'rush', 'galicia_east lublin', 'Battle of Galicia'),
    ('to_silesia', 'SOV', 'GER AUS', '1914.10.18', '1914.11.10', 'balanced', 'silesia san krakow', 'Pursuit from the Vistula'),
    ('krakow', 'SOV', 'AUS', '1914.11.11', '1914.12.5', 'balanced', 'krakow carpathians', 'Advance on Krakow'),
    ('carpathians', 'SOV', 'AUS', '1915.1.20', '1915.4.20', 'balanced', 'carpathians', 'Battle of the Carpathians, Przemysl falls'),
    ('strypa', 'SOV', 'AUS', '1915.12.27', '1916.1.15', 'careful', 'bukovina tarnopol', 'The Strypa'),
    ('naroch', 'SOV', 'GER', '1916.3.18', '1916.4.1', 'balanced', 'vilna', 'Lake Naroch'),
    ('brusilov', 'SOV', 'AUS', '1916.6.4', '1916.9.20', 'rush', 'volhynia bukovina tarnopol', 'Brusilov offensive'),
    ('baranovichi', 'SOV', 'GER', '1916.7.3', '1916.7.29', 'careful', 'baranovichi', 'Baranovichi'),
    ('mitau', 'SOV', 'GER', '1917.1.5', '1917.1.19', 'careful', 'riga', 'Christmas battles'),
    ('june_offensive', 'SOV', 'GER AUS', '1917.7.1', '1917.7.18', 'balanced', 'tarnopol bukovina galicia_east', 'Kerensky offensive'),
    # Serbia and Montenegro
    ('cer', 'SER', 'AUS', '1914.8.16', '1914.8.24', 'balanced', 'drina', 'Cer'),
    ('srem', 'SER', 'AUS', '1914.9.6', '1914.9.20', 'careful', 'belgrade', 'Raid into Srem'),
    ('kolubara', 'SER', 'AUS', '1914.12.3', '1914.12.15', 'rush', 'belgrade drina', 'Kolubara, Belgrade retaken'),
    ('bosnia', 'MNT', 'AUS', '1914.9.7', '1914.10.20', 'careful', 'drina', 'Raid on Sarajevo'),
    # Italy: eleven battles of the Isonzo; the shortest ones last two weeks here
    *((f'isonzo_{i}', 'ITA', 'AUS', start, end, 'balanced' if i in (1, 2, 6, 10, 11) else 'careful', 'isonzo', f'Isonzo {i}')
      for i, (start, end) in enumerate((
          ('1915.6.23', '1915.7.7'), ('1915.7.18', '1915.8.3'), ('1915.10.18', '1915.11.4'), ('1915.11.10', '1915.12.2'),
          ('1916.3.9', '1916.3.23'), ('1916.8.4', '1916.8.18'), ('1916.9.14', '1916.9.28'), ('1916.10.9', '1916.10.23'),
          ('1916.10.31', '1916.11.14'), ('1917.5.12', '1917.6.8'), ('1917.8.18', '1917.9.12')), 1)),
    ('vittorio_veneto', 'ITA', 'AUS', '1918.10.24', '1918.11.4', 'rush', 'venetia isonzo', 'Vittorio Veneto'),
    # Romania, Bulgaria, Ottoman Empire
    ('transylvania', 'ROM', 'AUS', '1916.8.27', '1916.9.17', 'rush', 'transylvania', 'Into Transylvania'),
    ('marasti', 'ROM', 'GER AUS', '1917.7.22', '1917.8.5', 'balanced', 'moldavia', 'Marasti'),
    ('serbia_1915', 'BUL', 'SER MNT', '1915.10.14', '1915.12.12', 'rush', 'morava', 'Macedonia and Nish'),
    ('dobruja', 'BUL', 'ROM', '1916.9.2', '1917.1.10', 'rush', 'dobruja wallachia', 'Turtucaia, Dobruja, Bucharest'),
    ('dobruja', 'TUR', 'ROM', '1916.9.18', '1917.1.10', 'balanced', 'dobruja', 'VI corps in Dobruja'),
    # The civil war, see tools/civil_war.py
    ('to_kiev', 'SOV', 'UKR', '1918.1.5', '1918.2.10', 'rush', 'dnieper', 'Antonov-Ovseenko and Muravyov'),
    ('donbass_1918', 'SOV', 'WRS', '1918.5.1', '1919.5.18', 'careful', 'donbass', 'Red Southern Front'),
    ('ukraine_1919', 'SOV', 'UKR', '1919.1.5', '1919.8.1', 'rush', 'dnieper podolia', 'Second campaign in Ukraine'),
    ('to_moscow', 'WRS', 'SOV', '1919.5.19', '1919.10.19', 'rush', 'donbass moscow_road', 'Armed Forces of South Russia'),
    ('orel', 'SOV', 'WRS', '1919.10.20', '1920.4.1', 'rush', 'moscow_road donbass', 'Orel, Kastornoe, Rostov'),
    ('north_taurida', 'WRS', 'SOV', '1920.6.6', '1920.10.10', 'balanced', 'crimea donbass', 'Wrangel leaves the Crimea'),
    ('perekop', 'SOV', 'WRS', '1920.10.28', '1920.12.31', 'rush', 'crimea donbass', 'Perekop'),
    ('kiev_1920', 'POL', 'SOV', '1920.4.25', '1920.5.12', 'rush', 'podolia dnieper', 'Polish march on Kiev'),
    ('to_warsaw', 'SOV', 'POL', '1920.5.26', '1920.8.15', 'rush', 'belarus brest vistula', 'Tukhachevsky and Budyonny'),
    ('vistula_1920', 'POL', 'SOV', '1920.8.16', '1920.10.12', 'rush', 'vistula brest belarus', 'Warsaw and the Neman'),
)]

# Pairs that stand still between offensives: country -> enemy -> last day of the calendar.
HOLD = {
    'GER': {'SOV': WAR_ENDS, 'ROM': WAR_ENDS, 'ITA': ITALY_ENDS},
    'AUS': {'SOV': WAR_ENDS, 'SER': WAR_ENDS, 'MNT': WAR_ENDS, 'ROM': WAR_ENDS, 'ITA': ITALY_ENDS},
    'SOV': {'GER': WAR_ENDS, 'AUS': WAR_ENDS, 'BUL': WAR_ENDS, 'TUR': WAR_ENDS},
    'SER': {'AUS': WAR_ENDS, 'BUL': WAR_ENDS},
    'MNT': {'AUS': WAR_ENDS},
    'ITA': {'AUS': ITALY_ENDS},
    'ROM': {'GER': WAR_ENDS, 'AUS': WAR_ENDS, 'BUL': WAR_ENDS, 'TUR': WAR_ENDS},
    'BUL': {'SOV': WAR_ENDS, 'ROM': WAR_ENDS},
    'TUR': {'SOV': WAR_ENDS, 'ROM': WAR_ENDS},
}
# Never lost in the war (Russia: not before 1918). Serbia, Montenegro and Romania
# did lose their capitals and still held the line, so they have no such cities.
LAST_LINE = {
    'GER': 'Кёнигсберг Данциг Позен Бреслау Берлин',
    'AUS': 'Краков Кашша Будапешт Вена Брюнн Загреб',
    'SOV': 'Минск Киев Одесса Псков Санкт-Петербург',
    'ITA': 'Венеция',
    'BUL': 'София',
}
# Long retreats: no counterattacks at all.
RETREATS = [
    ('great_retreat', 'SOV', 'GER AUS', '1915.5.2', '1915.9.30', 'Great Retreat'),
    ('dissolution', 'SOV', 'GER AUS', '1917.11.7', WAR_ENDS, 'The old army goes home'),
    ('golgotha', 'SER', 'AUS BUL', '1915.10.6', '1916.1.20', 'Retreat through Albania'),
]
# (tag, ally, from, to): troops go to the ally's front. DONT is the opposite.
HELP = [
    ('GER', 'AUS', '1914.9.28', '1914.11.10', '9th Army beside the Austrians'),
    ('GER', 'AUS', '1915.1.10', '1918.11.4', 'South Army, 11th Army, Linsingen'),
    ('BUL', 'GER', '1916.9.1', '1917.1.10', 'Mackensen on the Danube'),
    ('TUR', 'BUL', '1916.8.27', '1918.3.3', 'VI corps in Dobruja'),
    ('TUR', 'AUS', '1916.8.1', '1917.9.30', 'XV corps in Galicia'),
    ('SOV', 'ROM', '1916.8.27', '1918.3.3', 'Romanian front'),
]
DONT = [('GER', 'AUS', '1914.8.1', '1914.9.27'), ('GER', 'AUS', '1914.11.11', '1915.1.9'),
        ('GER', 'TUR', None, None), ('AUS', 'TUR', None, None), ('SOV', 'SER', None, None), ('SOV', 'MNT', None, None),
        ('ITA', 'SOV', None, None), ('ITA', 'SER', None, None), ('ITA', 'MNT', None, None), ('ITA', 'ROM', None, None)]


def states(names):
    found = [CITIES[n] for s in names.split() for n in SECTORS[s].split()]
    return list(dict.fromkeys(found))


def last_line(tag):
    """The calendar holds a country back only while all these cities are safe."""
    return [f'controls_state = {CITIES[n]}' for n in LAST_LINE.get(tag, '').split()]


def strategy(**fields):
    lines = []
    for key, value in fields.items():
        for v in value if isinstance(value, (list, tuple)) else [value]:
            lines.append(f'\t\t{key} = {v}')
    return '\tai_strategy = {\n' + '\n'.join(lines) + '\n\t}\n'


def block(name, enable, body, tag=None, note=''):
    allowed = f'\tallowed = {{ original_tag = {tag} }}\n' if tag else ''
    lines = '\n'.join('\t\t' + e for e in enable)
    return ((f'# {note}\n' if note else '')
            + f'{name} = {{\n{allowed}\tenable = {{\n{lines}\n\t}}\n\tabort_when_not_enabled = yes\n\n{body}}}\n')


def dates(start, end):
    """Both days belong to the period."""
    def shift(day, delta):
        d = datetime.date(*map(int, day.split('.'))) + datetime.timedelta(delta)
        return f'{d.year}.{d.month}.{d.day}'
    return ([f'date > {shift(start, -1)}'] if start else []) + ([f'date < {shift(end, 1)}'] if end else [])


def control(tag, priority, execution, attack, manual):
    return strategy(type='front_control', tag=tag, ratio=0.25, priority=priority, ordertype='front',
                    execution_type=execution, execute_order=attack, manual_attack=manual)


def at_war(enemies):
    wars = [f'has_war_with = {e}' for e in enemies]
    return wars if len(wars) == 1 else ['OR = { ' + ' '.join(wars) + ' }']


HISTORICAL = ['has_global_flag = nd_scenario_1914', 'is_historical_focus_on = yes']


def fronts():
    out = '# Historical course of the war, written by tools/ai.py. Works only with historical focuses.\n\n'
    for tag, enemies in HOLD.items():
        for enemy, end in enemies.items():
            out += block(f'nd_{tag}_hold_{enemy}', HISTORICAL + [f'has_war_with = {enemy}'] + dates(None, end) + last_line(tag),
                         control(enemy, 50, 'careful', 'no', 'yes'), tag, 'Holds the line between offensives') + '\n'
    for key, tag, enemies, start, end, note in RETREATS:
        body = ''.join(control(e, 150, 'careful', 'no', 'no') for e in enemies.split())
        out += block(f'nd_{tag}_{key}', HISTORICAL + at_war(enemies.split()) + dates(start, end) + last_line(tag), body, tag, note) + '\n'
    for c in CAMPAIGNS:
        enemies, area = c.enemies.split(), states(c.sectors)
        body = ''.join(control(e, 100, c.execution, 'yes', 'yes') for e in enemies)
        body += strategy(type='front_unit_request', state=area, value=60)
        body += strategy(type='force_concentration_target_weight', state=area, value=100)
        body += strategy(type='force_concentration_front_factor', tag=enemies, value=50)
        body += strategy(type='force_concentration_factor', value={'careful': 5, 'balanced': 10, 'rush': 20}[c.execution])
        out += block(f'nd_{c.tag}_{c.key}', HISTORICAL + at_war(enemies) + dates(c.start, c.end), body, c.tag,
                     f'{c.note}, {c.start} - {c.end}') + '\n'
    for i, (tag, ally, start, end, note) in enumerate(HELP):
        out += block(f'nd_{tag}_help_{ally}_{i}', HISTORICAL + [f'is_in_faction_with = {ally}'] + dates(start, end),
                     strategy(type='force_defend_ally_borders', id=ally, value=100), tag, note) + '\n'
    for i, (tag, ally, start, end) in enumerate(DONT):
        out += block(f'nd_{tag}_leave_{ally}_{i}', HISTORICAL + [f'is_in_faction_with = {ally}'] + dates(start, end),
                     strategy(type='dont_defend_ally_borders', id=ally, value=100), tag) + '\n'
    return out


def general():
    def values(kind, table):
        return ''.join(strategy(type=kind, id=k, value=v) for k, v in table.items())
    always = ['always = yes']
    out = '# Works for every AI country. Based on default.txt of the base game, without 1936. Written by tools/ai.py.\n\n'
    out += block('nd_default_army', always,
                 values('role_ratio', {'infantry': 95, 'cavalry': 5})
                 + values('equipment_production_factor', {'infantry': 40, 'artillery': 25, 'support': 15})
                 + values('equipment_production_surplus_management',
                          {'infantry_equipment': 10, 'artillery_equipment': 8, 'support_equipment': 5, 'anti_air_equipment': 1})
                 + strategy(type='area_priority', id='europe', value=100)
                 + strategy(type='garrison_reinforcement_priority', value=100)
                 + values('template_prio', {'infantry': 60, 'cavalry': -50})) + '\n'
    out += block('nd_default_air', ['num_of_military_factories > 14'],
                 values('unit_ratio', {'fighter': 60, 'cas': 15, 'tactical_bomber': 10, 'scout_plane': 15})
                 + values('equipment_production_factor', {'fighter': -30, 'cas': -30, 'tactical_bomber': -30}),
                 note='Aeroplanes only where industry allows it') + '\n'
    out += block('nd_no_landings', always, ''.join(strategy(type='invade', id=t, value=-100) for t in TAGS),
                 note='There are no fleets on this map') + '\n'
    out += block('nd_default_political_power', always,
                 values('pp_spend_amount', {'idea': 100, 'decision': 100})) + '\n'
    out += block('nd_save_power_for_conscription', ['has_war = yes', 'manpower_per_military_factory < 500'],
                 values('pp_spend_priority', {'relation': -9999, 'guarantee': -9999})) + '\n'
    out += block('nd_dont_sell_weapons', ['has_war = yes'],
                 values('equipment_market_for_sale_threshold',
                        {'infantry': 20000, 'support': 6000, 'artillery': 1000, 'motorized': 1000, 'train': 50})) + '\n'
    # The AI never starts a line for equipment that only a new company needs, so it gets an order.
    for name, tech, archetype, limit in (
            ('assault', 'nd_assault_troops_1916', 'nd_assault_equipment', 4000),
            ('gas', 'nd_gas_1915', 'nd_gas_equipment', 4000)):
        out += block(f'nd_{name}_equipment', [f'has_tech = {tech}', 'num_of_military_factories > 14',
                                              f'has_equipment = {{ {archetype} < {limit} }}'],
                     strategy(type='equipment_production_min_factories_archetype', id=archetype, value=1),
                     tag='GER' if name == 'gas' else None) + '\n'
    out += block('nd_support_equipment', ['num_of_military_factories > 4', 'has_equipment = { support_equipment < 3000 }'],
                 strategy(type='equipment_production_min_factories_archetype', id='support_equipment', value=1)) + '\n'
    return out


# Battalions of a line regiment, as in TEMPLATES of tools/oob.py and tools/neutrals.py.
REGIMENTS = {4: ('SOV', 'AUS', 'BUL'), 3: ('GER', 'TUR', 'ROM', 'SER', 'MNT', 'ITA', 'ALB', 'SWE', 'NOR', 'DEN', 'WRS', 'UKR', 'FIN', 'POL', 'EST', 'LAT', 'LIT')}


def templates():
    def target(name, prio, line, support, regimental='', upgrade='', following='', extra=''):
        side = f'\t\t\tregimental_support = {{ {regimental} }}\n' if regimental else ''
        field = f'\t\tcan_upgrade_in_field = {{ {upgrade} }}\n' if upgrade else ''
        chain = f'\n\t\treplace_at_match = 1.5\n\t\treplace_with = {following}\n\t\ttarget_min_match = 0.5\n' if following else ''
        return (f'\t{name} = {{\n\t\tupgrade_prio = {{\n\t\t\tbase = 1\n{prio}\t\t}}\n{extra}{field}'
                f'\t\ttarget_template = {{\n\t\t\tsupport = {{ {support} }}\n{side}\t\t\tregiments = {{ {line} }}\n\t\t}}\n{chain}\t}}\n')

    def when(factor, *conditions):
        return f'\t\t\tmodifier = {{\n\t\t\t\tfactor = {factor}\n' + ''.join(f'\t\t\t\t{c}\n' for c in conditions) + '\t\t\t}\n'

    out = ('# Units are regiments and brigades, so the divisions of the base game are switched off.\n'
           '# Written by tools/ai.py.\n\n')
    rich = 'has_equipment = { infantry_equipment > 3000 } has_equipment = { support_equipment > 1000 }'
    mg = 'fire_support = 1'
    for size, tags in REGIMENTS.items():
        for tag in tags:
            n = f'nd_{tag}'
            gas = ' nd_gas_company = 1' if tag == 'GER' else ''
            # German regiments have their own guns, as in TEMPLATES of tools/oob.py.
            line = f'infantry = {size}' + (' artillery_brigade = 1' if tag == 'GER' else '')
            out += (f'nd_infantry_{tag} = {{\n\tavailable_for = {{ {tag} }}\n\trole = infantry\n\tupgrade_prio = {{ base = 5 }}\n\n'
                    + target(f'{n}_infantry_1914', when(2), line, 'artillery = 1 engineer = 1',
                             upgrade=rich, following=f'{n}_infantry_1915')
                    + target(f'{n}_infantry_1915', when(3, 'date > 1915.6.1', 'has_equipment = { support_equipment > 1000 }'),
                             line, 'artillery = 1 engineer = 1', mg, rich, f'{n}_infantry_1916')
                    + target(f'{n}_infantry_1916', when(4, 'has_tech = nd_trench_mortars_1916', 'has_equipment = { support_equipment > 1500 }'),
                             line, 'artillery = 1 engineer = 1 nd_mortar_company = 1', mg, rich, f'{n}_infantry_1917')
                    + target(f'{n}_infantry_1917', when(5, 'has_tech = nd_assault_troops_1916', 'has_equipment = { nd_assault_equipment > 500 }',
                                                        *(['has_equipment = { nd_gas_equipment > 500 }'] if gas else [])),
                             line, f'artillery = 1 engineer = 1 nd_mortar_company = 1 nd_assault_company = 1{gas}', mg,
                             extra='\t\treinforce_prio = 2\n')
                    + '}\n\n')
    everyone = ' '.join(t for tags in REGIMENTS.values() for t in tags)
    out += (f'nd_cavalry = {{\n\tavailable_for = {{ {everyone} }}\n\trole = cavalry\n\tupgrade_prio = {{ base = 1 }}\n\n'
            + target('nd_cavalry_brigade', when(2), 'cavalry = 2', 'artillery = 1') + '}\n\n')
    out += (f'nd_suppression = {{\n\tavailable_for = {{ {everyone} }}\n\trole = suppression\n\tupgrade_prio = {{ base = 0.5 }}\n\n'
            + target('nd_occupation_brigade', when(2), 'cavalry = 2', 'military_police = 1', extra='\t\treinforce_prio = 0\n') + '}\n\n')
    # The headquarters unit of the base game, unchanged.
    out += ('nd_hq = {\n\trole = hq_role\n\tupgrade_prio = { base = 0 }\n\n\tnd_hq_default = {\n\t\tupgrade_prio = { base = 0 }\n'
            '\t\ttarget_template = {\n\t\t\tsupport = { hq_support_company = 1 }\n\t\t\tregiments = { infantry = 4 }\n\t\t}\n\t}\n}\n')
    return out


def trenches():
    """The AI cannot place trenches itself: once a month it orders them in a district on the front."""
    return '''# Written by tools/ai.py. AI countries dig in: a queued order, their own factories build it.
on_actions = {
	on_monthly = {
		effect = {
			if = {
				limit = {
					is_ai = yes
					has_war = yes
					has_global_flag = nd_scenario_1914
					date > 1914.10.31
					num_of_civilian_factories > 4
				}
				random_controlled_state = {
					limit = {
						any_neighbor_state = {
							CONTROLLER = { has_war_with = ROOT }
						}
					}
					add_building_construction = {
						type = nd_trench
						level = 1
						instant_build = no
						province = {
							all_provinces = yes
							limit_to_border = yes
						}
					}
				}
			}
		}
	}
}
'''


def write(w):
    w('common/ai_strategy/nd_general.txt', general())
    w('common/ai_strategy/nd_fronts.txt', fronts())
    w('common/ai_templates/nd_templates.txt', templates())
    w('common/on_actions/nd_ai_on_actions.txt', trenches())
    w('common/defines/nd_ai.lua', '''
-- November Dawn: a unit is a regiment, a third of a base game division in men and equipment,
-- so the AI has to want more of them and fewer aeroplanes for each.
NDefines.NAI.WANTED_UNITS_INDUSTRY_FACTOR = 3.2
NDefines.NAI.WANTED_UNITS_MANPOWER_DIVISOR = 10500
NDefines.NAI.WANTED_UNITS_MAX_WANTED_CAP = 1000
NDefines.NAI.WANTED_LAND_PLANES_PER_DIVISION = 5
''')

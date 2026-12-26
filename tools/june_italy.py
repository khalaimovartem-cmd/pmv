"""Side front of the separate mod june_front: Tunisia from November 1942 and Italy from July 1943.

Britain stands for all of the western Allies and Italy for all of the Axis there, so that Germany
keeps its army in the east. Italy has no home army until the landing in Sicily. Everything starts
by date in the daily check of Italy. Only Tunisia of North Africa is on the map.

data/ww2/nd_1943_italy.csv lists the troops. Run `python tools/june_italy.py` to write the files,
with `check` to check them.
"""
import csv
import re
import sys
from collections import Counter, OrderedDict
from functools import cache
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import june_army
from june_army import MOD, indent, km

HEAD = '# Written by tools/june_italy.py\n'
TABLE = june_army.geo.ROOT / 'data/ww2/nd_1943_italy.csv'
TUNISIA, TUNISIA_LATEST, TUNISIA_END = '1942.11.16', '1943.4.1', '1943.5.12'  # the check is `date >`, a day before
HUSKY, SALERNO = '1943.7.9', '1943.9.8'
TUNIS, SOUSSE, CATANIA, ROME, BOLOGNA, SALERNO_STATE, TARANTO, CORSICA = 335, 336, 333, 326, 322, 327, 329, 337

# town -> longitude, latitude, state. The nearest province of the state is taken from the map.
PLACES = {
    'Тунис': (10.0, 36.8, TUNIS), 'Меджез-эль-Баб': (9.6, 36.6, TUNIS), 'Хаммам-Лиф': (10.6, 36.6, TUNIS),
    'Энфидавиль': (10.3, 36.15, SOUSSE), 'Ле-Кеф': (9.2, 35.6, SOUSSE), 'Сус': (10.6, 35.8, SOUSSE), 'Махдия': (10.6, 35.2, SOUSSE),
    'Сиракузы': (15.3, 37.07, CATANIA), 'Пакино': (15.1, 36.7, CATANIA), 'Рагуза': (14.7, 36.85, CATANIA), 'Джела': (14.3, 37.1, CATANIA),
    'Катания': (15.0, 37.5, CATANIA), 'Энна': (14.2, 37.6, 331), 'Палермо': (13.36, 38.1, 331), 'Агридженто': (13.1, 37.6, 331),
    'Мессина': (15.5, 38.19, 332), 'Реджо-ди-Калабрия': (15.7, 38.1, 330), 'Козенца': (16.5, 39.0, 330),
    'Салерно': (15.2, 40.3, SALERNO_STATE), 'Неаполь': (14.3, 40.9, SALERNO_STATE), 'Потенца': (15.8, 40.7, 328), 'Бари': (16.8, 41.0, 328),
    'Таранто': (17.1, 40.5, TARANTO), 'Рим': (12.5, 41.9, ROME), 'Флоренция': (11.2, 43.8, 325), 'Болонья': (11.34, 44.5, BOLOGNA),
    'Милан': (9.2, 45.4, 321),
}
# wave -> provinces taken by the Allies on the first day, with the level of the port they build there
BEACHES = {
    'tunisia': {'Ле-Кеф': 0, 'Махдия': 0, 'Сус': 3},
    'husky': {'Сиракузы': 5, 'Пакино': 0, 'Рагуза': 0, 'Джела': 3},
    'salerno': {'Салерно': 5, 'Таранто': 4},
}
SUPPORT = ['artillery', 'engineer', 'anti_tank', 'recon']
TEMPLATES = {
    'ENG': {'Infantry Brigade': ({'infantry': 3, 'artillery_brigade': 1}, SUPPORT),
            'Armoured Brigade': ({'medium_armor': 3, 'motorized': 1}, ['artillery', 'engineer', 'recon'])},
    'ITA': {'Reggimento Fanteria': ({'infantry': 3, 'artillery_brigade': 1}, ['artillery', 'engineer', 'anti_tank']),
            'Reggimento Bersaglieri': ({'motorized': 3}, ['artillery', 'engineer']),
            'Reggimento Costiero': ({'infantry': 3}, []),
            'Panzergrenadier-Regiment': ({'motorized': 3, 'artillery_brigade': 1}, SUPPORT),
            'Grenadier-Regiment': ({'infantry': 3, 'artillery_brigade': 1}, SUPPORT)},
}
# Locked templates with their own names: the AI cannot rebuild or train them, and they can be deleted by name.
SUFFIX = {'tunisia': 'Tunisia', 'husky': 'Italia', 'salerno': 'Italia'}

ALLIED_TECH = june_army.BASE + ' infantry_weapons2 support_weapons artillery1 antitank1 interwar_antiair antiair1'
MODERN, PLAIN = june_army.TANK_TECH['SOV']
SHERMAN = 'medium_tank_chassis_2'
# Reserves for replacements: manpower, then STOCK_TYPES
RESERVES = {
    ('ENG', 'tunisia'): (120000, 40, 1500, 12000, 600, 800, 400), ('ITA', 'tunisia'): (60000, 0, 300, 5000, 200, 200, 100),
    ('ENG', 'husky'): (350000, 100, 4000, 40000, 2000, 2500, 1200), ('ITA', 'husky'): (320000, 40, 800, 15000, 600, 600, 300),
    ('ENG', 'salerno'): (150000, 40, 1500, 15000, 800, 1000, 400), ('ITA', 'salerno'): (60000, 0, 300, 5000, 200, 200, 100),
}
STOCK_TYPES = ('train_equipment_1 motorized_equipment_1 infantry_equipment_1 artillery_equipment_1 support_equipment_1 '
               'anti_tank_equipment_1').split()
TANKS = {'tunisia': 200, 'husky': 600, 'salerno': 200}
FUEL = 60000
GENERALS = {
    'tunisia': {'ENG': 'ENG_harold_alexander ENG_bernard_montgomery ENG_kenneth_anderson', 'ITA': 'ITA_ezio_rosi'},
    'husky': {'ENG': 'ENG_harold_alexander ENG_bernard_montgomery ENG_oliver_leese USA_george_s_patton USA_omar_bradley',
              'ITA': 'ITA_ezio_rosi ITA_alfredo_guzzoni'},
    'salerno': {'ENG': 'USA_mark_clark USA_lucian_truscott'},
}
# Only while the two are at war. No air force of the Allies is on the map, hence the last line of the first idea.
IDEAS = {
    'jf_italy_expedition': ('ENG', 'ITA', {
        'supply_consumption_factor': -.5, 'army_fuel_consumption_factor': -.7, 'no_supply_grace': 168, 'convoy_escort_efficiency': .5,
        'enemy_army_bonus_air_superiority_factor': -.6}),
    'jf_italy_fleet_in_port': ('ITA', 'ENG', {'convoy_raiding_efficiency_factor': -.8}),
    'jf_italy_home_defence': ('ITA', 'ENG', {'army_core_defence_factor': .15, 'dig_in_speed_factor': .25}),
}
AXIS = ('GER', 'ROM', 'HUN', 'SLO', 'FIN', 'BUL')
PICTURES = {1: 'italian_tank_desert', 2: 'generic_army', 3: 'ast_troops_landing', 4: 'soldiers_marching', 5: 'generic_sign_treaty1'}
TEXT = {
    'russian': {
        'jf_italy.1.t': 'Бои за Тунис',
        'jf_italy.1.d': 'После высадки союзников в Алжире и Марокко Германия и Италия перебросили войска в Тунис. Британцы и американцы вышли к горным проходам, итальянские и немецкие полки держат дороги на Тунис и Бизерту.',
        'jf_italy.1.a': 'Африка снова в сводках',
        'jf_italy.2.t': 'Конец войны в Африке',
        'jf_italy.2.d': 'Последние войска Оси в Тунисе сложили оружие. Северная Африка потеряна, между союзниками и Сицилией осталось только море.',
        'jf_italy.2.a': 'Что дальше?',
        'jf_italy.3.t': 'Высадка в Сицилии',
        'jf_italy.3.d': 'Началась операция «Хаски». На рассвете британские, канадские и американские дивизии высадились на юге Сицилии. Италия поднимает армию на собственной земле.',
        'jf_italy.3.a': 'Война пришла в Италию',
        'jf_italy.4.t': 'Высадка у Салерно',
        'jf_italy.4.d': 'Союзники высадились у Салерно и вошли в Таранто. Бои идут уже на материке, к югу от Неаполя.',
        'jf_italy.4.a': 'Сапог захвачен с носка',
        'jf_italy.5.t': 'Италия прекращает огонь',
        'jf_italy.5.d': 'Рим подписал перемирие с союзниками. Бои на полуострове закончились, занятые союзниками области остаются под их управлением.',
        'jf_italy.5.a': 'На одного противника меньше',
        'jf_italy_expedition': 'Экспедиционные силы',
        'jf_italy_expedition_desc': 'Конвои, плавучие причалы и авиация союзников обеспечивают войска за морем.',
        'jf_italy_fleet_in_port': 'Флот без топлива',
        'jf_italy_fleet_in_port_desc': 'Мазута не хватает, и корабли почти не выходят на перехват конвоев.',
        'jf_italy_home_defence': 'Бои на своей земле',
        'jf_italy_home_defence_desc': 'Горы, реки и узкие дороги помогают тем, кто обороняется.',
    },
    'english': {
        'jf_italy.1.t': 'The Battle for Tunisia',
        'jf_italy.1.d': 'After the Allied landings in Algeria and Morocco, Germany and Italy rushed troops to Tunisia. The British and the Americans have reached the mountain passes, while Italian and German regiments hold the roads to Tunis and Bizerte.',
        'jf_italy.1.a': 'Africa is back in the reports',
        'jf_italy.2.t': 'The End in Africa',
        'jf_italy.2.d': 'The last Axis troops in Tunisia have laid down their arms. North Africa is lost, and only the sea lies between the Allies and Sicily.',
        'jf_italy.2.a': 'What comes next?',
        'jf_italy.3.t': 'Landing in Sicily',
        'jf_italy.3.d': 'Operation Husky has begun. At dawn British, Canadian and American divisions came ashore in the south of Sicily. Italy is raising an army on its own soil.',
        'jf_italy.3.a': 'The war has come to Italy',
        'jf_italy.4.t': 'Landing at Salerno',
        'jf_italy.4.d': 'The Allies have landed at Salerno and entered Taranto. The fighting is now on the mainland, south of Naples.',
        'jf_italy.4.a': 'Up the boot from the toe',
        'jf_italy.5.t': 'Italy Ceases Fire',
        'jf_italy.5.d': 'Rome has signed an armistice with the Allies. The fighting on the peninsula is over, and the regions taken by the Allies remain under their administration.',
        'jf_italy.5.a': 'One enemy fewer',
        'jf_italy_expedition': 'Expeditionary Force',
        'jf_italy_expedition_desc': 'Allied convoys, floating piers and aircraft sustain the troops overseas.',
        'jf_italy_fleet_in_port': 'A Fleet Without Fuel',
        'jf_italy_fleet_in_port_desc': 'Fuel oil is short, and the ships hardly ever sail against convoys.',
        'jf_italy_home_defence': 'Fighting on Home Soil',
        'jf_italy_home_defence_desc': 'Mountains, rivers and narrow roads help the defender.',
    },
}


@cache
def rows():
    with open(TABLE, encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


@cache
def spot(place):
    """town -> province, state"""
    lon, lat, state = PLACES[place]
    return min(june_army.districts()[state], key=lambda item: km((lon, lat), item[1]))[0], state


def label(tag, name, wave):
    return f'{name} ({SUFFIX[wave]})'


def group(wave, tag):
    return [row for row in rows() if row['wave'] == wave and row['tag'] == tag]


def count(wave, tag, template):
    """Units of a template; the waves in Italy share one."""
    return sum(len(row['units'].split('; ')) for row in rows()
               if row['tag'] == tag and row['template'] == template and SUFFIX[row['wave']] == SUFFIX[wave])


def learn(names):
    return 'set_technology = {\n' + ''.join(f'{name} = 1\n' for name in names.split()) + 'popup = no\n}\n'


def prepare(wave, tag):
    """Technologies, generals, reserves and templates, in the scope of the country."""
    text = ''
    if tag == 'ENG':
        text += (f'if = {{\nlimit = {{ NOT = {{ has_country_flag = jf_italy_armed }} }}\nset_country_flag = jf_italy_armed\n{learn(ALLIED_TECH)}'
                 f'if = {{\nlimit = {{ has_dlc = "{june_army.NSB}" }}\n{learn(MODERN)}'
                 f'create_equipment_variant = {{\nname = "Sherman"\ntype = {SHERMAN}\nmodules = {{\nmain_armament_slot = tank_medium_cannon\n'
                 'turret_type_slot = tank_medium_three_man_tank_turret\nsuspension_type_slot = tank_bogie_suspension\n'
                 'armor_type_slot = tank_welded_armor\nengine_type_slot = tank_gasoline_engine\n}\n'
                 f'upgrades = {{\ntank_nsb_engine_upgrade = 2\ntank_nsb_armor_upgrade = 2\n}}\n}}\n}}\nelse = {{\n{learn(PLAIN)}}}\n}}\n')
    for name in GENERALS[wave].get(tag, '').split():
        text += f'if = {{\nlimit = {{ NOT = {{ has_character = {name} }} }}\nrecruit_character = {name}\n}}\n'
    men, *stock = RESERVES[tag, wave]
    text += f'add_manpower = {men}\nadd_fuel = {FUEL}\n'
    text += ''.join(f'add_equipment_to_stockpile = {{ type = {kind} amount = {amount} producer = {tag} }}\n'
                    for kind, amount in zip(STOCK_TYPES, stock) if amount)
    if tag == 'ENG':
        text += (f'if = {{\nlimit = {{ has_dlc = "{june_army.NSB}" }}\nadd_equipment_to_stockpile = {{ type = {SHERMAN} amount = {TANKS[wave]} producer = ENG }}\n}}\n'
                 f'else = {{\nadd_equipment_to_stockpile = {{ type = medium_tank_equipment_2 amount = {TANKS[wave]} producer = ENG }}\n}}\n')
    for name in dict.fromkeys(row['template'] for row in group(wave, tag)):
        full = label(tag, name, wave)
        body = june_army.template(full, TEMPLATES[tag][name]).replace(f'name = "{full}"\n', f'name = "{full}"\nis_locked = yes\n')
        text += (f'if = {{\nlimit = {{ NOT = {{ has_template = "{full}" }} }}\n{body}'
                 f'set_division_template_cap = {{ division_template = "{full}" division_cap = {count(wave, tag, name)} }}\n}}\n')
    return text


def create(row, province):
    """A block for each unit; tanks need a finished design when the designer is on."""
    text = ''
    for name in row['units'].split('; '):
        division = (f'name = \\"{name}\\" division_template = \\"{label(row["tag"], row["template"], row["wave"])}\\" '
                    f'start_experience_factor = {row["start_experience"]} start_equipment_factor = {row["strength"]} start_manpower_factor = {row["strength"]}')
        line = lambda design: (f'create_unit = {{ division = "{division}{design}" owner = {row["tag"]} prioritize_location = {province} count = 1 }}\n')
        if 'medium_armor' in TEMPLATES[row['tag']][row['template']][0]:
            design = f' force_equipment_variants = {{ {SHERMAN} = {{ owner = \\"ENG\\" version_name = \\"Sherman\\" }} }}'
            text += f'if = {{\nlimit = {{ has_dlc = "{june_army.NSB}" }}\n{line(design)}}}\nelse = {{\n{line("")}}}\n'
        else:
            text += line('')
    return text


def spawn(wave, tag):
    by_province = OrderedDict()
    for row in group(wave, tag):
        by_province.setdefault(spot(row['place']), []).append(create(row, spot(row['place'])[0]))
    text = ''
    for (province, state), blocks in by_province.items():
        body = ''.join(blocks)
        if tag == 'ENG' or wave == 'tunisia':  # their ground has just been handed over
            text += f'{state} = {{\n{body}}}\n'
        else:  # a town that is lost sends its troops to the capital; a state on the coast is already divided by the landing
            text += (f'if = {{\nlimit = {{ ITA = {{ controls_province = {province} }} }}\n{state} = {{\n{body}}}\n}}\n'
                     f'else = {{\nITA = {{\ncapital_scope = {{\n' + re.sub(r' prioritize_location = \d+', '', body) + '}\n}\n}\n')
    return text


def beaches(wave):
    text = ''
    for place, port in BEACHES[wave].items():
        province, state = spot(place)
        text += f'ENG = {{ set_province_controller = {province} }}\n'
        if port:
            text += f'{state} = {{ set_building_level = {{ type = naval_base level = {port} province = {province} instant_build = yes }} }}\n'
    return text


def give_ideas(tag, names):
    return ''.join(f'if = {{\nlimit = {{ NOT = {{ has_idea = {name} }} }}\nadd_ideas = {name}\n}}\n' for name in names if IDEAS[name][0] == tag)


def wave_effect(wave, before='', ideas=()):
    return (before + beaches(wave)
            + ''.join(f'{tag} = {{\n{give_ideas(tag, ideas)}{prepare(wave, tag)}}}\n' for tag in ('ENG', 'ITA'))
            + spawn(wave, 'ITA') + spawn(wave, 'ENG'))


def delete(tag, waves):
    names = dict.fromkeys(label(tag, row['template'], row['wave']) for wave in waves for row in group(wave, tag))
    return f'{tag} = {{\n' + ''.join(f'if = {{\nlimit = {{ has_template = "{name}" }}\ndelete_unit_template_and_units = {{ division_template = "{name}" disband = no }}\n}}\n'
                                      for name in names) + '}\n'


def news(number):
    return f'ITA = {{ news_event = {{ id = jf_italy.{number} hours = 6 }} }}\n'


def effects():
    war = 'jf_italy_war = yes\n'
    tunisia = wave_effect('tunisia', f'''if = {{
limit = {{ {CORSICA} = {{ is_owned_by = FRA }} }}
FRA = {{ set_capital = {{ state = {CORSICA} remember_old_capital = no }} }}
}}
{TUNIS} = {{ transfer_state_to = ITA }}
{SOUSSE} = {{ transfer_state_to = ITA }}
{war}''', ('jf_italy_expedition', 'jf_italy_fleet_in_port'))
    text = f'''
# Every day, scope of Italy
jf_italy_daily = {{
if = {{
limit = {{
date > {TUNISIA}
NOT = {{ has_global_flag = jf_italy_over }}
}}
if = {{
limit = {{ jf_italy_can_start_tunisia = yes }}
set_global_flag = jf_italy_tunisia
jf_italy_start_tunisia = yes
}}
if = {{
limit = {{
date > {TUNISIA_END}
has_global_flag = jf_italy_tunisia
NOT = {{ has_global_flag = jf_italy_tunisia_over }}
}}
set_global_flag = jf_italy_tunisia_over
jf_italy_end_tunisia = yes
}}
if = {{
limit = {{ jf_italy_can_start_husky = yes }}
set_global_flag = jf_italy_husky
jf_italy_start_husky = yes
}}
if = {{
limit = {{ jf_italy_can_start_salerno = yes }}
set_global_flag = jf_italy_salerno
jf_italy_start_salerno = yes
}}
if = {{
limit = {{ jf_italy_must_stop = yes }}
set_global_flag = jf_italy_over
jf_italy_armistice = yes
}}
}}
}}

# Italy is the one that declares war: its allies are not called to an attack on their own.
jf_italy_war = {{
if = {{
limit = {{ NOT = {{ ITA = {{ has_war_with = ENG }} }} }}
ITA = {{ declare_war_on = {{ target = ENG type = annex_everything }} }}
}}
}}

jf_italy_start_tunisia = {{
{tunisia}{news(1)}}}

# The Allies leave for Sicily. A player who still holds Tunis keeps it.
jf_italy_end_tunisia = {{
{delete('ENG', ['tunisia'])}if = {{
limit = {{ jf_italy_keeps_tunis = no }}
{delete('ITA', ['tunisia'])}{TUNIS} = {{ transfer_state_to = ENG }}
{SOUSSE} = {{ transfer_state_to = ENG }}
{news(2)}}}
}}

jf_italy_start_husky = {{
{wave_effect('husky', war, IDEAS)}{news(3)}}}

jf_italy_start_salerno = {{
{wave_effect('salerno')}{news(4)}}}

# Italy leaves the war with the Allies. If it lost its capital to them, it leaves the war in the east too.
jf_italy_armistice = {{
every_state = {{
limit = {{
is_owned_by = ITA
is_controlled_by = ENG
}}
transfer_state_to = ENG
}}
ITA = {{
if = {{
limit = {{
is_in_faction = yes
is_faction_leader = no
}}
leave_faction = yes
}}
if = {{
limit = {{ has_war_with = SOV }}
white_peace = {{ tag = SOV }}
}}
white_peace = {{ tag = ENG }}
}}
{delete('ENG', ['tunisia'])}{news(5)}}}
'''
    return indent(HEAD + text)


def triggers():
    ground = lambda states: ''.join(f'{state} = {{ is_controlled_by = ITA }}\n' for state in states)
    return indent(HEAD + f'''
# All in the scope of Italy. The side front needs Italy in the alliance of Germany.
jf_italy_ready = {{
has_capitulated = no
country_exists = ENG
ENG = {{ has_capitulated = no }}
country_exists = GER
is_in_faction_with = GER
NOT = {{ is_in_faction_with = ENG }}
}}

jf_italy_can_start_tunisia = {{
date > {TUNISIA}
date < {TUNISIA_LATEST}
NOT = {{ has_global_flag = jf_italy_tunisia }}
{TUNIS} = {{ is_owned_by = FRA is_controlled_by = FRA }}
{SOUSSE} = {{ is_owned_by = FRA is_controlled_by = FRA }}
jf_italy_ready = yes
}}

jf_italy_can_start_husky = {{
date > {HUSKY}
NOT = {{ has_global_flag = jf_italy_husky }}
{ground((CATANIA, ROME))}jf_italy_ready = yes
}}

jf_italy_can_start_salerno = {{
date > {SALERNO}
has_global_flag = jf_italy_husky
NOT = {{ has_global_flag = jf_italy_salerno }}
has_war_with = ENG
{ground((SALERNO_STATE, TARANTO))}jf_italy_ready = yes
}}

# A player at the head of Italy decides alone when a lost Rome ends the war.
jf_italy_must_stop = {{
has_war_with = ENG
has_capitulated = no
OR = {{
NOT = {{ is_in_faction_with = GER }}
AND = {{
is_ai = yes
{ROME} = {{ is_controlled_by = ENG }}
{BOLOGNA} = {{ is_controlled_by = ENG }}
}}
}}
}}

jf_italy_keeps_tunis = {{
is_ai = no
{TUNIS} = {{ is_controlled_by = ITA }}
}}
''')


def ideas():
    text = HEAD + 'ideas = {\ncountry = {\n'
    for name, (tag, enemy, modifiers) in IDEAS.items():
        body = ''.join(f'{key} = {value}\n' for key, value in modifiers.items())
        text += (f'# {tag}\n{name} = {{\npicture = generic_morale_bonus\nallowed = {{ always = no }}\nremoval_cost = -1\n'
                 f'cancel = {{ NOT = {{ has_war_with = {enemy} }} }}\nmodifier = {{\n{body}}}\n}}\n')
    return indent(text + '}\n}\n')


def events():
    text = HEAD + 'add_namespace = jf_italy\n'
    for number, picture in PICTURES.items():
        text += (f'\nnews_event = {{\nid = jf_italy.{number}\ntitle = jf_italy.{number}.t\ndesc = jf_italy.{number}.d\npicture = GFX_news_event_{picture}\n'
                 f'major = yes\nis_triggered_only = yes\noption = {{ name = jf_italy.{number}.a }}\n}}\n')
    return indent(text)


def strategy(**fields):
    return 'ai_strategy = {\n' + ''.join(f'{key} = {value}\n' for key, value in fields.items()) + '}\n'


def ai():
    def block(name, who, enable, body, note):
        allowed = f'original_tag = {who[0]}' if len(who) == 1 else 'OR = { ' + ' '.join(f'original_tag = {tag}' for tag in who) + ' }'
        return f'\n# {note}\n{name} = {{\nallowed = {{ {allowed} }}\nenable = {{\n{enable}}}\nabort_when_not_enabled = yes\n{body}}}\n'
    war = 'has_war_with = {}\n'
    text = HEAD
    text += block('jf_italy_ENG_stays', ['ENG'], 'always = yes\n',
                  ''.join(strategy(type='invade', id=tag, value=-1) for tag in ('ITA', *AXIS)),
                  'The script lands the Allies, the AI opens no fronts of its own')
    text += block('jf_italy_ENG_attacks', ['ENG'], war.format('ITA'),
                  strategy(type='front_control', tag='ITA', ratio=.25, priority=100, ordertype='front', execution_type='balanced',
                           execute_order='yes', manual_attack='yes')
                  + strategy(type='front_unit_request', tag='ITA', value=200), 'The Allies push north')
    text += block('jf_italy_ITA_stays', ['ITA'], 'always = yes\n', strategy(type='invade', id='ENG', value=-1), 'No landings at Malta and Cyprus')
    text += block('jf_italy_ITA_tunisia', ['ITA'], war.format('ENG') + 'NOT = { has_global_flag = jf_italy_tunisia_over }\nNOT = { has_global_flag = jf_italy_husky }\n',
                  strategy(type='front_control', tag='ENG', ratio=.25, priority=100, ordertype='front', execution_type='balanced',
                           execute_order='yes', manual_attack='yes'), 'Counterattacks in Tunisia')
    text += block('jf_italy_ITA_home', ['ITA'], war.format('ENG') + 'has_global_flag = jf_italy_husky\n',
                  strategy(type='front_unit_request', tag='ENG', value=200) + strategy(type='front_unit_request', tag='SOV', value=-80)
                  # Outweighs jf_ITA_helps_GER of june_ai.py
                  + strategy(type='force_defend_ally_borders', id='GER', value=-200),
                  'The home army stays at home')
    text += block('jf_italy_ITA_alone', ['ITA'], 'date > 1942.1.1\n',
                  ''.join(strategy(type='diplo_action_desire', id=tag, target='call_allies', value=-1000) for tag in AXIS),
                  'Italy does not call the others from the Eastern Front')
    text += block('jf_italy_axis_east', AXIS, 'date > 1942.1.1\nITA = { has_war_with = ENG }\n',
                  strategy(type='diplo_action_acceptance', id='ITA', target='call_allies', value=-1000)
                  + strategy(type='diplo_action_desire', id='ITA', target='join_allies', value=-1000)
                  + strategy(type='dont_defend_ally_borders', id='ITA', value=100)
                  + strategy(type='front_unit_request', tag='ENG', value=-90)
                  + strategy(type='invade', id='ENG', value=-1), 'The army of the Axis stays in the east')
    return indent(text)


def on_actions():
    return indent(HEAD + 'on_actions = {\non_daily_ITA = {\neffect = {\njf_italy_daily = yes\n}\n}\n}\n')


def outputs():
    files = {
        'common/scripted_effects/jf_italy.txt': effects(),
        'common/scripted_triggers/jf_italy.txt': triggers(),
        'common/ideas/jf_italy.txt': ideas(),
        'common/ai_strategy/jf_italy.txt': ai(),
        'common/on_actions/jf_italy.txt': on_actions(),
        'events/jf_italy.txt': events(),
    }
    for language, lines in TEXT.items():
        files[f'localisation/{language}/jf_italy_l_{language}.yml'] = f'\ufeffl_{language}:\n' + ''.join(f' {key}: "{line}"\n' for key, line in lines.items())
    return files


def write(mod=MOD):
    for name, text in outputs().items():
        path = mod / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
    check(mod)


def check(mod=MOD):
    for name, text in outputs().items():
        assert (mod / name).read_text(encoding='utf-8') == text, f'{name}: run tools/june_italy.py'
        plain = re.sub(r'\\"', '', text)
        plain = re.sub(r'"[^"]*"|#.*', '', plain)
        assert plain.count('{') == plain.count('}'), name
    known = set((june_army.geo.ROOT / 'data/game/technology_ids.txt').read_text(encoding='utf-8').split())
    assert not set(' '.join((ALLIED_TECH, MODERN, PLAIN)).split()) - known
    keys = set(TEXT['russian'])
    assert keys == set(TEXT['english']) == {f'jf_italy.{n}.{part}' for n in PICTURES for part in 'tda'} | {i + s for i in IDEAS for s in ('', '_desc')}
    owner = {}
    for path in (mod / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        owner[int(re.search(r'\bid\s*=\s*(\d+)', body)[1])] = re.search(r'owner\s*=\s*(\w+)', body)[1]
    assert all(owner[state] == ('FRA' if state in (TUNIS, SOUSSE) else 'ITA') for *_, state in PLACES.values())
    ports = {(int(line.split(';')[0]), line.split(';')[1]) for line in (mod / 'map/buildings.txt').read_text(encoding='utf-8').splitlines()}
    beach = {wave: {spot(place)[0] for place in towns} for wave, towns in BEACHES.items()}
    for wave, towns in BEACHES.items():
        assert len(beach[wave]) == len(towns), wave
        for place, port in towns.items():
            province, state = spot(place)
            assert not port or any(kind == 'naval_base_spawn' and where == state for where, kind in ports), place
    crowd, total, names = Counter(), Counter(), Counter()
    for row in rows():
        units = row['units'].split('; ')
        province = spot(row['place'])[0]
        # The Allies start on the ground they take, Italy never does.
        assert (province in beach[row['wave']]) == (row['tag'] == 'ENG'), row
        assert row['template'] in TEMPLATES[row['tag']] and '"' not in row['units'], row
        crowd[row['wave'], province] += len(units)
        total[row['wave'], row['tag']] += len(units)
        names.update((row['tag'], name) for name in units)
    assert max(names.values()) == 1, [name for name, n in names.items() if n > 1]
    text = effects()
    called = set(re.findall(r'\b(jf_italy_\w+) = (?:yes|no)\b', text + triggers() + on_actions()))
    made = set(re.findall(r'^(jf_italy_\w+) = \{', text + '\n' + triggers(), re.M))
    assert called <= made, called - made
    print('OK: side front', dict(total), 'most units in a province:', max(crowd.values()))


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['write']):
        write()
    elif sys.argv[1:] == ['check']:
        check()
    else:
        raise SystemExit('usage: python tools/june_italy.py [write|check]')

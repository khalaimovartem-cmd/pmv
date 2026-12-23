"""Builds the scenario of the Western Front into november_dawn_west/.

The map, the state histories and the date defines belong to western_front.py and stay as they are.
Everything here is written into build/west_out first, then replaces the scenario files of the mod;
data/west/scenario_files.txt keeps their list. Run: python tools/west_build.py
"""
import collections
import datetime
import os
import re
import shutil
import textwrap

from PIL import Image, ImageDraw

import west_setup as west
from west_setup import CAPITALS, CENTRE, CITIES, MOD, OWNER, ROOT
import abilities
import advisors
import buildings
import generals
import off_map
import portraits
import tech
import unit_templates
import west_ai
import west_events
import west_oob
import west_bel
import west_eng
import west_fra
import west_ger
from front_events import block

OUT = ROOT + '/build/west_out'
MANIFEST = west.DATA + '/scenario_files.txt'
START = datetime.date(1914, 8, 1)
TREES = {m.T.tag: m.T for m in (west_fra, west_ger, west_eng, west_bel)}
ALSACE = [9, 10, *range(163, 183)]


def w(path, text, bom=False):
    path = f'{OUT}/{path}'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig' if bom else 'utf-8', newline='\n') as target:
        target.write(text.strip('\n') + '\n')


def loc(path, words):
    w(path, 'l_russian:\n' + ''.join(f' {key}: "{value}"\n' for key, value in words.items()), bom=True)


# ---------------------------------------------------------------- units
GUNS = {'Infanterie-Regiment'}  # as in tools/oob.py: a German line regiment has its own guns
west_oob.TEMPLATES['FRA']['US Infantry Regiment'] = (3, 0, ['artillery', 'engineer'])
west_oob.TEMPLATES['ENG']['Royal Naval Brigade'] = (3, 0, [])


def template(name, spec):
    infantry, cavalry, support = spec
    columns = [infantry] if infantry < 4 else [2, 2]
    cells = [('infantry', x, y) for x, n in enumerate(columns) for y in range(n)] + [('cavalry', 0, y) for y in range(cavalry)]
    if name in GUNS:
        cells.append(('artillery_brigade', 1, 0))
    regiments = ''.join(f'\t\t{unit} = {{ x = {x} y = {y} }}\n' for unit, x, y in cells)
    companies = ''.join(f'\t\t{unit} = {{ x = 0 y = {y} }}\n' for y, unit in enumerate(support))
    return (f'division_template = {{\n\tname = "{name}"\n\tregiments = {{\n{regiments}\t}}\n'
            + (f'\tsupport = {{\n{companies}\t}}\n' if companies else '') + '}\n')


def distance(a, b):
    return ((float(a['lon']) - float(b['lon'])) * .64) ** 2 + (float(a['lat']) - float(b['lat'])) ** 2


# Every town of the order of battle stands in the district of the nearest city of the same country.
PLACES = {p['place']: int(min((c for c in west.TOWNS if c['owner'] == p['owner']), key=lambda c: distance(p, c))['id'])
          for p in west_oob.table('nd_1914_places.csv')}
GARRISONS = {'Regiment de Forteresse', 'Regiment Territorial'}


def create(tag, name, division, xp, state, count=1):
    """Garrisons stand in the fortress itself, field troops anywhere in the district."""
    title = f'name = \\"{name}\\" ' if name else ''
    where = f' prioritize_location = {CENTRE[state]}' if division in GARRISONS else ''
    return (f'create_unit = {{ division = "{title}division_template = \\"{division}\\" start_experience_factor = {xp} '
            f'start_equipment_factor = 1" owner = {tag}{where} count = {count} }}\n')


def by_state(units):
    result = collections.OrderedDict()
    for unit in units:
        result.setdefault(unit[1], []).append(unit)
    return result


def standing(units):
    text = ''
    for state, group in by_state(units).items():
        text += f'{state} = {{\n' + ''.join(create(tag, name, division, xp, state, *rest) for tag, _, name, division, xp, *rest in group) + '}\n'
    return text


def arriving(units):
    """A district that is lost, or an ally that is not at war yet, sends the troops to the capital."""
    text = ''
    for state, group in by_state(units).items():
        tag = group[0][0]
        friendly = f'CONTROLLER = {{ OR = {{ tag = {tag} is_in_faction_with = {tag} }} }}'
        body = ''.join(create(tag, name, division, xp, state, *rest) for tag, _, name, division, xp, *rest in group)
        text += (f'if = {{\nlimit = {{ {state} = {{ {friendly} }} }}\n{state} = {{\n{body}}}\n}}\n'
                 f'else = {{\n{tag} = {{ capital_scope = {{\n{body}}} }}\n}}\n')
    return text


def rows(table):
    return [(u['tag'], PLACES[u['place']], u['unit'], u['template'], float(u['start_experience'])) for u in table]


listed = west_oob.units()
FIRST = str(west_oob.START)
at_start = rows(u for u in listed if u['arrival'] == FIRST)
waves = collections.OrderedDict()  # (country, date) -> units
for unit in sorted((u for u in listed if u['arrival'] != FIRST), key=lambda u: (u['tag'], u['arrival'])):
    waves.setdefault((unit['tag'], datetime.date.fromisoformat(unit['arrival'])), []).append(unit)
waves = collections.OrderedDict((key, rows(group)) for key, group in waves.items())
america = collections.OrderedDict()  # days after the declaration of war -> units, they serve with the French army
for row in west_oob.table('nd_1915_arrivals.csv'):
    usa = row['tag'] == 'USA'
    key, target = (int(row['arrival']), america) if usa else (('ENG', datetime.date.fromisoformat(row['arrival'])), waves)
    target.setdefault(key, []).extend(('FRA' if usa else row['tag'], CITIES[row['city']], name, row['template'], float(row['start_experience']))
                                      for name in row['units'].split('; '))
FROM_THE_EAST = [('GER', CITIES[city], '', kind, .3, 9) for city in ('Кёльн', 'Ахен', 'Трир', 'Саарбрюккен', 'Мангейм')
                 for kind in ('Infanterie-Regiment', 'Reserve-Regiment')]
NAVAL = [('ENG', CITIES['Антверпен'], name, 'Royal Naval Brigade', .1) for name in ('1st Royal Naval Brigade', '2nd Royal Naval Brigade', 'Royal Marine Brigade')]

# Windows about the reinforcements. Dates that are not here arrive without a message.
WAVES = {
    ('ENG', '1914-08-17'): ('british_train', 'Экспедиционные силы высаживаются', 'Четыре пехотные дивизии и кавалерия выгрузились в Гавре, Руане и Булони, и об этом не узнал ни один германский шпион. '
                            'У каждого солдата в книжке письмо Китченера: будьте вежливы, храбры и избегайте вина и женщин.'),
    ('ENG', '1914-10-20'): ('ypres_gun', 'Индийский корпус', 'Сикхи, гуркхи и гархвальцы идут в окопы под Бетюном в хлопковых мундирах. Старая армия уже почти кончилась, без них дыру закрыть нечем.'),
    ('ENG', '1915-02-20'): ('british_train', 'Канадцы и территориалы', 'Первая канадская дивизия высадилась в Сен-Назере с винтовками Росса, которые заедают от грязи. Вместе с ней приходят первые территориальные дивизии.'),
    ('ENG', '1915-06-10'): ('london_crowd', 'Первые сто тысяч', 'Люди, которые записались в августе у плаката с пальцем Китченера, наконец увидят фронт. Девять месяцев они учились с палками вместо винтовок.'),
    ('ENG', '1915-08-01'): ('london_crowd', 'Новые армии Китченера', 'Шесть дивизий добровольцев за месяц. Батальоны носят имена городов, газет и футбольных клубов.'),
    ('ENG', '1915-09-20'): ('british_train', 'Дивизии для Лооса', 'Третья сотня тысяч выгружается за неделю до большого наступления. Две дивизии пойдут в бой прямо с марша.'),
    ('ENG', '1916-01-15'): ('british_train', 'Приятели с Севера', 'Ольстер, Манчестер, Кардифф, Ньюкасл. Девять дивизий переправились через канал за зиму. Вся британская армия стоит теперь от Ипра до Соммы.'),
    ('ENG', '1916-04-10'): ('british_train', 'Анзаки во Франции', 'Ветераны Галлиполи сходят на берег в Марселе. Их просят отдавать честь офицерам, они обещают подумать.'),
    ('ENG', '1916-06-10'): ('british_train', 'Последние перед Соммой', 'Ещё семь дивизий встают во вторую линию. На станциях складывают снаряды выше крыш.'),
    ('ENG', '1916-10-15'): ('british_train', 'Канадский корпус в полном составе', 'Четвёртая канадская и третья австралийская дивизии прибыли на фронт. Канадцы просят дать им один хребет на всех. Он называется Вими.'),
    ('ENG', '1917-02-10'): ('british_train', 'Территориалы второй очереди', 'Пять дивизий, которые два года охраняли восточное побережье от высадки, которой не было. Больше в Англии обученных дивизий нет.'),
    ('GER', '1914-08-18'): ('german_dugout', 'Эрзац и ландвер', 'Мужчины с бородами и старыми винтовками выходят на станциях за линией фронта. Им обещали охрану мостов, получат они первую линию.'),
    ('GER', '1914-10-14'): ('ostend', 'Дети идут во Фландрию', 'Четыре резервных корпуса сформированы из добровольцев за шесть недель. Три четверти солдат никогда раньше не служили. Их везут к Ипру.'),
    ('FRA', '1914-08-16'): ('furnes', 'Африканские дивизии', 'Зуавы, стрелки и спаги проехали от Марселя до Мааса за три дня. На каждой станции их засыпали цветами и хлебом.'),
    ('FRA', '1914-08-20'): ('gare_de_lest', 'Альпы больше не нужно охранять', 'Италия объявила нейтралитет. Дивизии с юго-восточной границы едут к Маасу и в Лотарингию.'),
}
AMERICA = {
    200: ('Лафайет, мы здесь', 'Первая американская дивизия прошла по Парижу. Ноги идут не в такт, каски английские, пушки французские, и всё равно плачет половина города.'),
    300: ('Радуга и морская пехота', 'Вторая, Двадцать шестая и Сорок вторая дивизии уходят на тихие участки учиться. Каждая вдвое больше европейской.'),
    400: ('Десять тысяч человек в день', 'Транспорты приходят без перерыва. Инструкторы твердят про окопы, американцы твердят про открытое поле.'),
    460: ('Американские корпуса', 'Першинг спорит с Фошем о том, чьи это солдаты. Пока они спорят, прибыли ещё семь дивизий.'),
    510: ('Первая армия США', 'Першинг получил свою армию и свой участок. Первая цель выбрана четыре года назад противником: Сен-Миель.'),
}


# ---------------------------------------------------------------- opening of the war
def option(key, ai, effect, trigger=''):
    trigger = f'trigger = {{ {trigger} }}\n' if trigger else ''
    return f'option = {{\nname = {key}\n{trigger}ai_chance = {{ {ai if isinstance(ai, str) else f"base = {ai}"} }}\n{effect}\n}}\n'


def window(n, picture, options, trigger=''):
    trigger = f'trigger = {{\n{trigger}\n}}\n' if trigger else ''
    return (f'\ncountry_event = {{\nid = nd_1914.{n}\ntitle = nd_1914.{n}.t\ndesc = nd_1914.{n}.d\npicture = GFX_nd_report_{picture}\nis_triggered_only = yes\n'
            f'{trigger}' + ''.join(options) + '}\n')


def hidden(n, effect):
    return f'\ncountry_event = {{\nid = nd_1914.{n}\nhidden = yes\nis_triggered_only = yes\nimmediate = {{\n{effect}\n}}\n}}\n'


HISTORY = lambda usual: f'base = {usual} modifier = {{ factor = 100 is_historical_focus_on = yes }}'
NEVER = lambda usual: f'base = {usual} modifier = {{ factor = 0 is_historical_focus_on = yes }}'


def declare(tag, target):
    return f'if = {{\nlimit = {{ country_exists = {target} NOT = {{ has_war_with = {target} }} }}\ndeclare_war_on = {{ target = {target} type = annex_everything }}\n' + log(f'{tag} declares war on {target}') + '}\n'


def join(tag, leader='FRA'):
    return f'if = {{\nlimit = {{ {tag} = {{ is_in_faction = no }} {leader} = {{ is_faction_leader = yes }} }}\n{leader} = {{ add_to_faction = {tag} }}\n}}\n'


WORDS = {
    1: ('Конверт графа Шлифена', 'Главный удар в обход французских крепостей возможен только через Люксембург и Бельгию. Договор 1839 года, по которому Пруссия поручилась за бельгийский нейтралитет, '
        'лежит в том же сейфе. Кайзер спросил, нельзя ли повернуть армии на восток. Мольтке ответил, что миллион человек нельзя повернуть по первому слову.'),
    2: ('Ультиматум', 'Германский посланник вручил ноту в семь вечера и ждёт ответа двенадцать часов. Берлин просит пропустить армию к французской границе, обещает заплатить за всё, что она сломает, '
        'и предупреждает, что иначе решит оружие. Король собирает совет в девять.'),
    3: ('Десять километров', 'Вивиани хочет, чтобы весь мир видел, кто начал. Войскам предложено отойти от границы на десять километров. Жоффр говорит, что за каждый день такой осторожности придётся платить землёй.'),
    5: ('Клочок бумаги', 'Германские уланы перешли бельгийскую границу. Грей держит в руке договор 1839 года. Срок британского ультиматума истекает в одиннадцать вечера по Лондону, в полночь по Берлину.'),
    6: ('Кабинет без повода', 'Германия воюет с Францией, но Бельгию не тронула. Половина кабинета готова уйти в отставку, если начнётся война, другая половина, если не начнётся. Флот уже вывел корабли в море.'),
    7: ('Два корпуса на Восток', 'Из Восточной Пруссии приходят отчаянные телеграммы. Мольтке считает, что на западе всё уже решено, и предлагает снять с правого крыла два корпуса. Полковник Таппен говорит, что они понадобятся на Марне.'),
    8: ('Договор исполнен', 'Бельгийское правительство пропустило германскую армию. Газеты в Париже и Лондоне не находят слов, а в Брюсселе на улицы вышли обе половины страны.'),
}
ANSWERS = {
    '1.a': 'Идти через Бельгию', '1.b': 'Остаться на Рейне и ждать французов', '2.a': 'Бельгия не дорога, а страна', '2.b': 'Пропустить армию',
    '3.a': 'Отвести войска', '3.b': 'Стоять на самой границе', '5.a': 'Объявить войну Германии', '5.b': 'Остаться в стороне', '6.a': 'Бросить слово чести на весы',
    '6.b': 'Сохранить нейтралитет', '7.a': 'Отправить корпуса', '7.b': 'Правое крыло должно быть сильным', '8.a': 'Этого нам не простят', 'wave': 'На позиции',
}


def opening():
    text = '# Written by tools/west_build.py. Dates are set in nd_1914_schedule.\nadd_namespace = nd_1914\n'
    text += window(1, 'berlin_bank', [
        option('nd_1914.1.a', HISTORY(90), 'set_country_flag = nd_west_schlieffen\n' + declare('GER', 'LUX')
               + 'BEL = { country_event = { id = nd_1914.2 hours = 8 } }'),
        option('nd_1914.1.b', NEVER(10), 'set_country_flag = nd_west_rhine\nadd_stability = 0.05\nadd_war_support = -0.05\nENG = { country_event = { id = nd_1914.6 days = 30 } }')])
    text += window(2, 'liege_road', [
        option('nd_1914.2.a', HISTORY(97), 'add_war_support = 0.10\nGER = { country_event = { id = nd_1914.4 days = 1 } }'),
        option('nd_1914.2.b', NEVER(3), 'add_stability = -0.20\nadd_war_support = -0.20\nset_country_flag = nd_west_let_them_pass\n'
               'give_military_access = GER\nENG = { country_event = { id = nd_1914.6 days = 7 } }\nFRA = { country_event = { id = nd_1914.8 days = 1 } }')])
    text += window(3, 'gare_de_lest', [
        option('nd_1914.3.a', HISTORY(80), 'add_war_support = 0.05\nadd_political_power = 25'),
        option('nd_1914.3.b', 20, 'army_experience = 10\nadd_stability = -0.02')])
    text += hidden(4, declare('GER', 'BEL') + join('BEL') + 'ENG = { country_event = { id = nd_1914.5 hours = 12 } }')
    text += window(5, 'london_crowd', [
        option('nd_1914.5.a', HISTORY(95), 'nd_west_britain_enters = yes'),
        option('nd_1914.5.b', NEVER(5), 'add_stability = 0.05\nadd_war_support = -0.15\ncountry_event = { id = nd_1914.6 days = 60 }')], 'has_war = no')
    text += window(6, 'london_crowd', [
        option('nd_1914.6.a', 50, 'nd_west_britain_enters = yes\nadd_stability = -0.05'),
        option('nd_1914.6.b', 50, 'add_stability = 0.05')], 'has_war = no')
    text += window(7, 'kaiser_front', [
        option('nd_1914.7.a', HISTORY(70), 'add_manpower = -45000\nadd_equipment_to_stockpile = { type = infantry_equipment_0 amount = -2500 producer = GER }\nadd_stability = 0.03\nadd_war_support = 0.03'),
        option('nd_1914.7.b', 30, 'add_stability = -0.04\nadd_timed_idea = { idea = ND_WEST_right_wing days = 45 }')], 'has_war_with = FRA')
    text += window(8, 'french_march', [option('nd_1914.8.a', 1, 'add_war_support = 0.05')])
    # A small country without allies would end in a peace conference of its own in the first week.
    text += hidden(9, declare('GER', 'FRA') + 'if = {\nlimit = { LUX = { has_war_with = GER is_in_faction = no } FRA = { is_faction_leader = yes } }\nFRA = { add_to_faction = LUX }\n}\n')
    for i, (tag, when) in enumerate(waves):
        shown = WAVES.get((tag, str(when)))
        effect = f'nd_west_wave_{i + 1} = yes'
        text += (window(30 + i, shown[0], [option('nd_1914.wave', 1, '')]).replace('is_triggered_only = yes\n', f'is_triggered_only = yes\nimmediate = {{ hidden_effect = {{ {effect} }} }}\n')
                 if shown else hidden(30 + i, effect))
        if shown:
            WORDS[30 + i] = shown[1:]
    for i, days in enumerate(america):
        text += window(80 + i, 'french_march', [option('nd_1914.wave', 1, '')]).replace(
            'is_triggered_only = yes\n', f'is_triggered_only = yes\nimmediate = {{ hidden_effect = {{ nd_west_america_{i + 1} = yes }} }}\n')
        WORDS[80 + i] = AMERICA[days]
    assert not set(WAVES) - {(tag, str(when)) for tag, when in waves} and len(waves) < 50
    return block(text)


def log(text):
    """A line in game.log: after a freeze it shows the last finished step."""
    return f'log = "ND West: {text}"\n'


def effects():
    days = lambda when: (when - START).days
    t = '# Written by tools/west_build.py\nnd_setup_1914 = {\nif = {\nlimit = { NOT = { has_global_flag = nd_scenario_1914 } }\nset_global_flag = nd_scenario_1914\n' + log('start')
    for tag in CAPITALS:
        t += f'{tag} = {{ load_focus_tree = {"nd_" + tag.lower() + "_focus_tree" if tag in TREES else "generic_focus"} }}\n'
    t += log('focus trees')
    t += ''.join(f'{tag} = {{ nd_{tag.lower()}_setup = yes }}\n' + log(f'{tag} setup') for tag in TREES)
    t += ''.join(f'{state} = {{ add_claim_by = FRA }}\n' for state in ALSACE)
    t += ('FRA = { create_faction_from_template = faction_template_nd_entente }\nGER = { create_faction_from_template = faction_template_nd_central_powers }\n'
          + log('factions') + ''.join(f'{step} = yes\n' + log(step) for step in ('nd_1914_units', 'nd_west_mines', 'nd_1914_aviation', 'nd_off_map_setup', 'nd_1914_schedule'))
          + log('ready') + '}\n}\n')
    t += '\n# Fixed days of August 1914 and the dated reinforcements. Scope: any.\nnd_1914_schedule = {\n'
    t += ('GER = { country_event = { id = nd_1914.1 hours = 12 } country_event = { id = nd_1914.9 days = 2 } country_event = { id = nd_1914.7 days = 25 } }\n'
          'FRA = { country_event = { id = nd_1914.3 hours = 6 } }\n')
    for i, (tag, when) in enumerate(waves):
        t += f'{tag} = {{ country_event = {{ id = nd_1914.{30 + i} days = {days(when)} }} }} # {when}\n'
    t += '}\n\nnd_west_britain_enters = {\nENG = {\n' + join('ENG') + declare('ENG', 'GER') + '}\n}\n'
    t += '\n# Called by the German event nd_ger.8.\nnd_west_america_enters = {\n'
    t += ''.join(f'FRA = {{ country_event = {{ id = nd_1914.{80 + i} days = {n} }} }}\n' for i, n in enumerate(america)) + '}\n'
    # ---- the ways out of the war
    back = ''.join(f'if = {{ limit = {{ {s} = {{ is_owned_by = GER }} }} FRA = {{ transfer_state = {s} }} }}\n' for s in ALSACE)
    allies = ('FRA', 'ENG', 'BEL')
    leave = lambda tag: f'if = {{\nlimit = {{ is_faction_leader = yes ENG = {{ is_in_faction_with = {tag} }} }}\nENG = {{ set_faction_leader = yes }}\n}}\n' if tag == 'FRA' else ''
    t += ('\n# Scope: GER. The front of November 1918, Alsace and Lorraine go back to France.\nnd_west_armistice = {\nset_global_flag = nd_west_armistice\n'
          + ''.join(f'if = {{ limit = {{ has_war_with = {x} }} white_peace = {x} }}\n' for x in (*allies, 'HOL', 'LUX'))
          + f'if = {{\nlimit = {{ country_exists = FRA }}\n{back}}}\n}}\n')
    t += ('\n# Scope: FRA. A separate peace on the old border, without claims.\nnd_west_france_peace = {\nset_country_flag = nd_fra_armistice\n'
          'if = { limit = { has_war_with = GER } white_peace = GER }\n' + leave('FRA') + 'if = { limit = { is_in_faction = yes } leave_faction = yes }\nadd_stability = 0.05\nadd_war_support = -0.20\n}\n')
    t += ('\n# Scope: ENG.\nnd_west_britain_peace = {\nset_country_flag = nd_eng_peace\nif = { limit = { has_war_with = GER } white_peace = GER }\n'
          'if = { limit = { is_in_faction = yes is_faction_leader = no } leave_faction = yes }\nadd_war_support = -0.20\n}\n')
    t += '\n# Coal and iron ore. Whoever holds the district digs.\nnd_west_mines = {\n' + ''.join(
        f'{OWNER[CITIES[city]]} = {{ add_resource = {{ type = {kind} amount = {amount} state = {CITIES[city]} }} }} # {city}\n'
        for city, mines in west.MINES.items() for kind, amount in mines.items()) + '}\n'
    # ---- airfields, as in tech.aviation
    t += '\n# Airfields and the first aeroplanes\nnd_1914_aviation = {\n'
    fields = {'FRA': ('Туль', 'Реймс', 'Амьен'), 'GER': ('Мец', 'Трир', 'Ахен'), 'ENG': ('Дувр', 'Кройдон'), 'BEL': ('Антверпен',), 'HOL': (), 'SWI': ()}
    for tag, towns in fields.items():
        t += ''.join(f'{s} = {{ add_building_construction = {{ type = air_base level = 2 instant_build = yes }} }}\n' for s in (CAPITALS[tag], *map(CITIES.get, towns)))
    for tag, amount in {'FRA': 140, 'GER': 180, 'ENG': 60, 'BEL': 16}.items():
        t += f'{tag} = {{ add_equipment_to_stockpile = {{ type = nd_recon_plane_1914_equipment amount = {amount} producer = {tag} }} }}\n'
    return block(t + '}\n')


def unit_effects():
    t = '# One infantry regiment or brigade = one unit in the game. Written by tools/west_build.py from data/west/nd_1914_oob_divisions.csv\nnd_1914_units = {\n'
    t += standing(at_start) + '}\n'
    for i, ((tag, when), group) in enumerate(waves.items()):
        t += f'\n# {tag}, {when}\nnd_west_wave_{i + 1} = {{\n{arriving(group)}{log(f"{tag} reinforcements of {when}")}}}\n'
    for i, (days, group) in enumerate(america.items()):
        t += f'\n# American divisions, {days} days after the declaration of war\nnd_west_america_{i + 1} = {{\n{arriving(group)}}}\n'
    t += f'\nnd_west_from_the_east = {{\n{arriving(FROM_THE_EAST)}}}\n'
    # Antwerp or, when it is lost, Dunkirk
    group = lambda s: ''.join(create(*u[:1], *u[2:4], u[4], s) for u in NAVAL)
    a, d = CITIES['Антверпен'], CITIES['Дюнкерк']
    t += (f'\nnd_west_naval_division = {{\nif = {{\nlimit = {{ {a} = {{ is_controlled_by = BEL }} }}\n{a} = {{\n{group(a)}}}\n}}\nelse_if = {{\nlimit = {{ {d} = {{ is_controlled_by = FRA }} }}\n'
          f'{d} = {{\n{group(d)}}}\n}}\nelse = {{\nENG = {{ capital_scope = {{\n{group(CAPITALS["ENG"])}}} }}\n}}\n}}\n')
    return block(t)


# ---------------------------------------------------------------- countries
COUNTRY = {  # file, slots, stability, war support, party, popularity (d, f, c, n), laws, rifles, guns, last election, factories on rifles and guns
    'FRA': (4, .6, .75, 'democratic', (62, 3, 5, 30), 'extensive_conscription war_economy', 25000, 1200, '1914.5.10', (12, 9)),
    'GER': (4, .8, .85, 'neutrality', (30, 0, 12, 58), 'extensive_conscription war_economy', 30000, 1500, '1912.1.12', (17, 13)),
    'ENG': (4, .7, .55, 'democratic', (88, 0, 2, 10), 'volunteer_only partial_economic_mobilisation', 12000, 500, '1910.12.19', (12, 9)),
    'BEL': (3, .7, .7, 'democratic', (80, 0, 5, 15), 'limited_conscription partial_economic_mobilisation', 6000, 150, '1914.5.24', (3, 1)),
    'HOL': (3, .8, .3, 'democratic', (80, 0, 5, 15), 'limited_conscription civilian_economy', 5000, 120, '1913.6.25', (2, 1)),
    'SWI': (3, .85, .3, 'democratic', (85, 0, 5, 10), 'limited_conscription civilian_economy', 5000, 120, '1911.10.29', (2, 1)),
    'LUX': (2, .7, .2, 'neutrality', (45, 0, 5, 50), 'volunteer_only civilian_economy', 300, 0, '1914.6.9', (1, 0)),
}
LEADERS = {'FRA': ('ND_poincare', 'conservatism'), 'GER': ('ND_wilhelm_ii', 'despotism'), 'ENG': ('ND_george_v', 'liberalism'), 'BEL': ('ND_albert_i', 'conservatism'),
           'HOL': ('ND_wilhelmina', 'liberalism'), 'SWI': ('ND_hoffmann_arthur', 'liberalism'), 'LUX': ('ND_marie_adelaide', 'despotism')}
JOIN_LATER = {'FRA': 'ND_clemenceau', 'ENG': 'ND_lloyd_george', 'GER': 'ND_ebert'}
NAMES = {
    'FRA': ('Французская республика', 'Франция', 'Французский'), 'GER': ('Германская империя', 'Германская империя', 'Германский'),
    'ENG': ('Британская империя', 'Великобритания', 'Британский'), 'BEL': ('Королевство Бельгия', 'Бельгия', 'Бельгийский'),
    'HOL': ('Королевство Нидерландов', 'Нидерланды', 'Нидерландский'), 'SWI': ('Швейцарская Конфедерация', 'Швейцария', 'Швейцарский'),
    'LUX': ('Великое герцогство Люксембург', 'Люксембург', 'Люксембургский'),
}


def countries():
    characters = '# Leaders and generals of August 1914, from data/west/nd_1914_generals.csv\ncharacters = {\n'
    for person in generals.PEOPLE:
        key = person['key']
        characters += f'\t{key} = {{\n\t\tname = {key}\n\t\tportraits = {{\n'
        if person['role'] == 'lead':
            leader, ideology = LEADERS[person['tag']]
            assert leader == key
            characters += ('\t\t\t' + generals.civilian_portrait(key) + f'\t\t}}\n\t\tcountry_leader = {{\n\t\t\tideology = {ideology}\n\t\t\ttraits = {{ }}\n'
                           '\t\t\texpire = "1965.1.1.1"\n\t\t\tid = -1\n\t\t}\n')
        else:
            characters += '\t\t\t' + generals.army_portrait(key) + '\t\t}\n' + textwrap.indent(generals.military_role(person), '\t\t')
        characters += '\t}\n'
    w('common/characters/nd_1914_characters.txt', characters + '}\n')
    for tag, (slots, stability, support, party, (d, f, c, n), laws, rifles, guns, election, (rifle_works, gun_works)) in COUNTRY.items():
        assert d + f + c + n == 100
        recruits = generals.recruits(tag) + advisors.recruits(tag)
        if tag in JOIN_LATER:
            recruits += f'recruit_character = {JOIN_LATER[tag]}\npromote_character = {LEADERS[tag][0]}\n'
        w(f'history/countries/{tag} - West.txt', f'''
# Written by tools/west_build.py
capital = {CAPITALS[tag]}
oob = "ND_{tag}_1914"

set_research_slots = {slots}
set_stability = {stability}
set_war_support = {support}

{tech.start(tag)}
add_ideas = {{ {laws} }}

add_equipment_to_stockpile = {{ type = infantry_equipment_0 amount = {rifles} producer = {tag} }}
''' + (f'add_equipment_to_stockpile = {{ type = artillery_equipment_1 amount = {guns} producer = {tag} }}\n' if guns else '')
          + ('set_convoys = 200\n' if tag == 'ENG' else 'set_convoys = 60\n' if tag == 'FRA' else '')
          + buildings.trains(tag) + recruits + f'''
set_popularities = {{
	democratic = {d}
	fascism = {f}
	communism = {c}
	neutrality = {n}
}}
set_politics = {{
	ruling_party = {party}
	last_election = "{election}"
	election_frequency = 48
	elections_allowed = no
}}

set_cosmetic_tag = ND_{tag}_1914
''')
        production = ''.join(f'\tadd_equipment_production = {{\n\t\tequipment = {{ type = {kind} creator = "{tag}" }}\n\t\trequested_factories = {works}\n'
                             '\t\tprogress = 0.1\n\t\tefficiency = 50\n\t}\n' for kind, works in (('infantry_equipment_0', rifle_works), ('artillery_equipment_1', gun_works)) if works)
        kinds = west_oob.TEMPLATES.get(tag) or {'Freiwillegen-Kompanie': (1, 0, [])}
        w(f'history/units/ND_{tag}_1914.txt', '# Templates and production. Regiments are placed in common/scripted_effects/nd_1914_units.txt\n\n'
          + '\n'.join(template(name, spec) for name, spec in kinds.items()) + '\nunits = {\n}\n\ninstant_effect = {\n' + production + '}\n')


def flags():
    size = (656, 416)

    def bands(colours, vertical=False):
        image = Image.new('RGBA', size)
        draw, n = ImageDraw.Draw(image), len(colours)
        for i, colour in enumerate(colours):
            draw.rectangle((size[0] * i // n, 0, size[0] * (i + 1) // n, size[1]) if vertical else (0, size[1] * i // n, size[0], size[1] * (i + 1) // n), fill=colour)
        return image

    def jack():
        big = Image.new('RGBA', (1312, 656), '#012169')
        draw = ImageDraw.Draw(big)
        W, H = big.size
        for a, b in (((0, 0), (W, H)), ((0, H), (W, 0))):
            draw.line((*a, *b), fill='white', width=132)
        for x1, y1, x2, y2, dx, dy in ((0, 0, W / 2, H / 2, 0, 22), (W, H, W / 2, H / 2, 0, -22), (0, H, W / 2, H / 2, 0, -22), (W, 0, W / 2, H / 2, 0, 22)):
            draw.line((x1 + dx, y1 + dy, x2 + dx, y2 + dy), fill='#C8102E', width=44)
        draw.rectangle((0, H / 2 - 109, W, H / 2 + 109), fill='white')
        draw.rectangle((W / 2 - 109, 0, W / 2 + 109, H), fill='white')
        draw.rectangle((0, H / 2 - 65, W, H / 2 + 65), fill='#C8102E')
        draw.rectangle((W / 2 - 65, 0, W / 2 + 65, H), fill='#C8102E')
        return big

    swiss = bands(['#DA291C'])
    draw, (cx, cy), u = ImageDraw.Draw(swiss), (328, 208), 42
    draw.rectangle((cx - u, cy - 3.2 * u, cx + u, cy + 3.2 * u), fill='white')
    draw.rectangle((cx - 3.2 * u, cy - u, cx + 3.2 * u, cy + u), fill='white')
    pictures = {'FRA': bands(['#1F2F6B', '#ffffff', '#CE1126'], True), 'GER': bands(['#000000', '#ffffff', '#dd0000']), 'ENG': jack(),
                'BEL': bands(['#000000', '#FDDA24', '#EF3340'], True), 'HOL': bands(['#AE1C28', '#ffffff', '#21468B']), 'SWI': swiss,
                'LUX': bands(['#ED2939', '#ffffff', '#00A1DE'])}
    named = [(image, [f'ND_{tag}_1914', f'{tag}_neutrality', f'{tag}_democratic']) for tag, image in pictures.items()]
    named += [(bands(colours), [name]) for tree in TREES.values() for name, colours in tree.flags.items()]
    for image, names in named:
        for folder, shape in (('', (82, 52)), ('medium/', (41, 26)), ('small/', (10, 7))):
            small = image.resize(shape, Image.LANCZOS).convert('RGBA')
            for name in names:
                path = f'{OUT}/gfx/flags/{folder}{name}.tga'
                os.makedirs(os.path.dirname(path), exist_ok=True)
                small.save(path)


def dds(image, path):
    os.makedirs(os.path.dirname(f'{OUT}/{path}'), exist_ok=True)
    image.convert('RGBA').save(f'{OUT}/{path}')


def shared_files():
    """What build.py of the Eastern Front writes in place: factions, faces of people without a photograph, scale."""
    colours = {'entente': '60 100 190', 'central_powers': '110 110 110'}
    w('common/factions/templates/nd_faction_templates.txt', ''.join(f'''faction_template_nd_{key} = {{
	name = ND_FACTION_{key.upper()}
	icon = GFX_faction_logo_nd_{key}
	color = {{ {colour} }}
	manifest = nd_manifest_{key}
	goals = {{
	}}
	default_rules = {{
		call_to_war_rule_independent_only
		joining_rule_non_communist
		faction_peace_rule_conquest_focus
		change_leader_rule_manpower
	}}
}}

''' for key, colour in colours.items()))
    w('common/factions/goals/nd_faction_manifests.txt', ''.join(f'''nd_manifest_{key} = {{
	name = ND_MANIFEST_{key.upper()}
	description = ND_MANIFEST_{key.upper()}_DESC
	is_manifest = yes
	ratio_progress = {{
		total_amount = 10
		completed_amount = 5
	}}
}}

''' for key in colours))
    w('common/defines/nd_army_scale.lua', '''
-- November Dawn: one unit = one infantry regiment or brigade. The same numbers as on the Eastern Front.
NDefines.NMilitary.CORPS_COMMANDER_DIVISIONS_CAP = 36
NDefines.NMilitary.FIELD_MARSHAL_DIVISIONS_CAP = 36
NDefines.NMilitary.COMBAT_STACKING_START = 24
NDefines.NMilitary.COMBAT_STACKING_EXTRA = 12
''')
    face = Image.new('RGBA', (624, 840), '#4b4a45')
    draw = ImageDraw.Draw(face)
    draw.ellipse((202, 190, 422, 470), fill='#8d897d')
    draw.pieslice((82, 500, 542, 1180), 180, 360, fill='#8d897d')
    dds(face.resize((156, 210), Image.LANCZOS), 'gfx/leaders/ND/nd_placeholder.dds')
    dds(face.crop((62, 120, 562, 790)).resize((38, 51), Image.LANCZOS), 'gfx/leaders/ND/nd_placeholder_small.dds')
    for key, colour in (('entente', '#3c64be'), ('central_powers', '#6e6e6e')):
        logo = Image.new('RGBA', (400, 400), (0, 0, 0, 0))
        ImageDraw.Draw(logo).ellipse((20, 20, 380, 380), fill=colour, outline='#d8c27a', width=24)
        dds(logo.resize((100, 100), Image.LANCZOS), f'gfx/interface/faction_logos/nd_{key}.dds')
    everyone, folder = dict(portraits.SOURCES), portraits.FOLDER
    for source, keys in ((west.DATA + '/portraits', west.WESTERN), (west.EASTERN['folder'], everyone.keys() - west.WESTERN.keys())):
        portraits.FOLDER, portraits.SOURCES = source, {key: everyone[key] for key in sorted(keys)}
        portraits.write(OUT)
    portraits.FOLDER, portraits.SOURCES = folder, everyone
    sprites = [('GFX_nd_portrait_placeholder', 'gfx/leaders/ND/nd_placeholder.dds'), ('GFX_nd_portrait_placeholder_small', 'gfx/leaders/ND/nd_placeholder_small.dds'),
               ('GFX_faction_logo_nd_entente', 'gfx/interface/faction_logos/nd_entente.dds'),
               ('GFX_faction_logo_nd_central_powers', 'gfx/interface/faction_logos/nd_central_powers.dds'), *portraits.sprites()]
    w('interface/nd_sprites.gfx', 'spriteTypes = {\n' + ''.join(f'\tspriteType = {{\n\t\tname = "{n}"\n\t\ttexturefile = "{p}"\n\t}}\n' for n, p in sprites) + '}\n')
    w('common/ideas/nd_west_ideas.txt', '''ideas = {
	country = {
		ND_WEST_right_wing = {
			picture = generic_morale_bonus
			allowed = { always = no }
			allowed_civil_war = { always = yes }
			removal_cost = -1
			modifier = {
				army_attack_factor = 0.05
				army_speed_factor = 0.05
			}
		}
	}
}
''')


def texts():
    words = {'ND_FACTION_ENTENTE': 'Антанта', 'ND_FACTION_CENTRAL_POWERS': 'Центральные державы', 'ND_MANIFEST_ENTENTE': 'Освободить Бельгию и север Франции',
             'ND_MANIFEST_ENTENTE_DESC': 'Союзники сражаются до общей победы и не заключают сепаратного мира.', 'ND_MANIFEST_CENTRAL_POWERS': 'Победить на Западе',
             'ND_MANIFEST_CENTRAL_POWERS_DESC': 'Разбить Францию раньше, чем Россия и Британия соберут все силы.',
             'ND_WEST_right_wing': 'Сильное правое крыло', 'ND_WEST_right_wing_desc': 'Два корпуса остались там, где решается кампания.'}
    for n, (title, text) in WORDS.items():
        words[f'nd_1914.{n}.t'], words[f'nd_1914.{n}.d'] = title, text
    words |= {f'nd_1914.{key}': text for key, text in ANSWERS.items()}
    words |= {person['key']: person['name'] for person in generals.PEOPLE}
    for tag, (name, short, adjective) in NAMES.items():
        words |= {f'ND_{tag}_1914': name, f'ND_{tag}_1914_DEF': short, f'ND_{tag}_1914_ADJ': adjective}
    loc('localisation/russian/nd_1914_l_russian.yml', words)


def on_startup():
    w('common/on_actions/nd_on_actions.txt', '''
on_actions = {
	on_startup = {
		effect = {
			SWI = { nd_setup_1914 = yes }
		}
	}
}
''')


def trees():
    shutil.rmtree(west.TREES, ignore_errors=True)
    for tree in TREES.values():
        tree.write()
    monthly = '\n'.join(f'on_monthly_{t.tag} = {{\neffect = {{\nif = {{\nlimit = {{ has_global_flag = nd_scenario_1914 }}\n{t.low}_monthly = yes\n}}\n}}\n}}' for t in TREES.values())
    front = '\n'.join(f'if = {{\nlimit = {{\nhas_global_flag = nd_scenario_1914\nOR = {{\ntag = {t.tag}\nFROM = {{ tag = {t.tag} }}\n}}\n}}\n'
                      f'{t.tag} = {{ {t.low}_check_events = yes }}\n}}' for t in TREES.values())
    w('common/on_actions/nd_trees_on_actions.txt', block(f'on_actions = {{\n{monthly}\non_state_control_changed = {{\neffect = {{\n{front}\n}}\n}}\n}}'))
    shutil.copytree(west.TREES, OUT, dirs_exist_ok=True)


def files(folder):
    return sorted(os.path.relpath(os.path.join(d, name), folder).replace(os.sep, '/') for d, _, names in os.walk(folder) for name in names)


def install():
    """Swap the scenario files of the mod for the new ones. The map is not touched."""
    old = open(MANIFEST, encoding='utf-8').read().split('\n') if os.path.exists(MANIFEST) else []
    new = files(OUT)
    for name in filter(None, old):
        if os.path.exists(f'{MOD}/{name}'):
            os.remove(f'{MOD}/{name}')
    for name in new:
        assert not os.path.exists(f'{MOD}/{name}') or name.startswith('history/countries/'), f'{name} belongs to the map'
        os.makedirs(os.path.dirname(f'{MOD}/{name}'), exist_ok=True)
        shutil.copyfile(f'{OUT}/{name}', f'{MOD}/{name}')
    with open(MANIFEST, 'w', encoding='utf-8', newline='\n') as target:
        target.write('\n'.join(new) + '\n')
    for path in (MOD + '/descriptor.mod', ROOT + '/november_dawn_west.mod'):
        with open(path, encoding='utf-8') as source:
            text = source.read()
        if 'replace_path="common/technologies"' not in text:
            text = text.replace('replace_path="common/decisions"', 'replace_path="common/technologies"\nreplace_path="common/decisions"')
        with open(path, 'w', encoding='utf-8', newline='\n') as target:
            target.write(re.sub(r'version="0\.13\.0-west\.\d+"', 'version="0.13.0-west.3"', text))
    print(len(new), 'files of the scenario')


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    trees()
    events = opening()
    w('events/nd_1914_events.txt', events)
    w('common/scripted_effects/nd_1914_effects.txt', effects())
    w('common/scripted_effects/nd_1914_units.txt', unit_effects())
    on_startup()
    countries()
    flags()
    shared_files()
    texts()
    tech.write(w, loc, OUT)
    buildings.write(w, loc, OUT)
    off_map.write(w, loc)
    advisors.write(w, loc, OUT)
    abilities.write(w, loc, OUT)
    for path, text in west_ai.scripts().items():
        w(path, text)
    tree_events = [open(f'{west.TREES}/events/{t.low}_events.txt', encoding='utf-8').read() for t in TREES.values()]
    west_events.build(OUT, w, loc, [events, *tree_events])
    unit_templates.write(w, OUT)
    count = collections.Counter()
    for tag, *_ in at_start:
        count[tag] += 1
    print('at the start:', dict(count))
    print('later:', {f'{tag} {when}': len(group) for (tag, when), group in waves.items()}, 'America:', {n: len(g) for n, g in america.items()})
    install()


if __name__ == '__main__':
    main()

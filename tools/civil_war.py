"""What follows the October revolution: Ukraine, the White movement, Finland, Brest-Litovsk, Poland and the Baltic states.

Works in every scenario: nd_rus_october of the Russian tree calls nd_civ_start, the events are counted from that day.
No country of this module exists at the start of a game. A country appears in three steps: it takes its states,
gets politics and regiments from CREATE, loads its focus tree if it has one.

- PEOPLE come from data/nd_civil_war_people.csv. The Red commanders are recruited by the history of Russia without
  a post and get one in October; the others wait in the history files of their countries.
- write_scripts() is called by gen_trees.py, write_countries() by build.py.

Simplifications: the Don, the Kuban, the Volga and Siberia lie beyond the edge of the map. The Whites get recruits,
factories and spirits for them; Kolchak and Yudenich are events that bind Red forces.
"""
import csv
import datetime

import advisors
import generals
import portraits
from conditions import CITIES, ROOT, city
from focus_lib import cp, lines, mp, none_of, pop, pp, pretty, stab, ws, write, xp, when, SPRITES

OCTOBER = datetime.date(1917, 11, 7)
with open(ROOT + '/data/nd_civil_war_people.csv', encoding='utf-8', newline='') as table:
    PEOPLE = list(csv.DictReader(table))
REDS = [p for p in PEOPLE if p['tag'] == 'SOV']
# Generals of the old army that change sides: key -> country.
CROSSING = {'WRS': 'ND_kornilov ND_denikin ND_alekseev ND_kaledin ND_yudenich', 'FIN': 'ND_mannerheim'}

# ---------------------------------------------------------------- countries
# tag -> file, capital, name, definite form, adjective, colour, flag, democratic/fascist/communist/neutral, ruling party, rifles, guns
COUNTRIES = {
    'WRS': ('Whites', 'Юзовка', 'Белое движение', 'Белое движение', 'Белый', (226, 226, 214), [(255, 255, 255), (0, 57, 166), (213, 43, 30)], (25, 0, 0, 75), 'neutrality', 9000, 120),
    'UKR': ('Ukraine', 'Киев', 'Украинская Народная Республика', 'УНР', 'Украинский', (232, 196, 60), [(0, 91, 187), (255, 213, 0)], (60, 0, 15, 25), 'democratic', 9000, 200),
    'FIN': ('Finland', 'Гельсингфорс', 'Финляндия', 'Финляндия', 'Финский', (178, 204, 226), [(255, 255, 255), (0, 47, 108), (255, 255, 255)], (45, 0, 15, 40), 'neutrality', 6000, 60),
    'POL': ('Poland', 'Варшава', 'Польская республика', 'Польша', 'Польский', (214, 92, 110), [(255, 255, 255), (220, 20, 60)], (60, 0, 5, 35), 'democratic', 15000, 300),
    'EST': ('Estonia', 'Ревель', 'Эстонская республика', 'Эстония', 'Эстонский', (84, 142, 176), [(0, 114, 206), (0, 0, 0), (255, 255, 255)], (70, 0, 10, 20), 'democratic', 4000, 50),
    'LAT': ('Latvia', 'Рига', 'Латвийская республика', 'Латвия', 'Латвийский', (150, 72, 84), [(158, 48, 57), (255, 255, 255), (158, 48, 57)], (60, 0, 20, 20), 'democratic', 4000, 50),
    'LIT': ('Lithuania', 'Ковно', 'Литовская республика', 'Литва', 'Литовский', (196, 178, 84), [(253, 185, 19), (0, 106, 68), (193, 39, 45)], (60, 0, 5, 35), 'democratic', 4000, 50),
}
# As in oob.py: infantry columns, cavalry columns, artillery battalions, support companies
TEMPLATES = {
    'SOV': {'Krasnoarmeyskiy Polk': ([3], [], 0, ['artillery']), 'Krasnaya Konnaya Brigada': ([], [2], 0, ['artillery'])},
    'WRS': {'Dobrovolcheskiy Polk': ([3], [], 0, ['artillery', 'engineer']), 'Kazachya Brigada': ([], [2], 0, ['artillery'])},
    'UKR': {'Pikhotnyi Polk': ([3], [], 0, ['artillery']), 'Kinna Brigada': ([], [2], 0, [])},
    'FIN': {'Jaakarirykmentti': ([3], [], 0, ['artillery'])},
    'POL': {'Pulk Piechoty': ([3], [], 0, ['artillery']), 'Brygada Kawalerii': ([], [2], 0, ['artillery'])},
    'EST': {'Jalavaepolk': ([3], [], 0, ['artillery'])}, 'LAT': {'Kajnieku Pulks': ([3], [], 0, ['artillery'])}, 'LIT': {'Pestininku Pulkas': ([3], [], 0, ['artillery'])},
}
OLD_ARMY = ('Pekhotnyi Polk', 'Pekhotnyi Polk 1917', 'Strelkovyi Polk', 'Strelkovyi Polk 1916', 'Kavaleriyskaya Brigada')
TREES = {'WRS': 'nd_wrs', 'UKR': 'nd_ukr'}

ids = lambda names: [city(n) for n in names.split(',')]
# Core states of the countries in the state files of the map.
FINLAND = ids('Гельсингфорс,Або,Выборг,Мариехамн')
POLAND = ids('Варшава,Сувалки,Белосток,Осовец,Ломжа,Млава,Плоцк,Модлин,Седлец,Лодзь,Калиш,Ченстохов,Радом,Кельцы,Ивангород,Люблин,Холм,Замостье,Сандомир')
GALICIA = ids('Краков,Тарнов,Горлице,Дукла,Жешув,Перемышль,Ярослав,Рава-Русская,Львов')
POSEN = ids('Позен,Бромберг')
ESTONIA = ids('Ревель,Нарва,Юрьев,Пернов,Аренсбург')
LATVIA = ids('Рига,Двинск,Режица,Валк,Венден,Либава,Виндава,Митава,Якобштадт')
LITHUANIA = ids('Ковно,Шавли,Поневеж,Тауроген,Вильно,Мариамполь')
BORDERLANDS = ids('Гродно,Лида,Брест-Литовск,Беловежа')  # taken by Germany at Brest-Litovsk, Polish afterwards
CRIMEA = ids('Севастополь,Симферополь,Керчь')
UKRAINE = ids('Киев,Ковель,Луцк,Ровно,Дубно,Сарны,Житомир,Бердичев,Проскуров,Каменец-Подольский,Винница,Умань,Черкассы,Чернигов,Конотоп,Полтава,'
              'Кременчуг,Екатеринослав,Кривой Рог,Елисаветград,Николаев,Херсон,Одесса,Мелитополь,Полонное')
# The Soviet republic keeps the coal around Bakhmut: this is where the Red and the White front meet.
KHARKOV, RED_DONBASS = ids('Харьков'), ids('Купянск,Бахмут')
WHITE = ids('Юзовка,Мариуполь,Ейск,Новороссийск')
YUZOVKA, MARIUPOL, KIEV, MOSCOW, PETROGRAD = map(city, ('Юзовка', 'Мариуполь', 'Киев', 'Москва', 'Санкт-Петербург'))

LOC, IDEAS, EVENTS = {}, {}, []


# ================================================================ building blocks
def idea(key, name, desc, mods, target=None, pic='generic_morale_bonus'):
    IDEAS['nd_civ_' + key] = (mods, target, pic)
    LOC['nd_civ_' + key], LOC[f'nd_civ_{key}_desc'] = name, desc


def timed(key, days): return f'add_timed_idea = {{ idea = nd_civ_{key} days = {days} }}'
def fire(n, days=0): return f'country_event = {{ id = nd_civ.{n}' + (f' days = {days}' if days else '') + ' }'
def exists(tag): return f'country_exists = {tag}'
def scope(tag, *effects): return f'{tag} = {{\n' + lines(*effects) + '\n}'
def stock(tag, rifles, guns): return lines(f'add_equipment_to_stockpile = {{ type = infantry_equipment_0 amount = {rifles} producer = {tag} }}',
                                           f'add_equipment_to_stockpile = {{ type = artillery_equipment_1 amount = {guns} producer = {tag} }}')


def units(tag, state, template, count, experience=.3, equipment=1):
    """The game accepts create_unit only inside a state, unit_templates.py adds a check of the template."""
    return (f'{state} = {{\ncreate_unit = {{ division = "division_template = \\"{template}\\" start_experience_factor = {experience} '
            f'start_equipment_factor = {equipment}" owner = {tag} count = {count} }}\n}}')


def give(tag, states, *holders):
    """States pass to the country if one of the holders both owns and controls them."""
    return '\n'.join(when(f'{s} = {{ OR = {{ ' + ' '.join(f'AND = {{ is_owned_by = {o} is_controlled_by = {c} }}' for o, c in holders) + ' } }',
                          f'{tag} = {{ transfer_state = {s} }}') for s in states)


def war(a, b): return when(lines(exists(a), exists(b), f'{a} = {{ NOT = {{ has_war_with = {b} }} }}'), f'{a} = {{ declare_war_on = {{ target = {b} type = annex_everything }} }}')
def peace(a, b): return when(f'{a} = {{ has_war_with = {b} }}', f'{a} = {{ white_peace = {b} }}')
def flag(name): return f'set_global_flag = nd_civ_{name}'
def happened(name): return f'has_global_flag = nd_civ_{name}'
def tip(key, text):
    LOC[f'nd_civ_{key}_tt'] = text
    return f'custom_effect_tooltip = nd_civ_{key}_tt'


def event(n, title, desc, options, picture='', immediate='', hidden=False):
    """options: (text, effect, ai weight, optional trigger)."""
    id = f'nd_civ.{n}'
    text = f'country_event = {{\nid = {id}\n'
    if hidden:
        EVENTS.append(text + f'hidden = yes\nis_triggered_only = yes\nimmediate = {{\n{immediate}\n}}\n}}')
        return
    LOC[id + '.t'], LOC[id + '.d'] = title, desc
    text += f'title = {id}.t\ndesc = {id}.d\nis_triggered_only = yes\n'
    if picture:
        assert f'GFX_nd_report_{picture}' in SPRITES or not SPRITES, picture
        text += f'picture = GFX_nd_report_{picture}\n'
    if immediate:
        text += f'immediate = {{\n{immediate}\n}}\n'
    for letter, (name, effect, ai, *trigger) in zip('abcd', options):
        LOC[f'{id}.{letter}'] = name
        text += f'option = {{\nname = {id}.{letter}\n' + (f'trigger = {{\n{trigger[0]}\n}}\n' if trigger else '') + f'ai_chance = {{ base = {ai} }}\n{effect}\n}}\n'
    EVENTS.append(text + '}')


HUMAN = 'is_ai = no'

# ================================================================ national spirits
idea('no_army', 'Армия расходится по домам', 'Полки голосуют, кому ехать первым. Наступать некому и не с чем.', 'army_org_factor = -0.15; army_attack_factor = -0.10', ('WRS', -.5))
idea('demobilised', 'Старая армия распущена', 'Казармы пусты, дезертиры везут винтовки в деревню. Новую армию нужно собирать с нуля.', 'conscription_factor = -0.10; training_time_army_factor = 0.15; army_org_factor = -0.05')
idea('soldier_committees', 'Комитеты вместо командиров', 'Старая армия осталась в строю, но каждый приказ обсуждают на митинге.', 'army_org_factor = -0.30; army_attack_factor = -0.25; stability_factor = -0.10; supply_consumption_factor = 0.15')
idea('armistice', 'Перемирие на Востоке', 'Стрелять запрещено, в траншеях меняют хлеб на табак.', 'army_attack_factor = -0.60; planning_speed = -0.50')
idea('faustschlag', 'Удар кулаком', 'Поезда с пехотой идут от станции к станции, навстречу почти никого.', 'army_speed_factor = 0.25; supply_consumption_factor = -0.15; planning_speed = 0.30', ('SOV', .25))
idea('collapse', 'Фронт брошен', 'Германские разъезды берут города без боя.', 'army_org_factor = -0.25; army_defence_factor = -0.25')
idea('fatherland_in_danger', 'Социалистическое отечество в опасности!', 'Рабочие отряды идут на вокзалы, у приёмных пунктов очереди.', 'army_core_defence_factor = 0.20; conscription_factor = 0.05; stability_factor = -0.05')
idea('ice_march', 'Ледяной поход', 'Офицеры идут рядовыми. Каждый боец знает, что отступать некуда.', 'army_core_defence_factor = 0.30; army_org_factor = 0.10; surrender_limit = 0.20')
idea('cossack_lands', 'Дон и Кубань', 'Казачьи земли лежат за краем карты. Оттуда идут сотни, хлеб и лошади, пока атаманы ладят с добровольцами.', 'weekly_manpower = 1500; country_resource_steel = 6; country_resource_coal = 6; country_resource_oil = 8', pic='generic_manpower_bonus')
idea('allied_aid', 'Помощь союзников', 'В Новороссийске разгружают английские шинели, танки и снаряды.', 'industrial_capacity_factory = 0.15; army_artillery_attack_factor = 0.10; supply_consumption_factor = -0.05', pic='generic_production_bonus')
idea('eastern_front', 'Восточный фронт против Колчака', 'Лучшие полки и половина патронов уходят на Урал и Волгу, за край карты.', 'conscription_factor = -0.15; army_attack_factor = -0.10; industrial_capacity_factory = -0.10')
idea('yudenich', 'Юденич под Петроградом', 'Бывшая столица роет окопы на своих окраинах.', 'army_attack_factor = -0.10; stability_factor = -0.05')
idea('bread_peace', 'Хлебный мир', 'Эшелоны с зерном идут на запад, германские гарнизоны стоят на станциях.', 'consumer_goods_factor = 0.10; army_core_defence_factor = 0.15')
idea('hetmanate', 'Украинская держава', 'Гетман вернул чиновников, помещиков и порядок. Село точит вилы.', 'stability_factor = 0.05; political_power_factor = 0.10; conscription_factor = -0.10')
idea('otamans', 'Атаманщина', 'У каждого атамана свой полк и своя политика.', 'army_org_factor = -0.10; army_core_defence_factor = 0.05; stability_factor = -0.10')
idea('young_state', 'Молодое государство', 'Первые призывники получают разные шинели и одну присягу.', 'army_core_defence_factor = 0.15; conscription_factor = 0.03')
idea('finnish_war', 'Война белых и красных', 'Юг страны в руках красной гвардии, егеря возвращаются из Германии.', 'stability_factor = -0.15; conscription_factor = -0.05')

# ================================================================ how a country appears
CREATE = {
    'WRS': lines(units('WRS', YUZOVKA, 'Dobrovolcheskiy Polk', 14, .5), units('WRS', YUZOVKA, 'Kazachya Brigada', 6, .4), timed('ice_march', 210), 'add_ideas = nd_civ_cossack_lands',
                 'add_offsite_building = { type = arms_factory level = 5 }', 'add_offsite_building = { type = industrial_complex level = 5 }'),
    'UKR': lines(units('UKR', KIEV, 'Pikhotnyi Polk', 14, .2, .8), units('UKR', KIEV, 'Kinna Brigada', 3, .2, .8)),
    'FIN': units('FIN', city('Гельсингфорс'), 'Jaakarirykmentti', 9, .3),
    'POL': lines(units('POL', city('Варшава'), 'Pulk Piechoty', 24, .3), units('POL', city('Варшава'), 'Brygada Kawalerii', 5, .3), timed('young_state', 730)),
    'EST': lines(units('EST', city('Ревель'), 'Jalavaepolk', 8, .3), timed('young_state', 730)),
    'LAT': lines(units('LAT', city('Рига'), 'Kajnieku Pulks', 7, .3), timed('young_state', 730)),
    'LIT': lines(units('LIT', city('Ковно'), 'Pestininku Pulkas', 7, .3), timed('young_state', 730)),
}


def create(tag, *more):
    """Politics, regiments and people of a country that has just got its states."""
    capital = city(COUNTRIES[tag][1])
    crossing = [when(f'SOV = {{ has_character = {k} }}', f'SOV = {{ set_nationality = {{ target_country = {tag} character = {k} }} }}') for k in CROSSING.get(tag, '').split()]
    return when(f'{capital} = {{ is_owned_by = {tag} }}', flag('created_' + tag), *crossing, scope(
        tag, 'inherit_technology = SOV', f'set_capital = {{ state = {capital} }}', f'load_focus_tree = {TREES[tag]}_focus_tree' if tag in TREES else 'load_focus_tree = generic_focus',
        f'{TREES[tag]}_setup = yes' if tag in TREES else '', CREATE[tag], *more))


def core(tag, states): return '\n'.join(f'{s} = {{ add_core_of = {tag} }}' for s in states)


def commander(p):
    kind = 'add_field_marshal_role' if p['role'] == 'fm' else 'add_corps_commander_role'
    skills = '\n'.join(f'{k}_skill = {p[k]}' for k in generals.SKILLS)
    return f"{kind} = {{\ncharacter = {p['key']}\ntraits = {{ {p['traits']} }}\nskill = {p['skill']}\n{skills}\n}}"


# event -> day after 7 November 1917; the comment is the historical date
SCHEDULE = [(1, 'SOV', 13), (2, 'SOV', 15), (3, 'SOV', 26), (4, 'SOV', 29), (5, 'SOV', 40), (6, 'SOV', 72), (10, 'UKR', 94), (14, 'WRS', 157), (11, 'UKR', 173),
            (8, 'SOV', 252), (9, 'SOV', 296), (16, 'SOV', 376), (12, 'UKR', 402), (13, 'SOV', 430), (17, 'SOV', 703), (18, 'WRS', 879)]
SOVIETS_FIGHT = lines('has_country_flag = nd_rus_october_happened')


def effects():
    leave = '\n'.join(when(f'is_faction_leader = yes {t} = {{ is_in_faction_with = SOV }}', f'{t} = {{ set_faction_leader = yes }}') for t in ('SER', 'ITA', 'ROM'))
    every_russian = ' '.join(f'is_core_of = {t}' for t in ('UKR', 'POL', 'LIT', 'LAT', 'EST', 'FIN'))
    out = {
        'nd_civ_start': ('Called by nd_rus_october. Scope: SOV.', when(none_of(happened('started')), flag('started'), *map(commander, REDS), *(
            f'country_event = {{ id = nd_civ.{100 + n} days = {day} }} # {OCTOBER + datetime.timedelta(day)}' for n, _, day in SCHEDULE))),
        'nd_civ_leave_entente': ('Soviet Russia stays at war with the Central Powers but not beside the allies. Scope: SOV.', lines(leave, when('is_in_faction = yes', 'leave_faction = yes'))),
        'nd_civ_ukraine': ('The Ukrainian republic. The front in Volhynia and Podolia passes to a neutral country. Scope: SOV.', when(
            lines(none_of(exists('UKR')), f'{KIEV} = {{ is_owned_by = SOV is_controlled_by = SOV }}'), give('UKR', UKRAINE, ('SOV', 'SOV')), core('UKR', KHARKOV),
            'transfer_units_fraction = {\ntarget = UKR\nsize = 0\nstockpile_ratio = 0.08\narmy_ratio = 0.10\nnavy_ratio = 0\nair_ratio = 0.05\nkeep_unit_leaders_trigger = { always = yes }\n}',
            create('UKR', *(f'give_military_access = {t}' for t in ('SOV', 'GER', 'AUS')), *(when(exists(t), f'give_military_access = {t}') for t in ('ROM', 'TUR'))))),
        'nd_civ_whites': ('The Volunteer Army. Scope: SOV.', when(
            lines(none_of(exists('WRS')), f'{YUZOVKA} = {{ is_owned_by = SOV is_controlled_by = SOV }}'),
            f'every_state = {{\nlimit = {{ is_core_of = SOV NOT = {{ OR = {{ {every_russian} }} }} }}\nadd_core_of = WRS\n}}', core('WRS', KHARKOV + RED_DONBASS + WHITE),
            give('WRS', WHITE, ('SOV', 'SOV')),
            'transfer_units_fraction = {\ntarget = WRS\nsize = 0\nstockpile_ratio = 0.03\narmy_ratio = 0.03\nnavy_ratio = 0\nair_ratio = 0.05\nkeep_unit_leaders_trigger = { always = yes }\n}',
            create('WRS'), timed('no_army', 200), war('SOV', 'WRS'))),
        'nd_civ_finland': ('Scope: SOV.', when(none_of(exists('FIN')), give('FIN', FINLAND, ('SOV', 'SOV')), create('FIN'))),
        'nd_civ_armistice': ('Both sides stop shooting. Scope: SOV.', lines(timed('armistice', 90), *(when(f'{t} = {{ has_war_with = SOV }}', f'{t} = {{ {timed("armistice", 90)} }}') for t in ('GER', 'AUS', 'TUR', 'BUL')))),
        'nd_civ_faustschlag': ('The armistice is over. Scope: SOV.', lines(
            'if = { limit = { has_idea = nd_civ_armistice } remove_ideas = nd_civ_armistice }', timed('collapse', 45),
            *(when(f'{t} = {{ has_war_with = SOV }}', scope(t, 'if = { limit = { has_idea = nd_civ_armistice } remove_ideas = nd_civ_armistice }', timed('faustschlag', 45))) for t in ('GER', 'AUS')))),
        'nd_civ_brest_borders': ('The treaty of 3 March 1918. Called when the war is over. Scope: SOV.', lines(
            give('GER', POLAND + LITHUANIA + LATVIA + ESTONIA + BORDERLANDS + CRIMEA, *[('SOV', t) for t in ('SOV', 'GER', 'AUS')]),
            'nd_civ_finland = yes',
            when(none_of(exists('UKR')), 'nd_civ_ukraine = yes'),
            when(exists('UKR'), peace('SOV', 'UKR'), give('UKR', UKRAINE + KHARKOV, *[('SOV', t) for t in ('SOV', 'GER', 'AUS', 'UKR')])))),
        'nd_civ_demobilise': ('The old regiments go home, Red ones take their place. Scope: SOV.', lines(
            *(f'if = {{ limit = {{ has_template = "{t}" }} delete_units = {{ division_template = "{t}" disband = yes }} }}' for t in OLD_ARMY),
            timed('demobilised', 180),
            *(when(f'controls_state = {s}', units('SOV', s, 'Krasnoarmeyskiy Polk', n, .2)) for s, n in ((MOSCOW, 14), (PETROGRAD, 10), (city('Курск'), 14), (city('Купянск'), 10), (city('Смоленск'), 6))),
            when(f'controls_state = {MOSCOW}', units('SOV', MOSCOW, 'Krasnaya Konnaya Brigada', 4, .3)))),
        'nd_civ_new_states': ('Germany has fallen: the countries between it and Russia. Scope: any.', when(none_of(happened('borderlands')), flag('borderlands'),
            when(none_of(exists('POL')), core('POL', BORDERLANDS), give('POL', POLAND + BORDERLANDS + POSEN, ('GER', 'GER'), ('SOV', 'GER'), ('SOV', 'AUS'), ('AUS', 'AUS')),
                 when('AUS = { has_country_flag = nd_aus_collapse }', core('POL', GALICIA), give('POL', GALICIA, ('AUS', 'AUS'))), create('POL')),
            *(when(none_of(exists(t)), give(t, s, ('GER', 'GER'), ('SOV', 'GER')), create(t)) for t, s in (('LIT', LITHUANIA), ('LAT', LATVIA), ('EST', ESTONIA))),
            when(exists('WRS'), give('WRS', CRIMEA, ('GER', 'GER')), scope('WRS', fire(15, 14))),
            when(none_of(exists('WRS')), give('SOV', CRIMEA, ('GER', 'GER'))),
            when('SOV = { has_country_flag = nd_rus_october_happened }', scope('SOV', fire(31, 20), fire(32, 440))),
            when(exists('POL'), scope('POL', fire(33, 95), fire(34, 860))))),
        'nd_civ_check': ('How the civil war ends. Every month and when a state changes hands.', lines(
            when(lines(none_of(happened('reds_won')), 'SOV = { has_war_with = WRS }', *(f'SOV = {{ controls_state = {s} }}' for s in (YUZOVKA, MARIUPOL)),
                       *(none_of(f'WRS = {{ controls_state = {s} }}') for s in KHARKOV + RED_DONBASS + CRIMEA)), flag('reds_won'), scope('SOV', fire(41))),
            when(lines(none_of(happened('whites_won')), 'WRS = { has_war_with = SOV }', *(f'WRS = {{ controls_state = {s} }}' for s in (MOSCOW, PETROGRAD))), flag('whites_won'), scope('WRS', fire(40))),
            when(lines(none_of(happened('ukraine_lost')), 'SOV = { has_war_with = UKR }', *(f'SOV = {{ controls_state = {city(n)} }}' for n in ('Киев', 'Винница', 'Полтава', 'Екатеринослав'))),
                 flag('ukraine_lost'), scope('SOV', fire(42))))),
    }
    return '# Generated by tools/civil_war.py\n\n' + '\n\n'.join(f'# {note}\n{name} = {{\n{body}\n}}' for name, (note, body) in out.items())


# ================================================================ events
def write_events():
    alive = lambda *t: lines(*map(exists, t))
    checks = {  # the hidden event nd_civ.(100 + n) looks if event n still makes sense
        1: none_of(exists('UKR')), 2: none_of(exists('WRS')), 3: 'has_war = yes', 4: none_of(exists('FIN')), 5: 'country_exists = UKR NOT = { has_war_with = UKR }',
        6: '', 8: exists('WRS'), 9: '', 10: exists('UKR'), 11: alive('UKR') + '\nNOT = { GER = { has_country_flag = nd_ger_revolution } }\nGER = { exists = yes }',
        12: alive('UKR') + '\nUKR = { has_country_flag = nd_ukr_hetman }', 13: 'country_exists = UKR NOT = { has_war_with = UKR }', 14: exists('WRS'), 16: exists('WRS'), 17: exists('WRS'), 18: exists('WRS')}
    for n, tag, _ in SCHEDULE:
        event(100 + n, '', '', (), immediate=when(lines(SOVIETS_FIGHT, checks[n]), fire(n) if tag == 'SOV' else scope(tag, fire(n))), hidden=True)

    event(1, 'Третий Универсал', 'Центральная рада не признала петроградский переворот и объявила Украинскую Народную Республику. Полки с жёлто-синими флагами уходят с фронта к Киеву.',
          [('Пусть попробуют удержать', 'nd_civ_ukraine = yes', 100),
           ('Играть за Украинскую республику', lines('nd_civ_ukraine = yes', 'hidden_effect = { UKR = { change_tag_from = ROOT } }'), 0, HUMAN)])
    event(2, 'Офицеры едут на Дон', 'Генерал Алексеев собирает в Новочеркасске Добровольческую армию. К нему пробираются Корнилов, Деникин и Марков, бежавшие из Быхова. '
          'Белые заняли угольный юг, за спиной у них казачьи земли.',
          [('Контрреволюция будет раздавлена', lines('nd_civ_leave_entente = yes', 'nd_civ_whites = yes'), 100),
           ('Играть за Белое движение', lines('nd_civ_leave_entente = yes', 'nd_civ_whites = yes', 'hidden_effect = { WRS = { change_tag_from = ROOT } }'), 0, HUMAN)], picture='october')
    event(3, 'Конец Ставки', 'Прапорщик Крыленко с эшелоном матросов приехал в Могилёв. Генерала Духонина, отказавшегося начать переговоры с противником, растерзала толпа у вагона.',
          [('Верховный главнокомандующий теперь прапорщик', lines(pp(25), 'army_experience = -10', cp(-15)), 1)])
    event(4, 'Финляндия провозглашает независимость', 'Сенат Свинхувуда объявил страну самостоятельной и ждёт, что скажет Петроград.',
          [('Признать независимость', lines('nd_civ_finland = yes', stab(.02), pp(25)), 90),
           ('Финляндия останется с нами', lines(stab(-.05), pp(-75), tip('finland', 'Финляндия остаётся под властью Петрограда до мирного договора')), 10)])
    event(5, 'Ультиматум Раде', 'Киев пропускает казаков на Дон и разоружает большевистские полки. Совнарком требует прекратить это за сорок восемь часов.',
          [('Отряды Антонова-Овсеенко пойдут на Киев', lines(war('SOV', 'UKR'), ws(.02)), 85), ('Договориться с Радой', lines(pp(-50), stab(.02)), 15)])
    event(6, 'Учредительное собрание', 'Большинство в зале Таврического дворца у эсеров. В пятом часу утра матрос Железняков напомнил депутатам, что караул устал.',
          [('Распустить', lines(stab(-.05), pp(100), pop('communism', .10), when(exists('WRS'), 'WRS = { nd_wrs_unite = yes }')), 95),
           ('Пусть заседают', lines(stab(.08), pp(-150), pop('democratic', .20), pop('communism', -.10), when(exists('WRS'), 'WRS = { nd_wrs_divide = yes }')), 5)], picture='october')
    event(7, 'Старая армия', 'Мир подписан. Миллионы солдат, поднятых ещё царём, едут по домам на крышах вагонов. Новую армию решено собирать из добровольцев.',
          [('Распустить полки, создать Красную армию', lines(tip('demobilise', 'Полки старой армии распущены, оружие сдано на склады. Появляются 58 красных полков и бригад'),
                                                              'hidden_effect = { nd_civ_demobilise = yes }', stab(.05)), 100),
           ('Сохранить старые полки', f'add_ideas = nd_civ_soldier_committees', 0)], picture='brest')
    event(8, 'Екатеринбург', 'Уральский совет сообщил, что бывший царь расстрелян. О судьбе семьи газеты молчат, но слухи уже идут по стране и за её пределами.',
          [('Обратного пути нет', lines(stab(-.02), ws(.02), when(exists('WRS'), 'WRS = { nd_wrs_unite = yes }')), 1)])
    event(9, 'Покушение на Ленина', 'После митинга на заводе Михельсона в председателя Совнаркома стреляли. Он тяжело ранен, в Петрограде в тот же день убит Урицкий.',
          [('Ответить террором', lines(pp(75), stab(.03), ws(-.03)), 80), ('Не терять голову', lines(pp(-50), stab(-.02)), 20)])
    event(10, 'Хлебный мир', 'Делегаты Рады первыми подписали договор в Брест-Литовске. За миллион тонн хлеба германские и австрийские дивизии помогут прогнать красных.',
          [('Подписать договор', lines(timed('bread_peace', 300), stock('UKR', 6000, 80), 'nd_ukr_lose = yes', *(when(f'{t} = {{ has_war_with = SOV }}', f'{t} = {{ {pp(50)} }}') for t in ('GER', 'AUS'))), 95),
           ('Обойтись своими силами', lines(ws(.05), 'nd_ukr_win = yes'), 5)], picture='brest')
    event(11, 'Гетманский переворот', 'Съезд хлеборобов в киевском цирке выбрал гетманом генерала Скоропадского. Германский караул уже разогнал Раду.',
          [('Да здравствует гетман', lines('set_country_flag = nd_ukr_hetman', 'promote_character = ND_skoropadsky', 'add_ideas = nd_civ_hetmanate', pop('neutrality', .30),
                                           'set_politics = { ruling_party = neutrality elections_allowed = no }', 'set_cosmetic_tag = ND_UKR_HETMANATE', 'nd_ukr_lose = yes'), 90),
           ('Рада остаётся', lines(stab(-.10), pp(-50), 'nd_ukr_win = yes'), 10)])
    event(12, 'Директория', 'Германия проиграла войну, и гетман остался один. Сечевые стрельцы Петлюры и восставшие сёла вошли в Киев.',
          [('Республика восстановлена', lines('clr_country_flag = nd_ukr_hetman', 'if = { limit = { has_idea = nd_civ_hetmanate } remove_ideas = nd_civ_hetmanate }', 'add_ideas = nd_civ_otamans', 'promote_character = ND_petliura',
                                              pop('democratic', .30), 'set_politics = { ruling_party = democratic elections_allowed = no }', 'drop_cosmetic_tag = yes', 'nd_ukr_win = yes',
                                              units('UKR', KIEV, 'Pikhotnyi Polk', 8, .3, .8)), 1)])
    event(13, 'Снова на Киев', 'Германские гарнизоны ушли, договор в Брест-Литовске больше никого не держит. Украинский фронт готов выступить из Курска.',
          [('Советская власть вернётся на Украину', war('SOV', 'UKR'), 90), ('Признать Директорию', lines(stab(-.03), pp(50)), 10)])
    event(14, 'Гибель Корнилова', 'Граната попала в домик фермы под Екатеринодаром. Командование принял Деникин, он отводит армию от города и спасает её.',
          [('Продолжать борьбу', lines('if = { limit = { has_character = ND_kornilov } retire_character = ND_kornilov }', 'promote_character = ND_white_denikin', 'nd_wrs_lose = yes', timed('ice_march', 120)), 1)])
    event(15, 'Союзники в Чёрном море', 'Проливы открыты. Британские и французские транспорты везут в Новороссийск винтовки, пушки и обмундирование, оставшиеся от большой войны.',
          [('Принять помощь', lines('add_ideas = nd_civ_allied_aid', stock('WRS', 25000, 500), 'add_offsite_building = { type = arms_factory level = 6 }', mp(60000), 'nd_wrs_win = yes'), 1)], picture='november_1918')
    event(16, 'Верховный правитель', 'В Омске адмирал Колчак принял власть и готовит поход к Волге. Восточный фронт лежит за краем карты, но полки туда нужны сейчас.',
          [('Всё на Восточный фронт', lines(timed('eastern_front', 330), when(exists('WRS'), 'WRS = { nd_wrs_unite = yes }')), 1)])
    event(17, 'Юденич у Петрограда', 'Северо-Западная армия с несколькими английскими танками дошла до Пулковских высот. Троцкий примчался на поезде и сам садится на лошадь.',
          [('Петрограда не отдавать', lines(timed('yudenich', 45), when(exists('WRS'), f'WRS = {{ {ws(.03)} }}')), 1)])
    event(18, 'Новороссийск', 'Армия грузится на пароходы, на причалах остаются обозы и лошади. Деникин сложил с себя власть, и Военный совет назвал его преемником Врангеля.',
          [('Врангель принимает командование', lines('promote_character = ND_white_wrangel', 'nd_wrs_win = yes', timed('ice_march', 180)), 90), ('Просить Деникина остаться', 'nd_wrs_lose = yes', 10)])

    event(20, 'Условия Брест-Литовска', 'Генерал Гофман очертил на карте линию, за которую германские войска не уйдут. В ЦК спорят: Ленин за мир, Бухарин за революционную войну, Троцкий предлагает войну прекратить, но мира не подписывать.',
          [('Ни войны, ни мира', lines('nd_civ_faustschlag = yes', f'GER = {{ {fire(22)} }}', fire(21, 14)), 80), ('Подписать немедленно', lines(stab(-.03), 'GER = { country_event = { id = nd_rus.31 } }'), 20)], picture='brest')
    event(21, 'Социалистическое отечество в опасности!', 'Противник занимает города с одного эшелона, под угрозой Петроград. Ленин требует подписать любые условия.',
          [('Подписать, не читая', lines(pp(-50), 'GER = { country_event = { id = nd_rus.31 } }'), 95),
           ('Сражаться до конца', lines(timed('fatherland_in_danger', 240), ws(.10), stab(-.05), units('SOV', PETROGRAD, 'Krasnoarmeyskiy Polk', 10, .2)), 5)], picture='brest')
    event(22, 'Операция «Удар кулаком»', 'Троцкий объявил, что Россия выходит из войны, но договора не подпишет. Такого в истории ещё не было. Людендорф приказывает наступать.',
          [('По эшелонам!', ws(.03), 1)])

    baltic = ('EST', 'LAT', 'LIT')
    event(31, 'Границы революции', 'Германские гарнизоны уходят, вслед за ними возникают новые государства. Красная армия может пойти следом до самой Пруссии.',
          [('Красная армия идёт на запад', lines('add_political_power = 25', *(war('SOV', t) for t in baltic)), 70), ('Признать новые границы', lines(stab(.03), pp(50)), 30)])
    event(32, 'Мир с Балтикой', 'Война на северо-западе никому больше не нужна. Эстонская делегация в Юрьеве ждёт ответа, за ней последуют латыши и литовцы.',
          [('Окно в Европу', lines(*(peace('SOV', t) for t in baltic), pp(50)), 90), ('Воевать до конца', stab(-.05), 10)])
    event(33, 'Восточные кресы', 'Пилсудский мечтает о федерации от моря до моря и хочет встретить Красную армию как можно дальше от Варшавы.',
          [('На Минск и Киев', lines(when('SOV = { has_country_flag = nd_rus_october_happened }', war('POL', 'SOV')), ws(.05)), 85), ('Договориться о границе', lines(stab(.05), pp(50)), 15)])
    event(34, 'Рижский договор', 'Обе армии выдохлись. В Риге делят Белоруссию и Волынь, не спрашивая тех, кто там живёт.',
          [('Подписать мир', lines(peace('POL', 'SOV'), peace('POL', 'UKR'), stab(.05)), 90), ('Война не окончена', ws(.03), 10)])
    event(40, 'Белые в Москве и Петрограде', 'На колокольнях звонят во все колокола, на заборах висят приказы о восстановлении порядка. Совнаркома больше нет, остатки его полков сдаются или уходят в леса.',
          [('Единая и неделимая', lines('hidden_effect = { annex_country = { target = SOV transfer_troops = no } }', 'set_cosmetic_tag = ND_WRS_RUSSIA', stab(.15), pp(150)), 100)], picture='nevsky')
    event(41, 'Последние пароходы', 'Донецкий бассейн взят, белый фронт рухнул. Транспорты с беженцами уходят в Константинополь, казачьи станицы присылают делегатов.',
          [('Гражданская война на юге окончена', lines('hidden_effect = { annex_country = { target = WRS transfer_troops = no } }', stab(.10), pp(100)), 100)])
    event(42, 'Украина становится советской', 'Киев взят, правительство УНР уехало в вагоне на запад. В Харькове заседает новый Совнарком.',
          [('Установить советскую власть', lines('hidden_effect = { annex_country = { target = UKR transfer_troops = no } }', stab(.05), pp(75)), 100)])


# ================================================================ files
def write_scripts():
    """Called by gen_trees.py: everything that does not depend on the map."""
    write_events()
    write('events/nd_civ_events.txt', pretty('add_namespace = nd_civ\n' + '\n'.join(EVENTS)).replace('\ncountry_event', '\n\ncountry_event'))
    write('common/scripted_effects/nd_civ_effects.txt', pretty(effects()))
    text = 'ideas = {\ncountry = {\n'
    for key, (mods, target, pic) in IDEAS.items():
        text += f'{key} = {{\npicture = {pic}\nallowed = {{ always = no }}\nallowed_civil_war = {{ always = yes }}\nremoval_cost = -1\nmodifier = {{\n' + mods.replace('; ', '\n') + '\n}\n'
        text += f'targeted_modifier = {{ tag = {target[0]} attack_bonus_against = {target[1]:.2f} }}\n' if target else ''
        text += '}\n'
    write('common/ideas/nd_civ_ideas.txt', pretty(text + '}\n}'))
    write('common/on_actions/nd_civ_on_actions.txt', pretty(f'''# Generated by tools/civil_war.py
on_actions = {{
on_monthly_SOV = {{ effect = {{ if = {{ limit = {{ {happened('started')} }} nd_civ_check = yes }} }} }}
on_monthly_GER = {{ effect = {{ if = {{ limit = {{ has_country_flag = nd_ger_revolution NOT = {{ {happened('borderlands')} }} }} nd_civ_new_states = yes }} }} }}
on_state_control_changed = {{ effect = {{ if = {{ limit = {{ {happened('started')} }} nd_civ_check = yes }} }} }}
}}'''))
    for key, value in LOC.items():
        assert value and '"' not in value, key
    write('localisation/russian/nd_civ_l_russian.yml', 'l_russian:\n' + ''.join(f' {k}: "{v}"\n' for k, v in LOC.items()), True)
    print('civil war:', len(EVENTS), 'events', len(IDEAS), 'ideas', len(PEOPLE), 'people')


def people_of(tag): return [p for p in PEOPLE if p['tag'] == tag]
def recruits(tag): return ''.join(f'recruit_character = {p["key"]}\n' for p in people_of(tag))


def characters():
    out = '# Generated from data/nd_civil_war_people.csv\ncharacters = {\n'
    for p in PEOPLE:
        key = p['key']
        out += f'\t{key} = {{\n\t\tname = {key}\n\t\tportraits = {{\n'
        if p['role'] == 'lead':
            out += f'\t\t\t{generals.civilian_portrait(key)}\t\t}}\n\t\tcountry_leader = {{\n\t\t\tideology = {p["ideology"]}\n\t\t\ttraits = {{ }}\n\t\t\texpire = "1965.1.1.1"\n\t\t\tid = -1\n\t\t}}\n'
        else:
            out += f'\t\t\t{generals.army_portrait(key)}\t\t}}\n'
            if p['tag'] != 'SOV':  # Red commanders get their posts in October
                out += ''.join('\t\t' + line + '\n' for line in generals.military_role(p).splitlines())
        out += '\t}\n'
    return out + '}\n'


def write_countries(w, loc, tpl, tech, flags):
    """Called by build.py: tags, colours, history, templates, flags, names."""
    w('common/characters/nd_civil_war_characters.txt', characters())
    w('common/country_tags/nd_countries.txt', '# The other countries of the civil war have tags in the base game.\nWRS = "countries/nd_Whites.txt"\n')
    w('common/countries/nd_Whites.txt', 'graphical_culture = eastern_european_gfx\ngraphical_culture_2d = eastern_european_2d\n\ncolor = { 226 226 214 }\n')
    names = {p['key']: p['name'] for p in PEOPLE}
    for tag, (file, capital, name, definite, adjective, _, bands, (d, f, c, n), party, rifles, guns) in COUNTRIES.items():
        w(f'history/countries/{tag} - {file}.txt', f'''# November Dawn. The country is not on the map at the start, see tools/civil_war.py
capital = {city(capital)}

set_research_slots = 2
set_stability = 0.5
set_war_support = 0.7

{tech.start(tag)}
add_ideas = {{ extensive_conscription war_economy }}
add_equipment_to_stockpile = {{ type = infantry_equipment_0 amount = {rifles} producer = {tag} }}
add_equipment_to_stockpile = {{ type = artillery_equipment_1 amount = {guns} producer = {tag} }}
add_equipment_to_stockpile = {{ type = train_equipment_1 amount = 40 producer = {tag} }}

{recruits(tag)}{advisors.recruits(tag)}
set_popularities = {{
	democratic = {d}
	fascism = {f}
	communism = {c}
	neutrality = {n}
}}
set_politics = {{ ruling_party = {party} elections_allowed = no }}
''')
        for key in (tag, *(f'{tag}_{i}' for i in ('neutrality', 'democratic', 'communism', 'fascism'))):
            names |= {key: name, key + '_DEF': definite, key + '_ADJ': adjective}
            flags(key, bands)
    for tag, templates in TEMPLATES.items():
        w(f'history/units/ND_{tag}_civil_war.txt', '# Templates for the regiments of the civil war, read by tools/unit_templates.py. No history file loads this list.\n\n'
          + '\n'.join(tpl(name, spec) for name, spec in templates.items()) + '\nunits = {\n}\n')
    for key, (name, definite, adjective, bands) in {
            'ND_WRS_RUSSIA': ('Россия', 'Россия', 'Российский', COUNTRIES['WRS'][6]),
            'ND_UKR_HETMANATE': ('Украинская держава', 'Украинская держава', 'Украинский', COUNTRIES['UKR'][6])}.items():
        names |= {key: name, key + '_DEF': definite, key + '_ADJ': adjective}
        flags(key, bands)
    loc('localisation/russian/replace/nd_civil_war_countries_l_russian.yml', names)


def colours():
    """Entries for the full copies of colors.txt; other tags keep the colours of the base game."""
    return ''.join(f'\n{tag} = {{\n\tcolor = rgb {{ {" ".join(map(str, COUNTRIES[tag][5]))} }}\n\tcolor_ui = rgb {{ {" ".join(map(str, COUNTRIES[tag][5]))} }}\n}}\n' for tag in ('WRS',))

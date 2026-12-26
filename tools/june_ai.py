"""Computer players of the separate mod june_front: how they fight, build and form units.

The descriptor switches off common/ai_strategy and common/ai_templates of the base game, which
are about 1936 and its map. Without a replacement the AI has no reason to attack and no idea what
to build. The syntax follows the strategies of November Dawn.

Run `python tools/june_ai.py` to write the files, with `check` to check them.
"""
import re
import sys
from collections import namedtuple
from datetime import date, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import june_army
import june_war
import map_grid
import ww2_oob

MOD = june_army.MOD
HEAD = '# Written by tools/june_ai.py\n'
SECTORS = {
    # The frontier battles
    'baltic': 'Таураге Шяуляй Каунас Даугавпилс Рига Мариямполе Вильнюс Алитус',
    'belarus': 'Гродно Белосток Брест Кобрин Волковыск Слоним Барановичи Слуцк Минск Молодечно',
    'volhynia': 'Ковель Луцк Дубно Ровно Рава-Русская Львов Броды Тарнополь',
    'moldavia': 'Кишинёв Бельцы Черновицы Могилёв-Подольский',
    # Summer
    'pskov': 'Псков Остров Луга Новгород Старая Русса Таллин Нарва',
    'smolensk': 'Витебск Полоцк Орша Могилёв Смоленск Ельня Ярцево Рославль',
    'kiev': 'Житомир Бердичев Белая Церковь Винница Умань Киев Кировоград',
    'polesye': 'Пинск Лунинец Сарны Коростень Мозырь Бобруйск Гомель',
    'black_sea': 'Тирасполь Раздельная Одесса Николаев Херсон',
    # Autumn
    'leningrad': 'Красногвардейск Шлиссельбург Волхов Ленинград Тихвин',
    'kiev_ring': 'Конотоп Ромны Лубны Кременчуг Нежин Чернигов Гомель Полтава',
    'moscow': 'Вязьма Ржев Калинин Калуга Брянск Орёл Тула Можайск Волоколамск Клин Москва',
    'donbass': 'Харьков Днепропетровск Запорожье Мелитополь Мариуполь Сталино Таганрог Ростов-на-Дону',
    'crimea': 'Перекоп Симферополь Керчь Севастополь',
    # 1942
    'don': 'Купянск Воронеж Россошь Миллерово Ворошиловград Ростов-на-Дону Морозовск Калач-на-Дону Сталинград',
    'caucasus': 'Сальск Тихорецк Краснодар Новороссийск Майкоп Ворошиловск Минеральные Воды',
    # Finland
    'karelia': 'Выборг Кексгольм Сортавала Суоярви Олонец Петрозаводск Лодейное Поле Медвежьегорск',
}
# An offensive also covers the sectors of the earlier ones: a request for a district far behind
# the front moves nobody, so a delay would leave the army without a direction.
Campaign = namedtuple('Campaign', 'tag start end execution attack sectors note')
CAMPAIGNS = [Campaign(*row) for row in (
    ('GER', '1941-06-22', '1941-07-09', 'rush', 'yes', 'baltic belarus volhynia', 'Battles of the frontier'),
    ('GER', '1941-07-10', '1941-08-24', 'rush', 'yes', 'pskov smolensk kiev polesye', 'Luga, Smolensk and Uman'),
    ('GER', '1941-08-25', '1941-09-29', 'rush', 'yes', 'kiev_ring leningrad', 'Encirclement at Kiev'),
    ('GER', '1941-09-30', '1941-12-05', 'rush', 'yes', 'moscow donbass crimea', 'Typhoon'),
    ('GER', '1941-12-06', '1942-05-07', 'careful', 'no', '', 'Winter on the defensive'),
    ('GER', '1942-05-08', '1942-11-18', 'rush', 'yes', 'crimea don caucasus', 'Case Blue'),
    ('SOV', '1941-06-22', '1941-12-04', 'careful', 'no', '', 'Strategic defence'),
    ('SOV', '1941-12-05', '1942-04-20', 'balanced', 'yes', 'moscow', 'Counteroffensive at Moscow'),
    ('ROM', '1941-06-22', '1941-07-25', 'balanced', 'yes', 'moldavia', 'Operation Munich'),
    ('ROM', '1941-07-26', '1941-12-05', 'balanced', 'yes', 'black_sea crimea', 'Odessa'),
    ('FIN', '1941-06-25', '1941-07-09', 'careful', 'no', '', 'Mobilisation'),
    ('FIN', '1941-07-10', '1941-12-06', 'balanced', 'yes', 'karelia', 'Karelia'),
    ('FIN', '1941-12-07', '1944-06-08', 'careful', 'no', '', 'War of position'),
    ('HUN', '1941-06-27', '1941-12-05', 'balanced', 'yes', 'volhynia kiev', 'Rapid Corps'),
    ('SLO', '1941-06-23', '1941-12-05', 'balanced', 'yes', 'volhynia kiev', 'Rapid Group'),
    ('ITA', '1941-07-20', '1941-12-05', 'balanced', 'yes', 'kiev donbass', 'Expeditionary Corps'),
)]
ENEMIES = {'SOV': ('GER', 'ROM', 'FIN', 'HUN')}  # everybody else fights the Soviet Union
HELPERS = ('ROM', 'HUN', 'SLO', 'ITA')  # their troops go to the German front
HOME = {'HUN': .8, 'SLO': .4}  # share of the army that guards the country itself

# Role -> template of tools/ww2_oob.py that the AI should form
ROLES = {
    'GER': {'infantry': 'Infanterie-Regiment', 'armor': 'Panzer-Regiment', 'motorized': 'Infanterie-Regiment (mot)', 'mountaineers': 'Gebirgsjäger-Regiment'},
    'SOV': {'infantry': 'Strelkovyi Polk', 'armor': 'Tankovyi Polk', 'motorized': 'Motostrelkovyi Polk', 'cavalry': 'Kavaleriyskaya Brigada'},
    'FIN': {'infantry': 'Jalkaväkirykmentti'},
    'ROM': {'infantry': 'Regiment de Infanterie', 'mountaineers': 'Brigada Munte', 'cavalry': 'Brigada de Cavalerie'},
    'HUN': {'infantry': 'Gyalogdandár', 'motorized': 'Gépkocsizó Dandár', 'mountaineers': 'Hegyi Dandár'},
    'SLO': {'infantry': 'Pesi Pluk'},
    'ITA': {'infantry': 'Reggimento Fanteria', 'motorized': 'Reggimento Bersaglieri'},
}
SHARES = {'infantry': 70, 'armor': 10, 'motorized': 12, 'cavalry': 4, 'mountaineers': 4}


def cities():
    return {row['city']: int(row['id']) for row in map_grid.table('cities.csv')}


def owners():
    return {int(row['id']): row['owner'] for row in map_grid.table('cities.csv')}


def strategy(**fields):
    body = ''.join(f'\t\t{key} = {item}\n' for key, value in fields.items()
                   for item in (value if isinstance(value, (list, tuple)) else [value]))
    return f'\tai_strategy = {{\n{body}\t}}\n'


def values(kind, table):
    return ''.join(strategy(type=kind, id=key, value=value) for key, value in table.items())


def block(name, enable, body, tag=None, note=''):
    return ((f'# {note}\n' if note else '') + f'{name} = {{\n' + (f'\tallowed = {{ original_tag = {tag} }}\n' if tag else '')
            + '\tenable = {\n' + ''.join(f'\t\t{line}\n' for line in enable) + f'\t}}\n\tabort_when_not_enabled = yes\n\n{body}}}\n\n')


def names(text):
    """City names of a sector. A name may have a space, so the known ones are matched."""
    known = cities()
    found, words = [], text.split()
    while words:
        size = next((n for n in (2, 1) if ' '.join(words[:n]) in known), 0)
        assert size, f'unknown city: {words[0]}'
        found.append(' '.join(words[:size]))
        words = words[size:]
    return found


def day(text, shift):
    when = date.fromisoformat(text) + timedelta(shift)
    return f'{when.year}.{when.month}.{when.day}'


def fronts():
    towns, text = cities(), HEAD + '# Offensives by date. Outside these dates the AI decides by itself.\n\n'
    for number, c in enumerate(CAMPAIGNS, 1):
        enemies = ENEMIES.get(c.tag, ('SOV',))
        enable = [f'has_war_with = {enemies[0]}', f'date < {day(c.end, 1)}']
        if c.start != ww2_oob.START.isoformat():  # the first day begins at 04:00
            enable.insert(1, f'date > {day(c.start, -1)}')
        if c.tag == 'GER' and c.start > '1942-04-01':  # a focus with a war plan gives its own orders
            enable.append('NOT = { has_country_flag = jf_plan_taken }')
        body = ''.join(strategy(type='front_control', tag=enemy, ratio=0.25, priority=100, ordertype='front',
                                execution_type=c.execution, execute_order=c.attack, manual_attack='yes') for enemy in enemies)
        if c.sectors:
            districts = lambda sectors: dict.fromkeys(towns[name] for sector in sectors for name in names(SECTORS[sector]))
            now = districts(c.sectors.split())
            past = districts(sector for old in CAMPAIGNS[:number-1] if old.tag == c.tag for sector in old.sectors.split())
            for area, request, weight in ((list(now), 60, 100), ([state for state in past if state not in now], 25, 40)):
                if area:
                    body += strategy(type='front_unit_request', state=area, value=request)
                    body += strategy(type='force_concentration_target_weight', state=area, value=weight)
            body += strategy(type='force_concentration_front_factor', tag=enemies[0], value=50)
            body += strategy(type='force_concentration_factor', value=20 if c.execution == 'rush' else 10)
        text += block(f'jf_{c.tag}_campaign_{number}', enable, body, c.tag, f'{c.note}, {c.start} - {c.end}')
    for tag in HELPERS:
        text += block(f'jf_{tag}_helps_GER', ['has_war_with = SOV', 'is_in_faction_with = GER'],
                      strategy(type='force_defend_ally_borders', id='GER', value=100), tag)
    for tag, share in HOME.items():
        home = sorted(state for state, owner in owners().items() if owner == tag)
        text += block(f'jf_{tag}_home', ['always = yes'],
                      strategy(type='put_unit_buffers', order_id=1, ratio=share, states='{ ' + ' '.join(map(str, home)) + ' }',
                               subtract_invasions_from_need='no', subtract_fronts_from_need='no'), tag, 'The home army')
    return text


def general():
    always = ['always = yes']
    text = HEAD + '# For every country. Based on the general strategies of November Dawn.\n\n'
    text += block('jf_default_army', always,
                  values('role_ratio', SHARES)
                  + values('equipment_production_factor', {'infantry': 40, 'artillery': 25, 'support': 15, 'armor': 20, 'motorized': 15})
                  + values('equipment_production_surplus_management',
                           {'infantry_equipment': 10, 'artillery_equipment': 8, 'support_equipment': 5, 'anti_tank_equipment': 3})
                  + strategy(type='area_priority', id='europe', value=100)
                  + strategy(type='garrison_reinforcement_priority', value=100)
                  + values('template_prio', {'infantry': 60, 'armor': 40, 'motorized': 30}))
    text += block('jf_default_air', ['num_of_military_factories > 14'],
                  values('unit_ratio', {'fighter': 60, 'cas': 25, 'tactical_bomber': 10, 'scout_plane': 5}))
    text += block('jf_support_equipment', ['num_of_military_factories > 4', 'has_equipment = { support_equipment < 3000 }'],
                  strategy(type='equipment_production_min_factories_archetype', id='support_equipment', value=1))
    text += block('jf_political_power', always, values('pp_spend_amount', {'idea': 100, 'decision': 100}))
    text += block('jf_keep_weapons', ['has_war = yes'],
                  values('equipment_market_for_sale_threshold',
                         {'infantry': 20000, 'support': 6000, 'artillery': 1000, 'motorized': 1000, 'train': 50}))
    return text


def templates():
    text = HEAD + '# Units are regiments and brigades, the same as on 22 June.\n\n'

    def role(tags, name, battalions, support):
        side = f'\t\t\tsupport = {{ {" ".join(f"{s} = 1" for s in support)} }}\n' if support else ''
        line = ' '.join(f'{kind} = {count}' for kind, count in battalions.items())
        key = tags.split()[0] if len(tags.split()) == 1 else 'other'
        return (f'jf_{name}_{key} = {{\n\tavailable_for = {{ {tags} }}\n\trole = {name}\n\tupgrade_prio = {{ base = 5 }}\n\n'
                f'\tjf_{name}_{key}_1941 = {{\n\t\tupgrade_prio = {{ base = 1 }}\n\t\ttarget_template = {{\n{side}'
                f'\t\t\tregiments = {{ {line} }}\n\t\t}}\n\t}}\n}}\n\n')
    for tag, roles in ROLES.items():
        for name, template in roles.items():
            text += role(tag, name, *ww2_oob.TEMPLATES[tag][template])
    others = sorted(path.name[:3] for path in (MOD / 'history/countries').glob('* - June.txt') if path.name[:3] not in ROLES)
    text += role(' '.join(others), 'infantry', {'infantry': 3}, ['artillery'])
    # The headquarters unit of the base game, unchanged.
    return text + '''jf_hq = {
	role = hq_role
	upgrade_prio = { base = 0 }

	jf_hq_default = {
		upgrade_prio = { base = 0 }
		target_template = {
			support = { hq_support_company = 1 }
			regiments = { infantry = 4 }
		}
	}
}
'''


def outputs():
    return {
        'common/ai_strategy/jf_fronts.txt': fronts(),
        'common/ai_strategy/jf_general.txt': general(),
        'common/ai_templates/jf_templates.txt': templates(),
        'common/defines/jf_ai.lua': '''-- One unit is a regiment, a third of a division of the base game in men and equipment,
-- so the AI has to want more of them. The same numbers as in November Dawn.
NDefines.NAI.WANTED_UNITS_INDUSTRY_FACTOR = 3.2
NDefines.NAI.WANTED_UNITS_MANPOWER_DIVISOR = 10500
NDefines.NAI.WANTED_UNITS_MAX_WANTED_CAP = 1000
NDefines.NAI.WANTED_LAND_PLANES_PER_DIVISION = 5
''',
    }


def write(mod=MOD):
    for name, text in outputs().items():
        path = mod / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
    check(mod)


def check(mod=MOD):
    for name, text in outputs().items():
        assert (mod / name).read_text(encoding='utf-8') == text, f'{name}: run tools/june_ai.py'
        assert text.count('{') == text.count('}'), name
        blocks = re.findall(r'^(\w+) = \{', text, re.M)
        assert len(blocks) == len(set(blocks)), name
    last = {}
    for c in CAMPAIGNS:
        assert c.start <= c.end and c.start > last.get(c.tag, ''), c  # orders of a country never overlap
        assert c.tag in ('GER', 'SOV') or c.start >= june_war.ENTRY[c.tag].isoformat(), c
        last[c.tag] = c.end
    assert min(c.start for c in CAMPAIGNS if c.tag == 'GER' and c.attack == 'yes') == ww2_oob.START.isoformat()
    print('OK: AI,', len(CAMPAIGNS), 'campaigns,', sum(map(len, ROLES.values())), 'kinds of units')


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['write']):
        write()
    elif sys.argv[1:] == ['check']:
        check()
    else:
        raise SystemExit('usage: python tools/june_ai.py [write|check]')

"""The truce that ends the war of June Front: files jf_aa.*

The Soviet Union does not capitulate. The war with Germany ends when the Axis has held the
line Arkhangelsk - Astrakhan for 14 days and Moscow accepts a truce. The regions are then handed
out by data/ww2/june_truce.csv, four German subjects appear and the cities get new names.

Run `python tools/june_truce.py` to write the files, with `check` to check them.
"""
import csv
import math
import re
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / 'june_front'
TABLE = ROOT / 'data/ww2/june_truce.csv'
HEAD = '# Written by tools/june_truce.py\n'

NEEDED = {415: 'Архангельск|Arkhangelsk', 562: 'Астрахань|Astrakhan', 241: 'Москва|Moscow'}
CHOICE = {426: 'Вологда|Vologda', 596: 'Горький|Gorky', 602: 'Казань|Kazan',
          607: 'Куйбышев|Kuibyshev', 565: 'Саратов|Saratov', 560: 'Сталинград|Stalingrad'}
ENOUGH = 4        # how many of CHOICE
DAYS = 14         # the line must be held this long
WAIT = 90         # days until the next offer after a refusal
TRUCE = 365       # days of the pact after the war
RESERVE = [607, 621, 628]   # the capital during the war once Moscow is lost
REAR = [621, 607, 628]      # the capital after the truce, the first one that is Soviet

# Marxstadt is not a city of the map: a province of region 566 gets a point and a name.
MARX = 7363
GDYNIA = 5567

# tag: name in the table, Russian, English, adjectives, colour, capital, garrison by province, leader
COUNTRIES = {
    'JFO': ('Остланд', 'Остланд', 'Ostland', 'Остландск', 'Ostland', (92, 132, 146), 12,
            [4187, 5980, 5439, 3101], 'hinrich_lohse', 'Генрих Лозе', 'Hinrich Lohse'),
    'JFU': ('Украина', 'Украина', 'Ukraine', 'Украинск', 'Ukrainian', (204, 184, 74), 87,
            [8170, 8269, 9738, 8624, 11417, 10074], 'erich_koch', 'Эрих Кох', 'Erich Koch'),
    'JFM': ('Московия', 'Московия', 'Muscovy', 'Московск', 'Muscovite', (128, 104, 146), 241,
            [4897, 2919, 5441, 1461, 4512, 9556, 10863, 7255], 'siegfried_kasche', 'Зигфрид Каше', 'Siegfried Kasche'),
    'JFK': ('Кавказ', 'Кавказ', 'Caucasus', 'Кавказск', 'Caucasian', (64, 128, 104), 587,
            [], 'arno_schickedanz', 'Арно Шикеданц', 'Arno Schickedanz'),
}
CAUCASUS_CAPITALS = [587, 569, 534, 586]
OWNERS = {row[0]: tag for tag, row in COUNTRIES.items()} | {
    'Германия': 'GER', 'Финляндия': 'FIN', 'Румыния': 'ROM', 'СССР': 'SOV'}

# English names of the renamed cities before the truce: the map itself has only Russian ones.
OLD = {
    11: 'Kaunas', 18: 'Leningrad', 24: 'Vyborg', 26: 'Tallinn', 27: 'Narva', 28: 'Tartu', 29: 'Pärnu',
    42: 'Daugavpils', 46: 'Liepāja', 47: 'Ventspils', 48: 'Jelgava', 50: 'Šiauliai', 53: 'Vilnius',
    103: 'Dnepropetrovsk', 105: 'Kirovograd', 109: 'Sevastopol', 110: 'Simferopol', 112: 'Kishinev',
    113: 'Beltsy', 158: 'Lvov', 162: 'Stanislavov', 164: 'Chernovtsy', 241: 'Moscow', 244: 'Kalinin',
    260: 'Stalino', 403: 'Kandalaksha', 407: 'Petrozavodsk', 408: 'Kem', 410: 'Medvezhyegorsk',
    413: 'Olonets', 414: 'Kexholm', 430: 'Krasnogvardeysk', 462: 'Zagorsk', 473: 'Stalinogorsk',
    506: 'Novograd-Volynsky', 514: 'Kotovsk', 525: 'Voroshilovgrad', 560: 'Stalingrad', 565: 'Saratov',
    566: 'Engels', 569: 'Krasnodar', 577: 'Voroshilovsk', 580: 'Ordzhonikidze', 593: 'Leninakan',
    594: 'Kirovabad', 596: 'Gorky', 607: 'Kuibyshev', 10: 'Warsaw', 151: 'Kraków', 76: 'Łódź',
    73: 'Płock', 72: 'Mława', 78: 'Częstochowa', 54: 'Suwałki', 295: 'Ostrołęka', 154: 'Rzeszów',
    83: 'Chełm', 156: 'Jarosław', 144: 'Prague', 145: 'Plzeň', 150: 'Ostrava',
}

TEXT = {
    'jf_aa_no_surrender': ('За Волгой земля есть', 'There Is Land Beyond the Volga'),
    'jf_aa_no_surrender_desc': (
        'Потеря городов ослабляет страну, но не заставляет её сдаться. Война кончится перемирием, только если Ось выйдет на линию Архангельск — Астрахань и удержит её.',
        'Losing cities weakens the country but does not make it surrender. The war ends in a truce only if the Axis reaches the line Arkhangelsk – Astrakhan and holds it.'),
    'jf_aa_moscow_lost': ('Москва потеряна', 'Moscow Lost'),
    'jf_aa_moscow_lost_desc': (
        'Наркоматы вывезены в Куйбышев. Железные дороги, сходившиеся в столице, перерезаны.',
        'The commissariats have moved to Kuibyshev. The railways that met in the capital are cut.'),
    'jf_aa_leningrad_lost': ('Ленинград потерян', 'Leningrad Lost'),
    'jf_aa_leningrad_lost_desc': (
        'Нет больше Кировского и Балтийского заводов, флот лишился главной базы.',
        'The Kirov and Baltic works are gone, and the fleet has lost its main base.'),
    'jf_aa_stalingrad_lost': ('Сталинград потерян', 'Stalingrad Lost'),
    'jf_aa_stalingrad_lost_desc': (
        'Волга перерезана. Нефть Баку идёт в обход, через Каспий и Гурьев.',
        'The Volga is cut. Baku oil has to go around, across the Caspian and through Guryev.'),
    'jf_aa_beyond_urals': ('Сражаться за Уралом', 'Fight On Beyond the Urals'),
    'jf_aa_beyond_urals_desc': (
        'Перемирие отвергнуто. Армия окапывается, но люди устали от войны.',
        'The truce has been rejected. The army digs in, but the people are tired of war.'),
    'jf_aa_line_category': ('Линия Архангельск — Астрахань', 'The Line Arkhangelsk – Astrakhan'),
    'jf_aa_line_category_desc': (
        'Если Ось удержит линию __DAYS__ дней подряд, СССР получит предложение о перемирии.\\n\\n§HНужны все три:§!\\n__NEEDED__\\n\\n§HНужны любые __ENOUGH__ из __CHOICE_COUNT__:§!\\n__CHOICE__\\n\\n[SOV.JfAaStatus]',
        'If the Axis holds the line for __DAYS__ days in a row, the USSR is offered a truce.\\n\\n§HAll three are needed:§!\\n__NEEDED__\\n\\n§HAny __ENOUGH__ of __CHOICE_COUNT__ are needed:§!\\n__CHOICE__\\n\\n[SOV.JfAaStatus]'),
    'JF_AA_AXIS_HOLDS': ('§Rвзят Осью§!', '§Rheld by the Axis§!'),
    'JF_AA_SOVIET_HOLDS': ('§Gдержится§!', '§Gstill holds§!'),
    'JF_AA_STATUS_FREE': ('Линия не взята, отсчёт не идёт.', 'The line is not taken, no days are being counted.'),
    'JF_AA_STATUS_HELD': (
        '§YЛиния взята.§! До предложения о перемирии осталось дней: §Y[?SOV.jf_aa_left|0]§!.',
        '§YThe line is taken.§! Days left until the truce is offered: §Y[?SOV.jf_aa_left|0]§!.'),
    'JF_AA_STATUS_WAIT': (
        'СССР отверг перемирие. Новое предложение возможно через дней: §Y[?SOV.jf_aa_wait|0]§!. Линию нужно держать.',
        'The USSR has rejected the truce. Days until it can be offered again: §Y[?SOV.jf_aa_wait|0]§!. The line must be held.'),
    'JF_AA_STATUS_OFFER': ('СССР решает, принять ли перемирие.', 'The USSR is deciding whether to accept the truce.'),
    'jf_aa_after_category': ('После перемирия', 'After the Truce'),
    'jf_aa_after_category_desc': (
        'Пакт о ненападении истёк. Любая сторона может начать войну снова.',
        'The non-aggression pact has expired. Either side may start the war again.'),
    'jf_aa_revanche': ('Готовить новую войну', 'Prepare a New War'),
    'jf_aa_revanche_desc': (
        'Генштаб достаёт старые карты. Решение даёт повод для войны.',
        'The general staff takes out the old maps. This decision gives a war goal.'),
    'jf_aa.1.t': ('Предложение о перемирии', 'An Offer of Truce'),
    'jf_aa.1.d': (
        'Противник стоит от Белого моря до Каспия. За две недели его не удалось сбросить ни с одного участка линии. Через нейтральное посольство Берлин предлагает прекратить огонь: всё к западу от линии остаётся за Осью, всё к востоку возвращается нам. Пакт о ненападении будет действовать год.',
        'The enemy stands from the White Sea to the Caspian. In two weeks we have not thrown him off any part of the line. Through a neutral embassy Berlin offers to cease fire: everything west of the line stays with the Axis, everything east of it returns to us. A non-aggression pact would last one year.'),
    'jf_aa.1.a': ('Принять перемирие', 'Accept the truce'),
    'jf_aa.1.b': ('Сражаться за Уралом', 'Fight on beyond the Urals'),
    'jf_aa.2.t': ('Перемирие на Востоке', 'Truce in the East'),
    'jf_aa.2.d': (
        'Огонь прекращён от Архангельска до Астрахани. Войска расходятся по свои стороны линии. На занятых землях созданы Остланд, Украина и Московия, а если Ось заняла Кавказ, то и он. Год обе стороны обязуются не нападать друг на друга.',
        'The guns are silent from Arkhangelsk to Astrakhan. The armies withdraw to their own sides of the line. Ostland, Ukraine and Muscovy are set up in the occupied lands, and the Caucasus too if the Axis has taken it. For one year both sides pledge not to attack.'),
    'jf_aa.2.a': ('Надолго ли?', 'For how long?'),
    'jf_aa.3.t': ('Год перемирия истёк', 'A Year of Truce Is Over'),
    'jf_aa.3.d': (
        'Пакт о ненападении больше не действует. Обе стороны вольны начать войну снова: в решениях появился пункт «Готовить новую войну».',
        'The non-aggression pact is no longer in force. Either side is free to start the war again: see "Prepare a New War" among the decisions.'),
    'jf_aa.3.a': ('Держать армию наготове', 'Keep the army ready'),
    'jf_aa_accept_tt': (
        'Война со всеми странами Оси кончается без мирной конференции.\\nРегионы к западу от линии отходят Оси, занятые регионы Кавказа тоже.\\nВсё к востоку от линии возвращается СССР, столица переезжает в тыл.\\nВойска отводятся на свои стороны линии.\\nПакт о ненападении действует __TRUCE__ дней.',
        'The war with all Axis countries ends without a peace conference.\\nRegions west of the line go to the Axis, and so do the occupied regions of the Caucasus.\\nEverything east of the line returns to the USSR, and the capital moves to the rear.\\nTroops withdraw to their own sides of the line.\\nThe non-aggression pact lasts __TRUCE__ days.'),
    'jf_aa_refuse_tt': (
        'Если линия всё ещё будет в руках Оси, предложение повторится через __WAIT__ дней.',
        'If the Axis still holds the line, the offer comes again in __WAIT__ days.'),
}


def rows():
    with TABLE.open(encoding='utf-8-sig') as file:
        return list(csv.DictReader(file, delimiter=';'))


def owners():
    """Every Soviet region of June 1941 and the country that gets it."""
    return {int(row['state_id']): OWNERS[row['owner_after']] for row in rows()
            if row['when'] == 'перемирие' and row['province_id']}


def names(when):
    """(region, province, Russian, English, is it the main city of the region)"""
    result = []
    for row in rows():
        if row['when'] != when or not row['new_name_ru']:
            continue
        province = {'Марксштадт': MARX, 'Гдыня': GDYNIA}.get(row['city']) or int(row['province_id'])
        region = int(row['state_id'] or state_of(GDYNIA))
        result.append((region, province, row['new_name_ru'], row['new_name_en'],
                       bool(row['province_id'])))
    return result


def state_of(province):
    for path in (MOD / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        if str(province) in re.search(r'provinces\s*=\s*\{([^}]+)', body)[1].split():
            return int(re.search(r'\bid\s*=\s*(\d+)', body)[1])
    raise LookupError(province)


def shelters():
    """Where the troops of a region go: the nearest region on their own side, not all to the same one."""
    with (ROOT / 'data/map_ww2/cities.csv').open(encoding='utf-8-sig') as file:
        place = {int(row['id']): (float(row['lon']), float(row['lat'])) for row in csv.DictReader(file, delimiter=';')}

    def distance(a, b):
        (x, y), (u, v) = place[a], place[b]
        return math.hypot((x-u) * math.cos(math.radians((y+v)/2)), y-v)

    owner = owners()
    west = [s for s, tag in owner.items() if tag not in ('SOV', 'JFK')]
    caucasus = [s for s, tag in owner.items() if tag == 'JFK']
    east = [s for s, tag in owner.items() if tag == 'SOV']
    remote = {420, 645}   # Mezen and Fort Shevchenko could not feed an army
    # The first belt behind the line: the regions that lie closest to land that is given up.
    belt = sorted(set(east) - remote, key=lambda s: min(distance(s, w) for w in west))[:14]
    room = {s: math.ceil(len(west + caucasus) / len(belt) * 1.25) for s in belt}
    soviet = {}
    for s in sorted(west + caucasus, key=lambda s: min(distance(s, b) for b in belt)):
        soviet[s] = min((b for b in belt if room[b]), key=lambda b: distance(s, b))
        room[soviet[s]] -= 1
    axis = {s: min(west, key=lambda w: distance(s, w)) for s in east + caucasus}
    return dict(sorted(soviet.items())), dict(sorted(axis.items())), belt


def tabs(text, count):
    return ''.join('\t'*count + line + '\n' if line else '\n' for line in text.strip('\n').split('\n'))


def any_state(states):
    """Trigger: the region in scope is one of these."""
    return 'OR = { ' + ' '.join(f'state = {s}' for s in states) + ' }'


def triggers():
    line = '\n'.join(f'\t{s} = {{ jf_aa_axis_holds = yes }}' for s in NEEDED)
    choice = '\n'.join(f'\t\t{s} = {{ jf_aa_axis_holds = yes }}' for s in CHOICE)
    return HEAD + f'''
# Region in scope. Germany or one of its allies controls it.
jf_aa_axis_holds = {{
	CONTROLLER = {{ jf_aa_is_axis = yes }}
}}

# Country in scope
jf_aa_is_axis = {{
	OR = {{
		tag = GER
		is_in_faction_with = GER
		is_subject_of = GER
	}}
}}

# The first war with Germany, the only one that can end in the truce
jf_aa_war = {{
	NOT = {{ has_global_flag = jf_aa_truce_done }}
	SOV = {{ has_war_with = GER }}
}}

jf_aa_line_taken = {{
{line}
	count_triggers = {{
		amount = {ENOUGH}
{choice}
	}}
}}
'''


def move_capital(states, keep):
    text = ''
    for n, s in enumerate(states):
        word = 'if' if n == 0 else 'else_if'
        text += f'''{word} = {{
	limit = {{ {s} = {{ is_owned_by = SOV is_controlled_by = SOV }} }}
	set_capital = {{ state = {s} remember_old_capital = {keep} }}
}}
'''
    return text


def daily():
    lost = ''
    for city, state in (('moscow', 241), ('leningrad', 18), ('stalingrad', 560)):
        lost += f'''
		if = {{
			limit = {{
				{state} = {{ jf_aa_axis_holds = yes }}
				NOT = {{ has_idea = jf_aa_{city}_lost }}
			}}
			add_ideas = jf_aa_{city}_lost
		}}
		else_if = {{
			limit = {{
				{state} = {{ is_controlled_by = SOV }}
				has_idea = jf_aa_{city}_lost
			}}
			remove_ideas = jf_aa_{city}_lost
		}}'''
    return f'''
# Every day, Soviet scope
jf_aa_daily = {{
	if = {{
		limit = {{ jf_aa_war = yes }}
		if = {{
			limit = {{ NOT = {{ has_idea = jf_aa_no_surrender }} }}
			add_ideas = jf_aa_no_surrender
		}}
{lost.strip(chr(10))}
		# The government leaves a lost capital.
		if = {{
			limit = {{ capital_scope = {{ NOT = {{ is_controlled_by = SOV }} }} }}
{tabs(move_capital(RESERVE, 'no'), 3)}		}}
		if = {{
			limit = {{ check_variable = {{ jf_aa_wait > 0 }} }}
			subtract_from_variable = {{ jf_aa_wait = 1 }}
		}}
		if = {{
			limit = {{ jf_aa_line_taken = yes }}
			if = {{
				limit = {{ check_variable = {{ jf_aa_days < {DAYS} }} }}
				add_to_variable = {{ jf_aa_days = 1 }}
			}}
		}}
		else = {{
			set_variable = {{ jf_aa_days = 0 }}
		}}
		set_variable = {{ jf_aa_left = {DAYS} }}
		subtract_from_variable = {{ jf_aa_left = jf_aa_days }}
		if = {{
			limit = {{
				check_variable = {{ jf_aa_days > {DAYS - 1} }}
				NOT = {{ check_variable = {{ jf_aa_wait > 0 }} }}
				NOT = {{ has_country_flag = jf_aa_offered }}
			}}
			set_country_flag = jf_aa_offered
			country_event = {{ id = jf_aa.1 }}
		}}
	}}
	else = {{
		jf_aa_clear_ideas = yes
	}}
}}

jf_aa_clear_ideas = {{
''' + ''.join(f'''	if = {{
		limit = {{ has_idea = {idea} }}
		remove_ideas = {idea}
	}}
''' for idea in ('jf_aa_no_surrender', 'jf_aa_moscow_lost', 'jf_aa_leningrad_lost', 'jf_aa_stalingrad_lost',
                 'jf_aa_beyond_urals')) + '}\n'


def truce():
    owner = owners()
    soviet, axis, belt = shelters()
    given = {tag: [s for s, t in owner.items() if t == tag] for tag in ('GER', 'FIN', 'ROM', 'JFO', 'JFU', 'JFM')}
    caucasus = [s for s, t in owner.items() if t == 'JFK']
    east = [s for s, t in owner.items() if t == 'SOV']
    text = f'''
# Soviet scope. Runs once.
jf_aa_truce = {{
	if = {{
		limit = {{ jf_aa_war = yes }}
		set_global_flag = jf_aa_truce_done
		every_country = {{
			limit = {{ jf_aa_is_axis = yes }}
			set_country_flag = jf_aa_axis
		}}
		# The Caucasus changes hands only where the Axis stands: look before the peace moves the front.
		jf_aa_mark_caucasus = yes
		every_country = {{
			limit = {{
				has_country_flag = jf_aa_axis
				has_war_with = SOV
			}}
			white_peace = SOV
		}}
		every_country = {{
			limit = {{ is_subject_of = SOV }}
			every_other_country = {{
				limit = {{
					has_country_flag = jf_aa_axis
					has_war_with = PREV
				}}
				white_peace = PREV
			}}
		}}
		jf_aa_hand_over = yes
		jf_aa_subjects = yes
		jf_aa_withdraw = yes
		jf_aa_rename_all = yes
{tabs(move_capital(REAR, 'no'), 2)}		every_country = {{
			limit = {{
				has_country_flag = jf_aa_axis
				NOT = {{ is_subject_of = GER }}
			}}
			SOV = {{ set_truce = {{ target = PREV days = {TRUCE} }} }}
			diplomatic_relation = {{ country = SOV relation = non_aggression_pact active = yes }}
			country_event = {{ id = jf_aa.2 hours = 1 }}
		}}
		jf_aa_clear_ideas = yes
		country_event = {{ id = jf_aa.2 hours = 1 }}
		country_event = {{ id = jf_aa.4 days = {TRUCE} }}
	}}
}}

jf_aa_mark_caucasus = {{
	every_state = {{
		limit = {{
			{any_state(caucasus)}
			jf_aa_axis_holds = yes
		}}
		set_state_flag = jf_aa_taken
	}}
}}

jf_aa_hand_over = {{
'''
    for tag, states in given.items():
        text += f'\t# {tag}\n'
        inner = 'transfer_state_to = ' + tag
        if tag in ('FIN', 'ROM'):   # a country that has fallen or changed sides gets nothing
            text += f'''	if = {{
		limit = {{
			country_exists = {tag}
			{tag} = {{ has_country_flag = jf_aa_axis has_capitulated = no }}
		}}
		every_state = {{
			limit = {{ {any_state(states)} }}
			{inner}
			add_compliance = 25
		}}
	}}
	else = {{
		every_state = {{
			limit = {{ {any_state(states)} }}
			transfer_state_to = GER
			add_compliance = 25
		}}
	}}
'''
        else:
            text += f'''	every_state = {{
		limit = {{ {any_state(states)} }}
		{inner}
		add_compliance = 25
	}}
'''
    text += f'''	# JFK, only what the Axis has taken
	every_state = {{
		limit = {{ {any_state(caucasus)} has_state_flag = jf_aa_taken }}
		transfer_state_to = JFK
		add_compliance = 25
	}}
	# Everything beyond the line returns
	every_state = {{
		limit = {{
			OR = {{
				{any_state(east)}
				AND = {{ {any_state(caucasus)} NOT = {{ has_state_flag = jf_aa_taken }} }}
			}}
		}}
		transfer_state_to = SOV
	}}
	# Land of the Axis that the Red Army had entered
	every_state = {{
		limit = {{
			is_controlled_by = SOV
			NOT = {{ is_owned_by = SOV }}
		}}
		OWNER = {{ transfer_state = PREV }}
	}}
}}

# Troops walk home at once: a region is emptied into the nearest one of their own side.
jf_aa_withdraw = {{
'''
    for s, target in soviet.items():
        text += (f'\tif = {{ limit = {{ NOT = {{ {s} = {{ is_owned_by = SOV }} }} }} {s} = {{ teleport_armies = '
                 f'{{ limit = {{ jf_aa_is_soviet = yes }} to_state = {target} }} }} }}\n')
    text += f'''	every_state = {{
		limit = {{ OWNER = {{ has_country_flag = jf_aa_axis }} }}
		teleport_armies = {{ limit = {{ jf_aa_is_soviet = yes }} to_state = {belt[0]} }}
	}}
'''
    for s, target in axis.items():
        text += (f'\tif = {{ limit = {{ {s} = {{ is_owned_by = SOV }} }} {s} = {{ teleport_armies = '
                 f'{{ limit = {{ has_country_flag = jf_aa_axis }} to_state = {target} }} }} }}\n')
    text += '}\n'
    return text


def subjects():
    text = '\njf_aa_subjects = {\n'
    for tag in COUNTRIES:
        text += f'''	if = {{
		limit = {{ country_exists = {tag} }}
		{tag} = {{ jf_aa_found_{tag} = yes }}
	}}
'''
    text += '''}

# Country in scope: a German subject with a small garrison
jf_aa_found = {
	set_politics = { ruling_party = fascism elections_allowed = no }
	set_popularities = { fascism = 100 }
	add_stability = 0.4
	add_war_support = 0.3
	inherit_technology = GER
	add_manpower = 50000
	add_equipment_to_stockpile = { type = infantry_equipment amount = 5000 producer = GER }
	add_equipment_to_stockpile = { type = support_equipment amount = 300 producer = GER }
	division_template = {
		name = "Sicherungs-Regiment"
		regiments = {
			infantry = { x = 0 y = 0 }
			infantry = { x = 0 y = 1 }
			infantry = { x = 0 y = 2 }
		}
	}
	GER = {
		if = {
			limit = { has_dlc = "Death or Dishonor" }
			set_autonomy = { target = PREV autonomy_state = autonomy_reichskommissariat }
		}
		else = {
			set_autonomy = { target = PREV autonomy_state = autonomy_puppet }
		}
		if = {
			limit = {
				is_faction_leader = yes
				PREV = { is_in_faction = no }
			}
			add_to_faction = PREV
		}
	}
}
'''
    for tag, (*_, capital, garrison, leader, _, _) in COUNTRIES.items():
        text += f'\njf_aa_found_{tag} = {{\n\tjf_aa_found = yes\n'
        if tag == 'JFK':
            for n, s in enumerate(CAUCASUS_CAPITALS):
                text += (f'\t{"if" if n == 0 else "else_if"} = {{ limit = {{ {s} = {{ is_owned_by = JFK }} }} '
                         f'set_capital = {{ state = {s} remember_old_capital = no }} }}\n')
            text += '\telse = { random_owned_state = { JFK = { set_capital = { state = PREV remember_old_capital = no } } } }\n'
        else:
            text += f'\tset_capital = {{ state = {capital} remember_old_capital = no }}\n'
        text += f'''	create_country_leader = {{
		name = jf_aa_{leader}
		picture = "GFX_portrait_GER_{leader}"
		expire = "1965.1.1"
		ideology = nazism
		traits = {{ }}
	}}
'''
        units = [(f'prioritize_location = {p}', 1) for p in garrison] or [('', 4)]
        number = 0
        text += '\tcapital_scope = {\n'
        for place, count in units:
            for _ in range(count):
                number += 1
                text += (f'\t\tcreate_unit = {{ division = "name = \\"Sicherungs-Regiment {number} ({COUNTRIES[tag][2]})\\" '
                         f'division_template = \\"Sicherungs-Regiment\\" start_experience_factor = 0.2 '
                         f'start_equipment_factor = 0.9 start_manpower_factor = 1.0" owner = {tag} {place} count = 1 }}\n'
                         .replace('  count', ' count'))
        text += '\t}\n}\n'
    return text


def renaming():
    after, start = names('перемирие'), names('старт')
    text = '\n# Region in scope\n'
    for effect, change in (('new', lambda s, p, main: (f'set_state_name = JF_AA_NAME_{p} ' if main else '')
                            + f'set_province_name = {{ id = {p} name = JF_AA_NAME_{p} }}'),
                           ('old', lambda s, p, main: ('reset_state_name = yes ' if main else '') + f'reset_province_name = {p}')):
        text += f'jf_aa_{effect}_name = {{\n'
        for s, p, _, _, main in after + start:
            text += f'\tif = {{ limit = {{ state = {s} }} {change(s, p, main)} }}\n'
        text += '}\n\n'
    regions = list(dict.fromkeys(s for s, *_ in after))
    text += f'''# The names change together with the owner.
jf_aa_rename_all = {{
	every_state = {{
		limit = {{
			{any_state(regions)}
			NOT = {{ is_owned_by = SOV }}
		}}
		jf_aa_new_name = yes
	}}
}}

# Cities that were German before the war begin the game with German names.
jf_aa_start = {{
	set_victory_points = {{ province = {MARX} value = 1 }}
	every_state = {{
		limit = {{ {any_state(dict.fromkeys(s for s, *_ in start))} }}
		jf_aa_new_name = yes
	}}
}}

# Region in scope. Moscow gives a city its Soviet name back, the Axis takes it away again.
jf_aa_control_changed = {{
	if = {{
		limit = {{
			OR = {{
				{any_state(dict.fromkeys(s for s, *_ in start))}
				AND = {{ has_global_flag = jf_aa_truce_done {any_state(regions)} }}
			}}
		}}
		if = {{
			limit = {{ is_controlled_by = SOV }}
			jf_aa_old_name = yes
		}}
		else_if = {{
			limit = {{
				jf_aa_axis_holds = yes
				NOT = {{ is_owned_by = SOV }}
			}}
			jf_aa_new_name = yes
		}}
	}}
}}
'''
    return text


def ideas():
    def idea(name, picture, modifiers):
        body = ''.join(f'\t\t\t\t{key} = {value}\n' for key, value in modifiers.items())
        return f'''		{name} = {{
			picture = {picture}
			allowed = {{ always = no }}
			removal_cost = -1
			modifier = {{
{body}			}}
		}}
'''
    return HEAD + 'ideas = {\n\tcountry = {\n' + ''.join([
        # The usual limit is 80% of the victory points. The second line lifts the ceiling of the first.
        idea('jf_aa_no_surrender', 'generic_wall_line', {'surrender_limit': '2.0', 'max_surrender_limit_offset': '2.0'}),
        idea('jf_aa_moscow_lost', 'generic_disjointed_gov', {
            'stability_factor': '-0.10', 'war_support_factor': '-0.05', 'political_power_factor': '-0.20',
            'supply_consumption_factor': '0.10'}),
        idea('jf_aa_leningrad_lost', 'generic_sea_focused_navy', {
            'war_support_factor': '-0.05', 'industrial_capacity_factory': '-0.05', 'industrial_capacity_dockyard': '-0.25'}),
        idea('jf_aa_stalingrad_lost', 'generic_morale_bonus', {
            'war_support_factor': '-0.05', 'fuel_gain_factor': '-0.25', 'army_morale_factor': '-0.10'}),
        idea('jf_aa_beyond_urals', 'generic_fortify_the_borders', {
            'army_core_defence_factor': '0.15', 'dig_in_speed_factor': '0.25', 'war_support_factor': '-0.15'}),
    ]) + '\t}\n}\n'


def events():
    def event(number, picture, options, extra=''):
        return f'''
country_event = {{
	id = jf_aa.{number}
	title = jf_aa.{number}.t
	desc = jf_aa.{number}.d
	picture = GFX_report_event_{picture}
	is_triggered_only = yes
{extra}{options}}}
'''
    return HEAD + 'add_namespace = jf_aa\n' + event(1, 'generic_sign_treaty2', f'''	option = {{
		name = jf_aa.1.a
		ai_chance = {{ factor = 97 }}
		custom_effect_tooltip = jf_aa_accept_tt
		hidden_effect = {{
			clr_country_flag = jf_aa_offered
			jf_aa_truce = yes
		}}
	}}
	option = {{
		name = jf_aa.1.b
		ai_chance = {{ factor = 3 }}
		custom_effect_tooltip = jf_aa_refuse_tt
		hidden_effect = {{
			clr_country_flag = jf_aa_offered
			set_variable = {{ jf_aa_wait = {WAIT} }}
		}}
		add_timed_idea = {{ idea = jf_aa_beyond_urals days = {WAIT} }}
	}}
''') + event(2, 'soviet_german_soldier_handshake', '	option = { name = jf_aa.2.a }\n') + event(
        3, 'generic_army', '	option = { name = jf_aa.3.a }\n') + '''
# The pact expires
country_event = {
	id = jf_aa.4
	hidden = yes
	is_triggered_only = yes
	immediate = {
		set_global_flag = jf_aa_truce_over
		every_country = {
			limit = { has_non_aggression_pact_with = SOV has_country_flag = jf_aa_axis }
			diplomatic_relation = { country = SOV relation = non_aggression_pact active = no }
		}
		country_event = { id = jf_aa.3 }
		if = {
			limit = { country_exists = GER }
			GER = { country_event = { id = jf_aa.3 } }
		}
	}
}
'''


def categories():
    tags = 'SOV GER ROM FIN HUN ITA SLO'.split()
    return HEAD + f'''
jf_aa_line_category = {{
	priority = 200
	icon = GFX_decision_category_generic_crisis
	visible_when_empty = yes
	allowed = {{ OR = {{ {' '.join('original_tag = ' + tag for tag in tags)} }} }}
	visible = {{
		jf_aa_war = yes
		OR = {{ tag = SOV has_war_with = SOV }}
	}}
}}

jf_aa_after_category = {{
	priority = 200
	icon = GFX_decision_category_generic_crisis
	allowed = {{ OR = {{ original_tag = SOV original_tag = GER }} }}
	visible = {{ has_global_flag = jf_aa_truce_over }}
}}
'''


def decisions():
    text = HEAD + '\njf_aa_after_category = {\n'
    # One decision for each side, so that the war goal has a fixed target.
    for tag, enemy in (('SOV', 'GER'), ('GER', 'SOV')):
        text += f'''	jf_aa_revanche_{tag} = {{
		name = jf_aa_revanche
		desc = jf_aa_revanche_desc
		icon = generic_prepare_civil_war
		allowed = {{ original_tag = {tag} }}
		visible = {{
			has_global_flag = jf_aa_truce_over
			country_exists = {enemy}
			NOT = {{ has_war_with = {enemy} }}
			NOT = {{ has_wargoal_against = {enemy} }}
		}}
		available = {{ is_subject = no }}
		cost = 50
		days_re_enable = 180
		complete_effect = {{
			create_wargoal = {{ type = annex_everything target = {enemy} }}
		}}
		ai_will_do = {{
			factor = 0
			modifier = {{ add = 1 strength_ratio = {{ tag = {enemy} ratio > 1.2 }} }}
		}}
	}}
'''
    return text + '}\n'


def scripted_localisation():
    text = HEAD
    for s in [*NEEDED, *CHOICE]:
        text += f'''
defined_text = {{
	name = JfAa{s}
	text = {{ trigger = {{ {s} = {{ jf_aa_axis_holds = yes }} }} localization_key = JF_AA_AXIS_HOLDS }}
	text = {{ localization_key = JF_AA_SOVIET_HOLDS }}
}}
'''
    return text + '''
defined_text = {
	name = JfAaStatus
	text = { trigger = { has_country_flag = jf_aa_offered } localization_key = JF_AA_STATUS_OFFER }
	text = { trigger = { check_variable = { jf_aa_wait > 0 } } localization_key = JF_AA_STATUS_WAIT }
	text = { trigger = { check_variable = { jf_aa_days > 0 } } localization_key = JF_AA_STATUS_HELD }
	text = { localization_key = JF_AA_STATUS_FREE }
}
'''


def on_actions():
    return HEAD + '''on_actions = {
	on_startup = {
		effect = {
			if = {
				limit = { NOT = { has_global_flag = jf_aa_started } }
				set_global_flag = jf_aa_started
				jf_aa_start = yes
			}
		}
	}
	on_daily_SOV = {
		effect = {
			jf_aa_daily = yes
		}
	}
	# ROOT is the new controller, FROM.FROM the region
	on_state_control_changed = {
		effect = {
			FROM.FROM = { jf_aa_control_changed = yes }
		}
	}
}
'''


def localisation(language):
    number = ('russian', 'english').index(language)
    lines = {}
    for key, pair in TEXT.items():
        text = pair[number]
        for mark, cities in (('__NEEDED__', NEEDED), ('__CHOICE__', CHOICE)):
            text = text.replace(mark, '\\n'.join(f'{name.split("|")[number]}: [SOV.JfAa{s}]' for s, name in cities.items()))
        for mark, value in (('__DAYS__', DAYS), ('__ENOUGH__', ENOUGH), ('__CHOICE_COUNT__', len(CHOICE)),
                            ('__TRUCE__', TRUCE), ('__WAIT__', WAIT)):
            text = text.replace(mark, str(value))
        lines[key] = text
    for tag, (_, ru, en, ru_adj, en_adj, _, _, _, leader, ru_leader, en_leader) in COUNTRIES.items():
        for policy in ('', '_fascism'):
            lines[tag + policy] = (ru, en)[number]
            lines[tag + policy + '_DEF'] = (ru, 'the ' + en if tag == 'JFK' else en)[number]
            lines[tag + policy + '_ADJ'] = (ru_adj, en_adj)[number]
        lines[f'jf_aa_{leader}'] = (ru_leader, en_leader)[number]
    for s, p, ru, en, main in names('перемирие') + names('старт'):
        lines[f'JF_AA_NAME_{p}'] = (ru, en)[number]
    lines[f'VICTORY_POINTS_{MARX}'] = ('Марксштадт', 'Marxstadt')[number]
    if language == 'english':
        for s, p, _, _, main in names('перемирие') + names('старт'):
            if main:
                lines[f'ND_DISTRICT_{s}'] = lines[f'VICTORY_POINTS_{p}'] = OLD[s]
        lines[f'VICTORY_POINTS_{GDYNIA}'] = 'Gdynia'
    return f'\ufeffl_{language}:\n' + ''.join(f' {key}: "{line}"\n' for key, line in lines.items())


def outputs():
    files = {
        'common/scripted_triggers/jf_aa.txt': triggers() + '''
# Country in scope
jf_aa_is_soviet = {
	OR = {
		tag = SOV
		is_subject_of = SOV
	}
}
''',
        'common/scripted_effects/jf_aa.txt': HEAD + daily() + truce() + subjects() + renaming(),
        'common/scripted_localisation/jf_aa.txt': scripted_localisation(),
        'common/ideas/jf_aa.txt': ideas(),
        'common/on_actions/jf_aa.txt': on_actions(),
        'common/decisions/jf_aa.txt': decisions(),
        'common/decisions/categories/jf_aa.txt': categories(),
        'common/country_tags/jf_aa.txt': HEAD + ''.join(
            f'{tag} = "countries/jf_aa_{row[2]}.txt"\n' for tag, row in COUNTRIES.items()),
        'events/jf_aa.txt': events(),
    }
    for tag, row in COUNTRIES.items():
        files[f'common/countries/jf_aa_{row[2]}.txt'] = HEAD + (
            'graphical_culture = eastern_european_gfx\ngraphical_culture_2d = eastern_european_2d\n'
            f'color = {{ {row[5][0]} {row[5][1]} {row[5][2]} }}\n')
    for language in ('russian', 'english'):
        files[f'localisation/{language}/replace/jf_aa_l_{language}.yml'] = localisation(language)
    return files


def flag(tag, width, height):
    """A black and white bar at the staff marks a German subject, the rest are plain stripes."""
    white, black = (236, 234, 226), (28, 28, 30)
    stripes = {
        'JFO': [(70, 112, 134), white, (70, 112, 134)],
        'JFU': [(58, 104, 160), (222, 188, 64)],
        'JFM': [white, (116, 84, 134), (150, 52, 52)],
        'JFK': [(52, 116, 92), white, (52, 116, 92), white, (52, 116, 92)],
    }[tag]
    bar, edge = round(width*.24), max(1, round(width*.03))
    data = b''
    for y in reversed(range(height)):   # rows run from the bottom
        colour = stripes[y*len(stripes)//height]
        line = [black]*bar + [white]*edge + [colour]*(width-bar-edge)
        data += b''.join(bytes((b, g, r, 255)) for r, g, b in line)
    return struct.pack('<BBBHHBHHHHBB', 0, 0, 2, 0, 0, 0, 0, 0, width, height, 32, 8) + data


def flags():
    return {f'gfx/flags/{folder}{tag}.tga': flag(tag, *size) for tag in COUNTRIES
            for folder, size in (('', (82, 52)), ('medium/', (41, 26)), ('small/', (10, 7)))}


def write():
    for name, body in {**outputs(), **flags()}.items():
        path = MOD / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(body if isinstance(body, bytes) else body.encode('utf-8'))
    check()


def check():
    files = outputs()
    for name, body in {**files, **flags()}.items():
        data = body if isinstance(body, bytes) else body.encode('utf-8')
        assert (MOD / name).read_bytes() == data, f'{name}: run tools/june_truce.py'
        if name.endswith('.txt'):
            assert body.count('{') == body.count('}'), name
    # The table covers exactly the Soviet regions of the start, and its provinces are on the map.
    owner, history = owners(), {}
    for path in (MOD / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        history[int(re.search(r'\bid\s*=\s*(\d+)', body)[1])] = body
    assert set(owner) == {s for s, body in history.items() if re.search(r'owner\s*=\s*SOV\b', body)}
    for row in rows():
        if row['province_id']:
            assert re.search(r'victory_points\s*=\s*\{\s*%s\s' % row['province_id'], history[int(row['state_id'])]), row
    for s, p, *_ in names('перемирие') + names('старт'):
        assert str(p) in re.search(r'provinces\s*=\s*\{([^}]+)', history[s])[1].split(), (s, p)
    # Every region gives its troops a refuge on the right side.
    soviet, axis, _ = shelters()
    assert all(owner[t] == 'SOV' for t in soviet.values()) and all(owner[t] not in ('SOV', 'JFK') for t in axis.values())
    assert set(soviet) | set(axis) == set(owner)
    for tag, row in COUNTRIES.items():
        for p in row[7]:
            assert any(owner.get(s) == tag and str(p) in re.search(r'provinces\s*=\s*\{([^}]+)', history[s])[1].split()
                       for s in owner), (tag, p)
        assert owner[row[6]] == tag
    # Every key that the script uses is written in both languages.
    script = ''.join(body for name, body in files.items() if name.endswith('.txt'))
    loc = {lang: set(re.findall(r'(?m)^ (\S+): "', files[f'localisation/{lang}/replace/jf_aa_l_{lang}.yml']))
           for lang in ('russian', 'english')}
    keys = set(re.findall(r'JF_AA_[A-Z_0-9]+|jf_aa\.\d\.\w|jf_aa_\w+_tt', script)) | set(re.findall(r'(?m)^\t\t(jf_aa_\w+) = \{', files['common/ideas/jf_aa.txt']))
    for lang in loc:
        assert keys <= loc[lang], (lang, keys - loc[lang])
        body = files[f'localisation/{lang}/replace/jf_aa_l_{lang}.yml']
        assert '__' not in body and len(re.findall(r'(?m)^ \S+:', body)) == len(loc[lang]), lang
    # Effects and triggers are defined once and all of them exist.
    defined = re.findall(r'(?m)^(jf_aa_\w+) = \{', files['common/scripted_effects/jf_aa.txt'] + files['common/scripted_triggers/jf_aa.txt'])
    assert len(defined) == len(set(defined))
    assert set(re.findall(r'(jf_aa_\w+) = yes', script)) <= set(defined)
    print(f'OK: {len(owner)} regions, {len(names("перемирие"))} names after the truce, '
          f'{len(names("старт"))} from the start, {len(COUNTRIES)} subjects')


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['write']):
        write()
    elif sys.argv[1:] == ['check']:
        check()
    else:
        raise SystemExit('usage: python tools/june_truce.py [write|check]')

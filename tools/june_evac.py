"""Evacuation of Soviet plants to the east for the separate mod june_front.

On 24 June 1941 the Council for Evacuation opens a category of decisions. A decision takes every
military and civilian factory out of a city at once, a train carries them for 21 days, and most of
them are assembled in the rear 60 days later. The plants of a city can also be blown up.

Run `python tools/june_evac.py` to write the files, with `check` to check them. Run it again after a
new map or a change in data/map_ww2/economy.csv. `python tools/check_evac.py` plays the scripts.
"""
import csv
import re
import struct
import sys
from collections import namedtuple
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / 'june_front'
MEDIA = ROOT / 'data/ww2/evacuation'
HEAD = '# Written by tools/june_evac.py\n'

TRAVEL, ASSEMBLY = 21, 60  # days
TRAINS = 3
PRICE = 5            # political power for one plant that stood in the city on 22 June
DEMOLITION = 5       # political power
SUPPLY = 0.05        # supply consumption for one train on the way
TROPHY = 10          # political power for Germany
LAST = '1943.1.1'

# Forms of the Russian names: from the city, in the rear city; then the English ones.
City = namedtuple('City', 'state to ru ru_from en')
CITIES = [  # the order in which the AI saves them; the cities after Leningrad are equal
    City(245, 622, 'Харьков', 'Харькова', 'Kharkov'),
    City(103, 631, 'Днепропетровск', 'Днепропетровска', 'Dnepropetrovsk'),
    City(517, 631, 'Запорожье', 'Запорожья', 'Zaporozhye'),
    City(91, 621, 'Киев', 'Киева', 'Kiev'),
    City(18, 628, 'Ленинград', 'Ленинграда', 'Leningrad'),
    City(241, 602, 'Москва', 'Москвы', 'Moscow'),
    City(260, 617, 'Сталино', 'Сталино', 'Stalino'),
    City(21, 607, 'Брянск', 'Брянска', 'Bryansk'),
    City(59, 607, 'Минск', 'Минска', 'Minsk'),
    City(20, 607, 'Смоленск', 'Смоленска', 'Smolensk'),
]
RANKED = 5
REAR = {  # in the order in which they replace a lost region
    621: ('Свердловске', 'Sverdlovsk'), 628: ('Челябинске', 'Chelyabinsk'),
    622: ('Нижнем Тагиле', 'Nizhny Tagil'), 617: ('Молотове', 'Molotov'),
    631: ('Магнитогорске', 'Magnitogorsk'), 607: ('Куйбышеве', 'Kuibyshev'), 602: ('Казани', 'Kazan'),
}
MOSCOW, GATES = 241, (39, 244)  # Vyazma, Kalinin

TEXT = {
    'russian': {
        'jf_evac_category': 'Эвакуация промышленности',
        'jf_evac_category_desc': 'Эшелонов в пути: §Y[?jf_evac_trains|0]§! из §Y%d§!. Верфи, шахты и нефтепромыслы вывезти нельзя. Новые эшелоны отправляются до конца 1942 года.' % TRAINS,
        'jf_evac_free_train': 'В пути меньше §Y%d§! эшелонов' % TRAINS,
        'jf_evac_linked': 'Город не в окружении',
        'jf_evac_plants': 'В городе есть заводы или фабрики',
        'jf_evac_threat': 'Враг занял соседний регион или окружил город',
        'jf_evac_gates': 'Враг занял Вязьму или Калинин',
        'jf_evac_blow_tt': 'Все заводы и фабрики города будут §Rразрушены§!. Верфи уцелеют. Врагу достанутся повреждённые постройки, вывезти их уже не получится.',
        'jf_evac_open_tt': 'Откроются решения §YЭвакуация промышленности§!.',
        'jf_evac.1.t': 'Совет по эвакуации',
        'jf_evac.1.d': 'Фронт откатывается на восток, и под угрозой оказались заводы, которые делают для армии танки, орудия и снаряды. 24 июня ЦК партии и правительство создали Совет по эвакуации. Ему предстоит решать, какие предприятия грузить первыми, где взять вагоны и куда их отправить.\\n\\nСтанки ставят на платформы вместе с рабочими и их семьями. Пока цеха едут на Урал и Волгу, они ничего не дают фронту, а эшелоны занимают пути, по которым идёт снабжение. Но всё, что останется в городе, достанется врагу.',
        'jf_evac.1.a': 'Вывезти всё, что можно успеть',
        'jf_evac.trophy.t': 'Советские заводы захвачены',
        'jf_evac.trophy.a': 'Пусть работают на нас',
    },
    'english': {
        'jf_evac_category': 'Evacuation of Industry',
        'jf_evac_category_desc': 'Trains on the way: §Y[?jf_evac_trains|0]§! of §Y%d§!. Dockyards, mines and oil fields can not be moved. New trains leave until the end of 1942.' % TRAINS,
        'jf_evac_free_train': 'Fewer than §Y%d§! trains are on the way' % TRAINS,
        'jf_evac_linked': 'The city is not encircled',
        'jf_evac_plants': 'The city has military or civilian factories',
        'jf_evac_threat': 'The enemy has taken a neighbouring region or encircled the city',
        'jf_evac_gates': 'The enemy has taken Vyazma or Kalinin',
        'jf_evac_blow_tt': 'All military and civilian factories of the city will be §Rwrecked§!. Dockyards survive. The enemy will find damaged buildings, and they can no longer be evacuated.',
        'jf_evac_open_tt': 'Unlocks the decisions §YEvacuation of Industry§!.',
        'jf_evac.1.t': 'The Council for Evacuation',
        'jf_evac.1.d': 'The front is rolling east, and the plants that make tanks, guns and shells for the army are in danger. On 24 June the Party and the government set up a Council for Evacuation. It has to decide which plants are loaded first, where to find the wagons and where to send them.\\n\\nMachine tools go onto flatcars together with the workers and their families. While the shops travel to the Urals and the Volga they give nothing to the front, and the trains fill the lines that carry supplies. But whatever stays in the city will fall to the enemy.',
        'jf_evac.1.a': 'Move everything we can in time',
        'jf_evac.trophy.t': 'Soviet Plants Captured',
        'jf_evac.trophy.a': 'Let them work for us',
    },
}


def texts(language):
    lines = dict(TEXT[language])
    for c in CITIES:
        s, days = c.state, TRAVEL + ASSEMBLY
        if language == 'russian':
            rear = REAR[c.to][0]
            lines |= {
                f'jf_evac_move_{s}': f'{c.ru}: вывезти заводы',
                f'jf_evac_move_{s}_desc': f'Погрузить станки из {c.ru_from} в эшелоны и заново собрать цеха в {rear}.',
                f'jf_evac_move_{s}_tt': f'Уедет предприятий: §Y[?jf_evac_send_{s}|0]§!. Город сразу останется без них.\\n'
                    f'Заработает в {rear}: §G[?jf_evac_save_{s}|0]§! через §Y{days}§! день: {TRAVEL} день в пути и {ASSEMBLY} дней на монтаж.\\n'
                    'Если город падёт, пока эшелон в пути, спасётся только половина.',
                f'jf_evac_blow_{s}': f'{c.ru}: взорвать на месте',
                f'jf_evac_blow_{s}_desc': f'Сапёры заложат заряды в цехах {c.ru_from}. Советский Союз не получит ничего, враг получит развалины.',
                f'jf_evac_build_{s}': f'Монтаж цехов из {c.ru_from}',
                f'jf_evac_build_{s}_desc': f'Предприятия собирают в {rear}. Если город потерян, их примет другой тыловой регион.',
                f'jf_evac_build_{s}_tt': f'Заработает в {rear}: военных заводов §G[?jf_evac_arms_{s}|0]§!, фабрик §G[?jf_evac_civ_{s}|0]§!.',
                f'jf_evac.trophy.{s}': f'{c.ru} занят, и вывезти оборудование русские не успели. В цехах стоят станки, на складах лежат металл и заготовки. Трофейные команды уже составляют описи.',
            }
        else:
            rear = REAR[c.to][1]
            lines |= {
                f'jf_evac_move_{s}': f'{c.en}: Evacuate the Plants',
                f'jf_evac_move_{s}_desc': f'Load the machine tools of {c.en} onto trains and assemble the shops again in {rear}.',
                f'jf_evac_move_{s}_tt': f'Factories to leave: §Y[?jf_evac_send_{s}|0]§!. The city loses them at once.\\n'
                    f'Factories to start work in {rear}: §G[?jf_evac_save_{s}|0]§! in §Y{days}§! days: {TRAVEL} on the way and {ASSEMBLY} for assembly.\\n'
                    'If the city falls while the train is on the way, only half of them are saved.',
                f'jf_evac_blow_{s}': f'{c.en}: Blow Up the Plants',
                f'jf_evac_blow_{s}_desc': f'Sappers will mine the shops of {c.en}. The Soviet Union gets nothing, the enemy gets ruins.',
                f'jf_evac_build_{s}': f'Assembly of the Shops from {c.en}',
                f'jf_evac_build_{s}_desc': f'The plants are being assembled in {rear}. If that city is lost, another region in the rear will take them.',
                f'jf_evac_build_{s}_tt': f'To start work in {rear}: §G[?jf_evac_arms_{s}|0]§! military and §G[?jf_evac_civ_{s}|0]§! civilian factories.',
                f'jf_evac.trophy.{s}': f'{c.en} has fallen, and the Russians had no time to move the equipment. The machine tools are still in the shops, metal and blanks lie in the stores. Salvage teams are already making their lists.',
            }
    if language == 'russian':  # neuter and feminine names
        lines['jf_evac.trophy.241'] = lines['jf_evac.trophy.241'].replace('Москва занят,', 'Москва занята,')
        for s in (517, 260):
            lines[f'jf_evac.trophy.{s}'] = lines[f'jf_evac.trophy.{s}'].replace(' занят,', ' занято,')
    return lines


def plants():
    """Military and civilian factories of every city on 22 June."""
    with (ROOT / 'data/map_ww2/economy.csv').open(encoding='utf-8-sig', newline='') as file:
        return {int(row['state_id']): int(row['arms_factory']) + int(row['industrial_complex'])
                for row in csv.DictReader(file, delimiter=';')}


def owners(mod=MOD):
    """Region of every land province."""
    result = {}
    for path in (mod / 'history/states').glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        index = int(re.search(r'\bid\s*=\s*(\d+)', body)[1])
        result |= {int(p): index for p in re.search(r'provinces\s*=\s*\{([^}]+)', body)[1].split()}
    return result


def contacts(mod=MOD):
    """Pairs of neighbouring provinces. The first number of a pair is the smaller one."""
    colours = np.zeros(2**24, 'uint32')
    for line in (mod / 'map/definition.csv').read_text().splitlines():
        index, r, g, b = map(int, line.split(';')[:4])
        colours[r*65536 + g*256 + b] = index
    with Image.open(mod / 'map/provinces.bmp') as image:
        rgb = np.asarray(image.convert('RGB')).astype('uint32')
    grid = colours[rgb[..., 0]*65536 + rgb[..., 1]*256 + rgb[..., 2]]
    found = set()
    for a, b in ((grid[:, 1:], grid[:, :-1]), (grid[1:], grid[:-1])):
        edge = a != b
        low, high = np.minimum(a[edge], b[edge]).astype('int64'), np.maximum(a[edge], b[edge])
        found |= {divmod(int(code), 65536) for code in np.unique(low*65536 + high)}
    return found


def rings(mod=MOD):
    """For every city: neighbouring region -> its provinces that touch the region of the city."""
    region, result = owners(mod), {c.state: {} for c in CITIES}
    for pair in contacts(mod):
        for inside, outside in (pair, pair[::-1]):
            a, b = region.get(inside), region.get(outside)
            if a in result and b and a != b:
                result[a].setdefault(b, set()).add(outside)
    return result


def triggers():
    text = HEAD + '''
# In a region: there is room for one more plant.
jf_evac_room_arms = {
	is_owned_by = SOV
	is_controlled_by = SOV
	arms_factory < 20
	free_building_slots = { building = arms_factory size > 0 include_locked = yes }
}
jf_evac_room_civ = {
	is_owned_by = SOV
	is_controlled_by = SOV
	industrial_complex < 20
	free_building_slots = { building = industrial_complex size > 0 include_locked = yes }
}

# Everything below: in the scope of the Soviet Union.
jf_evac_works = {
	has_country_flag = jf_evac_open
	date < %s
	has_war_with = GER
}
jf_evac_busy = {
	OR = {
%s	}
}
''' % (LAST, ''.join(f'\t\thas_country_flag = jf_evac_{kind}_{c.state}\n' for c in CITIES for kind in ('train', 'build')))
    around = rings()
    for c in CITIES:
        s = c.state
        links = ''.join(
            f'\t\tAND = {{\n\t\t\t{region} = {{ has_state_flag = jf_evac_link }}\n\t\t\tOR = {{\n'
            + ''.join(f'\t\t\t\tcontrols_province = {p}\n' for p in sorted(provinces)) + '\t\t\t}\n\t\t}\n'
            for region, provinces in sorted(around[s].items()))
        gate = '\tjf_evac_gates_taken = yes\n' if s == MOSCOW else ''
        text += f'''
# {c.en}
jf_evac_plants_{s} = {{
	{s} = {{
		OR = {{
			arms_factory > 0
			industrial_complex > 0
		}}
	}}
}}
jf_evac_threat_{s} = {{
	{s} = {{
		any_neighbor_state = {{ CONTROLLER = {{ has_war_with = SOV }} }}
	}}
}}
# A road leads from the city to a region that is connected with the rear.
jf_evac_road_{s} = {{
	OR = {{
{links}	}}
}}
jf_evac_ready_{s} = {{
	controls_state = {s}
	owns_state = {s}
	NOT = {{ has_country_flag = jf_evac_done_{s} }}
	NOT = {{ has_country_flag = jf_evac_cut_{s} }}
	jf_evac_plants_{s} = yes
	jf_evac_threat_{s} = yes
{gate}}}
'''
    text += '''
jf_evac_gates_taken = {
	OR = {
%s	}
}
''' % ''.join(f'\t\t{gate} = {{ CONTROLLER = {{ has_war_with = SOV }} }}\n' for gate in GATES)
    return text


def chain(branches):
    """if / else_if from pairs (condition, effect)."""
    return ''.join(f'{"else_if" if i else "if"} = {{ limit = {{ {condition} }} {effect} }}\n'
                   for i, (condition, effect) in enumerate(branches))


def indent(text, depth):
    return ''.join('\t'*depth + line + '\n' for line in text.splitlines())


def effects():
    text = HEAD + '''
# In a region: one more plant and a place for it.
jf_evac_add_arms = {
	add_extra_state_shared_building_slots = 1
	add_building_construction = { type = arms_factory level = 1 instant_build = yes }
}
jf_evac_add_civ = {
	add_extra_state_shared_building_slots = 1
	add_building_construction = { type = industrial_complex level = 1 instant_build = yes }
}
jf_evac_wreck = {
	damage_building = { type = arms_factory damage = 20 repair_speed_modifier = -0.5 }
	damage_building = { type = industrial_complex damage = 20 repair_speed_modifier = -0.5 }
}

# Everything below: in the scope of the Soviet Union.
# jf_evac_total plants were loaded, jf_evac_keep of them survive. 80%, rounded up.
jf_evac_most = {
	set_temp_variable = { jf_evac_loss = jf_evac_total }
	multiply_temp_variable = { jf_evac_loss = 0.2 }
	subtract_from_temp_variable = { jf_evac_loss = 0.4 }
	round_temp_variable = jf_evac_loss
	clamp_temp_variable = { var = jf_evac_loss min = 0 max = 100 }
	set_temp_variable = { jf_evac_keep = jf_evac_total }
	subtract_from_temp_variable = { jf_evac_keep = jf_evac_loss }
}
# Half, rounded down.
jf_evac_half = {
	set_temp_variable = { jf_evac_keep = jf_evac_total }
	multiply_temp_variable = { jf_evac_keep = 0.5 }
	subtract_from_temp_variable = { jf_evac_keep = 0.25 }
	round_temp_variable = jf_evac_keep
	clamp_temp_variable = { var = jf_evac_keep min = 0 max = 100 }
}
'''
    for number, c in enumerate(CITIES, 11):
        s = c.state
        order = [c.to] + [r for r in REAR if r != c.to]
        place = {}
        for kind in ('arms', 'civ'):
            taken = f'add_to_variable = {{ jf_evac_{kind}_{s} = -1 }}'
            branches = [(f'{r} = {{ jf_evac_room_{kind} = yes }}', f'{r} = {{ jf_evac_add_{kind} = yes }} {taken}') for r in order]
            branches.append((f'any_controlled_state = {{ jf_evac_room_{kind} = yes }}',
                             f'random_controlled_state = {{ limit = {{ jf_evac_room_{kind} = yes }} jf_evac_add_{kind} = yes }} {taken}'))
            place[kind] = indent(chain(branches), 4)
        text += f'''
# {c.en}: the train leaves
jf_evac_load_{s} = {{
	if = {{
		limit = {{ NOT = {{ has_country_flag = jf_evac_done_{s} }} }}
		set_country_flag = jf_evac_done_{s}
		set_country_flag = jf_evac_train_{s}
		add_to_variable = {{ jf_evac_trains = 1 }}
		set_variable = {{ jf_evac_arms_{s} = 0 }}
		set_variable = {{ jf_evac_civ_{s} = 0 }}
		for_loop_effect = {{
			end = 25
			if = {{
				limit = {{ {s} = {{ arms_factory > 0 }} }}
				{s} = {{ remove_building = {{ type = arms_factory level = 1 }} }}
				add_to_variable = {{ jf_evac_arms_{s} = 1 }}
			}}
			if = {{
				limit = {{ {s} = {{ industrial_complex > 0 }} }}
				{s} = {{ remove_building = {{ type = industrial_complex level = 1 }} }}
				add_to_variable = {{ jf_evac_civ_{s} = 1 }}
			}}
		}}
	}}
}}
# The train has arrived, or the city has fallen behind it. Military factories are saved first.
jf_evac_unload_{s} = {{
	if = {{
		limit = {{ has_country_flag = jf_evac_train_{s} }}
		clr_country_flag = jf_evac_train_{s}
		add_to_variable = {{ jf_evac_trains = -1 }}
		set_temp_variable = {{ jf_evac_total = jf_evac_arms_{s} }}
		add_to_temp_variable = {{ jf_evac_total = jf_evac_civ_{s} }}
		if = {{
			limit = {{ controls_state = {s} }}
			jf_evac_most = yes
		}}
		else = {{
			jf_evac_half = yes
		}}
		if = {{
			limit = {{ check_variable = {{ jf_evac_arms_{s} > jf_evac_keep }} }}
			set_variable = {{ jf_evac_arms_{s} = jf_evac_keep }}
		}}
		set_variable = {{ jf_evac_civ_{s} = jf_evac_keep }}
		subtract_from_variable = {{ jf_evac_civ_{s} = jf_evac_arms_{s} }}
		if = {{
			limit = {{ check_variable = {{ jf_evac_keep > 0 }} }}
			set_country_flag = jf_evac_build_{s}
			activate_mission = jf_evac_build_{s}
		}}
	}}
}}
# The shops start work. What finds no room waits and is tried again every day.
jf_evac_finish_{s} = {{
	if = {{
		limit = {{ has_country_flag = jf_evac_build_{s} }}
		for_loop_effect = {{
			end = 25
			if = {{
				limit = {{ check_variable = {{ jf_evac_arms_{s} > 0 }} }}
{place['arms']}			}}
			if = {{
				limit = {{ check_variable = {{ jf_evac_civ_{s} > 0 }} }}
{place['civ']}			}}
		}}
		if = {{
			limit = {{
				check_variable = {{ jf_evac_arms_{s} < 1 }}
				check_variable = {{ jf_evac_civ_{s} < 1 }}
			}}
			clr_country_flag = jf_evac_build_{s}
		}}
	}}
}}
jf_evac_blow_up_{s} = {{
	set_country_flag = jf_evac_done_{s}
	set_country_flag = jf_evac_blown_{s}
	{s} = {{ jf_evac_wreck = yes }}
}}
jf_evac_day_{s} = {{
	if = {{
		limit = {{
			NOT = {{ controls_state = {s} }}
			NOT = {{ has_country_flag = jf_evac_lost_{s} }}
		}}
		set_country_flag = jf_evac_lost_{s}
		if = {{
			limit = {{ has_country_flag = jf_evac_blown_{s} }}
			{s} = {{ jf_evac_wreck = yes }}
		}}
		else_if = {{
			limit = {{
				NOT = {{ has_country_flag = jf_evac_done_{s} }}
				jf_evac_plants_{s} = yes
				{s} = {{ CONTROLLER = {{ has_war_with = SOV }} }}
				has_war_with = GER
			}}
			GER = {{ country_event = {{ id = jf_evac.{number} }} }}
		}}
	}}
	# The decision and the mission normally do this themselves.
	if = {{
		limit = {{
			has_country_flag = jf_evac_train_{s}
			OR = {{
				NOT = {{ controls_state = {s} }}
				has_country_flag = {{ flag = jf_evac_train_{s} days > {TRAVEL + 1} }}
			}}
		}}
		jf_evac_unload_{s} = yes
	}}
	if = {{
		limit = {{ has_country_flag = {{ flag = jf_evac_build_{s} days > {ASSEMBLY + 1} }} }}
		jf_evac_finish_{s} = yes
	}}
	# Numbers for the tooltip
	if = {{
		limit = {{ NOT = {{ has_country_flag = jf_evac_done_{s} }} }}
		set_temp_variable = {{ jf_evac_total = {s}.arms_factory_level }}
		add_to_temp_variable = {{ jf_evac_total = {s}.industrial_complex_level }}
		jf_evac_most = yes
		set_variable = {{ jf_evac_send_{s} = jf_evac_total }}
		set_variable = {{ jf_evac_save_{s} = jf_evac_keep }}
		if = {{
			limit = {{ jf_evac_road_{s} = yes }}
			clr_country_flag = jf_evac_cut_{s}
		}}
		else = {{
			set_country_flag = jf_evac_cut_{s}
		}}
	}}
}}
'''
    seeds = indent(chain([(f'controls_state = {r}', f'{r} = {{ jf_evac_mark = yes }}') for r in REAR]), 1)
    text += f'''
# In a region: it is connected with the rear.
jf_evac_mark = {{
	set_state_flag = jf_evac_link
	add_to_temp_array = {{ jf_evac_next = THIS }}
	add_to_temp_array = {{ jf_evac_all = THIS }}
}}
# Mark every region that can be reached from the rear through Soviet territory.
jf_evac_find_roads = {{
	clear_temp_array = jf_evac_next
	clear_temp_array = jf_evac_all
{seeds}	while_loop_effect = {{
		limit = {{ check_variable = {{ jf_evac_next^num > 0 }} }}
		clear_temp_array = jf_evac_front
		for_each_scope_loop = {{
			array = jf_evac_next
			add_to_temp_array = {{ jf_evac_front = THIS }}
		}}
		clear_temp_array = jf_evac_next
		for_each_scope_loop = {{
			array = jf_evac_front
			every_neighbor_state = {{
				limit = {{
					is_controlled_by = SOV
					NOT = {{ has_state_flag = jf_evac_link }}
				}}
				jf_evac_mark = yes
			}}
		}}
	}}
}}
jf_evac_daily = {{
	if = {{
		limit = {{
			date > 1941.6.23.23
			date < {LAST}
			has_war_with = GER
			NOT = {{ has_country_flag = jf_evac_called }}
		}}
		set_country_flag = jf_evac_called
		country_event = {{ id = jf_evac.1 }}
	}}
	if = {{
		limit = {{
			OR = {{
				jf_evac_works = yes
				jf_evac_busy = yes
			}}
		}}
		jf_evac_update = yes
	}}
}}
jf_evac_update = {{
	jf_evac_find_roads = yes
{''.join(f'	jf_evac_day_{c.state} = yes{chr(10)}' for c in CITIES)}	for_each_scope_loop = {{
		array = jf_evac_all
		clr_state_flag = jf_evac_link
	}}
}}
'''
    return text


def decisions():
    text = HEAD + 'jf_evac_category = {\n'
    start = plants()
    for i, c in enumerate(CITIES):
        s = c.state
        gate = '''			custom_trigger_tooltip = {
				tooltip = jf_evac_gates
				jf_evac_gates_taken = yes
			}
''' if s == MOSCOW else ''
        first = ''.join(f'\t\t\t\t\tjf_evac_ready_{other.state} = yes\n' for other in CITIES[:min(i, RANKED)])
        wait = f'''			modifier = {{
				factor = 0
				OR = {{
{first}				}}
			}}
''' if first else ''
        text += f'''
	# {c.en}
	jf_evac_move_{s} = {{
		icon = generic_construction
		priority = {200 - 2*i}
		allowed = {{ original_tag = SOV }}
		visible = {{
			OR = {{
				has_country_flag = jf_evac_train_{s}
				AND = {{
					jf_evac_works = yes
					controls_state = {s}
					NOT = {{ has_country_flag = jf_evac_done_{s} }}
				}}
			}}
		}}
		available = {{
			jf_evac_works = yes
			controls_state = {s}
			owns_state = {s}
{gate}			custom_trigger_tooltip = {{
				tooltip = jf_evac_plants
				jf_evac_plants_{s} = yes
			}}
			custom_trigger_tooltip = {{
				tooltip = jf_evac_linked
				NOT = {{ has_country_flag = jf_evac_cut_{s} }}
			}}
			custom_trigger_tooltip = {{
				tooltip = jf_evac_free_train
				check_variable = {{ jf_evac_trains < {TRAINS} }}
			}}
			hidden_trigger = {{ NOT = {{ has_country_flag = jf_evac_done_{s} }} }}
		}}
		highlight_states = {{
			highlight_state_targets = {{
				state = {s}
				state = {c.to}
			}}
		}}
		cost = {PRICE*start[s]}
		fire_only_once = yes
		days_remove = {TRAVEL}
		cancel_if_not_visible = no
		cancel_trigger = {{ NOT = {{ controls_state = {s} }} }}
		modifier = {{ supply_consumption_factor = {SUPPLY} }}
		complete_effect = {{
			custom_effect_tooltip = jf_evac_move_{s}_tt
			hidden_effect = {{ jf_evac_load_{s} = yes }}
		}}
		remove_effect = {{
			hidden_effect = {{ jf_evac_unload_{s} = yes }}
		}}
		cancel_effect = {{
			hidden_effect = {{ jf_evac_unload_{s} = yes }}
		}}
		ai_will_do = {{
			base = 0
			modifier = {{
				add = {1000 - 100*min(i, RANKED)}
				jf_evac_ready_{s} = yes
			}}
{wait}		}}
	}}
	jf_evac_blow_{s} = {{
		icon = generic_operation
		priority = {199 - 2*i}
		allowed = {{ original_tag = SOV }}
		visible = {{
			jf_evac_works = yes
			controls_state = {s}
			NOT = {{ has_country_flag = jf_evac_done_{s} }}
		}}
		available = {{
			owns_state = {s}
			custom_trigger_tooltip = {{
				tooltip = jf_evac_plants
				jf_evac_plants_{s} = yes
			}}
			custom_trigger_tooltip = {{
				tooltip = jf_evac_threat
				OR = {{
					jf_evac_threat_{s} = yes
					has_country_flag = jf_evac_cut_{s}
				}}
			}}
		}}
		highlight_states = {{
			highlight_state_targets = {{ state = {s} }}
		}}
		cost = {DEMOLITION}
		fire_only_once = yes
		complete_effect = {{
			custom_effect_tooltip = jf_evac_blow_tt
			hidden_effect = {{ jf_evac_blow_up_{s} = yes }}
		}}
		# Only when the plants can not be moved any more.
		ai_will_do = {{
			base = 0
			modifier = {{
				add = 100
				has_country_flag = jf_evac_cut_{s}
				jf_evac_threat_{s} = yes
			}}
		}}
	}}
	jf_evac_build_{s} = {{
		icon = generic_industry
		priority = {100 - i}
		allowed = {{ original_tag = SOV }}
		activation = {{ always = no }}
		visible = {{ has_country_flag = jf_evac_build_{s} }}
		available = {{ hidden_trigger = {{ always = no }} }}
		cancel_if_not_visible = no
		fire_only_once = yes
		is_good = yes
		days_mission_timeout = {ASSEMBLY}
		highlight_states = {{
			highlight_state_targets = {{ state = {c.to} }}
		}}
		timeout_effect = {{
			custom_effect_tooltip = jf_evac_build_{s}_tt
			hidden_effect = {{ jf_evac_finish_{s} = yes }}
		}}
	}}
'''
    return text + '}\n'


def events():
    text = HEAD + '''add_namespace = jf_evac

# The Council for Evacuation
country_event = {
	id = jf_evac.1
	title = jf_evac.1.t
	desc = jf_evac.1.d
	picture = GFX_report_event_jf_evac_council
	fire_only_once = yes
	is_triggered_only = yes
	option = {
		name = jf_evac.1.a
		custom_effect_tooltip = jf_evac_open_tt
		hidden_effect = {
			set_country_flag = jf_evac_open
			jf_evac_update = yes
		}
	}
}
'''
    for number, c in enumerate(CITIES, 11):
        text += f'''
# {c.en}: the plants were not moved in time
country_event = {{
	id = jf_evac.{number}
	title = jf_evac.trophy.t
	desc = jf_evac.trophy.{c.state}
	picture = GFX_report_event_jf_evac_trophy
	fire_only_once = yes
	is_triggered_only = yes
	option = {{
		name = jf_evac.trophy.a
		add_political_power = {TROPHY}
	}}
}}
'''
    return text


SPRITES = {
    'GFX_report_event_jf_evac_council': 'gfx/event_pictures/jf_evac_council.dds',
    'GFX_report_event_jf_evac_trophy': 'gfx/event_pictures/jf_evac_trophy.dds',
    'GFX_decision_cat_jf_evac': 'gfx/interface/decisions/jf_evac_category.dds',
}


def outputs():
    files = {
        'common/scripted_triggers/jf_evac.txt': triggers(),
        'common/scripted_effects/jf_evac.txt': effects(),
        'common/decisions/jf_evac.txt': decisions(),
        'common/decisions/categories/jf_evac.txt': HEAD + '''jf_evac_category = {
	icon = generic
	picture = GFX_decision_cat_jf_evac
	priority = 150
	allowed = { original_tag = SOV }
	visible = {
		OR = {
			jf_evac_works = yes
			jf_evac_busy = yes
		}
	}
}
''',
        'common/on_actions/jf_evac.txt': HEAD + '''on_actions = {
	on_daily_SOV = {
		effect = {
			jf_evac_daily = yes
		}
	}
}
''',
        'events/jf_evac.txt': events(),
        'interface/jf_evac.gfx': HEAD + 'spriteTypes = {\n' + ''.join(
            f'\tspriteType = {{\n\t\tname = "{name}"\n\t\ttexturefile = "{path}"\n\t}}\n' for name, path in SPRITES.items()) + '}\n',
    }
    for language in TEXT:
        files[f'localisation/{language}/jf_evac_l_{language}.yml'] = (
            f'\ufeffl_{language}:\n' + ''.join(f' {key}: "{line}"\n' for key, line in texts(language).items()))
    return files


def picture(name, size, path, focus, target):
    """A toned print, as on the other photographs of the mod."""
    from june_media import crop, levels, tone
    image = tone(levels(crop(Image.open(MEDIA / name).convert('L'), size, *focus), .3, 99.7)).convert('RGBA')
    target.parent.mkdir(parents=True, exist_ok=True)
    image.save(target)
    data = bytearray(target.read_bytes())
    data[20:24] = struct.pack('<I', size[0]*4)
    target.write_bytes(data)


def photos():
    with (MEDIA / 'photos.csv').open(encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


def write(mod=MOD):
    for name, text in outputs().items():
        path = mod / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
    for row in photos():
        size = int(row['width']), int(row['height'])
        focus = float(row['focus_x']), float(row['focus_y'])
        picture(row['file'], size, row['texture'], focus, mod / row['texture'])
    check(mod)


def check(mod=MOD):
    for name, text in outputs().items():
        assert (mod / name).read_text(encoding='utf-8') == text, f'{name}: run tools/june_evac.py'
        assert text.count('{') == text.count('}'), name
    rows = photos()
    assert {row['texture'] for row in rows} == set(SPRITES.values())
    for row in rows:
        assert row['author'] and row['license'] and row['source'].startswith('https://'), row
        with Image.open(mod / row['texture']) as image:
            assert image.size == (int(row['width']), int(row['height'])), row['texture']
    # Every text that the scripts name exists in both languages, and no text is left over.
    script = ''.join(text for name, text in outputs().items() if not name.startswith('localisation'))
    keys = set(texts('russian'))
    assert keys == set(texts('english'))
    named = set(re.findall(r'(?:tooltip|title|desc|name) = (jf_evac[\w.]+)', script))
    named |= {'jf_evac_category'} | set(re.findall(r'^\t(jf_evac_\w+) = \{', decisions(), re.M))
    assert named <= keys, named - keys
    assert {key for key in keys if not key.endswith('_desc')} == named, keys - named
    # Everything that is called is defined once.
    made = re.findall(r'^(jf_evac_\w+) = \{', triggers() + effects(), re.M)
    assert len(made) == len(set(made))
    assert set(re.findall(r'(jf_evac_\w+) = yes', script)) <= set(made)
    # No city is a refuge for another one, and the regions are the expected towns.
    assert not {c.state for c in CITIES} & set(REAR) and {c.to for c in CITIES} == set(REAR)
    with (ROOT / 'data/map_ww2/province_ids.csv').open(encoding='utf-8-sig', newline='') as file:
        towns = {int(row['state_id']): row['name'] for row in csv.DictReader(file, delimiter=';')}
    assert all(towns[c.state] == c.ru for c in CITIES), [towns[c.state] for c in CITIES]
    assert [towns[r][:5] for r in REAR] == [name[:5].replace('Нижне', 'Нижни') for name, _ in REAR.values()]
    assert [towns[r] for r in GATES] == ['Вязьма', 'Калинин']
    start = plants()
    assert all(start[c.state] for c in CITIES)
    print(f'OK: {len(CITIES)} cities, {sum(start[c.state] for c in CITIES)} plants;',
          ', '.join(f'{c.en} {start[c.state]} for {PRICE*start[c.state]} PP' for c in CITIES))


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['write']):
        write()
    elif sys.argv[1:] == ['check']:
        check()
    else:
        raise SystemExit('usage: python tools/june_evac.py [write|check]')

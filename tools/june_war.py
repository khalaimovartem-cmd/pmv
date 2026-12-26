"""The war of 22 June 1941 for the separate mod june_front.

Germany declares war on the Soviet Union on the first hour of the game, at 04:00 on 22 June.
Its allies enter the war on their own dates, whoever plays them. A country joins the alliance
only on that day, so that nobody is called to the war early.

Run `python tools/june_war.py` to write the files, with `check` to check them.
"""
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from PIL import Image, ImageDraw

MOD = Path(__file__).resolve().parents[1] / 'june_front'
START = date(1941, 6, 22)
# Allies of Germany and the day of their entry into the war
ENTRY = {
    'ROM': date(1941, 6, 22),
    'ITA': date(1941, 6, 22),
    'SLO': date(1941, 6, 23),
    'FIN': date(1941, 6, 25),
    'HUN': date(1941, 6, 27),
}
# Timed ideas of the first campaign: country, first day, day after the last, modifiers
MOMENTUM = {
    'jf_sov_surprise': ('SOV', START, date(1941, 7, 10), {
        'army_org_factor': -.25, 'army_morale_factor': -.25, 'army_attack_factor': -.25, 'army_defence_factor': -.1,
        'army_speed_factor': -.1, 'planning_speed': -.5, 'land_reinforce_rate': -.01, 'mobilization_speed': -.5}),
    'jf_sov_disorder': ('SOV', date(1941, 7, 10), date(1941, 12, 5), {
        'army_org_factor': -.1, 'army_morale_factor': -.1, 'army_attack_factor': -.15, 'planning_speed': -.25, 'mobilization_speed': -.25}),
    'jf_ger_blitzkrieg': ('GER', START, date(1941, 9, 30), {
        'army_attack_factor': .15, 'army_speed_factor': .1, 'army_morale_factor': .1, 'planning_speed': .5, 'max_planning': .1}),
    'jf_ger_blitzkrieg_waning': ('GER', date(1941, 9, 30), date(1941, 12, 5), {
        'army_attack_factor': .05, 'army_speed_factor': .05, 'planning_speed': .25}),
}
# The same, added only with the historical focuses: there the front of a test campaign lagged behind
# history by two months, while a campaign without them needed no change.
HISTORICAL = {
    'jf_ger_spearheads': ('GER', START, date(1941, 12, 5), {
        'army_attack_factor': .1, 'breakthrough_factor': .2, 'army_speed_factor': .1, 'army_org_factor': .1,
        'army_morale_factor': .15, 'supply_consumption_factor': -.15}),
    'jf_ger_typhoon': ('GER', date(1941, 9, 30), date(1941, 11, 15), {
        'army_attack_factor': .1, 'army_speed_factor': .05, 'army_morale_factor': .1}),
    'jf_sov_encirclements': ('SOV', START, date(1941, 12, 5), {
        'army_org_factor': -.05, 'army_morale_factor': -.1, 'army_attack_factor': -.05, 'army_defence_factor': -.1,
        'dig_in_speed_factor': -.5, 'max_dig_in_factor': -.4}),
}
IDEAS = MOMENTUM | HISTORICAL
# On 1 April 1942 of a test campaign 1.2 million Germans sat in the garrisons of occupied districts and nobody
# was left to call up. Security troops and local police held these lands with far fewer. Lasts for the whole war.
REAR = ('GER', 'jf_ger_rear_security', {'required_garrison_factor': -.6})
# The map ends at 9 degrees east and holds 45 million people of the Reich. Recruits a month from the lands behind the edge: until this day, that many. Round estimates.
RECRUITS = [(date(1943, 1, 1), 80000), (date(1944, 1, 1), 60000), (date(1945, 5, 1), 40000)]
RECRUIT_EVENT = 20
FIRST_IDEA_EVENT = 10
HEAD = '# Written by tools/june_war.py\n'
LOGO = 'gfx/interface/faction_logos/jf_axis.dds'
TEXT = {
    'russian': {
        'JF_FACTION_AXIS': 'Ось',
        'JF_MANIFEST_AXIS': 'Война на востоке',
        'JF_MANIFEST_AXIS_DESC': 'Разбить Красную армию до наступления зимы.',
        'jf_sov_surprise': 'Внезапное нападение',
        'jf_sov_surprise_desc': 'Связь со штабами прервана, склады горят, части поднимают по тревоге под бомбами. Полки вступают в бой без общего плана.',
        'jf_sov_disorder': 'Армия под ударом',
        'jf_sov_disorder_desc': 'Пополнения приходят необученными, штабы меняют командиров, резервы бросают в бой по частям. К зиме армия научится воевать заново.',
        'jf_ger_blitzkrieg': 'Блицкриг',
        'jf_ger_blitzkrieg_desc': 'Танковые клинья рвут фронт, авиация расчищает дорогу, пехота замыкает кольцо. Темп важнее открытых флангов.',
        'jf_ger_blitzkrieg_waning': 'Блицкриг на исходе',
        'jf_ger_blitzkrieg_waning_desc': 'Моторы изношены, дороги размыло дождями, обозы отстали на сотни километров. Наступление ещё идёт, но уже без прежнего размаха.',
        'jf_ger_rear_security': 'Охрана тыла',
        'jf_ger_rear_security_desc': 'Занятые области держат охранные дивизии и вспомогательная полиция из местных. На фронт уходит больше людей.',
        'jf_ger_spearheads': 'Танковые клинья',
        'jf_ger_spearheads_desc': 'Лучшие дивизии вермахта собраны в ударные группы. Они обходят узлы обороны и смыкают клещи далеко за фронтом.',
        'jf_ger_typhoon': 'Операция «Тайфун»',
        'jf_ger_typhoon_desc': 'Три танковые группы бьют на московском направлении. Ставка делается на последний рывок до зимы.',
        'jf_sov_encirclements': 'Котлы',
        'jf_sov_encirclements_desc': 'Целые армии остаются в окружении, штабы теряют связь с войсками. Новые рубежи не успевают укрепить до подхода танков.',
    },
    'english': {
        'JF_FACTION_AXIS': 'Axis',
        'JF_MANIFEST_AXIS': 'War in the East',
        'JF_MANIFEST_AXIS_DESC': 'Defeat the Red Army before winter comes.',
        'jf_sov_surprise': 'Surprise Attack',
        'jf_sov_surprise_desc': 'Headquarters are cut off, depots burn, and units are roused under bombs. Regiments go into battle without a common plan.',
        'jf_sov_disorder': 'Army Under the Blow',
        'jf_sov_disorder_desc': 'Replacements arrive untrained, staffs change commanders, and reserves are committed piecemeal. By winter the army will have learned to fight anew.',
        'jf_ger_blitzkrieg': 'Blitzkrieg',
        'jf_ger_blitzkrieg_desc': 'Panzer wedges tear the front, aircraft clear the road, and infantry closes the ring. Tempo matters more than open flanks.',
        'jf_ger_blitzkrieg_waning': 'Blitzkrieg Runs Down',
        'jf_ger_blitzkrieg_waning_desc': 'Engines are worn, rain has washed out the roads, and supply columns trail hundreds of kilometres behind. The offensive goes on without its former sweep.',
        'jf_ger_rear_security': 'Rear Security',
        'jf_ger_rear_security_desc': 'Security divisions and local auxiliary police hold the occupied lands, so more men go to the front.',
        'jf_ger_spearheads': 'Panzer Spearheads',
        'jf_ger_spearheads_desc': 'The best divisions of the Wehrmacht are massed in strike groups. They pass the strongpoints by and close the pincers far behind the front.',
        'jf_ger_typhoon': 'Operation Typhoon',
        'jf_ger_typhoon_desc': 'Three panzer groups strike towards Moscow. Everything is staked on one last push before winter.',
        'jf_sov_encirclements': 'Encirclements',
        'jf_sov_encirclements_desc': 'Whole armies are cut off and headquarters lose touch with their troops. New lines are not dug in before the tanks arrive.',
    },
}


def effects():
    text = HEAD + '''
# 22 June 1941, 04:00
jf_war_germany = {
	GER = {
		if = {
			limit = { is_in_faction = no }
			create_faction_from_template = faction_template_jf_axis
		}
		if = {
			limit = {
				country_exists = SOV
				NOT = { has_war_with = SOV }
			}
			declare_war_on = { target = SOV type = annex_everything }
		}
		jf_opening_raids = yes
	}
}
'''
    for tag, day in ENTRY.items():
        # Nothing happens if Germany has already left the war or the country has fallen.
        text += f'''
# {day}
jf_war_{tag} = {{
	if = {{
		limit = {{
			country_exists = {tag}
			country_exists = SOV
			GER = {{ has_war_with = SOV }}
			{tag} = {{ has_capitulated = no }}
		}}
		if = {{
			limit = {{
				GER = {{ is_faction_leader = yes }}
				{tag} = {{ is_in_faction = no }}
			}}
			GER = {{ add_to_faction = {tag} }}
		}}
		{tag} = {{
			if = {{
				limit = {{
					NOT = {{ has_war_with = SOV }}
					NOT = {{ is_in_faction_with = SOV }}
				}}
				declare_war_on = {{ target = SOV type = annex_everything }}
			}}
		}}
	}}
}}
'''
    return text


def ideas():
    text = HEAD + 'ideas = {\n\tcountry = {\n'
    for name, (tag, start, end, modifiers) in IDEAS.items():
        enemy = 'GER' if tag == 'SOV' else 'SOV'
        body = ''.join(f'\t\t\t\t{key} = {value}\n' for key, value in modifiers.items())
        text += (f'\t\t# {tag}, {start} - {end}\n\t\t{name} = {{\n\t\t\tpicture = generic_morale_bonus\n\t\t\tallowed = {{ always = no }}\n'
                 f'\t\t\tremoval_cost = -1\n\t\t\tcancel = {{ NOT = {{ has_war_with = {enemy} }} }}\n\t\t\tmodifier = {{\n{body}\t\t\t}}\n\t\t}}\n')
    tag, name, modifiers = REAR
    body = ''.join(f'\t\t\t\t{key} = {value}\n' for key, value in modifiers.items())
    text += (f'\t\t# {tag}, the whole war\n\t\t{name} = {{\n\t\t\tpicture = generic_morale_bonus\n\t\t\tallowed = {{ always = no }}\n'
             f'\t\t\tremoval_cost = -1\n\t\t\tmodifier = {{\n{body}\t\t\t}}\n\t\t}}\n')
    return text + '\t}\n}\n'


def give(name):
    tag, start, end, _ = IDEAS[name]
    order = f'{tag} = {{ add_timed_idea = {{ idea = {name} days = {(end - start).days} }} }}'
    return f'if = {{ limit = {{ is_historical_focus_on = yes }} {order} }}' if name in HISTORICAL else order


def delayed():
    """Ideas that begin after the first day, with the numbers of their events."""
    return list(enumerate((name for name, row in IDEAS.items() if row[1] > START), FIRST_IDEA_EVENT))


def later():
    """Countries that enter the war after the first day, with the numbers of their events."""
    return list(enumerate((tag for tag, day in ENTRY.items() if day > START), 1))


def events():
    text = HEAD + 'add_namespace = jf_war\n'
    for number, tag in later():
        text += f'''
# {tag}, {ENTRY[tag]}
country_event = {{
	id = jf_war.{number}
	hidden = yes
	is_triggered_only = yes
	immediate = {{
		jf_war_{tag} = yes
	}}
}}
'''
    for number, name in delayed():
        text += f'''
# {name}, {IDEAS[name][1]}
country_event = {{
	id = jf_war.{number}
	hidden = yes
	is_triggered_only = yes
	immediate = {{
		if = {{
			limit = {{ GER = {{ has_war_with = SOV }} }}
			{give(name)}
		}}
	}}
}}
'''
    steps = ''.join(f'''		{'if' if number == 0 else 'else_if'} = {{
			limit = {{ date < {end.year}.{end.month}.{end.day} }}
			add_manpower = {men}
			country_event = {{ id = jf_war.{RECRUIT_EVENT} days = 30 }}
		}}
''' for number, (end, men) in enumerate(RECRUITS))
    return text + f'''
# Recruits from the lands behind the edge of the map, every 30 days
country_event = {{
	id = jf_war.{RECRUIT_EVENT}
	hidden = yes
	is_triggered_only = yes
	immediate = {{
{steps}	}}
}}
'''


def on_actions():
    orders = ['GER = { jf_war_germany = yes }']
    orders += [f'GER = {{ jf_war_{tag} = yes }}' for tag, day in ENTRY.items() if day == START]
    orders.append(f'{REAR[0]} = {{ add_ideas = {REAR[1]} }}')
    orders += [give(name) for name, row in IDEAS.items() if row[1] == START]
    # Germany keeps the calendar: it exists for as long as the entry of its allies makes sense.
    orders += [f'GER = {{ country_event = {{ id = jf_war.{number} days = {(ENTRY[tag] - START).days} }} }}' for number, tag in later()]
    orders += [f'GER = {{ country_event = {{ id = jf_war.{number} days = {(IDEAS[name][1] - START).days} }} }}' for number, name in delayed()]
    orders.append(f'GER = {{ country_event = {{ id = jf_war.{RECRUIT_EVENT} days = 30 }} }}')
    body = ''.join(f'\t\t\t\t{order}\n' for order in orders)
    return HEAD + f'''on_actions = {{
	on_startup = {{
		effect = {{
			if = {{
				limit = {{ NOT = {{ has_global_flag = jf_war_started }} }}
				set_global_flag = jf_war_started
{body}			}}
		}}
	}}
}}
'''


def outputs():
    files = {
        'common/scripted_effects/jf_war.txt': effects(),
        'events/jf_war.txt': events(),
        'common/ideas/jf_momentum.txt': ideas(),
        'common/on_actions/jf_war.txt': on_actions(),
        'common/factions/templates/jf_faction_templates.txt': HEAD + '''faction_template_jf_axis = {
	name = JF_FACTION_AXIS
	icon = GFX_faction_logo_jf_axis
	color = { 110 110 110 }
	manifest = jf_manifest_axis
	goals = {
	}
	default_rules = {
		call_to_war_rule_independent_only
		joining_rule_non_communist
		faction_peace_rule_conquest_focus
		change_leader_rule_manpower
	}
}
''',
        'common/factions/goals/jf_faction_manifests.txt': HEAD + '''jf_manifest_axis = {
	name = JF_MANIFEST_AXIS
	description = JF_MANIFEST_AXIS_DESC
	is_manifest = yes
	ratio_progress = {
		total_amount = 10
		completed_amount = 5
	}
}
''',
        'interface/jf_war.gfx': HEAD + f'''spriteTypes = {{
	spriteType = {{
		name = "GFX_faction_logo_jf_axis"
		texturefile = "{LOGO}"
	}}
}}
''',
    }
    for language, lines in TEXT.items():
        files[f'localisation/{language}/jf_war_l_{language}.yml'] = (
            f'\ufeffl_{language}:\n' + ''.join(f' {key}: "{line}"\n' for key, line in lines.items()))
    return files


def logo(path):
    """A plain cross in a circle, 100 by 100."""
    image = Image.new('RGBA', (400, 400), (0, 0, 0, 0))
    draw = ImageDraw.Draw(image)
    draw.ellipse((20, 20, 380, 380), fill='#4a4f52', outline='#d8c27a', width=24)
    for half, colour in ((44, '#e8e4d8'), (28, '#17191a')):
        draw.rectangle((200 - half, 84, 200 + half, 316), fill=colour)
        draw.rectangle((84, 200 - half, 316, 200 + half), fill=colour)
    path.parent.mkdir(parents=True, exist_ok=True)
    image.resize((100, 100), Image.LANCZOS).save(path)


def write(mod=MOD):
    for name, text in outputs().items():
        path = mod / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
    logo(mod / LOGO)
    check(mod)


def check(mod=MOD):
    for name, text in outputs().items():
        assert (mod / name).read_text(encoding='utf-8') == text, f'{name}: run tools/june_war.py'
        assert text.count('{') == text.count('}'), name
    with Image.open(mod / LOGO) as image:
        assert image.size == (100, 100)
    bookmark = (mod / 'common/bookmarks/june_1941.txt').read_text(encoding='utf-8')
    assert re.search(r'date\s*=\s*1941\.6\.22\.4\b', bookmark), 'the game must start at 04:00 on 22 June'
    assert set(TEXT['russian']) == set(TEXT['english'])
    # Every effect is defined once, and every event is both defined and ordered.
    order, defined = on_actions(), events()
    # on_startup has no country scope of its own.
    assert 'GER = { jf_war_germany = yes }' in order
    assert effects().count('jf_opening_raids = yes') == 1
    raids = (mod / 'common/scripted_effects/jf_barbarossa.txt').read_text(encoding='utf-8')
    ideas = (mod / 'common/ideas/jf_barbarossa.txt').read_text(encoding='utf-8')
    timers = re.findall(r'add_timed_idea\s*=\s*\{\s*idea\s*=\s*(\w+)\s+days\s*=\s*(\d+)', raids)
    assert len(timers) == 3 and dict(timers) == {
        'jf_ger_first_wave': '7', 'jf_sov_airfields_hit': '3', 'jf_sov_disrupted_air_control': '14'}
    for key, _ in timers:
        assert re.search(rf'^\s*{key}\s*=\s*\{{', ideas, re.M), key
        for lang in TEXT:
            loc = (mod / f'localisation/{lang}/replace/jf_l_{lang}.yml').read_text(encoding='utf-8-sig')
            assert f' {key}:' in loc and f' {key}_desc:' in loc, (lang, key)
    called = set(re.findall(r'(jf_war_\w+) = yes', order + defined))
    made = re.findall(r'^(jf_war_\w+) = \{', effects(), re.M)
    assert called == set(made) and len(made) == len(set(made)) == len(ENTRY) + 1
    assert re.findall(r'id = (jf_war\.\d+) days', order) == re.findall(r'^\tid = (jf_war\.\d+)', defined, re.M)
    for tag in ('SOV', 'GER'):  # the ideas of a country follow one another without a gap
        spans = [row[1:3] for row in MOMENTUM.values() if row[0] == tag]
        assert spans[0][0] == START and all(a[1] == b[0] for a, b in zip(spans, spans[1:])), tag
    assert all(name in TEXT['russian'] and name + '_desc' in TEXT['russian'] for name in (*IDEAS, REAR[1]))
    # Troops that arrive by date must find their country at war.
    army = (mod / 'common/on_actions/jf_army.txt').read_text(encoding='utf-8')
    for tag, days in re.findall(r'(\w+) = \{ country_event = \{ id = jf_army\.\d+ days = (\d+)', army):
        assert tag not in ENTRY or (ENTRY[tag] - START).days <= int(days), (tag, days)
    print('OK: GER declares war on SOV at 04:00;', ', '.join(f'{tag} {day:%d.%m}' for tag, day in ENTRY.items()))


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['write']):
        write()
    elif sys.argv[1:] == ['check']:
        check()
    else:
        raise SystemExit('usage: python tools/june_war.py [write|check]')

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
HEAD = '# Written by tools/june_war.py\n'
LOGO = 'gfx/interface/faction_logos/jf_axis.dds'
TEXT = {
    'russian': {
        'JF_FACTION_AXIS': 'Ось',
        'JF_MANIFEST_AXIS': 'Война на востоке',
        'JF_MANIFEST_AXIS_DESC': 'Разбить Красную армию до наступления зимы.',
    },
    'english': {
        'JF_FACTION_AXIS': 'Axis',
        'JF_MANIFEST_AXIS': 'War in the East',
        'JF_MANIFEST_AXIS_DESC': 'Defeat the Red Army before winter comes.',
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
    return text


def on_actions():
    orders = ['GER = { jf_war_germany = yes }']
    orders += [f'GER = {{ jf_war_{tag} = yes }}' for tag, day in ENTRY.items() if day == START]
    # Germany keeps the calendar: it exists for as long as the entry of its allies makes sense.
    orders += [f'GER = {{ country_event = {{ id = jf_war.{number} days = {(ENTRY[tag] - START).days} }} }}' for number, tag in later()]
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

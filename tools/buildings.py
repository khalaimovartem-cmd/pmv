"""Buildings, starting resources and starting trains.

Trenches are a provincial building that counts as one level of land fort. The game knows a
single penalty per fort level, so the level was made three times smaller and a real fort
counts as three: a trench costs the attacker 5%, a fort 15% as in the base game.
"""
import csv
import os
import re

from PIL import Image, ImageDraw

from tech import base

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
TRENCH = 'nd_trench'
TRENCH_LEVELS = 5
FORT = 3  # trench levels in one fort level
NUCLEAR = ('nuclear_reactor', 'nuclear_reactor_heavy_water', 'commercial_nuclear_reactor', 'nuclear_facility')

# Trains in the stockpile on 6 August 1914, estimates.
TRAINS = {'SOV': 600, 'GER': 800, 'AUS': 500, 'ITA': 150, 'SWE': 120, 'ROM': 100, 'TUR': 80, 'BUL': 80,
          'DEN': 50, 'SER': 50, 'NOR': 40, 'MNT': 10, 'ALB': 10}


def trains(tag):
    return f'add_equipment_to_stockpile = {{ type = train_equipment_1 amount = {TRAINS[tag]} producer = {tag} }}\n'


def resources():
    """State id -> {resource: amount} from data/resources.csv."""
    with open(ROOT + '/data/resources.csv', encoding='utf-8', newline='') as source:
        rows = list(csv.DictReader(source, delimiter=';'))
    table = {int(r['id']): {k: int(r[k]) for k in ('steel', 'coal', 'oil') if r[k]} for r in rows}
    assert len(table) == len(rows)
    return table


def replaced(pattern, new, text, count=1):
    text, n = re.subn(pattern, new, text)
    assert n == count, (pattern, n)
    return text


def definitions():
    text = base('00_buildings.txt')
    text = replaced(r'\bland_fort = 1\b', f'land_fort = {FORT}', text)
    text = replaced(r'\bnaval_fort = 1\b', f'naval_fort = {FORT}', text)
    for name in NUCLEAR:
        head, body = re.split(rf'(?<=\n)\t{name} = \{{\n', text)
        body = body if 'only_display_if_exists' in body[:body.index('\n\t}')] else '\t\tonly_display_if_exists = yes\n' + body
        text = head + f'\t{name} = {{\n\t\tis_buildable = no\n' + body
    # No show_on_map: trenches have no model, so thousands of provinces need no extra map objects.
    trench = f"""	{TRENCH} = {{
		base_cost = 200
		per_level_extra_cost = 100
		disabled_in_dmz = yes
		icon_frame = 32
		land_fort = 1
		value = 1
		allied_build = yes
		infrastructure_construction_effect = yes
		level_cap = {{
			province_max = {TRENCH_LEVELS}
		}}
	}}

"""
    return replaced(r'(?<=\n)(?=\tcoastal_bunker = \{)', trench, text)


def icon_strip():
    """The base game strip with a trench as frame 32."""
    strip = Image.open(ROOT + '/data/game/building_icon_strip.dds').convert('RGBA')
    size = strip.height
    assert strip.width == 31 * size
    tile = strip.crop((6 * size, 0, 7 * size, size))
    # Empty the fort tile: every row takes the colour left of the drawing.
    for y in range(10, 38):
        tile.paste(tile.getpixel((8, y)), (8, y, 38, y + 1))
    s = 8
    mask = Image.new('L', (size * s, size * s))
    line = [(6, 27), (12, 27), (12, 17), (20, 17), (20, 27), (28, 27), (28, 17), (36, 17), (36, 27), (40, 27)]
    draw = ImageDraw.Draw(mask)
    draw.line([(x * s, y * s) for x, y in line], fill=255, width=4 * s, joint='curve')
    for x in range(8, 40, 6):  # barbed wire in front
        draw.line((x * s - 12, 10 * s - 12, x * s + 12, 10 * s + 12), fill=255, width=9)
        draw.line((x * s - 12, 10 * s + 12, x * s + 12, 10 * s - 12), fill=255, width=9)
    draw.line((6 * s, 10 * s, 40 * s, 10 * s), fill=255, width=6)
    mask = mask.resize((size, size), Image.LANCZOS)
    colour = Image.new('RGBA', (size, size))
    for y in range(size):
        k = min(1, max(0, (y - 8) / 22))
        colour.paste((255, round(196 - 96 * k), round(48 - 26 * k), 255), (0, y, size, y + 1))
    tile.paste(colour, (0, 0), mask)
    result = Image.new('RGBA', (32 * size, size))
    result.paste(strip, (0, 0))
    result.paste(tile, (31 * size, 0))
    return result


def write(w, loc, mod):
    w('common/buildings/00_buildings.txt', '# Base game file, changed by tools/buildings.py\n' + definitions())
    w('common/special_projects/projects/nuclear_projects.txt', '# Base game file. Changed: no country may start these projects.\n'
      + replaced(r'(?<=\n)\tallowed = \{[^{}]*\}', '\tallowed = {\n\t\talways = no\n\t}', base('nuclear_projects.txt'), 6))
    w('common/raids/categories/raid_categories.txt', '# Base game file. Changed: nuclear raids are hidden.\n'
      + replaced(r'\tnuclear_raids = \{\n', '\tnuclear_raids = {\n\t    visible = { always = no }\n', base('raid_categories.txt')))
    w('interface/countrystateview.gfx', replaced(
        r'(building_icon_strip\.dds"\s*noOfFrames = )31', r'\g<1>32', base('countrystateview.gfx')))
    path = mod + '/gfx/interface/buildings/building_icon_strip.dds'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    icon_strip().save(path)
    w('common/defines/nd_trenches.lua', f"""
-- November Dawn: one fort level of the engine is a trench (5%), a real fort counts as {FORT} (15%).
NDefines.NMilitary.BASE_FORT_PENALTY = -0.05
-- Limits below are counted in fort levels and keep their meaning for real forts.
NDefines.NMilitary.PLAN_EXECUTE_CAREFUL_MAX_FORT = {5 * FORT}
NDefines.NAI.FORT_LEVEL_TO_CONSIDER_HIGHLY_FORTIFIED = {FORT}
NDefines.NAI.LAND_COMBAT_BOMBERS_PER_LAND_FORT_LEVEL = 2
NDefines.NAI.LAND_COMBAT_BOMBERS_PER_COASTAL_FORT_LEVEL = 2
NDefines.NAI.AIFC_PATH_COST_PER_FORT_LEVEL = 0.1
""")
    names = {TRENCH: 'Траншеи', TRENCH + '_plural': 'Траншеи',
             TRENCH + '_desc': 'Окопы, ходы сообщения и проволока. Каждый уровень накладывает на атакующую сторону в сухопутном бою '
                               'штраф §Y5%§!. Траншеи строятся намного быстрее укреплений, их эффект складывается с укреплениями.'}
    for prefix, text in (('modifier_production_speed_', 'Скорость строительства §Yтраншей§!'),
                         ('modifier_state_production_speed_', 'Скорость строительства §Yтраншей§!'),
                         ('modifier_repair_speed_', 'Скорость восстановления траншей'),
                         ('modifier_state_repair_speed_', 'Скорость ремонта местных §Yтраншей§!')):
        names[f'{prefix}{TRENCH}_factor'] = text
    names[f'production_speed_{TRENCH}_factor_tt'] = f' $modifier_production_speed_{TRENCH}_factor$: $RIGHT|+=%1$'
    loc('localisation/russian/nd_buildings_l_russian.yml', names)
    loc('localisation/russian/replace/nd_buildings_replace_l_russian.yml', {
        'bunker_desc': 'Это сооружение накладывает штраф на атакующую сторону в сухопутном бою: §Y15%§! за каждый уровень укрепления. '
                       'Атаки с разных направлений снижают эффект укреплений.',
        'coastal_bunker_desc': 'Это сооружение накладывает штраф на атакующую сторону в морском бою: §Y15%§! за каждый уровень укрепления.'})

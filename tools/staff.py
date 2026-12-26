"""The General Staff of the Russian Empire: seven posts, four officers for each.

The state of a post is one hidden national idea of the officer who holds it, so
there are no variables to keep in step and every machine in a multiplayer game
sees the same thing. The window is a scripted GUI: its buttons run ordinary
country effects, which the game sends to all players.

The people here do not command armies: nobody from data/nd_1914_generals.csv
except the Emperor and Grand Duke Nicholas, who have no troops of their own.
"""
import csv
import os

from PIL import Image, ImageDraw

import portraits

OPEN, CHOSEN = 'nd_staff_open', 'nd_staff_chosen'
FEBRUARY, OCTOBER = 'nd_rus_february_happened', 'nd_rus_october_happened'
NAMES = {  # modifier: (text, is a positive value good)
    'army_attack_factor': ('Атака армии', True),
    'army_defence_factor': ('Оборона армии', True),
    'army_org_factor': ('Организация', True),
    'army_morale_factor': ('Восстановление', True),
    'army_speed_factor': ('Скорость армии', True),
    'army_artillery_attack_factor': ('Атака артиллерии', True),
    'army_artillery_defence_factor': ('Оборона артиллерии', True),
    'cavalry_attack_factor': ('Атака кавалерии', True),
    'planning_speed': ('Скорость планирования', True),
    'max_planning_factor': ('Предел планирования', True),
    'command_power_gain_mult': ('Прирост ком. ресурса', True),
    'experience_gain_army_factor': ('Опыт армии', True),
    'training_time_army_factor': ('Время обучения', False),
    'conscription_factor': ('Призыв', True),
    'mobilization_speed': ('Скорость мобилизации', True),
    'land_reinforce_rate': ('Ввод резервов', True),
    'industrial_capacity_factory': ('Выпуск заводов', True),
    'supply_consumption_factor': ('Расход снабжения', False),
    'out_of_supply_factor': ('Штраф без снабжения', False),
    'supply_node_range': ('Радиус снабжения', True),
    'production_speed_rail_way_factor': ('Постройка ж/д', True),
    'max_dig_in_factor': ('Предел окапывания', True),
    'dig_in_speed_factor': ('Скорость окапывания', True),
    'coordination_bonus': ('Координация', True),
}
# post: (title, command power, officers); an officer: key, name, portrait key, modifiers.
# The first one holds the post on 6 August 1914.
POSTS = [
    ('supreme', 'Верховный главнокомандующий', 50, [
        ('nikolai', 'Вел. кн. Николай Николаевич', dict(army_morale_factor=.05, army_org_factor=.03, planning_speed=-.05)),
        ('emperor', 'Император Николай II', dict(army_org_factor=.06, army_attack_factor=-.03, command_power_gain_mult=-.10)),
        ('kuropatkin', 'Алексей Куропаткин', dict(army_defence_factor=.07, max_dig_in_factor=.05, army_attack_factor=-.06)),
        ('mikhail', 'Вел. кн. Михаил Александрович', dict(cavalry_attack_factor=.10, army_morale_factor=.05, planning_speed=-.10))]),
    ('chief', 'Начальник штаба Ставки', 40, [
        ('yanushkevich', 'Николай Янушкевич', dict(conscription_factor=.03, planning_speed=-.08, command_power_gain_mult=-.05)),
        ('palitsyn', 'Фёдор Палицын', dict(planning_speed=.10, max_planning_factor=.05, army_speed_factor=-.03)),
        ('klembovsky', 'Владислав Клембовский', dict(army_attack_factor=.03, planning_speed=.05, army_morale_factor=-.03)),
        ('diterikhs', 'Михаил Дитерихс', dict(max_planning_factor=.10, army_attack_factor=.02, army_defence_factor=-.03))]),
    ('quarter', 'Квартирмейстер Ставки', 30, [
        ('danilov', 'Юрий Данилов', dict(army_attack_factor=.03, max_planning_factor=.05, supply_consumption_factor=.03)),
        ('pustovoitenko', 'Михаил Пустовойтенко', dict(army_defence_factor=.03, command_power_gain_mult=.05, planning_speed=-.05)),
        ('lukomsky', 'Александр Лукомский', dict(planning_speed=.05, mobilization_speed=.10, army_org_factor=-.02)),
        ('borisov', 'Вячеслав Борисов', dict(max_planning_factor=.12, coordination_bonus=.02, army_morale_factor=-.04))]),
    ('general', 'Начальник Генштаба', 30, [
        ('belyaev', 'Михаил Беляев', dict(training_time_army_factor=-.05, conscription_factor=.03, army_org_factor=-.02)),
        ('averyanov', 'Пётр Аверьянов', dict(experience_gain_army_factor=.05, land_reinforce_rate=.02, command_power_gain_mult=-.05)),
        ('mikhnevich', 'Николай Михневич', dict(experience_gain_army_factor=.10, planning_speed=.03, training_time_army_factor=.05)),
        ('zankevich', 'Михаил Занкевич', dict(army_morale_factor=.03, training_time_army_factor=-.05, army_defence_factor=-.02))]),
    ('minister', 'Военный министр', 30, [
        ('sukhomlinov', 'Владимир Сухомлинов', dict(conscription_factor=.05, industrial_capacity_factory=-.05, supply_consumption_factor=.03)),
        ('polivanov', 'Алексей Поливанов', dict(industrial_capacity_factory=.05, training_time_army_factor=-.05, command_power_gain_mult=-.05)),
        ('shuvaev', 'Дмитрий Шуваев', dict(supply_consumption_factor=-.05, army_morale_factor=.02, planning_speed=-.05)),
        ('vernander', 'Александр Вернандер', dict(max_dig_in_factor=.10, dig_in_speed_factor=.10, industrial_capacity_factory=-.02))]),
    ('guns', 'Начальник артиллерии', 30, [
        ('kuzmin', 'Дмитрий Кузьмин-Караваев', dict(army_artillery_defence_factor=.05, industrial_capacity_factory=-.03)),
        ('sergei', 'Вел. кн. Сергей Михайлович', dict(army_artillery_attack_factor=.06, industrial_capacity_factory=-.03)),
        ('manikovsky', 'Алексей Маниковский', dict(industrial_capacity_factory=.05, army_artillery_attack_factor=.03, command_power_gain_mult=-.05)),
        ('barsukov', 'Евгений Барсуков', dict(army_artillery_attack_factor=.08, supply_consumption_factor=.04))]),
    ('roads', 'Начальник сообщений', 30, [
        ('ronzhin', 'Сергей Ронжин', dict(production_speed_rail_way_factor=.05, supply_consumption_factor=.02)),
        ('tikhmenev', 'Николай Тихменев', dict(supply_node_range=.05, army_speed_factor=.02, production_speed_rail_way_factor=-.05)),
        ('kislyakov', 'Владимир Кисляков', dict(production_speed_rail_way_factor=.15, supply_node_range=-.03)),
        ('dobryshin', 'Филипп Добрышин', dict(out_of_supply_factor=-.05, mobilization_speed=.05, army_speed_factor=-.02))]),
]
# Holders on 1 January 1916. The real chief of staff, Alekseev, is a general of the map, his later aide stands in for him.
STAFF_1916 = {'supreme': 'emperor', 'chief': 'klembovsky', 'quarter': 'pustovoitenko', 'general': 'belyaev', 'minister': 'polivanov',
              'guns': 'manikovsky', 'roads': 'ronzhin'}
# Holders on 1 March 1917. Belyaev, the last war minister of the emperor, is among the chiefs of the General Staff here, his predecessor stands in for him.
STAFF_1917 = {'supreme': 'emperor', 'chief': 'klembovsky', 'quarter': 'lukomsky', 'general': 'averyanov', 'minister': 'shuvaev',
              'guns': 'manikovsky', 'roads': 'tikhmenev'}
# Portraits that the generals already have.
PHOTO = {'nikolai': 'ND_grand_duke_nicholas', 'emperor': 'ND_nicholas_ii'}
# Photographs of the staff officers, <key>.jpg; sources.csv is laid out as in data/portraits.
FOLDER = os.path.join(os.path.dirname(portraits.FOLDER), 'staff')
with open(FOLDER + '/sources.csv', encoding='utf-8-sig', newline='') as table:
    SOURCES = {row['key']: row for row in csv.DictReader(table)}
W, H = 1000, 712
CARD_W, STEP, LEFT = 130, 138, 18
ROW, LOWER = 78, 428
OFFICER_W, OFFICER_STEP = 235, 242


def photo(key):
    if key in SOURCES:
        return 'GFX_nd_staff_photo_' + key
    return portraits.sprite(PHOTO.get(key, 'ND_staff_' + key))


def idea(post, key):
    return f'ND_staff_{post}_{key}'


def percent(name, value):
    text, positive = NAMES[name]
    good = (value > 0) == positive
    return f'{text}: §{"G" if good else "R"}{value * 100:+.0f}%§!'


def ideas():
    out = '# Written by tools/staff.py. Hidden: the officers are shown in the General Staff window.\nideas = {\n\thidden_ideas = {\n'
    for post, _, _, people in POSTS:
        for key, _, modifiers in people:
            # The throne falls in February; the whole imperial staff goes in October.
            fall = f'OR = {{ has_country_flag = {FEBRUARY} has_country_flag = {OCTOBER} }}' if key == 'emperor' else f'has_country_flag = {OCTOBER}'
            out += (f'\t\t{idea(post, key)} = {{\n\t\t\tallowed = {{ always = no }}\n\t\t\tallowed_civil_war = {{ always = no }}\n'
                    f'\t\t\tremoval_cost = -1\n\t\t\tcancel = {{ {fall} }}\n\t\t\tmodifier = {{\n'
                    + ''.join(f'\t\t\t\t{n} = {v:.2f}\n' for n, v in modifiers.items()) + '\t\t\t}\n\t\t}\n')
    return out + '\t}\n}\n'


def effects():
    out = '# Written by tools/staff.py. Scope: SOV.\n'
    for name, holders in (('nd_staff_setup', {post: people[0][0] for post, _, _, people in POSTS}), ('nd_staff_setup_1916', STAFF_1916), ('nd_staff_setup_1917', STAFF_1917)):
        out += f'\n{name} = {{\n\tset_variable = {{ {CHOSEN} = 1 }}\n\tadd_ideas = {{\n'
        out += ''.join(f'\t\t{idea(post, holders[post])}\n' for post, *_ in POSTS) + '\t}\n}\n'
    for post, _, _, people in POSTS:
        out += f'\nnd_staff_clear_{post} = {{\n' + ''.join(
            f'\tif = {{ limit = {{ has_idea = {idea(post, k)} }} remove_ideas = {idea(post, k)} }}\n' for k, *_ in people) + '}\n'
    return out


def gui_script():
    shown = 'original_tag = SOV\n\t\t\thas_global_flag = nd_scenario_1914\n\t\t\tNOT = { has_country_flag = ' + OCTOBER + ' }'
    out = f'''# Written by tools/staff.py.
scripted_gui = {{
	nd_staff_button_gui = {{
		context_type = player_context
		parent_window_token = top_bar
		window_name = "nd_staff_button_window"
		visible = {{
			{shown}
		}}
		effects = {{
			nd_staff_toggle_click = {{
				if = {{
					limit = {{ has_country_flag = {OPEN} }}
					clr_country_flag = {OPEN}
				}}
				else = {{ set_country_flag = {OPEN} }}
			}}
		}}
		ai_enabled = {{ always = no }}
	}}
	nd_staff_gui = {{
		context_type = player_context
		window_name = "nd_staff_window"
		visible = {{
			{shown}
			has_country_flag = {OPEN}
		}}
		effects = {{
			nd_staff_close_click = {{ clr_country_flag = {OPEN} }}
'''
    for i, _ in enumerate(POSTS, 1):
        out += f'\t\t\tnd_staff_post_{i}_click = {{ set_variable = {{ {CHOSEN} = {i} }} }}\n'
    for slot in range(4):
        out += f'\t\t\tnd_staff_hire_{slot + 1}_click = {{\n'
        for i, (post, _, cost, people) in enumerate(POSTS, 1):
            out += (f'\t\t\t\t{"if" if i == 1 else "else_if"} = {{\n\t\t\t\t\tlimit = {{ check_variable = {{ {CHOSEN} = {i} }} }}\n'
                    f'\t\t\t\t\tadd_command_power = -{cost}\n\t\t\t\t\tnd_staff_clear_{post} = yes\n'
                    f'\t\t\t\t\tadd_ideas = {idea(post, people[slot][0])}\n\t\t\t\t}}\n')
        out += '\t\t\t}\n'
    out += '\t\t}\n\t\ttriggers = {\n'
    for i, _ in enumerate(POSTS, 1):
        out += f'\t\t\tnd_staff_mark_{i}_visible = {{ check_variable = {{ {CHOSEN} = {i} }} }}\n'
    for slot in range(4):
        holds, can = '', ''
        for i, (post, _, cost, people) in enumerate(POSTS, 1):
            chosen = f'check_variable = {{ {CHOSEN} = {i} }}'
            key = people[slot][0]
            holds += f'\t\t\t\t\tAND = {{ {chosen} has_idea = {idea(post, key)} }}\n'
            crown = f' NOT = {{ has_country_flag = {FEBRUARY} }}' if key == 'emperor' else ''
            can += f'\t\t\t\t\tAND = {{ {chosen} command_power > {cost - 1} NOT = {{ has_idea = {idea(post, key)} }}{crown} }}\n'
        out += (f'\t\t\tnd_staff_hire_{slot + 1}_visible = {{\n\t\t\t\tNOT = {{ OR = {{\n{holds}\t\t\t\t}} }}\n\t\t\t}}\n'
                f'\t\t\tnd_staff_serves_{slot + 1}_visible = {{\n\t\t\t\tOR = {{\n{holds}\t\t\t\t}}\n\t\t\t}}\n'
                f'\t\t\tnd_staff_hire_{slot + 1}_click_enabled = {{\n\t\t\t\tOR = {{\n{can}\t\t\t\t}}\n\t\t\t}}\n')
    out += '\t\t}\n\t\tproperties = {\n'
    out += ''.join(f'\t\t\tnd_staff_post_{i}_photo = {{ image = "[get_staff_post_{i}_photo]" }}\n' for i in range(1, len(POSTS) + 1))
    out += ''.join(f'\t\t\tnd_staff_officer_{s}_photo = {{ image = "[get_staff_officer_{s}_photo]" }}\n' for s in range(1, 5))
    return out + '\t\t}\n\t\tai_enabled = { always = no }\n\t}\n}\n'


def scripted_loc():
    out = '# Written by tools/staff.py.\n'

    def text(name, options):
        nonlocal out
        out += f'defined_text = {{\n\tname = {name}\n'
        for trigger, value in options:
            out += '\ttext = {\n' + (f'\t\ttrigger = {{ {trigger} }}\n' if trigger else '') + f'\t\tlocalization_key = {value}\n\t}}\n'
        out += '}\n'
    for i, (post, _, _, people) in enumerate(POSTS, 1):
        held = [(f'has_idea = {idea(post, key)}', key) for key, *_ in people]
        text(f'get_staff_post_{i}_photo', [(t, photo(k)) for t, k in held] + [('', portraits.PLACEHOLDER)])
        text(f'get_staff_post_{i}_name', [(t, f'ND_staff_{k}') for t, k in held] + [('', 'ND_staff_vacant')])
        text(f'get_staff_post_{i}_bonus', [(t, f'ND_staff_{k}_bonus') for t, k in held] + [('', 'ND_staff_no_bonus')])
    for slot in range(4):
        keys = [(f'check_variable = {{ {CHOSEN} = {i} }}', people[slot][0]) for i, (*_, people) in enumerate(POSTS, 1)]
        # The last branch has no trigger so that the text is never empty.
        keys[-1] = ('', keys[-1][1])
        text(f'get_staff_officer_{slot + 1}_photo', [(t, photo(k)) for t, k in keys])
        text(f'get_staff_officer_{slot + 1}_name', [(t, f'ND_staff_{k}') for t, k in keys])
        text(f'get_staff_officer_{slot + 1}_bonus', [(t, f'ND_staff_{k}_bonus') for t, k in keys])
    chosen = [(f'check_variable = {{ {CHOSEN} = {i} }}', post) for i, (post, *_) in enumerate(POSTS, 1)]
    chosen[-1] = ('', chosen[-1][1])
    text('get_staff_chosen_post', [(t, f'ND_staff_title_{p}') for t, p in chosen])
    text('get_staff_chosen_cost', [(t, f'ND_staff_cost_{p}') for t, p in chosen])
    return out


def element(kind, name, x, y, indent=2, **values):
    pad = '\t' * indent
    return (f'{pad}{kind} = {{\n{pad}\tname = "{name}"\n{pad}\tposition = {{ x = {x} y = {y} }}\n'
            + ''.join(f'{pad}\t{k} = {v}\n' for k, v in values.items()) + f'{pad}}}\n')


def label(name, x, y, width, height, text, font='hoi_16mbs', align='center'):
    return element('instantTextBoxType', name, x, y, font=f'"{font}"', text=f'"{text}"', maxWidth=width,
                   maxHeight=height, format=align, alwaystransparent='yes')


def layout():
    """Positions of every element, also used by the preview."""
    icon = lambda name, x, y, sprite, **k: element('iconType', name, x, y, spriteType=f'"{sprite}"', **k)
    out = '''# Written by tools/staff.py.
guiTypes = {
	containerWindowType = {
		name = "nd_staff_button_window"
		position = { x = 1036 y = 4 }
		size = { width = 150 height = 34 }
'''
    out += element('buttonType', 'nd_staff_toggle', 0, 0, quadTextureSprite='"GFX_nd_staff_button"', buttonFont='"hoi_18mbs"',
                   buttonText='"ND_staff_open_button"', clicksound='click_default', pdx_tooltip='"ND_staff_open_tt"')
    out += f'''	}}
	containerWindowType = {{
		name = "nd_staff_window"
		orientation = center
		position = {{ x = {-W // 2} y = {-H // 2} }}
		size = {{ width = {W} height = {H} }}
		moveable = yes
		clipping = no
'''
    out += icon('nd_staff_back', 0, 0, 'GFX_nd_staff_window')
    out += label('nd_staff_title', 100, 22, W - 200, 40, 'ND_staff_window_title', 'hoi_36header')
    out += element('buttonType', 'nd_staff_close', W - 52, 20, quadTextureSprite='"GFX_closebutton"', clicksound='click_close', pdx_tooltip='"ND_staff_close_tt"')
    for i, (post, *_) in enumerate(POSTS, 1):
        x = LEFT + (i - 1) * STEP
        out += element('buttonType', f'nd_staff_post_{i}', x, ROW, quadTextureSprite='"GFX_nd_staff_card"', clicksound='click_default',
                       pdx_tooltip=f'"ND_staff_post_{i}_tt"')
        out += icon(f'nd_staff_mark_{i}', x, ROW, 'GFX_nd_staff_card_chosen', alwaystransparent='yes')
        out += label(f'nd_staff_post_{i}_title', x + 5, ROW + 8, CARD_W - 10, 40, f'ND_staff_title_{post}')
        out += icon(f'nd_staff_post_{i}_photo', x + 26, ROW + 52, portraits.PLACEHOLDER, scale=.5, alwaystransparent='yes')
        out += label(f'nd_staff_post_{i}_name', x + 5, ROW + 162, CARD_W - 10, 40, f'[get_staff_post_{i}_name]')
        out += label(f'nd_staff_post_{i}_bonus', x + 4, ROW + 206, CARD_W - 8, 100, f'[get_staff_post_{i}_bonus]')
    out += label('nd_staff_chosen_title', 30, LOWER - 28, W - 60, 26, 'ND_staff_choose', 'hoi_20bs')
    for s in range(1, 5):
        x = LEFT + (s - 1) * OFFICER_STEP
        out += icon(f'nd_staff_officer_{s}_card', x, LOWER, 'GFX_nd_staff_officer')
        out += icon(f'nd_staff_officer_{s}_photo', x + 10, LOWER + 12, portraits.PLACEHOLDER, scale=.6)
        out += label(f'nd_staff_officer_{s}_name', x + 108, LOWER + 14, 120, 120, f'[get_staff_officer_{s}_name]', 'hoi_18mbs')
        out += label(f'nd_staff_officer_{s}_bonus', x + 10, LOWER + 146, OFFICER_W - 20, 66, f'[get_staff_officer_{s}_bonus]')
        out += element('buttonType', f'nd_staff_hire_{s}', x + 42, LOWER + 222, quadTextureSprite='"GFX_nd_staff_button"',
                       buttonFont='"hoi_18mbs"', buttonText='"ND_staff_hire"', clicksound='click_default', pdx_tooltip='"ND_staff_hire_tt"')
        out += label(f'nd_staff_serves_{s}', x + 10, LOWER + 228, OFFICER_W - 20, 24, 'ND_staff_serves', 'hoi_18mbs')
    return out + '\t}\n}\n'


def localisation():
    d = {'ND_staff_window_title': 'Ставка и Генеральный штаб', 'ND_staff_open_button': 'Генштаб',
         'ND_staff_open_tt': 'Открыть или закрыть окно Генерального штаба Российской империи.',
         'ND_staff_close_tt': 'Закрыть', 'ND_staff_vacant': 'Вакантно', 'ND_staff_no_bonus': 'Нет бонусов',
         'ND_staff_choose': '[get_staff_chosen_post]: кандидаты', 'ND_staff_hire': 'Назначить: [get_staff_chosen_cost] £command_power',
         'ND_staff_hire_tt': 'Назначение на должность «[get_staff_chosen_post]» стоит §Y[get_staff_chosen_cost]§! командного ресурса. '
                             'Прежний офицер уходит вместе со своими бонусами и штрафами. Они действуют на всю армию.',
         'ND_staff_serves': '§YЗанимает должность§!',
         'nd_staff_category': 'Генеральный штаб', 'nd_staff_category_desc': 'Ставка и штабные должности. Замена офицера стоит командного ресурса.',
         'nd_staff_open_decision': 'Открыть Генеральный штаб', 'nd_staff_open_decision_desc': 'Показывает окно со штабными должностями и кандидатами.'}
    for i, (post, title, cost, people) in enumerate(POSTS, 1):
        d[f'ND_staff_title_{post}'], d[f'ND_staff_cost_{post}'] = title, str(cost)
        d[f'ND_staff_post_{i}_tt'] = f'§Y{title}§!\\n[get_staff_post_{i}_name]\\n[get_staff_post_{i}_bonus]\\n\\nНажми, чтобы увидеть кандидатов.'
        for key, name, modifiers in people:
            d[f'ND_staff_{key}'] = d[idea(post, key)] = name
            d[f'ND_staff_{key}_bonus'] = '\\n'.join(percent(n, v) for n, v in modifiers.items())
    return d


SPRITES = {'window': (W, H), 'button': (150, 34), 'card': (CARD_W, 310), 'card_chosen': (CARD_W, 310), 'officer': (OFFICER_W, 265)}


def picture(name):
    """Green cloth, aged paper and brass, drawn at double size."""
    w, h = SPRITES[name]
    brass, dark = '#b8985a', '#1c2a20'
    im = Image.new('RGBA', (w * 2, h * 2), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    box = lambda m, **k: d.rectangle((m * 2, m * 2, (w - m) * 2 - 1, (h - m) * 2 - 1), **k)
    if name == 'window':
        box(0, fill='#15201a')
        box(3, fill='#2c4032', outline=brass, width=6)
        box(9, outline='#7d683f', width=2)
        d.rectangle((40, 40, w * 2 - 40, 134), fill=dark, outline=brass, width=3)
        for x in (18, w - 18):
            for y in (18, h - 18):
                d.ellipse((x * 2 - 10, y * 2 - 10, x * 2 + 10, y * 2 + 10), fill=brass)
    elif name == 'button':
        box(0, fill='#23150e')
        box(1, fill='#5a2c1f', outline=brass, width=3)
    elif name == 'card_chosen':
        box(0, outline='#f0cf7a', width=6)
    else:
        box(0, fill='#121a15')
        box(1, fill='#35493a', outline='#8b7446', width=2)
        if name == 'card':
            d.rectangle((6, 6, w * 2 - 7, 98), fill=dark)
    return im.resize((w, h), Image.LANCZOS)


def write(w, loc, mod):
    w('common/ideas/nd_staff_ideas.txt', ideas())
    w('common/scripted_effects/nd_staff_effects.txt', effects())
    w('common/scripted_guis/nd_staff_scripted_gui.txt', gui_script())
    w('common/scripted_localisation/nd_staff_scripted_loc.txt', scripted_loc())
    w('interface/nd_staff.gui', layout())
    w('interface/nd_staff.gfx', 'spriteTypes = {\n' + ''.join(
        f'\tspriteType = {{\n\t\tname = "GFX_nd_staff_{n}"\n\t\ttexturefile = "gfx/interface/nd_staff/{n}.dds"\n'
        + ('\t\tnoOfFrames = 1\n\t\teffectFile = "gfx/FX/buttonstate.lua"\n' if n in ('button', 'card') else '') + '\t}\n' for n in [*SPRITES, *('photo_' + k for k in SOURCES)]) + '}\n')
    # The second way to open the window, in case another interface mod covers the button.
    w('common/decisions/categories/nd_staff_categories.txt', f'''nd_staff_category = {{
	icon = generic_political_actions
	allowed = {{ original_tag = SOV }}
	visible = {{ has_global_flag = nd_scenario_1914 NOT = {{ has_country_flag = {OCTOBER} }} }}
	priority = 90
}}''')
    w('common/decisions/nd_staff_decisions.txt', f'''nd_staff_category = {{
	nd_staff_open_decision = {{
		icon = generic_political_discourse
		allowed = {{ original_tag = SOV }}
		visible = {{ is_ai = no NOT = {{ has_country_flag = {OPEN} }} }}
		cost = 0
		ai_will_do = {{ base = 0 }}
		complete_effect = {{ set_country_flag = {OPEN} }}
	}}
}}''')
    loc('localisation/russian/nd_staff_l_russian.yml', localisation())
    os.makedirs(f'{mod}/gfx/interface/nd_staff', exist_ok=True)
    for name in SPRITES:
        picture(name).save(f'{mod}/gfx/interface/nd_staff/{name}.dds')
    for key in SOURCES:
        with Image.open(f'{FOLDER}/{key}.jpg') as source:
            source.convert('L').convert('RGBA').resize(portraits.LARGE, Image.LANCZOS).save(f'{mod}/gfx/interface/nd_staff/photo_{key}.dds')

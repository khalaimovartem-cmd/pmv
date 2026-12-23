"""Active abilities of commanders, paid with command power like the base game's Last Stand.

ABILITIES is the whole table; write() makes the ability file, icons, sprites and texts.
Syntax and variables follow common/abilities/generic_leader_abilities.txt of game 1.20.
`cost` is counted for every battalion of the army, `hours` and `cooldown` are in hours.
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

FOLDER = 'gfx/interface/abilitylist'
# Vanilla conditions for the computer: enough battles, and how they are going (0 lost, 1 won).
ATTACK = ('check_variable = { num_units_offensive_combats > 6 }', 'set_temp_variable = { temp = avg_offensive_combat_status }')
DEFENCE = ('check_variable = { num_units_defensive_combats > 6 }', 'set_temp_variable = { temp = avg_defensive_combat_status }')

ABILITIES = {
    'nd_gas_attack': dict(
        name='Газовая атака', tech='nd_gas_1915', stock=('nd_gas_equipment', 100),
        desc='Химические команды открывают баллоны, и облако идёт на окопы противника. На равнине и против укреплений '
             'удар сильнее, в лесу и на болоте газ застаивается и мешает своим. Ветер может повернуть, поэтому растут и собственные потери.',
        cost=0.18, hours=96, cooldown=336, sound='command_power_ability_offensive',
        modifiers={'offence': 0.15, 'breakthrough_factor': 0.15, 'str_damage_multiplier': 0.15},
        terrain={'plains': 0.1, 'fort': 0.15, 'forest': -0.1, 'marsh': -0.1},
        ai=(15, *ATTACK, 'check_variable = { temp > 0.35 }', 'check_variable = { temp < 0.75 }')),
    'nd_hurricane_fire': dict(
        name='Ураганный огонь', tech='nd_drumfire_1916',
        desc='Все орудия армии бьют по узкому участку с предельной скоростью. Артиллерия намного сильнее и разрушает '
             'укрепления, но снаряды уходят эшелонами, и снабжения нужно больше.',
        cost=0.18, hours=120, cooldown=240, sound='command_power_ability_offensive',
        modifiers={'army_artillery_attack_factor': 0.3, 'fortification_damage': 1.0, 'supply_consumption_factor': 0.3},
        terrain={'fort': 0.1},
        ai=(20, *ATTACK, 'check_variable = { temp > 0.35 }', 'check_variable = { temp < 0.75 }')),
    'nd_storm_groups': dict(
        name='Штурмовые группы', tech='nd_assault_troops_1916', stock=('nd_assault_equipment', 100),
        desc='Отборные группы с гранатами просачиваются через первую линию и обходят узлы сопротивления. Прорыв сильнее, '
             'в окопах и городе легче наступать, войска меньше устают на марше. Лучшие солдаты гибнут первыми.',
        cost=0.2, hours=120, cooldown=240, sound='command_power_ability_offensive',
        modifiers={'breakthrough_factor': 0.3, 'org_loss_when_moving': -0.15, 'str_damage_multiplier': 0.3},
        terrain={'fort': 0.1, 'urban': 0.1},
        ai=(20, *ATTACK, 'check_variable = { temp > 0.5 }')),
    'nd_night_raids': dict(
        name='Ночные поиски', tech='nd_trench_raids_1915',
        desc='Небольшие партии каждую ночь ходят за пленными и режут проволоку. Ночные атаки и разведка лучше, после атаки '
             'войска возвращаются в свои окопы и сохраняют укреплённость. Для большого прорыва приём не годится.',
        cost=0.08, hours=168, sound='command_power_ability_defensive',
        modifiers={'land_night_attack': 0.25, 'recon_factor': 0.25, 'dont_lose_dig_in_on_attack': 1.0, 'breakthrough_factor': -0.15},
        ai=(30, *ATTACK, 'check_variable = { temp < 0.45 }')),
    'nd_cavalry_raid': dict(
        name='Конный рейд', tech='nd_cavalry_1914',
        desc='Конница уходит в отрыв от пехоты, чтобы расширить прорыв или нагнать отходящего противника. Кавалерия быстрее '
             'и сильнее в атаке, армия лучше знает обстановку. Обозы не успевают, снабжения нужно больше.',
        cost=0.1, hours=168, cooldown=168, sound='command_power_ability_offensive',
        modifiers={'modifier_army_sub_unit_cavalry_speed_factor': 0.2, 'cavalry_attack_factor': 0.2, 'recon_factor': 0.15,
                   'supply_consumption_factor': 0.1},
        ai=(30, *ATTACK, 'check_variable = { temp > 0.65 }')),
    'nd_planned_withdrawal': dict(
        name='Планомерный отход',
        desc='Армия отходит по приказу, а не бежит: арьергарды держат дороги, раненых и обозы вывозят заранее. Отступление '
             'быстрее, марш меньше расстраивает войска, часть раненых возвращается в строй. Наступать в это время почти нельзя.',
        cost=0.1, hours=168, sound='command_power_ability_defensive',
        modifiers={'army_retreat_speed_factor': 0.3, 'org_loss_when_moving': -0.2, 'casualty_trickleback': 0.04, 'offence': -0.25},
        ai=(20, *DEFENCE, 'check_variable = { temp < 0.25 }')),
}


def definition(key, a):
    out = [f'\t{key} = {{', f'\t\tname = {key.upper()}', f'\t\tdesc = {key.upper()}_DESC', f'\t\tsound_effect = {a["sound"]}',
           '\t\ttype = army_leader', '', '\t\tallowed = {', '\t\t\tis_leading_army_group = no', '\t\t\tis_border_war = no']
    if 'tech' in a:
        out.append(f'\t\t\tOWNER = {{ has_tech = {a["tech"]} }}')
    if 'stock' in a:
        # The price leaves the stockpile at once. The flag keeps the running ability allowed after that.
        kind, amount = a['stock']
        out += ['\t\t\tOR = {', f'\t\t\t\thas_character_flag = {key}_active',
                f'\t\t\t\tOWNER = {{ has_equipment = {{ {kind} > {amount - 1} }} }}', '\t\t\t}']
    out += ['\t\t}', '', f'\t\tcost = {a["cost"]}', f'\t\tduration = {a["hours"]}']
    if 'cooldown' in a:
        out.append(f'\t\tcooldown = {a["cooldown"]}')
    out += ['', '\t\tunit_modifiers = {', *(f'\t\t\t{k} = {v}' for k, v in a['modifiers'].items()),
            *(f'\t\t\t{k} = {{ attack = {v} }}' for k, v in a.get('terrain', {}).items()), '\t\t}', '']
    if 'stock' in a:
        days = math.ceil(a['hours'] / 24) + 1
        out += ['\t\tone_time_effect = {', f'\t\t\thidden_effect = {{ set_character_flag = {{ flag = {key}_active days = {days} value = 1 }} }}',
                f'\t\t\tOWNER = {{ add_equipment_to_stockpile = {{ type = {kind} amount = -{amount} }} }}', '\t\t}', '']
    power, *checks = a['ai']
    out += ['\t\tai_will_do = {', '\t\t\tfactor = -1', '\t\t\tmodifier = {', f'\t\t\t\tFROM = {{ command_power > {power} }}',
            *(f'\t\t\t\t{c}' for c in checks), '\t\t\t\tadd = 2', '\t\t\t}', '\t\t}', '\t}']
    return '\n'.join(out)


# ================================================================ icons, 33x33 as in the base game
S = 16
GOLD, PALE, SHADE = '#c49a58', '#f0d49a', '#6d4c26'


class Icon:
    def __init__(self):
        self.image = Image.new('RGBA', (33 * S, 33 * S))
        self.pen = ImageDraw.Draw(self.image)

    def poly(self, color, *points):
        self.pen.polygon([(x * S, y * S) for x, y in points], fill=color)

    def disc(self, color, x, y, rx, ry=None):
        ry = ry or rx
        self.pen.ellipse([v * S for v in (x - rx, y - ry, x + rx, y + ry)], fill=color)

    def line(self, color, width, *points):
        self.pen.line([(x * S, y * S) for x, y in points], fill=color, width=round(width * S), joint='curve')
        for x, y in (points[0], points[-1]):
            self.disc(color, x, y, width / 2)

    def wreath(self):
        for side in (-1, 1):
            for i in range(9):
                t = math.radians(82 - i * 17)
                x, y = 16.5 + side * 13.2 * math.cos(t), 17.5 + 11.5 * math.sin(t)
                tilt = math.atan2(-math.cos(t), side * -math.sin(t) * -1) + side * .5
                dx, dy = 2.7 * math.cos(tilt), 2.7 * math.sin(tilt)
                self.poly('#8a6a3a', (x - dx, y - dy), (x - dy * .45, y + dx * .45), (x + dx, y + dy), (x + dy * .45, y - dx * .45))

    def finish(self):
        """Dark outline, metal light from above, soft shadow."""
        alpha = self.image.getchannel('A')
        shadow = alpha.filter(ImageFilter.MaxFilter(2 * (S // 2) + 1)).filter(ImageFilter.GaussianBlur(S * .5))
        out = Image.new('RGBA', self.image.size, (14, 10, 6, 0))
        out.putalpha(shadow.point(lambda v: v * 230 // 255))
        light = Image.linear_gradient('L').resize(self.image.size).point(lambda v: 255 - v * 90 // 255)
        rgb = Image.composite(self.image.convert('RGB'), Image.new('RGB', self.image.size), light)
        rgb.putalpha(alpha)
        out.alpha_composite(rgb)
        return out.convert('RGBa').resize((33, 33), Image.LANCZOS).convert('RGBA')


def gas(a):  # gas mask
    a.disc(GOLD, 16.5, 13, 8.2, 9)
    for x in (12.8, 20.2):
        a.disc(SHADE, x, 12, 3.3)
        a.disc(PALE, x, 12, 2)
    a.poly(GOLD, (13, 19), (20, 19), (20, 28), (13, 28))
    a.line(SHADE, .9, (13, 22), (20, 22))
    a.line(SHADE, .9, (13, 25), (20, 25))


def fire(a):  # three shells over a burst
    a.poly(PALE, *[(16.5 + r * math.cos(math.pi * i / 9), 25 + r * .7 * math.sin(math.pi * i / 9)) for i in range(18) for r in [(10, 5)[i % 2]]])
    for x, y in ((9.5, 5), (16.5, 2), (23.5, 5)):
        a.poly(GOLD, (x - 2.2, y), (x + 2.2, y), (x + 2.2, y + 11), (x, y + 16), (x - 2.2, y + 11))
        a.line(SHADE, .9, (x - 2, y + 3), (x + 2, y + 3))


def storm(a):  # stick grenades crossed under a helmet
    for s in (-1, 1):
        a.line(GOLD, 2, (16.5 - s * 8, 29), (16.5 + s * 5, 17))
        a.line(PALE, 4.6, (16.5 + s * 4.5, 17.5), (16.5 + s * 8, 14.2))
    a.pen.pieslice([v * S for v in (8.5, 2, 24.5, 20)], 180, 360, fill=GOLD)
    a.poly(GOLD, (6.5, 11), (26.5, 11), (25.5, 14), (7.5, 14))
    a.line(SHADE, .8, (8, 11), (25, 11))


def night(a):  # crescent and a trench knife
    a.disc(PALE, 15, 13, 9.5)
    a.disc((0, 0, 0, 0), 19.5, 10.5, 8.3)
    a.poly(GOLD, (24.5, 6), (26.5, 9), (17, 22), (14.5, 20))
    a.line(SHADE, 1.6, (12.5, 18.6), (18.6, 23.4))
    a.line(GOLD, 3, (14.6, 22.2), (10.5, 27.8))


def horse(a):  # horse head
    a.poly(GOLD, (12, 3), (15, 5.5), (20, 7), (25, 15), (24.5, 18), (21.5, 18.5), (17.5, 15.5), (19.5, 22), (22, 28), (8.5, 28), (8, 18), (9.5, 9))
    a.poly(SHADE, (12, 3), (9.5, 9), (8, 18), (8.5, 28), (10.8, 28), (10.4, 18), (12, 10))
    a.disc(SHADE, 17.4, 10.3, 1.1)
    a.line(PALE, .9, (15.5, 7), (17, 15), (22.6, 13.5))


def retreat(a):  # shield with an arrow back
    a.poly(GOLD, (16.5, 3), (25, 6), (24.5, 17), (16.5, 27.5), (8.5, 17), (8, 6))
    a.poly(SHADE, (10.2, 14), (16.2, 8), (16.2, 11.6), (22.6, 11.6), (22.6, 16.4), (16.2, 16.4), (16.2, 20))


ART = dict(zip(ABILITIES, (gas, fire, storm, night, horse, retreat), strict=True))


def render(key):
    icon = Icon()
    icon.wreath()
    front = Icon()
    ART[key](front)
    # A dark gap between the wreath and the emblem.
    gap = front.image.getchannel('A').filter(ImageFilter.MaxFilter(S + 1))
    icon.image.paste((0, 0, 0, 0), mask=gap)
    icon.image.alpha_composite(front.image)
    return icon.finish()


def sprites():
    out = ['spriteTypes = {']
    for key in ABILITIES:
        path = f'{FOLDER}/{key}.dds'
        out.append(f'''	spriteType = {{
		name = "GFX_ability_{key}"
		texturefile = "{path}"
	}}
	SpriteType = {{
		name = "GFX_ability_{key}_animated"
		texturefile = "{path}"
		effectFile = "gfx/FX/buttonstate.lua"
		animation = {{
			animationmaskfile = "{path}"
			animationtexturefile = "gfx/interface/focusview/titlebar/focus_completed_texture.dds"
			animationrotation = 0.0
			animationlooping = yes
			animationtime = 26.0
			animationdelay = 0.0
			animationblendmode = "add"
			animationtype = "scrolling"
			animationrotationoffset = {{ x = 0.0 y = 0.0 }}
			animationtexturescale = {{ x = 1.0 y = 1.0 }}
		}}
		legacy_lazy_load = no
	}}''')
    return '\n'.join(out + ['}'])


def write(w, loc, mod):
    w('common/abilities/nd_leader_abilities.txt', '# Written by tools/abilities.py\nability = {\n'
      + '\n\n'.join(definition(k, a) for k, a in ABILITIES.items()) + '\n}\n')
    w('interface/nd_abilities.gfx', sprites())
    texts = {}
    for key, a in ABILITIES.items():
        texts[key.upper()] = a['name']
        texts[f'{key.upper()}_DESC'] = a['desc']
    loc('localisation/russian/nd_abilities_l_russian.yml', texts)
    os.makedirs(f'{mod}/{FOLDER}', exist_ok=True)
    for key in ABILITIES:
        render(key).save(f'{mod}/{FOLDER}/{key}.dds')

"""Opening conditions of the Russian focuses: control of states and flags set by events.

States are looked up by city name in data/map/cities.csv, so rerun gen.py after
the city list changes. No focus may depend on a calendar date.
"""
import csv, os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
with open(ROOT + '/data/map/cities.csv', encoding='utf-8-sig') as f:
    CITIES = {r['city']: int(r['id']) for r in csv.DictReader(f, delimiter=';')}


def city(*names):
    """State id of the first of the named cities that is on the map."""
    for name in names:
        if name in CITIES:
            return CITIES[name]
    raise KeyError(f'none of these cities is on the map: {names}')


# A condition is a pair: game script, Russian text for the table.
def holds(*names):
    """Russia controls at least one of the cities."""
    script = [f'controls_state = {city(n)}' for n in names]
    if len(names) == 1:
        return script[0], names[0] + ' под контролем'
    return 'OR = {\n' + '\n'.join(script) + '\n}', 'под контролем хотя бы один город: ' + ', '.join(names)


def lost(*names):
    """At least one of the cities is not under Russian control."""
    script = [f'NOT = {{ controls_state = {city(n)} }}' for n in names]
    if len(names) == 1:
        return script[0], names[0] + ' не под контролем'
    return 'OR = {\n' + '\n'.join(script) + '\n}', 'потерян хотя бы один город: ' + ', '.join(names)


def either(*conds):
    return 'OR = {\n' + '\n'.join(s for s, _ in conds) + '\n}', ' ИЛИ '.join(f'({t})' for _, t in conds)


TIPS = {}  # tooltip key -> Russian text


def tip(key, text, script):
    TIPS['nd_rus_need_' + key] = text
    return f'custom_trigger_tooltip = {{\ntooltip = nd_rus_need_{key}\n{script}\n}}', text


def event(flag, title):
    return tip(flag, f'Произошло событие «{title}»', f'has_country_flag = nd_rus_{flag}')


def war(tag, name):
    return f'has_war_with = {tag}', 'война: ' + name


LVOV_TAKEN = event('lvov_taken', 'Взятие Львова')
SHELLS = event('shell_crisis', 'Снарядный голод')
SALIENT = event('salient_broken', 'Прорыв в Польше')
DUMA = event('duma_crisis', 'Дума требует перемен')
COMMAND = event('command_crisis', 'Вопрос о Верховном командовании')
SARIKAMISH = event('sarikamish', 'Сарыкамыш')
AVERTED = event('february_averted', 'Беспорядки улеглись')
APRIL = event('april_crisis', 'Апрельский кризис')
JUNE_FAILED = event('june_failed', 'Провал июньского наступления')
OCTOBER_AVERTED = event('october_averted', 'Большевики отступают')
BREAD = tip('food_crisis', 'Действует национальный дух «Продовольственный кризис»', 'has_idea = ND_RUS_food_crisis')
SHELLS_EASED = tip('shells_eased', 'Снарядный голод ослаблен: нет духа «Снарядный голод III»', 'NOT = { has_idea = ND_RUS_shell_hunger_3 }')
AT_WAR = ('has_war = yes', 'Россия воюет')
VOLHYNIA = ('Луцк', 'Ровно', 'Тарнополь')
GALICIA_1917 = ('Тарнополь', 'Каменец-Подольский', 'Проскуров', 'Ровно')


def tension(n):
    return tip(f'tension_{n}', f'Революционное напряжение не ниже {n}', f'check_variable = {{ nd_rus_tension > {n - 1} }}')


def trust(n):
    return tip(f'trust_{n}', f'Доверие армии не ниже {n}', f'check_variable = {{ nd_rus_army_trust > {n - 1} }}')


def done(focus, name):
    return f'has_completed_focus = ND_RUS_{focus}', f'завершён фокус «{name}»'


COND = {
    # war
    'caucasus_front': [war('TUR', 'Османская империя')],
    'straits': [war('TUR', 'Османская империя'), holds('Одесса'), holds('Севастополь')],
    'erzurum': [war('TUR', 'Османская империя'), SARIKAMISH, holds('Севастополь')],
    # opens in any course of the war: either the Vistula line holds or the breakthrough has happened
    'warsaw_ivangorod': [either(holds('Варшава', 'Ивангород'), SALIENT)],
    'carpathian_battle': [LVOV_TAKEN, holds('Львов')],
    'strategic_defence': [either(SHELLS, SALIENT)],
    'great_retreat': [SALIENT],
    # a winning Russia goes on through this one, a losing one through great_retreat
    'hold_fortresses': [holds('Модлин', 'Ивангород', 'Осовец', 'Ковно', 'Брест-Литовск')],
    'tsar_stavka': [COMMAND],
    'grand_duke_stavka': [COMMAND],
    'brusilov': [war('AUS', 'Австро-Венгрия'), holds(*VOLHYNIA), SHELLS_EASED],
    'western_front_strike': [war('GER', 'Германия'), holds('Минск', 'Двинск'), SHELLS_EASED],
    'romanian_front': [('ROM = { has_war_with = AUS }', 'Румыния воюет с Австро-Венгрией'), holds('Кишинёв', 'Измаил')],
    'campaign_1917': [AT_WAR, holds('Рига', 'Двинск'), holds('Минск'), holds('Киев')],
    # economy
    'arkhangelsk_port': [holds('Санкт-Петербург'), holds('Тихвин')],
    'murman_railway': [SHELLS, holds('Санкт-Петербург'), holds('Лодейное Поле')],
    'special_council': [DUMA],
    'zemgor': [either(SALIENT, DUMA)],
    'evacuate_industry': [SALIENT, holds('Рига', 'Варшава')],
    'heavy_artillery': [holds('Санкт-Петербург')],
    'motor_plants': [holds('Москва' if 'Москва' in CITIES else 'Смоленск')],
    'grain_levy': [BREAD],
    'free_grain': [BREAD],
    # politics
    'polish_appeal': [holds('Варшава', 'Лодзь', 'Люблин')],
    'national_units': [holds('Рига', 'Двинск'), either(SALIENT, lost('Либава', 'Митава', 'Шавли'))],
    'progressive_bloc': [DUMA],
    'prorogue_duma': [DUMA],
    'responsible_ministry': [COMMAND, holds('Санкт-Петербург')],
    'sturmer_cabinet': [COMMAND],
    'okhrana': [holds('Санкт-Петербург')],
    'turkestan_draft': [tip('losses', 'Потери превысили 1 000 000 человек или в резерве меньше 200 000',
                            'OR = {\ncasualties_k > 1000\nhas_manpower < 200000\n}')],
    'remove_rasputin': [COMMAND, tension(40)],
    'petrograd_garrison': [holds('Санкт-Петербург'), trust(30)],
    'separate_peace': [war('GER', 'Германия'), either(lost('Варшава', 'Рига', 'Киев'), BREAD)],
    'empire_endured': [AVERTED],
    # revolution
    'coalition_government': [either(APRIL, done('democratic_peace', 'Мир без аннексий'))],
    'june_offensive': [AT_WAR, holds(*GALICIA_1917)],
    'july_days': [holds('Санкт-Петербург'), either(JUNE_FAILED, done('hold_the_front', 'Держать фронт'))],
    'kornilov': [either(lost('Рига'), tension(50))],
    'proclaim_republic': [holds('Санкт-Петербург')],
    'last_offensive': [AT_WAR],
    'constituent_assembly': [OCTOBER_AVERTED, holds('Санкт-Петербург')],
    'brest_peace': [war('GER', 'Германия')],
    # civil war
    'moscow_capital': [holds('Москва')],
    'goelro': [holds('Москва'), tip('second_year', 'Идёт второй год Советской власти или война закончилась', 'OR = {\nhas_war = no\ncheck_variable = { nd_rus_soviet_months > 12 }\n}')],
    'nep': [tip('third_year', 'Идёт третий год Советской власти', 'check_variable = { nd_rus_soviet_months > 24 }')],
    'red_cavalry': [holds('Елец', 'Старый Оскол')],
    'against_denikin': [war('WRS', 'Белое движение')],
    'perekop': [war('WRS', 'Белое движение')],
    'to_warsaw': [war('POL', 'Польша')],
}

# Historical AI takes the other branch when its own cannot open.
AI_FALLBACK = {
    'strategic_defence': f'NOT = {{ controls_state = {city("Львов")} }}\ncheck_variable = {{ nd_rus_war_months > 5 }}',
    'hold_fortresses': 'NOT = { has_country_flag = nd_rus_salient_broken }\ncheck_variable = { nd_rus_war_months > 12 }',
    'western_front_strike': '\n'.join(f'NOT = {{ controls_state = {city(n)} }}' for n in VOLHYNIA),
    'hold_the_front': '\n'.join(f'NOT = {{ controls_state = {city(n)} }}' for n in GALICIA_1917),
}

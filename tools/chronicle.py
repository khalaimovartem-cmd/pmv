"""Chronicle: events illustrated with historical photographs.

Called at the end of build.py. Photographs lie in data/chronicle, their origin
and copyright status in data/chronicle/sources.csv. A picture is only cropped,
resized and converted, its content is never changed.
"""
import csv, datetime, os, re

from PIL import Image

import scenario_1916
import scenario_1917
from conditions import city

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = ROOT + '/data/chronicle'
START = datetime.date(1914, 8, 6)
SIZES = {'news': (397, 153), 'report': (210, 176)}  # vanilla news and country event pictures

# Pictures for the events defined in build.py, neutrals.py, gen.py and gen_trees.py.
EXISTING = {
    'nd_1914.1': 'goeben', 'nd_1914.2': 'romania', 'nd_1914.4': 'italy', 'nd_1914.5': 'bulgaria',
    'nd_rus.1': 'shells', 'nd_rus.3': 'warsaw', 'nd_rus.7': 'refugees', 'nd_rus.8': 'bread',
    'nd_rus.11': 'june_1917', 'nd_rus.12': 'turkestan', 'nd_rus.13': 'april_1917', 'nd_rus.14': 'lvov',
    'nd_rus.15': 'gorlice', 'nd_rus.16': 'stavka', 'nd_rus.17': 'duma', 'nd_rus.18': 'sarikamish',
    'nd_rus.20': 'february', 'nd_rus.21': 'nevsky', 'nd_rus.22': 'october', 'nd_rus.23': 'kerensky',
    'nd_rus.30': 'kaiser', 'nd_rus.31': 'brest', 'nd_rus.32': 'brest', 'nd_rus.33': 'kaiser', 'nd_rus.34': 'brest',
    # German reinforcements
    'nd_1914.30': 'hindenburg', 'nd_1914.31': 'hindenburg', 'nd_1914.32': 'warsaw', 'nd_1914.33': 'warsaw',
    'nd_1914.34': 'warsaw', 'nd_1914.35': 'gorlice', 'nd_1914.36': 'gorlice', 'nd_1914.37': 'gorlice',
    'nd_1914.38': 'bucharest', 'nd_1914.39': 'gorlice',
    # focus trees
    'nd_ger.1': 'hindenburg', 'nd_ger.2': 'marne', 'nd_ger.3': 'kaiser', 'nd_ger.4': 'lusitania',
    'nd_ger.5': 'turnip_winter', 'nd_ger.6': 'reichstag', 'nd_ger.7': 'november_1918', 'nd_ger.8': 'america',
    'nd_ger.30': 'kaiser', 'nd_ger.31': 'brest', 'nd_ger.32': 'kaiser',
    'nd_aus.1': 'lvov', 'nd_aus.3': 'emperor_karl', 'nd_aus.4': 'franz_joseph', 'nd_aus.5': 'emperor_karl',
    'nd_aus.30': 'emperor_karl', 'nd_aus.31': 'emperor_karl', 'nd_aus.32': 'emperor_karl',
    'nd_ser.1': 'kolubara', 'nd_ser.2': 'typhus', 'nd_ser.3': 'bulgaria', 'nd_ser.4': 'serbian_retreat',
    'nd_rom.1': 'king_carol', 'nd_rom.2': 'jassy', 'nd_rom.3': 'marasesti_veterans', 'nd_rom.5': 'june_1917',
    'nd_rom.30': 'chisinau_guard', 'nd_rom.31': 'chisinau_guard', 'nd_rom.32': 'october',
    'nd_bul.1': 'bulgarian_women', 'nd_bul.2': 'bulgarian_gunners', 'nd_bul.3': 'bulgarian_prisoners',
    'nd_bul.30': 'brest', 'nd_bul.31': 'brest', 'nd_bul.32': 'bulgarian_gunners',
    'nd_ita.1': 'milan_crowd', 'nd_ita.2': 'caporetto', 'nd_ita.3': 'milan_crowd',
    'nd_ita.30': 'italy', 'nd_ita.31': 'italy', 'nd_ita.32': 'dannunzio',
}


def held(tag, *names):
    return ' '.join(f'{city(n)} = {{ is_controlled_by = {tag} }}' for n in names)


def taken(name, *tags):
    return f'{city(name)} = {{ OR = {{ ' + ' '.join(f'is_controlled_by = {t}' for t in tags) + ' } }'


def war(a, b):
    return f'{a} = {{ has_war_with = {b} }}'


ENTENTE = 'OR = { tag = SOV is_in_faction_with = SOV }'
CENTRAL = 'OR = { tag = GER is_in_faction_with = GER }'
NEUTRAL = ('NOT = { tag = SOV } NOT = { is_in_faction_with = SOV } '
           'NOT = { tag = GER } NOT = { is_in_faction_with = GER }')
UP, DOWN = 'add_war_support = 0.02', 'add_war_support = -0.02'


def sides(entente, central, neutral, entente_effect='', central_effect=''):
    """One answer for each camp. Every country sees exactly one of them."""
    return [(entente, ENTENTE, entente_effect), (central, CENTRAL, central_effect), (neutral, NEUTRAL, '')]


# id: (picture, recipient, date or None, condition, title, text, answers)
# Recipient None is a news event for every country. A dated event checks its
# condition once on that day. An undated one fires as soon as the condition is
# true: it is checked when a state changes hands and every month.
D = datetime.date
EVENTS = {
    1: ('kryuchkov', 'SOV', D(1914, 8, 14), war('SOV', 'GER'), 'Казак Козьма Крючков',
        'Четверо донских казаков схватились с германским кавалерийским разъездом у польского местечка. '
        'Приказный Крючков получил множество ран, но остался в строю. Ему вручён первый солдатский '
        'Георгиевский крест этой войны, и его портрет печатают на плакатах и папиросных коробках.',
        [('Герой для всей страны', '', UP)]),
    2: ('insterburg', None, None, war('SOV', 'GER') + ' ' + held('SOV', 'Инстербург'), 'Русские в Инстербурге',
        'Русские войска вошли в Инстербург. По дорогам Восточной Пруссии на запад тянутся повозки беженцев, '
        'а в Берлине впервые говорят об опасности на востоке.',
        sides('Дорога на Кёнигсберг открыта', 'Пруссию нужно спасать', 'Война пришла и в Германию', UP, DOWN)),
    3: ('cer', None, D(1914, 8, 24), war('AUS', 'SER') + ' ' + held('SER', 'Белград'), 'Победа на горе Цер',
        'Сербская армия отбросила австро-венгерские войска за Дрину. Это первая победа союзников в войне. '
        'В Вене ждали короткой карательной экспедиции, а получили новый фронт.',
        sides('Слава сербскому оружию', 'Мы ещё вернёмся', 'Маленькая страна выстояла', UP, DOWN)),
    4: ('tannenberg', None, D(1914, 8, 31), war('SOV', 'GER') + ' ' + held('GER', 'Танненберг', 'Алленштейн', 'Ортельсбург'),
        'Катастрофа под Танненбергом',
        'Русская 2-я армия окружена в лесах Восточной Пруссии. Десятки тысяч солдат попали в плен, '
        'генерал Самсонов застрелился. В Германии Гинденбурга и Людендорфа чествуют как спасителей отечества.',
        sides('Вечная память', 'Восточная Пруссия спасена', 'Страшная цена поспешности', DOWN, UP)),
    5: ('marne', None, D(1914, 9, 12), 'country_exists = GER', 'Чудо на Марне',
        'Французы и британцы остановили германское наступление у самого Парижа. '
        'Армии зарываются в землю, и надежды на скорую победу на западе больше нет.',
        sides('Париж спасён', 'Придётся воевать на два фронта', 'Война затягивается', UP, DOWN)),
    6: ('muromets', 'SOV', D(1914, 12, 23), 'has_war = yes', 'Эскадра воздушных кораблей',
        'Четырёхмоторные «Илья Муромец» инженера Сикорского сведены в отдельную эскадру. '
        'Это первое в мире соединение тяжёлых бомбардировщиков.',
        [('Пусть летают дальше и выше', '', 'army_experience = 5')]),
    7: ('truce', None, D(1914, 12, 26), 'country_exists = GER', 'Рождество в окопах',
        'На западном фронте британские и германские солдаты вышли на ничейную землю. Они меняются табаком, '
        'хоронят убитых и поют рождественские песни. Штабы требуют немедленно это прекратить.',
        sides('Завтра снова в бой', 'Завтра снова в бой', 'Если бы так и осталось')),
    8: ('przemysl', None, None, war('SOV', 'AUS') + ' ' + held('SOV', 'Перемышль'), 'Пал Перемышль',
        'Сильнейшая крепость Австро-Венгрии в руках русских войск. Форты взорваны, склады разграблены, '
        'по дорогам на восток идут колонны пленных.',
        sides('Путь в Карпаты открыт', 'Галиция истекает кровью', 'Крепости больше не спасают', UP, DOWN)),
    9: ('ypres', None, D(1915, 4, 23), 'country_exists = GER', 'Жёлтое облако у Ипра',
        'Германские войска выпустили из баллонов хлор. Облако накрыло французские траншеи, '
        'и солдаты бежали или задыхались на месте. Химическое оружие впервые применено в таких масштабах.',
        sides('Нам нужны противогазы', 'Война не знает правил', 'Чем это кончится?', 'army_experience = 3', '')),
    10: ('gallipoli', None, D(1915, 4, 26), war('TUR', 'SOV'), 'Высадка в Галлиполи',
         'Британские, французские, австралийские и новозеландские части высадились на берегах Дарданелл. '
         'Турецкая пехота держит высоты, и десант прижат к узкой полосе пляжей.',
         sides('Удержать плацдарм', 'Проливы не сдадим', 'Ещё один фронт')),
    11: ('lusitania', None, D(1915, 5, 8), 'country_exists = GER', 'Гибель «Лузитании»',
         'Германская подводная лодка торпедировала у берегов Ирландии пассажирский лайнер. '
         'Погибло почти 1200 человек, среди них больше сотни американцев. Вашингтон требует объяснений.',
         sides('Мы этого не забудем', 'На борту был военный груз', 'Море больше не безопасно', UP, '')),
    12: ('osowiec', None, D(1915, 8, 6), war('SOV', 'GER') + ' ' + held('SOV', 'Осовец'), 'Атака мертвецов',
         'На рассвете германские войска пустили на крепость Осовец облако хлора. '
         'Когда пехота пошла занимать окопы, навстречу ей поднялись отравленные газом защитники. '
         'Их контратака обратила наступавших в бегство.',
         sides('Осовец не сдаётся', 'Невозможно поверить', 'Рассказ облетит весь мир', UP, DOWN)),
    13: ('belgrade', None, None, war('AUS', 'SER') + ' ' + taken('Белград', 'AUS', 'GER'), 'Белград взят',
         'После обстрела и переправы через Дунай и Саву войска Центральных держав заняли сербскую столицу. '
         'Бои шли за каждую улицу.',
         sides('Сербия ещё сражается', 'Сараево отомщено', 'Город в руинах', DOWN, UP)),
    15: ('erzurum', None, None, 'SOV = { has_completed_focus = ND_RUS_erzurum }', 'Штурм Эрзерума',
         'Кавказская армия Юденича взяла Эрзерум. В мороз и метель пехота поднялась на форты, '
         'которые считались неприступными.',
         sides('Слава кавказцам', 'Анатолия под угрозой', 'Зимой, в горах!', UP, DOWN)),
    16: ('verdun', None, D(1916, 2, 22), 'country_exists = GER', 'Верден',
         'Больше тысячи германских орудий обрушили огонь на французскую крепость. '
         'Фалькенхайн рассчитывает обескровить Францию. Союзники просят Россию ударить на востоке.',
         sides('Они не пройдут', 'Франция истечёт кровью', 'Мясорубка')),
    17: ('jutland', None, D(1916, 6, 2), 'country_exists = GER', 'Ютландское сражение',
         'В Северном море сошлись британский и германский линейные флоты. Британцы потеряли больше кораблей, '
         'но германский флот вернулся в базы, и блокада продолжается.',
         sides('Море осталось за союзниками', 'Мы потопили больше', 'Каждый считает себя победителем')),
    18: ('brusilov', None, None, 'SOV = { has_completed_focus = ND_RUS_brusilov }', 'Брусиловский прорыв',
         'Юго-Западный фронт атаковал сразу на многих участках. После короткой и точной '
         'артиллерийской подготовки пехота прорвала австро-венгерские позиции.',
         sides('Вперёд, на Ковель!', 'Срочно нужны резервы', 'Русская армия оправилась', UP, DOWN)),
    19: ('tank', None, D(1916, 9, 16), 'country_exists = GER', 'Стальные чудовища на Сомме',
         'Британцы пустили в бой бронированные машины на гусеницах. Половина их сломалась или застряла, '
         'но там, где они дошли, пехота бежала из окопов. Для секретности их называли «цистернами», tanks.',
         sides('Нам бы такие', 'Нужны бронебойные пули', 'Новая эпоха войны', 'army_experience = 3', 'army_experience = 3')),
    20: ('bucharest', None, None, war('ROM', 'GER') + ' ' + taken('Бухарест', 'GER', 'AUS', 'BUL'), 'Макензен в Бухаресте',
         'Войска Центральных держав вошли в столицу Румынии. '
         'Берлину и Вене достались зерно и часть нефтяных промыслов, хотя многие скважины успели сжечь.',
         sides('Фронт стал длиннее', 'Хлеб и нефть', 'Бухарест выбрал неудачный час', DOWN, UP)),
    21: ('rasputin', 'SOV', None, 'SOV = { has_completed_focus = ND_RUS_remove_rasputin }', 'Убийство Распутина',
         'Тело Григория Распутина нашли в Малой Невке. Среди заговорщиков князь Юсупов, '
         'великий князь Дмитрий Павлович и депутат Пуришкевич. В столице поздравляют друг друга, при дворе траур.',
         [('Старца больше нет', '', 'add_political_power = 10')]),
    # The flag is set by the German focus on unrestricted submarine warfare, effects are in nd_ger.8.
    23: ('america', None, None, 'GER = { has_country_flag = nd_ger_america }', 'Америка вступает в войну',
         'Конгресс США объявил войну Германии. Поводом стали неограниченная подводная война и перехваченная '
         'телеграмма Циммермана. Пройдёт не меньше года, прежде чем во Францию прибудет большая американская армия.',
         sides('Нужно дождаться американцев', 'Нужно победить раньше', 'Война стала по-настоящему мировой')),
    24: ('womens_battalion', 'SOV', D(1917, 7, 4),
         'has_country_flag = nd_rus_february_happened NOT = { has_country_flag = nd_rus_october_happened } has_war = yes',
         'Женский батальон смерти',
         'Мария Бочкарёва, крестьянка с боевыми наградами, собрала батальон из добровольцев-женщин. '
         'Петроград провожает его на фронт. Временное правительство надеется пристыдить уставших солдат.',
         [('Они идут первыми', '', UP)]),
    25: ('riga', None, None, war('SOV', 'GER') + ' ' + taken('Рига', 'GER', 'AUS'), 'Германские войска в Риге',
         'Германские части вошли в Ригу. Дорога на Петроград стала короче, '
         'а русские войска отходят на север вдоль шоссе.',
         sides('Столица под угрозой', 'Балтика становится нашей', 'Кто остановит их дальше?', DOWN, UP)),
    26: ('caporetto', None, None, war('AUS', 'ITA') + ' ' + taken('Удине', 'AUS', 'GER'), 'Капоретто',
         'Итальянский фронт на Изонцо рухнул. Удине занят, дороги забиты отступающими войсками и беженцами, '
         'пленных считают десятками тысяч.',
         sides('Держаться на Пьяве', 'Прорыв удался', 'Италия на краю пропасти', DOWN, UP)),
    27: ('influenza', None, D(1918, 10, 15), 'has_war = yes', 'Испанка',
         'Новый грипп убивает молодых и здоровых людей. Госпитали переполнены, войска обеих сторон не успевают '
         'хоронить умерших. Газеты воюющих стран молчат, а нейтральная Испания пишет открыто, и болезнь назвали в её честь.',
         sides('Беречь людей', 'Беречь людей', 'От неё не спасёт нейтралитет', 'add_stability = -0.02', 'add_stability = -0.02')),
}
TOLD = {23: 'GER'}  # this country already has its own event on the subject
CHECK = 100  # hidden event nd_chron.(100 + n) checks the condition of dated event n


def pictures():
    with open(DATA + '/sources.csv', encoding='utf-8-sig', newline='') as f:
        return {r['key']: r for r in csv.DictReader(f)}


def crop(image, size, frame, focus):
    """The largest window of the needed proportions around the focus point.

    The frame cuts off margins and captions. All coordinates are fractions of the image or of the frame.
    """
    (w, h), (left, top, right, bottom) = image.size, frame
    image = image.crop((round(left * w), round(top * h), round(right * w), round(bottom * h)))
    (w, h), ratio = image.size, size[0] / size[1]
    cw, ch = min(w, h * ratio), min(h, w / ratio)
    x = min(max(focus[0] * w - cw / 2, 0), w - cw)
    y = min(max(focus[1] * h - ch / 2, 0), h - ch)
    return image.resize(size, Image.LANCZOS, box=(x, y, x + cw, y + ch))


def fire(n):
    recipient = EVENTS[n][1]
    return f'{recipient} = {{ country_event = {{ id = nd_chron.{n} }} }}' if recipient else f'news_event = {{ id = nd_chron.{n} }}'


def events():
    text = '# Generated by tools/chronicle.py\nadd_namespace = nd_chron\n'
    for n, (picture, recipient, date, condition, _, _, answers) in EVENTS.items():
        kind = 'report' if recipient else 'news'
        text += (f'\n{"country" if recipient else "news"}_event = {{\n\tid = nd_chron.{n}\n\ttitle = nd_chron.{n}.t\n'
                 f'\tdesc = nd_chron.{n}.d\n\tpicture = GFX_nd_{kind}_{picture}\n\tis_triggered_only = yes\n')
        if not recipient:
            text += '\tmajor = yes\n'
        if n in TOLD:
            text += f'\tshow_major = {{ NOT = {{ tag = {TOLD[n]} }} }}\n'
        for letter, (_, trigger, effect) in zip('abc', answers):
            text += f'\n\toption = {{\n\t\tname = nd_chron.{n}.{letter}\n'
            text += f'\t\ttrigger = {{ {trigger} }}\n' if trigger else ''
            text += f'\t\t{effect}\n' if effect else ''
            text += '\t}\n'
        text += '}\n'
        if date:
            scope = f'{recipient} = {{ {condition} }}' if recipient else condition
            text += (f'\ncountry_event = {{\n\tid = nd_chron.{CHECK + n}\n\thidden = yes\n\tis_triggered_only = yes\n'
                     f'\timmediate = {{\n\t\tif = {{\n\t\t\tlimit = {{ {scope} }}\n\t\t\t{fire(n)}\n\t\t}}\n\t}}\n}}\n')
    return text


def effects():
    text = '# Generated by tools/chronicle.py. Scope of all effects: SOV.\n'
    for start, name in ((START, 'nd_chronicle_schedule'), (scenario_1916.START_DATE, 'nd_chronicle_schedule_1916'),
                        (scenario_1917.START_DATE, 'nd_chronicle_schedule_1917')):
        text += f'{name} = {{\n'
        for n, event in EVENTS.items():
            if event[2] and event[2] >= start:
                text += f'\tcountry_event = {{ id = nd_chron.{CHECK + n} days = {(event[2] - start).days} }} # {event[2]}\n'
        told = {scenario_1916.START_DATE: scenario_1916.CHRONICLE_TOLD, scenario_1917.START_DATE: scenario_1917.CHRONICLE_TOLD}.get(start, ())
        text += ''.join(f'\tset_global_flag = nd_chronicle_{n}\n' for n in told)
        text += '}\n\n'
    text += 'nd_chronicle_check = {\n'
    for n, event in EVENTS.items():
        if not event[2]:
            text += (f'\tif = {{\n\t\tlimit = {{\n\t\t\tNOT = {{ has_global_flag = nd_chronicle_{n} }}\n\t\t\t{event[3]}\n\t\t}}\n'
                     f'\t\tset_global_flag = nd_chronicle_{n}\n\t\t{fire(n)}\n\t}}\n')
    return text + '}\n'


ON_ACTIONS = '''# Generated by tools/chronicle.py
on_actions = {
	on_startup = {
		effect = {
			if = {
				limit = {
					has_start_date < 1914.12.31
					NOT = { has_global_flag = nd_chronicle_started }
				}
				set_global_flag = nd_chronicle_started
				SOV = { nd_chronicle_schedule = yes }
			}
			if = {
				limit = {
					has_start_date > 1915.12.31
					has_start_date < 1917.1.1
					NOT = { has_global_flag = nd_chronicle_started }
				}
				set_global_flag = nd_chronicle_started
				SOV = { nd_chronicle_schedule_1916 = yes }
			}
			if = {
				limit = {
					has_start_date > 1917.1.1
					NOT = { has_global_flag = nd_chronicle_started }
				}
				set_global_flag = nd_chronicle_started
				SOV = { nd_chronicle_schedule_1917 = yes }
			}
		}
	}
	on_monthly_SOV = {
		effect = {
			if = {
				limit = { has_global_flag = nd_chronicle_started }
				nd_chronicle_check = yes
			}
		}
	}
	on_state_control_changed = {
		effect = {
			if = {
				limit = { has_global_flag = nd_chronicle_started }
				SOV = { nd_chronicle_check = yes }
			}
		}
	}
}
'''


def localisation():
    result = {}
    for n, (_, _, _, _, title, text, answers) in EVENTS.items():
        result[f'nd_chron.{n}.t'], result[f'nd_chron.{n}.d'] = title, text
        for letter, answer in zip('abc', answers):
            result[f'nd_chron.{n}.{letter}'] = answer[0]
    return result


def illustrate(mod):
    """Add the picture line to the events written by the other scripts."""
    left = set(EXISTING)
    for name in ('nd_1914', 'nd_rus', 'nd_ger', 'nd_aus', 'nd_ser', 'nd_rom', 'nd_bul', 'nd_ita'):
        path = f'{mod}/events/{name}_events.txt'
        with open(path, encoding='utf-8') as f:
            text = f.read()

        def add(match):
            left.discard(match[2])
            return f'{match[1]}\tpicture = GFX_nd_report_{EXISTING[match[2]]}\n' if match[2] in EXISTING else match[0]
        # The focus trees name some pictures themselves once the sprites exist. This table decides.
        text = re.sub(r'\tpicture = GFX_nd_report_\w+\n', '', text)
        text = re.sub(r'(\tdesc = (nd_\w+\.\d+)\.d\n)', add, text)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(text)
    assert not left, f'no such events: {left}'


def build(mod, write, write_loc):
    table = pictures()
    used = sorted({('report' if e[1] else 'news', e[0]) for e in EVENTS.values()} | {('report', p) for p in EXISTING.values()})
    os.makedirs(mod + '/gfx/event_pictures/ND', exist_ok=True)
    sprites = 'spriteTypes = {\n'
    for kind, key in used:
        row = table[key]
        image = Image.open(f'{DATA}/{row["file"]}').convert('RGB')
        path = f'gfx/event_pictures/ND/nd_{kind}_{key}.dds'
        crop(image, SIZES[kind], [float(row[c]) for c in ('left', 'top', 'right', 'bottom')],
             [float(row[c]) for c in ('focus_x', 'focus_y')]).convert('RGBA').save(f'{mod}/{path}')
        sprites += f'\tspriteType = {{\n\t\tname = "GFX_nd_{kind}_{key}"\n\t\ttexturefile = "{path}"\n\t}}\n'
    write('interface/nd_chronicle.gfx', sprites + '}\n')
    write('events/nd_chronicle_events.txt', events())
    write('common/scripted_effects/nd_chronicle_effects.txt', effects())
    write('common/on_actions/nd_chronicle_on_actions.txt', ON_ACTIONS)
    write_loc('localisation/russian/nd_chronicle_l_russian.yml', localisation())
    illustrate(mod)
    print('chronicle', len(EVENTS), 'events,', len(used), 'pictures')

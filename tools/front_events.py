"""The living front: events with a choice for the countries at war.

Called near the end of build.py. Every month a country at war may get one event from EVENTS,
picked at random among those whose condition is true. HOLIDAYS come on their days, and the
answers of both sides of the wire decide how the truce ends.
Photographs: data/chronicle/sources.csv, see chronicle.py.
"""
from conditions import city

NS = 'nd_front'
IDEAS, TIPS = {}, {}
MEN, WORK, MORALE = 'generic_manpower_bonus', 'generic_production_bonus', 'generic_morale_bonus'


# ---------------------------------------------------------------- effects
def lines(*parts):
    return '\n'.join(p for p in parts if p)


def pp(v): return f'add_political_power = {v}'
def ws(v): return f'add_war_support = {v}'
def stab(v): return f'add_stability = {v}'
def men(v): return f'add_manpower = {v}'
def xp(v): return f'army_experience = {v}'
def cp(v): return f'add_command_power = {v}'


def stock(kind, amount, tag):
    return f'add_equipment_to_stockpile = {{ type = {kind} amount = {amount} producer = {tag} }}'


def tip(key, name, value, good):
    """A line in the tooltip for a change of a national scale."""
    key = f'nd_front_{key}_{"up" if value > 0 else "down"}_{abs(value)}'
    TIPS[key] = f'{name}: §{"G" if (value > 0) == good else "R"}{"+" if value > 0 else "−"}{abs(value)}§!'
    return f'custom_effect_tooltip = {key}'


def rus(tension=0, trust=0):
    return lines(tip('tension', 'Революционное напряжение', tension, False) if tension else '',
                 tip('trust', 'Доверие армии', trust, True) if trust else '',
                 'hidden_effect = {', f'set_temp_variable = {{ nd_tension_change = {tension} }}',
                 f'set_temp_variable = {{ nd_trust_change = {trust} }}', 'nd_rus_change_crisis = yes', '}')


def scale(var, effect, key, name, good):
    def change(value):
        return lines(tip(key, name, value, good), 'hidden_effect = {', f'set_temp_variable = {{ {var} = {value} }}', f'{effect} = yes', '}')
    return change


ger = scale('nd_ger_change', 'nd_ger_change_crisis', 'exhaustion', 'Истощение тыла', False)
aus = scale('nd_aus_change', 'nd_aus_change_crisis', 'discord', 'Национальный раздор', False)
ser = scale('nd_ser_change', 'nd_ser_change_crisis', 'spirit', 'Стойкость', True)


def idea(key, days, name, text, picture=MORALE, **modifiers):
    """A national spirit that goes away by itself."""
    known = IDEAS.setdefault('ND_FRONT_' + key, (name, text, picture, modifiers))
    assert known == (name, text, picture, modifiers), key
    name = 'ND_FRONT_' + key
    return (f'if = {{ limit = {{ NOT = {{ has_idea = {name} }} }} add_timed_idea = {{ idea = {name} days = {days} }} }} '
            f'else = {{ modify_timed_idea = {{ idea = {name} days = {days} }} }}')


# ---------------------------------------------------------------- conditions
def between(start, end):
    return f'date > {start} date < {end}'


def any_of(*conditions):
    return 'OR = { ' + ' '.join(f'AND = {{ {c} }}' for c in conditions) + ' }'


def lost(*names):
    return ' '.join(f'NOT = {{ controls_state = {city(n)} }}' for n in names)


WINTER = any_of(*(between(f'{y}.11.1', f'{y + 1}.3.20') for y in range(1914, 1920)))
SPRING = any_of(*(between(f'{y}.3.1', f'{y}.5.1') for y in range(1915, 1920)))
FEBRUARY, OCTOBER = 'has_country_flag = nd_rus_february_happened', 'has_country_flag = nd_rus_october_happened'
TSAR = f'NOT = {{ {FEBRUARY} }} NOT = {{ {OCTOBER} }}'
PROVISIONAL = f'{FEBRUARY} NOT = {{ {OCTOBER} }}'
SOVIET_FREE = f'NOT = {{ {OCTOBER} }}'
RASPUTIN = f'{TSAR} NOT = {{ has_completed_focus = ND_RUS_remove_rasputin }} NOT = {{ has_global_flag = nd_scenario_1917 }}'
EASTERN = 'has_war_with = SOV'
GER_CROWN = 'NOT = { has_country_flag = nd_ger_revolution }'
AUS_CROWN = 'NOT = { has_country_flag = nd_aus_collapse }'
OTHERS = 'ITA ROM BUL TUR MNT'.split()
EVERYONE = ['SOV', 'GER', 'AUS', 'SER'] + OTHERS

# ---------------------------------------------------------------- spirits used by several events
quiet_front = idea('quiet_front', 20, 'Тихий фронт', 'Солдаты обеих сторон помнят, что вчера не стреляли.', army_morale_factor=0.05, army_attack_factor=-0.08)
fraternization = idea('fraternization', 60, 'Братания', 'Полки ходят друг к другу в гости и не хотят наступать.', army_attack_factor=-0.12, army_morale_factor=-0.05)
baths = idea('baths', 120, 'Бани и вошебойки', 'Эпидемия отступает, но поезда и дрова уходят на стирку.', WORK, attrition=-0.05, consumer_goods_factor=0.01)
quarantine = idea('quarantine', 60, 'Карантин', 'Отпуска отменены, пополнения сидят в бараках по две недели.', MEN, land_reinforce_rate=-0.01, conscription_factor=-0.03)
epidemic = idea('epidemic', 75, 'Эпидемия в войсках', 'Больных в полках больше, чем раненых.', MORALE, army_org_factor=-0.04, attrition=0.05)
tribunals = idea('tribunals', 90, 'Полевые суды', 'Строй держится на страхе.', MORALE, army_org_factor=0.04, army_morale_factor=-0.05)
shell_ration = idea('shell_ration', 120, 'Лимит снарядов', 'Батарея получает несколько выстрелов в день, остальное только по приказу.', WORK, army_artillery_attack_factor=-0.10, supply_consumption_factor=-0.05)
home_leave = idea('home_leave', 45, 'Полки в отпуске', 'Каждый десятый уехал домой.', MEN, army_org_factor=-0.04, army_morale_factor=0.06)

# ---------------------------------------------------------------- events
# id: (country or list of countries, picture, weight, condition, months of rest before it may come again or 0 for a single time,
#      title, text, answers)
# An answer: (text, chance for the AI, effects)
EVENTS = {
    # ---- Russia
    1: ('SOV', 'guns_rus', 40, f'{TSAR} has_country_flag = nd_rus_shell_crisis NOT = {{ has_completed_focus = ND_RUS_shell_program }}', 0,
        'Три снаряда на орудие в день',
        'Батареям запрещено отвечать на огонь без разрешения штаба дивизии. Пехота сидит под германскими гаубицами '
        'и спрашивает, где же наша артиллерия. Главное артиллерийское управление просит решить, откуда брать снаряды.',
        [('Беречь каждый выстрел', 50, lines(shell_ration, rus(trust=-3))),
         ('Вывезти запасы из крепостей', 25, lines(stock('artillery_equipment_1', 120, 'SOV'), idea(
             'bare_forts', 180, 'Пустые крепости', 'Погреба крепостей отданы полевой армии.', WORK, army_core_defence_factor=-0.05))),
         ('Заказать за границей за золото', 25, lines(pp(-60), idea(
             'foreign_shells', 150, 'Заграничные снаряды', 'Пароходы идут кружным путём, но идут.', WORK, army_artillery_attack_factor=0.10, consumer_goods_factor=0.02)))]),
    2: ('SOV', 'rifles', 35, f'{TSAR} {between("1914.12.1", "1916.8.1")}', 0, 'Одна винтовка на троих',
        'Маршевые роты приходят на фронт без оружия. Безоружные ждут в задней траншее, пока освободится винтовка убитого. '
        'На заводах работают в три смены, но до осени винтовок не хватит.',
        [('Посылать как есть', 35, lines(men(30000), rus(trust=-5))),
         ('Держать роты в тылу, пока нет оружия', 30, lines(quarantine, rus(trust=3))),
         ('Купить у японцев «арисаки»', 35, lines(pp(-50), stock('infantry_equipment_0', 6000, 'SOV')))]),
    3: ('SOV', 'ypres', 30, f'{SOVIET_FREE} has_war_with = GER date > 1915.6.1', 0, 'Маска профессора Зелинского',
        'Хлор приходит перед рассветом, и марлевые повязки от него почти не спасают. Химик Николай Зелинский предлагает маску '
        'с активированным углём. Начальник санитарной части принц Ольденбургский стоит за маску Горного института: её уже делают.',
        [('Проверить на себе и заказать маску Зелинского', 60, lines(pp(-40), idea(
            'zelinsky_mask', 365, 'Маска Зелинского', 'Уголь держит хлор и фосген. Окопы больше не бросают при первом облаке.', WORK, army_defence_factor=0.04))),
         ('Брать то, что уже делают', 30, lines(pp(-15), idea(
             'mining_mask', 180, 'Маска Горного института', 'Известь быстро выдыхается, но это лучше марли.', WORK, army_defence_factor=0.02))),
         ('Отвести роты с низин и ждать ветра', 10, lines(men(-8000), rus(trust=-3)))]),
    4: ('SOV', 'epidemic_rus', 25, f'{SOVIET_FREE} {WINTER}', 12, 'Сыпной тиф',
        'С пленными и беженцами по железным дорогам едет сыпной тиф. В теплушках нет ни бань, ни чистого белья, '
        'и врачи снимают с поездов мёртвых. Полки просят дров, мыла и прачечные отряды.',
        [('Поезда-бани и прачечные на каждую дивизию', 45, lines(pp(-35), baths, rus(trust=2))),
         ('Карантин и никаких отпусков', 35, lines(quarantine, rus(tension=1))),
         ('Писать в сводках «прочие потери»', 20, lines(men(-25000), epidemic, rus(trust=-3)))]),
    5: ('SOV', 'deserters', 30, f'{TSAR} check_variable = {{ nd_rus_war_months > 5 }} check_variable = {{ nd_rus_army_trust < 60 }}', 14, 'Самострелы и бегуны',
        'В лазаретах всё больше раненных в левую кисть. С эшелонов прыгают на ходу, а в тылу целые деревни прячут беглых. '
        'Командиры корпусов просят права судить на месте.',
        [('Полевые суды', 40, lines(tribunals, rus(trust=-4))),
         ('Лишать семьи беглецов пайка', 25, lines(men(15000), rus(tension=3))),
         ('Простить тех, кто вернётся сам', 35, lines(men(25000), ws(-0.02), rus(trust=3)))]),
    6: ('SOV', 'rasputin_court', 30, f'{RASPUTIN} has_country_flag = nd_rus_duma_crisis', 0, 'Записки старца',
        'Просители часами стоят на лестнице дома на Гороховой. Распутин раздаёт каракули «милой, дорогой, прими», и министры их читают. '
        'Депутаты говорят, что посты в правительстве назначает сибирский мужик.',
        [('Старец молится за наследника, не троньте его', 60, lines(pp(40), rus(tension=4))),
         ('Отправить его домой, в Покровское', 15, lines(pp(-40), stab(-0.02), rus(tension=-4))),
         ('Запретить газетам называть его имя', 25, lines(pp(-15), rus(tension=1)))]),
    7: ('SOV', 'bread', 30, f'{RASPUTIN} OR = {{ has_country_flag = nd_rus_rail_crisis has_country_flag = nd_rus_command_crisis }}', 0, 'Три дня только хлеб',
        'Распутин советует через императрицу: остановить на три дня пассажирские поезда и везти в столицу одну муку, масло и сахар. '
        'Инженеры путей сообщения возражают, что узлы и так забиты, а вагонов нет.',
        [('Пусть едут мука и масло', 45, lines(idea(
            'food_trains', 30, 'Хлебные поезда', 'Дороги заняты продовольствием для столиц.', WORK, supply_consumption_factor=0.08), rus(tension=-4))),
         ('Дорогами управляют инженеры', 40, lines(pp(-10), rus(tension=2, trust=1))),
         ('Дать вагоны, но без шума о том, кто посоветовал', 15, lines(pp(-35), rus(tension=-2)))]),
    8: ('SOV', 'tsaritsa', 35, f'{RASPUTIN} has_war_with = AUS OR = {{ has_completed_focus = ND_RUS_brusilov date > 1916.8.1 }} has_country_flag = nd_rus_command_crisis', 0,
        '«Наш Друг просит остановить наступление»',
        'Императрица пишет в Ставку почти каждый день. Теперь она передаёт просьбу Распутина прекратить атаки: гвардия тает в болотах, '
        'а успеха нет. Генералы ждут приказа и не верят, что его диктуют из Царского Села.',
        [('Остановить атаки и беречь людей', 45, lines(men(15000), idea(
            'halted_offensive', 45, 'Наступление остановлено', 'Полки закрепляются там, где застал приказ.', MORALE, army_attack_factor=-0.08, army_defence_factor=0.05), rus(trust=-4))),
         ('Продолжать. Армией командует Ставка', 45, lines(ws(0.01), xp(10), rus(tension=1, trust=2))),
         ('Попросить не писать о войне', 10, lines(pp(-30), rus(tension=-2, trust=2)))]),
    9: ('SOV', 'spies', 35, f'{TSAR} controls_state = {city("Варшава")} {between("1915.2.15", "1915.10.1")}', 0, 'Дело полковника Мясоедова',
        'Жандармского полковника Мясоедова обвиняют в шпионаже. Улик почти нет, но он знаком с военным министром, '
        'а после поражения в Августовских лесах стране нужен виноватый.',
        [('Повесить в Варшавской цитадели', 60, lines(ws(0.03), rus(trust=-3))),
         ('Судить открыто и по закону', 20, lines(pp(-25), ws(-0.01), rus(trust=3))),
         ('Искать немцев и дальше, начиная с колонистов', 20, lines(pp(30), stab(-0.03)))]),
    10: ('SOV', 'burned_village', 40, f'{TSAR} has_country_flag = nd_rus_salient_broken has_war_with = GER OR = {{ NOT = {{ has_global_flag = nd_scenario_1916 }} {lost("Минск")} }}', 0, 'Выжженная земля',
         'Войска отходят. В штабах вспоминают 1812 год и предлагают жечь хлеб, угонять скот и уводить жителей. '
         'На дорогах уже стоят телеги беженцев, и ни одна губерния не готова их принять.',
         [('Жечь и уводить людей', 55, lines(rus(tension=4), 'GER = { ' + idea(
             'scorched_land', 120, 'Выжженная земля', 'Впереди ни хлеба, ни крыш, ни колодцев.', WORK, supply_consumption_factor=0.08, attrition=0.05) + ' }')),
          ('Не трогать мирных жителей', 25, lines(stab(0.02), 'GER = { add_political_power = 40 }')),
          ('Вывезти паровозы, станки и колокола', 20, lines(pp(-30), idea(
              'evacuated_goods', 120, 'Вывезенное добро', 'Станки ставят прямо под открытым небом.', WORK, industrial_capacity_factory=0.04)))]),
    11: ('SOV', 'pow_work', 25, f'{TSAR} casualties_k > 100 has_war_with = AUS', 0, 'Миллион лишних рук',
         'Пленных австрийцев столько, что лагеря за Волгой переполнены. Помещики просят работников, строители Мурманской дороги тоже, '
         'а киевские чехи уверяют, что их земляки готовы воевать за Россию.',
         [('На поля, хлеб важнее', 45, lines(rus(tension=-3), stab(0.01))),
          ('На дорогу к Мурману', 30, lines(stab(-0.01), idea(
              'pow_railway', 240, 'Пленные на стройке', 'Насыпь ложится на болото и на кости.', WORK, production_speed_rail_way_factor=0.20))),
          ('Кто хочет, в Чешскую дружину', 25, lines(men(12000), xp(5), 'AUS = { ' + aus(2).replace('\n', ' ') + ' }'))]),
    12: ('SOV', 'harvest', 25, f'{SOVIET_FREE} {SPRING}', 12, 'Письма о пашне',
         '«Лошадь взяли, работать некому, приезжай хоть на две недели». Такие письма идут в каждую роту. '
         'Солдаты читают их вслух, и ротные просят отпустить людей на посевную.',
         [('Отпустить на две недели', 40, lines(home_leave, rus(tension=-4, trust=2))),
          ('Никаких отпусков до победы', 35, lines(xp(5), rus(tension=2, trust=-3))),
          ('Отпуск только георгиевским кавалерам', 25, lines(ws(0.01), rus(tension=-1)))]),
    13: ('SOV', 'committees', 45, f'{PROVISIONAL} has_war = yes', 0, 'Полк голосует',
         'Полковой комитет поставил на голосование приказ о смене в первой линии. За двести человек, против тысяча. '
         'Соседи ждут, чем кончится: завтра голосовать будут они.',
         [('Послать министра уговаривать', 45, lines(pp(-25), ws(0.02), rus(trust=2))),
          ('Окружить и разоружить', 20, lines(tribunals, rus(tension=4, trust=2))),
          ('Оставить полк в резерве', 35, lines(cp(-10), rus(trust=-3)))]),
    14: ('SOV', 'hospital_train', 25, f'{SOVIET_FREE} date > 1914.10.1', 0, 'Поезда с ранеными',
         'Санитарных поездов не хватает, раненых везут в товарных вагонах на соломе. Земства и Красный Крест просят отдать им эвакуацию. '
         'Военное ведомство не любит, когда о порядках в тылу рассказывают посторонние.',
         [('Отдать дело земствам', 50, lines(pp(-20), men(12000), rus(trust=3))),
          ('Справимся сами', 35, lines(pp(10), men(-8000), rus(trust=-3))),
          ('Реквизировать спальные вагоны', 15, lines(stab(-0.01), men(8000), rus(trust=2)))]),

    # ---- Germany
    30: ('GER', 'guns_ger', 35, f'{GER_CROWN} has_country_flag = nd_ger_shell_crisis {between("1914.10.1", "1916.6.1")}', 0, 'Гаубицы молчат',
         'Расход снарядов за месяц больше, чем за всю войну 1870 года. Батареи на востоке получают остатки после Фландрии. '
         'Обер-Ост просит снаряды сейчас, пока русские не закопались глубже.',
         [('Взять с западных складов', 45, lines(stock('artillery_equipment_1', 150, 'GER'), ger(2))),
          ('Переплавить колокола и медную посуду', 30, lines(stab(-0.02), idea(
              'melted_bells', 180, 'Переплавленные колокола', 'Вместо звона из литейных выходят взрыватели.', WORK, industrial_capacity_factory=0.05))),
          ('Экономить до лета', 25, shell_ration)]),
    31: ('GER', 'epidemic_ger', 25, f'{EASTERN} {WINTER}', 12, 'Вошь опаснее пули',
         'В занятых городах сыпной тиф, и первые случаи есть уже в ротах. Врачи требуют пропускать каждый отпускной поезд '
         'через вошебойку на границе, иначе болезнь придёт в Германию.',
         [('Построить станции на границе', 60, lines(pp(-30), baths, ger(-1))),
          ('Закрыть отпуска с востока', 25, lines(quarantine, ger(2))),
          ('Не поднимать паники', 15, lines(men(-20000), epidemic))]),
    32: ('GER', 'alsatians', 25, f'{EASTERN} {GER_CROWN} date > 1915.2.1', 0, 'Эльзасцы едут на восток',
         'Во Франции солдаты из Эльзаса и Лотарингии слишком часто пропадали без вести. Теперь их полками отправляют на русский фронт, '
         'где не к кому перебегать. Командиры не знают, доверять ли новичкам пулемёты.',
         [('Распределить поодиночке', 45, lines(men(12000), xp(3))),
          ('Оставить на работах в тылу', 30, idea(
              'labour_battalions', 120, 'Рабочие батальоны', 'Дороги и мосты чинят те, кому не дали винтовок.', WORK, production_speed_rail_way_factor=0.15)),
          ('Верить им, как всем остальным', 25, lines(stab(0.01), men(8000), ger(-1)))]),
    33: ('GER', 'food_parcel', 30, f'{EASTERN} {GER_CROWN} date > 1915.9.1', 0, 'Посылка с востока',
         'Солдаты отправляют домой муку, сало и яйца, купленные или просто взятые в литовских и польских деревнях. '
         'Интендантство возмущено: фронт ест хуже, а учёта нет никакого.',
         [('Не мешать, дома голодают', 50, lines(ger(-3), idea(
             'food_parcels', 90, 'Посылки домой', 'Всё, что можно съесть, уезжает в Германию.', WORK, supply_consumption_factor=0.05))),
          ('Запретить. Еда принадлежит армии', 25, lines(ws(-0.02), ger(2))),
          ('Собирать самим и делить по карточкам', 25, lines(pp(-25), ger(-2)))]),
    34: ('GER', 'winter_ger', 30, f'{EASTERN} {any_of(between("1914.10.1", "1915.2.1"), between("1915.10.1", "1916.2.1"), between("1916.10.1", "1917.2.1"))}', 0,
         'Генерал Мороз',
         'Сапоги раскисли, шинели примёрзли к брустверу. В полках меняют хлеб на русские валенки, а газеты объявили сбор шерстяных вещей.',
         [('Собирать шерсть по всей стране', 50, lines(ws(0.01), ger(1), idea(
             'wool_drive', 100, 'Зимняя помощь', 'Набрюшники, варежки и письма от незнакомых детей.', WORK, winter_attrition_factor=-0.15))),
          ('Реквизировать тулупы на месте', 30, lines(stab(-0.01), idea(
              'sheepskins', 100, 'Крестьянские тулупы', 'Рота похожа на обоз, зато не мёрзнет.', WORK, winter_attrition_factor=-0.10))),
          ('Зима скоро кончится', 20, lines(men(-12000), ws(-0.01)))]),
    35: ('GER', 'kowno', 30, f'{EASTERN} {GER_CROWN} OR = {{ controls_state = {city("Ковно")} controls_state = {city("Вильно")} controls_state = {city("Либава")} }}', 0, 'Паспорта для Литвы',
         'Штаб Востока завёл в занятых землях паспорта, налоги и пропуска между уездами. Крестьяне прячут лошадей в лесу, '
         'а в лесах уже собираются беглые пленные.',
         [('Реквизиции по твёрдому плану', 50, lines(ger(-2), stock('infantry_equipment_0', 1500, 'GER'), stab(-0.01))),
          ('Платить за хлеб и открыть школы', 25, lines(pp(-35), ger(-1), stab(0.01))),
          ('Прочесать леса', 25, lines(xp(8), men(-2000)))]),
    36: ('GER', 'deserters_ger', 25, f'{GER_CROWN} check_variable = {{ nd_ger_war_months > 23 }}', 14, 'Не вернулись из отпуска',
         'Из каждого отпускного поезда кто-нибудь исчезает. В больших городах беглые живут без карточек, а в казармах говорят, '
         'что за ещё одну зиму пусть платят те, кто начал.',
         [('Облавы на вокзалах', 45, lines(men(10000), ger(2))),
          ('Перевести на заводы, там тоже фронт', 30, lines(men(-10000), idea(
              'reclaimed_workers', 120, 'Отозванные рабочие', 'Токарь у станка полезнее, чем в каземате.', WORK, industrial_capacity_factory=0.04))),
          ('Дать всем по лишней неделе дома', 25, lines(home_leave, ger(-2)))]),
    37: ('GER', 'strike', 25, f'{GER_CROWN} check_variable = {{ nd_ger_exhaustion > 39 }}', 0, 'Женщины бьют витрины',
         'Очередь за картофелем простояла ночь и узнала, что картофеля нет. К полудню по улице летели камни. '
         'Полиция спрашивает, можно ли стрелять в солдатских жён.',
         [('Открыть военные склады', 40, lines(ger(-4), stock('support_equipment_1', -100, 'GER'), ws(0.01))),
          ('Вывести на улицу патрули', 40, lines(pp(15), stab(-0.02), ger(2))),
          ('Полевые кухни для бедных кварталов', 20, lines(pp(-40), ger(-3)))]),

    # ---- Austria-Hungary
    50: ('AUS', 'guns_aus', 30, f'{AUS_CROWN} {between("1914.10.15", "1916.6.1")}', 0, 'Пушки старше прислуги',
         'Стальных орудий не хватает, и на позиции везут бронзовые пушки семидесятых годов. Снаряды к ним старше наводчиков. '
         '«Шкода» обещает новые батареи, если ей дадут рабочих и уголь.',
         [('Всё отдать «Шкоде»', 45, lines(pp(-40), stock('artillery_equipment_1', 120, 'AUS'))),
          ('Попросить у немцев', 30, lines('GER = { add_political_power = 20 }', stock('artillery_equipment_1', 80, 'AUS'), aus(2))),
          ('Стрелять тем, что есть', 25, lines(shell_ration, xp(3)))]),
    51: ('AUS', 'epidemic_ger', 25, f'{AUS_CROWN} {EASTERN} {WINTER}', 12, 'Холера и тиф в Галиции',
         'Солдаты пьют из луж и спят вповалку в сараях. В госпиталях холера, дизентерия и сыпной тиф, '
         'и врач одной дивизии хоронит больше людей, чем её артиллерия противника.',
         [('Прививки и кипяток каждому полку', 45, lines(pp(-35), baths)),
          ('Отрезать заражённые эшелоны', 35, lines(quarantine, aus(1))),
          ('Лечить некогда, идёт наступление', 20, lines(men(-25000), epidemic, aus(2)))]),
    52: ('AUS', 'prague_regiment', 60, f'{AUS_CROWN} {EASTERN} {between("1915.3.15", "1915.8.1")}', 0, '28-й полк',
         'Командование докладывает, что пражский 28-й полк сдался у Дукельского перевала почти без боя. '
         'Уцелевшие рассказывают иначе: замёрзшие роты обошли с тыла. В Вене уже говорят об измене чехов.',
         [('Распустить полк, знамя в музей', 60, lines(tribunals, aus(4))),
          ('Сначала расследование', 20, lines(pp(-25), aus(-2))),
          ('Отправить на Изонцо, пусть докажут верность', 20, lines(xp(5), aus(1)))]),
    53: ('AUS', 'carpathians', 45, f'{AUS_CROWN} {EASTERN} {between("1914.12.1", "1915.4.15")}', 0, 'Роты, которые не проснулись',
         'На перевалах минус двадцать пять. Утром сменные находят целые взводы, замёрзшие в снегу. '
         'Штаб требует продолжать атаки, фронтовые командиры просят хотя бы дать людям дойти до деревень.',
         [('Наступать, дорог каждый день', 50, lines(men(-30000), xp(15), aus(2))),
          ('Остановиться и ночевать под крышей', 30, lines(ws(-0.02), aus(-2), idea(
              'winter_quarters', 60, 'Зимние квартиры', 'В избах тесно, но живых стало больше.', MORALE, winter_attrition_factor=-0.20, army_attack_factor=-0.05))),
          ('Поставить на лыжи тирольцев', 20, lines(pp(-25), xp(8), men(-8000)))]),
    54: ('AUS', 'languages', 25, f'{AUS_CROWN} date > 1914.11.1', 0, 'Приказ на пяти языках',
         'Кадровые офицеры, знавшие язык своих солдат, полегли в первую осень. Их сменили юристы и учителя запаса. '
         'Румынский взвод не понимает немецкого лейтенанта, а лейтенант не понимает, почему взвод стоит.',
         [('Учить командам по-немецки', 45, lines(aus(2), idea(
             'german_commands', 180, 'Восемьдесят немецких слов', 'Команду выполняют все, приказ понимает половина.', MORALE, army_org_factor=0.03))),
          ('Ставить унтеров-переводчиков', 35, lines(cp(-10), aus(-2), xp(5))),
          ('Собрать роты по языку', 20, lines(aus(1), idea(
              'one_language', 180, 'Роты одного языка', 'Земляк не бросит земляка. Но и в плен они ходят вместе.', MORALE, army_morale_factor=0.05, army_org_factor=-0.02)))]),
    55: ('AUS', 'deserters_aus', 25, f'{AUS_CROWN} check_variable = {{ nd_aus_war_months > 14 }}', 14, 'Зелёные кадры',
         'В лесах Хорватии и Карпат живут люди в форме без погон. Днём они помогают косить, ночью останавливают почтовые повозки. '
         'Жандармы туда больше не ходят.',
         [('Послать надёжные батальоны', 45, lines(cp(-10), men(8000), aus(2))),
          ('Амнистия до праздника', 35, lines(men(15000), ws(-0.02), aus(-1))),
          ('Не до них', 20, lines(stab(-0.02), aus(2)))]),
    56: ('AUS', 'heimkehrer', 50, f'{AUS_CROWN} NOT = {{ has_war_with = SOV }} SOV = {{ {OCTOBER} }}', 0, 'Возвращение из плена',
         'Из России эшелонами едут бывшие пленные. Они прожили там три года, видели революцию и не понимают, '
         'почему после четырёх недель отпуска их снова ставят в строй.',
         [('Проверочные лагеря для всех', 50, lines(men(40000), aus(4))),
          ('Отпустить по домам', 25, lines(stab(0.02), aus(-3))),
          ('В строй, но с тройным пайком', 25, lines(men(25000), pp(-30), aus(1)))]),

    # ---- Serbia
    70: ('SER', 'corporals', 80, between('1914.9.15', '1915.2.1'), 0, 'Тысяча триста капралов',
         'В Скопье заканчивают подготовку студенты и молодые учителя, цвет образованной молодёжи. '
         'В полках не осталось офицеров, и командование просит прислать их сейчас, капралами, недоучив.',
         [('Отправить на фронт', 70, lines(xp(20), ser(4), idea(
             'student_corporals', 150, 'Капралы-студенты', 'Они идут впереди своих отделений и гибнут первыми.', MORALE, army_org_factor=0.06, army_attack_factor=0.04))),
          ('Доучить до весны', 20, lines(xp(5), ser(-2), idea(
              'student_officers', 365, 'Доученные офицеры', 'Армия ждала их полгода и не пожалела.', MORALE, experience_gain_army_factor=0.05))),
          ('Кто-то должен строить страну потом', 10, lines(stab(0.03), ser(-3)))]),
    71: ('SER', 'typhus', 70, 'has_country_flag = nd_ser_typhus ' + between('1914.12.1', '1915.7.1'), 0, 'Британские врачи требуют остановить поезда',
         'Иностранные медицинские миссии советуют закрыть железные дороги для пассажиров, отменить отпуска '
         'и поставить у каждого госпиталя котёл для белья. Армия на это время ослепнет и оглохнет.',
         [('Остановить поезда', 65, lines(baths, ser(4), pp(-20))),
          ('Нельзя, армия живёт этими поездами', 35, lines(epidemic, ser(-3)))]),
    72: ('SER', 'serbian_boys', 70, 'has_country_flag = nd_ser_retreat ' + between('1915.10.15', '1916.4.1'), 0, 'Мальчики без винтовок',
         'Вместе с армией через горы увели мальчиков, которых призвали бы через год или два. '
         'Их не хотели оставлять врагу. Хлеба на них никто не рассчитывал.',
         [('Первыми на корабли', 55, lines(ser(4), pp(-15))),
          ('Раздать по полкам', 30, lines(men(5000), ser(-2))),
          ('Пусть идут по домам, пока могут', 15, lines(stab(0.01), ser(-3)))]),
    73: ('SER', 'serbian_mail', 25, 'check_variable = { nd_ser_war_months > 3 }', 14, 'Письма из-за линии фронта',
         'Почты с занятой земли нет. Вести приносят перебежчики и священники, и почти все вести плохие: '
         'повешенные, угнанные, сгоревшие дома. Солдаты спрашивают, за что они держат эту гору.',
         [('Читать вслух перед строем', 45, lines(ws(0.03), ser(-1))),
          ('Передать письма союзным газетам', 35, lines(pp(25), ser(2))),
          ('Скрыть до победы', 20, ser(-2))]),

    # ---- the other countries at war
    80: (OTHERS, 'deserters_other', 25, 'date > 1914.10.1', 14, 'Ночью ушёл секрет',
         'Из сторожевого охранения пропал весь пост вместе с пулемётом. Ротный клянётся, что людей украли, '
         'солдаты молчат и смотрят в землю. За месяц это третий случай.',
         [('Судить тех, кого поймают', 45, lines(tribunals, ws(-0.01))),
          ('Простить вернувшихся', 35, lines(men(6000), stab(-0.01))),
          ('Сменить уставшие полки', 20, home_leave)]),
    81: (OTHERS, 'typhus', 25, WINTER, 12, 'Тиф в окопах',
         'Зимой болезнь убивает быстрее пуль. Врачей мало, половина из них сама лежит в бараке. '
         'Начальник санитарной службы просит мыла, дров и права закрыть станции.',
         [('Дать всё, что просит', 50, lines(pp(-30), baths)),
          ('Закрыть станции', 30, quarantine),
          ('Потери спишем на бои', 20, lines(men(-10000), epidemic))]),
    82: (OTHERS, 'truce_kept', 25, 'date > 1914.12.1', 0, 'Мешок непрочитанных писем',
         'Военная цензура задержала почту целой дивизии: в письмах из дома слишком много правды о ценах и хлебе. '
         'Солдаты думают, что дома о них забыли.',
         [('Раздать письма', 50, lines(ws(-0.01), idea(
             'letters_from_home', 60, 'Письма из дома', 'Плохие новости лучше тишины.', MORALE, army_morale_factor=0.05))),
          ('Вымарать лишнее и раздать', 35, pp(-15)),
          ('Сжечь', 15, lines(stab(-0.02), ws(0.01)))]),
    83: (OTHERS, 'guns_other', 25, 'date > 1914.12.1', 0, 'Батарея отвечает через раз',
         'Орудий мало, снарядов ещё меньше, и половина присланных союзниками ящиков не подходит по калибру. '
         'Пехота давно научилась узнавать по звуку, что своих пушек сегодня не будет.',
         [('Беречь снаряды для большого дня', 45, shell_ration),
          ('Купить в долг', 40, lines(pp(-45), idea(
              'shells_on_credit', 150, 'Снаряды в долг', 'Платить будут внуки.', WORK, army_artillery_attack_factor=0.10, consumer_goods_factor=0.02))),
          ('Расточить стволы под чужой калибр', 15, lines(pp(-10), xp(5)))]),
}

# ---------------------------------------------------------------- holidays on the wire
# name: (window of the monthly check, days after the first of the month, condition of Russia, {country: event})
# Every event: (picture, title, text, answers). The marker says whether the side kept the truce.
QUIET, FIRE = 'nd_front_truce_kept', 'nd_front_truce_broken'


def mark(flag):
    return f'hidden_effect = {{ set_country_flag = {{ flag = {flag} days = 15 value = 1 }} }}'


HOLIDAYS = {
    'christmas_1914': (between('1914.11.25', '1914.12.10'), 23, SOVIET_FREE, {
        'SOV': (20, 'xmas', 'Чужой сочельник',
                'По новому стилю сегодня Рождество. Из неприятельских окопов слышно пение, над бруствером подняли маленькую ёлку. '
                'Двое солдат уже стоят на ничейной земле с хлебом и табаком и машут нашим.',
                [('Сегодня не стрелять', 45, lines(quiet_front, rus(trust=3), mark(QUIET))),
                 ('Это уловка. Огонь', 35, lines(xp(5), ws(0.01), rus(trust=-2), mark(FIRE))),
                 ('Пусть идут, но считают пулемёты', 20, lines(cp(10), xp(3), mark(QUIET)))]),
        'GER': (40, 'xmas', 'Сочельник на востоке',
                'В землянках развесили еловые ветки. Русские не стреляют и, кажется, слушают. '
                'Кто-то вылез на бруствер со свечой, и ничего не произошло.',
                [('Оставить свечу гореть', 45, lines(quiet_front, ger(-1), mark(QUIET))),
                 ('Приказ есть приказ. Огонь', 35, lines(xp(5), ws(0.01), mark(FIRE))),
                 ('Выпить с ними и посмотреть их окопы', 20, lines(cp(10), xp(3), mark(QUIET)))]),
        'AUS': (60, 'xmas_aus', 'Рождество в снегу',
                'В занесённых снегом окопах поют на шести языках. С русской стороны подпевают: среди них тоже есть украинцы и поляки. '
                'Командир батальона спрашивает, что отвечать штабу.',
                [('Что на участке спокойно', 50, lines(quiet_front, aus(-1), mark(QUIET))),
                 ('Что батальон ведёт огонь', 30, lines(xp(5), aus(1), mark(FIRE))),
                 ('Ничего, связь оборвана', 20, lines(quiet_front, mark(QUIET)))]),
    }),
    'easter_1916': (between('1916.3.25', '1916.4.10'), 22, TSAR, {
        'SOV': (21, 'truce', '«Христос воскресе» через проволоку',
                'В этом году Пасха у всех в один день. Солдаты вышли к проволоке с куличами и крашеными яйцами, навстречу несут сигары и ром. '
                'Ставка напоминает, что за братание полагается суд.',
                [('Христосоваться и расходиться', 40, lines(quiet_front, rus(tension=1, trust=3), mark(QUIET))),
                 ('Разогнать артиллерией', 35, lines(xp(5), rus(trust=-4), mark(FIRE))),
                 ('Взять в плен тех, кто подошёл', 25, lines(cp(10), ws(0.01), rus(trust=-1), mark(FIRE)))]),
        'GER': (41, 'truce', 'Русская Пасха',
                'Русские идут без оружия и несут белый хлеб, какого в Германии давно не видели. '
                'Офицер разведки советует не мешать: за час разговоров узнаёшь больше, чем за месяц поисков.',
                [('Менять сигары на хлеб', 45, lines(quiet_front, ger(-1), mark(QUIET))),
                 ('Не мешать и записывать номера полков', 35, lines(cp(10), xp(5), mark(QUIET))),
                 ('Огонь', 20, lines(xp(5), ws(0.01), mark(FIRE)))]),
        'AUS': (61, 'truce_kept', 'Пасха с оркестром',
                'На ничейной земле играет русский полковой оркестр. Русины и поляки в нашей форме целуются с русскими солдатами. '
                'Командующий армией запретил это в самых строгих выражениях.',
                [('Запрет дошёл слишком поздно', 45, lines(quiet_front, aus(-1), mark(QUIET))),
                 ('Захватить оркестр', 30, lines(cp(10), aus(1), mark(FIRE))),
                 ('Огонь поверх голов', 25, lines(xp(3), mark(FIRE)))]),
    }),
    'easter_1917': (between('1917.3.25', '1917.4.10'), 14, PROVISIONAL, {
        'SOV': (22, 'truce', 'Весна братаний',
                'К проволоке выходят уже не десятки, а целые полки. Немцы приносят листовки на хорошем русском языке: '
                'зачем умирать за английских банкиров? Кое-где наша батарея выстрелила по своим же, и батарейцев чуть не подняли на штыки.',
                [('Уговаривать через комитеты', 45, lines(fraternization, rus(tension=2, trust=2), mark(QUIET))),
                 ('Бить по братающимся', 20, lines(tribunals, rus(tension=4, trust=-8), mark(FIRE))),
                 ('Сделать вид, что ничего не видим', 35, lines(fraternization, stab(0.01), rus(tension=3), mark(QUIET)))]),
        'GER': (42, 'truce', 'Листовки вместо снарядов',
                'Русские полки толпами выходят на ничейную землю. Штаб Востока приказал прекратить атаки и послать к проволоке офицеров, '
                'которые говорят по-русски. Революцию в чужом тылу лучше не торопить снарядами.',
                [('Послать агитаторов', 65, lines(pp(-20), ger(1), 'SOV = { ' + rus(tension=4, trust=-3).replace('\n', ' ') + ' }', mark(QUIET))),
                 ('Ударить, пока они митингуют', 15, lines(idea(
                     'spring_blow', 45, 'Удар по митингующим', 'Окопы противника полупустые.', MORALE, army_attack_factor=0.06), ger(2), mark(FIRE))),
                 ('Держать своих солдат подальше от этих речей', 20, lines(tribunals, ger(-1), mark(QUIET)))]),
        'AUS': (62, 'truce_kept', 'Мир на ничейной земле',
                'Венгерские и чешские солдаты возвращаются от русских с красными бантами. Они говорят, что там больше нет царя '
                'и что домой можно просто пойти.',
                [('Раздавать листовки и не спорить', 50, lines(pp(-15), 'SOV = { ' + rus(tension=2, trust=-2).replace('\n', ' ') + ' }', aus(1), mark(QUIET))),
                 ('Запретить под страхом расстрела', 30, lines(tribunals, aus(2), mark(FIRE))),
                 ('Пусть отдохнут', 20, lines(quiet_front, aus(1), mark(QUIET)))]),
    }),
}
JUDGE = 100  # hidden event of Russia that compares the answers
KEPT, BETRAYED = 101, 102
RESULTS = {
    KEPT: ('truce_kept', 'Тихая неделя',
           'Обе стороны не стреляли. Убитых, лежавших между окопами с осени, наконец похоронили, и на одной могиле стоят два разных креста. '
           'К концу недели штабы сменили полки на этом участке.',
           [('Это тоже была война', lines(men(3000), ws(-0.01)))]),
    BETRAYED: ('truce_broken', 'По парламентёрам открыли огонь',
               'Наши вышли без оружия, и по ним ударили пулемёты. Тех, кто остался на проволоке, до вечера не могли забрать. '
               'Больше здесь никто не выйдет.',
               [('Мы это запомним', lines(ws(0.02), men(-1000), idea(
                   'revenge', 45, 'Счёт за праздник', 'Пленных на этом участке сейчас берут неохотно.', MORALE, army_attack_factor=0.04)))]),
}
START = 110  # hidden event of Russia that switches the system on


# ---------------------------------------------------------------- script
def tags(who):
    return [who] if isinstance(who, str) else who


def block(text):
    out, depth = [], 0
    for line in text.split('\n'):
        line = line.strip()
        closing = line.startswith('}')
        depth -= closing
        if line:
            out.append('\t' * depth + line)
        depth += line.count('{') - line.count('}') + closing
    assert depth == 0, text[:200]
    return '\n'.join(out) + '\n'


def window(n, picture, answers):
    options = ''
    for letter, answer in zip('abc', answers):
        chance, effect = (answer[1], answer[2]) if len(answer) == 3 else (1, answer[1])
        options += f'\noption = {{\nname = {NS}.{n}.{letter}\nai_chance = {{ base = {chance} }}\n{effect}\n}}'
    return (f'\ncountry_event = {{\nid = {NS}.{n}\ntitle = {NS}.{n}.t\ndesc = {NS}.{n}.d\npicture = GFX_nd_report_{picture}\n'
            f'is_triggered_only = yes{options}\n}}\n')


def shown():
    """All events with a window: id -> (picture, title, text, answers)."""
    result = {n: (e[1], e[5], e[6], e[7]) for n, e in EVENTS.items()}
    for *_, sides in HOLIDAYS.values():
        for n, *event in sides.values():
            assert n not in result, n
            result[n] = tuple(event)
    return result | RESULTS


def pictures():
    return {('report', e[0]) for e in shown().values()}


def events():
    text = '# Written by tools/front_events.py\nadd_namespace = nd_front\n' + ''.join(window(n, e[0], e[3]) for n, e in shown().items())
    judge = ''
    for tag in ('GER', 'AUS'):
        judge += (f'if = {{\nlimit = {{ has_country_flag = {FIRE} {tag} = {{ has_country_flag = {QUIET} }} }}\n{tag} = {{ country_event = {{ id = {NS}.{BETRAYED} }} }}\n}}\n'
                  f'if = {{\nlimit = {{ has_country_flag = {QUIET} {tag} = {{ has_country_flag = {QUIET} }} }}\n{tag} = {{ country_event = {{ id = {NS}.{KEPT} }} }}\n}}\n')
    fired = f'OR = {{ GER = {{ has_country_flag = {FIRE} }} AUS = {{ has_country_flag = {FIRE} }} }}'
    kept = f'OR = {{ GER = {{ has_country_flag = {QUIET} }} AUS = {{ has_country_flag = {QUIET} }} }}'
    judge += (f'if = {{\nlimit = {{ has_country_flag = {QUIET} {fired} }}\ncountry_event = {{ id = {NS}.{BETRAYED} }}\n}}\n'
              f'else_if = {{\nlimit = {{ has_country_flag = {QUIET} {kept} }}\ncountry_event = {{ id = {NS}.{KEPT} }}\n}}')
    for n, effect in ((JUDGE, judge), (START, 'nd_front_start = yes')):
        text += f'\ncountry_event = {{\nid = {NS}.{n}\nhidden = yes\nis_triggered_only = yes\nimmediate = {{\n{effect}\n}}\n}}\n'
    return block(text)


def choice(tag):
    """One month of a country: a quiet month or one of its events."""
    entries = '30 = { }\n'
    for i, (n, (who, _, weight, condition, rest, *_)) in enumerate(EVENTS.items()):
        if tag in tags(who):
            flag = f'nd_front_{n}'
            stamp = f'set_country_flag = {{ flag = {flag} days = {rest * 30} value = 1 }}' if rest else f'set_country_flag = {flag}'
            entries += (f'{weight} = {{\nmodifier = {{\nfactor = 0\nOR = {{\nhas_country_flag = {flag}\nNOT = {{ AND = {{ {condition} }} }}\n}}\n}}\n{stamp}\n'
                        f'set_country_flag = {{ flag = nd_front_rest days = 40 value = 1 }}\ncountry_event = {{ id = {NS}.{n} days = {3 + 5 * i % 21} }}\n}}\n')
    return f'random_list = {{\n{entries}}}'


def effects():
    countries = sorted({t for e in EVENTS.values() for t in tags(e[0])})
    text = '# Written by tools/front_events.py\n# Every month, scope: a country at war.\nnd_front_monthly = {\n'
    for tag in countries:
        text += f'if = {{\nlimit = {{ tag = {tag} }}\n{choice(tag)}\n}}\n'
    text += '}\n\n# Holidays, scope: SOV. The answers are compared a week later.\nnd_front_calendar = {\n'
    for name, (dates, days, condition, sides) in HOLIDAYS.items():
        fire = f'country_event = {{ id = {NS}.{sides["SOV"][0]} days = {days} }}\ncountry_event = {{ id = {NS}.{JUDGE} days = {days + 7} }}\n'
        for tag in ('GER', 'AUS'):
            fire += f'if = {{\nlimit = {{ has_war_with = {tag} }}\n{tag} = {{ country_event = {{ id = {NS}.{sides[tag][0]} days = {days} }} }}\n}}\n'
        text += (f'if = {{\nlimit = {{\nNOT = {{ has_global_flag = nd_front_{name} }}\n{dates}\n{condition}\nOR = {{ has_war_with = GER has_war_with = AUS }}\n}}\n'
                 f'set_global_flag = nd_front_{name}\n{fire}}}\n')
    text += ('}\n\n# Once, a day after the start of a game or in the first month of an older save. Scope: SOV.\nnd_front_start = {\n'
             'if = {\nlimit = { has_global_flag = nd_scenario_1914 NOT = { has_global_flag = nd_front_started } }\n'
             'set_global_flag = nd_front_started\nnd_city_mark = yes\n}\n}\n')
    return block(text)


ON_ACTIONS = '''# Written by tools/front_events.py
on_actions = {
	on_startup = {
		effect = {
			SOV = { country_event = { id = nd_front.110 days = 1 } }
		}
	}
	on_monthly_SOV = {
		effect = {
			nd_front_start = yes
			if = {
				limit = { has_global_flag = nd_front_started }
				nd_front_calendar = yes
			}
		}
	}
	on_monthly = {
		effect = {
			if = {
				limit = {
					has_war = yes
					has_global_flag = nd_front_started
					has_capitulated = no
					NOT = { has_country_flag = nd_front_rest }
				}
				nd_front_monthly = yes
			}
		}
	}
}
'''


def ideas():
    text = '# Written by tools/front_events.py and city_events.py. All of them are temporary.\nideas = {\ncountry = {\n'
    for key, (_, _, picture, modifiers) in IDEAS.items():
        text += (f'{key} = {{\npicture = {picture}\nallowed = {{ always = no }}\nallowed_civil_war = {{ always = yes }}\nremoval_cost = -1\nmodifier = {{\n'
                 + ''.join(f'{k} = {v:.2f}\n' for k, v in modifiers.items()) + '}\n}\n')
    return block(text + '}\n}\n')


def localisation():
    result = dict(TIPS)
    for key, (name, text, *_) in IDEAS.items():
        result[key], result[key + '_desc'] = name, text
    for n, (_, title, text, answers) in shown().items():
        result[f'{NS}.{n}.t'], result[f'{NS}.{n}.d'] = title, text
        for letter, answer in zip('abc', answers):
            result[f'{NS}.{n}.{letter}'] = answer[0]
    return result


def build(write, write_loc):
    """Call after city_events.build(): its spirits and tooltips are written here."""
    write('events/nd_front_events.txt', events())
    write('common/scripted_effects/nd_front_effects.txt', effects())
    write('common/on_actions/nd_front_on_actions.txt', ON_ACTIONS)
    write('common/ideas/nd_front_ideas.txt', ideas())
    write_loc('localisation/russian/nd_front_l_russian.yml', localisation())
    print('living front', len(shown()), 'events,', len(IDEAS), 'spirits')

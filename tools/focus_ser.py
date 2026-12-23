"""Focus tree of Serbia. The branch of the retreat works for a government in exile."""
from focus_lib import *

T = Tree('SER', 'Королевство Сербия', 'spirit', 'Стойкость', False, 75, 8)
T.crisis_text = ('Стойкость падает каждый месяц войны и быстрее, пока враг стоит в Белграде. Ниже 40 армия устаёт, ниже 20 разбегается. '
                 'Её поднимают победы, помощь союзников и заграничные госпитали.')
T.idea('veterans', 'Опыт Балканских войн', 'Полки прошли две победоносные войны и знают каждый овраг.', 'army_core_defence_factor = 0.10; army_attack_factor = 0.03', MEN, start=True)
T.idea('empty_arsenals', 'Пустые арсеналы', 'После двух войн на винтовку осталось несколько десятков патронов, на пушку несколько сотен снарядов.', 'army_artillery_attack_factor = -0.20; industrial_capacity_factory = -0.05', WORK, start=True)
T.idea('weary', 'Усталость', 'Третья война за три года, поля некому убирать.', 'army_morale_factor = -0.08; stability_factor = -0.05')
T.idea('broken', 'Надлом', 'Солдаты уходят в свои сёла, пока сёла ещё не заняты.', 'army_morale_factor = -0.20; army_org_factor = -0.15; stability_factor = -0.10')
T.idea('typhus', 'Сыпной тиф', 'Болезнь убивает больше солдат, чем противник. Врачей почти не осталось.', 'conscription_factor = -0.10; training_time_army_factor = 0.25; army_morale_factor = -0.10; attrition = 0.05', MEN)
T.idea('scutari', 'Армия в Скутари', 'Правительство, король и остатки полков стоят у моря. Пока этот город свой, Сербия не сдалась.', 'surrender_limit = 0.20', MEN)  # 1916 scenario
T.two_levels(('weary', 40), ('broken', 20), low_is_bad=True)
BELGRADE = none_of(controls('Белград'))
T.monthly = f'''set_temp_variable = {{ nd_ser_change = -1 }}
{when(BELGRADE, 'add_to_temp_variable = { nd_ser_change = -1 }')}
{when('has_idea = ND_SER_typhus', 'add_to_temp_variable = { nd_ser_change = -1 }')}'''

KOLUBARA = T.once('kolubara', 1, any_of(BELGRADE, none_of(controls('Ужице')), T.after(3)), 'Кризис на Колубаре',
    'Полки Потиорека теснят армию вглубь страны, снаряды кончились, солдаты уходят по домам. Старый король Пётр приехал в окопы с винтовкой.',
    [('Дальше отступать некуда', ws(.03), 1)], picture='kolubara')
T.once('typhus', 2, T.after(5), 'Сыпной тиф',
    'Пленные и беженцы принесли эпидемию в переполненные госпитали. За зиму болезнь может унести десятую часть страны.',
    [('Просить врачей у всего мира', 'add_ideas = ND_SER_typhus\n' + mp(-30000), 1)], picture='typhus')
SOFIA = T.once('sofia', 3, lines(T.after(12), 'NOT = { has_war_with = BUL }'), 'Мобилизация в Софии',
    'Разведка сообщает, что Болгария вот-вот призовёт армию. Воевода Путник просит ударить первыми, союзники запрещают и советуют уступить Македонию.',
    [('Собрать военный совет', pp(25), 1)])
RETREAT = T.once('retreat', 4, any_of('has_capitulated = yes', lines(*(none_of(controls(n)) for n in ('Белград', 'Ниш', 'Крагуевац')))), 'Дорога через Албанию',
    'Страна занята с трёх сторон. Остаётся зимний переход через албанские горы к морю, где ждут союзные корабли.',
    [('Армия и есть государство', 'set_country_flag = nd_ser_army_lives\n' + mp(-40000), 1)], picture='serbian_retreat')
OUR_LAND = T.tip('Страна не капитулировала', 'has_capitulated = no')

T.effects = f'''nd_ser_raise_volunteers = {{
if = {{
limit = {{ SOV = {{ {controls('Одесса')} }} }}
{city('Одесса')} = {{
create_unit = {{ division = "name = \\"Srpska Dobrovoljacka Divizija\\" division_template = \\"Pesadijski Puk\\" start_experience_factor = 0.3 start_equipment_factor = 1" owner = SER count = 4 }}
}}
}}
}}'''
T.loc |= {'ND_SER_YUGOSLAVIA': 'Королевство сербов, хорватов и словенцев', 'ND_SER_YUGOSLAVIA_DEF': 'Королевство сербов, хорватов и словенцев', 'ND_SER_YUGOSLAVIA_ADJ': 'Югославский'}
T.flags['ND_SER_YUGOSLAVIA'] = [(0, 56, 147), (255, 255, 255), (222, 0, 0)]
T.decision('appeal', 'Воззвание короля', 'Пётр I обращается к солдатам, которых он помнит по именам.', 50, T.change(5), 120)

AUSTRIA = T.war('AUS', 'Австро-Венгрия')
NO_BULGARIA = T.tip('Болгария ещё не напала', 'NOT = { has_war_with = BUL }')
WEST = ('Сараево', 'Баня-Лука', 'Мостар', 'Рагуза', 'Нови-Сад', 'Панчево')
f = T.focus
# ---------------------------------------------------------------- war at home
f('third_call', 5, 0, 2, '', '', 'Третий призыв', 'Старики в крестьянской одежде приходят со своими винтовками.',
  lambda t: [mp(30000), ws(.05)], 'allies_build_infantry', 'MANPOWER', exile=True)
f('cer', 5, 1, 3, 'third_call', '', 'Удержать Дрину', 'Степа Степанович ведёт полки ночным маршем к горе Цер.',
  lambda t: [t.timed(120, 'army_core_defence_factor = 0.10; army_speed_factor = 0.10', ('AUS', .10)), xp(15)], 'position_armies', 'WAR_SUPPORT', [AUSTRIA, OUR_LAND], v=3)
f('raid_srem', 3, 2, 4, 'cer', 'dig_in', 'Поход в Срем', 'Союзники просят наступать, и армия переходит Саву.',
  lambda t: [t.timed(90, 'planning_speed = 0.15', ('AUS', .15)), ws(.03)], 'territory_or_war', 'WAR_SUPPORT', [AUSTRIA, T.holds('Белград')])
f('dig_in', 7, 2, 4, 'cer', 'raid_srem', 'Окопаться на Дрине', 'Путник бережёт людей и ждёт следующего удара.',
  lambda t: [t.timed(180, 'army_core_defence_factor = 0.10; max_dig_in_factor = 0.15'), t.fort('Ужице')], 'fortify_city', 'WAR_SUPPORT', [OUR_LAND], ai=BELGRADE)
f('abandon_belgrade', 3, 3, 4, 'raid_srem|dig_in', 'defend_belgrade', 'Сократить фронт', 'Мишич отводит 1-ю армию к Горни-Милановацу, чтобы люди выспались перед контрударом.',
  lambda t: [t.timed(120, 'army_org_factor = 0.10; planning_speed = 0.20', ('AUS', .20))], 'position_armies', 'WAR_SUPPORT', [KOLUBARA, AUSTRIA, OUR_LAND], v=4)
f('defend_belgrade', 7, 3, 4, 'raid_srem|dig_in', 'abandon_belgrade', 'Столицу не сдавать', 'Моряки союзников ставят орудия на Калемегдане.',
  lambda t: [t.fort('Белград', 2), t.timed(180, 'army_core_defence_factor = 0.15; army_speed_factor = -0.10')], 'fortify_city', 'WAR_SUPPORT', [KOLUBARA, T.holds('Белград')])
f('strike_bulgaria', 3, 5, 3, 'abandon_belgrade|defend_belgrade', 'trust_allies cede_macedonia', 'Ударить первыми', 'Софию можно взять, пока болгары собирают запасных.',
  lambda t: [t.timed(120, 'planning_speed = 0.25', ('BUL', .20)), t.opinion('SOV', -25), 'declare_war_on = { target = BUL type = annex_everything }'], 'territory_or_war', 'WAR_SUPPORT',
  [SOFIA, NO_BULGARIA, OUR_LAND])
f('trust_allies', 5, 5, 3, 'abandon_belgrade|defend_belgrade', 'strike_bulgaria cede_macedonia', 'Довериться союзникам', 'Антанта обещает 150 тысяч солдат, если Сербия не тронет болгар.',
  lambda t: [t.opinion('SOV', 25), t.rifles(4000), t.timed(240, 'army_core_defence_factor = 0.08')], 'neutrality_focus', 'POLITICAL', [SOFIA, OUR_LAND])
f('cede_macedonia', 7, 5, 3, 'abandon_belgrade|defend_belgrade', 'strike_bulgaria trust_allies', 'Уступить Македонию', 'Пашич соглашается отдать Вардар ради нейтралитета Софии.',
  lambda t: [t.note('macedonia', 'Болгария с меньшей вероятностью нападёт на Сербию'), t.opinion('BUL', 50), stab(-.10), ws(-.05)], 'dangerous_deal', 'POLITICAL', [SOFIA, NO_BULGARIA, OUR_LAND], v=-10)
f('danube_line', 5, 6, 3, 'strike_bulgaria|trust_allies|cede_macedonia', '', 'Дунай и Морава', 'Последние резервы делят между северной и восточной границей.',
  lambda t: [t.fort('Белград'), t.fort('Ниш'), t.timed(180, 'army_core_defence_factor = 0.10')], 'fortify_city', 'WAR_SUPPORT', [OUR_LAND])
f('across_the_drina', 7, 7, 3, 'danube_line', '', 'За Дрину', 'Армия, которую хоронили трижды, входит в Боснию.',
  lambda t: [t.timed(180, 'planning_speed = 0.15; supply_consumption_factor = -0.10', ('AUS', .15)), ws(.05)], 'major_war', 'WAR_SUPPORT', [AUSTRIA, OUR_LAND, T.tip('Идёт второй год войны', T.after(16))], v=5)
# ---------------------------------------------------------------- exile
f('albanian_golgotha', 28, 0, 4, '', 'last_stand', 'Албанская Голгофа', 'Солдаты несут старого воеводу Путника в будке через снежные перевалы.',
  lambda t: [t.lasting('army_morale_factor = 0.10', MEN), ws(.10)], 'position_armies', 'WAR_SUPPORT', [RETREAT], v=10, exile=True)
f('last_stand', 30, 0, 4, '', 'albanian_golgotha', 'Последний бой на Косовом поле', 'Каждый серб знает, чем кончаются битвы на этом поле.',
  lambda t: [t.timed(120, 'army_core_defence_factor = 0.25; army_attack_factor = 0.10'), ws(.05), mp(-30000)], 'major_war', 'WAR_SUPPORT', [RETREAT], v=5, exile=True)
f('corfu', 28, 1, 5, 'albanian_golgotha', '', 'Остров Корфу', 'Французские врачи и сербские портные за весну делают из скелетов солдат.',
  lambda t: [t.remove('typhus', 'empty_arsenals'), mp(40000), t.rifles(8000), t.guns(80), 'army_experience = 20'], 'allies_build_infantry', 'MANPOWER', [RETREAT], v=15, exile=True)
f('odessa_volunteers', 30, 1, 5, 'albanian_golgotha|last_stand', '', 'Добровольцы в Одессе', 'Пленные славяне из австрийской армии просятся на фронт в сербской форме.',
  lambda t: [t.note('volunteers', 'В Одессе собираются четыре сербских полка'), 'hidden_effect = { nd_ser_raise_volunteers = yes }'], 'allies_build_infantry', 'MANPOWER',
  [RETREAT, T.tip('Россия воюет и держит Одессу', f"SOV = {{ has_war_with = AUS {controls('Одесса')} }}")], v=5, exile=True)
f('salonika_front', 28, 2, 5, 'corfu', '', 'Салоникский фронт', 'Три сербские армии занимают место рядом с французами. Этот фронт лежит южнее карты.',
  lambda t: [t.timed(365, 'army_attack_factor = 0.05', ('BUL', .15)), t.guns(100)], 'position_armies', 'WAR_SUPPORT', [RETREAT], v=5, exile=True)
f('kajmakcalan', 28, 3, 5, 'salonika_front', '', 'Каймакчалан', 'Первая вершина родной земли взята штыками на высоте двух с половиной километров.',
  lambda t: [ws(.10), xp(25), t.lasting('army_attack_factor = 0.05', MEN)], 'major_war', 'WAR_SUPPORT', [RETREAT, T.tip('Идёт третий год войны', T.after(25))], v=10, exile=True)
f('way_home', 28, 4, 5, 'kajmakcalan', '', 'Дорога домой', 'После прорыва у Доброго поля полки идут быстрее собственных обозов.',
  lambda t: [t.timed(365, 'army_speed_factor = 0.20; planning_speed = 0.25; supply_consumption_factor = -0.20', ('AUS', .20))], 'major_war', 'WAR_SUPPORT',
  [RETREAT, T.tip('Идёт четвёртый год войны', T.after(37))], v=10, exile=True)
# ---------------------------------------------------------------- economy
f('kragujevac', 12, 0, 5, '', '', 'Арсенал в Крагуеваце', 'Единственный большой завод страны работает в три смены.',
  lambda t: [t.factory('Крагуевац'), t.rifles(2000)], 'construct_mil_factory', 'INDUSTRY', [T.holds('Крагуевац')])
f('french_shells', 11, 1, 5, 'kragujevac', '', 'Французские снаряды', 'Пароходы с нужным калибром успели в Салоники в последний день.',
  lambda t: [t.remove('empty_arsenals'), t.guns(60)], 'army_artillery', 'INDUSTRY')
f('danube_convoys', 13, 1, 5, 'kragujevac', '', 'Русская дунайская экспедиция', 'Баржи капитана Весёлкина везут хлеб, снаряды и мины вверх по Дунаю.',
  lambda t: [t.rifles(6000), t.lasting('supply_consumption_factor = -0.05', WORK), t.opinion('SOV', 25)], 'trade', 'INDUSTRY',
  [T.tip('Россия держит Измаил', russia_holds('Измаил')), OUR_LAND], v=3)
f('foreign_hospitals', 11, 2, 5, 'french_shells|danube_convoys', '', 'Заграничные госпитали', 'Шотландские, русские и американские врачи жгут бараки и кипятят бельё.',
  lambda t: [t.remove('typhus'), mp(15000), stab(.03)], 'national_unity', 'STABILITY', [T.happened('typhus', 'Сыпной тиф'), OUR_LAND], v=5)
f('ox_carts', 13, 2, 5, 'french_shells|danube_convoys', '', 'Воловьи обозы', 'Железных дорог мало, зато волы проходят везде.',
  lambda t: [t.lasting('attrition = -0.05; supply_consumption_factor = -0.05', WORK)], 'construct_infrastructure', 'INDUSTRY')
f('nish_railway', 13, 3, 5, 'ox_carts', '', 'Нишский узел', 'По этой ветке приходит вся помощь союзников.',
  lambda t: [t.trains(10), t.factory('Ниш', 'industrial_complex')], 'construct_infrastructure', 'INDUSTRY', [T.holds('Ниш')])
f('air_mission', 11, 3, 5, 'foreign_hospitals', '', 'Французская эскадрилья', 'Восемь «Фарманов» садятся у Паланки и находят колонны врага за Савой.',
  lambda t: [t.tech('light_air'), 'air_experience = 10'], 'build_airforce', 'RESEARCH')
# ---------------------------------------------------------------- politics
f('government_in_nish', 20, 0, 3, '', '', 'Правительство в Нише', 'Министры уезжают из Белграда под обстрелом и заседают в уездном городе.',
  lambda t: [stab(.05), pp(50)], 'national_unity', 'STABILITY', exile=True)
f('nish_declaration', 18, 1, 5, 'government_in_nish', 'serbian_lands', 'Нишская декларация', 'Цель войны объявлена вслух: освободить и объединить сербов, хорватов и словенцев.',
  lambda t: [ws(.05), t.lasting('conscription_factor = 0.03', MEN)], 'propaganda', 'WAR_SUPPORT', [T.tip('Идёт четвёртый месяц войны', T.after(4))], v=5, exile=True)
f('serbian_lands', 22, 1, 5, 'government_in_nish', 'nish_declaration', 'Сначала сербские земли', 'Босния и выход к морю важнее союза с Загребом.',
  lambda t: [stab(.05), t.lasting('army_core_defence_factor = 0.05', MEN)], 'demand_territory', 'STABILITY', [T.tip('Идёт четвёртый месяц войны', T.after(4))], v=3, exile=True)
f('yugoslav_committee', 18, 2, 5, 'nish_declaration', '', 'Югославянский комитет', 'Трумбич и Супило убеждают Лондон, что хорваты тоже хотят этой страны.',
  lambda t: [pp(75), mp(10000)], 'dangerous_deal', 'POLITICAL', exile=True)
f('coalition_cabinet', 20, 2, 5, 'nish_declaration|serbian_lands', '', 'Коалиционный кабинет', 'Пашич делит портфели с оппозицией, пока армия держит фронт.',
  lambda t: [stab(.05), pop('democratic', .05)], 'national_unity', 'POLITICAL', exile=True)
f('chetniks', 22, 2, 5, 'serbian_lands', '', 'Отряды четников', 'Добровольцы Танкосича действуют за линией фронта.',
  lambda t: [xp(20), t.lasting('supply_consumption_factor = -0.03; army_attack_factor = 0.02', MEN)], 'special_forces', 'ARMY_XP')
f('black_hand_trial', 19, 3, 5, 'coalition_cabinet', 'keep_apis', 'Салоникский процесс', 'Регент Александр избавляется от полковника Аписа и «Чёрной руки».',
  lambda t: [pp(100), t.lasting('political_power_factor = 0.10; army_org_factor = -0.03')], 'political_pressure', 'POLITICAL', [T.tip('Идёт третий год войны', T.after(26))], v=-3, exile=True)
f('keep_apis', 21, 3, 5, 'coalition_cabinet', 'black_hand_trial', 'Не трогать Аписа', 'Офицеры «Чёрной руки» слишком нужны на фронте, чтобы их судить.',
  lambda t: [t.lasting('army_org_factor = 0.05; political_power_factor = -0.10'), cp(20)], 'military_sphere', 'POLITICAL', [T.tip('Идёт третий год войны', T.after(26))], exile=True)
f('corfu_declaration', 18, 4, 5, 'yugoslav_committee;black_hand_trial|keep_apis', '', 'Корфская декларация', 'Пашич и Трумбич договорились о королевстве под династией Карагеоргиевичей.',
  lambda t: [stab(.05), ws(.05), pp(50)], 'national_unity', 'POLITICAL', [T.tip('Идёт третий год войны', T.after(30))], v=8, exile=True)
f('greater_serbia', 22, 4, 5, 'chetniks;black_hand_trial|keep_apis', '', 'Великая Сербия', 'Границу проводят по западным сёлам, где ещё звучит сербская речь.',
  lambda t: ['\n'.join(f'{city(n)} = {{ add_core_of = SER }}' for n in ('Сараево', 'Мостар', 'Нови-Сад')), ws(.05)], 'demand_territory', 'WAR_SUPPORT', [T.holds(*WEST)], v=10, exile=True)
f('kingdom_shs', 18, 5, 7, 'corfu_declaration', '', 'Королевство сербов, хорватов и словенцев', 'Делегация из Загреба приезжает в Белград, регент зачитывает акт об объединении.',
  lambda t: ['set_cosmetic_tag = ND_SER_YUGOSLAVIA', '\n'.join(f'{city(n)} = {{ add_core_of = SER }}' for n in ('Сараево', 'Баня-Лука', 'Мостар', 'Загреб', 'Лайбах', 'Спалато', 'Эссек', 'Нови-Сад')), stab(.10)],
  'national_unity', 'POLITICAL', [T.holds('Белград'), T.tip('Под контролем Сараево или Загреб либо Австро-Венгрия распалась',
    any_of(controls('Сараево'), controls('Загреб'), 'AUS = { has_country_flag = nd_aus_collapse }'))], v=15, exile=True)

T.plan = '''third_call cer government_in_nish kragujevac raid_srem french_shells abandon_belgrade nish_declaration foreign_hospitals danube_convoys coalition_cabinet yugoslav_committee
trust_allies danube_line albanian_golgotha ox_carts corfu salonika_front odessa_volunteers kajmakcalan black_hand_trial corfu_declaration way_home kingdom_shs'''.split()

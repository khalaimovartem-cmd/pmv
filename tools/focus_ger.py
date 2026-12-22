"""Focus tree of the German Empire."""
from focus_lib import *

T = Tree('GER', 'Германская империя', 'exhaustion', 'Истощение тыла', True, 5, 12)
T.closed_by = 'nd_ger_revolution'
T.crisis_text = ('Истощение растёт каждый месяц войны, со второго года быстрее, с четвёртого ещё быстрее. От 40 начинаются лишения, от 65 голод. '
                 'После трёх лет войны истощение 85 и выше приводит к революции.')
REV = T.closed_by

# ---- national spirits
T.idea('general_staff', 'Большой генеральный штаб', 'Лучшая штабная школа Европы готовит операции заранее и до мелочей.', 'planning_speed = 0.15; max_planning = 0.05', start=True)
T.idea('army_school', 'Выучка германской армии', 'Крепкие кадры унтер-офицеров, уставы, которые знает каждый взвод, и тяжёлые гаубицы в каждом корпусе.', 'army_org_factor = 0.10; army_attack_factor = 0.20; army_defence_factor = 0.20; army_artillery_attack_factor = 0.10', MEN, start=True)
T.idea('blockade', 'Морская блокада', 'Британский флот закрыл Северное море. Селитра, каучук и зерно больше не приходят.', 'consumer_goods_factor = 0.05; stability_weekly = -0.0005', WORK, start=True)
T.idea('hunger_1', 'Лишения', 'Очереди растут, хлеб пекут с картофелем.', 'stability_factor = -0.05; industrial_capacity_factory = -0.05', WORK)
T.idea('hunger_2', 'Голод в тылу', 'Рабочие падают у станков, солдаты читают письма о голодных детях.', 'stability_factor = -0.12; war_support_factor = -0.10; industrial_capacity_factory = -0.10; army_morale_factor = -0.05', WORK)
T.idea('america', 'Америка в войне', 'Соединённые Штаты дают Антанте деньги, хлеб и свежие дивизии.', 'war_support_weekly = -0.001; consumer_goods_factor = 0.03')
T.idea('parliamentary', 'Парламентская монархия', 'Канцлер отвечает перед рейхстагом, кайзер остаётся на троне.', 'stability_factor = 0.10; political_power_factor = 0.05')
T.idea('revolution', 'Революция', 'Матросы и рабочие избирают советы, старый порядок рухнул за несколько дней.', 'stability_factor = -0.20; army_org_factor = -0.20; political_power_factor = -0.15')
T.two_levels(('hunger_1', 40), ('hunger_2', 65))
T.monthly = f'''set_temp_variable = {{ nd_ger_change = 1 }}
{when(T.after(13), 'add_to_temp_variable = { nd_ger_change = 1 }')}
{when(T.after(43), 'add_to_temp_variable = { nd_ger_change = 1 }')}'''

# ---- events that open focuses
PRUSSIA = ('Кёнигсберг', 'Инстербург', 'Гумбиннен', 'Танненберг', 'Алленштейн', 'Лётцен')
FRONTS = T.once('front_dispute', 1, T.after(5), 'Спор о главном фронте',
    'Манёвренная война на Западе кончилась окопами от моря до Швейцарии. Гинденбург и Людендорф требуют решить войну в России, начальник Генерального штаба Фалькенхайн верит только в Запад.',
    [('Нужно выбрать', pp(25), 1)], picture='hindenburg')
SHELLS = T.once('shell_crisis', 2, T.after(3), 'Запасы пороха на исходе',
    'Без чилийской селитры пороха хватит на несколько месяцев. Химики обещают получать азот из воздуха, если им дадут заводы.',
    [('Дать химикам всё', '', 1)])
COMMAND = T.once('command_crisis', 3, any_of(T.after(24), lines('has_war_with = ROM', T.after(12))), 'Кризис Верховного командования',
    'Резервы растрачены, новых противников прибавилось. Канцлер и генералы Востока просят кайзера сменить начальника Генерального штаба.',
    [('Кайзер колеблется', pp(-15), 1)], picture='hindenburg')
UBOATS = T.once('uboat_dispute', 4, T.after(18), 'Спор о подводной войне',
    'Адмиралы обещают поставить Англию на колени за полгода, если лодки начнут топить всех без предупреждения. Канцлер боится, что Америка вступит в войну.',
    [('Обе стороны просят решения', '', 1)])
TURNIP = T.once('turnip_winter', 5, any_of(T.after(29), lines(T.after(18), T.level(50))), 'Брюквенная зима',
    'Картофель погиб от гнили и морозов. Городам выдают кормовую брюкву вместо хлеба.',
    [('Ещё одну зиму мы не выдержим', T.change(4) + '\n' + stab(-.03), 1)], picture='turnip_winter')
RESOLUTION = T.once('peace_resolution', 6, any_of(T.after(35), lines(T.after(24), T.level(65))), 'Рейхстаг требует мира',
    'Центр, социал-демократы и прогрессисты внесли резолюцию о мире без аннексий. Военные грозят отставкой.',
    [('Впервые с 1914 года у рейхстага есть большинство', pp(-25), 1)], picture='reichstag')
T.once('revolution', 7, lines(T.after(37), T.level(85)), 'Ноябрьская революция',
    'Матросы Киля отказались выходить в море, за неделю советы взяли власть в городах. Кайзер уехал в Голландию, канцлером стал социал-демократ Эберт.',
    [('Заключить перемирие', 'nd_ger_start_republic = yes\nnd_ger_leave_war = yes', 90), ('Республика продолжит войну', 'nd_ger_start_republic = yes', 10)], picture='november_1918')
T.event(8, 'Америка объявляет войну', 'После гибели американских судов президент Вильсон добился от Конгресса объявления войны. Ни одного солдата за океаном пока нет, но время теперь работает против нас.',
        [('Лодки успеют раньше', 'set_country_flag = nd_ger_america\nadd_ideas = ND_GER_america\n' + T.change(8), 1)])
# peace with the Tsar: 30 is shown to Russia, 31 and 32 to Germany
T.event(30, 'Мирное предложение Берлина', 'Через датского посредника Берлин предлагает прекратить войну на прежних границах. Россия нарушит слово, данное союзникам, зато сохранит армию и трон.',
        [('Принять мир', lines('nd_rus_leave_war = yes', 'GER = { country_event = { id = nd_ger.31 } }'),
          '10\nmodifier = { factor = 4 has_idea = ND_RUS_food_crisis }\nmodifier = { factor = 2 has_country_flag = nd_rus_command_crisis }'),
         ('Верность союзникам', lines(ws(.05), 'GER = { country_event = { id = nd_ger.32 } }'), 60)])
T.event(31, 'Мир на Востоке', 'Петроград согласился. Восточная армия грузится в эшелоны.', [('Теперь у нас один фронт', T.change(-20) + '\n' + ws(.10), 1)])
T.event(32, 'Петроград отказал', 'Царь ответил, что не заключит мира отдельно от союзников.', [('Значит, решит оружие', pp(50), 1)])

T.effects = f'''nd_ger_start_republic = {{
{T.remove('general_staff', 'army_school', 'parliamentary', 'military_dictatorship_idea', 'spring_offensive_idea', 'siege_law_idea')}
{T.add('revolution')}
{T.leader('ND_ebert', 'Фридрих Эберт', 'socialism')}
set_politics = {{ ruling_party = democratic elections_allowed = no }}
{pop('democratic', .25)}
{pop('communism', .10)}
set_cosmetic_tag = ND_GER_REPUBLIC
set_variable = {{ nd_ger_exhaustion = 60 }}
}}
nd_ger_leave_war = {{
if = {{
limit = {{ is_faction_leader = yes AUS = {{ is_in_faction_with = GER }} }}
AUS = {{ set_faction_leader = yes }}
}}
if = {{ limit = {{ is_in_faction = yes }} leave_faction = yes }}
{chr(10).join(f"if = {{ limit = {{ has_war_with = {t} }} white_peace = {t} }}" for t in ('SOV', 'SER', 'MNT', 'ROM', 'ITA'))}
}}'''
T.loc |= {'ND_GER_REPUBLIC': 'Германская республика', 'ND_GER_REPUBLIC_DEF': 'Германская республика', 'ND_GER_REPUBLIC_ADJ': 'Германский'}
T.flags['ND_GER_REPUBLIC'] = [(0, 0, 0), (221, 0, 0), (255, 206, 0)]
T.decision('extra_rations', 'Дополнительные пайки', 'Выдать городам хлеб из армейских запасов.', 60, T.change(-4), 120)

SOV = T.war('SOV', 'Россия')
OCTOBER = T.tip('В России победил Октябрьский переворот', 'SOV = { has_country_flag = nd_rus_october_happened }')
f = T.focus
# ---------------------------------------------------------------- war in the East
f('mobilisation', 5, 0, 2, '', '', 'Развёртывание по плану Шлифена', 'Семь армий идут на запад, Восточную Пруссию прикрывает одна.',
  lambda t: [ws(.05), xp(10)], 'allies_build_infantry', 'MANPOWER')
f('defend_prussia', 4, 1, 3, 'mobilisation', 'behind_vistula', 'Отстоять Восточную Пруссию', 'Гинденбург и Людендорф принимают 8-ю армию и ищут решительной битвы.',
  lambda t: [t.timed(120, 'planning_speed = 0.15; army_speed_factor = 0.10', ('SOV', .15)), t.fort('Кёнигсберг')], 'position_armies', 'WAR_SUPPORT',
  [T.holds(*PRUSSIA)])
f('behind_vistula', 6, 1, 3, 'mobilisation', 'defend_prussia', 'Отойти за Вислу', 'Притвиц предлагает оставить провинцию и сберечь армию за рекой.',
  lambda t: [t.timed(150, 'army_defence_factor = 0.15; max_dig_in_factor = 0.15; army_attack_factor = -0.10'), t.fort('Торн'), t.fort('Мариенбург'), ws(-.05)],
  'fortify_city', 'WAR_SUPPORT', ai=none_of(*map(controls, PRUSSIA)))
f('ninth_army', 5, 2, 3, 'defend_prussia|behind_vistula', '', '9-я армия у Кракова', 'Союзник отступает из Галиции, и германские корпуса прикрывают Силезию.',
  lambda t: [t.timed(150, 'army_org_factor = 0.05', ('SOV', .10)), t.opinion('AUS', 25)], 'position_armies', 'WAR_SUPPORT',
  [SOV, T.tip('Россия держит Львов, Тарнов или Краков либо идёт четвёртый месяц войны', any_of(*map(russia_holds, ('Львов', 'Тарнов', 'Краков')), T.after(3)))])
f('east_first', 4, 3, 4, 'ninth_army', 'west_first', 'Решение на Востоке', 'Гинденбург получает резервы, на Западе армия обороняется.',
  lambda t: [t.timed(300, 'planning_speed = 0.10; army_org_factor = 0.05', ('SOV', .10)), t.flag('east_first')], 'major_war', 'WAR_SUPPORT', [SOV, FRONTS], v=3)
f('west_first', 6, 3, 4, 'ninth_army', 'east_first', 'Решение на Западе', 'Фалькенхайн бережёт силы для Франции, Восток держит оборону.',
  lambda t: [t.timed(300, 'army_defence_factor = 0.10; max_dig_in_factor = 0.10'), pp(75), t.flag('west_first')], 'fortify_city', 'POLITICAL', [FRONTS], v=-3)
f('gorlice', 5, 4, 3, 'east_first|west_first', '', 'Прорыв у Горлице', 'Макензен собирает тяжёлые батареи на узком участке между Вислой и Карпатами.',
  lambda t: [t.timed(150, 'army_artillery_attack_factor = 0.10; breakthrough_factor = 0.10', ('SOV', .10)),
             when('country_exists = AUS', f'AUS = {{ add_timed_idea = {{ idea = {t.P}gorlice_idea days = 150 }} }}')], 'army_artillery', 'WAR_SUPPORT', [SOV, SHELLS])
f('vilna_pincers', 4, 5, 3, 'gorlice', 'bug_line', 'Клещи на Вильно', 'Людендорф хочет обойти русские армии с севера и закончить войну одним ударом.',
  lambda t: [t.timed(150, 'army_speed_factor = 0.10; attrition = 0.10', ('SOV', .15))], 'major_war', 'WAR_SUPPORT', [SOV, T.russia_lost('Варшава', 'Ковно', 'Либава')], v=3)
f('bug_line', 6, 5, 3, 'gorlice', 'vilna_pincers', 'Остановиться на Буге', 'Фалькенхайн не хочет повторять поход Наполеона и закрепляет достигнутое.',
  lambda t: [t.timed(365, 'army_defence_factor = 0.10; supply_consumption_factor = -0.10'), xp(15)], 'fortify_city', 'WAR_SUPPORT',
  [T.tip('Россия потеряла Варшаву, Ковно или Либаву либо идёт второй год войны', any_of(*(none_of(russia_holds(n)) for n in ('Варшава', 'Ковно', 'Либава')), T.after(13)))],
  v=-2, ai=lines(*map(russia_holds, ('Варшава', 'Ковно', 'Либава')), T.after(15)))
f('ober_ost', 2, 6, 5, 'vilna_pincers|bug_line', '', 'Обер-Ост', 'Военная администрация Литвы и Курляндии вывозит лес, скот и зерно.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03; supply_consumption_factor = -0.05', WORK)], 'consumer_goods', 'INDUSTRY',
  [T.russia_lost('Ковно', 'Либава', 'Вильно')], v=-4)
f('constantinople', 0, 5, 3, 'gorlice', '', 'Дорога на Константинополь', 'Удар по Сербии откроет железную дорогу к османскому союзнику.',
  lambda t: [t.timed(150, 'planning_speed = 0.10', ('SER', .20)), t.opinion('TUR BUL', 25)], 'territory_or_war', 'WAR_SUPPORT',
  [T.war('SER', 'Сербия'), T.tip('Османская империя или Болгария воюет на нашей стороне', any_of('is_in_faction_with = TUR', 'is_in_faction_with = BUL'))], v=-2)
f('kingdom_of_poland', 4, 7, 5, 'vilna_pincers|bug_line', 'peace_with_tsar', 'Акт 5 ноября', 'Два императора обещают полякам королевство и ждут добровольцев.',
  lambda t: [mp(20000), t.lasting('conscription_factor = 0.02; supply_consumption_factor = -0.03', MEN), pp(-25)], 'propaganda', 'MANPOWER',
  [T.russia_lost('Варшава'), T.russia_lost('Люблин')])
f('peace_with_tsar', 6, 7, 5, 'vilna_pincers|bug_line', 'kingdom_of_poland', 'Мир с царём', 'Датский советник Андерсен везёт в Петроград условия почётного мира.',
  lambda t: [t.note('peace_offer', 'Россия получает предложение мира на прежних границах'), 'hidden_effect = { SOV = { country_event = { id = nd_ger.30 } } }'], 'dangerous_deal', 'POLITICAL',
  [SOV, T.russia_lost('Варшава'), T.tip('В России правит царь', 'SOV = { NOT = { has_country_flag = nd_rus_february_happened } }')])
f('third_ohl', 9, 6, 3, 'gorlice', 'keep_falkenhayn', 'Третье Верховное командование', 'Гинденбург становится начальником Генерального штаба, Людендорф получает власть.',
  lambda t: [t.lasting('planning_speed = 0.10; army_org_factor = 0.03; political_power_factor = -0.05'), ws(.05)], 'military_sphere', 'POLITICAL', [COMMAND])
f('keep_falkenhayn', 11, 6, 3, 'gorlice', 'third_ohl', 'Сохранить Фалькенхайна', 'Кайзер не хочет отдавать армию героям Танненберга.',
  lambda t: [pp(50), t.lasting('army_defence_factor = 0.05; political_power_factor = 0.05'), ws(-.05)], 'military_sphere', 'POLITICAL', [COMMAND])
f('mackensen_romania', 2, 8, 3, 'third_ohl|keep_falkenhayn', '', 'Поход на Румынию', 'Макензен ударит из Добруджи, Фалькенхайн через перевалы Трансильвании.',
  lambda t: [t.timed(180, 'winter_attrition_factor = -0.20; army_speed_factor = 0.10', ('ROM', .20))], 'territory_or_war', 'WAR_SUPPORT', [T.war('ROM', 'Румыния')])
f('ploesti_oil', 2, 9, 5, 'mackensen_romania', '', 'Нефть Плоешти', 'Англичане сожгли вышки, но инженеры обещают вернуть добычу за полгода.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.03; supply_consumption_factor = -0.03', WORK)], 'production2', 'INDUSTRY',
  [T.tip('Румыния не удерживает Плоешти', 'NOT = { ROM = { ' + controls('Плоешти') + ' } }')], v=-6)
f('stormtroops', 8, 8, 5, 'third_ohl|keep_falkenhayn', '', 'Штурмовые батальоны', 'Капитан Рор учит небольшие группы обходить узлы обороны.',
  lambda t: [t.tech('infantry_weapons'), t.lasting('breakthrough_factor = 0.05; army_attack_factor = 0.03'), xp(15)], 'special_forces', 'RESEARCH')
f('albion', 5, 9, 3, 'stormtroops', '', 'Рига и Моонзунд', 'Гутьер прорвётся через Двину, флот высадит десант на острова.',
  lambda t: [t.timed(150, 'breakthrough_factor = 0.10; planning_speed = 0.15', ('SOV', .15))], 'major_war', 'WAR_SUPPORT', [SOV, T.russia_lost('Митава', 'Либава')])
f('faustschlag', 7, 9, 3, 'stormtroops', '', 'Операция «Удар кулаком»', 'Троцкий вышел из переговоров, и дивизии едут на восток в поездах.',
  lambda t: [t.timed(120, 'army_speed_factor = 0.20; supply_consumption_factor = -0.15', ('SOV', .20))], 'major_war', 'WAR_SUPPORT', [SOV, OCTOBER])
f('bread_peace', 6, 10, 5, 'albion|faustschlag', '', 'Хлебный мир', 'Украинское зерно должно спасти Берлин и Вену от голода.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03', WORK), stab(.05)], 'trade', 'STABILITY',
  [OCTOBER, T.tip('Германия не воюет с Россией', 'NOT = { has_war_with = SOV }')], v=-12)
# ---------------------------------------------------------------- economy
f('raw_materials', 18, 0, 5, '', '', 'Отдел военного сырья', 'Вальтер Ратенау берёт под учёт металлы, хлопок и каучук.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.05', WORK), pp(25)], 'production', 'INDUSTRY', v=-3)
f('haber_bosch', 16, 1, 7, 'raw_materials', '', 'Азот из воздуха', 'Способ Габера и Боша заменяет чилийскую селитру. Завод «Лойна» строят под Лейпцигом.',
  lambda t: [t.factory('Лейпциг', 'industrial_complex'), t.factory('Лейпциг')], 'production2', 'INDUSTRY', [SHELLS], v=-2)
f('silesian_mines', 18, 1, 5, 'raw_materials', '', 'Шахты Верхней Силезии', 'Уголь и сталь Катовица кормят заводы у самой границы.',
  lambda t: [t.factory('Катовиц'), t.factory('Оппельн')], 'construct_mil_factory', 'INDUSTRY', [T.holds('Катовиц')])
f('eastern_railways', 14, 1, 5, 'raw_materials', '', 'Дороги на Восток', 'Железнодорожные роты перешивают русскую колею и держат расписание.',
  lambda t: [t.trains(40), t.lasting('production_speed_rail_way_factor = 0.15; supply_consumption_factor = -0.05', WORK)], 'construct_infrastructure', 'INDUSTRY')
f('bread_cards', 20, 2, 5, 'raw_materials', 'market_grain', 'Хлебные карточки', 'Государство скупает зерно и делит его поровну.',
  lambda t: [t.lasting('consumer_goods_factor = -0.02; stability_factor = -0.02', WORK)], 'consumer_goods', 'STABILITY', v=-5)
f('market_grain', 22, 2, 5, 'raw_materials', 'bread_cards', 'Свободная торговля хлебом', 'Крестьяне везут зерно охотнее, если им платят.',
  lambda t: [pp(50), t.lasting('stability_factor = 0.03; consumer_goods_factor = 0.02', WORK)], 'trade', 'STABILITY', v=2)
f('krupp_artillery', 18, 2, 5, 'silesian_mines', '', 'Тяжёлая артиллерия Круппа', 'Гаубицы калибра 150 и 210 мм решают судьбу крепостей.',
  lambda t: [t.tech('artillery', 2), t.guns(300)], 'army_artillery', 'RESEARCH')
f('gas_regiments', 16, 2, 5, 'haber_bosch', '', 'Химические войска', 'Под Болимовом впервые опробуют снаряды нового типа. Мир назовёт это преступлением.',
  lambda t: [t.lasting('army_attack_factor = 0.03; war_support_factor = -0.02'), xp(10)], 'army_artillery', 'WAR_SUPPORT')
f('flying_corps', 14, 2, 5, 'eastern_railways', '', 'Авиационные отряды', 'Разведчики над Танненбергом доказали пользу аэропланов.',
  lambda t: [t.tech('light_air', 2), 'air_experience = 15'], 'build_airforce', 'RESEARCH')
f('unrestricted_uboats', 20, 4, 5, 'bread_cards|market_grain', 'cruiser_rules', 'Неограниченная подводная война', 'Лодки топят любые суда вокруг Британских островов.',
  lambda t: [ws(.05), t.note('america', 'Через 90 дней в войну вступят Соединённые Штаты'), 'hidden_effect = { ' + t.fire(8, 90) + ' }'], 'dangerous_deal', 'WAR_SUPPORT', [UBOATS], v=-8)
f('cruiser_rules', 22, 4, 5, 'bread_cards|market_grain', 'unrestricted_uboats', 'Война по призовому праву', 'Лодки предупреждают торговые суда, канцлер бережёт отношения с Вашингтоном.',
  lambda t: [pp(50), stab(.02)], 'neutrality_focus', 'POLITICAL', [UBOATS], v=-2)
f('hindenburg_programme', 16, 7, 7, 'krupp_artillery;third_ohl|keep_falkenhayn', 'steady_production', 'Программа Гинденбурга', 'Удвоить снаряды и утроить пулемёты к весне, чего бы это ни стоило.',
  lambda t: [t.factory('Берлин', n=2), t.factory('Бреслау', n=2), t.lasting('industrial_capacity_factory = 0.10; consumer_goods_factor = 0.04', WORK)], 'construct_mil_factory', 'INDUSTRY', v=6)
f('steady_production', 18, 7, 7, 'krupp_artillery;third_ohl|keep_falkenhayn', 'hindenburg_programme', 'Беречь силы страны', 'Министерства отвергают рекорды и чинят станки и дороги.',
  lambda t: [t.factory('Берлин', 'industrial_complex'), t.lasting('production_factory_max_efficiency_factor = 0.05; stability_factor = 0.03', WORK)], 'construct_civ_factory', 'INDUSTRY', v=-3)
f('auxiliary_service', 16, 8, 5, 'hindenburg_programme', '', 'Закон о вспомогательной службе', 'Все мужчины от 17 до 60 лет обязаны работать на войну.',
  lambda t: [mp(80000), t.lasting('industrial_capacity_factory = 0.03; stability_factor = -0.02', WORK)], 'allies_build_infantry', 'MANPOWER', v=2)
f('ersatz', 20, 6, 5, 'unrestricted_uboats|cruiser_rules', '', 'Эрзацы', 'Кофе из желудей, ткань из бумаги, хлеб из брюквы.',
  lambda t: [t.lasting('consumer_goods_factor = -0.02; stability_factor = -0.01', WORK)], 'consumer_goods', 'STABILITY', [TURNIP], v=-5)
# ---------------------------------------------------------------- politics
f('burgfrieden', 29, 0, 3, '', '', 'Гражданский мир', 'Кайзер больше не знает партий, он знает только немцев.',
  lambda t: [stab(.05), ws(.05)], 'national_unity', 'STABILITY')
f('war_loans', 28, 1, 5, 'burgfrieden', 'war_taxes', 'Военные займы', 'Счёт за войну заплатят побеждённые, а пока платят граждане по подписке.',
  lambda t: [pp(75), t.lasting('industrial_capacity_factory = 0.03; stability_weekly = -0.0003', WORK)], 'trade', 'INDUSTRY')
f('war_taxes', 30, 1, 5, 'burgfrieden', 'war_loans', 'Налог на военную прибыль', 'Промышленники недовольны, зато марка держится.',
  lambda t: [pp(-50), t.lasting('consumer_goods_factor = -0.03', WORK), stab(.02)], 'consumer_goods', 'INDUSTRY', v=-3)
f('siege_law', 27, 2, 5, 'war_loans|war_taxes', 'union_talks', 'Осадное положение', 'Командующие округами запрещают собрания и газеты.',
  lambda t: [t.lasting('drift_defence_factor = 0.20; political_power_factor = 0.05; stability_factor = -0.02'), pop('communism', -.03)], 'political_pressure', 'POLITICAL')
f('union_talks', 31, 2, 5, 'war_loans|war_taxes', 'siege_law', 'Профсоюзы за столом', 'Заводы работают без забастовок, рабочие получают голос.',
  lambda t: [stab(.05), t.lasting('democratic_drift = 0.02; industrial_capacity_factory = 0.02', WORK)], 'national_unity', 'STABILITY', v=-3)
f('easter_message', 29, 4, 5, 'siege_law|union_talks', '', 'Пасхальное послание', 'Кайзер обещает реформу прусского избирательного права после войны.',
  lambda t: [stab(.03), pop('democratic', .05), pp(-25)], 'propaganda', 'STABILITY', [TURNIP], v=-3)
f('fatherland_party', 27, 5, 5, 'easter_message', 'peace_resolution', 'Отечественная партия', 'Тирпиц собирает сторонников победного мира.',
  lambda t: [ws(.10), stab(-.03)], 'major_war', 'WAR_SUPPORT', [RESOLUTION])
f('peace_resolution', 31, 5, 5, 'easter_message', 'fatherland_party', 'Мирная резолюция', 'Канцлер принимает волю большинства рейхстага.',
  lambda t: [stab(.05), pop('democratic', .10), ws(-.05)], 'neutrality_focus', 'POLITICAL', [RESOLUTION], v=-4)
f('military_dictatorship', 26, 7, 5, 'fatherland_party;third_ohl', '', 'Тихая диктатура', 'Людендорф меняет канцлеров и решает за правительство.',
  lambda t: [pp(100), t.lasting('political_power_factor = 0.10; stability_factor = -0.05; industrial_capacity_factory = 0.05')], 'military_sphere', 'POLITICAL', v=3)
f('war_aims', 28, 7, 5, 'fatherland_party', '', 'Программа аннексий', 'Прибалтика, польская полоса и рудники Лонгви должны стать германскими.',
  lambda t: [ws(.05), cp(25), t.lasting('army_attack_factor = 0.03; war_support_factor = 0.03')], 'demand_territory', 'WAR_SUPPORT')
f('spring_offensive', 27, 8, 5, 'war_aims', '', 'Последняя ставка', 'Все силы собирают в один удар, резервов после него не останется.',
  lambda t: [t.timed(180, 'army_attack_factor = 0.10; breakthrough_factor = 0.10; planning_speed = 0.20'), mp(-60000)], 'major_war', 'WAR_SUPPORT', [T.tip('Идёт четвёртый год войны', T.after(37))], v=6)
f('suffrage_reform', 30, 6, 5, 'peace_resolution', '', 'Равное право голоса', 'Прусские трёхклассные выборы уходят в прошлое.',
  lambda t: [stab(.05), pop('democratic', .10)], 'national_unity', 'STABILITY', v=-4)
f('erzberger_mission', 32, 6, 5, 'peace_resolution', '', 'Миссия Эрцбергера', 'Депутат Центра ищет посредников в Риме, Стокгольме и Копенгагене.',
  lambda t: [pp(50), t.lasting('army_core_defence_factor = 0.05')], 'dangerous_deal', 'POLITICAL', v=-3)
f('october_reforms', 31, 7, 7, 'suffrage_reform', '', 'Парламентская монархия', 'Правительство отвечает перед рейхстагом, армия перед правительством.',
  lambda t: ['add_ideas = ND_GER_parliamentary', pp(75)], 'national_unity', 'POLITICAL', v=-12)
f('peoples_kaiser', 31, 8, 5, 'october_reforms', '', 'Трон устоял', 'Кайзер царствует, рейхстаг правит, улицы спокойны.',
  lambda t: [stab(.10), ws(.05)], 'national_unity', 'STABILITY', [T.tip('Идёт четвёртый год войны', T.after(37))], v=-10)
# ---------------------------------------------------------------- republic
f('council_of_deputies', 38, 0, 3, '', '', 'Совет народных уполномоченных', 'Две социалистические партии делят шесть кресел и одну рухнувшую империю.',
  lambda t: [pp(100), pop('democratic', .10)], 'national_unity', 'POLITICAL', branch=REV, v=-10)
f('groener_pact', 37, 1, 3, 'council_of_deputies', 'all_power_to_councils', 'Пакт Эберта и Грёнера', 'Армия поддержит правительство, если оно остановит большевиков.',
  lambda t: [stab(.05), t.lasting('army_org_factor = 0.10'), pop('communism', -.05)], 'military_sphere', 'STABILITY', branch=REV)
f('all_power_to_councils', 41, 1, 3, 'council_of_deputies', 'groener_pact', 'Вся власть советам', 'Спартаковцы и революционные старосты требуют идти до конца.',
  lambda t: [pop('communism', .30), 'set_politics = { ruling_party = communism elections_allowed = no }', stab(-.05)], 'political_pressure', 'POLITICAL', branch=REV)
f('freikorps', 36, 2, 5, 'groener_pact', '', 'Фрайкоры', 'Фронтовики без работы вступают в добровольческие отряды.',
  lambda t: [mp(60000), t.lasting('training_time_army_factor = -0.10; stability_factor = -0.03', MEN), xp(20)], 'allies_build_infantry', 'MANPOWER', branch=REV)
f('eastern_border_guard', 36, 3, 5, 'freikorps', '', 'Охрана восточной границы', 'Командование перебирается в Кольберг и держит линию от Данцига до Силезии.',
  lambda t: [t.fort('Данциг'), t.fort('Позен'), t.fort('Бреслау'), t.lasting('army_core_defence_factor = 0.10')], 'fortify_city', 'WAR_SUPPORT', branch=REV)
f('national_assembly', 38, 2, 5, 'groener_pact', '', 'Национальное собрание', 'В Веймаре пишут конституцию республики.',
  lambda t: [t.remove('revolution'), stab(.10), pop('democratic', .15)], 'national_unity', 'POLITICAL', branch=REV, v=-15)
f('eight_hour_day', 38, 3, 5, 'national_assembly', '', 'Восьмичасовой день', 'Стиннес и Легин подписывают соглашение предпринимателей и профсоюзов.',
  lambda t: [stab(.05), t.lasting('production_factory_max_efficiency_factor = 0.05', WORK)], 'consumer_goods', 'STABILITY', branch=REV, v=-5)
f('red_guards', 40, 2, 5, 'all_power_to_councils', '', 'Красная гвардия', 'Рабочие получают винтовки с армейских складов.',
  lambda t: [mp(50000), t.rifles(5000), t.lasting('conscription_factor = 0.05; army_org_factor = -0.05', MEN)], 'allies_build_infantry', 'MANPOWER', branch=REV)
f('socialisation', 42, 2, 5, 'all_power_to_councils', '', 'Социализация шахт', 'Уголь и сталь переходят советам предприятий.',
  lambda t: [t.remove('revolution'), t.factory('Катовиц', 'industrial_complex'), stab(.05)], 'production', 'INDUSTRY', branch=REV, v=-8)
f('hands_to_moscow', 41, 3, 5, 'red_guards|socialisation', '', 'Руку Москве', 'Берлин предлагает советской России союз двух революций.',
  lambda t: [t.opinion('SOV', 50), pp(50)], 'dangerous_deal', 'POLITICAL', [OCTOBER], branch=REV)

T.plan = '''mobilisation defend_prussia burgfrieden raw_materials ninth_army haber_bosch east_first war_loans gorlice bread_cards vilna_pincers silesian_mines constantinople
ober_ost krupp_artillery siege_law gas_regiments eastern_railways flying_corps unrestricted_uboats third_ohl mackensen_romania hindenburg_programme kingdom_of_poland auxiliary_service
ploesti_oil ersatz easter_message stormtroops fatherland_party albion military_dictatorship faustschlag bread_peace war_aims spring_offensive
council_of_deputies groener_pact national_assembly freikorps eastern_border_guard eight_hour_day'''.split()

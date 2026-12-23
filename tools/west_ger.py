"""Focus tree of the German Empire, Western Front. The Eastern Front has its own tree in focus_ger.py."""
from focus_lib import *

T = Tree('GER', 'Германская империя', 'exhaustion', 'Истощение тыла', True, 5, 12)
T.closed_by = 'nd_ger_revolution'
T.crisis_text = ('Истощение растёт каждый месяц войны, со второго года быстрее, с четвёртого ещё быстрее. От 40 начинаются лишения, от 65 голод. '
                 'После трёх лет войны истощение 85 и выше приводит к революции и перемирию.')
REV = T.closed_by

# ---- national spirits
T.idea('general_staff', 'Большой генеральный штаб', 'Лучшая штабная школа Европы готовит операции заранее и до мелочей.', 'planning_speed = 0.15; max_planning = 0.05', start=True)
T.idea('army_school', 'Выучка германской армии', 'Крепкие кадры унтер-офицеров, уставы, которые знает каждый взвод, и тяжёлые гаубицы в каждом корпусе.',
       'army_org_factor = 0.05; army_attack_factor = 0.10; army_defence_factor = 0.10; army_artillery_attack_factor = 0.10', MEN, start=True)
T.idea('two_fronts', 'Война на два фронта', 'Россия не ждёт, пока падёт Париж. Каждый эшелон на восток уходит с Западного фронта.',
       'conscription_factor = -0.10; industrial_capacity_factory = -0.10', MEN, start=True)
T.idea('blockade', 'Морская блокада', 'Британский флот закрыл Северное море. Селитра, каучук и зерно больше не приходят.', 'consumer_goods_factor = 0.05; stability_weekly = -0.0005', WORK)
T.idea('hunger_1', 'Лишения', 'Очереди растут, хлеб пекут с картофелем.', 'stability_factor = -0.05; industrial_capacity_factory = -0.05', WORK)
T.idea('hunger_2', 'Голод в тылу', 'Рабочие падают у станков, солдаты читают письма о голодных детях.', 'stability_factor = -0.12; war_support_factor = -0.10; industrial_capacity_factory = -0.10; army_morale_factor = -0.05', WORK)
T.idea('america', 'Америка в войне', 'Соединённые Штаты дают Антанте деньги, хлеб и свежие дивизии.', 'war_support_weekly = -0.001; consumer_goods_factor = 0.03')
T.idea('parliamentary', 'Парламентская монархия', 'Канцлер отвечает перед рейхстагом, кайзер остаётся на троне.', 'stability_factor = 0.10; political_power_factor = 0.05')
T.idea('revolution', 'Революция', 'Матросы и рабочие избирают советы, старый порядок рухнул за несколько дней.', 'stability_factor = -0.20; army_org_factor = -0.20; political_power_factor = -0.15')
T.idea('atrocities', '«Гунны»', 'Горящий Лёвен попал на первые полосы от Нью-Йорка до Буэнос-Айреса.', 'war_support_factor = -0.03; trade_opinion_factor = -0.20')
T.two_levels(('hunger_1', 40), ('hunger_2', 65))
BRITAIN = 'has_war_with = ENG'
T.monthly = f'''set_temp_variable = {{ nd_ger_change = 1 }}
{when(T.after(19), 'add_to_temp_variable = { nd_ger_change = 1 }')}
{when(T.after(43), 'add_to_temp_variable = { nd_ger_change = 1 }')}
{when(BRITAIN, T.add('blockade'))}
{when(none_of(BRITAIN), T.remove('blockade'))}'''

def fallen(*names): return T.tip('Противник не удерживает ' + ' и '.join(names), lines(*(any_of(controls(n), f'{city(n)} = {{ CONTROLLER = {{ is_in_faction_with = GER }} }}') for n in names)))
# ---- events that open focuses
MARNE = T.once('marne', 1, T.after(2), 'Подполковник Хенч едет на фронт',
    'Между 1-й и 2-й армиями открылась щель в сорок километров. Мольтке посылает в штабы одного подполковника с правом говорить от его имени и повторяет, что войну, кажется, проиграли.',
    [('Сменить Мольтке', lines(pp(-15), T.change(2)), 1)], picture='marne')
SHELLS = T.once('shell_crisis', 2, T.after(3), 'Запасы пороха на исходе',
    'Без чилийской селитры пороха хватит на несколько месяцев. Химики обещают получать азот из воздуха, если им дадут заводы.',
    [('Дать химикам всё', '', 1)])
COMMAND = T.once('command_crisis', 3, T.after(24), 'Кризис Верховного командования',
    'Верден не сломал Францию, на Сомме союзники бьют из тысячи орудий, на востоке наступает Брусилов. Канцлер и генералы просят кайзера сменить начальника Генерального штаба.',
    [('Кайзер колеблется', pp(-15), 1)], picture='kaiser_front')
UBOATS = T.once('uboat_dispute', 4, lines(T.after(18), BRITAIN), 'Спор о подводной войне',
    'Адмиралы обещают поставить Англию на колени за полгода, если лодки начнут топить всех без предупреждения. Канцлер боится, что Америка вступит в войну.',
    [('Обе стороны просят решения', '', 1)])
TURNIP = T.once('turnip_winter', 5, any_of(T.after(29), lines(T.after(18), T.level(50))), 'Брюквенная зима',
    'Картофель погиб от гнили и морозов. Городам выдают кормовую брюкву вместо хлеба.',
    [('Ещё одну зиму мы не выдержим', T.change(4) + '\n' + stab(-.03), 1)], picture='turnip_winter')
RESOLUTION = T.once('peace_resolution', 6, any_of(T.after(35), lines(T.after(24), T.level(65))), 'Рейхстаг требует мира',
    'Центр, социал-демократы и прогрессисты внесли резолюцию о мире без аннексий. Военные грозят отставкой.',
    [('Впервые с 1914 года у рейхстага есть большинство', pp(-25), 1)], picture='reichstag')
T.once('revolution', 7, any_of(lines(T.after(51), T.level(75)), lines(T.after(40), T.level(100))), 'Ноябрьская революция',
    'Матросы Киля отказались выходить в море, за неделю советы взяли власть в городах. Кайзер уехал в Голландию, канцлером стал социал-демократ Эберт.',
    [('Подписать перемирие в Компьенском лесу', 'nd_ger_start_republic = yes\nnd_west_armistice = yes', 90), ('Республика продолжит войну', 'nd_ger_start_republic = yes', 10)], picture='november_1918')
T.event(8, 'Америка объявляет войну', 'После гибели американских судов президент Вильсон добился от Конгресса объявления войны. Ни одного солдата за океаном пока нет, но время теперь работает против нас.',
        [('Лодки успеют раньше', 'set_country_flag = nd_ger_america\nadd_ideas = ND_GER_america\nnd_west_america_enters = yes\n' + T.change(8), 1)])
EAST = T.once('russia_out', 9, T.after(40), 'Мир на Востоке',
    'В Петрограде правят большевики, в Брест-Литовске подписано перемирие. Впервые с 1914 года Германия может собрать все силы в одном месте.',
    [('Эшелоны идут на запад', lines(T.remove('two_fronts'), ws(.05), 'nd_west_from_the_east = yes'), 1)], picture='brest')
T.event(30, 'Письмо из Парижа', 'Через Берн пришёл запрос: согласится ли Германия на мир, если Франция откажется от Эльзаса и Лотарингии навсегда?',
        [('Предложить эти условия', 'FRA = { country_event = { id = nd_fra.30 days = 3 } }', 70), ('Победа близка, мир не нужен', ws(.03), 30)])

T.effects = f'''nd_ger_start_republic = {{
{T.remove('general_staff', 'army_school', 'parliamentary', 'military_dictatorship_idea', 'siege_law_idea')}
{T.add('revolution')}
{T.leader('ND_ebert', 'Фридрих Эберт', 'socialism')}
set_politics = {{ ruling_party = democratic elections_allowed = no }}
{pop('democratic', .25)}
{pop('communism', .10)}
set_cosmetic_tag = ND_GER_REPUBLIC
set_variable = {{ nd_ger_exhaustion = 60 }}
}}'''
T.loc |= {'ND_GER_REPUBLIC': 'Германская республика', 'ND_GER_REPUBLIC_DEF': 'Германская республика', 'ND_GER_REPUBLIC_ADJ': 'Германский'}
T.flags['ND_GER_REPUBLIC'] = [(0, 0, 0), (221, 0, 0), (255, 206, 0)]
T.decision('extra_rations', 'Дополнительные пайки', 'Выдать городам хлеб из армейских запасов.', 60, T.change(-4), 120)

FRA, ENG = T.war('FRA', 'Франция'), T.war('ENG', 'Британия')
f = T.focus
# ---------------------------------------------------------------- war in the West
f('mobilisation', 5, 0, 1, '', '', 'Поезд каждые десять минут', 'По мосту Гогенцоллернов в Кёльне две недели подряд идут эшелоны, и ни один не опаздывает.',
  lambda t: [ws(.05), xp(10), t.trains(40)], 'position_armies', 'MANPOWER')
f('strong_right_wing', 3, 1, 2, 'mobilisation', 'covering_lorraine', 'Усилить правое крыло', 'Говорят, старый граф Шлифен умер с этими словами. Три армии должны пройти через Бельгию и выйти к Парижу за сорок дней.',
  lambda t: [t.timed(45, 'army_speed_factor = 0.15; planning_speed = 0.20; supply_consumption_factor = -0.10', ('FRA', .10))], 'major_war', 'WAR_SUPPORT')
f('covering_lorraine', 7, 1, 2, 'mobilisation', 'strong_right_wing', 'Мешок в Лотарингии', 'Рупрехт Баварский просит резервы, чтобы разбить французов там, где они сами идут в западню.',
  lambda t: [t.timed(60, 'army_defence_factor = 0.10; army_attack_factor = 0.05', ('FRA', .10)), t.fort('Мец'), t.fort('Страсбург')], 'fortify_city', 'WAR_SUPPORT')
f('big_bertha', 2, 2, 2, 'strong_right_wing|covering_lorraine', '', 'Толстая Берта', 'Мортира Круппа калибра 42 сантиметра стреляет бетонобойным снарядом весом в восемьсот килограммов. О ней не знает даже союзник.',
  lambda t: [t.timed(120, 'fortification_damage = 0.50; army_artillery_attack_factor = 0.10'), t.guns(100)], 'army_artillery', 'WAR_SUPPORT')
f('through_limburg', 8, 2, 2, 'strong_right_wing|covering_lorraine', '', 'Через Лимбург', 'В первом варианте плана армия шла и через Голландию. Мольтке оставил её «дыхательным горлом» Германии.',
  lambda t: [t.note('holland', 'Германия объявит войну Нидерландам'), t.change(4), ws(-.05), 'declare_war_on = { target = HOL type = annex_everything }'], 'dangerous_deal', 'WAR_SUPPORT',
  [T.tip('Нидерланды нейтральны', 'NOT = { has_war_with = HOL }')], ai='always = no')
f('race_to_the_sea', 5, 3, 3, 'big_bertha|through_limburg', '', 'Обойти фланг', 'Фалькенхайн везёт армии с левого крыла на правое. Противник делает то же самое, и фронт дотягивается до моря.',
  lambda t: [t.timed(75, 'army_speed_factor = 0.10; planning_speed = 0.15', ('FRA', .05))], 'position_armies', 'WAR_SUPPORT', [MARNE])
f('young_regiments', 3, 4, 3, 'race_to_the_sea', 'dig_in', 'Полки добровольцев под Ипром', 'Студенты с шестинедельной выучкой идут на Лангемарк в сомкнутом строю.',
  lambda t: [t.timed(45, 'army_attack_factor = 0.10; planning_speed = 0.20', ('ENG', .15)), mp(40000), t.change(2)], 'major_war', 'WAR_SUPPORT', [ENG])
f('dig_in', 7, 4, 3, 'race_to_the_sea', 'young_regiments', 'Лопата и бетон', 'Окопы роют на высотах, даже если ради этого нужно отдать деревню внизу.',
  lambda t: [t.lasting('army_defence_factor = 0.05; max_dig_in_factor = 0.10'), t.tech('construction_tech')], 'fortify_city', 'WAR_SUPPORT', ai=none_of(BRITAIN))
f('gas_at_ypres', 2, 5, 3, 'young_regiments|dig_in', '', 'Операция «Дезинфекция»', 'Профессор Габер сам выбирает место для пяти тысяч баллонов. Его жена, тоже химик, просит его остановиться.',
  lambda t: [t.tech('artillery'), t.timed(60, 'breakthrough_factor = 0.15; army_attack_factor = 0.05'), ws(-.02)], 'army_artillery', 'WAR_SUPPORT', [SHELLS])
f('east_first', 8, 5, 5, 'young_regiments|dig_in', '', 'Год на Востоке', 'Пока Запад держится сам, лучшие корпуса едут к Горлице и Варшаве.',
  lambda t: [t.timed(240, 'army_defence_factor = 0.10; max_dig_in_factor = 0.10; army_attack_factor = -0.10'), mp(-40000), pp(75)], 'neutrality_focus', 'POLITICAL', [T.tip('Идёт седьмой месяц войны', T.after(6))], v=-4)
f('verdun', 3, 6, 5, 'gas_at_ypres|east_first', 'winter_line', 'Мельница на Маасе', 'Фалькенхайн выбирает место, ради которого французы бросят в бой последнего человека. Он забывает, что немцы поступят так же.',
  lambda t: [t.timed(240, 'army_artillery_attack_factor = 0.15; planning_speed = 0.15', ('FRA', .15)), t.guns(200), mp(-30000)], 'major_war', 'WAR_SUPPORT', [FRA, T.tip('Идёт второй год войны', T.after(17))], v=5)
f('winter_line', 7, 6, 5, 'gas_at_ypres|east_first', 'verdun', 'Ждать чужого наступления', 'Пусть союзники штурмуют проволоку. Каждый их прорыв обходится им втрое дороже, чем нам.',
  lambda t: [t.lasting('army_defence_factor = 0.05; army_core_defence_factor = 0.05'), mp(30000)], 'fortify_city', 'WAR_SUPPORT', [T.tip('Идёт второй год войны', T.after(17))], v=-3)
f('third_ohl', 3, 7, 3, 'verdun|winter_line', 'keep_falkenhayn', 'Третье Верховное командование', 'Гинденбург становится начальником Генерального штаба, Людендорф получает власть.',
  lambda t: [t.lasting('planning_speed = 0.10; army_org_factor = 0.03; political_power_factor = -0.05'), ws(.05)], 'military_sphere', 'POLITICAL', [COMMAND])
f('keep_falkenhayn', 7, 7, 3, 'verdun|winter_line', 'third_ohl', 'Сохранить Фалькенхайна', 'Кайзер не хочет отдавать армию героям Танненберга.',
  lambda t: [pp(50), t.lasting('army_defence_factor = 0.05; political_power_factor = 0.05'), ws(-.05)], 'military_sphere', 'POLITICAL', [COMMAND])
f('siegfried_line', 3, 8, 5, 'third_ohl|keep_falkenhayn', 'hold_every_metre', 'Операция «Альберих»', 'Армия уходит с Соммы на готовый бетон и оставляет за собой пустыню. Фронт короче на тринадцать дивизий.',
  lambda t: [t.lasting('army_core_defence_factor = 0.05; army_defence_factor = 0.08; supply_consumption_factor = -0.05'), t.fort('Сен-Кантен', 3), t.fort('Камбре', 3), t.fort('Лан', 2), t.change(-3)], 'fortify_city', 'WAR_SUPPORT',
  [fallen('Сен-Кантен')], v=2)
f('hold_every_metre', 7, 8, 5, 'third_ohl|keep_falkenhayn', 'siegfried_line', 'Ни метра назад', 'Каждая воронка на Сомме взята дорого, и отдавать её никто не хочет.',
  lambda t: [ws(.05), t.timed(180, 'max_dig_in_factor = 0.20; army_org_factor = -0.03'), mp(-30000)], 'position_armies', 'WAR_SUPPORT', v=3, ai=none_of(controls('Сен-Кантен')))
f('stormtroops', 5, 9, 5, 'siegfried_line|hold_every_metre', '', 'Штурмовые батальоны', 'Капитан Рор учит небольшие группы обходить узлы обороны. Полковник Брухмюллер учит артиллерию стрелять без пристрелки.',
  lambda t: [t.tech('infantry_weapons'), t.lasting('breakthrough_factor = 0.08; army_attack_factor = 0.03'), xp(20)], 'special_forces', 'RESEARCH')
f('michael', 3, 10, 5, 'stormtroops', 'eastern_wall', 'Операция «Михаэль»', 'Шесть тысяч орудий и семьдесят четыре дивизии. Людендорф говорит: «Мы пробьём дыру, остальное приложится».',
  lambda t: [t.timed(150, 'army_attack_factor = 0.15; breakthrough_factor = 0.15; planning_speed = 0.25; army_speed_factor = 0.10', ('ENG', .10)), mp(-60000)], 'major_war', 'WAR_SUPPORT', [EAST], v=6)
f('eastern_wall', 7, 10, 5, 'stormtroops', 'michael', 'Крепость Европа', 'Свежие дивизии с Востока встают в оборону. Пусть Америка объясняет своим матерям, зачем им Седан.',
  lambda t: [t.lasting('army_defence_factor = 0.10; max_dig_in_factor = 0.10'), stab(.03), t.fort('Мец', 2), t.fort('Седан', 2)], 'fortify_city', 'WAR_SUPPORT', [EAST], v=-6)
f('paris_gun', 4, 11, 3, 'michael|eastern_wall', '', 'Труба кайзера Вильгельма', 'Снаряд поднимается на сорок километров и падает на Париж через три минуты. Целиться можно только в город.',
  lambda t: [ws(.05), t.opinion('FRA', -25), 'if = { limit = { FRA = { exists = yes has_war_with = GER } } FRA = { add_stability = -0.03 } }'], 'army_artillery', 'WAR_SUPPORT', [FRA, fallen('Лан')])
# ---------------------------------------------------------------- occupied lands and the lands at home
f('government_general', 10, 6, 5, 'gas_at_ypres|east_first', '', 'Генерал-губернаторство Бельгия', 'Фон Биссинг хочет получить страну, которая работает, а не горит.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03; local_resources_factor = 0.05', WORK), pp(25)], 'demand_territory', 'INDUSTRY', [fallen('Брюссель')], v=-4)
f('briey_iron', 12, 7, 5, 'government_general', '', 'Руда Бриэ и Лонгви', 'Промышленники просят записать рудники в условия мира, а пока просто вывозят руду.',
  lambda t: [t.lasting('local_resources_factor = 0.05; industrial_capacity_factory = 0.03', WORK), t.claims('Бриэ', 'Лонгви')], 'demand_territory', 'INDUSTRY', [fallen('Бриэ')], v=-3)
f('deport_workers', 10, 7, 3, 'government_general', '', 'Бельгийские руки', 'Людендорф требует двести тысяч рабочих. Мир снова пишет о гуннах.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.04', WORK), t.add('atrocities'), 'if = { limit = { country_exists = BEL } BEL = { add_war_support = 0.05 } }'], 'political_pressure', 'INDUSTRY', [T.tip('Идёт третий год войны', T.after(25))])
# ---------------------------------------------------------------- economy
f('raw_materials', 18, 0, 5, '', '', 'Отдел военного сырья', 'Вальтер Ратенау берёт под учёт металлы, хлопок и каучук.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.05', WORK), pp(25)], 'production', 'INDUSTRY', v=-3)
f('haber_bosch', 16, 1, 7, 'raw_materials', '', 'Азот из воздуха', 'Способ Габера и Боша заменяет чилийскую селитру. Завод в Оппау под Мангеймом работает без остановки.',
  lambda t: [t.factory('Мангейм', 'industrial_complex'), t.factory('Мангейм')], 'production2', 'INDUSTRY', [SHELLS], v=-2)
f('ruhr', 18, 1, 5, 'raw_materials', '', 'Кузница Рура', 'Эссен и Дортмунд не гасят печей. Шахтёры получают двойной паёк и отсрочку от призыва.',
  lambda t: [t.factory('Эссен'), t.factory('Дортмунд')], 'construct_mil_factory', 'INDUSTRY')
f('rhine_bridges', 14, 1, 5, 'raw_materials', '', 'Мосты через Рейн', 'У Ремагена, Энгерса и Рюдесхайма строят новые мосты. Каждый назовут именем полководца.',
  lambda t: [t.trains(40), t.lasting('production_speed_rail_way_factor = 0.15; supply_consumption_factor = -0.05', WORK)], 'construct_infrastructure', 'INDUSTRY')
f('bread_cards', 20, 2, 5, 'raw_materials', 'market_grain', 'Хлебные карточки', 'Государство скупает зерно и делит его поровну.',
  lambda t: [t.lasting('consumer_goods_factor = -0.02; stability_factor = -0.02', WORK)], 'consumer_goods', 'STABILITY', v=-5)
f('market_grain', 22, 2, 5, 'raw_materials', 'bread_cards', 'Свободная торговля хлебом', 'Крестьяне везут зерно охотнее, если им платят.',
  lambda t: [pp(50), t.lasting('stability_factor = 0.03; consumer_goods_factor = 0.02', WORK)], 'trade', 'STABILITY', v=2)
f('krupp_artillery', 18, 2, 5, 'ruhr', '', 'Тяжёлая артиллерия Круппа', 'Гаубицы калибра 150 и 210 мм решают судьбу позиций.',
  lambda t: [t.tech('artillery', 2), t.guns(300)], 'army_artillery', 'RESEARCH')
f('fokker', 14, 2, 5, 'rhine_bridges', '', 'Бич Фоккера', 'Молодой голландец научил пулемёт стрелять сквозь винт. Бёльке и Иммельман пробуют его над Фландрией.',
  lambda t: [t.tech('light_air', 2), 'air_experience = 25'], 'build_airforce', 'RESEARCH')
f('unrestricted_uboats', 20, 4, 5, 'bread_cards|market_grain', 'cruiser_rules', 'Неограниченная подводная война', 'Лодки топят любые суда вокруг Британских островов.',
  lambda t: [ws(.05), t.note('america', 'Через 60 дней в войну вступят Соединённые Штаты'), 'hidden_effect = { ' + t.fire(8, 60) + ' }'], 'dangerous_deal', 'WAR_SUPPORT', [UBOATS, T.tip('Идёт третья зима войны', T.after(28))], v=-8)
f('cruiser_rules', 22, 4, 5, 'bread_cards|market_grain', 'unrestricted_uboats', 'Война по призовому праву', 'Лодки предупреждают торговые суда, канцлер бережёт отношения с Вашингтоном.',
  lambda t: [pp(50), stab(.02)], 'neutrality_focus', 'POLITICAL', [UBOATS], v=-2)
f('hindenburg_programme', 16, 8, 7, 'krupp_artillery;third_ohl|keep_falkenhayn', 'steady_production', 'Программа Гинденбурга', 'Удвоить снаряды и утроить пулемёты к весне, чего бы это ни стоило.',
  lambda t: [t.factory('Эссен', n=2), t.factory('Дюссельдорф', n=2), t.lasting('industrial_capacity_factory = 0.10; consumer_goods_factor = 0.04', WORK)], 'construct_mil_factory', 'INDUSTRY', v=6)
f('steady_production', 18, 8, 7, 'krupp_artillery;third_ohl|keep_falkenhayn', 'hindenburg_programme', 'Беречь силы страны', 'Министерства отвергают рекорды и чинят станки и дороги.',
  lambda t: [t.factory('Кёльн', 'industrial_complex'), t.lasting('production_factory_max_efficiency_factor = 0.05; stability_factor = 0.03', WORK)], 'construct_civ_factory', 'INDUSTRY', v=-3)
f('auxiliary_service', 16, 9, 5, 'hindenburg_programme', '', 'Закон о вспомогательной службе', 'Все мужчины от 17 до 60 лет обязаны работать на войну.',
  lambda t: [mp(80000), t.lasting('industrial_capacity_factory = 0.03; stability_factor = -0.02', WORK)], 'allies_build_infantry', 'MANPOWER', v=2)
f('anti_tank_rifle', 18, 9, 5, 'hindenburg_programme|steady_production', '', 'Ружьё против танка', 'Маузер калибра тринадцать миллиметров ломает ключицу стрелку и пробивает броню Mark IV.',
  lambda t: [t.tech('armor'), t.lasting('army_defence_factor = 0.03')], 'special_forces', 'RESEARCH')
f('ersatz', 20, 6, 5, 'unrestricted_uboats|cruiser_rules', '', 'Эрзацы', 'Кофе из желудей, ткань из бумаги, хлеб из брюквы.',
  lambda t: [t.lasting('consumer_goods_factor = -0.02; stability_factor = -0.01', WORK)], 'consumer_goods', 'STABILITY', [TURNIP], v=-5)
f('bread_peace', 20, 11, 5, 'ersatz', '', 'Хлебный мир', 'Украинское зерно должно спасти Берлин и Вену от голода.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03', WORK), stab(.05)], 'trade', 'STABILITY', [EAST], v=-10)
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
f('military_dictatorship', 26, 8, 5, 'fatherland_party;third_ohl', '', 'Тихая диктатура', 'Людендорф меняет канцлеров и решает за правительство.',
  lambda t: [pp(100), t.lasting('political_power_factor = 0.10; stability_factor = -0.05; industrial_capacity_factory = 0.05')], 'military_sphere', 'POLITICAL', v=3)
f('war_aims', 28, 8, 5, 'fatherland_party', '', 'Сентябрьская программа', 'Льеж, Бриэ, побережье Фландрии. Чем дальше победа, тем длиннее список.',
  lambda t: [ws(.05), cp(25), t.lasting('army_attack_factor = 0.03; war_support_factor = 0.03')], 'demand_territory', 'WAR_SUPPORT')
f('suffrage_reform', 30, 6, 5, 'peace_resolution', '', 'Равное право голоса', 'Прусские трёхклассные выборы уходят в прошлое.',
  lambda t: [stab(.05), pop('democratic', .10)], 'national_unity', 'STABILITY', v=-4)
f('erzberger_mission', 32, 6, 5, 'peace_resolution', '', 'Миссия Эрцбергера', 'Депутат Центра ищет посредников в Риме, Стокгольме и Берне.',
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
f('march_home', 36, 2, 5, 'groener_pact', '', 'Марш за Рейн', 'Два миллиона человек должны уйти из Франции и Бельгии за тридцать один день. Уходят с оркестрами.',
  lambda t: [xp(20), t.lasting('army_org_factor = 0.05; supply_consumption_factor = -0.10', MEN), t.fort('Кобленц'), t.fort('Майнц')], 'position_armies', 'WAR_SUPPORT', branch=REV)
f('national_assembly', 38, 2, 5, 'groener_pact', '', 'Национальное собрание', 'В Веймаре пишут конституцию республики.',
  lambda t: [t.remove('revolution'), stab(.10), pop('democratic', .15)], 'national_unity', 'POLITICAL', branch=REV, v=-15)
f('red_ruhr', 41, 2, 5, 'all_power_to_councils', '', 'Красный Рур', 'Шахтёры получают винтовки с армейских складов и ключи от контор.',
  lambda t: [t.remove('revolution'), mp(50000), t.rifles(5000), t.factory('Эссен', 'industrial_complex')], 'production', 'INDUSTRY', branch=REV, v=-8)

T.plan = '''mobilisation strong_right_wing burgfrieden big_bertha raw_materials race_to_the_sea haber_bosch war_loans young_regiments ruhr gas_at_ypres bread_cards east_first krupp_artillery
government_general siege_law rhine_bridges fokker verdun briey_iron unrestricted_uboats third_ohl hindenburg_programme siegfried_line deport_workers ersatz easter_message auxiliary_service
stormtroops fatherland_party anti_tank_rifle war_aims military_dictatorship michael bread_peace paris_gun council_of_deputies groener_pact national_assembly march_home'''.split()

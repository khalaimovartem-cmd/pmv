"""Focus tree of the White movement: the Volunteer Army, the Armed Forces of South Russia, Wrangel's Crimea."""
from focus_lib import *

T = Tree('WRS', 'Белое движение', 'unity', 'Единство белых', False, 55, 6)
T.crisis_text = ('Монархисты, республиканцы и казаки сошлись только в ненависти к большевикам, и единство тает каждый месяц. '
                 'Ниже 40 тылы гниют, ниже 20 армия разваливается. Его поднимают победы, общая программа и порядок в тылу.')
T.idea('officers', 'Офицерские полки', 'Капитаны и поручики идут в атаку рядовыми, без выстрела и в полный рост.', 'army_attack_factor = 0.10; army_org_factor = 0.10; conscription_factor = -0.05', MEN, start=True)
T.idea('no_programme', 'Непредрешенчество', 'Все вопросы отложены до Учредительного собрания, и никто не знает, за что воюет армия.', 'stability_factor = -0.10; political_power_factor = -0.10', start=True)
T.idea('grabbing', '«Грабьармия»', 'Обозы длиннее полков, комендатуры торгуют реквизированным сукном.', 'supply_consumption_factor = 0.10; stability_factor = -0.10; army_org_factor = -0.05')
T.idea('falling_apart', 'Развал тыла', 'Атаманы не выполняют приказов, в тылу хозяйничают зелёные.', 'supply_consumption_factor = 0.20; army_org_factor = -0.20; conscription_factor = -0.10')
T.two_levels(('grabbing', 40), ('falling_apart', 20), low_is_bad=True)
T.monthly = 'set_temp_variable = { nd_wrs_change = -1 }'
T.effects = f'''# Events of the civil war move the scale through these effects, see tools/civil_war.py
{chr(10).join(f"nd_wrs_{name} = {{{chr(10)}set_temp_variable = {{ nd_wrs_change = {value} }}{chr(10)}nd_wrs_change_crisis = yes{chr(10)}}}" for name, value in (("unite", 5), ("divide", -15), ("win", 10), ("lose", -10)))}
nd_wrs_raise = {{
{city('Юзовка')} = {{
create_unit = {{ division = "division_template = \\"Dobrovolcheskiy Polk\\" start_experience_factor = 0.4 start_equipment_factor = 1" owner = WRS count = 8 }}
}}
}}
nd_wrs_raise_cavalry = {{
{city('Юзовка')} = {{
create_unit = {{ division = "division_template = \\"Kazachya Brigada\\" start_experience_factor = 0.4 start_equipment_factor = 1" owner = WRS count = 6 }}
}}
}}
nd_wrs_accept_borders = {{
{chr(10).join(when(f'country_exists = {t}', f'if = {{ limit = {{ has_war_with = {t} }} white_peace = {t} }}', f'{t} = {{ add_opinion_modifier = {{ target = WRS modifier = nd_wrs_opinion_plus_50 }} }}') for t in ('UKR', 'POL', 'FIN', 'EST'))}
}}'''
T.opinions['nd_wrs_opinion_plus_50'] = 50
T.decision('order_in_rear', 'Навести порядок в тылу', 'Военно-полевые суды для интендантов и мародёров.', 60, T.change(6), 120)

REDS = T.war('SOV', 'Советская Россия')
BASE = T.holds('Юзовка')
AID = T.tip('Действует национальный дух «Помощь союзников»', 'has_idea = nd_civ_allied_aid')
f = T.focus
# ---------------------------------------------------------------- war
f('volunteer_army', 5, 0, 2, '', '', 'Добровольческая армия', 'Три тысячи офицеров, юнкеров и студентов расписываются в тетради о вступлении.',
  lambda t: [ws(.05), xp(15), mp(15000)], 'allies_build_infantry', 'MANPOWER')
f('coloured_regiments', 3, 1, 4, 'volunteer_army', '', 'Цветные полки', 'Корниловцы, марковцы, дроздовцы и алексеевцы пришивают свои погоны.',
  lambda t: [t.note('raise', 'Появляются 8 добровольческих полков'), 'hidden_effect = { nd_wrs_raise = yes }', t.lasting('army_attack_factor = 0.05; army_morale_factor = 0.05', MEN)], 'special_forces', 'ARMY_XP', [BASE], v=3)
f('cossack_alliance', 7, 1, 4, 'volunteer_army', '', 'Союз с казачеством', 'Донской круг и Кубанская рада дают полки, если их не трогают в станицах.',
  lambda t: [t.note('cavalry', 'Появляются 6 казачьих бригад'), 'hidden_effect = { nd_wrs_raise_cavalry = yes }', mp(30000)], 'allies_build_infantry', 'MANPOWER', [BASE], v=3)
f('unified_command', 5, 2, 4, 'coloured_regiments|cossack_alliance', '', 'Вооружённые силы Юга России', 'Атаман Краснов уступает, и Деникин принимает общее командование.',
  lambda t: [t.lasting('army_org_factor = 0.05; planning_speed = 0.15'), cp(30)], 'position_armies', 'WAR_SUPPORT', v=8)
f('tsaritsyn', 3, 3, 4, 'unified_command', 'kharkov_first', 'Через Царицын', 'Врангель предлагает сначала соединиться с Колчаком на Волге.',
  lambda t: [t.timed(150, 'supply_consumption_factor = -0.10; army_core_defence_factor = 0.10', ('SOV', .10)), t.rifles(8000)], 'territory_or_war', 'WAR_SUPPORT', [REDS], v=4)
f('kharkov_first', 7, 3, 4, 'unified_command', 'tsaritsyn', 'На Харьков и Курск', 'Май-Маевский с рельсов бьёт по стыкам красных армий.',
  lambda t: [t.timed(150, 'army_speed_factor = 0.20; planning_speed = 0.20', ('SOV', .15))], 'territory_or_war', 'WAR_SUPPORT', [REDS], v=2)
f('mamontov_raid', 7, 4, 3, 'kharkov_first|tsaritsyn', '', 'Рейд Мамонтова', 'Девять тысяч сабель идут по тылам красных и возвращаются с обозом на шестьдесят вёрст.',
  lambda t: [f'if = {{ limit = {{ country_exists = SOV }} SOV = {{ add_stability = -0.05 add_war_support = -0.03 }} }}', t.rifles(5000), xp(15)], 'special_forces', 'WAR_SUPPORT', [REDS], v=-4)
f('moscow_directive', 5, 5, 5, 'mamontov_raid|tank_school', 'fortress_south', 'Московская директива', 'Три армии получают приказ занять Москву.',
  lambda t: [t.timed(180, 'army_attack_factor = 0.10; army_speed_factor = 0.15; supply_consumption_factor = 0.10', ('SOV', .20)), ws(.10)], 'major_war', 'WAR_SUPPORT',
  [REDS, T.holds('Харьков', 'Купянск', 'Бахмут')], v=5)
f('fortress_south', 3, 5, 5, 'mamontov_raid|tank_school', 'moscow_directive', 'Крепость Юг', 'Маленькая страна, которую можно удержать и накормить.',
  lambda t: [t.lasting('army_core_defence_factor = 0.15; max_dig_in_factor = 0.15'), t.fort('Юзовка', 2)], 'fortify_city', 'WAR_SUPPORT', [REDS],
  ai=none_of(*(controls(n) for n in ('Харьков', 'Купянск', 'Бахмут'))))
f('russian_army', 4, 6, 5, 'moscow_directive|fortress_south', '', 'Русская армия', 'Врангель расстреливает мародёров, кормит полки и возвращает им строй.',
  lambda t: [t.remove('grabbing'), t.lasting('army_org_factor = 0.10; army_core_defence_factor = 0.05', MEN), t.note('raise', 'Появляются 8 добровольческих полков'), 'hidden_effect = { nd_wrs_raise = yes }'],
  'allies_build_infantry', 'ARMY_XP', [BASE], v=10)
# ---------------------------------------------------------------- supply
f('donbass_coal', 13, 0, 5, '', '', 'Донецкий уголь', 'Шахтёры не любят офицеров, но любят жалованье.',
  lambda t: [t.factory('Юзовка', 'industrial_complex'), t.lasting('industrial_capacity_factory = 0.05', WORK)], 'construct_civ_factory', 'INDUSTRY', [BASE])
f('taganrog_works', 12, 1, 5, 'donbass_coal', '', 'Таганрогские заводы', 'Балтийский завод чинит бронепоезда и точит гильзы.',
  lambda t: [t.factory('Мариуполь'), t.trains(20)], 'construct_mil_factory', 'INDUSTRY', [T.holds('Мариуполь')])
f('armoured_trains', 14, 1, 5, 'donbass_coal', '', 'Бронепоезда', '«Единая Россия» и «Иоанн Калита» ведут пехоту вдоль насыпи.',
  lambda t: [t.trains(15), t.guns(80), t.timed(365, 'army_artillery_attack_factor = 0.10')], 'army_artillery', 'INDUSTRY')
f('allied_convoys', 13, 2, 4, 'taganrog_works|armoured_trains', '', 'Английские транспорты', 'Генерал Хольман раздаёт шинели, «Льюисы» и советы.',
  lambda t: [t.rifles(15000), t.guns(250), t.stock('support_equipment_1', 1500)], 'trade', 'INDUSTRY', [AID], v=3)
f('tank_school', 12, 3, 5, 'allied_convoys', '', 'Школа английских танков', 'Экипажи Mark V и «Уиппетов» готовят в Таганроге за месяц.',
  lambda t: [t.timed(540, 'army_attack_factor = 0.08; army_armor_attack_factor = 0.10'), t.tech('armor')], 'build_tank', 'RESEARCH')
f('air_division', 14, 3, 5, 'allied_convoys', '', 'Авиаотряды генерала Кравцевича', 'RE.8 и «Кемелы» с трёхцветными кругами ищут красную конницу.',
  lambda t: ['add_equipment_to_stockpile = { type = nd_fighter_1915_equipment amount = 80 producer = WRS }', 'air_experience = 15'], 'build_airforce', 'RESEARCH')
f('clean_the_rear', 13, 4, 5, 'tank_school|air_division', '', 'Чистка тыла', 'Комендантов меняют, склады пересчитывают, спекулянтов сажают.',
  lambda t: [t.lasting('supply_consumption_factor = -0.10; political_power_factor = 0.05', WORK)], 'political_pressure', 'STABILITY', v=10)
# ---------------------------------------------------------------- politics
f('bykhov_programme', 21, 0, 3, '', '', 'Быховская программа', 'Документ, который Корнилов и его товарищи написали в тюрьме.',
  lambda t: [pp(75), stab(.03)], 'national_unity', 'POLITICAL')
f('undivided_russia', 19, 1, 5, 'bykhov_programme', 'recognise_borderlands', 'Единая и неделимая', 'Никаких самостийных правительств на русской земле.',
  lambda t: [ws(.08), t.lasting('army_core_attack_factor = 0.05', MEN), t.opinion('UKR POL FIN', -50)], 'demand_territory', 'WAR_SUPPORT', v=5)
f('recognise_borderlands', 23, 1, 5, 'bykhov_programme', 'undivided_russia', 'Признать окраины', 'Маннергейм и Пилсудский готовы помочь тому, кто признает их границы.',
  lambda t: [t.note('borders', 'Мир и дружба с Украиной, Польшей, Финляндией и Эстонией'), 'hidden_effect = { nd_wrs_accept_borders = yes }', t.rifles(6000)], 'dangerous_deal', 'POLITICAL', v=-10)
f('special_conference', 21, 2, 5, 'undivided_russia|recognise_borderlands', '', 'Особое совещание', 'Кадеты и монархисты делят министерства в екатеринодарской гостинице.',
  lambda t: [pp(100), t.lasting('political_power_factor = 0.10')], 'national_unity', 'POLITICAL', v=3)
f('constituent_oath', 19, 3, 5, 'special_conference', 'crown', 'Земский собор решит', 'Армия клянётся вернуть народу право выбора.',
  lambda t: [t.remove('no_programme'), stab(.10), pop('democratic', .20)], 'propaganda', 'STABILITY', v=5)
f('crown', 23, 3, 5, 'special_conference', 'constituent_oath', 'За царя', 'Офицерские собрания поют старый гимн уже не шёпотом.',
  lambda t: [t.remove('no_programme'), ws(.10), stab(-.05), t.lasting('army_org_factor = 0.05; conscription_factor = -0.03')], 'military_sphere', 'POLITICAL', v=-5)
f('osvag', 21, 4, 4, 'constituent_oath|crown', '', 'ОСВАГ', 'Художники и профессора рисуют плакаты для неграмотных волостей.',
  lambda t: [t.lasting('war_support_factor = 0.05; stability_factor = 0.03')], 'propaganda', 'WAR_SUPPORT', v=3)
f('land_law', 20, 5, 6, 'osvag', '', 'Закон о земле', 'Кривошеин оформляет крестьянам то, что они уже запахали.',
  lambda t: [t.lasting('conscription_factor = 0.15; stability_factor = 0.10', MEN), mp(50000)], 'consumer_goods', 'STABILITY', v=15)
f('supreme_ruler', 22, 5, 5, 'osvag', '', 'Признать Верховного правителя', 'Деникин подчиняется Колчаку, и у белых впервые одно правительство.',
  lambda t: [stab(.05), ws(.05), pp(50), t.lasting('coordination_bonus = 0.03')], 'national_unity', 'POLITICAL', [T.tip('Колчак принял власть в Омске', 'SOV = { has_idea = nd_civ_eastern_front }')], v=10)

T.plan = '''volunteer_army cossack_alliance bykhov_programme coloured_regiments undivided_russia unified_command donbass_coal special_conference kharkov_first allied_convoys
armoured_trains constituent_oath mamontov_raid tank_school osvag moscow_directive supreme_ruler clean_the_rear russian_army land_law'''.split()

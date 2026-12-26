"""Focus tree of Ukraine: the Central Rada, the Hetmanate and the Directory."""
from focus_lib import *

T = Tree('UKR', 'Украина', 'village', 'Поддержка села', False, 55, 6)
T.crisis_text = ('Республику держит село, а селу нужны земля и покой. Каждый месяц войны и каждая реквизиция подтачивают поддержку. '
                 'Ниже 40 начинается повстанчество, ниже 20 страна распадается на вотчины атаманов.')
T.idea('ukrainised_corps', 'Украинизированные части', 'Полки старой армии сменили кокарды, но не все готовы стрелять.', 'army_org_factor = -0.10; conscription_factor = 0.05', MEN, start=True)
T.idea('uprisings', 'Сельские восстания', 'Обозы без охраны не доходят до станции.', 'supply_consumption_factor = 0.10; stability_factor = -0.10')
T.idea('warlords', 'Каждое село само за себя', 'Зелёный, Григорьев и Махно собирают по десять тысяч штыков.', 'supply_consumption_factor = 0.20; stability_factor = -0.15; conscription_factor = -0.15; army_org_factor = -0.10')
T.two_levels(('uprisings', 40), ('warlords', 20), low_is_bad=True)
T.monthly = 'set_temp_variable = { nd_ukr_change = -1 }'
T.effects = f'''{chr(10).join(f"nd_ukr_{name} = {{{chr(10)}set_temp_variable = {{ nd_ukr_change = {value} }}{chr(10)}nd_ukr_change_crisis = yes{chr(10)}}}" for name, value in (("win", 10), ("lose", -10)))}
nd_ukr_raise = {{
if = {{
limit = {{ {controls('Киев')} }}
{city('Киев')} = {{
create_unit = {{ division = "division_template = \\"Pikhotnyi Polk\\" start_experience_factor = 0.3 start_equipment_factor = 1" owner = UKR count = 6 }}
}}
}}
}}'''
T.decision('talk_to_village', 'Послать агитаторов в сёла', 'Кооператоры и учителя объясняют, за что воюет Киев.', 60, T.change(6), 120)
KIEV = T.holds('Киев')
HETMAN = T.tip('У власти гетман', 'has_country_flag = nd_ukr_hetman')
f = T.focus
RAISE = lambda t: [t.note('raise', 'Появляются 6 пехотных полков'), 'hidden_effect = { nd_ukr_raise = yes }']
# ---------------------------------------------------------------- politics
f('general_secretariat', 5, 0, 2, '', '', 'Генеральный секретариат', 'Писатель Винниченко собирает министров в бывшем Педагогическом музее.',
  lambda t: [pp(75), stab(.03)], 'national_unity', 'POLITICAL')
f('land_to_village', 3, 1, 4, 'general_secretariat', 'respect_property', 'Земля селу без выкупа', 'Помещичьи имения переходят земельным комитетам.',
  lambda t: [t.lasting('conscription_factor = 0.05; stability_factor = 0.05', MEN)], 'consumer_goods', 'STABILITY', v=15)
f('respect_property', 7, 1, 4, 'general_secretariat', 'land_to_village', 'Не трогать имений', 'Сахарные заводы и экономии дают то, чем можно платить союзникам.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.05; consumer_goods_factor = -0.05', WORK), pp(50)], 'construct_civ_factory', 'INDUSTRY', v=-10)
f('fourth_universal', 5, 2, 4, 'land_to_village|respect_property', '', 'Четвёртый Универсал', 'Украина объявляет себя ничьим не подчинённым, свободным, суверенным государством.',
  lambda t: [ws(.10), stab(.05), t.lasting('army_core_defence_factor = 0.05')], 'propaganda', 'WAR_SUPPORT', v=5)
f('directory', 3, 3, 5, 'fourth_universal', 'strong_hand', 'Социалистическая республика', 'Трудовой конгресс вместо парламента, земля и восьмичасовой день.',
  lambda t: [stab(.05), t.lasting('stability_factor = 0.05; political_power_factor = 0.05')], 'political_pressure', 'POLITICAL', v=10)
f('strong_hand', 7, 3, 5, 'fourth_universal', 'directory', 'Твёрдая рука', 'Порядок наводят старые чиновники и офицерские дружины.',
  lambda t: [pp(75), t.lasting('political_power_factor = 0.15; conscription_factor = -0.03')], 'military_sphere', 'POLITICAL', v=-8)
f('academy', 7, 4, 5, 'strong_hand|directory', '', 'Академия наук', 'Вернадский открывает академию, университеты и национальную библиотеку посреди войны.',
  lambda t: [t.lasting('research_speed_factor = 0.05'), 'add_research_slot = 1'], 'national_unity', 'RESEARCH', [KIEV], v=3)
f('act_of_unity', 5, 4, 4, 'strong_hand|directory', '', 'Акт соборности', 'На Софийской площади объявлено о соединении с западными землями.',
  lambda t: ['\n'.join(f'{city(n)} = {{ add_core_of = UKR }}' for n in ('Львов', 'Тарнополь', 'Станиславов', 'Коломыя', 'Стрый', 'Броды', 'Теребовля')), ws(.05)], 'demand_territory', 'WAR_SUPPORT', [KIEV], v=5)
f('treaty_with_warsaw', 3, 4, 4, 'strong_hand|directory', '', 'Варшавский договор', 'Петлюра отдаёт Галицию, Пилсудский обещает Киев.',
  lambda t: [t.opinion('POL', 50), t.rifles(8000), t.guns(100), ws(-.03)], 'dangerous_deal', 'POLITICAL', [T.tip('Польша независима', 'country_exists = POL')], v=-5)
# ---------------------------------------------------------------- army
f('free_cossacks', 13, 0, 3, '', '', 'Вольное казачество', 'Уездные сотни в шароварах из театральных складов учатся стрелять по-настоящему.',
  lambda t: [mp(30000), *RAISE(t)], 'allies_build_infantry', 'MANPOWER', [KIEV], v=2)
f('sich_riflemen', 12, 1, 4, 'free_cossacks', '', 'Сечевые стрельцы', 'Галичане Коновальца становятся лучшим полком столицы.',
  lambda t: [xp(20), t.lasting('army_org_factor = 0.05; army_core_defence_factor = 0.05', MEN)], 'special_forces', 'ARMY_XP')
f('blue_coats', 14, 1, 4, 'free_cossacks', '', 'Синежупанники', 'Пленных украинцев из германских лагерей одевают в синие жупаны и везут домой.',
  lambda t: [*RAISE(t), t.rifles(4000)], 'allies_build_infantry', 'MANPOWER', [KIEV, T.tip('Германия ещё не проиграла войну', 'NOT = { GER = { has_country_flag = nd_ger_revolution } }')])
f('regular_army', 13, 2, 5, 'sich_riflemen|blue_coats', '', 'Восемь корпусов', 'Генштаб составляет расписание армии мирного времени на триста тысяч человек.',
  lambda t: [t.remove('ukrainised_corps'), t.lasting('training_time_army_factor = -0.10; army_org_factor = 0.05', MEN)], 'position_armies', 'MANPOWER', v=-3)
f('crimean_march', 12, 3, 4, 'regular_army', '', 'Поход Болбочана', 'Запорожский корпус идёт по железной дороге на юг, обгоняя союзников.',
  lambda t: [t.timed(120, 'army_speed_factor = 0.20; planning_speed = 0.20', ('SOV', .15)), xp(10)], 'territory_or_war', 'WAR_SUPPORT', [T.war('SOV', 'Советская Россия')], v=3)
f('iron_division', 14, 3, 4, 'regular_army', '', 'Железная дивизия', 'Удовиченко держит фронт с половиной штата и без сапог.',
  lambda t: [t.timed(365, 'army_core_defence_factor = 0.15; army_morale_factor = 0.10')], 'fortify_city', 'WAR_SUPPORT', [T.war('SOV', 'Советская Россия')], v=3)
f('winter_campaign', 13, 4, 5, 'crimean_march|iron_division', '', 'Зимний поход', 'Омельянович-Павленко уводит пять тысяч бойцов по тылам врага на пять месяцев.',
  lambda t: [t.lasting('supply_consumption_factor = -0.10; out_of_supply_factor = -0.10', MEN), xp(25)], 'special_forces', 'WAR_SUPPORT', [T.tip('Война с красными или с белыми', any_of('has_war_with = SOV', 'has_war_with = WRS'))], v=8)
# ---------------------------------------------------------------- economy
f('own_money', 21, 0, 4, '', '', 'Гривна', 'Нарбут рисует купюры, под которые нет ни золота, ни бумаги.',
  lambda t: [pp(50), t.lasting('consumer_goods_factor = -0.05', WORK)], 'consumer_goods', 'INDUSTRY')
f('kiev_arsenal', 20, 1, 5, 'own_money', '', 'Киевский арсенал', 'Рабочих, бастовавших в январе, уговаривают вернуться к станкам.',
  lambda t: [t.factory('Киев'), t.rifles(3000)], 'construct_mil_factory', 'INDUSTRY', [KIEV])
f('grain_for_guns', 22, 1, 5, 'own_money', '', 'Зерно за оружие', 'Склады старой армии выкупают хлебом.',
  lambda t: [t.rifles(12000), t.guns(200)], 'trade', 'INDUSTRY', v=-6)
f('odessa_depots', 22, 2, 4, 'kiev_arsenal|grain_for_guns', '', 'Склады Румынского фронта', 'Всё, что не успели раздать, лежит в Одессе и Тирасполе.',
  lambda t: [t.guns(150), t.trains(20), t.stock('support_equipment_1', 800)], 'army_artillery', 'INDUSTRY', [T.holds('Одесса')])
f('sugar_industry', 20, 2, 5, 'kiev_arsenal|grain_for_guns', '', 'Сахарозаводчики', 'Сахар берут все: и немцы, и поляки, и французы.',
  lambda t: [t.factory('Винница', 'industrial_complex'), t.factory('Черкассы', 'industrial_complex')], 'construct_civ_factory', 'INDUSTRY')

T.plan = '''general_secretariat land_to_village free_cossacks fourth_universal blue_coats sich_riflemen regular_army own_money directory grain_for_guns crimean_march act_of_unity
kiev_arsenal iron_division treaty_with_warsaw odessa_depots winter_campaign academy sugar_industry'''.split()

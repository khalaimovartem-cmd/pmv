"""Focus tree of Belgium, Western Front. The branch on the Yser works for a government in exile."""
from focus_lib import *

T = Tree('BEL', 'Королевство Бельгия', 'spirit', 'Стойкость', False, 75, 8)
T.crisis_text = ('Стойкость падает каждый месяц войны и быстрее, пока враг стоит в Брюсселе. Ниже 40 армия устаёт, ниже 20 солдаты не верят в возвращение. '
                 'Её поднимают король на передовой, помощь союзников и клочок своей земли за Изером.')
T.idea('brave_little_belgium', 'Маленькая храбрая Бельгия', 'Страна, которую просили только пропустить чужую армию, ответила отказом. Этого не забудет весь мир.',
       'army_core_defence_factor = 0.10; war_support_factor = 0.10; surrender_limit = 0.10', MEN, start=True)
T.idea('unfinished_reform', 'Реформа 1913 года', 'Всеобщую повинность приняли год назад. Полки удвоились на бумаге, офицеров и пулемётов на них не хватило.',
       'army_org_factor = -0.10; training_time_army_factor = 0.15; planning_speed = -0.10', MEN, start=True)
T.idea('army_of_the_yser', 'Армия на Изере', 'Сорок километров насыпи, канала и затопленных польдеров. Пока король стоит здесь, Бельгия не завоёвана.',
       'surrender_limit = 0.40; army_core_defence_factor = 0.15; max_dig_in_factor = 0.15', MEN)
T.idea('weary', 'Окопная тоска', 'Письма домой идут через Голландию по два месяца, если идут.', 'army_morale_factor = -0.08; stability_factor = -0.05')
T.idea('broken', 'Потерянная страна', 'Отпускникам некуда ехать, и они сидят в Кале на вокзале.', 'army_morale_factor = -0.20; army_org_factor = -0.15; stability_factor = -0.10')
T.two_levels(('weary', 40), ('broken', 20), low_is_bad=True)
BRUSSELS = none_of(controls('Брюссель'))
T.monthly = f'''set_temp_variable = {{ nd_bel_change = -1 }}
{when(BRUSSELS, 'add_to_temp_variable = { nd_bel_change = -1 }')}'''

LIEGE = T.once('liege', 1, any_of(none_of(controls('Льеж')), T.after(1)), 'Форты Льежа',
    'Снаряд 42-сантиметровой мортиры пробил погреб форта Лонсен. Генерала Лемана нашли без сознания под обломками, и он просил записать, что не сдавался.',
    [('Девять дней, которых ждали союзники', lines(ws(.05), T.change(3)), 1)], picture='siege_gun')
OCCUPIED = T.once('occupied', 2, BRUSSELS, 'Брюссель занят',
    'Бургомистр Макс вышел навстречу колоннам и отказался подать генералу руку. Правительство и армия ушли в Антверпен.',
    [('Столица там, где король', lines('set_country_flag = nd_bel_in_exile', T.change(-3)), 1)], picture='brussels')
ANTWERP = T.once('antwerp', 3, any_of(none_of(controls('Антверпен')), T.after(2)), 'Национальный редут',
    'Антверпен строили как последнее убежище нации. Бетон фортов рассчитан на гаубицы прошлого века, и те, кто его рассчитывал, это знают.',
    [('Армию надо сохранить', pp(20), 1)], picture='antwerp_guns')
YSER = T.once('yser', 4, any_of(T.after(3), lines(BRUSSELS, none_of(controls('Гент')))), 'Последний клочок',
    'Между армией и морем осталось тридцать километров. Полевой смотритель Когге и лодочник Герарт говорят, что знают, как открыть шлюзы Ньивпорта в прилив.',
    [('Позвать их к королю', '', 1)], picture='dixmude')
FLEMISH = T.once('front_movement', 5, T.after(29), 'Фронтовое движение',
    'Команды отдают по-французски, а умирают по-фламандски. На стенах блиндажей появились буквы AVV-VVK, студенты пишут королю открытые письма.',
    [('Письмо дошло', T.change(-3), 1)])
DEPORTED = T.once('deportations', 6, lines(T.after(26), BRUSSELS), 'Эшелоны на Восток',
    'Сто двадцать тысяч рабочих увозят в Германию в вагонах для скота. Кардинал Мерсье пишет протест, который читают во всех церквах.',
    [('Мир должен об этом узнать', lines(ws(.05), T.change(2)), 1)], picture='belgian_refugees')
T.decision('kings_visit', 'Король в окопе', 'Альберт приходит без свиты и садится рядом с часовым.', 40, T.change(5), 120)
T.decision('queens_nurses', 'Королева-сестра', 'Елизавета перевязывает раненых в отеле «Океан» в Де-Панне.', 40, T.change(4) + '\n' + mp(4000), 150)

T.effects = f'''nd_bel_open_sluices = {{
{chr(10).join(when(controls(n), str(city(n)) + ' = { add_building_construction = { type = bunker level = 3 instant_build = yes province = { all_provinces = yes limit_to_border = yes } } }') for n in ('Ньивпорт', 'Диксмёйде'))}
}}'''
GER = T.war('GER', 'Германия')
HOME = T.tip('Страна не капитулировала', 'has_capitulated = no')
f = T.focus
# ---------------------------------------------------------------- war
f('mobilisation', 5, 0, 1, '', '', 'Мобилизация в воскресенье', 'Колокола звонят в три часа ночи. Собаки тянут пулемёты к вокзалу.',
  lambda t: [mp(30000), ws(.05)], 'allies_build_infantry', 'MANPOWER')
f('hold_the_meuse', 3, 1, 2, 'mobilisation', 'wait_on_the_gete', 'Держать Маас', 'Дивизии стоят между фортами, чтобы сквозь них нельзя было пройти ночью.',
  lambda t: [t.timed(60, 'army_core_defence_factor = 0.15', ('GER', .05)), t.fort('Льеж'), t.fort('Намюр')], 'fortify_city', 'WAR_SUPPORT', [HOME], v=3)
f('wait_on_the_gete', 7, 1, 2, 'mobilisation', 'hold_the_meuse', 'Собрать армию на Гете', 'Король не даёт разбросать полки по границе и держит их вместе перед Лёвеном.',
  lambda t: [t.timed(75, 'army_org_factor = 0.10; army_defence_factor = 0.10'), t.fort('Лёвен')], 'position_armies', 'WAR_SUPPORT', [HOME])
f('silver_helmets', 9, 2, 2, 'wait_on_the_gete|hold_the_meuse', '', 'Серебряные шлемы', 'У Халена конница де Витте спешилась за живыми изгородями и расстреляла кавалерийскую атаку.',
  lambda t: [xp(15), ws(.05), t.timed(90, 'cavalry_attack_factor = 0.10; army_defence_factor = 0.03')], 'territory_or_war', 'WAR_SUPPORT', [GER], v=3)
f('sorties', 3, 2, 3, 'hold_the_meuse|wait_on_the_gete', 'save_the_army', 'Вылазки из Антверпена', 'Каждая атака из редута отрывает от фронта на Марне ещё одну германскую дивизию.',
  lambda t: [t.timed(60, 'army_attack_factor = 0.10; planning_speed = 0.20', ('GER', .10)), t.opinion('FRA ENG', 25), mp(-5000)], 'major_war', 'WAR_SUPPORT', [LIEGE, GER], v=2)
f('save_the_army', 6, 2, 3, 'hold_the_meuse|wait_on_the_gete', 'sorties', 'Беречь последние дивизии', 'Другой армии у страны не будет.',
  lambda t: [t.lasting('army_org_factor = 0.05; army_core_defence_factor = 0.05')], 'position_armies', 'WAR_SUPPORT', [LIEGE])
f('armoured_minervas', 10, 3, 3, 'silver_helmets', '', '«Минервы» из Антверпена', 'Лейтенант Шарль Энкар обшил свой автомобиль котельным железом. Так начинались броневики.',
  lambda t: [t.tech('armor'), t.stock('gw_armored_car_equipment', 30)], 'army_motorized', 'RESEARCH')
f('retreat_to_the_yser', 3, 4, 2, 'sorties|save_the_army', 'last_stand_antwerp', 'Уйти к Изеру', 'Восемьдесят тысяч усталых людей идут вдоль голландской границы к последней речке перед Францией.',
  lambda t: [t.add('army_of_the_yser'), t.timed(45, 'army_speed_factor = 0.20; army_org_factor = 0.05'), t.note('yser', 'Король останется с армией, страна продержится и без столицы')], 'position_armies', 'WAR_SUPPORT', [ANTWERP], v=5, exile=True)
f('last_stand_antwerp', 6, 4, 3, 'sorties|save_the_army', 'retreat_to_the_yser', 'Драться в редуте', 'Гарнизон, полевая армия и миллион жителей остаются за водяными рвами.',
  lambda t: [t.fort('Антверпен', 2), t.timed(180, 'army_core_defence_factor = 0.20; army_org_regain = 0.10'), t.fort('Мехелен')], 'fortify_city', 'WAR_SUPPORT', [ANTWERP, T.holds('Антверпен')])
f('open_the_sluices', 4, 5, 2, 'retreat_to_the_yser|last_stand_antwerp', '', 'Открыть шлюзы', 'Пять ночей подряд смотрители впускают море. Утром германская пехота просыпается по колено в воде.',
  lambda t: ['nd_bel_open_sluices = yes', t.note('sluices', 'Ньивпорт и Диксмёйде получают три уровня укреплений'), t.timed(180, 'army_core_defence_factor = 0.10; max_dig_in_factor = 0.20')], 'fortify_city', 'WAR_SUPPORT',
  [YSER, T.holds('Ньивпорт', 'Диксмёйде')], v=6, exile=True)
f('trench_of_death', 3, 6, 5, 'open_the_sluices', '', 'Траншея смерти', 'У Диксмёйде до германского бункера восемь метров. Здесь стоят по трое суток, дольше нельзя.',
  lambda t: [t.lasting('army_core_defence_factor = 0.05; max_dig_in_factor = 0.10'), xp(20)], 'fortify_city', 'WAR_SUPPORT', v=2, exile=True)
f('new_uniform', 6, 6, 5, 'open_the_sluices|last_stand_antwerp', '', 'Хаки вместо синих мундиров', 'Мундиры шьют в Лондоне, винтовки чинят в Кале, пополнения учат в Нормандии.',
  lambda t: [t.remove('unfinished_reform'), t.rifles(6000), mp(20000)], 'allies_build_infantry', 'MANPOWER', [T.tip('Идёт шестой месяц войны', T.after(5))], v=2, exile=True)
f('reform_of_1917', 5, 7, 5, 'trench_of_death|new_uniform', '', 'Двенадцать дивизий', 'Шесть старых дивизий разделены надвое, у каждой своя артиллерия и свои сапёры.',
  lambda t: [t.tech('artillery'), t.guns(150), t.lasting('army_org_factor = 0.05; army_artillery_attack_factor = 0.05')], 'army_artillery', 'WAR_SUPPORT', [T.tip('Идёт третий год войны', T.after(25))], exile=True)
f('houthulst', 3, 8, 5, 'reform_of_1917', '', 'Лес Хаутхюлст', 'За один день бельгийцы берут лес, о который союзники бились год. Король впервые командует и чужими дивизиями.',
  lambda t: [t.timed(180, 'army_attack_factor = 0.15; planning_speed = 0.20; breakthrough_factor = 0.10', ('GER', .10)), t.opinion('FRA ENG', 15)], 'major_war', 'WAR_SUPPORT', [GER, T.tip('Идёт четвёртый год войны', T.after(40))], v=5, exile=True)
f('joyous_entry', 5, 9, 5, 'houthulst|reform_of_1917', '', 'Радостный въезд', 'Король, королева и двое сыновей едут верхом по Брюсселю. Сорок восемь месяцев этот город ждал именно их.',
  lambda t: [stab(.20), ws(.10), t.lasting('stability_factor = 0.10')], 'national_unity', 'STABILITY', [T.holds('Брюссель'), T.tip('Брюссель был занят и освобождён', 'has_country_flag = nd_bel_in_exile')], v=20)
# ---------------------------------------------------------------- economy
f('take_the_gold', 16, 0, 2, '', '', 'Золото Национального банка', 'Слитки и клише банкнот увозят в Антверпен, потом в Лондон.',
  lambda t: [pp(60)], 'trade', 'INDUSTRY')
f('fabrique_nationale', 14, 1, 5, 'take_the_gold', 'evacuate_machines', 'Оружейники Эрсталя', 'Рабочие отказываются делать винтовки для оккупантов. Пока Льеж свой, их делают для нас.',
  lambda t: [t.factory('Льеж'), t.rifles(4000)], 'construct_mil_factory', 'INDUSTRY', [T.holds('Льеж')])
f('evacuate_machines', 18, 1, 5, 'take_the_gold', 'fabrique_nationale', 'Станки во Францию', 'Мастерские Антверпена переезжают в Гавр вместе с мастерами.',
  lambda t: ['add_offsite_building = { type = arms_factory level = 3 }', t.trains(15)], 'construct_mil_factory', 'INDUSTRY', exile=True, ai=none_of(controls('Льеж')))
f('sainte_adresse', 16, 2, 5, 'fabrique_nationale|evacuate_machines', '', 'Цеха в Сент-Адрес', 'Десять тысяч бельгийцев делают снаряды в пригороде Гавра под своим флагом и по своим законам.',
  lambda t: ['add_offsite_building = { type = arms_factory level = 3 }', t.lasting('industrial_capacity_factory = 0.10', WORK)], 'production', 'INDUSTRY', [T.tip('Идёт четвёртый месяц войны', T.after(3))], exile=True)
f('hoover', 14, 3, 5, 'sainte_adresse', '', 'Комиссия мистера Гувера', 'Американский инженер возит хлеб через Роттердам для семи миллионов человек по обе стороны фронта.',
  lambda t: [t.lasting('consumer_goods_factor = -0.05; stability_factor = 0.05', WORK)], 'consumer_goods', 'STABILITY', v=6, exile=True)
f('congo', 18, 3, 5, 'sainte_adresse', '', 'Force Publique', 'Аскари генерала Томбёра берут Табору. Колония воюет лучше, чем от неё ждали.',
  lambda t: [ws(.05), pp(40), t.lasting('local_resources_factor = 0.10', WORK)], 'demand_territory', 'WAR_SUPPORT', [T.tip('Идёт второй год войны', T.after(18))], v=4, exile=True)
f('young_king_aviators', 16, 4, 5, 'sainte_adresse', '', 'Эскадрилья чертополоха', 'Вилли Коппенс сбивает аэростаты один за другим и летает на ярко-синем «Анрио».',
  lambda t: [t.tech('light_air', 2), 'air_experience = 15'], 'build_airforce', 'RESEARCH', [T.tip('Идёт второй год войны', T.after(13))], exile=True)
# ---------------------------------------------------------------- politics
f('no_to_the_ultimatum', 26, 0, 1, '', '', '«Нация, которая защищается»', 'Король спрашивает депутатов, готовы ли они хранить нетронутым наследие предков. Социалист Вандервельде встаёт первым.',
  lambda t: [stab(.05), ws(.10)], 'national_unity', 'STABILITY')
f('ally_of_the_entente', 24, 1, 3, 'no_to_the_ultimatum', 'independent_war', 'Вместе с союзниками', 'Бельгия подпишет Лондонскую декларацию и не заключит мира одна.',
  lambda t: [t.opinion('FRA ENG', 30), t.lasting('supply_consumption_factor = -0.05; war_support_factor = 0.03')], 'dangerous_deal', 'POLITICAL', exile=True)
f('independent_war', 28, 1, 3, 'no_to_the_ultimatum', 'ally_of_the_entente', 'Война за свой нейтралитет', 'Альберт повторяет: мы гаранты договора, а не союзники. Своей армией он командует сам и в чужих наступлениях её не тратит.',
  lambda t: [pp(50), t.lasting('army_core_defence_factor = 0.05; political_power_factor = 0.05; army_attack_factor = -0.03')], 'neutrality_focus', 'POLITICAL', v=3, exile=True)
f('government_in_exile', 26, 2, 3, 'ally_of_the_entente|independent_war', '', 'Правительство в Гавре', 'Министры живут в гостинице на берегу моря. На почтовых марках по-прежнему бельгийский король.',
  lambda t: [t.lasting('political_power_factor = 0.10; surrender_limit = 0.10'), pp(40)], 'position_armies', 'POLITICAL', [OCCUPIED], v=3, exile=True)
f('la_libre_belgique', 24, 3, 5, 'government_in_exile', '', '«Свободная Бельгия»', 'Подпольную газету печатают в автомобиле, и свежий номер каждый раз находят на столе у генерал-губернатора фон Биссинга.',
  lambda t: [t.lasting('war_support_factor = 0.05; drift_defence_factor = 0.15'), ws(.03)], 'propaganda', 'WAR_SUPPORT', v=5, exile=True)
f('white_lady', 28, 3, 5, 'government_in_exile', '', 'Белая дама', 'Акушерки и железнодорожники считают вагоны и пишут цифры на тонкой бумаге.',
  lambda t: [t.lasting('planning_speed = 0.10; army_defence_factor = 0.03'), xp(10)], 'special_forces', 'WAR_SUPPORT', [T.tip('Идёт второй год войны', T.after(13))], v=3, exile=True)
f('flemish_companies', 24, 5, 5, 'la_libre_belgique|white_lady', 'one_language', 'Приказы на двух языках', 'Король обещает равенство языков в праве и на деле, а в Генте фламандский университет.',
  lambda t: [stab(.05), t.lasting('army_morale_factor = 0.08; stability_factor = 0.03')], 'national_unity', 'STABILITY', [FLEMISH], v=8, exile=True)
f('one_language', 28, 5, 5, 'la_libre_belgique|white_lady', 'flemish_companies', 'Никакой политики в окопах', 'Студентов переводят в рабочие роты на Орн рубить лес.',
  lambda t: [t.lasting('army_org_factor = 0.05; stability_factor = -0.03')], 'political_pressure', 'STABILITY', [FLEMISH], v=-5, exile=True)
f('kings_peace', 28, 6, 5, 'one_language|flemish_companies', 'no_separate_peace', 'Тайные письма короля', 'Граф Тёрринг, зять королевы, пишет из Мюнхена. Альберт отвечает, не говоря министрам.',
  lambda t: [pp(75), t.lasting('stability_factor = 0.03; war_support_factor = -0.08'), t.opinion('FRA ENG', -20)], 'dangerous_deal', 'POLITICAL', v=2, exile=True)
f('no_separate_peace', 24, 6, 5, 'one_language|flemish_companies', 'kings_peace', 'Ни шагу к сепаратному миру', 'Бельгия вернётся целиком и сразу, или не вернётся никто.',
  lambda t: [ws(.08), t.opinion('FRA ENG', 20), t.lasting('army_morale_factor = 0.05')], 'national_unity', 'POLITICAL', v=6, exile=True)
f('universal_suffrage', 26, 7, 5, 'kings_peace|no_separate_peace', '', 'Обещание в Лоппеме', 'Один человек, один голос. Король решил это ещё в окопах и не спросил тех, у кого голосов было по три.',
  lambda t: [stab(.08), pop('democratic', .10)], 'national_unity', 'STABILITY', [T.tip('Идёт четвёртый год войны', T.after(40))], v=8, exile=True)

T.plan = '''mobilisation no_to_the_ultimatum hold_the_meuse take_the_gold sorties silver_helmets independent_war retreat_to_the_yser open_the_sluices fabrique_nationale government_in_exile
sainte_adresse trench_of_death new_uniform hoover armoured_minervas la_libre_belgique white_lady young_king_aviators congo reform_of_1917 flemish_companies no_separate_peace
houthulst universal_suffrage joyous_entry'''.split()

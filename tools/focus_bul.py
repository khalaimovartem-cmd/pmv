"""Focus tree of Bulgaria: the wounds of 1913, the auction of 1915, two fronts and the uprising of 1918.

The choice of a side is shared with the dated event nd_1914.5 of neutrals.py: both call the same effects
(nd_bul_enter_central, nd_bul_enter_entente), and the first one to come closes the other.
"""
from focus_lib import *

T = Tree('BUL', 'Царство Болгария', 'hardship', 'Народная усталость', True, 23, 14)
T.count_from_1914()
T.closed_by = 'nd_bul_uprising'
T.crisis_text = ('Пока Болгария нейтральна, усталость не растёт. В войне она растёт каждый месяц, а со второго года вдвое быстрее: вся страна в шинелях, поле пашут женщины. '
                 'От 45 падает дух войск, от 70 полки перестают слушаться. После двух с половиной лет войны усталость 85 и выше приводит к солдатскому восстанию.')
FALL, BORIS, REPUBLIC = T.closed_by, 'nd_bul_boris', 'nd_bul_republic'

# ---- national spirits
T.idea('wound_of_1913', 'Рана 1913 года', 'Македонию потеряли за одно лето. Каждый офицер помнит, где он в тот день сложил знамя.', 'army_attack_factor = 0.05; war_support_factor = 0.05; stability_factor = -0.05', MEN, start=True)
T.idea('empty_treasury', 'Пустая казна', 'Две войны съели бюджет трёх лет. В кассе министерства лежат расписки.', 'industrial_capacity_factory = -0.05; consumer_goods_factor = 0.02', WORK, start=True)
T.idea('hungry_front', 'Голодный фронт', 'Солдаты едят кукурузный хлеб и пишут домой, чтобы им прислали портянки.', 'army_morale_factor = -0.08; stability_factor = -0.05')
T.idea('mutiny', 'Солдатские комитеты', 'Роты голосуют, выполнять ли приказ. Чаще всего решают не выполнять.', 'army_morale_factor = -0.20; army_org_factor = -0.15; stability_factor = -0.12')
T.idea('after_defeat', 'После поражения', 'В Софии стоят чужие патрули, по дорогам идут беженцы из Македонии.', 'stability_factor = -0.15; army_org_factor = -0.15; political_power_factor = -0.10')
T.two_levels(('hungry_front', 45), ('mutiny', 70))
T.monthly = f'''set_temp_variable = {{ nd_bul_change = 1 }}
{when(T.after(13), 'add_to_temp_variable = { nd_bul_change = 1 }')}'''

# ---- events that open focuses
HUNGER = T.once('womens_revolt', 1, lines('has_war = yes', any_of(T.after(18), lines(T.after(10), T.level(50)))), 'Женский бунт',
    'В Плевене, Сливене и Габрове женщины громят склады, откуда зерно увозят в Германию. Они кричат: верните мужей или хлеб.',
    [('Солдаты не станут в них стрелять', lines(T.change(3), stab(-.03)), 1)], picture='bulgarian_women')
UNREST = T.once('front_unrest', 2, lines('has_war = yes', any_of(T.after(28), lines(T.after(20), T.level(65)))), 'Германия уводит свои полки',
    'Германские батальоны и батареи уезжают на Запад, где решается судьба войны. На Македонском фронте остаются болгары в рваных сапогах.',
    [('Кто теперь удержит фронт?', lines(ws(-.05), pp(25)), 1)], picture='bulgarian_gunners')
T.once('uprising', 3, lines(T.after(31), T.level(85)), 'Солдатское восстание',
    'Фронт прорван, отступающие полки идут не к новым окопам, а на Софию, искать виновных. В Радомире их встречает освобождённый из тюрьмы Александр Стамболийский.',
    [('Подписать перемирие, царь отрекается', 'nd_bul_abdication = yes\nnd_bul_leave_war = yes', 85), ('Республика!', 'nd_bul_start_republic = yes\nnd_bul_leave_war = yes', 15)], picture='bulgarian_prisoners')
# The peace of Malinov: a separate one, with the consent of Russia if it still leads the Entente.
T.event(30, 'Письмо из Софии', 'Кабинет Малинова предлагает прекратить войну на нынешних границах. Братушки, пишет он, не должны стрелять друг в друга.',
        [('Принять протянутую руку', 'BUL = { country_event = { id = nd_bul.31 } }', 70), ('Слишком поздно', 'BUL = { country_event = { id = nd_bul.32 } }', 30)], picture='brest')
T.event(31, 'Болгария выходит из войны', 'Перемирие подписано. Берлинские газеты печатают карту Балкан с чёрной дырой посередине.',
        [('Домой, к жатве', lines('nd_bul_leave_war = yes', T.change(-25), stab(.10), T.opinion('GER AUS TUR', -75)), 1)])
T.event(32, 'Нам отказали', 'Союзники требуют капитуляции, а не мира. В Берлине узнали о письме раньше, чем пришёл ответ.',
        [('Воевать дальше', lines(T.change(4), T.opinion('GER', -25)), 1)])


def enter(leader, enemy, focus):
    return f'''if = {{
limit = {{ NOT = {{ has_country_flag = nd_bul_chosen }} }}
{T.flag('chosen')}
nd_bul_mobilise = yes
{leader} = {{ add_to_faction = BUL }}
if = {{
limit = {{ NOT = {{ has_war_with = {enemy} }} }}
declare_war_on = {{ target = {enemy} type = annex_everything }}
}}
unlock_national_focus = ND_BUL_{focus}
}}'''


T.effects = f'''# Everything the choice of a side needs. Called by the focuses and by nd_1914.5 and nd_1914.7.
nd_bul_mobilise = {{
if = {{
limit = {{ NOT = {{ has_country_flag = nd_bul_mobilised }} }}
{T.flag('mobilised')}
nd_1914_mobilise_bulgaria = yes
}}
}}
nd_bul_enter_central = {{
{enter('GER', 'SER', 'strike_serbia')}
}}
nd_bul_enter_entente = {{
{enter('SOV', 'TUR', 'march_on_edirne')}
}}
nd_bul_leave_war = {{
if = {{ limit = {{ is_in_faction = yes }} leave_faction = yes }}
{chr(10).join(f"if = {{ limit = {{ has_war_with = {t} }} white_peace = {t} }}" for t in ('SOV', 'SER', 'MNT', 'ROM', 'ITA', 'GER', 'AUS', 'TUR'))}
}}
nd_bul_defeat = {{
{T.remove('wound_of_1913', 'empty_treasury', 'jail_the_tribune_idea')}
{T.add('after_defeat')}
set_variable = {{ nd_bul_hardship = 55 }}
}}
nd_bul_abdication = {{
{T.flag('boris')}
{T.leader('ND_boris_iii', 'Борис III', 'despotism')}
nd_bul_defeat = yes
}}
nd_bul_start_republic = {{
{T.flag('republic')}
{T.leader('ND_stamboliyski', 'Александр Стамболийский', 'socialism')}
nd_bul_defeat = yes
set_politics = {{ ruling_party = democratic elections_allowed = no }}
{pop('democratic', .30)}
set_cosmetic_tag = ND_BUL_REPUBLIC
}}'''
T.loc |= {'ND_BUL_REPUBLIC': 'Радомирская республика', 'ND_BUL_REPUBLIC_DEF': 'Болгарская республика', 'ND_BUL_REPUBLIC_ADJ': 'Болгарский'}
T.flags['ND_BUL_REPUBLIC'] = [(240, 125, 20), (0, 150, 110), (240, 125, 20)]
T.decision('harvest_leave', 'Отпуск на жатву', 'Старшие возрасты отпускают домой на две недели, пока стоит погода.', 60, T.change(-4), 120)

SERBIA, ROMANIA = T.war('SER', 'Сербия'), T.war('ROM', 'Румыния')
AT_WAR = ('has_war = yes', 'Болгария воюет')
NEUTRAL = T.tip('Болгария ещё не выбрала сторону', 'NOT = { has_country_flag = nd_bul_chosen }\nhas_war = no\nis_in_faction = no')
WITH_GERMANY = T.tip('Болгария в союзе с Германией', 'is_in_faction_with = GER')
AUTUMN = T.tip('Европа воюет двенадцатый месяц', T.clock(12))
f = T.focus
# ---------------------------------------------------------------- the auction
f('strict_neutrality', 5, 0, 4, '', '', 'Строгий и лояльный нейтралитет', 'Радославов произносит эти слова всем послам по очереди и каждому улыбается по-своему.',
  lambda t: [pp(50), stab(.03)], 'neutrality_focus', 'POLITICAL')
f('berlin_loan', 3, 1, 5, 'strict_neutrality', '', 'Берлинский заём', 'Пятьсот миллионов левов от «Дисконто-гезельшафт». Парламент голосовал под крики и револьвер на трибуне.',
  lambda t: [t.remove('empty_treasury'), t.opinion('GER', 25), pp(25)], 'trade', 'INDUSTRY')
f('entente_notes', 7, 1, 5, 'strict_neutrality', '', 'Ноты Антанты', 'Петербург напоминает о Шипке, Лондон обещает Фракию, никто не обещает Македонию.',
  lambda t: [pp(50), t.opinion('SOV', 25)], 'dangerous_deal', 'POLITICAL')
f('two_auctions', 5, 2, 5, 'berlin_loan|entente_notes', '', 'Торг в двух залах', 'В одной приёмной царя ждёт герцог Мекленбургский, в другой британский посланник.',
  lambda t: [pp(75), t.claims('Приштина'), t.rifles(2000)], 'dangerous_deal', 'POLITICAL', [NEUTRAL, T.tip('Европа воюет восьмой месяц', T.clock(8))])
f('secret_convention', 2, 3, 4, 'two_auctions', 'armed_neutrality enos_midia', 'Тайная конвенция', 'Подполковник Ганчев подписывает в Плессе бумагу: тридцать пять дней до удара по Сербии.',
  lambda t: [t.rifles(5000), t.guns(60), t.opinion('GER AUS TUR', 50), t.claims('Ниш'), t.note('central_vote', 'Болгария склоняется к Центральным державам')], 'dangerous_deal', 'POLITICAL', [NEUTRAL, AUTUMN])
f('armed_neutrality', 5, 3, 4, 'two_auctions', 'secret_convention enos_midia', 'Не проливать больше крови', 'Народ устал хоронить. Пусть великие державы решают свой спор без болгар.',
  lambda t: [stab(.10), ws(-.05), t.note('neutral_vote', 'Болгария с большей вероятностью сохранит нейтралитет')], 'neutrality_focus', 'STABILITY', [NEUTRAL, AUTUMN], v=-5)
f('enos_midia', 8, 3, 4, 'two_auctions', 'secret_convention armed_neutrality', 'Линия Энос — Мидия', 'Антанта отдаёт Восточную Фракию прямо сейчас, а Македонию когда-нибудь потом.',
  lambda t: [t.opinion('SOV', 50), t.claims('Странджа'), t.guns(40), t.note('entente_vote', 'Болгария склоняется к Антанте')], 'dangerous_deal', 'POLITICAL', [NEUTRAL, AUTUMN])
f('strike_serbia', 2, 4, 3, 'secret_convention', 'peasant_state march_on_edirne', 'Ответный удар', 'Две армии переходят границу от Видина до Струмицы. Македонские полки идут домой.',
  lambda t: [t.note('enter_central', 'Мобилизация, союз с Германией и война с Сербией'), 'hidden_effect = { nd_bul_enter_central = yes }', ws(.05)], 'major_war', 'WAR_SUPPORT',
  [T.tip('Болгария нейтральна, Германия возглавляет союз и воюет с Сербией', 'NOT = { has_country_flag = nd_bul_chosen }\nhas_war = no\nis_in_faction = no\nGER = { is_faction_leader = yes has_war_with = SER }')])
f('peasant_state', 5, 4, 5, 'armed_neutrality', 'strike_serbia march_on_edirne', 'Крестьянское государство', 'Зерно и табак покупают обе стороны. Впервые за десять лет в деревнях строят, а не хоронят.',
  lambda t: [t.lasting('consumer_goods_factor = -0.05; production_speed_buildings_factor = 0.10; stability_factor = 0.05', WORK), t.factory('Пловдив', 'industrial_complex'), pp(75)], 'consumer_goods', 'INDUSTRY', [NEUTRAL], v=-10)
f('march_on_edirne', 8, 4, 3, 'enos_midia', 'strike_serbia peasant_state', 'Снова на Эдирне', 'Город, взятый в 1913 году штыками и отданный чернилами, опять виден с аванпостов.',
  lambda t: [t.note('enter_entente', 'Мобилизация, союз с Антантой и война с Османской империей'), 'hidden_effect = { nd_bul_enter_entente = yes }', ws(.05)], 'major_war', 'WAR_SUPPORT',
  [T.tip('Болгария нейтральна, Россия возглавляет Антанту и воюет с Османской империей', 'NOT = { has_country_flag = nd_bul_chosen }\nhas_war = no\nis_in_faction = no\nSOV = { is_faction_leader = yes has_war_with = TUR }')])
# ---------------------------------------------------------------- with the Entente
f('russian_batteries', 8, 5, 4, 'march_on_edirne', '', 'Русские батареи', 'Пароходы из Одессы везут в Варну гаубицы и сахар.',
  lambda t: [t.guns(120), t.rifles(5000), t.opinion('SOV', 25)], 'army_artillery', 'INDUSTRY', [T.tip('Болгария в союзе с Россией', 'is_in_faction_with = SOV')])
f('chataldzha', 8, 6, 4, 'russian_batteries', '', 'Чаталджинская линия', 'В 1912 году её не взяли из-за холеры. Теперь у каждого полка есть кипятильник.',
  lambda t: [t.timed(150, 'planning_speed = 0.20; breakthrough_factor = 0.10', ('TUR', .20))], 'major_war', 'WAR_SUPPORT', [T.war('TUR', 'Османская империя')])
f('thrace', 8, 7, 5, 'chataldzha', '', 'Фракия наша', 'Беженцы 1913 года возвращаются к своим колодцам.',
  lambda t: [t.cores('Странджа'), stab(.05), ws(.05), mp(20000)], 'demand_territory', 'WAR_SUPPORT', [T.holds('Странджа')], v=-10)
# ---------------------------------------------------------------- with the Central Powers
f('morava', 2, 5, 3, 'strike_serbia', '', 'На Мораву и Вардар', '1-я армия идёт на Ниш, 2-я перерезает дорогу на Салоники.',
  lambda t: [t.timed(120, 'planning_speed = 0.20; army_speed_factor = 0.10', ('SER', .20)), xp(15)], 'territory_or_war', 'WAR_SUPPORT', [SERBIA], v=1)
f('new_lands', 0, 6, 5, 'morava', '', 'Новые земли', 'Учителя едут в Скопье и Прилеп раньше, чем туда доходит почта.',
  lambda t: [t.cores('Приштина'), mp(40000), t.lasting('conscription_factor = 0.02; supply_consumption_factor = -0.03', MEN)], 'demand_territory', 'MANPOWER', [T.holds('Приштина')], v=-5)
f('greek_border', 2, 6, 3, 'morava', 'to_salonika', 'Остановиться у греческой границы', 'Фалькенхайн просит не трогать нейтральную Грецию. Солдаты смотрят на огни Салоник с гор.',
  lambda t: [t.opinion('GER', 25), t.timed(365, 'army_defence_factor = 0.10; max_dig_in_factor = 0.15'), xp(10)], 'fortify_city', 'WAR_SUPPORT', [WITH_GERMANY, T.tip('Идёт третий месяц войны', T.after(3))], v=-2)
f('to_salonika', 4, 6, 3, 'morava', 'greek_border', 'На Салоники', 'Жеков хочет сбросить экспедиционный корпус в море, пока тот не окопался. Этот фронт лежит южнее карты.',
  lambda t: [ws(.10), mp(-30000), t.opinion('GER', -25), t.lasting('army_attack_factor = 0.05; attrition = 0.03', MEN)], 'major_war', 'WAR_SUPPORT', [WITH_GERMANY, T.tip('Идёт третий месяц войны', T.after(3))], v=4)
f('doiran', 1, 7, 5, 'greek_border|to_salonika', '', 'Дойранские позиции', 'Полковник Вазов строит бетон в три ряда и пристреливает каждую тропинку. Англичане запомнят его фамилию.',
  lambda t: [t.lasting('army_core_defence_factor = 0.10; max_dig_in_factor = 0.10', MEN), xp(15)], 'fortify_city', 'WAR_SUPPORT', [WITH_GERMANY])
f('german_batteries', 3, 7, 5, 'greek_border|to_salonika', '', 'Германские батареи', 'Вместе с гаубицами приезжают инструкторы, связисты и сосиски.',
  lambda t: [t.tech('artillery', 2), t.guns(120), t.opinion('GER', 25)], 'army_artillery', 'RESEARCH', [WITH_GERMANY])
f('dobruja_revenge', 5, 7, 3, 'greek_border|to_salonika', '', 'Добруджанский поход', 'Каждый полк 3-й армии набран из людей, у которых по ту сторону границы осталась родня.',
  lambda t: [t.timed(150, 'planning_speed = 0.25; army_speed_factor = 0.10', ('ROM', .25)), ws(.10)], 'territory_or_war', 'WAR_SUPPORT', [ROMANIA], v=-3)
f('tutrakan', 4, 8, 3, 'dobruja_revenge', '', 'Тутракан', 'Крепость, которую звали румынским Верденом, Киселов берёт за тридцать три часа.',
  lambda t: [t.cores('Силистрия'), xp(20), ws(.05)], 'demand_territory', 'WAR_SUPPORT', [T.holds('Силистрия')], v=-5)
f('kolev_cavalry', 6, 8, 3, 'dobruja_revenge', '', 'Конница Колева', 'Генерал Колев учился в Петербурге, а теперь рубится с казаками в добруджанской степи.',
  lambda t: [t.timed(270, 'cavalry_attack_factor = 0.15; army_speed_factor = 0.10', pic=MEN), xp(15)], 'position_armies', 'WAR_SUPPORT', [ROMANIA])
f('whole_dobruja', 3, 9, 4, 'tutrakan', 'condominium', 'Вся Добруджа', 'София отказывается делить с союзниками то, что взято болгарскими штыками.',
  lambda t: [t.cores('Констанца', 'Тулча'), ws(.05), t.opinion('GER TUR', -50)], 'demand_territory', 'POLITICAL', [T.holds('Констанца', 'Тулча')], v=-6)
f('condominium', 5, 9, 4, 'tutrakan', 'whole_dobruja', 'Кондоминиум', 'Северной Добруджей будут править вчетвером. В Софии это слово произносят как ругательство.',
  lambda t: [t.opinion('GER AUS TUR', 25), t.rifles(6000), t.guns(80), stab(-.05)], 'dangerous_deal', 'POLITICAL', [T.holds('Констанца', 'Тулча')], v=5)
f('crna_bend', 1, 8, 4, 'doiran', '', 'Излучина Чёрной', 'Битола потеряна, но дальше союзники не прошли: гора за горой, пулемёт за пулемётом.',
  lambda t: [t.timed(270, 'army_core_defence_factor = 0.10; winter_attrition_factor = -0.15'), xp(15), mp(-10000)], 'position_armies', 'WAR_SUPPORT', [WITH_GERMANY, T.tip('Идёт второй год войны', T.after(13))])
f('dobro_pole', 2, 10, 4, 'doiran', '', 'Держать Добро-Поле', 'Горный хребет, две дивизии и ни одного германского батальона в резерве.',
  lambda t: [t.timed(180, 'army_core_defence_factor = 0.20; army_morale_factor = 0.05'), mp(-15000)], 'fortify_city', 'WAR_SUPPORT', [UNREST, AT_WAR], v=2)
f('united_bulgaria', 4, 11, 5, 'whole_dobruja|condominium', '', 'Целокупная Болгария', 'Границы Сан-Стефано впервые совпали с линией фронта. Осталось, чтобы их признал кто-нибудь ещё.',
  lambda t: [t.cores('Ниш'), stab(.10), ws(.10)], 'national_unity', 'STABILITY', [T.holds('Приштина'), T.holds('Ниш'), T.holds('Констанца')], v=-10)
# ---------------------------------------------------------------- economy
f('tobacco', 15, 0, 5, '', '', 'Табак и розовое масло', 'Единственная валюта, которую берут и в Гамбурге, и в Марселе.',
  lambda t: [pp(50), t.lasting('consumer_goods_factor = -0.02', WORK)], 'trade', 'INDUSTRY')
f('pernik_coal', 13, 1, 5, 'tobacco', '', 'Шахты Перника', 'Тридцать километров от Софии, и весь уголь страны.',
  lambda t: [t.factory('София', 'industrial_complex')], 'construct_civ_factory', 'INDUSTRY')
f('sofia_arsenal', 15, 1, 5, 'tobacco', '', 'Софийский арсенал', 'Русские винтовки, австрийские пушки, французские снаряды. Мастера переделывают всё подо всё.',
  lambda t: [t.factory('София'), t.rifles(2000)], 'construct_mil_factory', 'INDUSTRY')
f('danube_road', 17, 1, 5, 'tobacco', '', 'Дорога к Дунаю', 'Рельсы до Русе и паромы под Свиштовом. Пригодятся, кто бы ни оказался на том берегу.',
  lambda t: [t.trains(20), t.lasting('production_speed_rail_way_factor = 0.15; supply_consumption_factor = -0.03', WORK)], 'construct_infrastructure', 'INDUSTRY')
f('plovdiv_workshops', 13, 2, 5, 'pernik_coal|sofia_arsenal', '', 'Мастерские в Пловдиве', 'Ткачи из Габрова шьют шинели, жестянщики делают гранаты.',
  lambda t: [t.factory('Пловдив'), t.rifles(2000)], 'construct_mil_factory', 'INDUSTRY')
f('flying_school', 15, 2, 5, 'sofia_arsenal|danube_road', '', 'Школа в Божуриште', 'Болгары первыми в Европе бросали бомбы с аэроплана, ещё под Адрианополем.',
  lambda t: [t.tech('light_air'), 'air_experience = 10'], 'build_airforce', 'RESEARCH')
f('food_directorate', 17, 2, 5, 'danube_road', 'free_grain', 'Дирекция продовольствия', 'Генерал Протогеров считает мешки и вешает спекулянтов. Мешков от этого не прибавляется.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03; stability_factor = -0.03', WORK)], 'consumer_goods', 'STABILITY', [AT_WAR], v=-5)
f('free_grain', 19, 2, 5, 'danube_road', 'food_directorate', 'Не трогать амбары', 'Крестьянин лучше любого генерала знает, сколько зерна оставить на посев.',
  lambda t: [stab(.05), t.lasting('consumer_goods_factor = 0.02; stability_factor = 0.02', WORK)], 'trade', 'STABILITY', [AT_WAR], v=-2)
f('women_in_fields', 14, 3, 5, 'plovdiv_workshops|flying_school', '', 'Женщины на пашне', 'Из каждых трёх мужчин двое на фронте. Плуг тянут коровы, ведут его девочки.',
  lambda t: [mp(30000), t.lasting('conscription_factor = 0.02; stability_factor = -0.02', MEN)], 'allies_build_infantry', 'MANPOWER', [AT_WAR], v=2)
f('grain_for_ally', 16, 3, 5, 'food_directorate|free_grain', 'close_border', 'Зерно союзнику', 'Германские интенданты платят марками, на которые нечего купить.',
  lambda t: [t.rifles(8000), t.guns(100), t.opinion('GER', 25), t.tech('infantry_weapons')], 'trade', 'INDUSTRY', [WITH_GERMANY, T.tip('Идёт второй год войны', T.after(13))], v=6)
f('close_border', 18, 3, 5, 'food_directorate|free_grain', 'grain_for_ally', 'Закрыть вывоз', 'На станциях снимают печати с германских вагонов и сгружают муку.',
  lambda t: [t.opinion('GER', -50), stab(.05), t.lasting('consumer_goods_factor = -0.02', WORK)], 'political_pressure', 'STABILITY', [WITH_GERMANY, T.tip('Идёт второй год войны', T.after(13))], v=-10)
f('bor_copper', 15, 4, 5, 'women_in_fields|grain_for_ally|close_border', '', 'Рельсы через Мораву', 'По захваченной нишской дороге идут медь, снаряды и отпускники.',
  lambda t: [t.trains(20), t.factory('София'), t.lasting('supply_consumption_factor = -0.03', WORK)], 'construct_infrastructure', 'INDUSTRY', [T.holds('Ниш')])
# ---------------------------------------------------------------- politics
f('personal_rule', 27, 0, 4, '', '', 'Личный режим Фердинанда', 'Царь собирает орхидеи, автографы и слабости своих министров.',
  lambda t: [pp(75)], 'political_pressure', 'POLITICAL')
f('radoslavov_majority', 25, 1, 5, 'personal_rule', 'broad_cabinet', 'Большинство Радославова', 'Выборы прошли как надо, голоса из новых округов считали дважды.',
  lambda t: [t.lasting('political_power_factor = 0.10; stability_factor = -0.02'), pp(25)], 'political_pressure', 'POLITICAL')
f('broad_cabinet', 29, 1, 5, 'personal_rule', 'radoslavov_majority', 'Широкая коалиция', 'Малинов, Гешов и Данев требуют, чтобы войну решал парламент, а не дворец.',
  lambda t: [t.lasting('stability_factor = 0.05; political_power_factor = -0.05'), pop('democratic', .05), t.opinion('SOV', 25)], 'national_unity', 'STABILITY')
f('macedonian_volunteers', 23, 2, 5, 'radoslavov_majority|broad_cabinet', '', 'Македонские четы', 'Воеводы Александрова и Протогерова знают каждую козью тропу за Вардаром.',
  lambda t: [xp(20), mp(15000), t.lasting('supply_consumption_factor = -0.03; army_attack_factor = 0.02', MEN)], 'special_forces', 'ARMY_XP')
f('jail_the_tribune', 25, 2, 4, 'radoslavov_majority|broad_cabinet', 'hear_the_village', 'Стамболийский в тюрьме', 'Он сказал царю, что за новую войну ответит голова. Царь спросил, не боится ли тот за свою.',
  lambda t: [t.lasting('political_power_factor = 0.05; war_support_factor = 0.10; drift_defence_factor = 0.10'), pp(25)], 'military_sphere', 'POLITICAL', [AUTUMN], v=5)
f('hear_the_village', 27, 2, 4, 'radoslavov_majority|broad_cabinet', 'jail_the_tribune', 'Услышать село', 'Четыре пятых страны пашут землю. Их представителей впервые зовут во дворец не для выговора.',
  lambda t: [stab(.07), pop('democratic', .05), ws(-.05)], 'national_unity', 'STABILITY', [AUTUMN], v=-8)
f('nation_in_greatcoats', 26, 3, 4, 'jail_the_tribune|hear_the_village', '', 'Народ в шинелях', 'Восемьсот тысяч солдат из пяти миллионов жителей. Столько не выставил никто.',
  lambda t: [mp(80000), t.lasting('conscription_factor = 0.04; consumer_goods_factor = 0.02', MEN)], 'allies_build_infantry', 'MANPOWER', [AT_WAR], v=3)
f('soldiers_families', 28, 4, 5, 'nation_in_greatcoats', '', 'Помощь семьям солдат', 'Мешок кукурузы, вязанка дров и обещание, что налог подождёт.',
  lambda t: [pp(-50), stab(.05), t.lasting('army_morale_factor = 0.05', MEN)], 'consumer_goods', 'STABILITY', [HUNGER], v=-8)
f('field_courts', 24, 4, 5, 'nation_in_greatcoats', '', 'Полевые суды', 'Агитаторов отправляют в штрафные роты, где они находят самых внимательных слушателей.',
  lambda t: [t.lasting('army_org_factor = 0.05; stability_factor = -0.03', MEN), cp(20)], 'military_sphere', 'POLITICAL', [HUNGER], v=3)
f('malinov_cabinet', 27, 5, 4, 'field_courts|soldiers_families', 'keep_radoslavov', 'Кабинет Малинова', 'Новый премьер обещает не проиграть войну и начать разговор о мире. Выполнить можно только одно.',
  lambda t: [t.remove('radoslavov_majority_idea'), stab(.07), pp(50)], 'national_unity', 'POLITICAL', [UNREST], v=-6)
f('keep_radoslavov', 25, 5, 4, 'field_courts|soldiers_families', 'malinov_cabinet', 'Курс не меняется', 'Радославов привёз из Бухареста половину Добруджи и просит ещё немного терпения.',
  lambda t: [pp(100), t.opinion('GER', 25), ws(.03)], 'political_pressure', 'POLITICAL', [UNREST], v=5)
f('last_stand', 25, 6, 4, 'malinov_cabinet|keep_radoslavov', 'letter_to_allies', 'Ни шагу назад', 'Жеков болен, резервов нет, приказ всё равно подписан.',
  lambda t: [t.timed(180, 'army_core_defence_factor = 0.15; army_org_factor = 0.05'), ws(.05)], 'major_war', 'WAR_SUPPORT', [AT_WAR, T.tip('Идёт третий год войны', T.after(29))], v=4)
f('letter_to_allies', 27, 6, 4, 'malinov_cabinet', 'last_stand', 'Письмо союзникам', 'Американский консул Мёрфи соглашается передать конверт. Соединённые Штаты Болгарии войны не объявляли.',
  lambda t: [t.note('peace', 'Противник получает предложение мира на нынешних границах'),
             'hidden_effect = {\n' + when('SOV = { has_war_with = BUL }', 'SOV = { country_event = { id = nd_bul.30 } }') + '\nelse = { country_event = { id = nd_bul.31 } }\n}'],
  'dangerous_deal', 'POLITICAL', [WITH_GERMANY, T.tip('Идёт третий год войны', T.after(29))])
# ---------------------------------------------------------------- after the defeat: Boris III
f('young_tsar', 36, 0, 3, '', '', 'Молодой царь Борис', 'Отец уехал в Кобург ночным поездом. Сын остался с пустой казной и чужими патрулями.',
  lambda t: [stab(.10), pp(75)], 'national_unity', 'STABILITY', branch=BORIS, v=-15)
f('refugees', 35, 1, 5, 'young_tsar', '', 'Беженцы', 'Полмиллиона человек приносят с собой ключи от домов, которых больше нет.',
  lambda t: [mp(40000), stab(-.02), t.lasting('conscription_factor = 0.02; production_speed_buildings_factor = 0.05', MEN)], 'allies_build_infantry', 'MANPOWER', branch=BORIS)
f('labour_service', 37, 1, 5, 'young_tsar', '', 'Трудовая повинность', 'Армию запретили, лопаты запретить забыли. Молодёжь строит дороги в военном порядке.',
  lambda t: [t.factory('Пловдив', 'industrial_complex'), t.lasting('production_speed_buildings_factor = 0.10; training_time_army_factor = -0.05', WORK)], 'construct_infrastructure', 'INDUSTRY', branch=BORIS, v=-5)
f('quiet_tsar', 36, 2, 5, 'refugees|labour_service', '', 'Тихая дипломатия', 'Молодой царь водит паровозы, собирает бабочек и ни с кем не ссорится.',
  lambda t: [t.remove('after_defeat'), t.opinion('SOV SER ROM GER', 25), stab(.05)], 'neutrality_focus', 'POLITICAL', branch=BORIS, v=-10)
# ---------------------------------------------------------------- the republic of Radomir
f('radomir', 42, 0, 3, '', '', 'Радомирская республика', 'Её провозгласили с крыльца железнодорожной станции. Поезда на Софию стоят под парами.',
  lambda t: [pp(100), pop('democratic', .10)], 'propaganda', 'POLITICAL', branch=REPUBLIC, v=-10)
f('orange_guard', 41, 1, 5, 'radomir', '', 'Оранжевая гвардия', 'Дубины, оранжевые ленты и полная уверенность, что город должен бояться деревни.',
  lambda t: [mp(40000), t.lasting('stability_factor = 0.03; army_core_defence_factor = 0.05', MEN)], 'allies_build_infantry', 'MANPOWER', branch=REPUBLIC)
f('land_to_ploughmen', 43, 1, 5, 'radomir', '', 'Земля пахарям', 'Больше тридцати гектаров на семью не нужно никому, решает съезд.',
  lambda t: [stab(.10), t.lasting('consumer_goods_factor = -0.03', WORK)], 'consumer_goods', 'STABILITY', branch=REPUBLIC, v=-10)
f('green_international', 41, 2, 5, 'orange_guard|land_to_ploughmen', '', 'Зелёный интернационал', 'Крестьяне Праги, Варшавы и Загреба получают приглашение в Софию.',
  lambda t: [t.remove('after_defeat'), pp(75), t.opinion('SOV ROM AUS', 25)], 'dangerous_deal', 'POLITICAL', branch=REPUBLIC)
f('peace_with_neighbours', 43, 2, 5, 'orange_guard|land_to_ploughmen', '', 'Рукопожатие в Нише', 'Стамболийский едет в Белград мириться. Македонские воеводы этого не простят.',
  lambda t: [t.opinion('SER', 75), stab(.05), ws(-.05)], 'neutrality_focus', 'POLITICAL', branch=REPUBLIC, v=-5)

T.plan = '''strict_neutrality personal_rule tobacco berlin_loan sofia_arsenal radoslavov_majority entente_notes pernik_coal two_auctions macedonian_volunteers danube_road secret_convention jail_the_tribune
morava nation_in_greatcoats greek_border new_lands doiran german_batteries crna_bend bor_copper food_directorate plovdiv_workshops dobruja_revenge tutrakan kolev_cavalry women_in_fields flying_school
grain_for_ally condominium field_courts soldiers_families malinov_cabinet dobro_pole last_stand united_bulgaria
young_tsar refugees labour_service quiet_tsar radomir land_to_ploughmen orange_guard green_international peace_with_neighbours'''.split()

"""Focus tree of Romania: two years of waiting, the choice of a side, the fall of Bucharest, Jassy and the union.

The choice of a side is shared with the dated event nd_1914.2 of build.py: both call the same effects
(nd_rom_enter_entente, nd_rom_enter_central), and the first one to come closes the other.
The branch of Jassy works for a government in exile too.
"""
from focus_lib import *

T = Tree('ROM', 'Королевство Румыния', 'resolve', 'Стойкость', False, 50, 12)
T.count_from_1914()
T.crisis_text = ('Пока Румыния нейтральна, стойкость растёт только от подготовки. В войне она падает каждый месяц и вдвое быстрее, пока Бухарест в чужих руках. '
                 'Ниже 40 армия устаёт, ниже 20 отступление превращается в бегство. Её поднимают миссия Бертело, земля для солдат и победы на Серете.')

# ---- national spirits
T.idea('treaty_of_1883', 'Тайный договор 1883 года', 'Король подписал союз с Веной и Берлином. Министры узнают о нём по одному и под честное слово.', 'political_power_factor = -0.10; stability_factor = -0.03', start=True)
T.idea('untried_army', 'Необстрелянная армия', 'В 1913 году полки дошли почти до Софии и не сделали ни одного выстрела. Уроков из этого не извлекли.', 'army_org_factor = -0.10; planning_speed = -0.10; army_artillery_attack_factor = -0.10', MEN, start=True)
T.idea('weary', 'Отступление', 'Дороги в Молдавию забиты телегами, пушками и чиновниками.', 'army_morale_factor = -0.08; stability_factor = -0.05')
T.idea('broken', 'Разгром', 'Полки собирают по деревням. Тиф косит тех, кого не нашли пули.', 'army_morale_factor = -0.18; army_org_factor = -0.12; stability_factor = -0.10')
T.idea('oil_fires', 'Пожары в Прахове', 'Полковник Нортон-Гриффитс прошёл по промыслам с кувалдой и факелом.', 'supply_consumption_factor = 0.05; army_speed_factor = -0.05', WORK)
T.two_levels(('weary', 40), ('broken', 20), low_is_bad=True)
BUCHAREST_LOST = none_of(controls('Бухарест'))
T.monthly = f'''set_temp_variable = {{ nd_rom_change = -2 }}
{when(BUCHAREST_LOST, 'add_to_temp_variable = { nd_rom_change = -2 }')}'''

# ---- events that open focuses
# nd_rom.1 is dated 10 October 1914 in neutrals.py
T.event(1, 'Смерть короля Кароля', 'Кароль I умер в Пелеше, так и не простив министрам нейтралитета. Он правил сорок восемь лет и привёл страну к независимости. Его племянник Фердинанд клянётся быть добрым румыном.',
        [('Да здравствует король Фердинанд', lines('set_country_flag = nd_rom_new_king_crowned', T.leader('ND_ferdinand_of_romania', 'Фердинанд I', 'despotism'), stab(-.03)), 1)], picture='king_carol')
CROWNED = T.tip('Произошло событие «Смерть короля Кароля»', 'has_country_flag = nd_rom_new_king_crowned')
JASSY = T.once('jassy', 2, lines('has_war = yes', any_of(BUCHAREST_LOST, 'has_capitulated = yes')), 'Столица переезжает в Яссы',
    'Бухарест сдан без уличных боёв. Король, правительство, казна и сотни тысяч беженцев уходят в Молдавию, где нет ни хлеба, ни дров, ни мест в госпиталях.',
    [('Здесь мы остановимся', lines(mp(-30000), pp(25), T.change(-25)), 1)], picture='romanian_retreat')
T.once('mutiny', 3, lines('has_war = yes', T.after(7), f'check_variable = {{ {T.var} < 8 }}'), 'Полки расходятся по домам',
    'Солдаты бросают винтовки и уходят к своим сёлам, занятым врагом. Генералы докладывают, что держать фронт нечем.',
    [('Просить мира', 'nd_rom_make_peace = yes', 80), ('Держаться до конца', lines(T.change(15), stab(-.15), mp(-40000)), 20)], picture='romanian_retreat')
RUSSIA_LEFT = any_of('SOV = { has_country_flag = nd_rus_october_happened }', lines('SOV = { NOT = { has_war_with = GER } }', 'has_war_with = GER'))
ABANDONED = T.once('abandoned', 5, lines('has_war = yes', T.after(4), RUSSIA_LEFT), 'Одни против всех',
    'Русские полки снимаются с позиций и уходят на восток, продавая пушки за водку. Румыния со всех сторон окружена врагом.',
    [('Созвать Коронный совет', lines(pp(50), T.change(-5)), 1)], picture='june_1917')
# Bessarabia: 30 is shown to Russia, 31 and 32 to Romania
T.event(30, 'Сфатул Цэрий голосует', 'Краевой совет в Кишинёве просит Румынию ввести войска и готовит решение об объединении. Румынские части уже стоят на Пруте.',
        [('Удержать Бессарабию нечем', lines('ROM = { nd_rom_take_bessarabia = yes country_event = { id = nd_rom.31 } }', pp(-25)), 75),
         ('Это русская губерния', lines(ws(.05), 'ROM = { country_event = { id = nd_rom.32 } }'), 25)], picture='chisinau_guard')
T.event(31, 'Кишинёв с нами', 'Восемьдесят шесть голосов за, три против. Первая из трёх провинций вернулась домой.',
        [('На веки вечные', lines(stab(.05), ws(.05), T.change(10)), 1)], picture='chisinau_guard')
T.event(32, 'Петроград отвечает угрозами', 'Румынское золото в Кремле объявлено конфискованным, посол арестован.',
        [('Мы своё возьмём', lines(T.claims('Кишинёв', 'Бельцы', 'Измаил'), ws(.05)), 1)])


def enter(leader, enemy, focus):
    return f'''if = {{
limit = {{ NOT = {{ has_country_flag = nd_rom_chosen }} }}
{T.flag('chosen')}
{leader} = {{ add_to_faction = ROM }}
if = {{
limit = {{ NOT = {{ has_war_with = {enemy} }} }}
declare_war_on = {{ target = {enemy} type = annex_everything }}
}}
unlock_national_focus = ND_ROM_{focus}
}}'''


ARDEAL = ('Кронштадт', 'Германштадт', 'Марошвашархей', 'Коложвар')
FALLEN = 'AUS = { has_country_flag = nd_aus_collapse }'
T.effects = f'''# Everything the choice of a side needs. Called by the focuses and by nd_1914.2.
nd_rom_enter_entente = {{
{enter('SOV', 'AUS', 'cross_carpathians')}
}}
nd_rom_enter_central = {{
{enter('GER', 'SOV', 'march_on_prut')}
}}
# Peace with the Central Powers. Dobruja goes to Bulgaria only if Bulgaria holds it.
nd_rom_make_peace = {{
{T.flag('peace')}
if = {{
limit = {{ BUL = {{ has_war_with = ROM }} }}
{chr(10).join(when(f"{city(n)} = {{ is_controlled_by = BUL }}", f"BUL = {{ transfer_state = {city(n)} }}") for n in ('Силистрия', 'Констанца', 'Тулча'))}
}}
if = {{ limit = {{ is_in_faction = yes }} leave_faction = yes }}
{chr(10).join(f"if = {{ limit = {{ has_war_with = {t} }} white_peace = {t} }}" for t in ('GER', 'AUS', 'BUL', 'TUR'))}
}}
nd_rom_return_dobruja = {{
if = {{
limit = {{ BUL = {{ has_country_flag = nd_bul_uprising }} }}
{T.annex('BUL', 'Силистрия', 'Констанца', 'Тулча')}
}}
}}
nd_rom_take_bessarabia = {{
{T.flag('bessarabia')}
{T.annex('SOV', 'Кишинёв', 'Бельцы', 'Измаил')}
{T.cores('Кишинёв', 'Бельцы', 'Измаил')}
}}
nd_rom_take_bukovina = {{
if = {{
limit = {{ {FALLEN} }}
{T.annex('AUS HUN', 'Черновицы')}
}}
{T.cores('Черновицы')}
}}
nd_rom_take_transylvania = {{
if = {{
limit = {{ {FALLEN} }}
{T.annex('AUS HUN', *ARDEAL)}
}}
{T.cores(*ARDEAL)}
}}'''
T.loc |= {'ND_ROM_GREATER': 'Великая Румыния', 'ND_ROM_GREATER_DEF': 'Великая Румыния', 'ND_ROM_GREATER_ADJ': 'Румынский'}
T.flags['ND_ROM_GREATER'] = ((0, 43, 127), (252, 209, 22), (206, 17, 38))
T.decision('sell_grain', 'Вагоны на север и на юг', 'Хлеб и нефть уходят обеим сторонам, а назад приходят винтовки и пушки.', 40, lines(T.rifles(1500), T.guns(15)), 90, available='has_war = no')
T.decision('royal_visit', 'Король в окопах', 'Фердинанд объезжает полки и повторяет обещание земли.', 50, T.change(5), 120)

NEUTRAL = T.tip('Румыния ещё не выбрала сторону', 'NOT = { has_country_flag = nd_rom_chosen }\nhas_war = no\nis_in_faction = no')
AT_WAR = ('has_war = yes', 'Румыния воюет')
AUSTRIA, BULGARIA, GERMANY = T.war('AUS', 'Австро-Венгрия'), T.war('BUL', 'Болгария'), T.war('GER', 'Германия')
AGAINST_CENTRAL = T.tip('Румыния воюет с Центральными державами', any_of('has_war_with = GER', 'has_war_with = AUS', 'has_war_with = BUL'))
f = T.focus
# ---------------------------------------------------------------- the choice
f('crown_council', 5, 0, 4, '', '', 'Коронный совет в Синае', 'Король просит выполнить договор. Один старый консерватор поддерживает его, остальные смотрят в пол.',
  lambda t: [pp(50), stab(.03)], 'neutrality_focus', 'POLITICAL')
f('russian_accord', 2, 1, 5, 'crown_council', '', 'Соглашение с Петроградом', 'Сазонов и Диаманди обмениваются нотами: дружеский нейтралитет за право занять Трансильванию, когда придёт время.',
  lambda t: [t.opinion('SOV', 50), t.claims('Кронштадт', 'Германштадт'), pp(25)], 'dangerous_deal', 'POLITICAL', [NEUTRAL])
f('watchful_waiting', 5, 1, 5, 'crown_council', '', 'Вооружённое ожидание', 'Брэтиану не говорит ни «да», ни «нет». Послы начинают различать оттенки его молчания.',
  lambda t: [t.lasting('political_power_factor = 0.05; stability_factor = 0.03'), xp(10)], 'neutrality_focus', 'POLITICAL', v=3)
f('grain_to_berlin', 8, 1, 5, 'crown_council', '', 'Хлеб и нефть для Берлина', 'Германские покупатели платят золотом и не торгуются. Половина министров имеет долю.',
  lambda t: [pp(50), t.opinion('GER AUS', 25), t.lasting('consumer_goods_factor = -0.02', WORK)], 'trade', 'INDUSTRY', [NEUTRAL])
f('latin_sisters', 3, 2, 5, 'russian_accord|watchful_waiting', '', 'Латинские сёстры', 'Рим и Бухарест обещают предупредить друг друга за восемь дней до любого решения.',
  lambda t: [t.opinion('ITA', 50), pp(50)], 'dangerous_deal', 'POLITICAL', [NEUTRAL, T.tip('Европа воюет шестой месяц', T.clock(6))])
f('czernin_offers', 7, 2, 5, 'grain_to_berlin|watchful_waiting', '', 'Предложения графа Чернина', 'Посланник Вены предлагает Буковину по частям и всякий раз теряет портфель с бумагами.',
  lambda t: [pp(50), t.opinion('AUS', 25)], 'dangerous_deal', 'POLITICAL', [NEUTRAL, T.tip('Европа воюет шестой месяц', T.clock(6))])
CARPATHIANS = T.tip('Россия держит Унгвар, Кашшу или Краков либо Европа воюет двадцать второй месяц', any_of(russia_holds('Унгвар'), russia_holds('Кашша'), russia_holds('Краков'), T.clock(22)))
f('treaty_of_bucharest', 2, 3, 3, 'latin_sisters|czernin_offers', 'golden_neutrality honour_1883', 'Договор 17 августа', 'Трансильвания, Банат и Буковина записаны чёрным по белому. Подписи под картой ставят в доме брата премьера.',
  lambda t: [t.claims(*ARDEAL, 'Темешвар', 'Надьварад', 'Черновицы'), t.rifles(6000), t.guns(80), ws(.10), t.opinion('SOV', 25), t.note('entente_vote', 'Румыния склоняется к Антанте')], 'dangerous_deal', 'POLITICAL', [NEUTRAL, CARPATHIANS])
f('golden_neutrality', 5, 3, 4, 'latin_sisters|czernin_offers', 'treaty_of_bucharest honour_1883', 'Золотой нейтралитет', 'Умные люди в Бухаресте считают, что воевать за Трансильванию дороже, чем подождать.',
  lambda t: [stab(.10), pp(75), t.note('neutral_vote', 'Румыния с большей вероятностью сохранит нейтралитет')], 'neutrality_focus', 'STABILITY', [NEUTRAL, T.tip('Европа воюет двенадцатый месяц', T.clock(12))])
f('honour_1883', 8, 3, 4, 'latin_sisters|czernin_offers', 'treaty_of_bucharest golden_neutrality', 'Верность подписи', 'Маргиломан напоминает о Бессарабии, отнятой в 1878 году бывшим союзником.',
  lambda t: [t.opinion('GER AUS', 50), t.claims('Кишинёв', 'Бельцы', 'Измаил'), t.rifles(4000), t.guns(80), ws(.05), t.note('central_vote', 'Румыния склоняется к Центральным державам')], 'dangerous_deal', 'POLITICAL', [NEUTRAL, T.tip('Европа воюет двенадцатый месяц', T.clock(12))])
f('cross_carpathians', 2, 4, 3, 'treaty_of_bucharest', 'granary_of_europe march_on_prut', 'Час Трансильвании', 'В ночь на 28 августа полки с песнями переходят перевалы. На той стороне их встречают цветами.',
  lambda t: [t.note('enter_entente', 'Союз с Антантой и война с Австро-Венгрией'), 'hidden_effect = { nd_rom_enter_entente = yes }', ws(.05)], 'major_war', 'WAR_SUPPORT',
  [T.tip('Румыния нейтральна, Россия возглавляет Антанту и воюет с Австро-Венгрией', 'NOT = { has_country_flag = nd_rom_chosen }\nhas_war = no\nis_in_faction = no\nSOV = { is_faction_leader = yes has_war_with = AUS }')])
f('granary_of_europe', 5, 4, 5, 'golden_neutrality', 'cross_carpathians march_on_prut', 'Житница Европы', 'Элеваторы Брэилы полны, а в Бухаресте открывают третий за год театр.',
  lambda t: [t.lasting('consumer_goods_factor = -0.05; industrial_capacity_factory = 0.05; stability_factor = 0.05', WORK), t.factory('Галац', 'industrial_complex'), t.factory('Плоешти', 'industrial_complex')], 'trade', 'INDUSTRY', [NEUTRAL])
f('march_on_prut', 8, 4, 3, 'honour_1883', 'cross_carpathians granary_of_europe', 'За Прут', 'Союзники короля Кароля дождались его армии, хотя он сам не дождался.',
  lambda t: [t.note('enter_central', 'Союз с Германией и война с Россией'), 'hidden_effect = { nd_rom_enter_central = yes }', ws(.05)], 'major_war', 'WAR_SUPPORT',
  [T.tip('Румыния нейтральна, Германия возглавляет союз и воюет с Россией', 'NOT = { has_country_flag = nd_rom_chosen }\nhas_war = no\nis_in_faction = no\nGER = { is_faction_leader = yes has_war_with = SOV }')])
f('bessarabian_front', 8, 5, 4, 'march_on_prut', '', 'Бессарабский поход', 'Макензен присылает тяжёлые батареи и маршрут, расписанный по часам.',
  lambda t: [t.timed(150, 'planning_speed = 0.20', ('SOV', .20)), t.guns(100), t.remove('untried_army')], 'territory_or_war', 'WAR_SUPPORT', [T.war('SOV', 'Россия')], v=5)
f('chisinau_is_ours', 8, 6, 5, 'bessarabian_front', '', 'Возвращение в Кишинёв', 'Памятник императору Александру снимают, памятник Штефану Великому ставят на то же место.',
  lambda t: [t.cores('Кишинёв', 'Бельцы', 'Измаил'), stab(.10), ws(.05)], 'demand_territory', 'WAR_SUPPORT', [T.holds('Кишинёв')], v=20)
# ---------------------------------------------------------------- the campaign of 1916
f('hypothesis_z', 1, 5, 3, 'cross_carpathians', 'danube_first', 'Гипотеза Z', 'Три армии идут за горы, одна слабая остаётся на Дунае. План красивый, если болгары не ударят.',
  lambda t: [t.timed(90, 'planning_speed = 0.20; army_speed_factor = 0.10', ('AUS', .20)), ws(.05)], 'major_war', 'WAR_SUPPORT', [AUSTRIA], v=3)
f('danube_first', 3, 5, 3, 'cross_carpathians', 'hypothesis_z', 'Сначала Дунай', 'Авереску требует закрыть перевалы заслонами и бить Макензена всеми силами.',
  lambda t: [t.fort('Силистрия'), t.timed(120, 'planning_speed = 0.15', ('BUL', .20))], 'fortify_city', 'WAR_SUPPORT', [AGAINST_CENTRAL], v=3)
f('mountain_passes', 1, 6, 3, 'hypothesis_z|danube_first', '', 'Держать перевалы', 'Генерал Драгалина смертельно ранен в долине Жиу, но перевал остаётся румынским ещё две недели.',
  lambda t: [t.fort('Плоешти'), t.fort('Крайова'), t.timed(120, 'army_core_defence_factor = 0.15')], 'fortify_city', 'WAR_SUPPORT', [AGAINST_CENTRAL, T.tip('Идёт второй месяц войны', T.after(1))])
f('flamanda', 3, 6, 3, 'hypothesis_z|danube_first', '', 'Переправа у Флэмынды', 'Понтонный мост, буря и австрийские мониторы. Из трёх зол страшнее всего оказалась буря.',
  lambda t: [t.timed(60, 'army_speed_factor = 0.10', ('BUL', .15)), xp(10)], 'position_armies', 'WAR_SUPPORT', [BULGARIA])
f('burn_the_oil', 1, 7, 3, 'mountain_passes|flamanda', '', 'Сжечь Прахову', 'Дым над Плоешти виден за сто километров. Акционеры плачут, британский полковник улыбается.',
  lambda t: [t.note('oil', 'Наступающая Германия год несёт штраф к снабжению и скорости'), 'hidden_effect = { ' + when('country_exists = GER', 'GER = { add_timed_idea = { idea = ND_ROM_oil_fires days = 365 } }') + ' }', pp(-25), t.opinion('SOV', 25)],
  'political_pressure', 'INDUSTRY', [GERMANY, T.tip('Идёт третий месяц войны', T.after(2))], v=-2)
f('battle_of_arges', 3, 7, 3, 'mountain_passes|flamanda', '', 'Сражение на Арджеше', 'Презан собирает последние дивизии для удара во фланг. Приказ попадает к немцам вместе с автомобилем двух штабных офицеров.',
  lambda t: [t.timed(90, 'army_attack_factor = 0.10; army_core_defence_factor = 0.15'), mp(20000)], 'major_war', 'WAR_SUPPORT', [AGAINST_CENTRAL, T.tip('Идёт третий месяц войны', T.after(2))], v=5)
# ---------------------------------------------------------------- Jassy
f('capital_in_jassy', 14, 5, 3, '', '', 'Правительство в Яссах', 'Министры спят в школьных классах, депутаты заседают в театре.',
  lambda t: [stab(.05), cp(25), pp(50)], 'national_unity', 'STABILITY', [JASSY], v=8, exile=True)
f('gold_to_moscow', 12, 6, 3, 'capital_in_jassy', '', 'Золото в Москву', 'Семнадцать вагонов с запасом Национального банка уходят в Кремль на хранение. Расписка сохранится лучше золота.',
  lambda t: [pp(75), t.opinion('SOV', 50), t.lasting('stability_factor = -0.02; supply_consumption_factor = -0.05', WORK)], 'trade', 'POLITICAL', [T.tip('Румыния в союзе с Россией', 'is_in_faction_with = SOV')], exile=True)
f('berthelot', 14, 6, 5, 'capital_in_jassy', '', 'Миссия Бертело', 'Толстый французский генерал и полторы тысячи офицеров учат полки заново: гранаты, пулемёты, артиллерия по часам.',
  lambda t: [t.remove('untried_army'), t.rifles(12000), t.guns(200), t.tech('infantry_weapons', 2), xp(25)], 'allies_build_infantry', 'RESEARCH', v=12, exile=True)
f('typhus_wards', 16, 6, 4, 'capital_in_jassy', '', 'Тифозные бараки', 'Королева Мария ходит между койками без перчаток. Солдаты не должны целовать резину, говорит она.',
  lambda t: [mp(40000), stab(.05)], 'national_unity', 'MANPOWER', v=8, exile=True)
f('land_for_soldiers', 14, 7, 4, 'berthelot|typhus_wards', '', 'Земля солдатам', 'Король говорит перед строем: вам, крестьянским сыновьям, я даю землю. Впервые за полвека ему верят.',
  lambda t: [t.lasting('army_morale_factor = 0.10; army_core_defence_factor = 0.05; conscription_factor = 0.02', MEN), ws(.10)], 'propaganda', 'WAR_SUPPORT', [T.tip('Идёт седьмой месяц войны', T.after(7))], v=18, exile=True)
f('marasti', 12, 8, 3, 'land_for_soldiers', '', 'Мэрэшти', '2-я армия Авереску идёт в атаку и берёт тридцать деревень. В штабах союзников переспрашивают, точно ли это румыны.',
  lambda t: [t.timed(90, 'planning_speed = 0.20; breakthrough_factor = 0.10', ('AUS', .20)), ws(.05)], 'major_war', 'WAR_SUPPORT', [AGAINST_CENTRAL, T.tip('Идёт девятый месяц войны', T.after(9))], v=8, exile=True)
f('marasesti', 14, 8, 3, 'land_for_soldiers', '', 'Здесь не пройдут', 'Солдаты Григореску сбрасывают шинели и ранцы и дерутся в белых рубахах. Макензен останавливается у Мэрэшешти.',
  lambda t: [t.timed(210, 'army_core_defence_factor = 0.20', ('GER', .10)), t.fort('Фокшаны'), xp(20)], 'fortify_city', 'WAR_SUPPORT', [AGAINST_CENTRAL, T.tip('Идёт девятый месяц войны', T.after(9))], v=12, exile=True)
f('oituz', 16, 8, 3, 'land_for_soldiers', '', 'Ойтузский проход', 'Батальон горных охотников отбивает высоту Чирешоая в первом же своём бою.',
  lambda t: [t.fort('Бакэу', 2), t.lasting('winter_attrition_factor = -0.10; army_core_defence_factor = 0.03', MEN)], 'fortify_city', 'WAR_SUPPORT', [T.holds('Бакэу'), AGAINST_CENTRAL], v=5, exile=True)
f('focsani_armistice', 13, 9, 3, 'marasti|marasesti|oituz', 'triangle_of_death', 'Перемирие в Фокшанах', 'Русские подписали, и держать тысячу километров фронта стало некому.',
  lambda t: [pp(50), stab(.05), t.timed(180, 'army_org_factor = 0.05')], 'neutrality_focus', 'POLITICAL', [ABANDONED, AGAINST_CENTRAL], v=5, exile=True)
f('triangle_of_death', 15, 9, 3, 'marasti|marasesti|oituz', 'focsani_armistice', 'Треугольник смерти', 'Королева не хочет слышать о мире. Последние дивизии занимают круговую оборону в Молдавии.',
  lambda t: [t.lasting('army_core_defence_factor = 0.20; army_morale_factor = 0.05; stability_factor = -0.05', MEN), ws(.10)], 'major_war', 'WAR_SUPPORT', [ABANDONED, AGAINST_CENTRAL], v=10, exile=True)
f('bucharest_peace', 13, 10, 4, 'focsani_armistice', '', 'Бухарестский мир', 'Маргиломан подписывает за всех. Нефть отдана на девяносто лет, король отказывается ставить своё имя.',
  lambda t: [t.note('peace', 'Мир с Центральными державами. Болгария получает те районы Добруджи, которые держит'), 'hidden_effect = { nd_rom_make_peace = yes }', stab(-.10), ws(-.10)], 'dangerous_deal', 'POLITICAL', [AGAINST_CENTRAL], v=5, exile=True)
f('back_to_war', 13, 11, 3, 'bucharest_peace', '', 'Снова в бой', 'Десятого ноября армию мобилизуют второй раз. До общего перемирия остаётся один день.',
  lambda t: [ws(.15), t.rifles(5000), t.note('dobruja', 'Если в Болгарии восстание, Добруджа возвращается'), 'hidden_effect = { nd_rom_return_dobruja = yes }'], 'major_war', 'WAR_SUPPORT',
  [T.tip('В Австро-Венгрии, Германии или Болгарии рухнул старый порядок', any_of(FALLEN, 'GER = { has_country_flag = nd_ger_revolution }', 'BUL = { has_country_flag = nd_bul_uprising }'))], v=20)
# ---------------------------------------------------------------- economy and army
f('prahova_oil', 21, 0, 5, '', '', 'Нефть Праховы', 'Немцы, голландцы, англичане и американцы бурят рядом и не здороваются.',
  lambda t: [t.factory('Плоешти', 'industrial_complex')], 'production2', 'INDUSTRY')
f('bucharest_arsenal', 19, 1, 5, 'prahova_oil', '', 'Бухарестский арсенал', 'Снарядов хватит на три недели такой войны, какую показывают в кинохронике.',
  lambda t: [t.factory('Бухарест'), t.rifles(1500)], 'construct_mil_factory', 'INDUSTRY', v=2)
f('moldavian_railways', 21, 1, 5, 'prahova_oil', '', 'Дороги Молдавии', 'Одна колея на Яссы. Инженеры просят вторую, министр спрашивает, зачем.',
  lambda t: [t.trains(25), t.lasting('production_speed_rail_way_factor = 0.15; supply_consumption_factor = -0.03', WORK)], 'construct_infrastructure', 'INDUSTRY')
f('constanta_port', 23, 1, 5, 'prahova_oil', '', 'Порт Констанца', 'Нефтепровод из Плоешти и элеваторы инженера Салиньи.',
  lambda t: [t.factory('Констанца', 'industrial_complex'), pp(25)], 'construct_civ_factory', 'INDUSTRY', [T.holds('Констанца')])
f('rifles_abroad', 18, 2, 5, 'bucharest_arsenal', '', 'Закупки за границей', 'Винтовки пяти систем и пулемёты трёх. Интенданты рисуют таблицы патронов в разные цвета.',
  lambda t: [t.rifles(5000), t.guns(40)], 'trade', 'INDUSTRY', v=3)
f('new_regiments', 20, 2, 5, 'bucharest_arsenal|moldavian_railways', '', 'Новые полки', 'Дивизий с каждым годом больше, офицеров и пулемётов столько же.',
  lambda t: [mp(60000), t.lasting('conscription_factor = 0.03; training_time_army_factor = -0.10', MEN)], 'allies_build_infantry', 'MANPOWER', v=5)
f('turtucaia', 22, 2, 5, 'moldavian_railways|constanta_port', '', 'Крепость Туртукая', 'Пятнадцать фортов на южном берегу Дуная. Газеты уже нашли ей имя: румынский Верден.',
  lambda t: [t.fort('Силистрия', 2), t.fort('Крайова')], 'fortify_city', 'WAR_SUPPORT', [T.holds('Силистрия')], v=3)
f('flying_corps', 24, 2, 5, 'constanta_port', '', 'Авиационный корпус', 'Аурел Влайку погиб на пути через Карпаты. Его ученики перелетят их с бомбами.',
  lambda t: [t.tech('light_air'), 'air_experience = 10'], 'build_airforce', 'RESEARCH')
f('french_manuals', 19, 3, 5, 'rifles_abroad|new_regiments', '', 'Опыт чужих окопов', 'Атташе пишет из-под Вердена о проволоке и миномётах. В Бухаресте письмо читают вслух и спорят, не преувеличил ли он.',
  lambda t: [xp(20), t.tech('infantry_weapons'), t.lasting('planning_speed = 0.05; max_dig_in_factor = 0.05', MEN)], 'military_sphere', 'ARMY_XP', [T.tip('Европа воюет двенадцатый месяц', T.clock(12))], v=5)
f('mountain_batteries', 21, 3, 5, 'new_regiments|turtucaia', '', 'Горные батареи', 'Пушки на вьюках и полк охотников, которым предстоит стать горными стрелками.',
  lambda t: [t.tech('artillery'), t.guns(60)], 'army_artillery', 'RESEARCH', v=2)
f('war_orders', 23, 3, 5, 'turtucaia|flying_corps', '', 'Военные заказы', 'Сапоги шьют в Галаце, гранаты точат в железнодорожных мастерских.',
  lambda t: [t.factory('Галац'), t.lasting('industrial_capacity_factory = 0.03', WORK)], 'construct_mil_factory', 'INDUSTRY')
# ---------------------------------------------------------------- politics and the union
f('bratianu_cabinet', 31, 0, 4, '', '', 'Кабинет Брэтиану', 'Сын основателя государства намерен удвоить его и никуда не торопится.',
  lambda t: [pp(75)], 'political_pressure', 'POLITICAL')
f('new_king', 29, 1, 4, 'bratianu_cabinet', '', 'Немец на румынском троне', 'Застенчивый Гогенцоллерн любит ботанику. Против родной страны он пойдёт со слезами и всё-таки пойдёт.',
  lambda t: [t.remove('treaty_of_1883'), stab(.05)], 'national_unity', 'STABILITY', [CROWNED], v=3)
f('national_action', 33, 1, 4, 'bratianu_cabinet', '', 'Национальное действие', 'Филипеску, Таке Ионеску и поэт Гога каждый вечер объявляют войну с балкона.',
  lambda t: [ws(.10), pp(-25)], 'propaganda', 'WAR_SUPPORT', v=3)
f('memory_of_1907', 28, 2, 5, 'new_king', 'landlords_first', 'Память о 1907 годе', 'Восемь лет назад армия стреляла в крестьян. Теперь ей понадобятся их сыновья.',
  lambda t: [pp(-75), stab(.07), pop('democratic', .05)], 'consumer_goods', 'STABILITY', v=10)
f('landlords_first', 30, 2, 5, 'new_king', 'memory_of_1907', 'Реформа подождёт', 'Помещики кормят армию и сидят в парламенте. Землю обсудят после победы.',
  lambda t: [pp(75), t.lasting('political_power_factor = 0.05; stability_factor = -0.02')], 'political_pressure', 'POLITICAL', v=-3)
f('queen_marie', 32, 2, 5, 'new_king|national_action', '', 'Королева Мария', 'Внучка Виктории и Александра II пишет письма обоим кузенам. Она выбрала сторону раньше кабинета.',
  lambda t: [ws(.05), t.opinion('SOV', 25), t.lasting('war_support_factor = 0.05', MEN)], 'propaganda', 'WAR_SUPPORT', v=3)
f('cultural_league', 34, 2, 5, 'national_action', '', 'Лига единства', 'Профессор Йорга читает лекции о стране, которой ещё нет на карте.',
  lambda t: [pp(50), ws(.05), t.lasting('stability_factor = 0.02')], 'propaganda', 'POLITICAL', v=2)
f('transylvanian_refugees', 33, 3, 5, 'queen_marie|cultural_league', '', 'Беженцы из-за гор', 'Тридцать тысяч трансильванцев пришли через перевалы, чтобы не воевать за чужого императора.',
  lambda t: [mp(25000), xp(10)], 'allies_build_infantry', 'MANPOWER', v=2)
f('union_cabinet', 30, 5, 4, 'memory_of_1907|landlords_first', '', 'Кабинет единения', 'Консерваторы и либералы делят вагон, портфели и единственную печку.',
  lambda t: [stab(.07), pp(50)], 'national_unity', 'STABILITY', [AT_WAR, T.tip('Идёт третий месяц войны', T.after(3))], v=5, exile=True)
f('reforms_of_1917', 30, 7, 5, 'union_cabinet', '', 'Реформы 1917 года', 'В Яссах, под гул канонады, парламент отменяет старые выборы и делит поместья.',
  lambda t: [stab(.05), pop('democratic', .15), t.lasting('stability_factor = 0.05')], 'national_unity', 'POLITICAL', [AT_WAR, T.tip('Идёт девятый месяц войны', T.after(9))], v=8, exile=True)
f('bessarabia', 32, 9, 4, 'transylvanian_refugees', '', 'Сфатул Цэрий', 'В Кишинёве краевой совет ищет, к кому прислониться, пока рушится империя.',
  lambda t: [t.note('bessarabia', 'Россия получает требование уступить Бессарабию'), 'hidden_effect = { SOV = { country_event = { id = nd_rom.30 } } }'], 'dangerous_deal', 'POLITICAL',
  [T.tip('В России победил Октябрьский переворот, Румыния с ней не воюет', 'SOV = { has_country_flag = nd_rus_october_happened }\nNOT = { has_war_with = SOV }')])
UNION = 'под контролем или Австро-Венгрия распалась'
f('bukovina', 34, 9, 4, 'transylvanian_refugees', '', 'Черновицкий конгресс', 'Старый университет и новая гвардия с трёхцветными лентами.',
  lambda t: [t.note('bukovina', 'Буковина становится национальной территорией, а если монархия распалась, переходит к Румынии'), 'hidden_effect = { nd_rom_take_bukovina = yes }', pp(25)], 'demand_territory', 'POLITICAL',
  [T.tip('Черновицы ' + UNION, any_of(controls('Черновицы'), FALLEN))], v=5)
f('alba_iulia', 33, 11, 4, 'transylvanian_refugees', '', 'Алба-Юлия', 'Сто тысяч человек на снегу слушают решение. Микрофонов нет, фразу передают из ряда в ряд.',
  lambda t: [t.note('transylvania', 'Трансильвания становится национальной территорией, а если монархия распалась, переходит к Румынии'), 'hidden_effect = { nd_rom_take_transylvania = yes }', stab(.10), ws(.05)], 'national_unity', 'WAR_SUPPORT',
  [T.tip('Коложвар ' + UNION, any_of(controls('Коложвар'), FALLEN))], v=20)
f('greater_romania', 33, 12, 5, 'alba_iulia;bessarabia|bukovina', '', 'Великая Румыния', 'Корону для коронации делают из стали пушки, взятой под Плевной. Она лежала без дела с 1881 года.',
  lambda t: ['set_cosmetic_tag = ND_ROM_GREATER', stab(.10), pp(100), t.lasting('stability_factor = 0.05; conscription_factor = 0.02')], 'national_unity', 'POLITICAL', [T.holds('Бухарест'), T.holds('Коложвар')], v=15)

T.plan = '''treaty_of_bucharest crown_council bratianu_cabinet russian_accord prahova_oil new_king watchful_waiting grain_to_berlin bucharest_arsenal latin_sisters national_action czernin_offers new_regiments cultural_league
landlords_first moldavian_railways rifles_abroad transylvanian_refugees turtucaia queen_marie french_manuals constanta_port mountain_batteries flying_corps
hypothesis_z mountain_passes flamanda battle_of_arges burn_the_oil capital_in_jassy union_cabinet berthelot gold_to_moscow typhus_wards land_for_soldiers marasesti marasti oituz reforms_of_1917
focsani_armistice bucharest_peace bessarabia back_to_war bukovina alba_iulia greater_romania war_orders'''.split()

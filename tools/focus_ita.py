"""Focus tree of Italy: neutrality, the choice of a side, the Isonzo, Caporetto and the unfinished victory.

The choice of a side is shared with the dated event nd_1914.4 of neutrals.py: both call the same effects
(nd_ita_enter_entente, nd_ita_enter_central), and the first one to come closes the other.
"""
from focus_lib import *

T = Tree('ITA', 'Королевство Италия', 'weariness', 'Усталость страны', True, 20, 14)
T.count_from_1914()
T.closed_by = 'nd_ita_revolution'
T.crisis_text = ('Пока Италия нейтральна, усталость не растёт. В войне она растёт каждый месяц, с третьего года быстрее и ещё быстрее, пока Удине в чужих руках. '
                 'От 45 падает дух войск, от 70 начинаются забастовки. После двух с половиной лет войны усталость 85 и выше приводит к революции.')
REV = T.closed_by

# ---- national spirits
T.idea('libyan_war', 'Долги ливийской войны', 'Склады опустели в Триполитании, а денег на новые пушки парламент так и не дал.', 'army_artillery_attack_factor = -0.10; industrial_capacity_factory = -0.05', WORK, start=True)
T.idea('divided', 'Нейтралисты и интервенты', 'Парламент хочет мира, площади требуют войны, король молчит.', 'political_power_factor = -0.10; stability_factor = -0.05', start=True)
T.idea('weary_1', 'Усталость', 'Письма из деревни приходят всё печальнее, отпусков почти не дают.', 'army_morale_factor = -0.08; stability_factor = -0.05')
T.idea('weary_2', 'Пораженчество', 'Солдаты поют песню про Горицию, за которую сажают в тюрьму. Заводы бастуют.', 'army_morale_factor = -0.15; army_org_factor = -0.08; stability_factor = -0.12; industrial_capacity_factory = -0.08')
T.idea('red_years', 'Красное двухлетие', 'Над заводами висят красные флаги, крестьяне занимают поместья.', 'stability_factor = -0.20; army_org_factor = -0.20; industrial_capacity_factory = -0.10')
T.two_levels(('weary_1', 45), ('weary_2', 70))
T.monthly = f'''set_temp_variable = {{ nd_ita_change = 1 }}
{when(T.after(25), 'add_to_temp_variable = { nd_ita_change = 1 }')}
{when(none_of(controls('Удине')), 'add_to_temp_variable = { nd_ita_change = 1 }')}'''

# ---- events that open focuses
TURIN = T.once('turin_riot', 1, lines('has_war = yes', any_of(T.after(26), lines(T.after(18), T.level(60)))), 'Хлебный бунт в Турине',
    'В булочных Турина кончился хлеб. Работницы вышли на улицы, к ним присоединились заводы, в рабочих кварталах строят баррикады.',
    [('Правительство должно ответить', T.change(3), 1)], picture='milan_crowd')
CAPORETTO = T.once('caporetto', 2, lines('has_war = yes', any_of(none_of(controls('Удине')), T.after(30))), 'Кто ответит за поражение',
    'Фронт под угрозой, в Риме пал кабинет. Генерал Кадорна обвиняет в неудачах собственных солдат, союзники в Рапалло просят сменить командование.',
    [('Отечество в опасности', lines(ws(.10), T.change(5)), 1)], picture='caporetto')
T.once('revolution', 3, lines(T.after(31), T.level(85)), 'Красная осень',
    'Всеобщая забастовка охватила Милан, Турин и Геную. Бригады отказываются идти в окопы, железнодорожники не пропускают эшелоны. Король покинул Рим, социалисты собирают правительство.',
    [('Заключить перемирие', 'nd_ita_start_republic = yes\nnd_ita_leave_war = yes', 90), ('Республика будет защищаться', 'nd_ita_start_republic = yes', 10)], picture='milan_crowd')
# The bargain with Vienna: 30 is shown to Austria-Hungary, 31 and 32 to Italy.
T.event(30, 'Рим просит Трентино', 'Италия готова остаться нейтральной, если Вена уступит Трентино и правый берег Изонцо. Берлин советует согласиться, старый император говорит о чести.',
        [('Уступить', lines('add_stability = -0.05', 'set_temp_variable = { nd_aus_change = 4 }', 'nd_aus_change_crisis = yes', 'ITA = { country_event = { id = nd_ita.31 } }'), 25),
         ('Ни пяди земли', lines(ws(.03), 'ITA = { country_event = { id = nd_ita.32 } }'), 75)], picture='italy')
T.event(31, 'Трентино без выстрела', 'Вена передаёт Трентино. Эта земля лежит за краем карты, но толпа на вокзалах встречает новость как победу.',
        [('Джолитти был прав', lines(stab(.10), pp(100), T.flag('trentino')), 1)])
T.event(32, 'Вена отказала', 'Министр Буриан ответил длинной вежливой нотой. В Риме её перевели одним словом: нет.',
        [('Они ещё пожалеют', lines(ws(.10), pp(25)), 1)])

ENTER = lambda leader, enemy, extra='': f'''if = {{
limit = {{ NOT = {{ has_country_flag = nd_ita_chosen }} }}
{T.flag('chosen')}
nd_ita_mobilise = yes
{leader} = {{ add_to_faction = ITA }}
if = {{
limit = {{ NOT = {{ has_war_with = {enemy} }} }}
declare_war_on = {{ target = {enemy} type = annex_everything }}
}}
{extra}
}}'''
T.effects = f'''# Everything the choice of a side needs. Called by the focuses and by nd_1914.4 and nd_1914.6.
nd_ita_mobilise = {{
if = {{
limit = {{ NOT = {{ has_country_flag = nd_ita_mobilised }} }}
{T.flag('mobilised')}
nd_1914_mobilise_italy = yes
}}
}}
nd_ita_enter_entente = {{
{ENTER('SOV', 'AUS', """unlock_national_focus = ND_ITA_war_on_austria
if = {
limit = { has_war_with = AUS }
AUS = { nd_1914_austrian_frontier_guard = yes }
}""")}
}}
nd_ita_enter_central = {{
{ENTER('GER', 'SOV', 'unlock_national_focus = ND_ITA_join_central')}
}}
nd_ita_start_republic = {{
{T.remove('libyan_war', 'divided', 'cadorna_hammer_idea', 'keep_cadorna_idea', 'censorship_idea')}
{T.add('red_years')}
{T.leader('ND_turati', 'Филиппо Турати', 'socialism')}
set_politics = {{ ruling_party = democratic elections_allowed = no }}
{pop('democratic', .20)}
{pop('communism', .15)}
set_cosmetic_tag = ND_ITA_REPUBLIC
set_variable = {{ nd_ita_weariness = 55 }}
}}
nd_ita_leave_war = {{
if = {{ limit = {{ is_in_faction = yes }} leave_faction = yes }}
{chr(10).join(f"if = {{ limit = {{ has_war_with = {t} }} white_peace = {t} }}" for t in ('AUS', 'GER', 'TUR', 'BUL', 'SOV', 'SER', 'MNT', 'ROM'))}
}}
# The Adriatic districts that a fallen monarchy can no longer hold.
nd_ita_take_littoral = {{
if = {{
limit = {{ AUS = {{ has_country_flag = nd_aus_collapse }} }}
{T.annex('AUS HUN', 'Триест', 'Пола')}
}}
{T.cores('Триест', 'Пола')}
}}
nd_ita_take_fiume = {{
if = {{
limit = {{ AUS = {{ has_country_flag = nd_aus_collapse }} }}
{T.annex('AUS HUN', 'Фиуме')}
}}
{T.cores('Фиуме')}
}}'''
T.loc |= {'ND_ITA_REPUBLIC': 'Итальянская республика', 'ND_ITA_REPUBLIC_DEF': 'Итальянская республика', 'ND_ITA_REPUBLIC_ADJ': 'Итальянский'}
T.flags['ND_ITA_REPUBLIC'] = ((0, 146, 70), (255, 255, 255), (206, 43, 55))
T.decision('letters_home', 'Отпуска и посылки', 'Солдат отпускают на жатву, семьям платят пособия.', 60, T.change(-4), 120)

AUSTRIA = T.war('AUS', 'Австро-Венгрия')
AT_WAR = ('has_war = yes', 'Италия воюет')
NEUTRAL = T.tip('Италия ещё не выбрала сторону', 'NOT = { has_country_flag = nd_ita_chosen }\nhas_war = no\nis_in_faction = no')
WINTER = T.tip('Европа воюет третий месяц', T.clock(3))
SPRING = T.tip('Европа воюет восьмой месяц', T.clock(8))
AUSTRIA_FELL = 'AUS = { has_country_flag = nd_aus_collapse }'
f = T.focus
# ---------------------------------------------------------------- the choice
f('neutrality', 5, 0, 3, '', '', 'Нейтралитет', 'Союз был оборонительным, а напала Вена. Рим объявляет, что эта война его не касается.',
  lambda t: [pp(50), stab(.03)], 'neutrality_focus', 'POLITICAL')
f('talks_with_vienna', 3, 1, 4, 'neutrality', '', 'Торг с Веной', 'Князь Бюлов уговаривает обе столицы: Италии нужна компенсация за Балканы.',
  lambda t: [pp(50), t.opinion('GER', 25)], 'dangerous_deal', 'POLITICAL', [NEUTRAL, WINTER])
f('talks_with_london', 7, 1, 4, 'neutrality', '', 'Письма в Лондон', 'Посол Империали спрашивает, сколько стоит итальянская армия.',
  lambda t: [ws(.03), t.opinion('SOV', 25)], 'dangerous_deal', 'POLITICAL', [NEUTRAL, WINTER])
f('triple_alliance', 1, 2, 3, 'talks_with_vienna|talks_with_london', 'parecchio treaty_of_london', 'Верность Тройственному союзу', 'Генерал Поллио когда-то обещал Берлину армию на Рейне. Мёртвых не спросишь, но обещание помнят.',
  lambda t: [t.opinion('GER AUS', 50), pp(25), ws(.05), t.note('central_vote', 'Италия склоняется к Центральным державам')], 'dangerous_deal', 'POLITICAL', [NEUTRAL, SPRING])
f('parecchio', 3, 2, 3, 'talks_with_vienna|talks_with_london', 'triple_alliance treaty_of_london', '«Немало»', 'Джолитти пишет, что немало можно получить и без войны. Это слово станет самым известным в стране.',
  lambda t: [stab(.05), t.note('trentino', 'Австро-Венгрия получает требование уступить Трентино'),
             'hidden_effect = { ' + when('country_exists = AUS', 'AUS = { country_event = { id = nd_ita.30 } }') + ' }'], 'neutrality_focus', 'POLITICAL', [NEUTRAL, SPRING], v=-3)
f('treaty_of_london', 5, 2, 3, 'talks_with_vienna|talks_with_london', 'triple_alliance parecchio', 'Лондонский договор', 'Триест, Истрия и часть Далмации за войну, которая начнётся через месяц. Парламенту ничего не сказали.',
  lambda t: [ws(.05), pp(-25), t.opinion('SOV', 50), t.claims('Триест', 'Пола', 'Спалато'), t.note('entente_vote', 'Италия склоняется к Антанте')], 'dangerous_deal', 'POLITICAL', [NEUTRAL, SPRING])
f('join_central', 1, 3, 3, 'triple_alliance', 'armed_neutrality war_on_austria', 'Старые союзники', 'Корпуса, готовые к войне с Францией, едут через Бреннер на русский фронт.',
  lambda t: [t.note('enter_central', 'Мобилизация, союз с Германией и война с Россией'), 'hidden_effect = { nd_ita_enter_central = yes }', ws(.05)], 'major_war', 'WAR_SUPPORT',
  [T.tip('Италия нейтральна, Германия возглавляет союз и воюет с Россией', 'NOT = { has_country_flag = nd_ita_chosen }\nhas_war = no\nis_in_faction = no\nGER = { is_faction_leader = yes has_war_with = SOV }')])
f('armed_neutrality', 3, 3, 4, 'parecchio', 'join_central war_on_austria', 'Вооружённый нейтралитет', 'Армия стоит на границе, заводы работают на всех, кто платит золотом.',
  lambda t: [t.lasting('stability_factor = 0.05; consumer_goods_factor = -0.03; industrial_capacity_factory = 0.05', WORK), t.factory('Венеция', 'industrial_complex')], 'neutrality_focus', 'INDUSTRY', [NEUTRAL])
f('war_on_austria', 5, 3, 3, 'treaty_of_london', 'join_central armed_neutrality', 'Час Триеста', 'Двадцать четвёртого мая первые батальоны переходят Пьяве и идут к Изонцо.',
  lambda t: [t.note('enter_entente', 'Мобилизация, союз с Антантой и война с Австро-Венгрией'), 'hidden_effect = { nd_ita_enter_entente = yes }', ws(.05)], 'major_war', 'WAR_SUPPORT',
  [T.tip('Италия нейтральна, Россия возглавляет Антанту и воюет с Австро-Венгрией', 'NOT = { has_country_flag = nd_ita_chosen }\nhas_war = no\nis_in_faction = no\nSOV = { is_faction_leader = yes has_war_with = AUS }')])
f('peace_broker', 3, 4, 5, 'armed_neutrality', '', 'Посредник', 'Рим и Ватикан впервые за полвека заняты одним делом: уговаривают воюющих сесть за стол.',
  lambda t: [pp(100), stab(.05), t.opinion('SOV GER AUS', 25)], 'trade', 'POLITICAL', [NEUTRAL, T.tip('Европа воюет второй год', T.clock(16))])
# ---------------------------------------------------------------- the war
f('isonzo', 6, 4, 3, 'war_on_austria', '', 'Через Изонцо', 'Река цвета бирюзы, за ней голый камень Карста, за камнем Триест.',
  lambda t: [t.timed(150, 'planning_speed = 0.15; army_artillery_attack_factor = 0.05', ('AUS', .10)), xp(10)], 'territory_or_war', 'WAR_SUPPORT', [AUSTRIA], v=1)
f('cadorna_hammer', 5, 5, 4, 'isonzo', 'spare_infantry', 'Молот Кадорны', 'Лобовая атака, ещё одна лобовая атака и расстрел каждого десятого в полку, который дрогнул.',
  lambda t: [t.lasting('army_attack_factor = 0.07; army_morale_factor = -0.05; training_time_army_factor = -0.05', MEN), mp(40000)], 'military_sphere', 'WAR_SUPPORT', [AUSTRIA], v=4)
f('spare_infantry', 7, 5, 4, 'isonzo', 'cadorna_hammer', 'Беречь пехоту', 'Полковник Дуэ пишет, что проволоку режут снаряды, а не люди. На этот раз его послушали.',
  lambda t: [t.lasting('army_org_factor = 0.05; army_defence_factor = 0.05; planning_speed = -0.05', MEN), xp(10)], 'fortify_city', 'WAR_SUPPORT', [AUSTRIA], v=-4)
f('white_war', 9, 5, 5, 'isonzo', '', 'Белая война', 'Альпийцы затаскивают пушки на трёхтысячники и живут в туннелях, пробитых в леднике.',
  lambda t: [t.tech('mountaineers_tech', 2), t.timed(365, 'winter_attrition_factor = -0.20; army_defence_factor = 0.05', pic=MEN)], 'special_forces', 'RESEARCH', [AUSTRIA])
f('gorizia', 4, 6, 4, 'cadorna_hammer|spare_infantry', '', 'Гориция', 'Капелло и Бадольо готовят удар по Саботино: туннели, точные часы и короткая бомбардировка.',
  lambda t: [t.timed(120, 'breakthrough_factor = 0.10; planning_speed = 0.15', ('AUS', .15)), ws(.05)], 'major_war', 'WAR_SUPPORT', [AUSTRIA, T.tip('Идёт второй год войны', T.after(13))], v=-3)
f('altipiani', 6, 6, 4, 'cadorna_hammer|spare_infantry', '', 'Удержать плоскогорья', 'Конрад ударит из Тироля в спину всей армии. Резервы везут на грузовиках «Фиат» день и ночь.',
  lambda t: [t.fort('Удине'), t.timed(180, 'army_core_defence_factor = 0.15; army_speed_factor = 0.05')], 'fortify_city', 'WAR_SUPPORT', [AUSTRIA, T.tip('Идёт десятый месяц войны', T.after(10))])
f('war_on_germany', 8, 6, 3, 'cadorna_hammer|spare_infantry', '', 'Счёт Берлину', 'Больше года Рим делал вид, что воюет только с Веной. Союзники устали от этой тонкости.',
  lambda t: [when('country_exists = GER\nNOT = { has_war_with = GER }', 'declare_war_on = { target = GER type = annex_everything }'), pp(50), t.opinion('SOV SER', 25), t.guns(80)], 'dangerous_deal', 'POLITICAL',
  [T.tip('Италия в союзе с Россией', 'is_in_faction_with = SOV'), T.tip('Идёт второй год войны', T.after(13))])
f('valona', 8, 7, 4, 'war_on_germany|white_war', '', 'Валона', 'Итальянский корпус строит в Албании дороги, мосты и собственное мнение о её будущем.',
  lambda t: [t.claims('Шкодер'), pp(50), t.opinion('SER', -25), t.lasting('supply_consumption_factor = -0.03', MEN)], 'demand_territory', 'POLITICAL', [AT_WAR])
f('bainsizza', 4, 7, 4, 'gorizia', '', 'Плато Баинзицца', 'Одиннадцатое сражение на той же реке. Плато взято, пушки за пехотой не успели.',
  lambda t: [t.timed(100, 'army_attack_factor = 0.05; supply_consumption_factor = 0.10', ('AUS', .15)), mp(-40000), xp(15)], 'major_war', 'WAR_SUPPORT', [AUSTRIA, T.tip('Идёт третий год войны', T.after(25))], v=3)
f('arditi', 6, 7, 5, 'gorizia|altipiani', '', 'Ардити', 'Чёрные свитера, кинжал и мешок гранат. Их не держат в окопах, их привозят к началу атаки.',
  lambda t: [t.tech('infantry_weapons', 2), t.lasting('breakthrough_factor = 0.05; army_attack_factor = 0.03', MEN), xp(15)], 'special_forces', 'RESEARCH', [AUSTRIA, T.tip('Идёт третий год войны', T.after(25))])
f('diaz', 4, 8, 3, 'arditi|bainsizza', 'keep_cadorna', 'Диас вместо Кадорны', 'Неаполитанец Диас отменяет децимации, кормит солдат горячим и даёт отпуска.',
  lambda t: [t.remove('cadorna_hammer_idea'), t.lasting('army_morale_factor = 0.10; army_core_defence_factor = 0.05', MEN), cp(20)], 'military_sphere', 'POLITICAL', [CAPORETTO], v=-10)
f('keep_cadorna', 6, 8, 3, 'arditi|bainsizza', 'diaz', 'Оставить Кадорну', 'Виноваты трусы и социалисты, а не начальник штаба. Так он и напишет в приказе.',
  lambda t: [t.lasting('army_attack_factor = 0.05; planning_speed = 0.10; army_morale_factor = -0.05', MEN), pp(50)], 'military_sphere', 'POLITICAL', [CAPORETTO], v=6)
f('piave_line', 3, 9, 3, 'diaz|keep_cadorna', '', 'Стоять на Пьяве', 'На стене разбитого дома кто-то написал: лучше прожить один день львом.',
  lambda t: [t.fort('Венеция', 2), t.timed(210, 'army_core_defence_factor = 0.20; max_dig_in_factor = 0.15'), ws(.05)], 'fortify_city', 'WAR_SUPPORT', [T.holds('Венеция'), AT_WAR])
f('class_of_99', 5, 9, 3, 'diaz|keep_cadorna', '', 'Мальчики девяносто девятого', 'Им восемнадцать лет. Их везут прямо к реке, и они её удержат.',
  lambda t: [mp(100000), t.rifles(5000)], 'allies_build_infantry', 'MANPOWER', [AT_WAR], v=2)
f('allied_divisions', 7, 9, 4, 'diaz|keep_cadorna', '', 'Помощь из Франции', 'Одиннадцать союзных дивизий проходят через Верону. Их пушки остаются итальянским полкам.',
  lambda t: [t.guns(200), t.rifles(5000), t.timed(270, 'army_org_factor = 0.05; army_artillery_attack_factor = 0.05')], 'army_artillery', 'INDUSTRY', [T.tip('Италия воюет на стороне Антанты', f'has_war_with = AUS\nNOT = {{ is_in_faction_with = GER }}')])
f('vittorio_veneto', 4, 10, 4, 'piave_line;class_of_99', '', 'Витторио-Венето', 'Ровно через год после разгрома армия переходит реку в другую сторону.',
  lambda t: [t.timed(180, 'army_attack_factor = 0.10; planning_speed = 0.25; army_speed_factor = 0.15', ('AUS', .15)), ws(.10)], 'major_war', 'WAR_SUPPORT', [AUSTRIA, T.tip('Идёт четвёртый год войны', T.after(37))], v=-5)
f('trieste', 4, 11, 4, 'vittorio_veneto|piave_line', '', 'Триест наш', 'Эсминец «Аудаче» швартуется у мола, который теперь носит его имя.',
  lambda t: [t.note('littoral', 'Триест и Пола становятся национальной территорией, а если монархия распалась, переходят к Италии'), 'hidden_effect = { nd_ita_take_littoral = yes }', stab(.05), ws(.05)], 'demand_territory', 'WAR_SUPPORT',
  [T.tip('Триест под контролем или Австро-Венгрия распалась', any_of(controls('Триест'), AUSTRIA_FELL))], v=-10)
f('london_borders', 3, 12, 5, 'trieste', 'wilson_line', 'Всё, что обещано', 'Соннино кладёт на стол договор 1915 года и требует Далмацию до последнего камня.',
  lambda t: [t.cores('Спалато'), when('controls_state = ' + str(city('Спалато')), t.factory('Спалато', 'industrial_complex')), ws(.05), t.opinion('SER', -50)], 'demand_territory', 'WAR_SUPPORT')
f('wilson_line', 5, 12, 5, 'trieste', 'london_borders', 'Линия Вильсона', 'Биссолати уходит в отставку, чтобы не делать врагом нового соседа. Кабинет неожиданно соглашается с ним.',
  lambda t: [stab(.05), pp(75), t.opinion('SER', 50)], 'neutrality_focus', 'POLITICAL', v=-5)
f('fiume', 4, 13, 5, 'london_borders|wilson_line', '', 'Город Фиуме', 'Поэт на красном «Фиате» ведёт колонну бунтовщиков, и гарнизон открывает ему ворота.',
  lambda t: [t.note('fiume', 'Фиуме становится национальной территорией, а если монархия распалась, переходит к Италии'), 'hidden_effect = { nd_ita_take_fiume = yes }', ws(.05), stab(-.05)], 'territory_or_war', 'WAR_SUPPORT',
  [T.tip('Фиуме под контролем или Австро-Венгрия распалась', any_of(controls('Фиуме'), AUSTRIA_FELL))])
# ---------------------------------------------------------------- economy
f('empty_depots', 15, 0, 5, '', '', 'Наполнить склады', 'Не хватает винтовок, сапог и гаубиц. Генерал Цупелли считает и не верит цифрам.',
  lambda t: [t.remove('libyan_war'), t.rifles(4000)], 'production', 'INDUSTRY')
f('terni_steel', 13, 1, 5, 'empty_depots', '', 'Сталь Терни', 'Водопад Марморе крутит турбины, печи Терни льют стволы.',
  lambda t: [t.factory('Перуджа')], 'construct_mil_factory', 'INDUSTRY', [T.holds('Перуджа')])
f('fiat_ansaldo', 15, 1, 5, 'empty_depots', '', '«Фиат» и «Ансальдо»', 'Турин и Генуя лежат за краем карты, но их грузовики и пушки приходят на фронт.',
  lambda t: [t.factory('Венеция'), t.guns(60)], 'production2', 'INDUSTRY')
f('national_loan', 17, 1, 5, 'empty_depots', '', 'Национальный заём', 'Вдовы несут обручальные кольца, банки несут осторожные расчёты.',
  lambda t: [pp(75), t.lasting('industrial_capacity_factory = 0.03; stability_weekly = -0.0002', WORK)], 'trade', 'INDUSTRY')
f('industrial_mobilisation', 13, 2, 5, 'terni_steel|fiat_ansaldo', '', 'Промышленная мобилизация', 'Генерал Даллолио ставит заводы под военную дисциплину, за прогул теперь отдают под суд.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.08; stability_factor = -0.02', WORK), t.factory('Анкона')], 'construct_mil_factory', 'INDUSTRY', [AT_WAR], v=2)
f('caproni', 15, 2, 5, 'fiat_ansaldo', '', 'Самолёты Капрони', 'Трёхмоторные бомбардировщики летают через Альпы на Лайбах. Пилоты курят прямо в открытой кабине.',
  lambda t: [t.tech('light_air', 2), 'air_experience = 15'], 'build_airforce', 'RESEARCH')
f('english_coal', 17, 2, 5, 'national_loan', '', 'Английский уголь', 'Своего угля в стране почти нет. Каждый пароход из Кардиффа стоит как маленький дворец.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.05; consumer_goods_factor = 0.01', WORK), t.trains(20)], 'trade', 'INDUSTRY', [T.tip('Италия в союзе с Россией', 'is_in_faction_with = SOV')])
f('women_at_work', 13, 3, 5, 'industrial_mobilisation', '', 'Женщины у станков', 'Двести тысяч женщин точат снаряды и водят трамваи.',
  lambda t: [mp(50000), t.lasting('production_factory_max_efficiency_factor = 0.03', WORK)], 'allies_build_infantry', 'MANPOWER', [AT_WAR])
f('heavy_guns', 15, 3, 5, 'industrial_mobilisation|caproni', '', 'Тяжёлые батареи', 'Гаубицы снимают с крепостей и береговых фортов и тащат на Карст быками.',
  lambda t: [t.tech('artillery', 2), t.guns(150)], 'army_artillery', 'RESEARCH')
f('bread_cards', 17, 3, 5, 'national_loan', 'free_prices', 'Хлебные карточки', 'Порцию горожанина урезают, рабочему и солдату оставляют больше.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03; stability_factor = -0.02', WORK)], 'consumer_goods', 'STABILITY', [AT_WAR], v=-6)
f('free_prices', 19, 3, 5, 'national_loan', 'bread_cards', 'Вольные цены', 'Министры боятся обидеть землевладельцев больше, чем рабочих.',
  lambda t: [pp(75), t.lasting('political_power_factor = 0.05; consumer_goods_factor = 0.02', WORK)], 'trade', 'POLITICAL', [AT_WAR], v=3)
f('mountain_roads', 13, 4, 5, 'women_at_work', '', 'Дороги в камне', 'Подвесные канатки, серпантины и туннели. На Пасубио к передовой ведут пятьдесят две галереи.',
  lambda t: [t.trains(20), t.lasting('supply_consumption_factor = -0.05; winter_attrition_factor = -0.05', WORK)], 'construct_infrastructure', 'INDUSTRY', [AT_WAR])
f('american_credit', 16, 4, 5, 'heavy_guns;bread_cards|free_prices', '', 'Американские кредиты', 'Ла Гуардия произносит речи с балконов на плохом итальянском, и ему верят.',
  lambda t: [t.factory('Венеция'), t.factory('Пескара', 'industrial_complex'), t.rifles(4000)], 'construct_civ_factory', 'INDUSTRY', [T.tip('Италия в союзе с Россией или воюет с Австро-Венгрией', any_of('is_in_faction_with = SOV', 'has_war_with = AUS')), T.tip('Идёт третий год войны', T.after(25))], v=-3)
# ---------------------------------------------------------------- politics
f('sacred_egoism', 27, 0, 3, '', '', 'Священный эгоизм', 'Саландра просит чиновников забыть все чувства, кроме одного.',
  lambda t: [pp(75), ws(.05)], 'political_pressure', 'POLITICAL')
f('radiant_days', 25, 1, 3, 'sacred_egoism', 'giolitti_cards', 'Лучезарный май', 'Д’Аннунцио говорит с балкона о римлянах, и римляне идут бить окна парламента.',
  lambda t: [t.remove('divided'), ws(.15), stab(-.05)], 'propaganda', 'WAR_SUPPORT', [T.tip('Европа воюет седьмой месяц', T.clock(7))], v=3)
f('giolitti_cards', 29, 1, 3, 'sacred_egoism', 'radiant_days', 'Триста визитных карточек', 'Триста депутатов оставили их в прихожей Джолитти. Это и есть большинство.',
  lambda t: [t.remove('divided'), stab(.10), ws(-.10), t.note('neutral_vote', 'Италия с большей вероятностью сохранит нейтралитет')], 'national_unity', 'STABILITY', [T.tip('Европа воюет седьмой месяц', T.clock(7))], v=-5)
f('censorship', 24, 2, 4, 'radiant_days|giolitti_cards', '', 'Чрезвычайные полномочия', 'Правительство управляет декретами, письма с фронта читает цензор.',
  lambda t: [t.lasting('political_power_factor = 0.10; drift_defence_factor = 0.20; stability_factor = -0.02')], 'political_pressure', 'POLITICAL', [AT_WAR], v=2)
f('catholics', 27, 2, 4, 'radiant_days|giolitti_cards', '', 'Католики в правительстве', 'Папа называет войну бесполезной бойней, а депутат Меда соглашается стать министром.',
  lambda t: [stab(.05), t.lasting('stability_factor = 0.03')], 'national_unity', 'STABILITY', v=-2)
f('neither_support', 30, 2, 4, 'radiant_days|giolitti_cards', '', 'Ни поддержки, ни саботажа', 'Формула социалиста Ладзари устроила всех: никто не понял, что она значит.',
  lambda t: [pop('democratic', .05), pp(-25), stab(.03)], 'neutrality_focus', 'STABILITY', v=-4)
f('boselli', 26, 3, 4, 'censorship|catholics|neither_support', '', 'Кабинет Бозелли', 'Председателю семьдесят восемь лет, и в его правительстве есть все, кроме единства.',
  lambda t: [stab(.05), pp(50)], 'national_unity', 'STABILITY', [AT_WAR, T.tip('Идёт десятый месяц войны', T.after(10))], v=-3)
f('battisti', 30, 3, 4, 'catholics|neither_support', '', 'Чезаре Баттисти', 'Депутат из Трента воевал в итальянской форме. Австрийский палач сфотографировался с казнённым, и снимок обошёл всю Италию.',
  lambda t: [ws(.05), t.lasting('war_support_factor = 0.05; conscription_factor = 0.02', MEN)], 'propaganda', 'WAR_SUPPORT', [AUSTRIA, T.tip('Идёт второй год войны', T.after(13))], v=-2)
f('machine_guns', 24, 4, 3, 'boselli', 'flour_for_turin', 'Броневики на улицах Турина', 'К вечеру пятого дня в городе тихо. Мёртвых считают шёпотом.',
  lambda t: [pp(50), stab(-.05), t.lasting('drift_defence_factor = 0.15; stability_factor = -0.02')], 'military_sphere', 'POLITICAL', [TURIN], v=4)
f('flour_for_turin', 28, 4, 3, 'boselli', 'machine_guns', 'Муку в Турин', 'Префект требует эшелон муки вместо батальона. Впервые за год он его получает.',
  lambda t: [pp(-50), stab(.05), t.lasting('consumer_goods_factor = 0.01; stability_factor = 0.03', WORK)], 'consumer_goods', 'STABILITY', [TURIN], v=-6)
f('orlando', 26, 5, 4, 'machine_guns|flour_for_turin', '', 'Кабинет Орландо', 'Сопротивляться! Сопротивляться! Сопротивляться! Палата встаёт, даже Турати аплодирует.',
  lambda t: [stab(.05), ws(.10), pp(50)], 'national_unity', 'WAR_SUPPORT', [CAPORETTO], v=-8)
f('trench_newspapers', 24, 6, 4, 'orlando', '', 'Служба «П»', 'Художники и писатели выпускают окопные газеты: меньше слов о Риме, больше о доме и супе.',
  lambda t: [t.lasting('army_morale_factor = 0.05; war_support_factor = 0.05', MEN)], 'propaganda', 'WAR_SUPPORT', v=-5)
f('land_for_veterans', 26, 6, 4, 'orlando', '', 'Земля фронтовикам', 'Каждому солдату страховой полис и обещание участка. Крестьяне запомнят и то и другое.',
  lambda t: [mp(40000), t.lasting('conscription_factor = 0.03; army_core_defence_factor = 0.05', MEN)], 'propaganda', 'MANPOWER', v=-6)
f('oppressed_nations', 28, 6, 4, 'orlando', '', 'Конгресс угнетённых народов', 'Чехи, поляки и хорваты заседают в Риме. На фронт уходят чехословацкие батальоны из бывших пленных.',
  lambda t: [mp(12000), t.note('nations', 'Национальный раздор в Австро-Венгрии растёт на 5'),
             'hidden_effect = { ' + when('AUS = { has_war_with = ITA }', 'AUS = {', 'set_temp_variable = { nd_aus_change = 5 }', 'nd_aus_change_crisis = yes', '}') + ' }'], 'dangerous_deal', 'POLITICAL', [AUSTRIA])
f('victory_parade', 26, 7, 5, 'trench_newspapers|land_for_veterans|oppressed_nations', '', 'Неизвестный солдат', 'Мать из Градиски выбирает один гроб из одиннадцати. Поезд до Рима идёт пять дней, люди стоят на коленях вдоль путей.',
  lambda t: [stab(.10), ws(.05)], 'national_unity', 'STABILITY', [T.tip('Италия больше не воюет с Австро-Венгрией, а Триест под контролем или монархия распалась', lines(none_of('has_war_with = AUS'), any_of(controls('Триест'), AUSTRIA_FELL)))], v=-10)
# ---------------------------------------------------------------- republic
f('provisional_government', 38, 0, 3, '', '', 'Временное правительство', 'Турати не хотел власти в такой день. Власть его не спросила.',
  lambda t: [pp(100), pop('democratic', .10)], 'national_unity', 'POLITICAL', branch=REV, v=-10)
f('minimum_programme', 37, 1, 4, 'provisional_government', 'maximum_programme', 'Программа-минимум', 'Реформы вместо баррикад: выборы, школа, пенсии и контроль над заводами.',
  lambda t: [stab(.10), pop('communism', -.05), t.lasting('political_power_factor = 0.10')], 'national_unity', 'STABILITY', branch=REV)
f('maximum_programme', 41, 1, 4, 'provisional_government', 'minimum_programme', 'Сделать как в России', 'Серрати и Бордига требуют всего и сразу.',
  lambda t: [pop('communism', .30), 'set_politics = { ruling_party = communism elections_allowed = no }', stab(-.05)], 'political_pressure', 'POLITICAL', branch=REV)
f('constituent_assembly', 36, 2, 5, 'minimum_programme', '', 'Учредительное собрание', 'Мечта Мадзини сбылась через полвека после его смерти.',
  lambda t: [t.remove('red_years'), stab(.10), pop('democratic', .15)], 'national_unity', 'POLITICAL', branch=REV, v=-15)
f('land_leagues', 38, 2, 5, 'minimum_programme', '', 'Крестьянские лиги', 'Болота по По осушают кооперативы батраков.',
  lambda t: [mp(30000), t.lasting('consumer_goods_factor = -0.03; stability_factor = 0.03', WORK)], 'consumer_goods', 'STABILITY', branch=REV, v=-5)
f('factory_councils', 40, 2, 5, 'maximum_programme', '', 'Фабричные советы', 'Молодой Грамши пишет передовицы, рабочие «Фиата» выпускают автомобили без хозяев.',
  lambda t: [t.remove('red_years'), t.factory('Венеция', 'industrial_complex'), stab(.05)], 'production', 'INDUSTRY', branch=REV, v=-8)
f('red_guards', 42, 2, 5, 'maximum_programme', '', 'Красная гвардия', 'Бывшие ардити спорят, на чьей они стороне. Половина выбирает красный платок.',
  lambda t: [mp(50000), t.rifles(5000), t.lasting('army_attack_factor = 0.05; army_org_factor = -0.03', MEN)], 'allies_build_infantry', 'MANPOWER', branch=REV)
f('adriatic_brotherhood', 38, 3, 5, 'constituent_assembly|land_leagues', '', 'Братство на Адриатике', 'Республика отказывается от Далмации и просит только справедливой границы.',
  lambda t: [t.opinion('SER AUS', 50), stab(.05), pp(50)], 'neutrality_focus', 'POLITICAL', branch=REV)
f('hands_to_moscow', 41, 3, 5, 'factory_councils|red_guards', '', 'Телеграмма в Москву', 'Два слова: «Мы тоже».',
  lambda t: [t.opinion('SOV', 50), pp(50)], 'dangerous_deal', 'POLITICAL', [T.tip('В России победил Октябрьский переворот', 'SOV = { has_country_flag = nd_rus_october_happened }')], branch=REV)

T.plan = '''neutrality sacred_egoism empty_depots talks_with_london terni_steel talks_with_vienna fiat_ansaldo radiant_days treaty_of_london isonzo industrial_mobilisation cadorna_hammer national_loan
censorship white_war english_coal heavy_guns altipiani boselli catholics gorizia war_on_germany women_at_work caproni bread_cards battisti mountain_roads valona arditi bainsizza machine_guns diaz orlando class_of_99 piave_line
allied_divisions trench_newspapers land_for_veterans oppressed_nations american_credit vittorio_veneto trieste london_borders fiume victory_parade
provisional_government minimum_programme constituent_assembly land_leagues adriatic_brotherhood'''.split()

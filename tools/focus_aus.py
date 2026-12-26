"""Focus tree of Austria-Hungary."""
from focus_lib import *

T = Tree('AUS', 'Австро-Венгрия', 'discord', 'Национальный раздор', True, 25, 14)
T.closed_by = 'nd_aus_collapse'
T.crisis_text = ('Раздор растёт каждый месяц войны, быстрее с четвёртого года и пока Львов в чужих руках. От 45 подразделения теряют стойкость, от 70 начинается дезертирство. '
                 'После трёх лет войны раздор 85 и выше разрушает монархию.')
FALL = T.closed_by

T.idea('ten_languages', 'Армия десяти языков', 'Офицеру полагается говорить на языке своих солдат, но кадровых офицеров выбили за первые месяцы.', 'army_org_factor = -0.05; planning_speed = -0.10', MEN, start=True)
T.idea('dual_monarchy', 'Двуединая монархия', 'Вена и Будапешт согласуют каждую крону и каждый вагон зерна.', 'political_power_factor = -0.15; production_speed_buildings_factor = -0.05', start=True)
T.idea('discord_1', 'Национальные трения', 'Чешские и русинские полки получают от командования одни подозрения.', 'army_morale_factor = -0.05; stability_factor = -0.05')
T.idea('discord_2', 'Распад тыла', 'Депутаты в Праге, Загребе и Кракове говорят о собственных государствах.', 'army_morale_factor = -0.12; army_org_factor = -0.08; stability_factor = -0.15; conscription_factor = -0.05')
T.idea('federation', 'Союз народов', 'У каждого народа есть своё правительство, император связывает их короной.', 'stability_factor = 0.15; army_morale_factor = 0.05; political_power_factor = 0.10')
T.idea('dissolution', 'Распад монархии', 'Полки разъезжаются по домам, каждый в свою страну.', 'stability_factor = -0.25; army_org_factor = -0.30; army_morale_factor = -0.30')
T.two_levels(('discord_1', 45), ('discord_2', 70))
LVOV = none_of(controls('Львов'))
T.monthly = f'''set_temp_variable = {{ nd_aus_change = 1 }}
{when(T.after(38), 'add_to_temp_variable = { nd_aus_change = 1 }')}
{when(LVOV, 'add_to_temp_variable = { nd_aus_change = 1 }')}'''

PASSES = ('Дукла', 'Горлице', 'Унгвар', 'Мукачево')
GALICIA = T.once('galicia_lost', 1, LVOV, 'Львов потерян',
    'Русские войска вошли в столицу Галиции. Армия отходит к Сану и Карпатам, за перевалами открывается венгерская равнина.',
    [('Удержать горы любой ценой', T.change(4), 1)])
FAMINE = T.once('food_crisis', 2, any_of(T.after(17), lines(T.after(8), LVOV)), 'Хлеба не хватает',
    'Галицийское зерно пропало, Венгрия закрыла границу для вывоза муки. В Вене пекут хлеб из кукурузы и коры.',
    [('Нужен один хозяин', stab(-.02), 1)])
JANUARY = T.once('peace_voices', 3, lines('has_country_flag = nd_aus_emperor_dead', T.after(30)), 'Голоса за мир',
    'Россия расшатана, казна пуста, министр Чернин докладывает императору, что ещё одной зимы армия не вынесет.',
    [('Император слушает молча', pp(25), 1)])
DEATH = T.once('emperor_dead', 4, T.after(27), 'Смерть Франца Иосифа',
    'Император, правивший шестьдесят восемь лет, умер за рабочим столом. Трон переходит к двадцатидевятилетнему Карлу.',
    [('Да здравствует император Карл', lines(T.leader('ND_emperor_karl', 'Карл I', 'despotism'), stab(-.05), T.change(3)), 1)], picture='franz_joseph')
T.once('collapse', 5, lines(T.after(37), T.level(85)), 'Распад монархии',
    'Прага, Загреб и Будапешт объявили о независимости в течение одной недели. Император просит перемирия.',
    [('Конец старой Европы', 'nd_aus_dissolve = yes\nnd_aus_leave_war = yes', 1)], picture='emperor_karl')
# separate peace: 30 is shown to Russia, 31 and 32 to Austria-Hungary
T.event(30, 'Письмо из Вены', 'Император Карл через родственников жены предлагает мир на прежних границах отдельно от Берлина.',
        [('Принять мир', 'AUS = { nd_aus_leave_war = yes country_event = { id = nd_aus.31 } }', 60),
         ('Габсбургам нельзя верить', 'AUS = { country_event = { id = nd_aus.32 } }', 40)])
T.event(31, 'Мир для Дуная', 'Монархия вышла из войны. Берлин называет это предательством, на вокзалах Вены обнимаются незнакомые люди.',
        [('Мы спасли то, что осталось', lines(T.change(-25), stab(.10), T.opinion('GER', -50)), 1)])
T.event(32, 'Письмо предано огласке', 'Противник отказал, а письмо императора напечатали газеты. Карлу пришлось оправдываться перед Вильгельмом.',
        [('Позор', lines(pp(-50), T.change(5), T.opinion('GER', -25)), 1)])

T.effects = f'''nd_aus_leave_war = {{
if = {{
limit = {{ is_faction_leader = yes }}
{chr(10).join(f"if = {{ limit = {{ {t} = {{ is_in_faction_with = AUS }} }} {t} = {{ set_faction_leader = yes }} }}" for t in ('TUR', 'BUL'))}
}}
if = {{ limit = {{ is_in_faction = yes }} leave_faction = yes }}
{chr(10).join(f"if = {{ limit = {{ has_war_with = {t} }} white_peace = {t} }}" for t in ('SOV', 'SER', 'MNT', 'ROM', 'ITA'))}
}}
# Bohemia with Moravia and Hungary leave, as after October 1918. The other borders are for later scenarios.
nd_aus_dissolve = {{
{T.remove('ten_languages', 'dual_monarchy', 'federation')}
{T.add('dissolution')}
{chr(10).join(f"{city(n)} = {{ add_core_of = CZE }}" for n in ('Прага', 'Пльзень', 'Будвейс', 'Райхенберг', 'Брюнн', 'Ольмюц', 'Острава'))}
{chr(10).join(f"{city(n)} = {{ add_core_of = HUN }}" for n in ('Будапешт', 'Мишкольц', 'Дебрецен', 'Сегед', 'Пресбург', 'Кашша', 'Жилина', 'Надьварад'))}
release = CZE
release = HUN
set_cosmetic_tag = ND_AUS_REPUBLIC
set_politics = {{ ruling_party = democratic elections_allowed = no }}
}}'''
T.loc |= {'ND_AUS_REPUBLIC': 'Немецкая Австрия', 'ND_AUS_REPUBLIC_DEF': 'Немецкая Австрия', 'ND_AUS_REPUBLIC_ADJ': 'Австрийский',
          'ND_AUS_FEDERATION': 'Союз дунайских народов', 'ND_AUS_FEDERATION_DEF': 'Союз дунайских народов', 'ND_AUS_FEDERATION_ADJ': 'Дунайский'}
T.flags['ND_AUS_REPUBLIC'] = [(200, 16, 46), (255, 255, 255), (200, 16, 46)]
T.flags['ND_AUS_FEDERATION'] = [(20, 20, 20), (255, 210, 0)]
T.decision('concessions', 'Уступки землям', 'Школы, суды и вывески на родном языке.', 60, T.change(-4), 120)

RUSSIA, SERBIA, ITALY, ROMANIA = T.war('SOV', 'Россия'), T.war('SER', 'Сербия'), T.war('ITA', 'Италия'), T.war('ROM', 'Румыния')
WINTER = T.tip('Идёт четвёртый месяц войны', T.after(4))
f = T.focus
# ---------------------------------------------------------------- Russia
f('general_mobilisation', 6, 0, 2, '', '', 'Всеобщая мобилизация', 'Эшелоны, посланные на юг, приходится разворачивать на север.',
  lambda t: [ws(.05), xp(10)], 'allies_build_infantry', 'MANPOWER')
f('second_army_galicia', 4, 1, 3, 'general_mobilisation', 'second_army_serbia', '2-ю армию в Галицию', 'Россия опаснее, Балканы подождут.',
  lambda t: [t.timed(150, 'planning_speed = 0.15', ('SOV', .10))], 'position_armies', 'WAR_SUPPORT', [RUSSIA])
f('second_army_serbia', 8, 1, 3, 'general_mobilisation', 'second_army_galicia', '2-ю армию против Сербии', 'Конрад и Потиорек хотят сначала покончить с Белградом.',
  lambda t: [t.timed(150, 'planning_speed = 0.15', ('SER', .15)), t.opinion('GER', -25)], 'position_armies', 'WAR_SUPPORT', [SERBIA])
f('krasnik', 3, 2, 3, 'second_army_galicia|second_army_serbia', '', 'Между Вислой и Бугом', 'Данкль и Ауффенберг наступают на Люблин и Холм.',
  lambda t: [t.timed(90, 'army_attack_factor = 0.05', ('SOV', .10)), xp(10)], 'major_war', 'WAR_SUPPORT', [RUSSIA, T.holds('Краков', 'Перемышль', 'Ярослав')])
f('polish_legions', 1, 2, 3, 'second_army_galicia|second_army_serbia', '', 'Легионы', 'Польские стрелки Пилсудского и украинские сечевики получают австрийские винтовки.',
  lambda t: [t.note('legions', 'В Кракове собираются три полка легионеров'), 'hidden_effect = { nd_aus_raise_legions = yes }'], 'allies_build_infantry', 'MANPOWER', [T.holds('Краков')], v=-2)
f('hold_przemysl', 3, 3, 3, 'krasnik', 'leave_przemysl', 'Держать Перемышль', 'Крепость на Сане свяжет целую русскую армию.',
  lambda t: [t.fort('Перемышль', 2), t.timed(210, 'army_core_defence_factor = 0.10; max_dig_in_factor = 0.10')], 'fortify_city', 'WAR_SUPPORT', [T.holds('Перемышль')], v=-2)
f('leave_przemysl', 5, 3, 3, 'krasnik', 'hold_przemysl', 'Вывести гарнизон', 'Сто двадцать тысяч солдат нужнее в поле, чем за стенами.',
  lambda t: [mp(60000), t.timed(150, 'army_speed_factor = 0.10; army_org_factor = 0.05'), t.fort('Дукла')], 'position_armies', 'MANPOWER', v=2,
  ai=none_of(controls('Перемышль')))
f('carpathian_winter', 3, 4, 3, 'hold_przemysl|leave_przemysl', 'pass_defence', 'Карпатская зима', 'Конрад трижды пошлёт армию через снег на выручку крепости.',
  lambda t: [t.timed(120, 'attrition = 0.10', ('SOV', .15)), mp(-80000)], 'major_war', 'WAR_SUPPORT', [RUSSIA, GALICIA], v=3)
f('pass_defence', 5, 4, 3, 'hold_przemysl|leave_przemysl', 'carpathian_winter', 'Оборона перевалов', 'Венгрию спасут окопы на гребнях, а не атаки.',
  lambda t: [t.fort('Дукла'), t.fort('Унгвар'), t.timed(240, 'army_defence_factor = 0.10; winter_attrition_factor = -0.20')], 'fortify_city', 'WAR_SUPPORT',
  [WINTER, T.holds(*PASSES)], ai=lines(controls('Львов'), T.after(5)))
f('may_offensive', 4, 5, 3, 'carpathian_winter|pass_defence', '', 'Вместе с Макензеном', '4-я армия эрцгерцога Иосифа Фердинанда идёт в прорыв у Тарнова.',
  lambda t: [t.timed(150, 'army_artillery_attack_factor = 0.10; planning_speed = 0.10', ('SOV', .15)), t.opinion('GER', 25)], 'major_war', 'WAR_SUPPORT', [RUSSIA])
f('black_yellow_offensive', 3, 6, 3, 'may_offensive', 'joint_command', 'Чёрно-жёлтое наступление', 'Конрад хочет взять Ровно без германской помощи.',
  lambda t: [t.timed(120, 'planning_speed = 0.15; army_org_factor = -0.03', ('SOV', .15)), ws(.03)], 'major_war', 'WAR_SUPPORT', [RUSSIA, T.holds('Львов')], v=2)
f('joint_command', 5, 6, 3, 'may_offensive', 'black_yellow_offensive', 'Единое командование', 'Германские офицеры получают право приказывать австрийским армиям.',
  lambda t: [t.remove('ten_languages'), t.lasting('planning_speed = 0.10; political_power_factor = -0.10')], 'military_sphere', 'POLITICAL',
  [T.tip('Германия наш союзник', 'is_in_faction_with = GER')], v=2, ai=lines(LVOV, T.after(14)))
f('volhynia_line', 4, 7, 5, 'black_yellow_offensive|joint_command', '', 'Позиции на Волыни', 'Бетон, проволока и три линии окопов должны остановить любой прорыв.',
  lambda t: [t.timed(365, 'army_defence_factor = 0.05; max_dig_in_factor = 0.15'), t.fort('Львов'), xp(15)], 'fortify_city', 'WAR_SUPPORT')
# ---------------------------------------------------------------- the south
f('punitive_expedition', 9, 2, 3, 'second_army_galicia|second_army_serbia', '', 'Карательный поход', 'Потиорек обещает бросить Белград к ногам императора.',
  lambda t: [t.timed(150, 'attrition = 0.05', ('SER', .15))], 'territory_or_war', 'WAR_SUPPORT', [SERBIA], v=1)
f('fourth_invasion', 8, 4, 3, 'punitive_expedition', '', 'Покончить с Сербией', 'Макензен переправится через Дунай, болгары перережут дорогу на Салоники.',
  lambda t: [t.timed(150, 'planning_speed = 0.20', ('SER', .20))], 'major_war', 'WAR_SUPPORT',
  [SERBIA, T.tip('Болгария воюет с Сербией или идёт второй год войны', any_of('BUL = { has_war_with = SER }', T.after(13)))])
f('serbian_government', 8, 5, 5, 'fourth_invasion', '', 'Генерал-губернаторство в Белграде', 'Военная администрация берёт железную дорогу, медь и хлеб.',
  lambda t: [t.lasting('consumer_goods_factor = -0.02; supply_consumption_factor = -0.03', WORK)], 'consumer_goods', 'INDUSTRY',
  [T.tip('Сербия не удерживает Белград', 'NOT = { SER = { ' + controls('Белград') + ' } }')], v=-3)
f('isonzo_line', 11, 3, 3, 'second_army_galicia|second_army_serbia', '', 'Линия Изонцо', 'Бороевич клянётся не отдать ни метра камня над рекой.',
  lambda t: [t.fort('Триест', 2), t.fort('Лайбах'), t.lasting('army_core_defence_factor = 0.05')], 'fortify_city', 'WAR_SUPPORT', [ITALY, T.holds('Триест', 'Лайбах')], v=-4)
f('alpine_troops', 11, 4, 5, 'isonzo_line', '', 'Горные войска', 'Тирольские стрелки и альпийские роты воюют на высоте трёх тысяч метров.',
  lambda t: [t.tech('mountaineers_tech'), xp(15)], 'special_forces', 'RESEARCH')
f('spring_offensive', 10, 5, 3, 'alpine_troops', 'mountain_wall', 'Наказать Италию', 'Конрад снимает дивизии с русского фронта ради удара по бывшему союзнику.',
  lambda t: [t.timed(120, 'planning_speed = 0.15; attrition = 0.05', ('ITA', .15))], 'territory_or_war', 'WAR_SUPPORT', [ITALY, T.tip('Идёт второй год войны', T.after(18))])
f('mountain_wall', 12, 5, 3, 'alpine_troops', 'spring_offensive', 'Горная стена', 'Войска остаются в Галиции, в Альпах хватит пулемётов.',
  lambda t: [t.timed(365, 'army_defence_factor = 0.10; supply_consumption_factor = -0.05')], 'fortify_city', 'WAR_SUPPORT', [ITALY, T.tip('Идёт второй год войны', T.after(18))])
f('transylvania', 8, 7, 3, 'black_yellow_offensive|joint_command', '', 'Защита Трансильвании', 'Румынские дивизии спускаются с перевалов, у границы стоят одни жандармы.',
  lambda t: [t.fort('Марошвашархей'), t.timed(180, 'army_core_defence_factor = 0.10', ('ROM', .15))], 'position_armies', 'WAR_SUPPORT', [ROMANIA])
f('caporetto', 11, 7, 3, 'spring_offensive|mountain_wall', '', 'Удар у Капоретто', 'Германская 14-я армия поможет опрокинуть фронт одним рывком.',
  lambda t: [t.timed(120, 'breakthrough_factor = 0.10; army_speed_factor = 0.10', ('ITA', .20)), ws(.05)], 'major_war', 'WAR_SUPPORT',
  [ITALY, T.tip('Идёт третий год войны, союз с Германией цел', lines(T.after(30), 'is_in_faction_with = GER'))], v=-5)
# ---------------------------------------------------------------- economy
f('war_service_law', 18, 0, 5, '', '', 'Закон о военных повинностях', 'Заводы переходят под надзор офицеров, рабочие становятся солдатами.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.05; stability_factor = -0.02', WORK), pp(25)], 'production', 'INDUSTRY')
f('skoda_works', 16, 1, 5, 'war_service_law', '', 'Заводы «Шкода»', 'Пльзень делает лучшие осадные мортиры Европы.',
  lambda t: [t.factory('Пльзень', n=2), t.guns(150)], 'construct_mil_factory', 'INDUSTRY', [T.holds('Пльзень')])
f('skoda_mortars', 16, 2, 5, 'skoda_works', '', 'Мортиры калибра 305 мм', 'Тягачи «Даймлер» возят их от Льежа до Ивангорода.',
  lambda t: [t.tech('artillery', 2), t.lasting('army_artillery_attack_factor = 0.05', WORK)], 'army_artillery', 'RESEARCH')
f('steyr_rifles', 18, 1, 5, 'war_service_law', '', 'Оружейный завод в Штейре', 'Четыре тысячи винтовок Манлихера в день.',
  lambda t: [t.factory('Линц'), t.rifles(6000)], 'construct_mil_factory', 'INDUSTRY')
f('csepel', 20, 1, 5, 'war_service_law', '', 'Чепель', 'Манфред Вейс превращает остров под Будапештом в город снарядов.',
  lambda t: [t.factory('Будапешт', n=2)], 'construct_mil_factory', 'INDUSTRY')
f('drohobych_oil', 14, 2, 5, 'war_service_law', '', 'Нефть Дрогобыча', 'Галицийские промыслы питают флот и грузовики двух империй.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.03; supply_consumption_factor = -0.03', WORK), t.factory('Стрый', 'industrial_complex')], 'production2', 'INDUSTRY', [T.holds('Стрый')])
f('food_office', 18, 3, 5, 'steyr_rifles|csepel', 'hungarian_grain', 'Управление продовольствия', 'Вена распределяет муку, Будапешт протестует.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03; political_power_factor = -0.05', WORK)], 'consumer_goods', 'STABILITY', [FAMINE], v=-3)
f('hungarian_grain', 20, 3, 5, 'steyr_rifles|csepel', 'food_office', 'Хлеб за уступки', 'Венгрия откроет амбары, если получит собственную армию.',
  lambda t: [pp(-50), stab(.03), t.lasting('consumer_goods_factor = -0.02; army_org_factor = -0.02', WORK)], 'trade', 'STABILITY', [FAMINE], v=-1)
f('galician_railways', 16, 3, 5, 'drohobych_oil|skoda_mortars', '', 'Карпатские дороги', 'Вторая колея через перевалы нужна армии больше новых корпусов.',
  lambda t: [t.trains(30), t.lasting('production_speed_rail_way_factor = 0.15; supply_consumption_factor = -0.05', WORK)], 'construct_infrastructure', 'INDUSTRY')
f('german_credit', 18, 4, 5, 'food_office|hungarian_grain', '', 'Германский кредит', 'Берлин платит за войну союзника и просит взамен послушания.',
  lambda t: [t.rifles(8000), t.guns(150), t.lasting('industrial_capacity_factory = 0.05; political_power_factor = -0.05', WORK)], 'trade', 'INDUSTRY', [T.tip('Германия наш союзник', 'is_in_faction_with = GER')])
f('standard_battalion', 16, 5, 5, 'galician_railways', '', 'Новая организация полка', 'Штраусенбург даёт пехоте миномёты, штурмовые взводы и лёгкие пулемёты.',
  lambda t: [t.tech('infantry_weapons'), t.lasting('army_attack_factor = 0.03; training_time_army_factor = -0.10', MEN), xp(15)], 'special_forces', 'ARMY_XP')
# ---------------------------------------------------------------- politics
f('emperors_manifesto', 29, 0, 3, '', '', '«Моим народам»', 'Манифест императора напечатан на одиннадцати языках.',
  lambda t: [stab(.05), ws(.05)], 'propaganda', 'STABILITY', v=-3)
f('rule_by_decree', 27, 1, 5, 'emperors_manifesto', 'recall_reichsrat', 'Править указами', 'Граф Штюргк не собирает рейхсрат и держит цензуру.',
  lambda t: [pp(100), t.lasting('drift_defence_factor = 0.20; stability_factor = -0.03')], 'political_pressure', 'POLITICAL', v=3)
f('recall_reichsrat', 31, 1, 5, 'emperors_manifesto', 'rule_by_decree', 'Созвать рейхсрат', 'Пусть народы спорят в парламенте, а не в окопах.',
  lambda t: [pop('democratic', .08), pp(-50), t.lasting('democratic_drift = 0.02')], 'national_unity', 'POLITICAL', v=-6)
f('tisza', 25, 2, 5, 'rule_by_decree|recall_reichsrat', '', 'Соглашение с Тисой', 'Венгерский премьер обещает верность в обмен на неизменные границы королевства.',
  lambda t: [stab(.04), t.lasting('conscription_factor = 0.02', MEN)], 'dangerous_deal', 'STABILITY', v=1)
f('landsturm', 27, 2, 5, 'rule_by_decree|recall_reichsrat', '', 'Призыв ландштурма', 'В строй идут пятидесятилетние и вчерашние школьники.',
  lambda t: [mp(150000), t.lasting('conscription_factor = 0.03; stability_factor = -0.02', MEN)], 'allies_build_infantry', 'MANPOWER', v=2)
f('suspect_regiments', 29, 2, 5, 'rule_by_decree|recall_reichsrat', 'national_regiments', 'Трибуналы', 'Военные суды ищут измену в Праге и Лемберге.',
  lambda t: [t.lasting('army_org_factor = 0.04; stability_factor = -0.04'), cp(15)], 'military_sphere', 'POLITICAL', v=4)
f('national_regiments', 31, 2, 5, 'rule_by_decree|recall_reichsrat', 'suspect_regiments', 'Полки со своим языком', 'Унтер-офицеров учат командовать по-чешски, по-польски и по-хорватски.',
  lambda t: [t.lasting('army_morale_factor = 0.05', MEN), t.remove('ten_languages')], 'national_unity', 'ARMY_XP', v=-3)
f('emperor_karl', 29, 4, 3, 'suspect_regiments|national_regiments', '', 'Император Карл', 'Молодой монарх отменяет порку и принимает командование.',
  lambda t: [stab(.05), t.lasting('army_morale_factor = 0.04; political_power_factor = 0.05')], 'national_unity', 'POLITICAL', [DEATH], v=-3)
f('amnesty', 27, 5, 5, 'emperor_karl', '', 'Амнистия', 'Чешские депутаты выходят из тюрем, офицеры в ярости.',
  lambda t: [stab(.03), pp(-25), t.lasting('army_org_factor = -0.02')], 'propaganda', 'STABILITY', v=-5)
f('loyal_ally', 29, 5, 5, 'emperor_karl', 'sixtus_mission', 'Верность союзу', 'В Спа императоры договариваются о едином хозяйстве и едином штабе.',
  lambda t: [ws(.05), t.opinion('GER', 25), t.lasting('industrial_capacity_factory = 0.04; political_power_factor = -0.05', WORK)], 'position_armies', 'WAR_SUPPORT', [JANUARY], v=3)
f('sixtus_mission', 31, 5, 5, 'emperor_karl', 'loyal_ally', 'Миссия Сикста', 'Брат императрицы везёт в Париж письмо о мире.',
  lambda t: [pp(50), t.lasting('stability_factor = 0.03')], 'dangerous_deal', 'POLITICAL', [JANUARY], v=-3)
f('separate_peace', 32, 6, 5, 'sixtus_mission', '', 'Мир без Берлина', 'Вена предлагает врагам прежние границы и выход из союза.',
  lambda t: [t.note('peace_offer', 'Россия получает предложение мира. При согласии страна выходит из союза и из всех войн'), 'hidden_effect = { SOV = { country_event = { id = nd_aus.30 } } }'],
  'neutrality_focus', 'POLITICAL', [RUSSIA])
f('peoples_manifesto', 28, 7, 7, 'amnesty', 'trialism centralism', 'Федерация народов', 'Австрия становится союзом государств, у каждого народа свой совет.',
  lambda t: [t.remove('dual_monarchy'), 'add_ideas = ND_AUS_federation', 'set_cosmetic_tag = ND_AUS_FEDERATION', pop('democratic', .10)], 'national_unity', 'POLITICAL',
  [T.tip('Национальный раздор ниже 80', f'check_variable = {{ {T.var} < 80 }}')], v=-20)
f('trialism', 30, 7, 7, 'loyal_ally|sixtus_mission', 'peoples_manifesto centralism', 'Третья корона', 'Загреб становится равным Вене и Будапешту.',
  lambda t: [t.lasting('conscription_factor = 0.03; stability_factor = 0.05'), t.factory('Загреб', 'industrial_complex')], 'national_unity', 'POLITICAL', [T.holds('Загреб'), T.holds('Сараево')], v=-12)
f('centralism', 26, 7, 7, 'amnesty', 'peoples_manifesto trialism', 'Немецкий курс', 'Чиновники возвращают один язык и одну волю.',
  lambda t: [t.lasting('political_power_factor = 0.15; army_org_factor = 0.03; stability_factor = -0.05')], 'political_pressure', 'POLITICAL', v=8)
f('monarchy_endures', 29, 8, 5, 'peoples_manifesto|trialism|centralism', '', 'Австрия будет стоять вечно', 'Старая шутка о стране, которая всегда выживает, снова оказалась правдой.',
  lambda t: [stab(.10), ws(.05), pp(100)], 'national_unity', 'STABILITY', [T.tip('Идёт четвёртый год войны', T.after(40))], v=-10)
# ---------------------------------------------------------------- after the collapse
f('german_austria', 37, 0, 3, '', '', 'Немецкая Австрия', 'Национальное собрание в Вене остаётся с шестью миллионами граждан и без угля.',
  lambda t: [pp(100), pop('democratic', .20)], 'national_unity', 'POLITICAL', branch=FALL, v=-20)
f('volkswehr', 36, 1, 5, 'german_austria', '', 'Народная оборона', 'Новая армия удерживает Каринтию и заводы Штейра.',
  lambda t: [mp(30000), t.remove('dissolution'), t.lasting('army_core_defence_factor = 0.10', MEN)], 'allies_build_infantry', 'MANPOWER', branch=FALL)
f('red_vienna', 38, 1, 5, 'german_austria', '', 'Красная Вена', 'Городской совет строит дома, бани и библиотеки.',
  lambda t: [stab(.10), t.lasting('production_speed_buildings_factor = 0.10', WORK)], 'construct_civ_factory', 'STABILITY', branch=FALL)

T.effects += f'''
nd_aus_raise_legions = {{
if = {{
limit = {{ {controls('Краков')} }}
{city('Краков')} = {{
''' + '\n'.join(f'create_unit = {{ division = "name = \\"{n}. Regiment der Polnischen Legion\\" division_template = \\"Landwehr-Honved-Regiment\\" start_experience_factor = 0.2 start_equipment_factor = 1" owner = AUS count = 1 }}' for n in (1, 2, 3)) + '''
}
}
}'''
T.plan = '''general_mobilisation second_army_galicia krasnik hold_przemysl polish_legions punitive_expedition carpathian_winter emperors_manifesto may_offensive war_service_law isonzo_line
black_yellow_offensive fourth_invasion serbian_government rule_by_decree skoda_works landsturm steyr_rifles alpine_troops spring_offensive transylvania volhynia_line csepel suspect_regiments
skoda_mortars food_office tisza galician_railways emperor_karl amnesty loyal_ally caporetto german_credit drohobych_oil standard_battalion german_austria volkswehr red_vienna'''.split()

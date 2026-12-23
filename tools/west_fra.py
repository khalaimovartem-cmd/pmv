"""Focus tree of France, Western Front."""
from focus_lib import *

T = Tree('FRA', 'Французская республика', 'weariness', 'Усталость страны', True, 5, 12)
T.closed_by = 'nd_fra_armistice'
T.crisis_text = ('Усталость растёт каждый месяц войны, со второго года быстрее, с третьего ещё быстрее, а потеря Парижа удваивает её. От 45 начинается ропот, '
                 'от 70 страна на грани. На четвёртом году войны при усталости 88 и выше кабинет запросит мира.')

# ---- national spirits
T.idea('offensive_spirit', 'Наступление любой ценой', 'Полковник Гранмезон учит, что победу приносит порыв. Красные штаны видно за версту, гаубиц почти нет.',
       'army_attack_factor = 0.05; planning_speed = 0.10; army_defence_factor = -0.10; army_artillery_attack_factor = -0.05', MEN, start=True)
T.idea('seventy_five', 'Семидесятипятка', 'Пушка образца 1897 года делает пятнадцать прицельных выстрелов в минуту, и ни у кого нет ничего похожего.',
       'army_artillery_attack_factor = 0.10; army_artillery_defence_factor = 0.10', WORK, start=True)
T.idea('interior_lines', 'Поезда Жоффра', 'Железные дороги сходятся в Париже. Штаб перебрасывает корпуса с фланга на фланг быстрее, чем противник идёт пешком.',
       'supply_consumption_factor = -0.05; army_org_regain = 0.05', WORK, start=True)
T.idea('murmur', 'Ропот', 'В письмах с фронта ругают штабы, в очередях ругают перекупщиков.', 'stability_factor = -0.05; army_morale_factor = -0.05')
T.idea('exhausted', 'Обескровленная страна', 'В деревнях нет мужчин от двадцати до сорока. Каждое новое наступление встречают молчанием.',
       'stability_factor = -0.12; war_support_factor = -0.10; conscription_factor = -0.10; army_morale_factor = -0.08', MEN)
T.idea('mutiny', 'Мятежи', 'Полки держат окопы, но в атаку не идут. На станциях поют «Интернационал».', 'army_attack_factor = -0.30; army_org_factor = -0.10; stability_factor = -0.05', MEN)
T.idea('steel_helmet', 'Небесно-голубая шинель', 'Красные штаны ушли в музей, солдат получил стальную каску Адриана.', 'army_defence_factor = 0.10; army_attack_factor = 0.03', MEN)
T.two_levels(('murmur', 45), ('exhausted', 70))
PARIS = none_of(controls('Париж'))
T.monthly = f'''set_temp_variable = {{ nd_fra_change = 1 }}
{when(T.after(13), 'add_to_temp_variable = { nd_fra_change = 1 }')}
{when(T.after(43), 'add_to_temp_variable = { nd_fra_change = 1 }')}
{when(PARIS, 'add_to_temp_variable = { nd_fra_change = 2 }')}'''

# ---- events that open focuses
NORTH = ('Шарлевиль-Мезьер', 'Мобёж', 'Лонгви', 'Валансьен', 'Лилль', 'Седан')
GATES = ('Реймс', 'Суассон', 'Лан', 'Компьень', 'Мо', 'Шато-Тьерри', 'Сен-Кантен')
lost_any = lambda names: any_of(*(none_of(controls(n)) for n in names))
FRONTIERS = T.once('frontiers', 1, any_of(T.after(1), lost_any(NORTH)), 'Пограничное сражение',
    'За неделю в Арденнах, под Шарлеруа и Моранжем армия потеряла больше людей, чем за любую другую неделю своей истории. План XVII мёртв, германские корпуса идут через Бельгию.',
    [('Жоффр не теряет аппетита', ws(-.03), 1)], picture='charleroi')
THREAT = T.once('paris_threat', 2, any_of(T.after(2), lost_any(GATES)), 'Враг на дороге к Парижу',
    'Уланов видели в нескольких часах езды от столицы. Поезда на Бордо берут штурмом, военный губернатор Галлиени обещает защищать город до конца.',
    [('Париж будет драться', ws(.05), 1)], picture='senlis')
SHELLS = T.once('shells', 3, T.after(3), 'Снарядный голод',
    'Промышленность даёт десять тысяч снарядов в день, а пушки просят сто тысяч. Заводы стоят: их рабочие сидят в окопах.',
    [('Собрать промышленников', pp(25), 1)], picture='marne_shells')
VERDUN = T.once('verdun', 4, any_of(T.after(18), none_of(controls('Верден'))), 'Верден',
    'Противник собрал против старой крепости больше тысячи орудий. Штабисты готовы оставить правый берег Мааса, премьер-министр будит Жоффра среди ночи.',
    [('Держаться на правом берегу', T.change(3), 1)], picture='verdun_ruins')
COMMAND = T.once('command', 5, T.after(27), 'Жоффр теряет доверие',
    'Два года победа была обещана к следующему лету. Депутаты требуют генерала, который знает новый способ воевать.',
    [('Маршальский жезл и почётная отставка', pp(-15), 1)], picture='somme_ruins')
MUTINY = T.once('mutinies', 6, any_of(T.after(33), lines(T.after(24), T.level(65))), 'Армия отказывается наступать',
    'Дивизия за дивизией не выходит из окопов. Солдаты не хотят сдаваться, они хотят отпуска, горячего супа и генералов, которые считают убитых. Германская разведка ни о чём не знает.',
    [('Об этом никто не должен узнать', 'add_ideas = ND_FRA_mutiny\n' + T.change(4), 1)], picture='french_march')
TIGER = T.once('tiger', 7, any_of(T.after(38), lines(T.after(30), T.level(75))), 'Кабинет без большинства',
    'Третье правительство за год пало. Пуанкаре должен выбрать: Кайо, который ищет мира, или старик Клемансо, которого он терпеть не может.',
    [('Вызвать обоих', '', 1)])
T.once('armistice', 8, lines(T.after(37), T.level(88)), 'Страна просит мира',
    'Забастовки остановили железные дороги, полки идут на Париж. Новый кабинет предлагает Берлину переговоры на любых условиях, которые можно подписать.',
    [('Подписать перемирие', 'nd_west_france_peace = yes', 90), ('Скорее умереть', lines(T.change(-10), stab(-.10)), 10)], picture='senlis')
T.event(30, 'Швейцарский посредник', 'Берлин ответил через Берн: мир возможен, если Франция навсегда откажется от Эльзаса и Лотарингии.',
        [('Подписать', 'nd_west_france_peace = yes', 60), ('Разорвать переговоры', ws(.05), 40)])
T.decision('leave', 'Дополнительные отпуска', 'Семь дней дома каждые четыре месяца. Окопы на это время редеют.', 60, lines(T.change(-4), mp(-15000)), 120)

ALSACE = ('Мец', 'Страсбург', 'Тионвиль', 'Айанж', 'Больхен', 'Морханж', 'Шато-Сален', 'Саарбург', 'Сааргемюнд', 'Бич', 'Цаберн', 'Хагенау', 'Вайсенбург', 'Мольсхайм',
          'Шлеттштадт', 'Кольмар', 'Мюнстер-в-Эльзасе', 'Гебвайлер', 'Тан', 'Мюлуз', 'Альткирх', 'Ной-Брайзах')
GER = T.war('GER', 'Германия')
f = T.focus
# ---------------------------------------------------------------- war
f('mobilisation', 5, 0, 2, '', '', 'Всеобщая мобилизация', 'Белые листы расклеены на каждой мэрии. За две недели поезда должны перевезти полтора миллиона человек.',
  lambda t: [ws(.05), mp(40000)], 'allies_build_infantry', 'MANPOWER')
f('plan_xvii', 3, 1, 2, 'mobilisation', 'guard_the_sambre', 'План XVII', 'Две армии идут в Лотарингию, ещё две через Арденны. О Бельгии подумают потом.',
  lambda t: [t.timed(45, 'planning_speed = 0.25; army_speed_factor = 0.10', ('GER', .10)), xp(10)], 'major_war', 'WAR_SUPPORT')
f('guard_the_sambre', 7, 1, 2, 'mobilisation', 'plan_xvii', 'Послушать Ланрезака', 'Командующий 5-й армией уверен, что главный удар пойдёт через Бельгию. Корпуса поворачивают на Самбру.',
  lambda t: [t.timed(75, 'army_defence_factor = 0.10; max_dig_in_factor = 0.15'), t.fort('Мобёж'), pp(-25)], 'position_armies', 'WAR_SUPPORT')
f('alsace', 1, 2, 3, 'plan_xvii', '', 'Знамёна в Эльзасе', 'Генерал Бонно выбивает пограничные столбы 1871 года. Кажется, что реванш уже начался.',
  lambda t: [ws(.05), t.claims('Мюлуз', 'Кольмар', 'Страсбург', 'Мец'), t.timed(60, 'war_support_weekly = 0.002')], 'territory_or_war', 'WAR_SUPPORT', [GER])
f('marne', 4, 2, 2, 'plan_xvii|guard_the_sambre', 'behind_the_seine', 'Приказ № 6', '«Скорее умереть на месте, чем отступить». Все армии от Вердена до Парижа разворачиваются и идут вперёд.',
  lambda t: [t.timed(45, 'army_attack_factor = 0.10; army_org_factor = 0.10; planning_speed = 0.25', ('GER', .15)), cp(20)], 'major_war', 'WAR_SUPPORT', [GER, THREAT], v=-2)
f('behind_the_seine', 7, 2, 2, 'plan_xvii|guard_the_sambre', 'marne', 'Отойти за Сену', 'Жоффр хочет ещё неделю, чтобы собрать армии. Столицу объявят открытым городом.',
  lambda t: [t.timed(90, 'army_defence_factor = 0.15; army_org_regain = 0.10'), ws(-.05), t.fort('Мелён'), t.fort('Провен')], 'fortify_city', 'WAR_SUPPORT', [THREAT],
  v=4, ai=none_of(*map(controls, ('Париж', 'Мо'))))
f('paris_taxis', 9, 2, 1, 'guard_the_sambre|plan_xvii', '', 'Такси Галлиени', 'Шестьсот красных «Рено» везут бригаду к Нантею. Счётчики включены.',
  lambda t: [t.timed(30, 'army_speed_factor = 0.15; supply_consumption_factor = -0.05'), ws(.03), t.fort('Париж')], 'army_motorized', 'WAR_SUPPORT', [THREAT, T.holds('Париж')])
f('race_to_the_sea', 5, 3, 3, 'marne|behind_the_seine', '', 'Бег к морю', 'Фош получает северные армии и пытается обойти фланг, которого через неделю уже нет.',
  lambda t: [t.timed(75, 'army_speed_factor = 0.10; planning_speed = 0.15', ('GER', .05)), t.trains(30)], 'position_armies', 'WAR_SUPPORT', [FRONTIERS])
f('nibbling', 3, 4, 5, 'race_to_the_sea', 'spare_men', 'Я их грызу', 'Шампань, Артуа, Вими. Каждую весну и каждую осень Жоффр бьёт в одну и ту же стену.',
  lambda t: [t.timed(300, 'army_attack_factor = 0.08; army_artillery_attack_factor = 0.05', ('GER', .05)), mp(-20000)], 'major_war', 'WAR_SUPPORT', [GER, T.tip('Идёт пятый месяц войны', T.after(4))], v=4)
f('spare_men', 7, 4, 5, 'race_to_the_sea', 'nibbling', 'Беречь пехоту', 'Полковник Петен повторяет: огонь убивает. Пока нет тяжёлых орудий, армия строит окопы, а не штурмует их.',
  lambda t: [t.lasting('army_defence_factor = 0.05; max_dig_in_factor = 0.10'), ws(-.03), mp(20000)], 'fortify_city', 'WAR_SUPPORT', [T.tip('Идёт пятый месяц войны', T.after(4))], v=-3)
f('horizon_blue', 9, 4, 5, 'race_to_the_sea', '', 'Каска Адриана', 'Интендант Адриан придумал стальную чашку под кепи. Через год каску носят миллионы.',
  lambda t: [t.remove('offensive_spirit'), t.add('steel_helmet')], 'allies_build_infantry', 'WAR_SUPPORT', v=-2)
f('salonika', 1, 4, 5, 'race_to_the_sea', '', 'Восточная армия', 'Саррай отправляется в Салоники. На Западе станет одним трудным генералом меньше.',
  lambda t: [pp(75), mp(-25000), t.lasting('war_support_factor = 0.03')], 'dangerous_deal', 'POLITICAL', [T.tip('Идёт второй год войны', T.after(13))])
f('sacred_way', 5, 5, 3, 'nibbling|spare_men', '', 'Священная дорога', 'Одна узкая дорога из Бар-ле-Дюка кормит крепость. Грузовик проходит каждые четырнадцать секунд.',
  lambda t: [t.timed(270, 'supply_consumption_factor = -0.15; army_core_defence_factor = 0.10'), t.stock('motorized_equipment_1', 200), t.fort('Верден')], 'construct_infrastructure', 'WAR_SUPPORT',
  [VERDUN, T.holds('Бар-ле-Дюк')])
f('noria', 3, 6, 5, 'sacred_way', 'creeping_wall', 'Вертушка Петена', 'Дивизии стоят под Верденом две недели и уходят, пока ещё могут уйти. Через крепость пройдёт вся армия.',
  lambda t: [t.lasting('army_org_regain = 0.10; army_morale_factor = 0.05'), t.timed(180, 'army_core_defence_factor = 0.10')], 'position_armies', 'WAR_SUPPORT', v=-3)
f('creeping_wall', 7, 6, 5, 'sacred_way', 'noria', 'Огневой вал Нивеля', 'Пехота идёт в ста метрах за собственными разрывами. Дуомон отбит за один день.',
  lambda t: [t.tech('artillery'), t.timed(240, 'army_artillery_attack_factor = 0.10; breakthrough_factor = 0.10', ('GER', .05))], 'army_artillery', 'WAR_SUPPORT', v=2)
f('somme', 5, 7, 5, 'noria|creeping_wall', '', 'Вместе на Сомме', 'Верден съел половину дивизий, но Файоль ведёт остальных рядом с британцами и продвигается дальше них.',
  lambda t: [t.timed(150, 'army_artillery_attack_factor = 0.10; planning_speed = 0.10', ('GER', .10)), t.opinion('ENG', 25)], 'major_war', 'WAR_SUPPORT',
  [GER, T.tip('Британия воюет вместе с нами', 'ENG = { has_war_with = GER }')], v=2)
f('nivelle', 3, 8, 3, 'somme', 'wait_for_tanks', 'Сорок восемь часов Нивеля', 'Генерал обещает прорвать фронт на Эне за двое суток. О дате знают даже официанты.',
  lambda t: [t.timed(60, 'army_attack_factor = 0.15; planning_speed = 0.30; army_artillery_attack_factor = 0.10', ('GER', .10)), mp(-60000)], 'major_war', 'WAR_SUPPORT', [GER, COMMAND], v=8)
f('wait_for_tanks', 7, 8, 5, 'somme', 'nivelle', 'Ждать танков и американцев', 'Петен получает армию и отменяет большое наступление. Время работает на союзников.',
  lambda t: [t.lasting('army_core_defence_factor = 0.05; army_morale_factor = 0.05'), t.tech('armor'), ws(-.05)], 'neutrality_focus', 'WAR_SUPPORT', [COMMAND], v=-6)
f('heal_the_army', 3, 9, 5, 'nivelle|wait_for_tanks', 'firing_squads', 'Петен едет в полки', 'За месяц он объехал девяносто дивизий. Отпуска по расписанию, койки в тылу, вино без воды и никаких напрасных атак.',
  lambda t: [t.remove('mutiny'), t.lasting('army_morale_factor = 0.08; army_org_factor = 0.03'), pp(-40)], 'national_unity', 'STABILITY', [MUTINY], v=-8)
f('firing_squads', 7, 9, 3, 'nivelle|wait_for_tanks', 'heal_the_army', 'Расстрелять зачинщиков', 'Три тысячи приговоров. Полки вернутся в атаку, но этого не забудут.',
  lambda t: [t.remove('mutiny'), t.lasting('army_org_factor = 0.05; army_morale_factor = -0.08; stability_factor = -0.04')], 'military_sphere', 'STABILITY', [MUTINY], v=6)
f('foch', 5, 10, 3, 'heal_the_army|firing_squads', '', 'Единое командование', 'В Дуллане союзники наконец отдают все армии одному человеку. Фош говорит: «Я буду драться перед Парижем, в Париже и за Парижем».',
  lambda t: [t.lasting('coordination_bonus = 0.10; planning_speed = 0.10'), cp(30),
             *(f'if = {{ limit = {{ {x} = {{ is_in_faction_with = FRA }} }} {x} = {{ add_timed_idea = {{ idea = ND_FRA_foch_idea days = 365 }} }} }}' for x in ('ENG', 'BEL'))],
  'military_sphere', 'WAR_SUPPORT', [GER, T.tip('Идёт четвёртый год войны', T.after(37))], v=-3)
f('hundred_days', 3, 11, 5, 'foch', '', 'Бить без остановки', 'Удар при Вилле-Котре, удар у Амьена, удар в Аргонне. Резервы противника не успевают к новым прорывам.',
  lambda t: [t.timed(180, 'army_attack_factor = 0.12; army_speed_factor = 0.10; breakthrough_factor = 0.10', ('GER', .10))], 'major_war', 'WAR_SUPPORT', [GER], v=-3)
f('return_of_the_provinces', 7, 11, 5, 'foch', '', 'Стул в Страсбурге', 'Сорок восемь лет статуя Страсбурга на площади Согласия стояла в траурном крепе. Креп сняли.',
  lambda t: [t.cores(*ALSACE), stab(.10), ws(.10)], 'national_unity', 'WAR_SUPPORT', [T.holds('Страсбург'), T.holds('Мец')], v=-12)
# ---------------------------------------------------------------- army of the empire
f('african_army', 12, 1, 3, 'mobilisation', '', 'Армия Африки', 'Зуавы и тюркосы сходят с кораблей в Марселе. Половина не видела снега.',
  lambda t: [mp(40000), t.timed(120, 'army_attack_factor = 0.03')], 'allies_build_infantry', 'MANPOWER')
f('black_force', 11, 2, 5, 'african_army', '', 'Чёрная сила', 'Полковник Манжен десять лет писал, что Сенегал и Судан дадут Франции солдат. Теперь его слушают.',
  lambda t: [mp(60000), t.lasting('conscription_factor = 0.05', MEN), stab(-.02)], 'allies_build_infantry', 'MANPOWER', v=1)
f('class_of_1916', 13, 2, 3, 'african_army', '', 'Призвать год рождения 1896', 'Мальчики получают повестки на год раньше срока.',
  lambda t: [mp(90000), stab(-.02)], 'allies_build_infantry', 'MANPOWER', [T.tip('Идёт восьмой месяц войны', T.after(7))], v=3)
f('foreign_legion', 12, 3, 3, 'black_force|class_of_1916', '', 'Иностранные добровольцы', 'Гарибальдийцы, поляки, чехи и американские студенты учатся ходить в ногу.',
  lambda t: [mp(15000), xp(20), t.opinion('ENG', 10)], 'propaganda', 'MANPOWER')
# ---------------------------------------------------------------- economy
f('arsenals', 18, 0, 3, '', '', 'Арсеналы республики', 'Бурж, Пюто и Сент-Этьен работают день и ночь. Этого мало.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.05', WORK), t.factory('Бурж')], 'construct_mil_factory', 'INDUSTRY')
f('ministry_of_shells', 18, 1, 5, 'arsenals', '', 'Альбер Тома и снаряды', 'Социалист в пенсне раздаёт заказы частным заводам и требует отчёта каждую неделю.',
  lambda t: [t.lasting('industrial_capacity_factory = 0.08; army_artillery_attack_factor = 0.05', WORK), t.factory('Париж')], 'production', 'INDUSTRY', [SHELLS])
f('flying_circus', 14, 1, 5, 'arsenals', '', 'Аисты Гинемера', 'У Франции больше аэропланов и моторов, чем у всех остальных вместе.',
  lambda t: [t.tech('light_air', 2), 'air_experience = 25'], 'build_airforce', 'RESEARCH')
f('citroen', 16, 2, 5, 'ministry_of_shells', '', 'Завод на набережной Жавель', 'Андре Ситроен за шесть недель ставит цеха на месте огородов и обещает десять тысяч снарядов в день.',
  lambda t: [t.factory('Париж', n=2), t.lasting('production_factory_max_efficiency_factor = 0.05', WORK)], 'construct_mil_factory', 'INDUSTRY')
f('recall_workers', 18, 2, 3, 'ministry_of_shells', 'all_to_the_front', 'Токарей домой', 'Полмиллиона мастеров возвращаются из окопов к станкам. Пехота зовёт их окопавшимися в тылу.',
  lambda t: [mp(-50000), t.lasting('industrial_capacity_factory = 0.10; army_morale_factor = -0.02', WORK)], 'production2', 'INDUSTRY')
f('all_to_the_front', 20, 2, 3, 'ministry_of_shells', 'recall_workers', 'Все в окопы', 'Равенство крови: ни один здоровый мужчина не останется в тылу.',
  lambda t: [mp(80000), t.lasting('industrial_capacity_factory = -0.05; war_support_factor = 0.03', MEN)], 'allies_build_infantry', 'MANPOWER')
f('munitionnettes', 19, 3, 5, 'recall_workers|all_to_the_front', '', 'Снарядницы', 'Четыреста тысяч женщин точат снаряды по одиннадцать часов. Им платят вдвое меньше, и они об этом помнят.',
  lambda t: [t.lasting('production_factory_max_efficiency_factor = 0.05; consumer_goods_factor = -0.02', WORK)], 'production2', 'INDUSTRY', v=1)
f('heavy_guns', 16, 3, 5, 'citroen|recall_workers|all_to_the_front', '', 'Шнейдер и 155 миллиметров', 'Крепостные пушки времён Банжа ставят на колёса, пока Ле-Крёзо делает новые.',
  lambda t: [t.tech('artillery', 2), t.guns(300)], 'army_artillery', 'RESEARCH')
f('estienne', 15, 4, 5, 'heavy_guns', '', 'Танковая артиллерия Этьенна', 'Полковник пишет Жоффру: победит тот, кто первым поставит пушку на вездеход.',
  lambda t: [t.tech('armor', 2), xp(15)], 'build_tank', 'RESEARCH', [T.tip('Идёт второй год войны', T.after(13))])
f('renault_ft', 15, 5, 7, 'estienne', '', 'Рой Луи Рено', 'Маленький танк с вращающейся башней стоит как три грузовика. Их построят три тысячи.',
  lambda t: [t.factory('Париж', n=2), t.lasting('army_armor_attack_factor = 0.10; breakthrough_factor = 0.05', WORK)], 'build_tank', 'INDUSTRY', [T.tip('Идёт третий год войны', T.after(25))])
f('national_bread', 19, 5, 5, 'munitionnettes', 'free_prices', 'Национальный хлеб', 'Серая буханка, карточки на сахар, два дня в неделю без мяса.',
  lambda t: [t.lasting('consumer_goods_factor = -0.03; stability_factor = -0.01', WORK)], 'consumer_goods', 'STABILITY', [T.tip('Идёт второй год войны', T.after(13))], v=-5)
f('free_prices', 21, 5, 5, 'munitionnettes', 'national_bread', 'Не трогать цены', 'Крестьяне богатеют впервые за сто лет, города считают сантимы.',
  lambda t: [pp(60), t.lasting('industrial_capacity_factory = 0.03; consumer_goods_factor = 0.02', WORK)], 'trade', 'INDUSTRY', [T.tip('Идёт второй год войны', T.after(13))], v=3)
f('allied_wheat', 18, 6, 5, 'national_bread|free_prices', '', 'Пшеница союзников', 'Клемантель и англичане покупают зерно вместе и делят корабли поровну.',
  lambda t: [t.lasting('consumer_goods_factor = -0.02; supply_consumption_factor = -0.03', WORK), t.opinion('ENG', 15)], 'trade', 'INDUSTRY', v=-4)
# ---------------------------------------------------------------- politics
f('sacred_union', 28, 0, 3, '', '', 'Священное единение', 'Жореса убили тридцать первого июля. У его гроба социалисты и католики клянутся защищать страну вместе.',
  lambda t: [stab(.08), ws(.05)], 'national_unity', 'STABILITY')
f('to_bordeaux', 26, 1, 2, 'sacred_union', 'stay_in_paris', 'Поезд в Бордо', 'Министры уезжают ночью. Парижане поют им «Марсельезу» со словами про вокзал.',
  lambda t: [t.timed(120, 'political_power_factor = 0.10; surrender_limit = 0.10'), ws(-.03), pp(30)], 'position_armies', 'POLITICAL', [THREAT])
f('stay_in_paris', 30, 1, 2, 'sacred_union', 'to_bordeaux', 'Правительство остаётся', 'Пуанкаре отказывается уезжать. Галлиени получает приказ минировать мосты.',
  lambda t: [ws(.08), t.timed(120, 'army_core_defence_factor = 0.05; surrender_limit = -0.10')], 'fortify_city', 'POLITICAL', [THREAT, T.holds('Париж')], v=-2)
f('defence_loan', 27, 2, 5, 'to_bordeaux|stay_in_paris', 'income_tax', 'Заём национальной обороны', 'Франция платит золотом из чулок. Плакат обещает: галльский петух победит.',
  lambda t: [pp(75), t.lasting('industrial_capacity_factory = 0.03; stability_weekly = -0.0002', WORK)], 'trade', 'INDUSTRY')
f('income_tax', 29, 2, 5, 'to_bordeaux|stay_in_paris', 'defence_loan', 'Подоходный налог', 'Кайо добивался его семь лет. Война убедила сенат за одну сессию.',
  lambda t: [pp(-50), t.lasting('consumer_goods_factor = -0.03', WORK), stab(.03)], 'consumer_goods', 'INDUSTRY', v=-3)
f('censorship', 25, 3, 5, 'defence_loan|income_tax', 'secret_sessions', 'Белые столбцы', 'Цензор Анастасия вырезает из газет всё, что может огорчить тыл. «Утка в цепях» выходит с дырками.',
  lambda t: [t.lasting('drift_defence_factor = 0.15; war_support_factor = 0.05; stability_factor = -0.02')], 'political_pressure', 'POLITICAL', v=2)
f('secret_sessions', 31, 3, 5, 'defence_loan|income_tax', 'censorship', 'Закрытые заседания палаты', 'Депутаты ездят в окопы и задают генералам вопросы. Генералы в бешенстве.',
  lambda t: [stab(.04), t.lasting('political_power_factor = 0.05; planning_speed = -0.03')], 'national_unity', 'POLITICAL', v=-3)
f('briand', 28, 4, 5, 'censorship|secret_sessions', '', 'Кабинет Бриана', 'Первый министр умеет говорить так, что в палате на час забывают о войне.',
  lambda t: [pp(80), stab(.03), t.opinion('ENG BEL', 15)], 'national_unity', 'POLITICAL', [T.tip('Идёт второй год войны', T.after(13))], v=-2)
f('clemenceau', 27, 6, 3, 'briand', 'caillaux', 'Тигр', 'Семьдесят шесть лет, кулаки в серых перчатках и одна программа: «Я воюю».',
  lambda t: [t.leader('ND_clemenceau', 'Жорж Клемансо', 'liberalism'), ws(.10), t.lasting('war_support_factor = 0.10; political_power_factor = 0.10; army_morale_factor = 0.05')], 'major_war', 'POLITICAL', [TIGER], v=-6)
f('caillaux', 31, 6, 3, 'briand', 'clemenceau', 'Мир без победы', 'Жозеф Кайо уверен, что победителей в этой войне не будет, а Франция может просто кончиться.',
  lambda t: [stab(.05), ws(-.10), t.lasting('stability_factor = 0.05; army_attack_factor = -0.10')], 'neutrality_focus', 'POLITICAL', [TIGER], v=-10)
f('traitors_on_trial', 25, 7, 3, 'clemenceau', '', 'Суд над пораженцами', 'Боло-паша, Мата Хари, редакторы «Красного колпака». Не все они шпионы, но времени разбираться нет.',
  lambda t: [t.lasting('drift_defence_factor = 0.20; stability_factor = 0.03'), pp(25)], 'political_pressure', 'STABILITY', v=2)
f('tiger_in_trenches', 27, 7, 3, 'clemenceau', '', 'Премьер в окопах', 'Каждую неделю старик в мятой шляпе приезжает на передовую. Однажды солдаты дарят ему пыльный букет, и он велит положить его себе в гроб.',
  lambda t: [ws(.05), cp(25), t.timed(365, 'army_morale_factor = 0.05; army_org_factor = 0.03')], 'propaganda', 'WAR_SUPPORT', v=-5)
f('bread_for_strikers', 29, 7, 3, 'clemenceau|caillaux', '', 'Поднять плату в Сен-Этьене', 'Забастовщиков не отправляют на фронт, с ними садятся за стол.',
  lambda t: [pp(-40), t.lasting('stability_factor = 0.05; consumer_goods_factor = 0.02', WORK)], 'consumer_goods', 'STABILITY', v=-6)
f('letter_to_berne', 32, 7, 3, 'caillaux', '', 'Письмо в Берн', 'Посредник ждёт в швейцарском отеле. Он хочет знать, что будет с Эльзасом.',
  lambda t: [t.note('peace_offer', 'Германия ответит на предложение мира'), 'hidden_effect = { GER = { country_event = { id = nd_ger.30 days = 5 } } }'], 'dangerous_deal', 'POLITICAL', [GER])

T.plan = '''mobilisation plan_xvii sacred_union alsace marne paris_taxis to_bordeaux race_to_the_sea arsenals ministry_of_shells african_army defence_loan nibbling recall_workers citroen
horizon_blue censorship black_force class_of_1916 heavy_guns flying_circus munitionnettes briand sacred_way salonika noria estienne somme national_bread nivelle foreign_legion renault_ft
heal_the_army allied_wheat clemenceau tiger_in_trenches foch traitors_on_trial bread_for_strikers hundred_days return_of_the_provinces'''.split()

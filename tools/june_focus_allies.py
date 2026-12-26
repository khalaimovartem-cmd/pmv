"""The trees of Finland, Romania, Hungary, Italy and Slovakia in june_front. See june_focus.py."""
from june_focus import (TRUCE, Tree, army_xp, air_xp, ask_peace, build, command, cores, forts, fuel, guns_against_planes, holds, holds_any, law, men,
                        navy_xp, pp, resource, soviets_in, stability, war_support)

G, C = 'GFX_goal_generic_', 'GFX_focus_generic_'
WAR = 'has_war_with = SOV'
BERLIN = 'country_exists = GER\nis_in_faction_with = GER'

# ================ Finland
T = Tree('FIN', 'SOV', 8, {'state': 'FIN_lotta_svard', 'army': 'FIN_finnish_army', 'air': 'FIN_finnish_airforce', 'economy': 'FIN_tampella'})
FIN = T
F = T.focus
F('continuation', 5, 0, 2, '', 'GFX_focus_FIN_antagonize_the_soviets', 'WAR_SUPPORT', 'Война-продолжение', 'Continuation War',
  'В Хельсинки говорят, что это не новая война, а конец прежней. Страна хочет назад Выборг и Карельский перешеек.',
  lambda: [war_support(0.05), T.state(war_support_factor=0.05)])
F('scabbard', 3, 1, 3, 'continuation', C + 'soldier_salute', 'POLITICAL', 'Приказ о мече', 'Order of the Scabbard',
  'Маннергейм обещает не вкладывать меч в ножны, пока Восточная Карелия не станет свободной. В правительстве об этом узнают из газет.',
  lambda: [command(20), T.army(army_morale_factor=0.05)], needs=WAR)
F('lotta', 7, 1, 3, 'continuation', C + 'women_in_military', 'MANPOWER', '«Лотта Свярд»', 'Lotta Svärd',
  'Женщины дежурят на вышках, в госпиталях и у полевых кухонь. Солдаты освобождаются для фронта.',
  lambda: [men(15000), T.army(conscription_factor=0.10)])
F('old_border', 2, 2, 3, 'scabbard', G + 'neutrality_focus', 'STABILITY', 'Остановиться на старой границе', 'Stop at the Old Border',
  'Вернуть своё и встать. Социал-демократы за, Лондон доволен, Берлин требует наступать дальше.',
  lambda: [stability(0.10), T.friends('ENG SWE'), T.friends('GER', bad=True), T.army(army_core_defence_factor=0.10)], against='east_karelia', side=True,
  needs=holds('Выборг', 'Сортавала'))
F('east_karelia', 4, 2, 3, 'scabbard', 'GFX_focus_FIN_greater_finland', 'WAR_SUPPORT', 'Поход в Восточную Карелию', 'March into East Karelia',
  'Армия переходит границу 1939 года и идёт к Свири и Онеге. Некоторые солдаты отказываются, их судят.',
  lambda: [stability(-0.03), T.friends('GER'), T.timed(90, army_attack_factor=0.07, army_speed_factor=0.05)], against='old_border', needs=holds_any('Выборг', 'Сортавала'))
F('separate_war', 7, 2, 3, 'lotta', C + 'diplomatic_treaty', 'POLITICAL', 'Отдельная война', 'A Separate War',
  'Договора о союзе с рейхом нет, немцев называют «братьями по оружию». Послу США объясняют разницу.',
  lambda: [pp(50), T.friends('ENG SWE'), T.state(political_power_factor=0.05)])
F('karelia_rule', 4, 3, 4, 'east_karelia', C + 'improve_the_administration', 'POLITICAL', 'Управление Восточной Карелии', 'Ruling East Karelia',
  'Карелам открывают школы, русских жителей держат в лагерях за проволокой. Голод зимой 1942 года убивает тысячи.',
  lambda: T.state(compliance_growth=0.05, resistance_target=0.05), needs=holds('Петрозаводск'))
F('seek_peace', 2, 4, 5, 'scabbard;separate_war', C + 'whispers', 'POLITICAL', 'Искать мира', 'Seek Peace',
  'Паасикиви едет в Москву, президентом становится Маннергейм. С немцами на севере придётся прощаться.',
  ask_peace, against='ryti', needs=[WAR, TRUCE, soviets_in('Котка', 'Лахти', 'Хельсинки', 'Кёнигсберг', 'Варшава')], ai=20)
F('ryti', 4, 4, 3, 'scabbard;separate_war', 'GFX_focus_ROM_a_game_of_politics', 'POLITICAL', 'Соглашение Рюти — Риббентропа', 'Ryti-Ribbentrop Agreement',
  'Президент лично обещает не мириться с Москвой без согласия Берлина. За это идут «Фаустпатроны» и штурмовые орудия.',
  lambda: [T.stock(anti_tank_equipment_1=200, infantry_equipment_1=2000), T.friends('GER'), stability(-0.05)], against='seek_peace', side=True,
  needs=[BERLIN, soviets_in('Выборг', 'Петрозаводск')])
F('karelian_army', 12, 0, 2, '', G + 'position_armies', 'ARMY_XP', 'Карельская армия', 'Army of Karelia',
  'Ударную группу генерала Хейнрикса собирают севернее Ладоги. Она должна выйти к озеру и отрезать перешеек.',
  lambda: [army_xp(15), T.army(max_planning_factor=0.05)])
F('patrols', 10, 1, 3, 'karelian_army', 'GFX_focus_FIN_sissi', 'RESEARCH', 'Дальняя разведка', 'Long-Range Patrols',
  'Четыре отдельных отряда уходят на лыжах за сотню километров в тыл и слушают Мурманскую дорогу.',
  lambda: [T.tech('recon_tech'), T.army(recon_factor=0.10)])
F('motti', 12, 1, 3, 'karelian_army', 'GFX_focus_FIN_motti_tactics', 'ARMY_XP', 'Мотти', 'Motti',
  'Колонну на лесной дороге рубят на куски и дают ей замёрзнуть. Так было в 1939 году, так умеют и теперь.',
  lambda: T.army(army_infantry_attack_factor=0.05, winter_attrition_factor=-0.15))
F('trophies', 14, 1, 3, 'karelian_army', 'GFX_focus_FIN_salvaged_and_retooled', 'INDUSTRY', 'Трофейные пушки', 'Captured Guns',
  'На финских батареях стоят стволы из десятка стран. Половина снарядов тоже трофейная.',
  lambda: [T.stock(artillery_equipment_1=150), T.army(equipment_capture_factor=0.10)])
F('jaegers', 10, 2, 3, 'patrols;motti', 'GFX_focus_FIN_jaeger_movement', 'RESEARCH', 'Егерские батальоны', 'Jaeger Battalions',
  'Велосипеды летом, лыжи зимой. Егеря первыми входят в прорыв и первыми закрывают чужой.',
  lambda: [T.doctrine(), T.army(army_speed_factor=0.05)])
F('vkt', 12, 2, 3, 'motti', C + 'fortify_finland', 'MANPOWER', 'Линия ВКТ', 'VKT Line',
  'Выборг, Купарсаари, Тайпале. Рубеж строят в тылу главной позиции, на случай если она не устоит.',
  lambda: forts('Выборг', 'Сортавала', level=2), needs=holds('Выборг'))
F('lagus', 14, 2, 4, 'trophies', C + 'army_tanks2', 'RESEARCH', 'Танковая дивизия Лагуса', 'Armoured Division of Lagus',
  'Её собрали из трофейных Т-26 и Т-34 и немногих немецких «Штурми».',
  lambda: [T.tech('armor'), T.army(army_armor_attack_factor=0.05, army_armor_defence_factor=0.05)])
F('salpa', 12, 3, 4, 'vkt|jaegers', 'GFX_focus_FIN_northern_defense_front', 'MANPOWER', 'Линия «Салпа»', 'Salpa Line',
  'Три тысячи сооружений в скале и бетоне закрывают юг страны от залива до озёр.',
  lambda: [forts('Котка', 'Коувола', 'Миккели', level=2), T.army(max_dig_in_factor=0.10)])
F('squadron_24', 14, 3, 3, 'lagus', 'GFX_focus_FIN_suomen_ilmavoimat', 'AIR_XP', '24-я эскадрилья', 'Squadron 24',
  'Лётчики на «Брюстерах» ведут счёт десятками. Потом приходят «Мессершмитты», но «Брюстер» помнят с нежностью.',
  lambda: [air_xp(25), T.tech('light_fighter'), T.air(air_ace_generation_chance_factor=0.10, air_attack_factor=0.05)])
F('war_economy', 19, 0, 3, '', C + 'reduce_unneccessary_expenditure', 'INDUSTRY', 'Хозяйство на осадном положении', 'Economy under Siege',
  'Под ружьём каждый шестой житель. Кофе варят из ржи, автомобили топят дровами.',
  lambda: [law('war_economy', 'tot_economic_mobilisation'), T.economy(consumer_goods_factor=-0.02)])
F('mortars', 17, 1, 4, 'war_economy', G + 'construct_mil_factory', 'INDUSTRY', 'Миномёты «Тампелла»', 'Tampella Mortars',
  'Завод в Тампере делает миномёты, которые покупали ещё до войны по всему миру.',
  lambda: [build('arms_factory', Тампере=1), T.tech('artillery')])
F('grain', 21, 1, 2, 'war_economy', C + 'german_trade', 'STABILITY', 'Германское зерно', 'German Grain',
  'Своего хлеба не хватает. Пароходы с рожью приходят из Данцига, и каждый раз Берлин напоминает о цене.',
  lambda: [stability(0.05), T.friends('GER')], needs=BERLIN)
F('suomi_gun', 17, 2, 3, 'mortars', G + 'small_arms', 'RESEARCH', 'Автомат «Суоми»', 'Suomi Submachine Gun',
  'Тяжёлый и дорогой автомат Лахти солдаты не променяют ни на какой другой.',
  lambda: [T.stock(infantry_equipment_1=2500), T.tech('infantry_weapons')])
F('nickel', 19, 2, 3, 'mortars|grain', C + 'mineral_prospecting', 'INDUSTRY', 'Рудник Петсамо', 'Petsamo Mine',
  'Никель хотят все: Берлин, Москва и канадские хозяева рудника.',
  lambda: [resource('Петсамо', 'steel', 6), pp(50)], needs=holds('Петсамо'))
F('power', 21, 2, 4, 'grain', C + 'hydroelectric_energy', 'INDUSTRY', 'Плотины на Оулуйоки', 'Dams on the Oulujoki',
  'Часть станций осталась за линией фронта, новые строят на севере.',
  lambda: [build('industrial_complex', Оулу=1), T.economy(production_speed_buildings_factor=0.05)])
F('state_aircraft', 18, 3, 4, 'suomi_gun;nickel', C + 'aircraft_production', 'INDUSTRY', 'Государственный авиазавод', 'State Aircraft Factory',
  'В Тампере чинят всё, что долетело, и ставят французским истребителям советские моторы. Выходит «Мёрко-Моран».',
  lambda: [T.tech('air_equipment'), T.economy(production_factory_efficiency_gain_factor=0.10, industry_repair_factor=0.10)])

# ================ Romania
T = Tree('ROM', 'SOV', 7, {'state': 'ROM_preserve_greater_romania', 'army': 'ROM_armed_forces', 'air': 'ROM_iar', 'economy': 'ROM_malaxa'})
ROM = T
F = T.focus
F('prut', 4, 0, 2, '', G + 'attack_allies', 'WAR_SUPPORT', '«Приказываю: перейдите Прут!»', 'I Order You: Cross the Prut',
  'Антонеску обращается к солдатам на рассвете 22 июня. Речь идёт о Бессарабии и Буковине, отданных год назад.',
  lambda: [war_support(0.05), T.timed(60, army_attack_factor=0.05, army_morale_factor=0.05)])
F('bessarabia', 2, 1, 3, 'prut', 'GFX_focus_ROM_in_defense_of_greater_romania', 'ANNEXATION', 'Вернуть Бессарабию и Буковину', 'Restore Bessarabia and Bukovina',
  'В Кишинёве снова звонят колокола. Вслед за армией идут погромы, евреев гонят за Днестр.',
  lambda: [cores('ROM', 'Кишинёв', 'Бельцы', 'Измаил', 'Черновицы'), T.state(war_support_factor=0.05)], needs=holds('Кишинёв', 'Черновицы'))
F('conducator', 6, 1, 3, 'prut', 'GFX_focus_rom_royal_dictatorship', 'POLITICAL', 'Кондукэтор', 'Conducător',
  'Антонеску сам себе министр и главнокомандующий. Железную гвардию он разгромил ещё в январе.',
  lambda: [pp(75), T.state(political_power_factor=0.05)])
F('dniester', 1, 2, 3, 'bessarabia', G + 'neutrality_focus', 'STABILITY', 'Остановиться на Днестре', 'Stop at the Dniester',
  'Цель войны достигнута, говорят политики старых партий. За Днестром воевать румынам не за что.',
  lambda: [stability(0.10), T.friends('GER', bad=True), T.army(army_core_defence_factor=0.10)], against='to_the_volga', side=True)
F('to_the_volga', 3, 2, 3, 'bessarabia', G + 'dangerous_deal', 'WAR_SUPPORT', 'За Днестр', 'Beyond the Dniester',
  'Антонеску ведёт армию дальше и надеется получить за это Трансильванию. Впереди Одесса, Крым и Волга.',
  lambda: [stability(-0.03), T.friends('GER'), T.army(army_attack_factor=0.03, supply_consumption_factor=-0.05)], against='dniester')
F('vienna', 6, 2, 3, 'conducator', 'GFX_focus_ROM_the_transylvanian_redoubt', 'POLITICAL', 'Счёт за Трансильванию', 'The Score over Transylvania',
  'Венский арбитраж отдал север края Венгрии. Союзники стоят на одном фронте и держат дивизии друг против друга.',
  lambda: [T.friends('HUN', bad=True), war_support(0.05), men(20000)])
F('transnistria', 3, 3, 4, 'to_the_volga', C + 'improve_the_administration', 'POLITICAL', 'Губернаторство Транснистрия', 'Governorate of Transnistria',
  'Управляют из Одессы, вывозят хлеб и станки. В лагерях за Бугом гибнут десятки тысяч евреев и цыган.',
  lambda: T.economy(local_resources_factor=0.05, consumer_goods_factor=-0.02) + '\n' + T.state(resistance_target=0.05), needs=holds('Одесса'))
F('king', 6, 3, 3, 'vienna', 'GFX_focus_ROM_bulwark_of_monarchism', 'STABILITY', 'Король Михай', 'King Michael',
  'О начале войны двадцатилетний король узнал по радио. Вокруг него тихо собираются генералы и старые политики.',
  lambda: [stability(0.05), T.friends('ENG')])
F('august_23', 5, 4, 5, 'king', 'GFX_focus_ROM_the_palace_coup', 'POLITICAL', '23 августа', '23 August',
  'Антонеску приезжает во дворец на доклад и выходит оттуда под стражей. Король обращается к стране по радио.',
  ask_peace, needs=[WAR, TRUCE, soviets_in('Яссы', 'Бакэу', 'Галац', 'Фокшаны')], ai=20)
F('two_armies', 11, 0, 2, '', G + 'position_armies', 'ARMY_XP', '3-я и 4-я армии', 'Third and Fourth Armies',
  'Одна идёт через Буковину, другая на Одессу. Офицеров не хватает, грузовиков не хватает ещё больше.',
  lambda: [army_xp(15), T.army(max_planning_factor=0.05)])
F('mountain_corps', 9, 1, 3, 'two_armies', 'GFX_focus_ROM_expand_the_vanatore_de_munte', 'RESEARCH', 'Горный корпус', 'Mountain Corps',
  'Горные стрелки Аврамеску дойдут до Крыма и Нальчика. Немцы признают их лучшими у румын.',
  lambda: [T.tech('mountaineers_tech'), T.army(special_forces_attack_factor=0.10)])
F('cavalry', 11, 1, 3, 'two_armies', G + 'cavalry', 'ARMY_XP', 'Кавалерийский корпус', 'Cavalry Corps',
  'Рошиоры и каларашы идут по степи впереди пехоты. Часть эскадронов уже пересадили на грузовики.',
  lambda: T.army(cavalry_attack_factor=0.10, cavalry_defence_factor=0.05))
F('resita_gun', 13, 1, 3, 'two_armies', C + 'anti_tank_guns', 'RESEARCH', 'Пушка «Решица»', 'Reșița Gun',
  'Старые пушки не берут Т-34. Полковник Вэлеску собирает новую из лучших частей чужих образцов.',
  lambda: [T.tech('cat_anti_tank', bonus=1.0), T.stock(anti_tank_equipment_1=100)])
F('odessa_lessons', 9, 2, 3, 'mountain_corps|cavalry', C + 'advanced_military_studies', 'ARMY_XP', 'Уроки Одессы', 'Lessons of Odessa',
  'Осада стоила девяноста тысяч убитых, раненых и пропавших. Пехоту переучивают, батальонам дают миномёты.',
  lambda: [T.doctrine(), T.tech('artillery'), T.army(army_infantry_attack_factor=0.05)])
F('first_armoured', 11, 2, 4, 'cavalry;resita_gun', C + 'army_tanks2', 'RESEARCH', '1-я танковая дивизия', 'First Armoured Division',
  'Чешские R-2 хороши на параде. В излучине Дона им придётся встретить тридцатьчетвёрки.',
  lambda: [T.tech('armor'), T.army(army_armor_attack_factor=0.05, army_armor_defence_factor=0.05)])
F('iar_80', 13, 2, 3, 'resita_gun', 'GFX_focus_ROM_the_iar_80_and_iar_81', 'RESEARCH', 'ИАР-80', 'IAR 80',
  'Свой истребитель из Брашова. Над Плоешти он встретит американские «Либерейторы».',
  lambda: [air_xp(20), T.tech('light_fighter'), T.air(air_attack_factor=0.05, air_defence_factor=0.05)])
F('focsani', 10, 3, 4, 'odessa_lessons', 'GFX_focus_ROM_build_the_carol_line', 'MANPOWER', 'Фокшанские ворота', 'Focșani Gate',
  'Между Карпатами и Дунаем всего семьдесят километров. Если держать фронт дома, то здесь.',
  lambda: [forts('Фокшаны', 'Галац', level=2), T.army(dig_in_speed_factor=0.10)])
F('maresal', 12, 3, 4, 'first_armoured', 'GFX_focus_ROM_domestic_tank_designs', 'RESEARCH', '«Марешал»', 'Mareșal',
  'Маленький истребитель танков ниже человеческого роста. Немецкие конструкторы приезжают посмотреть.',
  lambda: [T.tech('cat_light_armor', 'cat_anti_tank'), T.army(army_infantry_defence_factor=0.05)])
F('axis_oil', 18, 0, 2, '', 'GFX_focus_ROM_strengthen_oil_exploitation_cooperation', 'INDUSTRY', 'Нефть для Оси', 'Oil for the Axis',
  'Каждая вторая румынская цистерна уходит в Германию. Себе оставляют столько, чтобы армия дошла до Днестра.',
  lambda: [fuel(20000), T.friends('GER'), T.economy(fuel_gain_factor=0.05)])
F('ploesti_flak', 16, 1, 3, 'axis_oil', C + 'air_defense', 'INDUSTRY', 'Зенитный пояс Плоешти', 'Flak Belt of Ploiești',
  'Вокруг промыслов ставят сотни стволов и ложный город из фанеры. Советские бомбы падают уже в июне.',
  lambda: [guns_against_planes('Плоешти', 'Бухарест'), T.economy(industry_air_damage_factor=-0.10)])
F('prahova', 18, 1, 4, 'axis_oil', 'GFX_focus_ROM_increased_oil_extraction_efforts', 'INDUSTRY', 'Скважины Праховы', 'Wells of Prahova',
  'Старые месторождения истощаются. Бурят глубже и берут немецкие трубы.',
  lambda: [resource('Плоешти', 'oil', 8), build('fuel_silo', Плоешти=1)])
F('brasov', 20, 1, 4, 'axis_oil', 'GFX_focus_ROM_new_iar_production_facilities', 'INDUSTRY', 'Заводы Брашова', 'Plants of Brașov',
  'ИАР строит самолёты, соседние цеха грузовики и снаряды.',
  lambda: [build('arms_factory', Брашов=1), T.tech('air_equipment')])
F('oil_price', 16, 2, 3, 'ploesti_flak;prahova', C + 'arms_trade', 'INDUSTRY', 'Нефть только за оружие', 'Oil Only for Arms',
  'Марок Бухаресту больше не нужно. Нужны танки, пушки и золото.',
  lambda: [T.stock(artillery_equipment_1=100, infantry_equipment_1=2000, motorized_equipment_1=200), pp(25)], needs=BERLIN)
F('malaxa', 20, 2, 4, 'brasov', 'GFX_focus_ROM_romanian_machinery', 'INDUSTRY', 'Заводы Малаксы', 'Malaxa Works',
  'Паровозный король Малакса поссорился с маршалом, и завод забрало государство.',
  lambda: [build('arms_factory', Бухарест=1), T.stock(train_equipment_1=15), T.economy(production_factory_efficiency_gain_factor=0.10)])
F('harvest', 18, 3, 3, 'oil_price|malaxa', 'GFX_focus_ROM_agricultural_powerhouse_of_balkans', 'STABILITY', 'Хлеб воюющей страны', 'Bread of a Country at War',
  'Крестьяне на фронте, убирают женщины и пленные. Хлеб по карточкам, мамалыга без них.',
  lambda: [stability(0.03), T.economy(consumer_goods_factor=-0.03)])

# ================ Hungary
T = Tree('HUN', 'SOV', 7, {'state': 'HUN_hungarian_monarchy', 'army': 'HUN_rapid_army_expansion', 'air': 'HUN_mavag_aircraft', 'economy': 'HUN_mwg_raba'})
HUN = T
F = T.focus
F('kassa', 4, 0, 2, '', C + 'radio_communication', 'WAR_SUPPORT', 'Бомбы над Кашшей', 'Bombs on Kassa',
  '26 июня неизвестные самолёты бомбят город. Чьи они, не доказано до сих пор, но правительству хватило повода.',
  lambda: [war_support(0.07), pp(25)])
F('regent', 2, 1, 3, 'kassa', 'GFX_focus_HUN_strengthen_horthys_reign', 'STABILITY', 'Регент Хорти', 'Regent Horthy',
  'Адмирал без флота правит королевством без короля. Заместителем он делает сына, который немцам не нравится.',
  lambda: [stability(0.05), T.state(stability_factor=0.03)])
F('bardossy', 6, 1, 3, 'kassa', 'GFX_focus_HUN_government_of_national_unity', 'POLITICAL', 'Кабинет Бардоши', 'Bárdossy Cabinet',
  'Премьер объявляет войну, не спросив парламент. После войны за это его расстреляют.',
  lambda: [pp(50), T.friends('GER'), T.state(war_support_factor=0.05)])
F('kallay', 2, 2, 3, 'regent;bardossy', C + 'conspiracy', 'POLITICAL', 'Качели Каллаи', "Kállay's Swing",
  'Новый премьер кланяется Берлину и ищет в Стамбуле англичан. Танец каллаи: два шага влево, два вправо.',
  lambda: [T.friends('ENG'), T.state(political_power_factor=0.05), T.army(army_core_defence_factor=0.05)], against='loyal')
F('loyal', 4, 2, 3, 'regent;bardossy', C + 'german_trade', 'POLITICAL', 'Верность Берлину', 'Loyal to Berlin',
  'Генштаб уверен, что без немецкого оружия страна не проживёт и месяца. За оружие надо платить дивизиями.',
  lambda: [stability(-0.05), T.friends('GER'), T.stock(artillery_equipment_1=100, anti_tank_equipment_1=100, motorized_equipment_1=200)], against='kallay', side=True)
F('horthy_armistice', 3, 3, 5, 'kallay', C + 'surrender', 'POLITICAL', 'Перемирие Хорти', "Horthy's Armistice",
  'Делегация тайно едет в Москву через словацкие леса. Немцы знают почти всё и уже готовят своих людей.',
  ask_peace, needs=[WAR, TRUCE, soviets_in('Ужгород', 'Дебрецен', 'Сегед', 'Надьварад')], ai=20)
F('rapid_corps', 11, 0, 2, '', 'GFX_focus_HUN_expand_the_army', 'ARMY_XP', 'Быстрый корпус', 'Rapid Corps',
  'Всё, что есть на моторах, на велосипедах и в седле, собрано под командой Миклоша. До Донца дойдёт меньше половины машин.',
  lambda: [army_xp(15), T.army(army_speed_factor=0.05)])
F('second_army', 9, 1, 4, 'rapid_corps', C + 'manpower', 'MANPOWER', '2-я армия', 'Second Army',
  'Двести тысяч человек едут на Дон. На двухстах километрах фронта почти нет противотанковых пушек.',
  lambda: [men(50000), T.army(conscription_factor=0.10), T.friends('GER')])
F('border_guards', 11, 1, 3, 'rapid_corps', C + 'mountain_troops', 'RESEARCH', 'Горные и пограничные бригады', 'Mountain and Border Brigades',
  'Карпаты они знают лучше всех. В чужой степи им делать нечего.',
  lambda: [T.tech('mountaineers_tech'), T.army(special_forces_attack_factor=0.07)])
F('pumas', 13, 1, 3, 'rapid_corps', 'GFX_focus_HUN_make_the_magyar_legiero_known', 'AIR_XP', '«Пумы»', 'The Pumas',
  '101-й истребительный полк рисует на фюзеляжах красную голову пумы. «Мессершмитты» для него собирают в Дьёре.',
  lambda: [air_xp(20), T.tech('light_fighter'), T.air(air_attack_factor=0.05, air_agility_factor=0.03)])
F('turan', 9, 2, 4, 'second_army', C + 'tank_production', 'RESEARCH', '«Туран»', 'Turán',
  'Танк по чешским чертежам поспел на два года позже, чем был нужен.',
  lambda: [T.tech('cat_medium_armor', bonus=1.0), T.army(army_armor_attack_factor=0.05)])
F('arpad', 11, 2, 4, 'border_guards', C + 'mountain_fortification', 'MANPOWER', 'Линия Арпада', 'Árpád Line',
  'Опорные пункты закрывают перевалы Карпат. С фронта их так и не прорвали, их обошли через Румынию.',
  lambda: [forts('Ужгород', 'Мукачево', level=2), T.army(max_dig_in_factor=0.10)])
F('szent_laszlo', 13, 2, 4, 'pumas;border_guards', 'GFX_focus_HUN_szent_laszlo_infantry_division', 'ARMY_XP', 'Дивизия «Сент-Ласло»', 'Szent László Division',
  'В неё берут парашютистов, лётчиков без самолётов и жандармов. Это последняя сильная дивизия гонведа.',
  lambda: [T.doctrine(), T.army(army_infantry_defence_factor=0.05, army_morale_factor=0.05)])
F('zrinyi', 9, 3, 4, 'turan', C + 'self_propelled_gun', 'RESEARCH', '«Зриньи»', 'Zrínyi',
  'На шасси «Турана» ставят гаубицу. Самоходка выходит удачнее танка.',
  lambda: [T.tech('artillery', 'cat_medium_armor'), T.army(army_artillery_attack_factor=0.05)])
F('gyor', 18, 0, 3, '', C + 'industry_2', 'INDUSTRY', 'Дьёрская программа', 'Győr Programme',
  'Миллиард пенгё на перевооружение объявили ещё в 1938 году. Деньги потратили, пушек всё равно мало.',
  lambda: [build('arms_factory', Дьёр=1), T.economy(production_factory_efficiency_gain_factor=0.05)])
F('csepel', 16, 1, 4, 'gyor', G + 'construct_mil_factory', 'INDUSTRY', 'Чепель', 'Csepel',
  'Заводы Вейса на острове под Будапештом делают всё, от патронов до самолётов. Владельцев-евреев скоро лишат и завода, и страны.',
  lambda: [build('arms_factory', Будапешт=1), T.stock(infantry_equipment_1=2000)])
F('bauxite', 18, 1, 3, 'gyor', C + 'aluminum', 'INDUSTRY', 'Бокситы Баконя', 'Bauxite of Bakony',
  'Венгрия богаче всех в Европе бокситами. Почти всё увозят немцы, себе оставляют на один завод.',
  lambda: [resource('Секешфехервар', 'aluminium', 12), T.friends('GER')])
F('zala', 20, 1, 3, 'gyor', 'GFX_focus_ROM_increased_oil_extraction_efforts', 'INDUSTRY', 'Нефть Залы', 'Oil of Zala',
  'Американцы нашли нефть на юго-западе за четыре года до войны. Теперь промыслы взяло государство.',
  lambda: [resource('Печ', 'oil', 6), fuel(10000)])
F('diosgyor', 16, 2, 4, 'csepel', 'GFX_focus_HUN_expand_the_diosgyor_machinery_factory', 'INDUSTRY', 'Диошдьёр', 'Diósgyőr',
  'Государственный завод в Мишкольце льёт сталь и точит гаубицы.',
  lambda: [resource('Мишкольц', 'steel', 6), T.stock(artillery_equipment_1=100), T.tech('artillery')])
F('danube_aircraft', 19, 2, 4, 'bauxite;zala', C + 'license_production', 'INDUSTRY', 'Дунайский авиазавод', 'Danubian Aircraft Works',
  'По лицензии собирают «Мессершмитты». Две машины из трёх уходят в Германию.',
  lambda: [build('arms_factory', Будапешт=1), T.tech('air_equipment'), T.economy(industrial_capacity_factory=0.03)])

# ================ Italy
T = Tree('ITA', 'SOV', 7, {'state': 'ITA_shadow_of_mussolini', 'army': 'ITA_regio_esercito_1', 'air': 'ITA_regia_aeronautica_1', 'economy': 'ITA_terni_industria_ed_elettricita'})
ITA = T
F = T.focus
F('csir', 4, 0, 2, '', G + 'attack_allies', 'WAR_SUPPORT', 'Экспедиционный корпус в России', 'Expeditionary Corps in Russia',
  'Немцы не просили. Муссолини посылает шестьдесят две тысячи человек, чтобы сидеть за столом победителей.',
  lambda: [war_support(0.03), army_xp(10), T.army(max_planning_factor=0.03)])
F('crusade', 2, 1, 3, 'csir', 'GFX_focus_ITA_culto_del_duce', 'POLITICAL', '«Поход против большевизма»', 'Crusade against Bolshevism',
  'Газеты пишут о крестовом походе. Письма с фронта пишут о дырявых ботинках.',
  lambda: [pp(50), T.state(war_support_factor=0.05)])
F('rome_berlin', 6, 1, 3, 'csir', 'GFX_goal_tripartite_pact', 'POLITICAL', 'Рим и Берлин', 'Rome and Berlin',
  'Уголь, нефть и зенитки приходят из Германии. С каждым эшелоном Рим решает всё меньше.',
  lambda: [T.friends('GER'), T.stock(anti_tank_equipment_1=100), fuel(20000)], needs=BERLIN)
F('armir', 4, 2, 4, 'crusade;rome_berlin', C + 'manpower', 'MANPOWER', '8-я армия на Дону', 'Eighth Army on the Don',
  'Корпус вырастает в армию, двести тридцать тысяч человек. Зимой её путь назад назовут отступлением мёртвых.',
  lambda: [men(60000), stability(-0.03), T.army(conscription_factor=0.05, army_attack_factor=0.03)], against='mediterranean')
F('mediterranean', 6, 2, 3, 'crusade;rome_berlin', C + 'mediterranean_sea_focus', 'STABILITY', 'Беречь силы для дома', 'Keep the Strength at Home',
  'Генерал Мессе просит не слать в степь вторую армию. Грузовики и пушки остаются в Италии.',
  lambda: [stability(0.05), T.friends('GER', bad=True), T.army(army_core_defence_factor=0.10)], against='armir', side=True)
F('regime_crisis', 5, 3, 3, 'armir|mediterranean', 'GFX_focus_ITA_king_vittorio', 'POLITICAL', 'Кризис режима', 'Crisis of the Regime',
  'В Турине и Милане бастуют заводы. Король принимает генералов и бывших министров, каждого отдельно.',
  lambda: [pp(75), stability(-0.03), T.state(political_power_factor=0.05)])
F('grand_council', 5, 4, 5, 'regime_crisis', 'GFX_focus_ITA_depose_mussolini', 'POLITICAL', 'Большой фашистский совет', 'Grand Council of Fascism',
  'Девятнадцать голосов против восьми за резолюцию Гранди. На следующий день Муссолини увозят из дворца в санитарной машине.',
  ask_peace, needs=[WAR, TRUCE, soviets_in('Бухарест', 'Будапешт', 'Белград', 'Краков')], ai=20)
F('truckless', 11, 0, 2, '', C + 'supply_line', 'ARMY_XP', '«Самоходные» дивизии', 'Self-Transportable Divisions',
  '«Пасубио» и «Торино» обучены ездить на грузовиках, которых им не дали. К Днепру идут пешком.',
  lambda: T.army(army_speed_factor=0.05, supply_consumption_factor=-0.03))
F('alpini', 9, 1, 3, 'truckless', 'GFX_focus_ITA_alpine_division', 'RESEARCH', 'Альпийский корпус', 'Alpine Corps',
  '«Тридентина», «Юлия» и «Кунеэнзе» готовились к Кавказу. Воевать им придётся на равнине.',
  lambda: [T.tech('mountaineers_tech'), T.army(special_forces_attack_factor=0.10, winter_attrition_factor=-0.10)])
F('savoia', 11, 1, 3, 'truckless', 'GFX_focus_ITA_cavalry_charge', 'ARMY_XP', '«Савойя, в атаку!»', 'Savoia, Charge!',
  'В августе 1942 года у Избушенского полк «Савойя» атакует в конном строю с саблями. Атака удаётся.',
  lambda: [T.army(cavalry_attack_factor=0.10), army_xp(10)])
F('mas', 13, 1, 3, 'truckless', 'GFX_focus_ITA_decima_flottiglia_mas', 'NAVY_XP', 'Катера на Чёрном море', 'Boats on the Black Sea',
  'Торпедные катера и карликовые подлодки везут из Специи в Крым по железной дороге.',
  lambda: [navy_xp(25), T.tech('ss_tech')])
F('semovente', 9, 2, 3, 'alpini', C + 'self_propelled_gun', 'RESEARCH', '«Семовенте»', 'Semovente',
  'Гаубица на шасси слабого танка. Другой машины против Т-34 у итальянцев нет.',
  lambda: [T.tech('armor', 'artillery'), T.army(army_armor_attack_factor=0.05)])
F('bersaglieri', 11, 2, 3, 'savoia', 'GFX_focus_ITA_bersaglieri', 'ARMY_XP', 'Берсальеры', 'Bersaglieri',
  'Петушиные перья на касках и мотоциклы. 3-й полк вошёл в бой раньше остальных и вышел последним.',
  lambda: [T.doctrine(), T.army(motorized_attack_factor=0.05, army_morale_factor=0.05)])
F('folgore', 13, 2, 4, 'mas', G + 'air_fighter2', 'RESEARCH', '«Фольгоре»', 'Folgore',
  'Макки ставит на свой истребитель немецкий мотор. Лётчики довольны, машин мало.',
  lambda: [air_xp(20), T.tech('light_fighter'), T.air(air_agility_factor=0.05, air_attack_factor=0.03)])
F('autarky', 18, 0, 3, '', 'GFX_focus_ITA_generic_fascist_workers', 'INDUSTRY', 'Автаркия', 'Autarky',
  'Решётки парков и медные кастрюли идут в переплавку. Угля и нефти от этого не прибавляется.',
  lambda: T.economy(production_lack_of_resource_penalty_factor=-0.10, consumer_goods_factor=-0.01))
F('milan', 16, 1, 4, 'autarky', 'GFX_focus_ITA_northern_industry', 'INDUSTRY', 'Заводы Милана', 'Plants of Milan',
  '«Бреда», «Изотта-Фраскини» и «Альфа-Ромео» работают на войну. Рабочие получают меньше, чем до неё.',
  lambda: [build('arms_factory', Милан=2), stability(-0.02)])
F('lorries', 18, 1, 3, 'autarky', C + 'truck', 'INDUSTRY', 'Тяжёлые грузовики', 'Heavy Lorries',
  '«Ланчия» и «Фиат» умеют делать дизели, которые заводятся в мороз. На корпус хватает, на армию нет.',
  lambda: [T.stock(motorized_equipment_1=400), T.tech('motorized_equipment')])
F('terni', 20, 1, 4, 'autarky', C + 'steel', 'INDUSTRY', 'Сталь Терни', 'Steel of Terni',
  'Броневые плиты и орудийные стволы льют в горах Умбрии, на своей электроэнергии.',
  lambda: [resource('Перуджа', 'steel', 10), build('industrial_complex', Перуджа=1)])
F('breda', 17, 2, 3, 'milan;lorries', G + 'small_arms', 'RESEARCH', 'Новое стрелковое оружие', 'New Small Arms',
  'Пехотинец воюет с карабином 1891 года. Автомат «Беретта» хорош, но его выдают поштучно.',
  lambda: [T.tech('infantry_weapons'), T.stock(infantry_equipment_1=3000)])
F('war_production', 19, 2, 4, 'lorries;terni', 'GFX_focus_ITA_fiat_ansaldo_duopoly', 'INDUSTRY', 'Министерство военного производства', 'Ministry of War Production',
  'Фавагросса честно докладывал, что страна будет готова к 1943 году. Его слушали и посылали войска.',
  lambda: [law('war_economy', 'tot_economic_mobilisation'), T.economy(industrial_capacity_factory=0.05, production_factory_efficiency_gain_factor=0.10)])

# ================ Slovakia
T = Tree('SLO', 'SOV', 4, {'state': 'generic_central_management', 'army': 'generic_infantry_bonus', 'air': 'generic_air_bonus', 'economy': 'generic_production_bonus'})
SLO = T
F = T.focus
F('protection', 3, 0, 2, '', C + 'treaty', 'POLITICAL', 'Договор о защите', 'Treaty of Protection',
  'Рейх обещает беречь границы молодого государства. Взамен Братислава отдаёт ему внешнюю политику.',
  lambda: [pp(50), T.friends('GER')])
F('party_state', 1, 1, 3, 'protection', 'GFX_focus_CZE_slovak_independence', 'POLITICAL', 'Партия и приход', 'Party and Parish',
  'Страной правит священник Тисо. С марта 1942 года поезда увозят словацких евреев в Освенцим.',
  lambda: [stability(0.03), T.state(political_power_factor=0.05)])
F('guard', 5, 1, 3, 'protection', C + 'fascist_troops', 'POLITICAL', 'Глинкова гвардия', 'Hlinka Guard',
  'Чёрная форма, дубинки и отобранные лавки. Армия смотрит на гвардейцев с презрением.',
  lambda: [war_support(0.05), T.state(resistance_target=-0.05), stability(-0.02)])
F('uprising', 2, 2, 5, 'party_state', C + 'conspiracy', 'POLITICAL', 'Армия против режима', 'The Army against the Regime',
  'Подполковник Голиан готовит в Банской-Бистрице восстание. Солдаты ждут Красную армию у карпатских перевалов.',
  ask_peace, against='with_berlin', needs=[WAR, TRUCE, soviets_in('Дукла', 'Санок', 'Краков', 'Ужгород')], ai=20)
F('with_berlin', 4, 2, 3, 'party_state', C + 'german_trade', 'POLITICAL', 'Держаться Берлина', 'Hold to Berlin',
  'Если рейх падёт, упадёт и эта республика. Выбирать, по мнению Тисо, поздно.',
  lambda: [T.stock(infantry_equipment_1=1000, anti_tank_equipment_1=50), T.friends('GER'), stability(-0.03)], against='uprising', side=True, needs=BERLIN)
F('rapid_group', 9, 0, 2, '', C + 'army_tanks2', 'ARMY_XP', 'Быстрая группа', 'Rapid Group',
  'Чешские танки и всё, что ездит, уходят через Дуклинский перевал ко Львову.',
  lambda: [army_xp(10), T.army(army_speed_factor=0.05)])
F('rapid_division', 8, 1, 4, 'rapid_group', G + 'army_motorized', 'ARMY_XP', 'Быстрая дивизия', 'Rapid Division',
  'Дивизия дойдёт до Ростова и предгорий Кавказа. Немцы доверяют ей участки фронта.',
  lambda: [T.stock(motorized_equipment_1=100), T.tech('motorized_equipment'), T.army(motorized_attack_factor=0.07)])
F('security_division', 10, 1, 3, 'rapid_group', C + 'home_defense', 'MANPOWER', 'Охранная дивизия', 'Security Division',
  'Её ставят стеречь дороги в Белоруссии и на Украине. Целые роты уходят к партизанам.',
  lambda: [men(8000), T.army(conscription_factor=0.10)])
F('carpathians', 8, 2, 4, 'rapid_division', C + 'mountain_fortification', 'MANPOWER', 'Карпатские рубежи', 'Carpathian Positions',
  'Две дивизии роют окопы на перевалах. Против кого их повернут, не знают даже командиры.',
  lambda: [forts('Прешов', level=2), T.army(max_dig_in_factor=0.10)])
F('squadron_13', 10, 2, 3, 'security_division', G + 'air_fighter', 'AIR_XP', '13-я эскадрилья', 'Squadron 13',
  'Словацкие лётчики на «Мессершмиттах» воюют над Кубанью. Несколько экипажей перелетят к советским.',
  lambda: [air_xp(15), T.tech('light_fighter'), T.air(air_attack_factor=0.05)])
F('dubnica', 15, 0, 3, '', G + 'construct_mil_factory', 'INDUSTRY', 'Заводы Поважья', 'Plants of the Váh Valley',
  'Чехи построили в Дубнице и Поважской-Бистрице филиалы «Шкоды» и «Зброёвки». Пушки идут немцам и себе.',
  lambda: [build('arms_factory', Жилина=1), T.economy(production_factory_efficiency_gain_factor=0.05)])
F('timber', 13, 1, 3, 'dubnica', C + 'price_controls', 'INDUSTRY', 'Лес на экспорт', 'Timber for Export',
  'Половина страны покрыта лесом. Рейх платит бумажным кредитом, который никогда не вернёт.',
  lambda: [pp(25), T.economy(consumer_goods_factor=-0.03)])
F('podbrezova', 15, 1, 4, 'dubnica', C + 'steel_mill', 'INDUSTRY', 'Подбрезова', 'Podbrezová',
  'Старые железные заводы на Гроне катают трубы и рельсы.',
  lambda: resource('Банска-Бистрица', 'steel', 6))
F('transit', 17, 1, 3, 'dubnica', C + 'railroad', 'INDUSTRY', 'Дорога на восток', 'The Way East',
  'Через страну день и ночь идут немецкие эшелоны. Пути чинят за счёт рейха.',
  lambda: [T.stock(train_equipment_1=10), T.army(supply_consumption_factor=-0.05)])
F('apollo', 16, 2, 4, 'podbrezova;transit', G + 'oil_refinery', 'INDUSTRY', '«Аполло»', 'Apollo Refinery',
  'Нефтезавод на дунайской набережной Братиславы работает на румынской нефти. Американцы внесли его в список целей.',
  lambda: [build('synthetic_refinery', Братислава=1), fuel(10000)])

TREES = [FIN, ROM, HUN, ITA, SLO]

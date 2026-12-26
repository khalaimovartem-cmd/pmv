"""The Soviet tree of june_front: state and people, the army, industry. See june_focus.py."""
from june_focus import (Tree, army_xp, air_xp, build, command, forts, fuel, guns_against_planes, holds, holds_any, law, lost_any, men, pp, railway,
                        resource, stability, war_support, where)

T = Tree('SOV', 'GER', 18, {
    'state': 'SOV_war_heroes', 'army': 'generic_communist_army', 'air': 'generic_air_bonus', 'economy': 'SOV_third_five_year_plan_military'})
F, state, army, air, economy, timed, tech, stock = T.focus, T.state, T.army, T.air, T.economy, T.timed, T.tech, T.stock
G, C = 'GFX_goal_generic_', 'GFX_focus_generic_'

# ======== State and people
F('gko', 5, 0, 2, '', G + 'soviet_construction', 'POLITICAL', 'Государственный Комитет Обороны', 'State Defence Committee',
  'Вся власть в стране переходит к пяти людям. Любое решение ГКО обязаны выполнять партия, наркоматы и армия.',
  lambda: [pp(100), state(political_power_factor=0.10)])
F('sacred_war', 3, 1, 2, 'gko', G + 'propaganda', 'WAR_SUPPORT', '«Вставай, страна огромная»', 'Arise, Great Country',
  'Песню Александрова впервые поют на Белорусском вокзале, провожая эшелоны на фронт. Скоро её знает вся страна.',
  lambda: [war_support(0.05), state(war_support_factor=0.05)])
F('fourteen_ages', 7, 1, 3, 'gko', C + 'manpower', 'MANPOWER', 'Мобилизация четырнадцати возрастов', 'Fourteen Classes Called Up',
  'Указ от 22 июня призывает родившихся с 1905 по 1918 год. За первую неделю в армию приходят миллионы человек.',
  lambda: [men(100000), army(conscription_factor=0.10, mobilization_speed=0.15)])
F('commissars', 2, 2, 3, 'sacred_war', C + 'communist', 'POLITICAL', 'Военные комиссары', 'Military Commissars',
  'В июле 1941 года комиссары снова отвечают за полк наравне с командиром. Части держатся крепче, но решения принимаются медленнее.',
  lambda: [stability(0.03), army(army_org_factor=0.05, command_power_gain_mult=-0.10)], against='trust_commanders')
F('trust_commanders', 4, 2, 3, 'sacred_war', C + 'military_academy', 'POLITICAL', 'Довериться командирам', 'Trust the Commanders',
  'Полком командует один человек. Партии это не нравится, зато приказы отдаются быстрее.',
  lambda: [stability(-0.04), army(command_power_gain_mult=0.10, max_planning_factor=0.05)], against='commissars', side=True)
F('partisans', 7, 2, 3, 'fourteen_ages', C + 'forest_brothers', 'WAR_SUPPORT', 'Партизанские отряды', 'Partisan Detachments',
  'Райкомы уходят в леса вместе с жителями и окруженцами. В тылу врага начинают гореть мосты и склады.',
  lambda: state(resistance_target_on_our_occupied_states=0.10, resistance_growth_on_our_occupied_states=0.15))
F('london', 10, 2, 2, 'gko', C + 'diplomatic_treaty', 'POLITICAL', 'Соглашение с Лондоном', 'Agreement with London',
  '12 июля 1941 года Москва и Лондон обещают помогать друг другу и не заключать мира с Германией порознь.',
  lambda: [pp(50), T.friends('ENG'), stock(support_equipment_1=200)])
F('order_270', 2, 3, 2, 'commissars|trust_commanders', C + 'court', 'MILITARY_CHARACTER', 'Приказ № 270', 'Order No. 270',
  'Сдавшихся командиров объявляют дезертирами, их семьям грозит арест. Окружённым частям велено драться до последнего.',
  lambda: [stability(-0.03), army(army_core_defence_factor=0.05)], needs=lost_any('Минск', 'Смоленск', 'Киев', 'Рига'))
F('parade', 4, 3, 3, 'sacred_war', 'GFX_focus_SOV_the_defense_of_moscow', 'WAR_SUPPORT', 'Парад 7 ноября', 'Parade of 7 November',
  'Полки проходят по заснеженной Красной площади и уходят прямо на фронт.',
  lambda: [war_support(0.05), timed(60, army_morale_factor=0.10, army_core_defence_factor=0.05)], needs=holds('Москва'))
F('central_staff', 7, 3, 3, 'partisans', C + 'commission', 'WAR_SUPPORT', 'Центральный штаб партизанского движения', 'Central Partisan Staff',
  'Отряды получают рации, взрывчатку и общие задачи. Их донесения ложатся на стол фронтовым разведчикам.',
  lambda: state(resistance_target_on_our_occupied_states=0.05, resistance_damage_to_garrison_on_our_occupied_states=0.20))
F('moscow_conference', 10, 3, 3, 'london', C + 'conference', 'INDUSTRY', 'Московская конференция', 'Moscow Conference',
  'Союзники подписывают первый протокол о поставках: грузовики, алюминий, телефонный кабель, сапоги.',
  lambda: [stock(motorized_equipment_1=500, support_equipment_1=300), economy(production_lack_of_resource_penalty_factor=-0.05)])
F('order_227', 2, 4, 2, 'order_270', C + 'total_war', 'MILITARY_CHARACTER', '«Ни шагу назад!»', 'Not a Step Back',
  'Приказ № 227 запрещает отход без разрешения и вводит штрафные роты и заградотряды. Солдатам читают его перед строем.',
  lambda: [stability(-0.03), war_support(0.05), army(army_core_defence_factor=0.05, dig_in_speed_factor=0.10)],
  needs=lost_any('Ростов-на-Дону', 'Воронеж', 'Севастополь', 'Харьков', 'Ворошиловград'))
F('rail_war', 7, 4, 3, 'central_staff', C + 'sabotage', 'WAR_SUPPORT', 'Рельсовая война', 'The Rail War',
  'За одну ночь партизаны подрывают десятки тысяч рельсов. Немецкие эшелоны встают перед самым наступлением.',
  lambda: [timed(90, 'generic_guerilla_warfare', resistance_damage_to_garrison_on_our_occupied_states=0.30, resistance_growth_on_our_occupied_states=0.30, army_attack_factor=0.05)])
F('arctic', 9, 4, 3, 'moscow_conference', C + 'north_atlantic_fleet', 'INDUSTRY', 'Арктические конвои', 'Arctic Convoys',
  'Корабли идут мимо норвежских берегов в Архангельск и Мурманск. Доходят не все.',
  lambda: [stock(motorized_equipment_1=500, support_equipment_1=300), fuel(30000)], needs=holds_any('Архангельск', 'Мурманск'))
F('persian', 11, 4, 3, 'moscow_conference', C + 'truck', 'INDUSTRY', 'Персидский коридор', 'Persian Corridor',
  'Грузовики собирают у Персидского залива, грузят и своим ходом гонят на Кавказ.',
  lambda: stock(motorized_equipment_1=1000, train_equipment_1=20), needs=holds('Баку'))
F('single_command', 2, 5, 3, 'commissars|trust_commanders', C + 'advanced_military_studies', 'POLITICAL', 'Единоначалие', 'Unity of Command',
  'В октябре 1942 года институт комиссаров упразднён. За полк снова отвечает один командир.',
  lambda: [command(30), army(command_power_gain_mult=0.15, max_planning_factor=0.05)])
F('orders', 5, 5, 3, 'parade|order_227', C + 'soldier_salute', 'ARMY_XP', 'Ордена Суворова и Кутузова', 'Orders of Suvorov and Kutuzov',
  'Новыми орденами награждают за умение, а не только за храбрость. На плакатах рядом с танкистами встают Невский и Суворов.',
  lambda: [army_xp(25), army(experience_gain_army_factor=0.10)])
F('comintern', 7, 5, 3, 'rail_war', C + 'soviet_politics', 'POLITICAL', 'Роспуск Коминтерна', 'Dissolving the Comintern',
  'Москва распускает штаб мировой революции. Союзникам легче объяснить дома, кому они помогают.',
  lambda: [pp(100), T.friends('ENG TUR SWE'), state(stability_factor=0.03)])
F('aluminium', 10, 5, 3, 'arctic|persian', C + 'aluminum', 'INDUSTRY', 'Алюминий и порох союзников', 'Allied Aluminium and Powder',
  'Своего алюминия не хватает на самолёты и танковые дизели. Недостающее приходит морем.',
  lambda: [economy(production_lack_of_resource_penalty_factor=-0.10), tech('air_equipment')])
F('epaulettes', 3, 6, 3, 'single_command;orders', C + 'military_mission', 'STABILITY', 'Золотые погоны', 'Golden Epaulettes',
  'В январе 1943 года армии возвращают погоны и слово «офицер». Ветераны Гражданской удивляются, новобранцы гордятся.',
  lambda: army(army_org_factor=0.05, army_morale_factor=0.05))
F('church', 7, 6, 3, 'comintern', 'GFX_focus_SOV_patriarch_of_all_russia', 'STABILITY', 'Встреча с митрополитами', 'Meeting the Metropolitans',
  'Сталин принимает трёх митрополитов и разрешает избрать патриарха. Приходы собирают деньги на танковую колонну.',
  lambda: [stability(0.05), state(war_support_factor=0.03)])
F('liberation', 5, 7, 4, 'epaulettes;church', 'GFX_focus_SOV_the_glory_of_the_red_army_communism', 'WAR_SUPPORT', 'Освободительный поход', 'Liberation March',
  'Красная армия выходит к старой границе. Дальше чужие города, чужие дороги и дорога на Берлин.',
  lambda: [war_support(0.05), army(army_non_core_attack_factor=0.10, army_speed_factor=0.05)], needs=holds('Смоленск', 'Киев', 'Минск'))

# ======== The army
F('stavka', 21, 0, 2, '', C + 'commission_uap', 'MILITARY_CHARACTER', 'Ставка Верховного Главнокомандования', 'Stavka of the High Command',
  'На второй день войны управление фронтами собирают в одних руках. Представители Ставки выезжают в войска.',
  lambda: [command(30), army(max_planning_factor=0.05)])
F('reserves', 17, 1, 3, 'stavka', G + 'allies_build_infantry', 'MANPOWER', 'Резервные армии', 'Reserve Armies',
  'За отступающими фронтами собирают новые армии. Их учат месяц, иногда две недели.',
  lambda: [men(100000), army(training_time_factor=-0.10)])
F('tank_hunters', 21, 1, 3, 'stavka', C + 'anti_tank_guns', 'RESEARCH', 'Истребители танков', 'Tank Hunters',
  'Артиллерийские полки ставят на прямую наводку, пехоте дают противотанковые ружья и бутылки с горючей смесью.',
  lambda: [stock(anti_tank_equipment_1=300), tech('cat_anti_tank'), army(army_infantry_defence_factor=0.03)])
F('fighters', 27, 1, 3, 'stavka', G + 'air_fighter', 'AIR_XP', 'Полки на новых машинах', 'New Machines for the Regiments',
  'Уцелевших лётчиков отводят в тыл и пересаживают на «Яки», «ЛаГГи» и «МиГи».',
  lambda: [air_xp(25), tech('light_fighter'), air(air_accidents_factor=-0.10)])
F('militia', 15, 2, 2, 'reserves', C + 'workers', 'MANPOWER', 'Народное ополчение', "People's Militia",
  'Рабочие, студенты и профессора Москвы и Ленинграда уходят на фронт целыми дивизиями. Учатся они уже под огнём.',
  lambda: [men(60000), war_support(0.03), T.units('Полк народного ополчения', 'Москва', 'Strelkovyi Polk', 6, 0.05)], needs=holds_any('Москва', 'Ленинград'))
F('siberians', 18, 2, 5, 'reserves', C + 'winter_warfare', 'MANPOWER', 'Дивизии с востока', 'Divisions from the East',
  'Япония не готовится нападать. Эшелоны с Дальнего Востока и из Сибири идут к Москве без остановок.',
  lambda: [T.units('Сибирский стрелковый полк', 'Горький', 'Strelkovyi Polk', 12, 0.35), T.units('Танковый полк с Дальнего Востока', 'Горький', 'Tankovyi Polk', 2, 0.35)])
F('tank_brigades', 22, 2, 3, 'tank_hunters', C + 'army_tanks2', 'RESEARCH', 'Танковые бригады', 'Tank Brigades',
  'Большие мехкорпуса потеряны. Уцелевшие машины сводят в небольшие бригады, которыми легче управлять.',
  lambda: [army(army_armor_defence_factor=0.05, army_fuel_consumption_factor=-0.05), tech('armor')])
F('katyusha', 25, 2, 3, 'tank_hunters', G + 'army_artillery2', 'RESEARCH', 'Гвардейские миномёты', 'Guards Mortars',
  '14 июля 1941 года батарея капитана Флёрова даёт залп по станции Орша. Солдаты скоро назовут установку «катюшей».',
  lambda: [stock(rocket_artillery_equipment_1=200), tech('rocketry', bonus=1.0)])
F('shturmovik', 28, 2, 3, 'fighters', G + 'CAS', 'RESEARCH', 'Штурмовики Ил-2', 'Il-2 Shturmoviks',
  '«Нужны нашей Красной Армии теперь, как воздух, как хлеб». Так Сталин пишет заводам, задержавшим выпуск.',
  lambda: [tech('cas_bomber'), air(air_cas_efficiency=0.10)])
F('mozhaisk', 14, 3, 3, 'militia', G + 'defence', 'MANPOWER', 'Можайская линия обороны', 'Mozhaisk Line',
  'Сотни тысяч москвичей, больше всего женщин, роют рвы и строят доты на дальних подступах к столице.',
  lambda: forts('Можайск', 'Волоколамск', 'Малоярославец', 'Калуга', level=2), needs=holds('Москва'))
F('road_of_life', 16, 3, 3, 'militia', 'GFX_focus_SOV_the_road_of_life', 'STABILITY', 'Дорога жизни', 'Road of Life',
  'По льду Ладоги в осаждённый город везут муку, обратно вывозят детей. Лёд бомбят, грузовики идут.',
  lambda: [guns_against_planes('Ленинград'), timed(120, 'SOV_the_road_of_life', army_core_defence_factor=0.05, out_of_supply_factor=-0.15)],
  needs=holds('Ленинград', 'Волхов'))
F('guards', 19, 3, 3, 'siberians', C + 'happy_cheer', 'ARMY_XP', 'Советская гвардия', 'Soviet Guards',
  'После боёв под Ельней четыре дивизии получают гвардейские знамёна. Гвардейцам платят больше и посылают туда, где труднее.',
  lambda: [army_xp(20), army(army_morale_factor=0.05, army_infantry_attack_factor=0.03)])
F('artillery_offensive', 25, 3, 3, 'katyusha', G + 'army_artillery', 'RESEARCH', 'Артиллерийское наступление', 'Artillery Offensive',
  'Орудия больше не размазывают по фронту. Их собирают на участке прорыва и ведут огонь до конца атаки.',
  lambda: [tech('artillery'), army(army_artillery_attack_factor=0.05)])
F('air_armies', 28, 3, 3, 'shturmovik', C + 'air_bases', 'AIR_XP', 'Воздушные армии', 'Air Armies',
  'Весной 1942 года авиацию забирают у общевойсковых армий и подчиняют командующим фронтами.',
  lambda: air(air_mission_efficiency=0.10, air_superiority_efficiency=0.05))
F('counterblow', 17, 4, 4, 'mozhaisk|road_of_life;guards', G + 'major_war', 'WAR_SUPPORT', 'Контрудар под Москвой', 'Counterblow at Moscow',
  'Немцы стоят в тридцати километрах от Кремля, у них замерзают моторы. Время свежих армий.',
  lambda: [war_support(0.05), timed(75, army_attack_factor=0.10, winter_attrition_factor=-0.25, army_morale_factor=0.10)], needs=holds('Москва'))
F('tank_corps', 21, 4, 4, 'tank_brigades;guards', G + 'army_tanks', 'ARMY_XP', 'Танковые корпуса', 'Tank Corps',
  'Весной 1942 года бригады снова собирают в корпуса. Командиры учатся водить их в глубину чужой обороны.',
  lambda: [T.doctrine(), army(army_armor_attack_factor=0.05, army_armor_speed_factor=0.05)])
F('order_306', 24, 4, 3, 'artillery_offensive', C + 'army_attack', 'ARMY_XP', 'Приказ № 306', 'Order No. 306',
  'Наступать густыми эшелонами запрещено. Рота идёт цепью, и командир больше не бежит впереди неё.',
  lambda: army(army_infantry_attack_factor=0.05, land_reinforce_rate=0.02))
F('breakthrough_artillery', 26, 4, 3, 'artillery_offensive', C + 'battleship_guns', 'RESEARCH', 'Артиллерия прорыва', 'Breakthrough Artillery',
  'Резерв Главного командования получает целые артиллерийские дивизии. На направлении удара стоит по двести стволов на километр.',
  lambda: [stock(artillery_equipment_1=500), army(army_artillery_attack_factor=0.07)])
F('uranus', 19, 5, 4, 'tank_corps', G + 'occupy_start_war', 'WAR_SUPPORT', 'Операция на окружение', 'Operation of Encirclement',
  'Два фронта бьют по слабым флангам навстречу друг другу. Главное держать внутреннее и внешнее кольцо.',
  lambda: [T.doctrine(), timed(90, army_attack_factor=0.10, breakthrough_factor=0.10, army_speed_factor=0.10)])
F('assault_groups', 24, 5, 3, 'order_306', C + 'urban_training', 'ARMY_XP', 'Штурмовые группы', 'Assault Groups',
  'В Сталинграде дом берут не ротой, а десятком людей с гранатами, огнемётом и одной пушкой.',
  lambda: [stock(infantry_equipment_1=5000), tech('engineers_tech'), army(army_infantry_attack_factor=0.05)])
F('kuban', 28, 5, 4, 'air_armies', C + 'air_defense', 'AIR_XP', 'Небо Кубани', 'Skies over Kuban',
  'Весной 1943 года Покрышкин и его товарищи воюют «этажеркой»: высота, скорость, манёвр, огонь.',
  lambda: [air_xp(25), air(air_attack_factor=0.05, air_agility_factor=0.05, air_superiority_efficiency=0.10)])
F('tank_armies', 21, 6, 4, 'tank_corps;uranus', C + 'tank_assault', 'ARMY_XP', 'Гвардейские танковые армии', 'Guards Tank Armies',
  'Танковая армия входит в готовый прорыв и за несколько дней уходит на сотню километров.',
  lambda: army(army_armor_attack_factor=0.10, army_armor_defence_factor=0.05, supply_consumption_factor=-0.05))
F('zveroboy', 24, 6, 3, 'assault_groups;breakthrough_artillery', C + 'self_propelled_gun', 'RESEARCH', '«Зверобои»', 'Beast Hunters',
  'Самоходки со 152-миллиметровой гаубицей бьют «Тигры» и «Пантеры». Отсюда и прозвище.',
  lambda: [tech('cat_heavy_armor', 'cat_anti_tank'), army(army_armor_attack_factor=0.03)])
F('deep_operation', 22, 7, 5, 'tank_armies;zveroboy', G + 'army_doctrines', 'ARMY_XP', 'Глубокая операция', 'Deep Operation',
  'Теорию тридцатых годов наконец есть чем исполнить: артиллерия ломает, пехота открывает, танки уходят в тыл.',
  lambda: [T.doctrine(), army(breakthrough_factor=0.05, max_planning_factor=0.10)])
F('ten_blows', 22, 8, 5, 'deep_operation;kuban', C + 'combined_arms', 'WAR_SUPPORT', 'Десять ударов', 'Ten Blows',
  'Фронты бьют по очереди, от Ленинграда до Крыма. Немецкие резервы не успевают переезжать.',
  lambda: timed(180, army_attack_factor=0.10, army_speed_factor=0.05, planning_speed=0.25, supply_consumption_factor=-0.05))

# ======== Industry
F('all_for_front', 38, 0, 2, '', C + 'stalinist_industry', 'INDUSTRY', '«Всё для фронта, всё для победы!»', 'Everything for the Front',
  'Директива от 29 июня переводит страну на военный лад. Заводы патефонов делают взрыватели, кондитерские фабрики фасуют концентраты.',
  lambda: [law('war_economy', 'tot_economic_mobilisation'), economy(conversion_cost_civ_to_mil_factor=-0.15)])
F('overtime', 34, 1, 2, 'all_for_front', C + 'worker_expansion', 'INDUSTRY', 'Обязательные сверхурочные', 'Compulsory Overtime',
  'Отпуска отменены, рабочий день длится одиннадцать часов. Опоздание приравнивают к проступку.',
  lambda: [stability(-0.03), economy(industrial_capacity_factory=0.05)])
F('ural', 38, 1, 4, 'all_for_front', C + 'industry_3', 'INDUSTRY', 'Урал — кузница оружия', 'The Urals Forge Arms',
  'Уралмаш и Мотовилиха работают на фронт круглые сутки. До Свердловска немецкие бомбардировщики не долетают.',
  lambda: build('arms_factory', Свердловск=2, Молотов=1, Ижевск=1))
F('war_timetable', 42, 1, 3, 'all_for_front', C + 'railroad', 'INDUSTRY', 'Военный график на дорогах', 'War Timetable',
  'Навстречу идут два потока: войска на запад, заводы на восток. Железные дороги живут по единому графику.',
  lambda: [stock(train_equipment_1=30), army(supply_consumption_factor=-0.05)])
F('women', 32, 2, 3, 'overtime', C + 'women_in_military', 'INDUSTRY', 'Женщины и подростки у станков', 'Women and Teenagers at the Machines',
  'Место ушедших занимают жёны и дети. Четырнадцатилетнему токарю подставляют к станку ящик.',
  lambda: army(conscription_factor=0.05) + '\n' + economy(production_factory_efficiency_gain_factor=0.10))
F('ration_cards', 35, 2, 3, 'overtime', C + 'price_controls', 'INDUSTRY', 'Хлеб по карточкам', 'Bread on Ration Cards',
  'Рабочему восемьсот граммов, иждивенцу четыреста. На рынке буханка стоит месячной зарплаты.',
  lambda: economy(consumer_goods_factor=-0.03))
F('tankograd', 38, 2, 4, 'ural', C + 'tank_production', 'INDUSTRY', 'Танкоград', 'Tankograd',
  'Тракторный завод Челябинска принимает людей и станки из Ленинграда и Харькова. Тяжёлые танки сходят с конвейера.',
  lambda: [build('arms_factory', Челябинск=3), tech('cat_heavy_armor')])
F('evacuees', 41, 2, 3, 'ural|war_timetable', C + 'low_cost_housing', 'INDUSTRY', 'Приём эвакуированных', 'Housing the Evacuees',
  'Станки включают под открытым небом, стены поднимают потом. Местные жители пускают приезжих в свои комнаты.',
  lambda: [pp(60), economy(production_speed_buildings_factor=0.10)])
F('pechora', 44, 2, 5, 'war_timetable', C + 'coal_mining', 'INDUSTRY', 'Печорская магистраль', 'Pechora Railway',
  'Донбасс под ударом, нужен воркутинский уголь. Дорогу в тундре строят заключённые, многие из них там и остаются.',
  lambda: [railway('Котлас', 'Кожва'), resource('Ухта', 'coal', 12), resource('Ухта', 'oil', 3)], needs=holds('Котлас', 'Кожва'))
F('defence_fund', 33, 3, 2, 'women;ration_cards', C + 'monetary_union', 'WAR_SUPPORT', 'Фонд обороны', 'Defence Fund',
  'Люди несут облигации, обручальные кольца и серебряные ложки. Колхозник Ферапонт Головатый покупает фронту самолёт.',
  lambda: [pp(75), war_support(0.03), economy(consumer_goods_factor=-0.02)])
F('conveyor', 37, 3, 4, 'tankograd', C + 'tank_assembly', 'INDUSTRY', 'Т-34 на конвейере', 'T-34 on the Assembly Line',
  'Башню отливают, корпус варят автоматом Патона, лишние детали убирают. Танк становится вдвое дешевле.',
  lambda: [tech('cat_medium_armor'), economy(production_factory_max_efficiency_factor=0.05, production_factory_efficiency_gain_factor=0.10)])
F('magnitka', 40, 3, 4, 'evacuees', C + 'steel_mill', 'INDUSTRY', 'Броня Магнитки', 'Armour of Magnitogorsk',
  'Броневой лист впервые катают на блюминге. Инженеры говорили, что стан не выдержит, он выдержал.',
  lambda: [resource('Магнитогорск', 'steel', 24), resource('Златоуст', 'steel', 8)])
F('second_baku', 43, 3, 4, 'evacuees|pechora', G + 'oil_refinery', 'INDUSTRY', 'Второе Баку', 'Second Baku',
  'Между Волгой и Уралом бурят новые скважины. Эту нефть не отрезать ударом на Кавказ.',
  lambda: [resource('Ишимбай', 'oil', 16), build('synthetic_refinery', Уфа=1)])
F('ppsh', 35, 4, 3, 'defence_fund|conveyor', G + 'small_arms', 'RESEARCH', 'Автомат в каждой мастерской', 'Submachine Guns from Every Workshop',
  'ППШ штампуют на заводах, где раньше делали кровати и велосипеды. Нужны только пресс и сварка.',
  lambda: [stock(infantry_equipment_1=10000), tech('infantry_weapons')])
F('ammunition', 38, 4, 3, 'conveyor;magnitka', C + 'military_industry', 'INDUSTRY', 'Наркомат боеприпасов', 'Commissariat of Ammunition',
  'Снарядов нужно больше, чем делали перед войной за год. Их точат даже в трамвайных мастерских.',
  lambda: [stock(artillery_equipment_1=300), economy(industrial_capacity_factory=0.05)])
F('volga_aircraft', 41, 4, 4, 'magnitka', C + 'aircraft_production', 'INDUSTRY', 'Авиазаводы на Волге', 'Aircraft Plants on the Volga',
  'Под Куйбышевом из воронежских и московских заводов вырастает целый авиационный город Безымянка.',
  lambda: [build('arms_factory', Куйбышев=2, Казань=1), tech('air_equipment')])
F('fuel', 44, 4, 3, 'second_baku', C + 'stockpile_fuel', 'INDUSTRY', 'Горючее фронту', 'Fuel for the Front',
  'Цистерны буксируют по Волге прямо в воде, без барж. Мотопехота перестаёт ждать бензин.',
  lambda: [build('fuel_silo', Саратов=1, Горький=1), fuel(40000), economy(fuel_gain_factor=0.10)])
F('front_brigades', 36, 5, 3, 'ppsh;ammunition', C + 'mass_production', 'INDUSTRY', 'Фронтовые бригады', 'Front-Line Brigades',
  '«Не уйду, пока не выполню фронтовое задание». Бригады соревнуются, у кого выработка выше двухсот процентов.',
  lambda: economy(production_factory_max_efficiency_factor=0.05, industrial_capacity_factory=0.03))
F('t_34_85', 39, 5, 4, 'ammunition', C + 'heavy_tank', 'RESEARCH', 'Т-34-85', 'T-34-85',
  'Трёхместная башня и пушка калибра 85 миллиметров. Командир наконец смотрит на поле боя, а не заряжает.',
  lambda: [tech('cat_medium_armor', bonus=1.0), army(army_armor_attack_factor=0.05)])
F('science', 42, 5, 3, 'volga_aircraft|fuel', C + 'socialist_science', 'RESEARCH', 'Наука фронту', 'Science for the Front',
  'Академия наук работает в Казани. Физики считают минные тралы, химики ищут замену пороху.',
  lambda: [economy(research_speed_factor=0.05), tech('electronics')])
F('rebuild', 37, 6, 5, 'front_brigades', C + 'phoenix', 'INDUSTRY', 'Восстановление освобождённых районов', 'Rebuilding the Liberated Lands',
  'В Донбассе откачивают затопленные шахты, в Харькове запускают цеха без крыш.',
  lambda: [build('industrial_complex', Харьков=1, Сталино=1), build('arms_factory', Сталинград=1, Харьков=1),
           economy(industry_repair_factor=0.15, production_speed_buildings_factor=0.05)], needs=holds('Харьков', 'Сталино', 'Сталинград'))

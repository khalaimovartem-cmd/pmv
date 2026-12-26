"""The German tree of june_front: leadership and occupation, the army, industry. See june_focus.py."""
from june_focus import (Tree, army_xp, air_xp, build, command, forts, fuel, guns_against_planes, holds, holds_any, law, men, pp, resource, soviets_in,
                        stability, war_support)

T = Tree('GER', 'SOV', 18, {'state': 'GER_german_military', 'army': 'GER_army', 'air': 'GER_airforce', 'economy': 'GER_reichswerke'})
F, state, army, air, economy, timed, tech, stock = T.focus, T.state, T.army, T.air, T.economy, T.timed, T.tech, T.stock
G, C = 'GFX_goal_generic_', 'GFX_focus_generic_'
SOVIETS_CLOSE = ('Варшава', 'Кёнигсберг', 'Краков', 'Будапешт', 'Бухарест', 'Инстербург')

# ======== Leadership, allies and occupation
F('wolfsschanze', 5, 0, 2, '', C + 'national_security', 'POLITICAL', 'Ставка «Вольфшанце»', "Wolf's Lair",
  'Гитлер переезжает в бункеры под Растенбургом. Отсюда он всё чаще вмешивается в дела армий и дивизий.',
  lambda: [pp(75), command(30)])
F('east_ministry', 3, 1, 3, 'wolfsschanze', 'GFX_focus_ger_reichskommisariats', 'POLITICAL', 'Министерство восточных территорий', 'Ministry for the East',
  'Розенберг получает ведомство без войск и без денег. Настоящую власть делят рейхскомиссары, Гиммлер и Геринг.',
  lambda: [pp(50), state(political_power_factor=0.05)])
F('allies', 8, 1, 3, 'wolfsschanze', G + 'alliance', 'POLITICAL', 'Союзники на Востоке', 'Allies in the East',
  'Румыны, финны, венгры, словаки и итальянцы держат половину флангов. Без них фронт слишком длинный.',
  lambda: [T.friends('ROM FIN HUN SLO ITA'), state(war_support_factor=0.03)])
F('exploitation', 2, 2, 3, 'east_ministry', C + 'farmland', 'POLITICAL', 'План «Ольденбург»', 'Oldenburg Plan',
  'Армию велено кормить за счёт занятых земель, даже если миллионы жителей умрут от голода. Хлеб и металл пойдут на запад, люди в леса, к партизанам.',
  lambda: [economy(local_resources_factor=0.10, consumer_goods_factor=-0.02), state(resistance_target=0.10, compliance_growth=-0.10)], against='self_government')
F('self_government', 4, 2, 3, 'east_ministry', C + 'self_management', 'POLITICAL', 'Местное самоуправление', 'Local Self-Government',
  'Часть военных предлагает распустить колхозы и дать землям свою власть. В Берлине это считают слабостью, и в истории план остался на бумаге.',
  lambda: [pp(-75), stability(-0.05), state(resistance_target=-0.10, compliance_growth=0.15)], against='exploitation', side=True)
F('arms_for_oil', 7, 2, 3, 'allies', C + 'arms_trade', 'INDUSTRY', 'Оружие за нефть', 'Arms for Oil',
  'Бухарест шлёт горючее, Берлин платит пушками и трофейными винтовками. Обе стороны считают, что переплачивают.',
  lambda: [T.give('ROM', infantry_equipment=1000, artillery_equipment=50), T.friends('ROM'), fuel(40000)],
  needs='country_exists = ROM\nROM = { NOT = { has_war_with = GER } }')
F('allied_corps', 9, 2, 3, 'allies', C + 'diverse_army', 'MANPOWER', 'Больше союзных дивизий', 'More Allied Divisions',
  'Кейтель объезжает столицы и просит армии на лето. Взамен обещает оружие, которого самому не хватает.',
  lambda: [T.give('HUN ITA SLO', infantry_equipment=500, artillery_equipment=30), T.friends('HUN ITA SLO')])
F('rear_security', 3, 3, 3, 'exploitation|self_government', C + 'home_defense', 'STABILITY', 'Охранные дивизии', 'Security Divisions',
  'Дороги за спиной армий держат охранные дивизии и полиция. Они сжигают деревни вместе с людьми, и партизан становится больше.',
  lambda: [state(resistance_damage_to_garrison=-0.15, compliance_growth=-0.05), army(supply_consumption_factor=-0.03)])
F('newsreel', 6, 3, 2, 'east_ministry|arms_for_oil', C + 'printing_press', 'WAR_SUPPORT', '«Немецкое еженедельное обозрение»', 'Die Deutsche Wochenschau',
  'Перед каждым сеансом публика видит пленных и сводки о победах. О потерях хроника молчит.',
  lambda: [war_support(0.05), state(war_support_factor=0.03)])
F('eastern_battalions', 9, 3, 3, 'allied_corps', C + 'reinforcing_the_supply_network', 'MANPOWER', 'Восточные батальоны', 'Eastern Battalions',
  'Пленные и жители занятых земель идут в охрану, обоз и строевые роты. Многие так спасаются от лагеря.',
  lambda: [men(40000), army(conscription_factor=0.03)], needs=holds_any('Минск', 'Рига', 'Киев', 'Смоленск'))
F('halt_order', 3, 4, 3, 'rear_security', G + 'defence', 'MILITARY_CHARACTER', 'Стоп-приказ', 'The Halt Order',
  'В декабре 1941 года Гитлер запрещает отход и сам становится главкомом сухопутных войск. Фронт держится, людей не берегут.',
  lambda: [men(-20000), army(army_defence_factor=0.05, max_dig_in_factor=0.10, army_speed_factor=-0.03)], against='elastic_command')
F('elastic_command', 5, 4, 3, 'rear_security', C + 'defensive_reorganization', 'MILITARY_CHARACTER', 'Свобода манёвра', 'Freedom of Manoeuvre',
  'Командующим группами армий разрешают отходить, когда это спасает войска. Генералы довольны, Гитлер нет.',
  lambda: [stability(-0.05), army(army_org_regain=0.05, army_speed_factor=0.05, army_defence_factor=0.02)], against='halt_order', side=True)
F('total_war', 5, 5, 4, 'halt_order|elastic_command;newsreel', C + 'total_war', 'WAR_SUPPORT INDUSTRY', 'Тотальная война', 'Total War',
  'После Сталинграда Геббельс спрашивает зал, хочет ли он тотальной войны. Закрываются рестораны и ателье, женщины идут на заводы.',
  lambda: [stability(-0.03), war_support(0.05), law('tot_economic_mobilisation'), economy(consumer_goods_factor=-0.03)])
F('volkssturm', 4, 6, 3, 'total_war', C + 'full_social_mobilization', 'MANPOWER', 'Фольксштурм', 'Volkssturm',
  'Повестки получают мужчины от шестнадцати до шестидесяти. На троих выдают одну винтовку и нарукавную повязку.',
  lambda: [men(200000), stability(-0.05), army(training_time_factor=-0.15)], needs=soviets_in(*SOVIETS_CLOSE))
F('fortresses', 7, 6, 3, 'total_war', G + 'fortify_city', 'MANPOWER', 'Города-крепости', 'Fortress Cities',
  'Бреслау, Познань и Кёнигсберг объявлены крепостями. Коменданты отвечают за них головой, жителей вывозят поздно.',
  lambda: forts('Кёнигсберг', 'Бреслау', 'Позен', 'Данциг', level=2), needs=soviets_in(*SOVIETS_CLOSE))

# ======== The army
F('directive_21', 21, 0, 2, '', 'GFX_focus_GER_war_with_the_ussr', 'ARMY_XP', 'Директива № 21', 'Directive No. 21',
  'План рассчитан на короткую кампанию: разбить Красную армию западнее Днепра и не дать ей уйти в глубь страны.',
  lambda: [army_xp(20), army(max_planning_factor=0.05)])
F('panzer_groups', 18, 1, 3, 'directive_21', 'GFX_goal_panzerwaffe', 'ARMY_XP', 'Танковые группы', 'Panzer Groups',
  'Гудериан, Гот, Гёпнер и Клейст ведут танки впереди пехоты, иногда на сотню километров.',
  lambda: army(army_armor_speed_factor=0.05, army_armor_attack_factor=0.03))
F('infantry_march', 22, 1, 3, 'directive_21', G + 'axis_build_infantry', 'ARMY_XP', 'Марш пехотных корпусов', 'The Infantry Marches',
  'Пехота проходит по сорок километров в день и догоняет танки у котлов. Обозы тянут шестьсот тысяч лошадей.',
  lambda: army(army_speed_factor=0.03, army_infantry_attack_factor=0.03))
F('air_fleets', 27, 1, 3, 'directive_21', 'GFX_goal_expand_the_luftwaffe', 'AIR_XP', 'Воздушные флоты', 'Air Fleets',
  'Три воздушных флота закреплены за тремя группами армий и переезжают вслед за ними на захваченные аэродромы.',
  lambda: [air_xp(25), air(air_mission_efficiency=0.05)])
F('cauldrons', 17, 2, 3, 'panzer_groups', C + 'tank_assault', 'ARMY_XP', 'Котлы', 'Cauldrons',
  'Клещи смыкаются под Белостоком, Минском, Уманью. Дальше пехота держит кольцо, танки уходят вперёд.',
  lambda: [army_xp(20), army(breakthrough_factor=0.03)])  # the early advance has its own spirits in june_war.py
F('field_repair', 19, 2, 3, 'panzer_groups', C + 'motor_cycle', 'RESEARCH', 'Ремонт в поле', 'Repairs in the Field',
  'Пыль съедает моторы быстрее, чем снаряды. Ремонтные роты снимают детали с подбитых машин.',
  lambda: [tech('maintenance_company_tech'), army(attrition=-0.05, equipment_capture_factor=0.05)])
F('pak', 22, 2, 3, 'infantry_march', C + 'anti_tank_guns', 'RESEARCH', 'Новая противотанковая пушка', 'A New Anti-Tank Gun',
  '37-миллиметровую пушку солдаты зовут «колотушкой»: Т-34 её не замечает. Нужен калибр 75.',
  lambda: [tech('cat_anti_tank', bonus=1.0), stock(anti_tank_equipment_1=200)])
F('winter_clothing', 24, 2, 3, 'infantry_march', C + 'winter_warfare', 'STABILITY', 'Зимняя одежда', 'Winter Clothing',
  'Шинели рассчитаны на Европу. В тылу собирают шубы и лыжи, на фронте набивают сапоги газетами.',
  lambda: army(winter_attrition_factor=-0.25))
F('stukas', 26, 2, 3, 'air_fleets', 'GFX_focus_GER_sturzkampfbomber_historical', 'RESEARCH', '«Штуки» над полем боя', 'Stukas over the Battlefield',
  'Офицеры наведения едут в передовых танках и вызывают пикировщики по радио.',
  lambda: [tech('cas_bomber'), air(air_cas_efficiency=0.10)])
F('air_bridge', 28, 2, 3, 'air_fleets', C + 'swooping_falcon', 'AIR_XP', 'Воздушный мост', 'The Air Bridge',
  'Окружённых под Демянском кормят с воздуха три месяца. Успех внушает опасную уверенность, что так можно всегда.',
  lambda: [tech('transport_planes_cat'), army(out_of_supply_factor=-0.10)])
F('panzer_armies', 18, 3, 4, 'cauldrons;field_repair', G + 'army_tanks', 'ARMY_XP', 'Танковые армии', 'Panzer Armies',
  'Танковые группы становятся армиями со своими тылами. Мотопехоту переименовывают в панцергренадеров.',
  lambda: [T.doctrine(), army(army_armor_attack_factor=0.05, army_armor_defence_factor=0.05)])
F('assault_guns', 21, 3, 3, 'pak', C + 'self_propelled_gun', 'RESEARCH', 'Штурмовые орудия', 'Assault Guns',
  'Низкая машина без башни дешевле танка. Пехота просит именно её.',
  lambda: [tech('cat_medium_armor', 'artillery'), army(army_infantry_defence_factor=0.05)])
F('mountain_jaeger', 24, 3, 3, 'winter_clothing', 'GFX_focus_GER_gebirgsjager', 'RESEARCH', 'Горные егеря', 'Mountain Troops',
  'Одни мёрзнут на Лице под Мурманском, другие поднимаются на Эльбрус. Путь на Баку это не открывает.',
  lambda: [tech('mountaineers_tech'), army(special_forces_attack_factor=0.10, special_forces_cap=0.05)])
F('fw_190', 27, 3, 3, 'stukas;air_bridge', C + 'copy_plane_designs', 'RESEARCH', '«Фокке-Вульф» на Востоке', 'The Focke-Wulf in the East',
  'Новый истребитель берёт бомбы и постепенно сменяет «Штуки».',
  lambda: [tech('light_fighter', bonus=1.0), air(air_attack_factor=0.05)])
F('panther', 17, 4, 4, 'panzer_armies', C + 'tank_production', 'RESEARCH', '«Пантера»', 'Panther',
  'Ответ на Т-34: наклонная броня и длинная пушка. Первые машины горят от собственного мотора.',
  lambda: [tech('cat_medium_armor', bonus=1.0, uses=2), economy(production_factory_efficiency_gain_factor=-0.05)], against='tiger')
F('tiger', 19, 4, 4, 'panzer_armies', C + 'heavy_tank', 'RESEARCH', '«Тигр»', 'Tiger',
  'Пятьдесят семь тонн и пушка от зенитки. Таких танков будет мало, зато каждого боятся.',
  lambda: [tech('cat_heavy_armor', bonus=1.0, uses=2), army(army_armor_defence_factor=0.03)], against='panther', side=True)
F('grenadiers', 22, 4, 3, 'assault_guns', C + 'army_attack', 'MANPOWER', 'Гренадеры', 'Grenadiers',
  'Полки теряют по батальону и получают громкое имя. Пулемётов становится больше, людей меньше.',
  lambda: [tech('infantry_weapons'), army(army_infantry_defence_factor=0.05, land_reinforce_rate=0.02)])
F('siege_guns', 24, 4, 3, 'mountain_jaeger', C + 'railway_gun', 'RESEARCH', 'Осадная артиллерия', 'Siege Artillery',
  'К Севастополю везут «Карлов» и «Дору». Одно орудие обслуживают тысячи человек.',
  lambda: [tech('artillery'), army(army_artillery_attack_factor=0.07)])
F('reich_defence', 27, 4, 3, 'fw_190', C + 'air_defense', 'AIR_XP', 'ПВО рейха', 'Defence of the Reich',
  'Истребители и зенитки отзывают с Востока домой. Пехоте всё чаще приходится смотреть на чужие самолёты.',
  lambda: [guns_against_planes('Берлин', 'Гамбург', 'Лейпциг', 'Мюнхен'), economy(industry_air_damage_factor=-0.10), air(air_cas_efficiency=-0.03)])
F('blau', 20, 5, 4, 'panther|tiger;grenadiers', G + 'occupy_states_ongoing_war', 'WAR_SUPPORT', 'План «Блау»', 'Case Blue',
  'Сил на весь фронт больше нет. Летом 1942 года ударят только на юге: Дон, Волга, кавказская нефть.',
  lambda: [fuel(50000), timed(120, army_attack_factor=0.10, army_speed_factor=0.05, supply_consumption_factor=-0.05)], needs=holds('Харьков'))
F('panther_wotan', 23, 5, 4, 'grenadiers', 'GFX_goal_fortify_the_westwall', 'MANPOWER', 'Линия «Пантера — Вотан»', 'Panther-Wotan Line',
  'Восточный вал тянут от Нарвы по Днепру к морю. Бетона хватает на отдельные участки.',
  lambda: forts('Нарва', 'Псков', 'Витебск', 'Орша', 'Могилёв', 'Гомель', 'Киев', 'Днепропетровск', 'Запорожье'),
  needs=holds_any('Нарва', 'Псков', 'Витебск', 'Орша', 'Могилёв', 'Гомель', 'Киев', 'Днепропетровск', 'Запорожье'))
F('jets', 27, 5, 5, 'reich_defence', C + 'jet_planes', 'RESEARCH', 'Реактивный истребитель', 'Jet Fighter',
  'Ме-262 быстрее всего, что летает. Не хватает двигателей, лётчиков и керосина.',
  lambda: tech('jet_technology', bonus=1.0))
F('citadel', 18, 6, 4, 'blau', G + 'army_doctrines', 'WAR_SUPPORT', 'Операция «Цитадель»', 'Operation Citadel',
  'Два удара под основание выступа. Удар откладывают ради новых танков, а оборону перед ним тем временем строят в восемь рядов.',
  lambda: [timed(45, army_armor_attack_factor=0.15, breakthrough_factor=0.10, air_mission_efficiency=0.10)], needs=holds('Орёл', 'Харьков'))
F('mobile_defence', 22, 6, 4, 'panther_wotan', C + 'defensive_reorganization', 'ARMY_XP', 'Подвижная оборона', 'Mobile Defence',
  'Передний край держат посты, за ним ждут танковые резервы. Манштейн называет это ударом с тыльной стороны ладони.',
  lambda: [T.doctrine(), army(army_defence_factor=0.05, army_org_regain=0.05)])
F('panzerfaust', 24, 6, 3, 'panther_wotan', C + 'home_defense', 'RESEARCH', '«Панцерфауст»', 'Panzerfaust',
  'Трубка с гранатой пробивает любой танк, если подпустить его на тридцать метров.',
  lambda: [tech('cat_anti_tank', 'infantry_weapons'), army(army_infantry_defence_factor=0.05)])
F('home_soil', 22, 7, 4, 'mobile_defence;panzerfaust', C + 'mountain_fortification', 'MANPOWER', 'Бои на своей земле', 'Fighting on Home Soil',
  'Фронт дошёл до Восточной Пруссии. Линии снабжения стали короткими, дороги забиты беженцами.',
  lambda: [army(army_core_defence_factor=0.10, dig_in_speed_factor=0.15), stability(-0.03)], needs=soviets_in(*SOVIETS_CLOSE))

# ======== Industry
F('blitz_economy', 38, 0, 2, '', C + 'industry_1', 'INDUSTRY', 'Экономика молниеносной войны', 'Blitzkrieg Economy',
  'Запасов накоплено на одну кампанию. До осени заводы не хотят отказываться от мирных заказов.',
  lambda: economy(production_factory_efficiency_gain_factor=0.05, consumer_goods_factor=-0.01))
F('armaments_ministry', 34, 1, 3, 'blitz_economy', 'GFX_focus_GER_plenipotentiary_of_armaments', 'INDUSTRY', 'Министерство вооружений', 'Ministry of Armaments',
  'Тодт первым понимает, что короткой войны не вышло, и требует перестроить заводы.',
  lambda: [economy(conversion_cost_civ_to_mil_factor=-0.15), build('arms_factory', Магдебург=1, Кассель=1)])
F('gauge', 38, 1, 3, 'blitz_economy', C + 'railroad', 'INDUSTRY', 'Перешивка колеи', 'Changing the Gauge',
  'Советская колея шире на девять сантиметров. Железнодорожные батальоны перешивают её вслед за фронтом.',
  lambda: [stock(train_equipment_1=30), army(supply_consumption_factor=-0.05)])
F('synthetic_fuel', 42, 1, 4, 'blitz_economy', G + 'oil_refinery', 'INDUSTRY', 'Синтетическое горючее', 'Synthetic Fuel',
  'Лёйна под Лейпцигом делает бензин из бурого угля. Он дорог, но его не везут через полконтинента.',
  lambda: [build('synthetic_refinery', Лейпциг=1, Магдебург=1), tech('synth_resources')])
F('central_planning', 33, 2, 4, 'armaments_ministry', 'GFX_focus_GER_ascension_of_speer', 'INDUSTRY', 'Центральное планирование', 'Central Planning',
  'После гибели Тодта министром становится архитектор Шпеер. Металл теперь делит один совет, а не десять ведомств.',
  lambda: [pp(50), economy(production_lack_of_resource_penalty_factor=-0.10, industrial_capacity_factory=0.03)])
F('forced_labour', 35, 2, 3, 'armaments_ministry', C + 'workers', 'INDUSTRY', 'Остарбайтеры', 'Forced Labour',
  'Заукель вывозит на заводы миллионы человек с Востока. Их хватают на базарах, держат за проволокой и метят нашивкой «OST».',
  lambda: [economy(industrial_capacity_factory=0.05), state(resistance_growth=0.10, compliance_growth=-0.05)], needs=holds_any('Минск', 'Киев', 'Рига', 'Смоленск'))
F('ukraine', 38, 2, 4, 'gauge', C + 'resource_extraction', 'INDUSTRY', 'Руда Кривого Рога', 'Ore of Krivoi Rog',
  'Марганец Никополя и руда Кривого Рога нужны сталеварам. Отступая, русские взорвали плотину и затопили шахты.',
  lambda: economy(local_resources_factor=0.10, production_lack_of_resource_penalty_factor=-0.05), needs=holds('Кривой Рог', 'Днепропетровск'))
F('ploesti', 41, 2, 3, 'synthetic_fuel', 'GFX_focus_ROM_strengthen_oil_exploitation_cooperation', 'INDUSTRY', 'Нефть Плоешти', 'Oil of Ploiești',
  'Без румынской нефти танки встанут за два месяца. Немецкие зенитчики стоят прямо среди вышек.',
  lambda: [fuel(60000), economy(fuel_gain_factor=0.05)], needs='country_exists = ROM\nROM = { is_in_faction_with = GER }')
F('petsamo', 44, 2, 3, 'synthetic_fuel', C + 'mineral_prospecting', 'INDUSTRY', 'Никель Петсамо', 'Nickel of Petsamo',
  'Рудник на берегу Баренцева моря даёт большую часть никеля для броневой стали.',
  lambda: [economy(production_lack_of_resource_penalty_factor=-0.05), T.friends('FIN')], needs='country_exists = FIN\nFIN = { is_in_faction_with = GER }')
F('nibelungenwerk', 33, 3, 4, 'central_planning', C + 'tank_assembly', 'INDUSTRY', '«Нибелунгенверк»', 'Nibelungenwerk',
  'Самый большой танковый завод рейха стоит в Австрии, далеко от английских бомбардировщиков.',
  lambda: [build('arms_factory', Линц=2), tech('armor')])
F('silesia', 36, 3, 4, 'central_planning|forced_labour', C + 'industry_2', 'INDUSTRY', 'Заводы Силезии', 'Silesian Plants',
  'Силезия становится вторым Руром. Рядом с цехами стоят лагеря, откуда берут рабочих.',
  lambda: [build('arms_factory', Катовиц=1, Бреслау=1), resource('Катовиц', 'steel', 10)])
F('br_52', 39, 3, 3, 'ukraine', 'GFX_focus_GER_kriegslokomotive', 'INDUSTRY', 'Военный паровоз', 'War Locomotive',
  'Серия 52 обходится без тысячи лишних деталей и не замерзает на степном ветру.',
  lambda: [stock(train_equipment_1=60), tech('train_tech'), army(supply_consumption_factor=-0.03)])
F('hydrogenation', 42, 3, 4, 'synthetic_fuel', C + 'energy', 'INDUSTRY', 'Гидрирование угля', 'Coal Hydrogenation',
  'В Верхней Силезии строят новые заводы горючего. Они нужны авиации больше, чем танкам.',
  lambda: [build('synthetic_refinery', Оппельн=2), economy(fuel_gain_factor=0.05)])
F('committees', 34, 4, 3, 'nibelungenwerk', C + 'industrialists', 'INDUSTRY', 'Комитеты и кольца', 'Committees and Rings',
  'Инженеры соседних фирм делятся чертежами и решают, какой завод что выпускает. Чиновников к столу не зовут.',
  lambda: economy(production_factory_max_efficiency_factor=0.05, production_factory_efficiency_gain_factor=0.10))
F('simplify', 37, 4, 3, 'silesia', C + 'reorient_production', 'INDUSTRY', 'Меньше образцов', 'Fewer Models',
  'На вооружении полторы сотни типов грузовиков, запчасти подходят только к своим. Оставляют два десятка.',
  lambda: [stock(motorized_equipment_1=500), economy(line_change_production_efficiency_factor=0.10), army(attrition=-0.03)])
F('save_fuel', 42, 4, 3, 'hydrogenation', C + 'stockpile_fuel', 'INDUSTRY', 'Экономия горючего', 'Saving Fuel',
  'Грузовики переделывают на дрова, учебные вылеты сокращают, лошадь снова в цене.',
  lambda: [army(army_fuel_consumption_factor=-0.10), build('fuel_silo', Лейпциг=1)])
F('underground', 35, 5, 4, 'committees', C + 'mining_industry', 'INDUSTRY', 'Заводы под землёй', 'Underground Factories',
  'Цеха прячут в штольни. Их долбят узники лагерей, многие умирают раньше, чем пойдёт первый станок.',
  lambda: [economy(industry_air_damage_factor=-0.15, industry_repair_factor=0.10), state(stability_factor=-0.02)])
F('tank_programme', 38, 5, 4, 'committees;simplify', C + 'tank_production', 'INDUSTRY', 'Танковая программа', 'The Tank Programme',
  'В январе 1943 года танкам отдают сталь, рабочих и первую очередь на станки. Остальным видам оружия придётся ждать.',
  lambda: [tech('armor'), build('arms_factory', Нюрнберг=1, Берлин=1)])
F('wonder_weapons', 41, 5, 5, 'save_fuel', 'GFX_focus_GER_wunderwaffe', 'RESEARCH', '«Чудо-оружие»', 'Wonder Weapons',
  'Ракеты и реактивные машины съедают алюминий и лучших инженеров. Войну они не выиграют, но в них верят.',
  lambda: [pp(-50), tech('rocketry', bonus=1.0), economy(research_speed_factor=0.03)])
F('peak', 37, 6, 5, 'underground;tank_programme', C + 'mass_production', 'INDUSTRY', 'Пик производства', 'Peak of Production',
  'Летом 1944 года заводы дают больше оружия, чем когда-либо. Людей и бензина для него уже нет.',
  lambda: economy(industrial_capacity_factory=0.07, production_factory_max_efficiency_factor=0.05))

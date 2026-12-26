"""The war plans of june_front: a branch of the German and of the Soviet tree. See june_focus.py.

One plan of a season excludes the others. A computer player with historical focuses takes the
plan of history, any other computer player picks one at random. The choice of 1941 between Kiev
and Moscow belongs to the events jf_kiev and is not repeated here.
"""
from june_focus import after, army_xp, command, done, fuel, holds_any, lost_any, region, soviets_in, war_support
from june_focus_ger import T as GER
from june_focus_sov import T as SOV

G, C = 'GFX_goal_generic_', 'GFX_focus_generic_'
WEIGHT = 60  # other focuses have 10

# The regions reach back to the Dnieper and Smolensk, because the front of a game is seldom where it was in history.
SOUTH = region((32.4, 48.1, 45.5, 52.2), (33.4, 36.6, 44.3, 46.2), (36.6, 46.5, 42.9, 45.5))
MOSCOW = region((31.5, 40.5, 53.9, 57.5))
LENINGRAD = region((27.5, 36, 57.2, 61.1))
KURSK = region((34, 39, 50, 53.2))
UKRAINE = region((32, 39.5, 46.5, 51))
HUNGARY = region((16.4, 22.5, 45.5, 48.6))
KHARKOV = region((34.5, 38.6, 47.5, 50.7))
DON = region((34.5, 45.5, 46.5, 51.2))
RZHEV = region((30, 35.5, 53.8, 57))
BELGOROD = region((32.5, 38, 48.8, 53.3))
SMOLENSK = region((30, 35, 53, 56))
BELARUS = region((23.3, 31.6, 51.8, 56))
MOLDAVIA = region((25, 31, 43.5, 48.8))
POLAND = region((16, 23.5, 49.5, 54.8))
GERMANY = region((9.5, 16.6, 50.5, 54.6))

# ======== Germany
F, plan = GER.focus, GER.plan
F('okh', 52, 0, 2, '', C + 'commission_uap', 'ARMY_XP', 'Оперативный отдел ОКХ', 'Operations Section of the OKH',
  'Здесь рисуют стрелы на картах. Сил хватает на один большой удар за лето, и куда его направить, спорят до последнего дня.',
  lambda: [army_xp(10), command(20)])
F('blau', 52, 1, 4, 'okh', G + 'occupy_states_ongoing_war', 'ARMY_XP', 'План «Блау»', 'Case Blue',
  'Директива № 41 от 5 апреля 1942 года. Сил на весь фронт больше нет, поэтому летом ударят только на юге: Дон, Волга, кавказская нефть.',
  lambda: [fuel(50000), *plan(150, ('Харьков, Донбасс, Крым, Воронеж, Дон, Сталинград, Кавказ', 'Kharkov, Donbass, Crimea, Voronezh, the Don, Stalingrad, the Caucasus'), SOUTH,
                              attack=0.12, breakthrough=0.10, orders='rush', army_attack_factor=0.05, army_speed_factor=0.10, supply_consumption_factor=-0.05)],
  needs=[after(1942, 4, 1), holds_any('Киев', 'Одесса', 'Кривой Рог', 'Кременчуг', 'Днепропетровск', 'Запорожье', 'Харьков'), *done('panzer_armies')],
  against='zarenkrone nordlicht', ai=WEIGHT)
F('zarenkrone', 50, 1, 4, 'okh', 'GFX_focus_attack_soviet', 'ARMY_XP', 'Операция «Царенкроне»', 'Operation Zarenkrone',
  '«Царская корона»: второй поход на Москву, которого в истории не было. Штаб группы армий «Центр» уверяет, что теперь хватит и зимней одежды, и резервов.',
  lambda: [fuel(30000), *plan(150, ('Смоленск, Вязьма, Ржев, Калуга, Тула, Калинин, Москва', 'Smolensk, Vyazma, Rzhev, Kaluga, Tula, Kalinin, Moscow'), MOSCOW,
                              attack=0.15, breakthrough=0.10, orders='rush', army_attack_factor=0.05, planning_speed=0.25, army_morale_factor=0.05)],
  needs=[after(1942, 4, 1), holds_any('Витебск', 'Орша', 'Могилёв', 'Смоленск', 'Вязьма', 'Ржев', 'Брянск'), *done('winter_clothing')],
  against='blau nordlicht', ai=WEIGHT, side=True)
F('nordlicht', 54, 1, 4, 'okh', C + 'railway_gun', 'ARMY_XP', 'Операция «Нордлихт»', 'Operation Nordlicht',
  '«Северное сияние»: осадные орудия из-под Севастополя везут к Ленинграду, туда же едет Манштейн. В истории штурм сорвало советское наступление у Синявина.',
  lambda: plan(150, ('Псков, Новгород, Луга, Ленинград, Волхов, Тихвин, Выборг', 'Pskov, Novgorod, Luga, Leningrad, Volkhov, Tikhvin, Vyborg'), LENINGRAD,
               attack=0.15, breakthrough=0.10, orders='rush', army_attack_factor=0.05, out_of_supply_factor=-0.10, army_morale_factor=0.05),
  needs=[after(1942, 4, 1), holds_any('Рига', 'Таллин', 'Нарва', 'Псков', 'Остров', 'Луга', 'Новгород'), *done('winter_clothing')],
  against='blau zarenkrone', ai=WEIGHT, side=True)
F('citadel', 51, 2, 4, 'blau|zarenkrone|nordlicht', G + 'army_doctrines', 'ARMY_XP', 'Операция «Цитадель»', 'Operation Citadel',
  'Два удара под основание Курского выступа. Срок переносят ради новых танков, а русские тем временем строят восемь полос обороны.',
  lambda: plan(75, ('Курск, Орёл, Белгород, Сумы, Старый Оскол', 'Kursk, Oryol, Belgorod, Sumy, Stary Oskol'), KURSK,
               attack=0.15, breakthrough=0.15, orders='rush', army_armor_attack_factor=0.10, air_mission_efficiency=0.10),
  needs=[after(1943, 3, 15), holds_any('Орёл', 'Брянск', 'Конотоп', 'Сумы', 'Белгород', 'Харьков', 'Полтава'), *done('panther|tiger')], against='backhand', ai=WEIGHT)
F('backhand', 53, 2, 4, 'blau|zarenkrone|nordlicht', C + 'defensive_reorganization', 'ARMY_XP', 'Удар с тыльной руки', 'Schlag aus der Nachhand',
  'Манштейн предлагает уступить землю, дать русским растянуться и ударить во фланг. Гитлер в истории отказался: он не хотел отдавать Донбасс даже на время.',
  lambda: plan(120, ('Донбасс, Харьков, Полтава, Днепропетровск, Запорожье, низовья Днепра', 'Donbass, Kharkov, Poltava, Dnepropetrovsk, Zaporozhye, the lower Dnieper'), UKRAINE,
               attack=0.10, breakthrough=0.05, defence=0.10, army_org_regain=0.05, army_speed_factor=0.05),
  needs=[after(1943, 3, 15), holds_any('Киев', 'Полтава', 'Днепропетровск', 'Запорожье', 'Харьков', 'Сталино')], against='citadel', ai=WEIGHT, side=True)
F('spring_awakening', 52, 3, 4, 'citadel|backhand', C + 'phoenix', 'ARMY_XP', '«Весеннее пробуждение»', 'Operation Spring Awakening',
  'Последнее большое наступление. Танки СС идут к Балатону, к последней нефти рейха, и тонут в мартовской грязи.',
  lambda: [war_support(0.03), *plan(75, ('вся Венгрия и Братислава', 'all of Hungary and Bratislava'), HUNGARY,
                                    attack=0.15, breakthrough=0.10, orders='rush', army_armor_attack_factor=0.05, army_fuel_consumption_factor=-0.10)],
  needs=soviets_in('Дебрецен', 'Сегед', 'Мишкольц', 'Будапешт', 'Печ', 'Секешфехервар'), ai=WEIGHT)

# ======== The Soviet Union
F, plan = SOV.focus, SOV.plan
F('genshtab', 52, 0, 2, '', C + 'commission', 'ARMY_XP', 'Оперативное управление Генштаба', 'Operations Directorate of the General Staff',
  'Василевский и его офицеры спят по пять часов и трижды в день докладывают обстановку. Каждый большой удар начинается с их карты.',
  lambda: [army_xp(10), command(20)])
F('active_defence', 51, 1, 4, 'genshtab', G + 'defence', 'ARMY_XP', 'Активная оборона', 'Active Defence',
  'Весной 1942 года Ставка ждёт нового удара на Москву и держит резервы там. Удар придёт на юг.',
  lambda: plan(150, ('Смоленск, Вязьма, Ржев, Калуга, Тула, Калинин, Москва', 'Smolensk, Vyazma, Rzhev, Kaluga, Tula, Kalinin, Moscow'), MOSCOW,
               defence=0.10, orders='hold', army_org_regain=0.05, supply_consumption_factor=-0.05),
  needs=after(1942, 3, 15), against='kharkov', ai=WEIGHT)
F('kharkov', 53, 1, 4, 'genshtab', G + 'attack_allies', 'ARMY_XP', 'Харьковское наступление', 'The Kharkov Offensive',
  'Тимошенко обещает взять Харьков двумя клещами. В мае 1942 года наступавшие армии сами попали в окружение у Барвенкова.',
  lambda: plan(75, ('Харьков, Полтава, Белгород, Изюм, Донбасс, Днепропетровск', 'Kharkov, Poltava, Belgorod, Izyum, Donbass, Dnepropetrovsk'), KHARKOV,
               attack=0.12, breakthrough=0.05, army_attack_factor=0.03, army_defence_factor=-0.05),
  needs=[after(1942, 3, 15), lost_any('Харьков', 'Полтава', 'Днепропетровск', 'Сталино')], against='active_defence', ai=WEIGHT, side=True)
F('uranus', 51, 2, 4, 'active_defence|kharkov', G + 'occupy_start_war', 'ARMY_XP', 'Операция «Уран»', 'Operation Uranus',
  'Два фронта бьют по слабым флангам и сходятся за спиной немецкой армии. Важнее всего удержать и внутреннее, и внешнее кольцо.',
  lambda: [SOV.doctrine(), *plan(120, ('Сталинград, Дон, Ростов-на-Дону, Донбасс, Харьков', 'Stalingrad, the Don, Rostov-on-Don, Donbass, Kharkov'), DON,
                                 attack=0.12, breakthrough=0.15, orders='rush', army_attack_factor=0.05, army_speed_factor=0.10, winter_attrition_factor=-0.15)],
  needs=[after(1942, 10, 10), lost_any('Киев', 'Полтава', 'Днепропетровск', 'Запорожье', 'Харьков', 'Сталино', 'Ростов-на-Дону', 'Воронеж', 'Сталинград'),
         *done('tank_corps', 'artillery_offensive')], against='mars', ai=WEIGHT)
F('mars', 53, 2, 4, 'active_defence|kharkov', G + 'position_armies', 'ARMY_XP', 'Операция «Марс»', 'Operation Mars',
  'Жуков хочет срезать Ржевский выступ и открыть дорогу на Смоленск. В истории немцы удар выдержали, и о нём долго молчали.',
  lambda: [SOV.doctrine(), *plan(120, ('Ржев, Вязьма, Сычёвка, Ельня, Смоленск, Витебск', 'Rzhev, Vyazma, Sychyovka, Yelnya, Smolensk, Vitebsk'), RZHEV,
                                 attack=0.17, breakthrough=0.10, orders='rush', army_attack_factor=0.05, winter_attrition_factor=-0.25)],
  needs=[after(1942, 10, 10), lost_any('Минск', 'Витебск', 'Орша', 'Могилёв', 'Смоленск', 'Вязьма', 'Ржев'), *done('tank_corps', 'artillery_offensive')],
  against='uranus', ai=WEIGHT, side=True)
F('rumyantsev', 51, 3, 4, 'uranus|mars', C + 'army_tanks2', 'ARMY_XP', '«Полководец Румянцев»', 'Operation Rumyantsev',
  'Выдержать удар под Курском и сразу ответить. 5 августа 1943 года Москва впервые салютует, за Орёл и Белгород.',
  lambda: plan(120, ('Курск, Орёл, Белгород, Харьков, Сумы, Полтава', 'Kursk, Oryol, Belgorod, Kharkov, Sumy, Poltava'), BELGOROD,
               attack=0.12, breakthrough=0.12, orders='rush', army_attack_factor=0.05, army_speed_factor=0.05),
  needs=[after(1943, 6, 1), lost_any('Полтава', 'Кременчуг', 'Конотоп', 'Сумы', 'Харьков', 'Белгород', 'Курск', 'Орёл', 'Брянск'), *done('breakthrough_artillery')],
  against='suvorov', ai=WEIGHT)
F('suvorov', 53, 3, 4, 'uranus|mars', C + 'army_attack', 'ARMY_XP', 'Операция «Суворов»', 'Operation Suvorov',
  'Главный удар переносят на смоленское направление, к воротам Белоруссии. Леса, болота и пять полос немецкой обороны.',
  lambda: plan(120, ('Смоленск, Ельня, Рославль, Брянск, Витебск, Орша, Могилёв', 'Smolensk, Yelnya, Roslavl, Bryansk, Vitebsk, Orsha, Mogilyov'), SMOLENSK,
               attack=0.15, breakthrough=0.12, orders='rush', army_attack_factor=0.05, planning_speed=0.25),
  needs=[after(1943, 6, 1), lost_any('Витебск', 'Орша', 'Могилёв', 'Смоленск', 'Ельня', 'Рославль', 'Брянск'), *done('breakthrough_artillery')],
  against='rumyantsev', ai=WEIGHT, side=True)
F('bagration', 51, 4, 4, 'rumyantsev|suvorov', C + 'tank_assault', 'ARMY_XP', 'Операция «Багратион»', 'Operation Bagration',
  'Немцы ждут удара на Украине. А в Белоруссии сапёры ночами мостят гати через болота, и танки пойдут там, где их не ждут.',
  lambda: plan(120, ('вся Белоруссия, Вильнюс, Каунас, Даугавпилс', 'all of Belorussia, Vilnius, Kaunas, Daugavpils'), BELARUS,
               attack=0.15, breakthrough=0.15, orders='rush', army_attack_factor=0.05, army_speed_factor=0.10, supply_consumption_factor=-0.05),
  needs=[after(1944, 4, 20), holds_any('Смоленск', 'Гомель', 'Рославль', 'Великие Луки', 'Киев'),
         lost_any('Витебск', 'Орша', 'Могилёв', 'Бобруйск', 'Минск', 'Барановичи', 'Вильнюс', 'Брест'), *done('tank_armies', 'central_staff')],
  against='balkans', ai=WEIGHT)
F('balkans', 53, 4, 4, 'rumyantsev|suvorov', C + 'combined_arms', 'ARMY_XP', 'Ясско-Кишинёвская операция', 'The Jassy-Kishinev Operation',
  'Главный удар на юге: окружить немцев у Кишинёва, вывести Румынию из войны и отнять у рейха нефть Плоешти.',
  lambda: plan(120, ('Одесса, Кишинёв, Яссы, Галац, Плоешти, Бухарест', 'Odessa, Kishinev, Jassy, Galați, Ploiești, Bucharest'), MOLDAVIA,
               attack=0.15, breakthrough=0.15, orders='rush', army_attack_factor=0.05, army_speed_factor=0.10),
  needs=[after(1944, 4, 20), holds_any('Киев', 'Кировоград', 'Николаев', 'Одесса', 'Умань', 'Винница'),
         lost_any('Одесса', 'Кишинёв', 'Бельцы', 'Измаил', 'Яссы', 'Бухарест'), *done('tank_armies')],
  against='bagration', ai=WEIGHT, side=True)
F('vistula_oder', 52, 5, 4, 'bagration|balkans', G + 'army_tanks', 'ARMY_XP', 'Висло-Одерская операция', 'The Vistula-Oder Offensive',
  'С плацдармов на Висле до Одера, пятьсот километров за три недели. До Берлина остаётся шестьдесят.',
  lambda: plan(120, ('вся Польша, Восточная Пруссия, Померания и Силезия', 'all of Poland, East Prussia, Pomerania and Silesia'), POLAND,
               attack=0.12, breakthrough=0.15, orders='rush', army_attack_factor=0.05, army_speed_factor=0.15, supply_consumption_factor=-0.10),
  needs=[holds_any('Брест', 'Белосток', 'Ковель', 'Львов', 'Гродно'), lost_any('Варшава', 'Кёнигсберг', 'Краков', 'Позен', 'Данциг', 'Бреслау')], ai=WEIGHT)
F('berlin', 52, 6, 4, 'vistula_oder', 'GFX_focus_attack_germany', 'ARMY_XP', 'Берлинская операция', 'The Berlin Offensive',
  'Зееловские высоты, прожекторы в глаза обороняющимся, бои за каждый перекрёсток. Дальше только рейхстаг.',
  lambda: [war_support(0.05), *plan(90, ('Берлин, Кюстрин, Штеттин, Котбус, Дрезден, Лейпциг, Магдебург', 'Berlin, Küstrin, Stettin, Cottbus, Dresden, Leipzig, Magdeburg'), GERMANY,
                                    attack=0.15, breakthrough=0.15, orders='rush', army_attack_factor=0.05, army_morale_factor=0.05)],
  needs=[holds_any('Позен', 'Бреслау', 'Штеттин', 'Кюстрин', 'Шнайдемюль', 'Глогау'), lost_any('Берлин')], ai=WEIGHT)

# The historical AI has to be ready for the plans in time
GER.deadlines = {'halt_order': (1942, 1, 25), 'blau': (1942, 4, 15), 'citadel': (1943, 3, 15)}
SOV.deadlines = {'counterblow': (1942, 3, 1), 'active_defence': (1942, 4, 1), 'uranus': (1942, 10, 10), 'rumyantsev': (1943, 6, 1), 'bagration': (1944, 4, 20)}

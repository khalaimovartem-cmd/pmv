"""Technologies, equipment and starting techs of 1914-1922. Data only.

tech.py turns these tables into game files, tech_icons.py draws one icon per
technology. Technologies of one row follow each other; `after` links the first
technology of a row to a technology of another row, `needs` is a further condition.
"""

YEARS = [1914, 1915, 1916, 1917, 1918, 1920, 1922]  # columns of every folder

# folder -> (game folders that show it, Russian name, description, rows)
# The game swaps the armour and air folders depending on DLC, so ours fill both.
FOLDERS = {
    'infantry': (['infantry_folder'], 'Пехота и конница', 'Стрелковое оружие, пулемёты, штурмовые, конные и горные части.',
                 ['Стрелковое оружие', 'Пулемёты и миномёты', 'Штурмовые части', 'Конница', 'Горные войска', 'Егеря и лыжники']),
    'support': (['support_folder'], 'Части обеспечения', 'Сапёры, разведка, медицина, тыл, связь и железные дороги.',
                ['Снаряжение и мастерские', 'Сапёры', 'Разведка', 'Медицина', 'Тыловая служба', 'Связь в войсках',
                 'Полевая жандармерия', 'Железные дороги']),
    'artillery': (['artillery_folder'], 'Артиллерия и химия', 'Полевые, тяжёлые и зенитные орудия, отравляющие газы и противогазы.',
                  ['Полевая артиллерия', 'Тяжёлая артиллерия', 'Противовоздушная оборона', 'Отравляющие газы', 'Защита от газов']),
    'armour': (['nsb_armour_folder', 'armour_folder'], 'Моторы и броня', 'Автомобили, броневики, танки и борьба с ними.',
               ['Броневики', 'Автомобили', 'Тяжёлые танки', 'Лёгкие танки', 'Борьба с танками']),
    'air': (['bba_air_techs_folder', 'air_techs_folder'], 'Авиация', 'Разведчики, истребители, штурмовики и бомбардировщики.',
            ['Разведчики', 'Истребители', 'Штурмовики', 'Бомбардировщики', 'Авиационное дело']),
    'science': (['electronics_folder'], 'Связь и укрепления', 'Радио и телеграф, крепости и окопы, военная наука.',
                ['Телеграф и радио', 'Укрепления', 'Военная наука']),
    'industry': (['industry_folder'], 'Промышленность', 'Военное производство, стройка, добыча сырья и топливо.',
                 ['Станки и технология', 'Военные заводы', 'Рабочие руки', 'Строительство', 'Добыча сырья', 'Топливо']),
}

T = {}


def tech(key, folder, row, year, name, desc, cats, effects='', equipment=(), units=(), cost=1.5, ai=2, after=(), needs=(), extra=''):
    assert key not in T, key
    T[key] = dict(folder=folder, row=row, year=year, name=name, desc=desc, cats=cats.split(), effects=effects.strip(),
                  equipment=list(equipment), units=list(units), cost=cost, ai=ai, after=list(after), needs=list(needs), extra=extra)


# ---------------------------------------------------------------- infantry
A = 'infantry'
tech('nd_rifles_1914', A, 0, 1914, 'Магазинные винтовки',
     'Винтовка с продольно-скользящим затвором и штык. С этим оружием пехота всех армий выходит на войну.',
     'infantry_weapons', '', ['infantry_equipment_0'], ['infantry'], ai=10)
tech('nd_grenades_1915', A, 0, 1915, 'Ручные гранаты',
     'В окопе граната полезнее штыка. Армии переходят от самодельных бомб к заводским гранатам.',
     'infantry_weapons', 'category_light_infantry = { soft_attack = 0.05 breakthrough = 0.05 }')
tech('nd_rifles_1916', A, 0, 1916, 'Ручные пулемёты',
     'Лёгкий пулемёт идёт в атаку вместе с пехотой. Взвод впервые получает собственный источник огня.',
     'infantry_weapons', '', ['nd_infantry_equipment_1916'], cost=2, ai=5)
tech('nd_rifle_grenades_1917', A, 0, 1917, 'Ружейные гранаты',
     'Мортирка на стволе винтовки забрасывает гранату на полторы сотни шагов, прямо в пулемётное гнездо.',
     'infantry_weapons', 'category_light_infantry = { soft_attack = 0.05 hard_attack = 0.05 }')
tech('nd_rifles_1918', A, 0, 1918, 'Пистолеты-пулемёты',
     'Короткое автоматическое оружие под пистолетный патрон для боя в траншее.',
     'infantry_weapons', '', ['nd_infantry_equipment_1918'], cost=2, ai=5)
tech('nd_platoon_tactics_1920', A, 0, 1920, 'Групповая тактика',
     'Отделение строится вокруг ручного пулемёта: одни прижимают противника огнём, другие обходят.',
     'infantry_weapons infantry_tech', 'category_light_infantry = { soft_attack = 0.05 max_organisation = 3 }')
tech('nd_rifles_1922', A, 0, 1922, 'Автоматические винтовки',
     'Опыт войны собран в новых образцах: самозарядные и автоматические винтовки, единые пулемёты.',
     'infantry_weapons', '', ['nd_infantry_equipment_1922'], cost=2.5, ai=4)

tech('nd_machine_guns_1914', A, 1, 1914, 'Станковые пулемёты',
     'Тяжёлый пулемёт с водяным охлаждением останавливает цепь пехоты за минуты. Открывает роты огневой поддержки.',
     'infantry_weapons support_tech', '', units=['fire_support'], ai=5, needs=['nd_support_1914'])
tech('nd_machine_guns_1915', A, 1, 1915, 'Пулемётные роты',
     'Пулемётов вчетверо больше, чем до войны. Их сводят в роты и ставят для перекрёстного огня.',
     'infantry_weapons support_tech', 'fire_support = { defense = 0.15 soft_attack = 0.1 }')
tech('nd_trench_mortars_1916', A, 1, 1916, 'Траншейные миномёты',
     'Бомбомёты и миномёты достают противника там, куда не ляжет снаряд полевой пушки. Открывает миномётные роты.',
     'infantry_weapons support_tech', 'fire_support = { soft_attack = 0.1 breakthrough = 0.15 }', units=['nd_mortar_company'])
tech('nd_light_mortars_1918', A, 1, 1918, 'Лёгкие миномёты',
     'Гладкая труба, опорная плита и двунога. Миномёт системы Стокса переносят три человека.',
     'infantry_weapons support_tech', 'fire_support = { soft_attack = 0.1 breakthrough = 0.15 }\nnd_mortar_company = { soft_attack = 0.15 }')
tech('nd_heavy_mg_1920', A, 1, 1920, 'Крупнокалиберные пулемёты',
     'Пулемёт против самолётов и броневиков, созданный по опыту последних боёв.',
     'infantry_weapons support_tech', 'fire_support = { defense = 0.15 hard_attack = 0.15 ap_attack = 0.5 }')

tech('nd_trench_raids_1915', A, 2, 1915, 'Окопный бой',
     'Ночные поиски, рукопашная, палицы и окопные ножи. Гренадерские взводы учатся чистить траншеи. Открывает навык командующего «Ночные поиски».',
     'infantry_weapons infantry_tech', 'infantry = { fort = { attack = 0.05 } urban = { attack = 0.05 } }', after=['nd_rifles_1914'])
tech('nd_assault_troops_1916', A, 2, 1916, 'Штурмовые отряды',
     'Отборные группы с гранатами и лёгкими орудиями прорывают первую линию. Открывает штурмовые роты и навык командующего «Штурмовые группы».',
     'infantry_weapons infantry_tech', '', ['nd_assault_equipment_1'], ['nd_assault_company'], cost=2, ai=3)
tech('nd_flamethrowers_1917', A, 2, 1917, 'Ранцевые огнемёты',
     'Струя горящей смеси выбивает гарнизоны дотов и подвалов. Открывает огнемётные роты.',
     'infantry_weapons infantry_tech', '', ['nd_flamethrower_equipment_1'], ['nd_flamethrower_company'])
tech('nd_infiltration_1918', A, 2, 1918, 'Тактика просачивания',
     'Штурмовые группы обходят узлы обороны и выходят к батареям. Открывает штурмовые батальоны.',
     'infantry_weapons infantry_tech', 'category_all_infantry = { breakthrough = 0.1 }\nland_reinforce_rate = 0.01', units=['sturmtruppe_battalion'], cost=2, ai=3)

tech('nd_cavalry_1914', A, 3, 1914, 'Строевая конница',
     'Шашка, пика и карабин. Конница ведёт разведку, прикрывает фланги и надеется на атаку в конном строю.',
     'infantry_tech', 'category_cavalry = { breakthrough = 0.05 }', ai=2)
tech('nd_cavalry_1915', A, 3, 1915, 'Спешенный бой',
     'Лошадь только подвозит бойца к полю боя. Дальше кавалерист дерётся как пехотинец.',
     'infantry_tech', 'category_cavalry = { defense = 0.1 soft_attack = 0.05 }')
tech('nd_cavalry_1917', A, 3, 1917, 'Пулемётные тачанки',
     'Станковый пулемёт на рессорной повозке не отстаёт от конного полка.',
     'infantry_tech infantry_weapons', 'category_cavalry = { soft_attack = 0.1 }')
tech('nd_cavalry_1920', A, 3, 1920, 'Конные массы',
     'На широких фронтах конные корпуса и армии снова прорываются в глубокий тыл.',
     'infantry_tech', 'category_cavalry = { max_organisation = 5 breakthrough = 0.1 }')

tech('nd_mountain_troops_1914', A, 4, 1914, 'Горные стрелки',
     'Части, обученные воевать на перевалах, с вьючными обозами и разборными орудиями. Открывает горные батальоны.',
     'mountaineers_tech', '', units=['mountaineers'], ai=1)
tech('nd_mountain_troops_1916', A, 4, 1916, 'Война на ледниках',
     'Штольни в скале, канатные дороги и лыжные команды в Альпах и Карпатах.',
     'mountaineers_tech', 'mountaineers = { mountain = { attack = 0.05 defence = 0.05 } max_organisation = 5 }', ai=1)
tech('nd_mountain_troops_1918', A, 4, 1918, 'Горные штурмовые роты',
     'Горные части осваивают приёмы штурмовых групп и захватывают вершины с ходу.',
     'mountaineers_tech', 'mountaineers = { soft_attack = 0.05 mountain = { attack = 0.05 } }', ai=1)

tech('nd_hunters_1915', A, 5, 1915, 'Охотничьи команды',
     'Добровольцы ходят за линию фронта лесами и болотами Полесья. Открывает егерские роты.',
     'infantry_tech recon_tech', '', units=['nd_hunter_company'], ai=2)
tech('nd_ski_1916', A, 5, 1916, 'Лыжные команды',
     'Белые халаты и лыжи держат оборону зимой и в горах. Открывает лыжные роты.',
     'infantry_tech mountaineers_tech', '', units=['nd_ski_company'], ai=1)
tech('nd_hunters_1918', A, 5, 1918, 'Партизанские отряды',
     'Рейды по тылам: мосты, склады и телефонные линии.',
     'infantry_tech recon_tech', 'nd_hunter_company = { forest = { attack = 0.05 } marsh = { attack = 0.05 } soft_attack = 0.1 }\n'
     'nd_ski_company = { hills = { attack = 0.05 } mountain = { attack = 0.05 } }', ai=1)

# ---------------------------------------------------------------- support
A = 'support'
tech('nd_support_1914', A, 0, 1914, 'Войсковое имущество',
     'Шанцевый инструмент, палатки, повозки, телефонный провод и походные кухни.',
     'support_tech', '', ['support_equipment_1'], cost=1, ai=10)
tech('nd_maintenance_1915', A, 0, 1915, 'Полевые мастерские',
     'Орудия и автомобили чинят рядом с фронтом, трофеи возвращают в строй. Открывает ремонтные роты.',
     'support_tech maintenance_company_tech', '', units=['maintenance_company'], ai=1)
tech('nd_maintenance_1917', A, 0, 1917, 'Армейские ремонтные парки',
     'Мастерские с собственными станками и складом частей.',
     'support_tech maintenance_company_tech', 'maintenance_company = { equipment_capture_factor = 0.05 reliability_factor = 0.05 }', ai=1)

tech('nd_engineers_1914', A, 1, 1914, 'Сапёрные роты',
     'Сапёры роют окопы, ставят проволоку, взрывают и наводят мосты. Открывает сапёрные и понтонные роты.',
     'support_tech engineers_tech', '', units=['engineer', 'nd_pontoon_company'], ai=5, needs=['nd_support_1914'])
tech('nd_engineers_1915', A, 1, 1915, 'Проволочные заграждения',
     'Колючая проволока в несколько рядов держит атакующих под пулемётным огнём.',
     'support_tech engineers_tech', 'engineer = { entrenchment = 0.5 }')
tech('nd_engineers_1916', A, 1, 1916, 'Блиндажи и минная война',
     'Убежища на глубине восьми метров и подкопы под чужие траншеи. Открывает минно-подрывные роты.',
     'support_tech engineers_tech', 'engineer = { entrenchment = 0.5 fort = { attack = 0.1 defence = 0.1 } }', units=['nd_mining_company'])
tech('nd_engineers_1918', A, 1, 1918, 'Понтонные парки',
     'Готовые понтоны и штурмовые мостики переправляют дивизию за ночь.',
     'support_tech engineers_tech', 'engineer = { river = { attack = 0.1 } }\nnd_pontoon_company = { river = { attack = 0.1 movement = 0.1 } }')

tech('nd_recon_1914', A, 2, 1914, 'Войсковая разведка',
     'Конные разъезды и самокатчики ищут противника впереди колонн. Открывает разведывательные роты.',
     'support_tech recon_tech', '', units=['recon'], ai=2, needs=['nd_support_1914'])
tech('nd_recon_1916', A, 2, 1916, 'Аэростаты наблюдения',
     'С привязного аэростата видно на десятки километров, а телефон сразу передаёт цели батареям.',
     'support_tech recon_tech', 'category_recon = { recon = 1 }')
tech('nd_recon_1918', A, 2, 1918, 'Аэрофотосъёмка',
     'Каждая траншея и батарея нанесены на карту по снимкам. Карты обновляют ежедневно.',
     'support_tech recon_tech', 'category_recon = { recon = 1 }')

tech('nd_hospital_1914', A, 3, 1914, 'Полевые госпитали',
     'Перевязочные отряды, лазареты и санитарные поезда. Открывает полевые госпитали.',
     'support_tech hospital_tech', '', units=['field_hospital'], ai=2, needs=['nd_support_1914', 'nd_trucks_1914'])
tech('nd_hospital_1916', A, 3, 1916, 'Сортировка раненых',
     'Раненых делят по срочности и оперируют ближе к фронту. Прививки сдерживают тиф и столбняк.',
     'support_tech hospital_tech', 'field_hospital = { casualty_trickleback = 0.1 experience_loss_factor = -0.1 }', ai=1)
tech('nd_hospital_1918', A, 3, 1918, 'Переливание крови',
     'Консервированная кровь и передвижной рентген спасают тех, кого раньше не успевали довезти.',
     'support_tech hospital_tech', 'field_hospital = { casualty_trickleback = 0.1 experience_loss_factor = -0.1 }', ai=1)

tech('nd_logistics_1915', A, 4, 1915, 'Армейские обозы',
     'Этапные роты, склады и расписание подвоза. Открывает роты снабжения.',
     'support_tech logistics_tech', '', units=['logistics_company'], ai=3, needs=['nd_support_1914', 'nd_trucks_1914'])
tech('nd_logistics_1916', A, 4, 1916, 'Узкоколейки',
     'Лёгкие полевые дороги с колеёй 60 см доходят почти до самых окопов.',
     'support_tech logistics_tech', 'logistics_company = { supply_consumption_factor = -0.1 }')
tech('nd_logistics_1918', A, 4, 1918, 'Автомобильный подвоз',
     'Колонны грузовиков возят снаряды круглые сутки, когда железная дорога перерезана.',
     'support_tech logistics_tech', 'logistics_company = { supply_consumption_factor = -0.05 fuel_consumption_factor = -0.05 }')

tech('nd_signals_1915', A, 5, 1915, 'Полевой телефон',
     'Провод связывает штаб полка с ротами и батареями. Открывает роты связи.',
     'support_tech signal_company_tech', '', units=['signal_company'], ai=2, needs=['nd_support_1914', 'nd_trucks_1914'])
tech('nd_signals_1917', A, 5, 1917, 'Искровые станции',
     'Переносные радиостанции и подслушивание чужих линий.',
     'support_tech signal_company_tech', 'signal_company = { initiative = 0.06 }', ai=1)
tech('nd_signals_1920', A, 5, 1920, 'Радиотелефон',
     'Голосовая связь между штабами без проводов.',
     'support_tech signal_company_tech', 'signal_company = { initiative = 0.06 }', ai=1)

tech('nd_police_1915', A, 6, 1915, 'Полевая жандармерия',
     'Жандармы ловят дезертиров, регулируют движение и держат порядок в тылу. Открывает роты военной полиции.',
     'support_tech military_police_tech', '', units=['military_police'], ai=1, needs=['nd_support_1914'])
tech('nd_police_1917', A, 6, 1917, 'Заградительные отряды',
     'По мере усталости армий тылу нужно всё больше караулов.',
     'support_tech military_police_tech', 'military_police = { suppression_factor = 0.1 }', ai=1)

tech('nd_trains_1914', A, 7, 1914, 'Воинские эшелоны',
     'Мобилизация идёт по железнодорожному расписанию, составленному за годы до войны.',
     'train_tech', '', ['train_equipment_1'], ai=10)
tech('nd_armoured_train_1915', A, 7, 1915, 'Бронепоезда',
     'Обшитый сталью состав с пушками и пулемётами. На Восточном фронте он на своём месте.',
     'train_tech', '', ['train_equipment_3'], ai=1, extra='allow_branch = { has_dlc = "No Step Back" }')
tech('nd_railway_gun_1916', A, 7, 1916, 'Железнодорожные орудия',
     'Морские стволы на железнодорожных транспортёрах бьют по крепостям и узловым станциям.',
     'train_tech artillery', '', ['railway_gun_equipment_1'], cost=2, ai=0.3)
tech('nd_wartime_train_1917', A, 7, 1917, 'Упрощённые паровозы',
     'Паровозы и вагоны строят без лишних деталей, лишь бы быстрее.',
     'train_tech', '', ['train_equipment_2'], ai=2)

# ---------------------------------------------------------------- artillery
A = 'artillery'
ART = 'artillery mio_cat_all_artillery_equipment mio_cat_artillery'
tech('nd_field_guns_1914', A, 0, 1914, 'Скорострельные пушки',
     'Полевая пушка калибра 75–77 мм с откатом ствола делает до пятнадцати выстрелов в минуту.',
     ART, '', ['artillery_equipment_1'], ai=10)
tech('nd_shells_1915', A, 0, 1915, 'Фугасные снаряды',
     'Против окопов шрапнель почти бесполезна. Заводы переходят на фугасную гранату.',
     ART, 'artillery = { soft_attack = 0.05 }\nartillery_brigade = { soft_attack = 0.1 }\nfield_guns = { soft_attack = 0.05 }', ai=4)
tech('nd_field_guns_1916', A, 0, 1916, 'Полевые орудия 1916 года',
     'Удлинённые стволы, больший угол возвышения и дальность под десять километров.',
     ART, '', ['nd_artillery_equipment_1916'], cost=2, ai=5)
tech('nd_creeping_barrage_1917', A, 0, 1917, 'Огневой вал',
     'Стена разрывов движется перед пехотой по часам, сто метров за несколько минут.',
     ART, 'artillery = { soft_attack = 0.05 }\nartillery_brigade = { soft_attack = 0.1 }\nfield_guns = { soft_attack = 0.05 }', ai=3)
tech('nd_field_guns_1918', A, 0, 1918, 'Полевые орудия 1918 года',
     'Новые пушки и лёгкие гаубицы на общем лафете с дальнобойными снарядами.',
     ART, '', ['nd_artillery_equipment_1918'], cost=2, ai=5)
tech('nd_sound_ranging_1920', A, 0, 1920, 'Звуковая разведка',
     'Микрофоны и секундомеры находят чужую батарею по звуку выстрела.',
     ART, 'artillery = { soft_attack = 0.05 }\nartillery_brigade = { soft_attack = 0.1 }', ai=2)
tech('nd_field_guns_1922', A, 0, 1922, 'Послевоенные орудия',
     'Раздвижные станины, широкий угол обстрела и первые опыты с механической тягой.',
     ART, '', ['nd_artillery_equipment_1922'], cost=2.5, ai=3)

tech('nd_heavy_howitzers_1914', A, 1, 1914, 'Тяжёлые гаубицы',
     'Пятнадцатисантиметровые гаубицы в корпусах. Их значение поняли не все армии.',
     ART, 'artillery_brigade = { soft_attack = 0.05 fort = { attack = 0.05 } }\nartillery = { fort = { attack = 0.05 } }', ai=3)
tech('nd_siege_mortars_1915', A, 1, 1915, 'Осадные мортиры',
     'Мортиры калибра 305 и 420 мм ломают бетон лучших крепостей.',
     ART, 'artillery_brigade = { fort = { attack = 0.1 } }\nartillery = { fort = { attack = 0.1 } }', ai=2)
tech('nd_drumfire_1916', A, 1, 1916, 'Ураганный огонь',
     'Многодневная подготовка с тысячами орудий на узком участке. Открывает навык командующего «Ураганный огонь».',
     ART, 'artillery_brigade = { soft_attack = 0.1 }\nartillery = { soft_attack = 0.05 }', ai=2)
tech('nd_surprise_fire_1918', A, 1, 1918, 'Внезапная огневая подготовка',
     'Короткий удар без пристрелки по штабам, батареям и узлам связи. Метод полковника Брухмюллера.',
     ART, 'artillery_brigade = { breakthrough = 0.15 }\nartillery = { breakthrough = 0.1 }', cost=2, ai=2)

AA = 'cat_anti_air artillery mio_cat_all_artillery_equipment'
tech('nd_aa_guns_1915', A, 2, 1915, 'Зенитные орудия',
     'Полевую пушку поднимают на тумбу, чтобы достать аэроплан.',
     AA, 'enable_building = { building = anti_air_building level = 5 }', ['nd_anti_air_equipment_1915'],
     ai=1, after=['nd_field_guns_1914'])
tech('nd_aa_guns_1917', A, 2, 1917, 'Зенитные батареи',
     'Специальные длинноствольные орудия с приборами для определения высоты.',
     AA, '', ['nd_anti_air_equipment_1917'], cost=2, ai=1)
tech('nd_searchlights_1918', A, 2, 1918, 'Прожекторы и звукоулавливатели',
     'Ночные бомбардировщики ловят лучом и слухом.',
     AA, 'category_anti_air = { air_attack = 0.1 }\nstatic_anti_air_damage_factor = 0.1\nstatic_anti_air_hit_chance_factor = 0.1', ai=1)

tech('nd_gas_1915', A, 3, 1915, 'Газобаллонная атака',
     'Хлор выпускают из баллонов по ветру. Впервые на Восточном фронте в больших масштабах применён у Болимова. Открывает химические роты и навык командующего «Газовая атака».',
     'artillery', '', ['nd_gas_equipment_1'], ['nd_gas_company'], ai=2)
tech('nd_gas_1916', A, 3, 1916, 'Химические снаряды',
     'Фосген и дифосген доставляют снарядами, и ветер больше не важен.',
     'artillery', 'artillery = { soft_attack = 0.05 }\nartillery_brigade = { soft_attack = 0.1 }\nnd_gas_company = { soft_attack = 0.15 }', ai=2)
tech('nd_gas_1917', A, 3, 1917, 'Иприт',
     'Горчичный газ поражает кожу и надолго заражает местность.',
     'artillery', 'artillery = { soft_attack = 0.05 }\nartillery_brigade = { soft_attack = 0.05 fort = { attack = 0.05 } }\nnd_gas_company = { soft_attack = 0.15 fort = { attack = 0.05 } }', ai=2)

tech('nd_masks_1915', A, 4, 1915, 'Марлевые повязки',
     'Первая защита от хлора, повязка с пропиткой из гипосульфита.',
     'infantry_tech', 'category_all_infantry = { defense = 0.02 }', cost=1, ai=2)
tech('nd_masks_1916', A, 4, 1916, 'Угольные противогазы',
     'Активированный уголь Николая Зелинского поглощает почти любой газ.',
     'infantry_tech', 'category_all_infantry = { defense = 0.03 }', ai=2)
tech('nd_masks_1917', A, 4, 1917, 'Коробчатые противогазы',
     'Герметичная маска, сменный фильтр и защитные накидки от иприта.',
     'infantry_tech', 'category_all_infantry = { defense = 0.05 }', ai=2)

# ---------------------------------------------------------------- armour
A = 'armour'
CAR = 'motorized_equipment cat_armored_cars'
TANK = 'armor cat_heavy_armor mio_cat_tech_all_armor_and_modules mio_cat_tech_heavy_armor_and_modules'
LTANK = 'armor cat_light_armor mio_cat_tech_all_armor_and_modules mio_cat_tech_light_armor_and_modules'


def template(unit, name, n):
    cells = ' '.join(f'{unit} = {{ x = 0 y = {i} }}' for i in range(n))
    return (f'on_research_complete_limit = {{ NOT = {{ has_template_containing_unit = {unit} }} }}\n'
            f'on_research_complete = {{ division_template = {{ name = "{name}" regiments = {{ {cells} }} }} }}')


tech('nd_armoured_car_1914', A, 0, 1914, 'Броневые автомобили',
     'Легковое шасси, стальной кузов и пулемёт в башне. Открывает производство броневиков.',
     CAR, '', ['gw_armored_car_equipment'], ['armored_car_recon'], ai=1)
tech('nd_armoured_car_1916', A, 0, 1916, 'Двухбашенные броневики',
     'Второй пост управления и две пулемётные башни. Машина уходит из-под огня задним ходом.',
     CAR, '', ['nd_armored_car_equipment_1916'], ai=1)
tech('nd_armoured_car_1920', A, 0, 1920, 'Пушечные броневики',
     'Орудие в башне, усиленное шасси и броня против бронебойной пули.',
     CAR, '', ['nd_armored_car_equipment_1920'], ai=1)

tech('nd_trucks_1914', A, 1, 1914, 'Военные грузовики',
     'Трёхтонка с цепной передачей. Автомобили по мобилизации собирают у частных владельцев.',
     'motorized_equipment mio_cat_tech_all_motorized_mechanized', '', ['motorized_equipment_0'], ai=4)
tech('nd_truck_columns_1916', A, 1, 1916, 'Автомобильные колонны',
     'Опыт Вердена: тысячи машин на одной дороге, ремонт на ходу, движение по часам.',
     'motorized_equipment', 'motorized = { hardness = 1.0 }\nlogistics_company = { supply_consumption_factor = -0.05 }', ai=1)
tech('nd_motor_infantry_1918', A, 1, 1918, 'Пехота на грузовиках',
     'Резервы перебрасывают к прорыву за одну ночь. Открывает моторизованную пехоту.',
     'motorized_equipment mio_cat_tech_all_motorized_mechanized', template('motorized', 'Моторизованный полк', 3),
     ['motorized_equipment_1'], ['motorized', 'mot_fire_support'], cost=2, ai=1)

tech('nd_heavy_tank_1916', A, 2, 1916, 'Сухопутные броненосцы',
     'Ромбовидная машина в тридцать тонн переползает траншеи и давит проволоку. Открывает тяжёлые танки.',
     TANK, template('heavy_armor', 'Тяжёлый танковый полк', 2), ['nd_heavy_tank_equipment_1916'], cost=3, ai=1)
tech('nd_tank_tactics_1917', A, 2, 1917, 'Массированное применение танков',
     'Сотни машин на узком фронте, без артиллерийской подготовки. Урок Камбре.',
     TANK, 'category_all_armor = { breakthrough = 0.1 max_organisation = 2 }', cost=2, ai=1)
tech('nd_heavy_tank_1918', A, 2, 1918, 'Танки прорыва',
     'Мощнее мотор, толще броня, один водитель вместо четырёх.',
     TANK, '', ['nd_heavy_tank_equipment_1918'], cost=2.5, ai=1)

tech('nd_light_tank_1918', A, 3, 1918, 'Лёгкие танки',
     'Вращающаяся башня, мотор сзади, два человека экипажа. Так будут выглядеть все танки будущего.',
     LTANK, template('light_armor', 'Лёгкий танковый полк', 2), ['nd_light_tank_equipment_1918'],
     cost=2.5, ai=1, after=['nd_tank_tactics_1917'])
tech('nd_light_tank_1922', A, 3, 1922, 'Послевоенные танки',
     'Подрессоренная ходовая часть и скорость, с которой танк уже обгоняет пехоту.',
     LTANK, '', ['nd_light_tank_equipment_1922'], cost=2.5, ai=1)

tech('nd_anti_tank_1917', A, 4, 1917, 'Бронебойные пули',
     'Пуля со стальным сердечником и пушки на прямой наводке в первой линии.',
     'infantry_weapons cat_anti_tank', 'category_all_infantry = { ap_attack = 1 hard_attack = 0.15 }', ai=1)
tech('nd_anti_tank_1918', A, 4, 1918, 'Противотанковые ружья',
     'Тринадцатимиллиметровое ружьё пробивает борт танка с сотни метров.',
     'infantry_weapons cat_anti_tank', 'category_all_infantry = { ap_attack = 1 hard_attack = 0.25 }', ai=1)

# ---------------------------------------------------------------- air
A = 'air'
AIR = 'light_air air_equipment'
FIG = AIR + ' light_fighter mio_cat_all_light_fighter_and_modules mio_cat_all_light_aircraft_and_modules'
CAS = AIR + ' cas_bomber mio_cat_all_cas_and_modules mio_cat_all_light_aircraft_and_modules'
BOM = 'medium_air air_equipment tactical_bomber mio_cat_all_medium_aircraft_and_modules'
tech('nd_recon_plane_1914', A, 0, 1914, 'Аэропланы-разведчики',
     'Невооружённый аэроплан с наблюдателем. Именно он нашёл армию Самсонова.',
     AIR + ' cat_scout_plane', '', ['nd_recon_plane_1914_equipment'], ai=1)
tech('nd_recon_plane_1916', A, 0, 1916, 'Корректировщики огня',
     'Двухместный биплан с радиопередатчиком наводит артиллерию и отстреливается от истребителей.',
     AIR + ' cat_scout_plane', '', ['nd_recon_plane_1916_equipment'], ai=1)

tech('nd_fighter_1915', A, 1, 1915, 'Первые истребители',
     'Одноместный моноплан с пулемётом. Весной 1915 года в воздухе начинается охота.',
     FIG, '', ['nd_fighter_1915_equipment'], ai=1, after=['nd_recon_plane_1914'])
tech('nd_fighter_1916', A, 1, 1916, 'Бипланы-истребители',
     'Манёвренный биплан быстро вытесняет монопланы.',
     FIG, '', ['nd_fighter_1916_equipment'], ai=1)
tech('nd_fighter_1917', A, 1, 1917, 'Истребители 1917 года',
     'Два синхронных пулемёта и ротативный мотор. Время больших асов.',
     FIG, '', ['nd_fighter_1917_equipment'], ai=1)
tech('nd_fighter_1918', A, 1, 1918, 'Высотные истребители',
     'Мотор в 185 лошадиных сил и толстый профиль крыла.',
     FIG, '', ['nd_fighter_1918_equipment'], ai=1)
tech('nd_fighter_1922', A, 1, 1922, 'Истребители 1922 года',
     'Мотор в триста сил, скорость за двести сорок километров в час.',
     FIG, '', ['nd_fighter_1922_equipment'], ai=1)

tech('nd_attack_plane_1917', A, 2, 1917, 'Самолёты поля боя',
     'Лёгкие двухместные машины идут над траншеями и бросают связки гранат.',
     CAS, '', ['nd_attack_plane_1917_equipment'], ai=1, after=['nd_fighter_1916'])
tech('nd_attack_plane_1918', A, 2, 1918, 'Бронештурмовики',
     'Мотор и экипаж прикрыты стальной коробкой.',
     CAS, '', ['nd_attack_plane_1918_equipment'], ai=1)

tech('nd_bomber_1914', A, 3, 1914, 'Воздушные корабли',
     'Четырёхмоторный «Илья Муромец» Игоря Сикорского поднимает полтонны бомб. Таких машин нет ни у кого.',
     BOM, '', ['nd_bomber_1914_equipment'], cost=2, ai=0.5)
tech('nd_bomber_1916', A, 3, 1916, 'Бомбардировщики 1916',
     'Дальние машины с бомбовой нагрузкой в триста килограммов.',
     BOM, '', ['nd_bomber_1916_equipment'], cost=2, ai=1)
tech('nd_bomber_1918', A, 3, 1918, 'Ночные бомбардировщики',
     'Гиганты для ночных налётов на заводы и узловые станции.',
     BOM, '', ['nd_bomber_1918_equipment'], cost=2, ai=1)
tech('nd_bomber_1922', A, 3, 1922, 'Дальние бомбардировщики',
     'Машины, способные пересечь океан, и стройная теория воздушной войны.',
     BOM, '', ['nd_bomber_1922_equipment'], cost=2.5, ai=1)

tech('nd_synchroniser_1915', A, 4, 1915, 'Синхронизатор',
     'Пулемёт стреляет сквозь вращающийся винт и не задевает лопасти.',
     FIG, 'category_fighter = { air_attack = 0.1 }', ai=1)
tech('nd_aero_engines_1916', A, 4, 1916, 'Авиационные моторы',
     'Рядные и ротативные двигатели мощнее ста пятидесяти сил.',
     'light_air medium_air air_equipment cat_air_engine', 'category_fighter = { maximum_speed = 0.05 }\ncategory_tac_bomber = { maximum_speed = 0.05 }', ai=1)
tech('nd_formation_flying_1917', A, 4, 1917, 'Групповой воздушный бой',
     'Одиночек сменяют эскадрильи с чётким строем и сигналами ведущего.',
     'light_air air_equipment', 'category_fighter = { air_agility = 0.05 air_defence = 0.05 }', ai=1)
tech('nd_metal_airframe_1920', A, 4, 1920, 'Цельнометаллический планёр',
     'Гофрированный дюралюминий вместо дерева и полотна.',
     'light_air medium_air air_equipment', 'category_fighter = { air_defence = 0.1 }\ncategory_tac_bomber = { air_defence = 0.1 }', ai=1)

# ---------------------------------------------------------------- science
A = 'science'
tech('nd_telegraph_1914', A, 0, 1914, 'Военный телеграф',
     'Аппараты Юза и Морзе связывают ставку с армиями.',
     'electronics', 'coordination_bonus = 0.01', cost=1)
tech('nd_radio_intercept_1915', A, 0, 1915, 'Радиоперехват',
     'Приказы, посланные открытым текстом, стоили армии под Танненбергом. Теперь эфир слушают все.',
     'electronics decryption_tech encryption_tech', 'land_reinforce_rate = 0.01')
tech('nd_vacuum_tubes_1917', A, 0, 1917, 'Радиолампы',
     'Ламповые передатчики легче искровых и дают чистый сигнал.',
     'electronics', 'coordination_bonus = 0.02')
tech('nd_radio_network_1920', A, 0, 1920, 'Радиосеть',
     'Станции штабов работают по единому расписанию на своих волнах.',
     'electronics', 'land_reinforce_rate = 0.02')

FORT = 'cat_fortification construction_tech'
tech('nd_fortresses_1914', A, 1, 1914, 'Крепостные пояса',
     'Форты из кирпича и бетона вокруг Перемышля, Кёнигсберга, Кракова и Осовца.',
     FORT, 'bunker_max_level_terrain_limit = 1\ncoastal_bunker_max_level_terrain_limit = 1')
tech('nd_trench_lines_1915', A, 1, 1915, 'Сплошные линии окопов',
     'Ходы сообщения, траверсы и вторая линия. Фронт зарывается в землю.',
     FORT, 'category_all_infantry = { defense = 0.05 }', ai=3)
tech('nd_pillboxes_1916', A, 1, 1916, 'Железобетонные доты',
     'Низкие бетонные точки с перекрёстным огнём заменяют большие форты.',
     FORT, 'bunker_max_level_terrain_limit = 1\nproduction_speed_bunker_factor = 0.1')
tech('nd_defence_in_depth_1917', A, 1, 1917, 'Оборона в глубину',
     'Слабая передовая, узлы сопротивления и готовые к контратаке резервы.',
     FORT, 'category_all_infantry = { defense = 0.05 }\nland_reinforce_rate = 0.01', cost=2, ai=3)
tech('nd_fortified_regions_1920', A, 1, 1920, 'Укреплённые районы',
     'Цепь долговременных точек вдоль границы с постоянным гарнизоном.',
     FORT, 'bunker_max_level_terrain_limit = 1\ncoastal_bunker_max_level_terrain_limit = 1')

tech('nd_war_science_1914', A, 2, 1914, 'Военные академии',
     'Генеральные штабы, полигоны и опытные мастерские.',
     'computing_tech electronics', 'research_speed_factor = 0.03', cost=1.5, ai=5)
tech('nd_war_science_1915', A, 2, 1915, 'Научные комитеты',
     'Химики, физики и врачи получают военные заказы.',
     'computing_tech electronics', 'research_speed_factor = 0.03', cost=2, ai=5)
tech('nd_war_science_1917', A, 2, 1917, 'Опытные лаборатории',
     'Аэродинамические трубы, химические институты, испытательные станции.',
     'computing_tech electronics', 'research_speed_factor = 0.04', cost=2, ai=5)
tech('nd_war_science_1920', A, 2, 1920, 'Изучение опыта войны',
     'Комиссии разбирают архивы и пишут новые уставы.',
     'computing_tech electronics', 'research_speed_factor = 0.04', cost=2, ai=3)

# ---------------------------------------------------------------- industry
A = 'industry'
IND = 'industry cat_production'
tech('nd_machine_tools_1914', A, 0, 1914, 'Точные станки',
     'Токарные и фрезерные станки с допусками в сотые доли миллиметра.',
     IND, 'production_factory_max_efficiency_factor = 0.05', ai=4)
tech('nd_shell_lines_1915', A, 0, 1915, 'Снарядные линии',
     'Работу делят на простые операции, которым учат за неделю.',
     IND, 'production_factory_start_efficiency_factor = 0.05\nline_change_production_efficiency_factor = 0.1', ai=4)
tech('nd_standard_parts_1916', A, 0, 1916, 'Взаимозаменяемые детали',
     'Единые калибры позволяют собирать винтовку из частей с разных заводов.',
     IND, 'production_factory_max_efficiency_factor = 0.1', cost=2, ai=4)
tech('nd_electric_drive_1918', A, 0, 1918, 'Электропривод цехов',
     'Каждому станку свой мотор вместо общего вала под потолком.',
     IND, 'production_factory_efficiency_gain_factor = 0.1', cost=2, ai=3)
tech('nd_conveyor_1920', A, 0, 1920, 'Конвейер',
     'Сборка движется мимо рабочего. Американский метод приходит в Европу.',
     IND, 'production_factory_max_efficiency_factor = 0.1', cost=2.5, ai=3)

tech('nd_war_industry_1915', A, 1, 1915, 'Военные заказы',
     'Частные заводы переходят на снаряды, шинели и повозки.',
     IND, 'industrial_capacity_factory = 0.1', cost=2, ai=6, after=['nd_machine_tools_1914'])
tech('nd_war_industry_1916', A, 1, 1916, 'Промышленная мобилизация',
     'Программа Гинденбурга, особые совещания и военно-промышленные комитеты.',
     IND, 'industrial_capacity_factory = 0.1', cost=2, ai=6)
tech('nd_war_industry_1918', A, 1, 1918, 'Тотальная экономика',
     'Государство распределяет сталь, уголь и рабочих. Всё для фронта.',
     IND, 'industrial_capacity_factory = 0.1', cost=2.5, ai=5)
tech('nd_war_industry_1922', A, 1, 1922, 'Планирование промышленности',
     'Военный опыт управления хозяйством остаётся и в мирное время.',
     IND, 'industrial_capacity_factory = 0.1\nglobal_building_slots_factor = 0.1', cost=2.5, ai=4)

tech('nd_women_workers_1915', A, 2, 1915, 'Женщины на заводах',
     'Мужчины на фронте, и у станка их заменяют женщины.',
     IND, 'conscription = 0.005', ai=3)
tech('nd_labour_service_1917', A, 2, 1917, 'Трудовая повинность',
     'Закон о вспомогательной службе прикрепляет рабочих к военным заводам.',
     IND, 'conscription = 0.005\nproduction_factory_start_efficiency_factor = 0.05', ai=2)

BUILD = 'industry construction_tech'
tech('nd_construction_1914', A, 3, 1914, 'Железобетон',
     'Новый материал для мостов, цехов и крепостей.',
     BUILD, 'production_speed_buildings_factor = 0.05\nindustry_repair_factor = 0.05', ai=3)
tech('nd_construction_1916', A, 3, 1916, 'Военно-строительные дружины',
     'Дороги, склады и аэродромы строят целыми рабочими армиями.',
     BUILD, 'production_speed_buildings_factor = 0.1\nindustry_repair_factor = 0.1', ai=3)
tech('nd_construction_1920', A, 3, 1920, 'Механизация стройки',
     'Экскаваторы, бетономешалки и подъёмные краны.',
     BUILD, 'production_speed_buildings_factor = 0.1\nglobal_building_slots_factor = 0.1', cost=2, ai=3)

MINE = 'industry excavation_tech'
tech('nd_mining_1914', A, 4, 1914, 'Пневматические молотки',
     'Сжатый воздух ускоряет проходку в шахтах Рура, Силезии и Донбасса.',
     MINE, 'local_resources_factor = 0.05', ai=3)
tech('nd_mining_1916', A, 4, 1916, 'Заменители сырья',
     'Блокада заставляет искать замену меди, каучуку и селитре.',
     MINE, 'local_resources_factor = 0.1', ai=3)
tech('nd_mining_1918', A, 4, 1918, 'Электрические врубовые машины',
     'Уголь режет машина, а не кайло.',
     MINE, 'local_resources_factor = 0.1\nlocal_resources_coal_factor = 0.05', cost=2, ai=2)
tech('nd_mining_1922', A, 4, 1922, 'Открытые разработки',
     'Паровые экскаваторы снимают целые пласты.',
     MINE, 'local_resources_factor = 0.1', cost=2, ai=2)

FUEL = 'industry cat_synth_oil'
tech('nd_fuel_depots_1915', A, 5, 1915, 'Нефтехранилища',
     'Железные резервуары у портов и станций. Открывает постройку хранилищ топлива.',
     FUEL, 'enable_building = { building = fuel_silo level = 3 }', cost=1, ai=1)
tech('nd_refining_1917', A, 5, 1917, 'Перегонка нефти',
     'Крекинг даёт из бочки нефти вдвое больше бензина.',
     FUEL, 'fuel_gain_factor = 0.2\nfuel_gain_factor_from_states = 0.1', cost=2, ai=1)

# ---------------------------------------------------------------- equipment
# id -> (kind, year, Russian name, short name, stats). Bases are in tech.py.
EQUIPMENT = {
    'nd_infantry_equipment_1916': ('infantry', 1916, 'Винтовки и ручные пулемёты', 'Оружие 1916 г.',
        'defense = 24 breakthrough = 2.5 soft_attack = 4.5 hard_attack = 0.7 ap_attack = 2 build_cost_ic = 0.47'),
    'nd_infantry_equipment_1918': ('infantry', 1918, 'Пистолеты-пулемёты и ручные пулемёты', 'Оружие 1918 г.',
        'defense = 27 breakthrough = 4 soft_attack = 6 hard_attack = 1 ap_attack = 4 build_cost_ic = 0.52'),
    'nd_infantry_equipment_1922': ('infantry', 1922, 'Автоматические винтовки', 'Оружие 1922 г.',
        'defense = 30 breakthrough = 5 soft_attack = 7.5 hard_attack = 1.2 ap_attack = 5 build_cost_ic = 0.56'),
    'nd_artillery_equipment_1916': ('artillery', 1916, 'Полевые орудия обр. 1916 года', 'Орудия 1916 г.',
        'defense = 12 breakthrough = 12 soft_attack = 29 hard_attack = 2.5 ap_attack = 6 build_cost_ic = 3.7'),
    'nd_artillery_equipment_1918': ('artillery', 1918, 'Полевые орудия обр. 1918 года', 'Орудия 1918 г.',
        'defense = 14 breakthrough = 15 soft_attack = 32 hard_attack = 3 ap_attack = 7 build_cost_ic = 4'),
    'nd_artillery_equipment_1922': ('artillery', 1922, 'Послевоенные полевые орудия', 'Орудия 1922 г.',
        'defense = 16 breakthrough = 17 soft_attack = 35 hard_attack = 3.5 ap_attack = 8 build_cost_ic = 4.3'),
    'nd_anti_air_equipment_1915': ('anti_air', 1915, 'Зенитные пушки на тумбе', 'Зенитки 1915 г.',
        'soft_attack = 2 hard_attack = 2 ap_attack = 8 air_attack = 10 build_cost_ic = 3.2'),
    'nd_anti_air_equipment_1917': ('anti_air', 1917, 'Дальнобойные зенитные орудия', 'Зенитки 1917 г.',
        'soft_attack = 2.5 hard_attack = 4 ap_attack = 16 air_attack = 15 build_cost_ic = 3.6'),
    'nd_armored_car_equipment_1916': ('armored_car', 1916, 'Двухбашенный броневик', 'Броневик 1916 г.',
        'maximum_speed = 9 reliability = 0.8 defense = 3 breakthrough = 14 armor_value = 4 soft_attack = 9 hard_attack = 2.5 ap_attack = 7 build_cost_ic = 3.5 fuel_consumption = 0.9'),
    'nd_armored_car_equipment_1920': ('armored_car', 1920, 'Пушечный броневик', 'Броневик 1920 г.',
        'maximum_speed = 10 reliability = 0.8 defense = 3 breakthrough = 16 armor_value = 6 soft_attack = 11 hard_attack = 4 ap_attack = 14 build_cost_ic = 4 fuel_consumption = 1'),
    'nd_heavy_tank_equipment_1916': ('heavy_tank', 1916, 'Тяжёлый танк обр. 1916 года', 'Танк 1916 г.',
        'maximum_speed = 4 reliability = 0.5 defense = 5 breakthrough = 26 hardness = 0.85 armor_value = 10 soft_attack = 12 hard_attack = 5 ap_attack = 12 build_cost_ic = 16 fuel_consumption = 2'),
    'nd_heavy_tank_equipment_1918': ('heavy_tank', 1918, 'Тяжёлый танк обр. 1918 года', 'Танк 1918 г.',
        'maximum_speed = 5 reliability = 0.65 defense = 6 breakthrough = 32 hardness = 0.9 armor_value = 16 soft_attack = 15 hard_attack = 7 ap_attack = 16 build_cost_ic = 17 fuel_consumption = 2.4'),
    'nd_light_tank_equipment_1918': ('light_tank', 1918, 'Лёгкий танк обр. 1918 года', 'Лёгкий танк 1918 г.',
        'maximum_speed = 5 reliability = 0.7 defense = 4 breakthrough = 20 hardness = 0.8 armor_value = 7 soft_attack = 9 hard_attack = 4 ap_attack = 12 build_cost_ic = 7 fuel_consumption = 1.2'),
    'nd_light_tank_equipment_1922': ('light_tank', 1922, 'Лёгкий танк обр. 1922 года', 'Лёгкий танк 1922 г.',
        'maximum_speed = 7 reliability = 0.75 defense = 4 breakthrough = 24 hardness = 0.8 armor_value = 9 soft_attack = 11 hard_attack = 4.5 ap_attack = 14 build_cost_ic = 7.5 fuel_consumption = 1.6'),
    'nd_recon_plane_1914_equipment': ('recon_plane', 1914, 'Аэроплан-разведчик обр. 1914 года', 'Разведчик 1914 г.',
        'air_range = 350 maximum_speed = 105 air_agility = 8 air_attack = 0 air_defence = 3 build_cost_ic = 8 surface_detection = 15'),
    'nd_recon_plane_1916_equipment': ('recon_plane', 1916, 'Двухместный разведчик обр. 1916 года', 'Разведчик 1916 г.',
        'air_range = 450 maximum_speed = 150 air_agility = 14 air_attack = 2 air_defence = 6 build_cost_ic = 10 surface_detection = 20'),
    'nd_fighter_1915_equipment': ('fighter', 1915, 'Истребитель обр. 1915 года', 'Истребитель 1915 г.',
        'air_range = 250 maximum_speed = 140 air_agility = 25 air_attack = 4 air_defence = 4 build_cost_ic = 10'),
    'nd_fighter_1916_equipment': ('fighter', 1916, 'Истребитель обр. 1916 года', 'Истребитель 1916 г.',
        'air_range = 280 maximum_speed = 170 air_agility = 30 air_attack = 6 air_defence = 5 build_cost_ic = 11'),
    'nd_fighter_1917_equipment': ('fighter', 1917, 'Истребитель обр. 1917 года', 'Истребитель 1917 г.',
        'air_range = 300 maximum_speed = 190 air_agility = 37 air_attack = 8 air_defence = 6 build_cost_ic = 12'),
    'nd_fighter_1918_equipment': ('fighter', 1918, 'Истребитель обр. 1918 года', 'Истребитель 1918 г.',
        'air_range = 330 maximum_speed = 205 air_agility = 42 air_attack = 9 air_defence = 7 build_cost_ic = 12.5'),
    'nd_fighter_1922_equipment': ('fighter', 1922, 'Истребитель обр. 1922 года', 'Истребитель 1922 г.',
        'air_range = 420 maximum_speed = 245 air_agility = 44 air_attack = 10 air_defence = 8 build_cost_ic = 14'),
    'nd_attack_plane_1917_equipment': ('attack_plane', 1917, 'Самолёт поля боя обр. 1917 года', 'Штурмовик 1917 г.',
        'air_range = 300 maximum_speed = 165 air_agility = 18 air_attack = 3 air_defence = 8 air_ground_attack = 3 build_cost_ic = 12'),
    'nd_attack_plane_1918_equipment': ('attack_plane', 1918, 'Бронированный штурмовик обр. 1918 года', 'Штурмовик 1918 г.',
        'air_range = 320 maximum_speed = 170 air_agility = 17 air_attack = 4 air_defence = 12 air_ground_attack = 4.5 build_cost_ic = 14'),
    'nd_bomber_1914_equipment': ('bomber', 1914, 'Четырёхмоторный воздушный корабль', 'Воздушный корабль',
        'air_range = 500 maximum_speed = 105 air_agility = 4 air_attack = 3 air_defence = 9 air_bombing = 4 air_ground_attack = 1.5 build_cost_ic = 24'),
    'nd_bomber_1916_equipment': ('bomber', 1916, 'Двухмоторный бомбардировщик обр. 1916 года', 'Бомбардировщик 1916 г.',
        'air_range = 700 maximum_speed = 140 air_agility = 8 air_attack = 4 air_defence = 10 air_bombing = 6 air_ground_attack = 2 build_cost_ic = 24'),
    'nd_bomber_1918_equipment': ('bomber', 1918, 'Тяжёлый бомбардировщик обр. 1918 года', 'Бомбардировщик 1918 г.',
        'air_range = 900 maximum_speed = 160 air_agility = 9 air_attack = 5 air_defence = 13 air_bombing = 8.5 air_ground_attack = 2.5 build_cost_ic = 28'),
    'nd_bomber_1922_equipment': ('bomber', 1922, 'Дальний бомбардировщик обр. 1922 года', 'Бомбардировщик 1922 г.',
        'air_range = 1100 maximum_speed = 185 air_agility = 11 air_attack = 5 air_defence = 14 air_bombing = 10 air_ground_attack = 3 build_cost_ic = 30'),
}

# Kinds of equipment that the base game does not have: id -> name.
ARCHETYPES = {
    'nd_assault_equipment': 'Штурмовое снаряжение',
    'nd_flamethrower_equipment': 'Огнемёты',
    'nd_gas_equipment': 'Химическое снаряжение',
}
EQUIPMENT |= {
    'nd_assault_equipment_1': ('nd_assault_equipment', 1916, 'Штурмовое снаряжение', 'Штурм. снаряж.', 'build_cost_ic = 3'),
    'nd_flamethrower_equipment_1': ('nd_flamethrower_equipment', 1917, 'Ранцевые огнемёты', 'Огнемёты', 'build_cost_ic = 5'),
    'nd_gas_equipment_1': ('nd_gas_equipment', 1915, 'Газовые баллоны и газомёты', 'Газ. баллоны', 'build_cost_ic = 4'),
}

# ---------------------------------------------------------------- support companies
# id -> name, text, letters, base game counter, men, needs, own stats, bonus to the infantry of the division, terrain
COMPANIES = {
    'nd_assault_company': ('Штурмовая рота', 'Гренадеры со щитами, ножницами и мешками гранат. Сильны против укреплений и в городе.', 'NSA',
        'sturmtruppe_battalion', 400, 'infantry_equipment = 30 support_equipment = 10 nd_assault_equipment = 20',
        'soft_attack = 0.1 breakthrough = 0.3', 'breakthrough = 0.1',
        {'fort': 'attack = 0.15', 'urban': 'attack = 0.15', 'forest': 'attack = 0.05'}),
    'nd_flamethrower_company': ('Огнемётная рота', 'Выжигает доты и подвалы. Лучшее средство против укреплений и кварталов, но в поле уязвима.', 'NFL',
        'medium_flame_tank', 300, 'infantry_equipment = 10 support_equipment = 10 nd_flamethrower_equipment = 24',
        'soft_attack = 0.1 breakthrough = 0.2 defense = -0.2', '',
        {'fort': 'attack = 0.2', 'urban': 'attack = 0.2', 'forest': 'attack = 0.1', 'plains': 'defence = -0.05'}),
    'nd_gas_company': ('Химическая рота', 'Газобаллонные атаки на открытой местности и по линиям окопов. В лесу и на болоте газ застаивается.', 'NGS',
        'rocket_battery', 300, 'support_equipment = 15 nd_gas_equipment = 24',
        'soft_attack = 0.1 defense = -0.2', 'soft_attack = 0.05',
        {'plains': 'attack = 0.1', 'fort': 'attack = 0.1', 'forest': 'attack = -0.05', 'marsh': 'attack = -0.05'}),
    'nd_mortar_company': ('Миномётная рота', 'Навесной огонь по траншеям, оврагам и опушкам.', 'NMT',
        'fire_support', 250, 'infantry_equipment = 10 support_equipment = 15 artillery_equipment = 6',
        'soft_attack = 0.2 defense = 0.1', '',
        {'fort': 'attack = 0.1', 'hills': 'attack = 0.1 defence = 0.05', 'forest': 'attack = 0.05 defence = 0.05'}),
    'nd_mining_company': ('Минно-подрывная рота', 'Ведёт подкопы под чужие траншеи и форты. На марше задерживает колонну.', 'NMN',
        'engineer', 300, 'infantry_equipment = 10 support_equipment = 45',
        'entrenchment = 1 soft_attack = -0.3', '',
        {'fort': 'attack = 0.25 defence = 0.15', 'mountain': 'attack = 0.05', 'plains': 'movement = -0.05'}),
    'nd_pontoon_company': ('Понтонная рота', 'Наводит мосты и переправляет полк через реку.', 'NPN',
        'pioneer_support', 300, 'infantry_equipment = 10 support_equipment = 40',
        'soft_attack = -0.4', '',
        {'river': 'attack = 0.2 movement = 0.25', 'marsh': 'movement = 0.15', 'amphibious': 'attack = 0.1'}),
    'nd_hunter_company': ('Егерская рота', 'Охотники и разведчики, привычные к лесам и болотам.', 'NHT',
        'rangers_support', 300, 'infantry_equipment = 40 support_equipment = 15',
        'soft_attack = 0.1 defense = 0.1', '',
        {'forest': 'attack = 0.15 defence = 0.1 movement = 0.1', 'marsh': 'attack = 0.15 defence = 0.1 movement = 0.1', 'urban': 'attack = -0.05'}),
    'nd_ski_company': ('Лыжная рота', 'Стрелки на лыжах для зимы, холмов и перевалов.', 'NSK',
        'winter_logistics_support', 300, 'infantry_equipment = 40 support_equipment = 20',
        'soft_attack = 0.05 defense = 0.1', '',
        {'mountain': 'attack = 0.15 defence = 0.1 movement = 0.1', 'hills': 'attack = 0.1 defence = 0.05 movement = 0.05', 'forest': 'attack = 0.05'}),
}

# Base game equipment that opens the tree: new general names.
BASE_NAMES = {
    'infantry_equipment_0': ('Магазинные винтовки', 'Винтовки'),
    'artillery_equipment_1': ('Скорострельные полевые пушки', 'Полевые пушки'),
    'motorized_equipment_0': ('Военный грузовик', 'Грузовик'),
    'motorized_equipment_1': ('Армейский грузовик обр. 1918 года', 'Грузовик 1918 г.'),
    'gw_armored_car_equipment': ('Пулемётный броневик', 'Броневик 1914 г.'),
    'support_equipment_1': ('Войсковое имущество', 'Имущество'),
    'train_equipment_1': ('Воинский эшелон', 'Эшелон'),
    'train_equipment_2': ('Упрощённый паровоз', 'Упр. паровоз'),
    'train_equipment_3': ('Бронепоезд', 'Бронепоезд'),
    'railway_gun_equipment_1': ('Железнодорожное орудие', 'Ж.-д. орудие'),
}

# National names. A country without its own entry uses the general name.
NAMES = {
    'infantry_equipment_0': {
        'SOV': 'Винтовка Мосина обр. 1891 года', 'GER': 'Маузер Gewehr 98', 'AUS': 'Манлихер M1895', 'ITA': 'Каркано M91',
        'TUR': 'Маузер M1903', 'ROM': 'Манлихер M1893', 'BUL': 'Манлихер M1895', 'SER': 'Маузер M1899', 'MNT': 'Винтовка Мосина обр. 1891 года',
        'SWE': 'Маузер m/96', 'NOR': 'Краг-Йоргенсен M1894', 'DEN': 'Краг-Йоргенсен M1889', 'ALB': 'Маузер M1890'},
    'artillery_equipment_1': {
        'SOV': '76-мм пушка обр. 1902 года', 'GER': '7,7 cm FK 96 n. A.', 'AUS': '8 cm FK M. 5', 'ITA': '75-мм пушка 75/27 мод. 06',
        'TUR': '7,5-см пушка Круппа M1903', 'ROM': '75-мм пушка Круппа M1904', 'BUL': '75-мм пушка Шнейдера M1904',
        'SER': '75-мм пушка Шнейдера M1907', 'MNT': '76-мм пушка обр. 1902 года', 'SWE': '7,5 cm kanon m/02',
        'NOR': '7,5 cm пушка Эрхардта M1901', 'DEN': '7,5 cm пушка Круппа M1902'},
    'gw_armored_car_equipment': {
        'SOV': '«Руссо-Балт» тип С', 'GER': 'Ehrhardt BAK', 'AUS': 'Austro-Daimler Panzerautomobil', 'ITA': 'Bianchi обр. 1913 года'},
    'motorized_equipment_0': {
        'SOV': '«Руссо-Балт» тип М', 'GER': 'Daimler ALZ 13', 'AUS': 'Saurer 3 t', 'ITA': 'Fiat 15 ter', 'SWE': 'Scania-Vabis'},
    'motorized_equipment_1': {
        'SOV': '«Уайт» TAD', 'GER': 'Büssing 3 t', 'AUS': 'Austro-Fiat 3 t', 'ITA': 'Fiat 18 BL', 'SWE': 'Scania-Vabis'},
    'train_equipment_1': {
        'SOV': 'Паровоз серии О', 'GER': 'Паровоз G 8', 'AUS': 'Паровоз kkStB 73', 'ITA': 'Паровоз FS 625',},
    'nd_infantry_equipment_1916': {
        'SOV': 'Мосин и пулемёт «Мадсен»', 'GER': 'Gewehr 98 и MG 08/15', 'AUS': 'M1895 и Schwarzlose M7/16', 'ITA': 'M91 и Villar-Perosa'},
    'nd_infantry_equipment_1918': {
        'SOV': 'Мосин и пулемёт Льюиса', 'GER': 'MP 18 и MG 08/18', 'AUS': 'M1895 и пистолет-пулемёт M.12/P16', 'ITA': 'Beretta M1918'},
    'nd_infantry_equipment_1922': {
        'SOV': 'Автомат Фёдорова', 'GER': 'MP 18 и MG 15 n. A.', 'ITA': 'Пистолет-пулемёт OVP и SIA'},
    'nd_artillery_equipment_1916': {
        'SOV': '122-мм гаубица обр. 1910 года', 'GER': '7,7 cm FK 16', 'AUS': '10 cm FH M. 14', 'ITA': '75-мм пушка 75/27 мод. 11'},
    'nd_artillery_equipment_1918': {
        'SOV': '107-мм пушка обр. 1910 года', 'GER': '10,5 cm lFH 16', 'AUS': '8 cm FK M. 18', 'ITA': '105-мм пушка 105/28'},
    'nd_anti_air_equipment_1915': {
        'SOV': '76-мм пушка Лендера', 'GER': '7,7 cm L/35 Flak', 'AUS': '8 cm Luftfahrzeugabwehrkanone M. 5/8', 'ITA': '75/27 C.K.'},
    'nd_anti_air_equipment_1917': {'SOV': '76-мм пушка Лендера на бронеплощадке', 'GER': '8,8 cm K. Zugflak L/45'},
    'nd_armored_car_equipment_1916': {'SOV': '«Остин-Путиловец»', 'GER': 'Ehrhardt E-V/4', 'AUS': 'Romfell PA', 'ITA': 'Lancia 1ZM'},
    'nd_armored_car_equipment_1920': {'SOV': '«Остин-Кегресс»', 'GER': 'Daimler DZVR 21'},
    'nd_heavy_tank_equipment_1916': {'GER': 'A7V'},
    'nd_heavy_tank_equipment_1918': {'SOV': 'Танк Mk V «Рикардо»', 'GER': 'A7V-U', 'ITA': 'Fiat 2000'},
    'nd_light_tank_equipment_1918': {'SOV': '«Рено Русский»', 'GER': 'LK II', 'ITA': 'Fiat 3000'},
    'nd_recon_plane_1914_equipment': {'SOV': 'Nieuport IV', 'GER': 'Rumpler Taube', 'AUS': 'Lohner B.I', 'ITA': 'Blériot XI', 'BUL': 'Blériot XI'},
    'nd_recon_plane_1916_equipment': {'SOV': '«Анатра» Д', 'GER': 'Albatros C.III', 'AUS': 'Hansa-Brandenburg C.I', 'ITA': 'SAML S.1'},
    'nd_fighter_1915_equipment': {'SOV': 'Сикорский С-16', 'GER': 'Fokker E.III', 'AUS': 'Fokker A.III', 'ITA': 'Nieuport 11'},
    'nd_fighter_1916_equipment': {'SOV': 'Nieuport 17', 'GER': 'Albatros D.II', 'AUS': 'Hansa-Brandenburg D.I', 'ITA': 'Nieuport 17'},
    'nd_fighter_1917_equipment': {'SOV': 'SPAD S.VII', 'GER': 'Fokker Dr.I', 'AUS': 'Albatros D.III (Oef)', 'ITA': 'Hanriot HD.1'},
    'nd_fighter_1918_equipment': {'SOV': 'Nieuport 24bis', 'GER': 'Fokker D.VII', 'AUS': 'Aviatik D.I', 'ITA': 'Ansaldo A.1 Balilla'},
    'nd_attack_plane_1917_equipment': {'GER': 'Halberstadt CL.II', 'AUS': 'Aviatik C.I'},
    'nd_attack_plane_1918_equipment': {'GER': 'Junkers J.I'},
    'nd_bomber_1914_equipment': {'SOV': 'Сикорский «Илья Муромец»'},
    'nd_bomber_1916_equipment': {'SOV': '«Илья Муромец» Г', 'GER': 'Gotha G.IV', 'AUS': 'Hansa-Brandenburg G.I', 'ITA': 'Caproni Ca.3'},
    'nd_bomber_1918_equipment': {'SOV': '«Илья Муромец» Е', 'GER': 'Zeppelin-Staaken R.VI', 'ITA': 'Caproni Ca.5'},
}
# These exist in the base game under 1936 names, so every country needs an entry of ours.
OVERRIDE = {'infantry_equipment_0', 'artillery_equipment_1', 'gw_armored_car_equipment', 'motorized_equipment_0',
            'motorized_equipment_1', 'train_equipment_1', 'train_equipment_2', 'train_equipment_3', 'railway_gun_equipment_1'}

# ---------------------------------------------------------------- countries, 6 August 1914
CORE = ['nd_rifles_1914', 'nd_support_1914', 'nd_field_guns_1914', 'nd_cavalry_1914', 'nd_trains_1914', 'nd_telegraph_1914']
MG = 'nd_machine_guns_1914'
START = {
    # Eight machine guns in every regiment, the only four-engined bomber, few heavy guns.
    'SOV': CORE + [MG, 'nd_engineers_1914', 'nd_recon_1914', 'nd_fortresses_1914', 'nd_recon_plane_1914', 'nd_bomber_1914',
                   'nd_war_science_1914', 'nd_trucks_1914'],
    # Best heavy artillery, chemistry and machine industry. Mountain troops were raised only in 1915.
    'GER': CORE + [MG, 'nd_engineers_1914', 'nd_recon_1914', 'nd_hospital_1914', 'nd_heavy_howitzers_1914', 'nd_fortresses_1914',
                   'nd_recon_plane_1914', 'nd_trucks_1914', 'nd_war_science_1914', 'nd_machine_tools_1914',
                   'nd_construction_1914', 'nd_mining_1914'],
    # Landesschützen in the Alps, the Skoda works; heavy field howitzers are old.
    'AUS': CORE + [MG, 'nd_engineers_1914', 'nd_recon_1914', 'nd_hospital_1914', 'nd_mountain_troops_1914', 'nd_fortresses_1914',
                   'nd_recon_plane_1914', 'nd_trucks_1914', 'nd_machine_tools_1914', 'nd_mining_1914'],
    # Alpini, aeroplanes in Libya in 1911, Bianchi armoured car.
    'ITA': CORE + [MG, 'nd_engineers_1914', 'nd_mountain_troops_1914', 'nd_fortresses_1914', 'nd_recon_plane_1914',
                   'nd_trucks_1914', 'nd_armoured_car_1914', 'nd_construction_1914'],
    'TUR': CORE + [MG],
    'ROM': CORE + [MG, 'nd_fortresses_1914', 'nd_recon_plane_1914'],
    'BUL': CORE + [MG, 'nd_engineers_1914', 'nd_recon_plane_1914'],
    # Born of the Russian army; on the day they appear they also take over its later technologies, see civil_war.py.
    **{tag: CORE + [MG, 'nd_engineers_1914'] for tag in ('WRS', 'UKR', 'FIN', 'POL', 'EST', 'LAT', 'LIT')},
    'SER': CORE + [MG, 'nd_engineers_1914'],
    'MNT': ['nd_rifles_1914', 'nd_support_1914', 'nd_field_guns_1914', 'nd_cavalry_1914', 'nd_trains_1914'],
    'ALB': ['nd_rifles_1914', 'nd_support_1914', 'nd_field_guns_1914', 'nd_trains_1914'],
    'SWE': CORE + [MG, 'nd_engineers_1914', 'nd_fortresses_1914', 'nd_trucks_1914', 'nd_mining_1914', 'nd_machine_tools_1914'],
    'NOR': CORE + [MG, 'nd_fortresses_1914'],
    'DEN': CORE + [MG, 'nd_fortresses_1914', 'nd_construction_1914'],
}

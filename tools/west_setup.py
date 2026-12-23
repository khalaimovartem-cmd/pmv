"""Points the shared modules at the Western Front. Import it before any of them.

The Eastern Front keeps its tables in the modules themselves, so every process works for one
map only: west_build.py and check_west_mod.py import this file, build.py never does.
"""
import csv
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = ROOT + '/data/west'
MOD = ROOT + '/november_dawn_west'
TREES = ROOT + '/build/focus/november_dawn_west'
CAPITALS = {'FRA': 11, 'GER': 17, 'ENG': 12, 'BEL': 13, 'HOL': 14, 'LUX': 15, 'SWI': 16}


def table(path, delimiter=','):
    with open(path, encoding='utf-8-sig', newline='') as source:
        return list(csv.DictReader(source, delimiter=delimiter))


TOWNS = table(ROOT + '/data/map_west/cities.csv', ';')
CITIES = {row['city']: int(row['id']) for row in TOWNS}
OWNER = {int(row['id']): row['owner'] for row in TOWNS}
CENTRE = {int(row['state_id']): int(row['province_id']) for row in table(ROOT + '/data/map_west/centres.csv', ';')}

# These modules look up eastern towns while they load, so they go first. west_events.py replaces their tables.
import chronicle, city_events, front_events  # noqa: E402, E401, F401

# ---- technologies and equipment
import tech_tree  # noqa: E402

CORE, MG = tech_tree.CORE, tech_tree.MG
GERMAN = tech_tree.START['GER']
tech_tree.START.clear()
tech_tree.START.update({
    # Bleriot, Renault, the best field gun of its time; heavy howitzers are few and old.
    'FRA': CORE + [MG, 'nd_engineers_1914', 'nd_recon_1914', 'nd_hospital_1914', 'nd_mountain_troops_1914', 'nd_fortresses_1914',
                   'nd_recon_plane_1914', 'nd_trucks_1914', 'nd_armoured_car_1914', 'nd_war_science_1914'],
    'GER': GERMAN,
    'ENG': CORE + [MG, 'nd_engineers_1914', 'nd_recon_1914', 'nd_hospital_1914', 'nd_heavy_howitzers_1914', 'nd_recon_plane_1914',
                   'nd_trucks_1914', 'nd_armoured_car_1914', 'nd_war_science_1914', 'nd_machine_tools_1914', 'nd_mining_1914'],
    # The first armoured cars of the war were Minervas from Antwerp.
    'BEL': CORE + [MG, 'nd_engineers_1914', 'nd_fortresses_1914', 'nd_recon_plane_1914', 'nd_armoured_car_1914', 'nd_mining_1914'],
    'HOL': CORE + [MG, 'nd_engineers_1914', 'nd_fortresses_1914'],
    'SWI': CORE + [MG, 'nd_engineers_1914', 'nd_mountain_troops_1914', 'nd_fortresses_1914', 'nd_machine_tools_1914'],
    'LUX': ['nd_rifles_1914', 'nd_support_1914', 'nd_field_guns_1914', 'nd_trains_1914'],
})
NAMES = {
    'infantry_equipment_0': {'FRA': 'Лебель обр. 1886/93 года', 'ENG': 'Ли-Энфилд SMLE Mk III', 'BEL': 'Маузер обр. 1889 года',
                             'HOL': 'Манлихер M.95', 'SWI': 'Шмидт-Рубин обр. 1911 года', 'LUX': 'Маузер M1900'},
    'artillery_equipment_1': {'FRA': '75-мм пушка обр. 1897 года', 'ENG': '18-фунтовая пушка', 'BEL': '75-мм пушка T.R.',
                              'HOL': '7,5 cm пушка 7 veld', 'SWI': '7,5 cm пушка Круппа обр. 1903 года'},
    'gw_armored_car_equipment': {'FRA': 'Peugeot обр. 1914 года', 'ENG': 'Rolls-Royce обр. 1914 года', 'BEL': 'Minerva'},
    'motorized_equipment_0': {'FRA': 'Парижское такси и Berliet M', 'ENG': 'Leyland 3 t', 'BEL': 'Minerva 2,5 t', 'HOL': 'Spyker', 'SWI': 'Saurer 3 t'},
    'motorized_equipment_1': {'FRA': 'Berliet CBA', 'ENG': 'Thornycroft J', 'SWI': 'Saurer 5 t'},
    'train_equipment_1': {'FRA': 'Паровоз Nord 140', 'ENG': 'Паровоз GWR 4300', 'BEL': 'Паровоз тип 32', 'HOL': 'Паровоз NS 3700', 'SWI': 'Паровоз A 3/5'},
    'nd_infantry_equipment_1916': {'FRA': 'Лебель и пулемёт Шоша', 'ENG': 'Ли-Энфилд и пулемёт Льюиса', 'BEL': 'Маузер и пулемёт Льюиса'},
    'nd_infantry_equipment_1918': {'FRA': 'Винтовка RSC обр. 1917 года', 'ENG': 'Ли-Энфилд с гранатомётом № 36', 'BEL': 'Маузер и Шоша'},
    'nd_infantry_equipment_1922': {'FRA': 'Берта и пулемёт обр. 1922 года', 'ENG': 'Ли-Энфилд и «Виккерс-Бертье»'},
    'nd_artillery_equipment_1916': {'FRA': '155-мм гаубица обр. 1915 года', 'ENG': '4,5-дюймовая гаубица', 'BEL': '120-мм гаубица Шнейдера'},
    'nd_artillery_equipment_1918': {'FRA': '155-мм гаубица C17S', 'ENG': '18-фунтовая пушка Mk IV'},
    'nd_anti_air_equipment_1915': {'FRA': '75-мм автопушка де Дион-Бутон', 'ENG': '13-фунтовая зенитная пушка'},
    'nd_anti_air_equipment_1917': {'FRA': '75-мм зенитная пушка Пюто', 'ENG': '3-дюймовая зенитная пушка'},
    'nd_armored_car_equipment_1916': {'FRA': 'Renault обр. 1915 года', 'ENG': 'Lanchester', 'BEL': 'Minerva закрытая'},
    'nd_armored_car_equipment_1920': {'FRA': 'White обр. 1918 года', 'ENG': 'Rolls-Royce обр. 1920 года'},
    'nd_heavy_tank_equipment_1916': {'FRA': 'Schneider CA1 и Saint-Chamond', 'ENG': 'Танк Mark I'},
    'nd_heavy_tank_equipment_1918': {'FRA': 'Char 2C', 'ENG': 'Танк Mark V'},
    'nd_light_tank_equipment_1918': {'FRA': 'Renault FT', 'ENG': 'Whippet'},
    'nd_recon_plane_1914_equipment': {'FRA': 'Blériot XI', 'ENG': 'B.E.2', 'BEL': 'Farman HF.20'},
    'nd_recon_plane_1916_equipment': {'FRA': 'Salmson 2', 'ENG': 'R.E.8', 'BEL': 'Farman F.40'},
    'nd_fighter_1915_equipment': {'FRA': 'Nieuport 11', 'ENG': 'Airco DH.2', 'BEL': 'Nieuport 11'},
    'nd_fighter_1916_equipment': {'FRA': 'Nieuport 17', 'ENG': 'Sopwith Pup', 'BEL': 'Nieuport 17'},
    'nd_fighter_1917_equipment': {'FRA': 'SPAD S.XIII', 'ENG': 'Sopwith Camel', 'BEL': 'Hanriot HD.1'},
    'nd_fighter_1918_equipment': {'FRA': 'Nieuport-Delage 29', 'ENG': 'Sopwith Snipe'},
    'nd_attack_plane_1917_equipment': {'FRA': 'SPAD S.XI', 'ENG': 'Airco DH.5'},
    'nd_attack_plane_1918_equipment': {'FRA': 'Breguet 14 B.2', 'ENG': 'Sopwith Salamander'},
    'nd_bomber_1914_equipment': {'FRA': 'Voisin III', 'ENG': 'Short Bomber'},
    'nd_bomber_1916_equipment': {'FRA': 'Caudron G.4', 'ENG': 'Handley Page O/100'},
    'nd_bomber_1918_equipment': {'FRA': 'Breguet 14', 'ENG': 'Handley Page O/400'},
}
for key, own in tech_tree.NAMES.items():
    german = own.get('GER')
    own.clear()
    own.update(({'GER': german} if german else {}) | NAMES.pop(key, {}))
assert not NAMES, NAMES
tech_tree.T['nd_armoured_train_1915']['desc'] = 'Обшитый сталью состав с пушками и пулемётами. Бельгийцы вывели такие поезда из Антверпена в первые недели войны.'
tech_tree.T['nd_gas_1915']['desc'] = ('Хлор выпускают из баллонов по ветру. Открывает химические роты и навык командующего «Газовая атака».')

import tech  # noqa: E402

tech.TAGS[:] = list(tech_tree.START)

# ---- towns, trees, people
import conditions  # noqa: E402

conditions.CITIES = CITIES
import focus_lib  # noqa: E402

focus_lib.OUT, focus_lib.ROOT = TREES, ROOT + '/build/west'  # tables of focuses go to build/west/data
os.makedirs(focus_lib.ROOT + '/data', exist_ok=True)
import portraits  # noqa: E402

EASTERN = {'folder': portraits.FOLDER, 'sources': dict(portraits.SOURCES)}
import generals  # noqa: E402

generals.PEOPLE, generals.SHARED = table(DATA + '/nd_1914_generals.csv'), set()
LATER = {'ND_clemenceau', 'ND_lloyd_george', 'ND_ebert'}  # leaders that the focus trees bring in
WESTERN = {row['key']: row for row in table(DATA + '/portraits/sources.csv')}
people = {person['key'] for person in generals.PEOPLE} | LATER
portraits.SOURCES.clear()
portraits.SOURCES.update({k: v for k, v in EASTERN['sources'].items() if k in people} | WESTERN)
import advisors  # noqa: E402

own = table(DATA + '/nd_1914_advisors.csv')
advisors.PEOPLE = [p for p in advisors.PEOPLE if p['tag'] == 'GER'] + own
advisors.SOURCES = {k: v for k, v in advisors.SOURCES.items() if k in {p['key'] for p in advisors.PEOPLE}}
import buildings  # noqa: E402

# Trains in the stockpile in August 1914, estimates for the part of the network that serves the front.
buildings.TRAINS = {'FRA': 700, 'GER': 800, 'ENG': 400, 'BEL': 150, 'HOL': 80, 'SWI': 60, 'LUX': 10}
import off_map  # noqa: E402

off_map.RESOURCES = {
    'GER': {'oil': 20, 'steel': 100, 'coal': 60, 'rubber': 12},
    'FRA': {'oil': 16, 'steel': 40, 'coal': 64, 'rubber': 16},
    'ENG': {'oil': 40, 'steel': 160, 'coal': 160, 'rubber': 30},
    'BEL': {'oil': 4, 'rubber': 6},
}
# Mines on the map: the owner sets them up at the start, whoever holds the district digs. Estimates.
MINES = {
    'Эссен': {'coal': 40}, 'Дортмунд': {'coal': 40}, 'Дуйсбург': {'coal': 16, 'steel': 12}, 'Саарбрюккен': {'coal': 16, 'steel': 8}, 'Ахен': {'coal': 8},
    'Тионвиль': {'steel': 40}, 'Ланс': {'coal': 20}, 'Бетюн': {'coal': 10}, 'Валансьен': {'coal': 14}, 'Дуэ': {'coal': 6}, 'Бриэ': {'steel': 24},
    'Лонгви': {'steel': 12}, 'Нанси': {'steel': 10}, 'Монс': {'coal': 10}, 'Шарлеруа': {'coal': 14, 'steel': 6}, 'Льеж': {'coal': 8, 'steel': 8},
    'Маастрихт': {'coal': 6}, 'Эш-сюр-Альзетт': {'steel': 10},
}
off_map.FACTORIES = {'GER': 40, 'FRA': 16, 'ENG': 45}
off_map.RECRUITS = {'GER': 9000, 'FRA': 6000, 'ENG': 7000}
off_map.TEXT = {
    'GER': ('Земли за Рейном и Эльбой', 'Берлин, Саксония, Силезия и Бавария лежат за краем карты. Оттуда идут сталь, уголь и пополнения. '
            'Часть людей и снарядов забирает Восточный фронт, она здесь уже вычтена.'),
    'FRA': ('Юг и колонии', 'За краем карты остались Лион, Сент-Этьен, Ле-Крёзо, Марсель и Бордо. Отсюда везут снаряды, '
            'а из Алжира, Марокко и Сенегала идут полки.'),
    'ENG': ('Империя за морем', 'Бирмингем, Шеффилд, Глазго и доминионы не поместились на карту, но воюют вместе с Лондоном. '
            'Флот держит моря открытыми, поэтому каучук и нефть приходят без перебоев.'),
    'BEL': ('Конго', 'Каучук и медь колонии идут через британские порты. Без них армии короля пришлось бы ещё хуже.'),
}

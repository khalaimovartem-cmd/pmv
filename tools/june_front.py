"""Generate the June 1941 theatre in its own process and data directory."""
import csv
import math
import re
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geography as geo

MOD = geo.ROOT / 'june_front'
geo.DATA = DATA = geo.ROOT / 'data/map_ww2'
geo.CACHE = geo.ROOT / 'build/geo'
geo.WEST, geo.EAST, geo.SOUTH, geo.NORTH = 9, 63, 35, 72
geo.FRAME = geo.box(geo.WEST, geo.SOUTH, geo.EAST, geo.NORTH)
geo.THEATRE = round(54 * geo.HEIGHT / 37 * math.cos(math.radians(53.5)))
geo.LEFT = (geo.WIDTH-geo.THEATRE)//2
geo.RIGHT = geo.LEFT + geo.THEATRE
geo.KM_PER_PIXEL = round(111.2*37 / geo.HEIGHT, 3)
geo.TAGS = ['SEA', 'SOV', 'GER', 'FIN', 'HUN', 'ROM', 'SLO', 'CRO', 'BUL',
            'ITA', 'SWE', 'TUR', 'SWI', 'PER', 'IRQ', 'SYR', 'AFG', 'DEN',
            'FRA', 'ENG', 'LAKE']

import map_grid as grid
import map_assets as assets
import build_map as export
import check_map
import june_economy
import june_navy
import june_air
import ww2_generals

# A step at mid-latitude is about 1.46 km. Keep the Balkans coarse even
# where the lower Danube meets the southern edge of the main theatre.
def coarse(lon, lat, tag):
    if (lat < 46 and lon < 27.5) or tag in {'TUR', 'SWE', 'ITA', 'PER', 'SYR', 'AFG', 'IRQ'}:
        return 'deep'
    if (21.5 <= lon < 38.8 and 48 <= lat < 56.9 or
            27 <= lon < 33.5 and 57.4 <= lat < 61 or
            35 < lon < 45.8 and 47.3 <= lat < 51.8 or
            32 < lon < 36.8 and 44.4 < lat < 46.5):
        return 'front'
    if (14 <= lon < 45.8 and 46 <= lat < 60 or
            28 <= lon < 46 and 43 <= lat < 46 or
            25 < lon < 36 and 60 <= lat < 64 or
            29 < lon < 34.5 and 66.7 <= lat < 70):
        return 'theatre'
    if 46 <= lat < 61 or 22 <= lon < 50 and 40 <= lat < 70:
        return 'rear'
    return 'deep'


# Large cities are cut into districts. Close to them the land is finer as well,
# otherwise an outer district would stretch halfway to the next coarse cell.
OUTSKIRTS = [(26, 'front'), (44, 'theatre')]
CITIES = set()


def zone(lon, lat, tag):
    result = coarse(lon, lat, tag)
    if not CITIES:
        divided = {row['city'] for row in grid.table('quarters.csv')}
        CITIES.update((city.x, city.y) for city in grid.cities().values() if city.name in divided)
    x, y = geo.pixel(lon, lat)
    distance = min(math.dist((x, y), city) for city in CITIES)
    finer = next((name for radius, name in OUTSKIRTS if distance < radius), result)
    order = ['front', 'theatre', 'rear', 'deep']
    return min(result, finer, key=order.index)


def keep_numbers(raster, country, towns, spots):
    """Number the provinces like the previous export of the map.

    A new province inside a city must not shift the numbers of all the others:
    troops, saves and other branches refer to them. A named province keeps the
    number of its name, for the rest the largest overlap decides. New ones take vacant numbers, then the next ones.
    """
    directory = MOD / 'map'
    if not (directory / 'provinces.bmp').exists():
        return raster, country
    _, old = check_map.read_grid(directory)
    count, before = len(country), int(old.max()) + 1
    pairs, shared = np.unique(raster.astype('int64')*before + old, return_counts=True)
    number = np.zeros(count, 'int32')
    taken = np.zeros(max(count, before), bool)
    taken[0] = True
    text = (MOD / 'localisation/russian/replace/nd_map_l_russian.yml').read_text(encoding='utf-8-sig')
    names = {name: int(p) for p, name in re.findall(r'VICTORY_POINTS_(\d+): "([^"]*)"', text)}
    for point in [*towns.values(), *spots]:
        if point.name in names:
            number[raster[point.y, point.x]] = names[point.name]
            taken[names[point.name]] = True
    for index in np.argsort(-shared, kind='stable'):
        new, previous = divmod(int(pairs[index]), before)
        if not number[new] and not taken[previous]:
            number[new] = previous
            taken[previous] = True
    fresh = np.flatnonzero(number[1:] == 0) + 1
    number[fresh] = np.flatnonzero(~taken)[:len(fresh)]
    # Numbers must run without gaps: the last ones move into the holes.
    for new in np.argsort(-number):
        if number[new] < count:
            break
        used = np.zeros(count, bool)
        used[number[number < count]] = True
        number[new] = np.flatnonzero(~used)[0]
    assert np.array_equal(np.sort(number), np.arange(count))
    owners = np.zeros_like(country)
    owners[number] = country
    return number[raster], owners


def districts(raster, country, land, centres, hubs, quarters):
    """Leave the regions as they were, except for the new quarters of the cities.

    Quarters pull the land around them into the region of their city. Troops and
    manpower are counted by regions, so land goes back to the region it was in.
    """
    graph, state = export_districts(raster, country, land, centres, hubs, quarters)
    towns = grid.cities()
    index = DATA / 'province_ids.csv'
    if not (MOD / 'map/provinces.bmp').exists() or not index.exists():
        return graph, state
    if [row['name'] for row in grid.table(index.name)] != [town.name for town in towns.values()]:
        return graph, state  # another list of cities makes other regions
    definitions, old = check_map.read_grid(MOD / 'map')
    regions = np.zeros(len(definitions), 'int32')
    assigned, _ = check_map.partition(MOD / 'history/states', {i for i, row in enumerate(definitions) if row[4] == 'land' and i})
    regions[list(assigned)] = list(assigned.values())
    count = len(towns) + 1
    owner = np.array([0] + [geo.TAGS.index(town.tag) for town in towns.values()])
    pairs, shared = np.unique(raster.astype('int64')*count + regions[old], return_counts=True)
    settled = set(hubs.values()) | quarters.keys()
    for index in np.argsort(shared, kind='stable'):
        province, region = divmod(int(pairs[index]), count)
        if land[province] and region and owner[region] == country[province] and province not in settled:
            state[province] = region
    return graph, state


def generate(towns, spots):
    raster, country, rivers = grid.generate(towns, spots)
    raster, country = keep_numbers(raster, country, towns, spots)
    return raster, country, rivers


export_districts = export.districts
export.districts = districts
grid.zone = zone
grid.SMALLEST = 45
grid.SPACING = [(13, 'front'), (18, 'theatre'), (28, 'rear'), (44, 'deep'), (52, 'sea')]
grid.MAJOR_RIVERS |= {'Don', 'Donets', 'Kama', 'Oka', 'Dnepre', 'Kuban', 'Ural',
                      'Desna', 'Prut', 'Sava', 'Tisza', 'Severnaya Dvina', 'Byarezina'}
assets.WETLANDS += [(32.3, 62.7, 2.4, 1.8, .75), (43, 64.4, 4, 1.9, .8),
                    (52, 66.9, 6, 2.4, .94), (47.9, 46, .65, .43, 1.2)]
export.generate = generate
export.THEATER = ('jf_eastern_front', 'Восточный фронт')
export.SEA_POINTS = {
    'Белое море': (38.3, 65.7), 'Баренцево море': (38, 70.7),
    'Норвежское море': (11.4, 67.5), 'Северное море': (9.5, 57.7),
    'Каттегат': (11.7, 56.8), 'Балтийские проливы': (11.4, 54.7),
    'Ботнический залив': (20.2, 62.2), 'Финский залив': (26.5, 59.9),
    'Рижский залив': (23.6, 57.6), 'Центральная Балтика': (20, 57.5),
    'Южная Балтика': (16.5, 55.25), 'Западная часть Чёрного моря': (30, 43.5),
    'Восточная часть Чёрного моря': (36.8, 43), 'Азовское море': (36.7, 46.2),
    'Каспийское море': (51, 42), 'Мраморное море': (28.3, 40.7),
    'Эгейское море': (25, 38), 'Левантийское море': (31, 35.6),
    'Адриатическое море': (15, 43.5), 'Ионическое море': (18, 37),
    'Тирренское море': (12, 40), 'Сицилийский пролив': (12, 36),
}

CAPITALS = {
    'SOV': ('Москва', 'communism'), 'GER': ('Берлин', 'fascism'),
    'FIN': ('Хельсинки', 'democratic'), 'HUN': ('Будапешт', 'fascism'),
    'ROM': ('Бухарест', 'fascism'), 'SLO': ('Братислава', 'fascism'),
    'CRO': ('Загреб', 'fascism'), 'BUL': ('София', 'neutrality'),
    'ITA': ('Рим', 'fascism'), 'SWE': ('Стокгольм', 'democratic'),
    'TUR': ('Анкара', 'neutrality'), 'SWI': ('Кур', 'democratic'),
    'PER': ('Тегеран', 'neutrality'), 'IRQ': ('Мосул', 'neutrality'),
    'SYR': ('Алеппо', 'neutrality'), 'AFG': ('Торгунди', 'neutrality'),
    'DEN': ('Копенгаген', 'democratic'), 'FRA': ('Тунис', 'neutrality'),
    'ENG': ('Валлетта', 'democratic')
}
PORTS = """Ленинград Таллин Лиепая Вентспилс Рига Мемель Кёнигсберг Данциг
Николаев Эльбинг Штральзунд Карлскруна Любек
Штеттин Росток Киль Варна Бургас Констанца Одесса Севастополь Керчь
Новороссийск Туапсе Батуми Поти Мариуполь Ейск Мурманск Архангельск
Беломорск Киркенес Нарвик Тронхейм Осло Гётеборг Мальмё Стокгольм Лулео
Копенгаген Турку Хельсинки Котка Оулу Баку Красноводск Венеция Триест Пола
Мариехамн Курессааре Висбю Рённе Родос Кальяри Бастия Никосия
Фиуме Спалато Патры Салоники Афины Ханья Валлетта Анкона Неаполь Таранто
Палермо Бари Тунис Стамбул Измир Самсун Трабзон Синоп Латакия""".split()
FORTS = {'Брест': 4, 'Севастополь': 6, 'Одесса': 2, 'Киев': 2, 'Минск': 1,
         'Ленинград': 2, 'Выборг': 2, 'Кёнигсберг': 5, 'Перемышль': 2,
         'Белосток': 1, 'Гродно': 1, 'Осовец': 2, 'Каунас': 2, 'Валлетта': 6,
         'Псков': 1, 'Каменец-Подольский': 1, 'Коростень': 2}


# Countries under occupation. The map keeps their borders and the states keep their cores.
OCCUPIED = check_map.OCCUPIED = {'DEN': 'GER'}


def occupy(mod):
    for path in (mod / 'history/states').glob('*.txt'):
        body = path.read_bytes()
        for tag, holder in OCCUPIED.items():
            if f'owner = {tag}'.encode() in body:
                path.write_bytes(body.replace(f'owner = {tag}'.encode(), f'owner = {holder}'.encode()))


def build():
    towns = grid.cities()
    by_name = {city.name: sid for sid, city in towns.items()}
    assert len(by_name) == len(towns)
    export.PORTS = {by_name[name] for name in PORTS}
    export.FORTS = {by_name[name]: level for name, level in FORTS.items()}
    export.COASTAL_FORTS = {}
    economy = june_economy.load(DATA, towns, PORTS)
    world = export.build(MOD, lambda w: {}, economy=economy)
    for tag, (name, policy) in CAPITALS.items():
        sid = by_name[name]
        assert towns[sid].tag == tag
        export.write(MOD / f'history/countries/{tag} - June.txt',
                     f'capital = {sid}\nset_politics = {{ ruling_party = {policy} elections_allowed = no }}\n'
                     f'set_popularities = {{ {policy} = 100 }}\n' + june_economy.country_history(tag))
    ww2_generals.install(MOD)
    centres = ['state_id;province_id;name;tag']
    for sid, city in towns.items():
        centres.append(f'{sid};{world.hubs[sid]};{city.name};{city.tag}')
        if city.vp >= 8:
            path = MOD / f'history/states/{sid}-ND.txt'
            body = path.read_text(encoding='utf-8')
            airfield = f'air_base = {min(10, 1 + city.vp//5)}'
            export.write(path, body.replace('buildings = {', 'buildings = {\n            ' + airfield))
    index = DATA / 'province_ids.csv'
    if not index.exists():
        index.write_text('\n'.join(centres)+'\n', encoding='utf-8')
    occupy(MOD)
    june_navy.run(MOD, DATA, write=True)
    june_air.run(MOD, DATA, write=True)
    import june_army
    june_army.write(MOD)
    import june_focus
    june_focus.write()
    import june_war
    june_war.write(MOD)
    import june_ai
    june_ai.write(MOD)
    check(MOD)


def check(mod):
    check_map.check(mod)
    towns = grid.cities()
    with (DATA/'province_ids.csv').open(encoding='utf-8-sig') as file:
        rows = list(csv.DictReader(file, delimiter=';'))
    assert len(rows) == len(towns)
    for sid, row in enumerate(rows, 1):
        body = (mod/f'history/states/{sid}-ND.txt').read_text(encoding='utf-8')
        vp = re.search(r'victory_points\s*=\s*\{\s*(\d+)', body)[1]
        assert int(row['state_id']) == sid and row['province_id'] == vp, row
        assert row['name'] == towns[sid].name and row['tag'] == towns[sid].tag, row
        assert ('naval_base =' in body) == (row['name'] in PORTS), row
        assert f'owner = {OCCUPIED.get(row["tag"], row["tag"])}\n' in body, row
    owners = {town.tag for town in towns.values()}
    assert owners == set(CAPITALS)
    for tag in owners:
        path = mod/f'history/countries/{tag} - June.txt'
        sid = int(re.search(r'capital\s*=\s*(\d+)', path.read_text(encoding='utf-8'))[1])
        assert towns[sid].name == CAPITALS[tag][0]
    print(f'OK: {len(rows)} centre IDs, {len(CAPITALS)} capitals, {len(PORTS)} ports')
    june_economy.check(mod, DATA, towns, PORTS)
    june_navy.run(mod, DATA)
    june_air.run(mod, DATA)


if __name__ == '__main__':
    if sys.argv[1:] == ['build']:
        build()
    elif sys.argv[1:] == ['check']:
        check(MOD)
    else:
        raise SystemExit('usage: python tools/june_front.py build|check')

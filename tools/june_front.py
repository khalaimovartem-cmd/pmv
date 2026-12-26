"""Generate the June 1941 theatre in its own process and data directory."""
import csv
import math
import re
import sys
from pathlib import Path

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
import ww2_generals

# A step at mid-latitude is about 1.46 km. Keep the Balkans coarse even
# where the lower Danube meets the southern edge of the main theatre.
def zone(lon, lat, tag):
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


grid.zone = zone
grid.SMALLEST = 45
grid.SPACING = [(13, 'front'), (18, 'theatre'), (28, 'rear'), (44, 'deep'), (52, 'sea')]
grid.MAJOR_RIVERS |= {'Don', 'Donets', 'Kama', 'Oka', 'Dnepre', 'Kuban', 'Ural',
                      'Desna', 'Prut', 'Sava', 'Tisza', 'Severnaya Dvina', 'Byarezina'}
assets.WETLANDS += [(32.3, 62.7, 2.4, 1.8, .75), (43, 64.4, 4, 1.9, .8),
                    (52, 66.9, 6, 2.4, .94), (47.9, 46, .65, .43, 1.2)]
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
DEPOSITS = {
    'oil': {'Баку': 110, 'Грозный': 24, 'Майкоп': 12, 'Плоешти': 65,
            'Гурьев': 6, 'Доссор': 5, 'Ишимбай': 6, 'Киркук': 20, 'Мосул': 5},
    'steel': {'Кривой Рог': 50, 'Магнитогорск': 48, 'Сталино': 28, 'Мариуполь': 14,
              'Нижний Тагил': 28, 'Челябинск': 22, 'Златоуст': 12, 'Днепропетровск': 24,
              'Кируна': 60, 'Катовиц': 26, 'Бреслау': 12, 'Острава': 20, 'Линц': 10,
              'Лейпциг': 10, 'Прага': 8, 'Ганновер': 12, 'Тула': 10},
    'coal': {'Горловка': 42, 'Шахты': 20, 'Ворошиловград': 25, 'Макеевка': 22,
             'Сталиногорск': 20, 'Челябинск': 25, 'Катовиц': 70, 'Острава': 35,
             'Лейпциг': 26, 'Котбус': 35, 'Пльзень': 20, 'Бреслау': 14, 'София': 8},
    'aluminium': {'Запорожье': 22, 'Волхов': 10, 'Каменск': 22, 'Будапешт': 18,
                  'Секешфехервар': 22, 'Зальцбург': 10, 'Берлин': 12},
    'tungsten': {'Нальчик': 14, 'Дрезден': 6, 'Грац': 6},
    'chromium': {'Орск': 20, 'Кандагач': 8, 'Эскишехир': 28, 'Эрзурум': 12, 'Тирана': 10}
}


def build():
    towns = grid.cities()
    by_name = {city.name: sid for sid, city in towns.items()}
    assert len(by_name) == len(towns)
    export.PORTS = {by_name[name] for name in PORTS}
    export.FORTS = {by_name[name]: level for name, level in FORTS.items()}
    export.COASTAL_FORTS = {}
    resources = {}
    for kind, sites in DEPOSITS.items():
        for name, amount in sites.items():
            resources.setdefault(by_name[name], {})[kind] = amount
    export.resource_table = lambda: resources
    world = export.build(MOD, lambda w: {})
    for tag, (name, policy) in CAPITALS.items():
        sid = by_name[name]
        assert towns[sid].tag == tag
        export.write(MOD / f'history/countries/{tag} - June.txt',
                     f'capital = {sid}\nset_politics = {{ ruling_party = {policy} elections_allowed = no }}\n'
                     f'set_popularities = {{ {policy} = 100 }}\n')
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
    owners = {town.tag for town in towns.values()}
    assert owners == set(CAPITALS)
    for tag in owners:
        path = mod/f'history/countries/{tag} - June.txt'
        sid = int(re.search(r'capital\s*=\s*(\d+)', path.read_text(encoding='utf-8'))[1])
        assert towns[sid].name == CAPITALS[tag][0]
    print(f'OK: {len(rows)} centre IDs, {len(CAPITALS)} capitals, {len(PORTS)} ports')


if __name__ == '__main__':
    if sys.argv[1:] == ['build']:
        build()
    elif sys.argv[1:] == ['check']:
        check(MOD)
    else:
        raise SystemExit('usage: python tools/june_front.py build|check')

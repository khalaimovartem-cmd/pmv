"""Plot the exported province raster, frontiers and trunk lines at native scale."""
import csv
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from june_front import MOD, DATA, geo, check_map

directory = MOD / 'map'
definitions, canvas = check_map.read_grid(directory)
ids = canvas[:, geo.LEFT:geo.RIGHT]
height, width = ids.shape
towns = {}
owners = np.zeros(len(definitions), dtype='uint8')
land = {i for i, row in enumerate(definitions) if i and row[4] == 'land'}
states, _ = check_map.partition(MOD/'history/states', land)
with (DATA/'province_ids.csv').open(encoding='utf-8-sig') as file:
    rows = list(csv.DictReader(file, delimiter=';'))
for province, state in states.items():
    owners[province] = geo.TAGS.index(rows[state-1]['tag'])

colors = ['47758b', 'dbae92', '95a8af', 'cae0e1', 'c8c483', 'dfc477', 'bdbaae',
          'd3a5ab', '99b792', 'b2c4a4', 'e4d7a5', 'c7b9a2', 'cdc4b1', 'b3c3b9',
          'c6ac8b', 'e1b186', 'babd99', 'c5ab95', '9db2cd', 'b28691', '47758b']
country = owners[ids]
rgb = np.array([list(bytes.fromhex(c)) for c in colors], dtype='float32')[country]
elevation = np.asarray(Image.open(DATA/'elevation.png'), dtype='float32') / 10
dy, dx = np.gradient(ndi.gaussian_filter(elevation, .85))
light = np.clip((dx + dy)*.32, -40, 35)
cover = np.asarray(Image.open(DATA/'cover.png'))[:, :, 0] / 255
rgb += light[..., None] - cover[..., None] * [20, 12, 14]
water = country == 0
rgb[water] = np.array([36, 78, 99]) + np.maximum(0, 24 - ndi.distance_transform_cdt(water)[water, None])
rivers = np.asarray(Image.open(directory/'rivers.bmp'))[:, geo.LEFT:geo.RIGHT]
rgb[(rivers < 254) & ~water] = [62, 120, 146]


def edges(raster):
    return ((raster != np.roll(raster, 1, axis=0)) | (raster != np.roll(raster, 1, axis=1)))


rgb[edges(ids) & ~water] *= .87
rgb[ndi.maximum_filter(edges(country), 3) & ~water] *= .53
base = Image.fromarray(rgb.clip(0, 255).astype('uint8'))
header = 180
paper = '#fff4db'
ink = '#172d35'
page = Image.new('RGB', (width, height+header+104), ink)
page.paste(base, (0, header))
draw = ImageDraw.Draw(page, 'RGBA')
positions = {}
for pid, (y, x) in zip(np.unique(ids), ndi.center_of_mass(np.ones_like(ids, dtype='uint8'), ids, np.unique(ids))):
    positions[int(pid)] = round(x), round(y)+header
for line in (directory/'railways.txt').read_text().splitlines():
    level, _, *rail = map(int, line.split())
    if level >= 2:
        draw.line([positions[p] for p in rail], fill=(87, 52, 26, 160), width=level, joint='curve')


def label(point, text, size, color, anchor='lm', halo=0, bold=True):
    font = ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', size)
    draw.text(point, text, fill=color, anchor=anchor, font=font, stroke_width=halo, stroke_fill=ink)


label((62, 47), 'JUNE FRONT    /    22 ИЮНЯ 1941', 33, '#f2c583')
label((58, 119), 'Восточный фронт', 72, paper)
label((width-60, 109), f'{len(definitions)-1:,} провинций   ·   {len(rows)} регионов'.replace(',', ' '), 40, paper, 'rm')
for row in rows:
    towns[row['name']] = positions[int(row['province_id'])]
major = {'Берлин', 'Москва', 'Ленинград', 'Киев', 'Сталинград', 'Свердловск'}
names = """Мюнхен Гамбург Вена Прага Кёнигсберг Варшава Краков Брест Львов Минск
Вильнюс Рига Таллин Смоленск Витебск Калинин Тула Орёл Курск Харьков Воронеж
Одесса Севастополь Днепропетровск Ростов-на-Дону Новороссийск Астрахань
Грозный Тбилиси Баку Горький Ярославль Казань Куйбышев Саратов Уфа Челябинск
Магнитогорск Молотов Киров_(Вятка) Архангельск Мурманск Петрозаводск
Нарьян-Мар Ухта Серов Стокгольм Хельсинки Осло Нарвик Оулу Рованиеми
Копенгаген Будапешт Белград Загреб Бухарест София Рим Афины Стамбул Анкара
Тегеран Ашхабад Гурьев Актюбинск Вологда Кандалакша Псков Лиепая
Брянск Вязьма Пинск Гомель Кривой_Рог Сталино Уральск Плоешти Констанца
Тампере Симферополь Краснодар Кировск Иваново""".split()
occupied = []
for raw in sorted(major) + names:
    name = raw.replace('_', ' ')
    x, y = towns[name]
    big = name in major
    size = 39 if big else 27
    length = ImageFont.truetype('arialbd.ttf', size).getlength(name)
    for dx, dy, anchor in [(16,0,'lm'), (-16,0,'rm'), (0,-37,'mm'), (0,37,'mm')]:
        left = x+dx - {'lm':0, 'rm':length, 'mm':length/2}[anchor]
        right = left+length
        top, bottom = y+dy-size/2-7, y+dy+size/2+7
        if left < 15 or right > width-15 or top < header+8 or bottom > height+header-8:
            continue
        if any(left < b and right > a and top < d and bottom > c for a,b,c,d in occupied):
            continue
        occupied.append((min(left, x-10)-9, max(right, x+10)+9, min(top,y-10), max(bottom,y+10)))
        draw.circle((x,y), 11 if big else 7, fill='#ffce79' if big else paper, outline=ink, width=3)
        label((x+dx,y+dy), name, size, '#ffdc91' if big else paper, anchor, 4)
        break
label((54, height+header+53), 'Цветом показан контроль территорий. Коричневые линии — железные дороги 2-го и 3-го уровней.', 30, paper, bold=False)
page.save(DATA/'overview.jpg', quality=92, subsampling=0)

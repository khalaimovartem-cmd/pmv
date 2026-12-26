"""Build a scale study for June Front from the repository's physical layers."""
import csv
import json
import math
import random
from collections import deque
from datetime import date
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / 'data/map_ww2'
BASE = ROOT / 'data/map'
PILOT = (21.67, 29.18, 51.64, 54.65)
SECTOR = (20.25, 35.8, 50.96, 56.67)
KM_LAT = 111.2
WIDTH = 1600
HEADER = 116
PAPER = '#f6f1df'
INK = '#203b3a'
ACCENT = '#a13f23'


class Frame:
    def __init__(self, extent):
        self.west, self.east, self.south, self.north = extent
        self.km_lon = KM_LAT * math.cos(math.radians((self.north + self.south) / 2))
        self.scale = WIDTH / ((self.east - self.west) * self.km_lon)
        self.height = round((self.north - self.south) * KM_LAT * self.scale)

    def pixel(self, lon, lat):
        return (round((lon - self.west) * self.km_lon * self.scale),
                round((self.north - lat) * KM_LAT * self.scale))


def centres(frame, files):
    towns = {}
    for filename in files:
        with (DATA / filename).open(encoding='utf-8-sig') as file:
            for row in csv.DictReader(file, delimiter=';'):
                key = row['key']
                point = frame.pixel(float(row['lon']), float(row['lat']))
                if key in towns or not (0 <= point[0] < WIDTH and 0 <= point[1] < frame.height):
                    raise ValueError(f'Invalid town: {key}')
                towns[key] = (row['city'], point)
    return towns


def grid(frame, towns, spacing_km):
    """Reserve town sites first, then fill the gaps with staggered cells."""
    seeds = [point for _, point in towns.values()]
    step = spacing_km * frame.scale
    rng = random.Random(1941)
    for row in range(math.ceil(frame.height / step)):
        for col in range(math.ceil(WIDTH / step)):
            x = round((col + 0.25 + 0.5 * (row % 2) + rng.uniform(-0.2, 0.2)) * step)
            y = round((row + 0.5 + rng.uniform(-0.2, 0.2)) * step)
            if x < WIDTH and y < frame.height and all(math.dist((x, y), p) > 0.68 * step for p in seeds):
                seeds.append((x, y))

    nearest = np.full((frame.height, WIDTH), np.inf)
    ids = np.zeros((frame.height, WIDTH), dtype=np.int32)
    radius = math.ceil(step * 2)
    for index, (x, y) in enumerate(seeds, 1):
        area = np.s_[max(0, y-radius):min(frame.height, y+radius+1),
                     max(0, x-radius):min(WIDTH, x+radius+1)]
        dy, dx = np.ogrid[area]
        dist = (dx-x)**2 + (dy-y)**2
        closer = dist < nearest[area]
        ids[area][closer] = index
        nearest[area][closer] = dist[closer]
    if not ids.all() or len(np.unique(ids)) != len(seeds):
        raise ValueError('Missing or unassigned province')
    return ids


def adjacency(ids):
    edges = np.zeros_like(ids, dtype=bool)
    graph = {int(i): set() for i in np.unique(ids)}
    for axis in (0, 1):
        other = np.roll(ids, 1, axis=axis)
        changed = ids != other
        # Ignore the outside edges of the rectangular pilot.
        if axis == 0:
            changed[0, :] = False
        else:
            changed[:, 0] = False
        edges |= changed
        for a, b in set(zip(ids[changed].tolist(), other[changed].tolist())):
            graph[a].add(b)
            graph[b].add(a)
    return edges, graph


def steps(graph, start, end):
    queue = deque([(start, 0)])
    seen = {start}
    while queue:
        node, depth = queue.popleft()
        if node == end:
            return depth
        for neighbour in graph[node] - seen:
            seen.add(neighbour)
            queue.append((neighbour, depth + 1))
    raise ValueError(f'Disconnected route {start}–{end}')


def crop(frame, layer):
    # Full source extent from tools/geography.py, excluding engine seam padding.
    with Image.open(BASE / layer) as image:
        bounds = ((frame.west - 12) / 27 * image.width, (61 - frame.north) / 19 * image.height,
                  (frame.east - 12) / 27 * image.width, (61 - frame.south) / 19 * image.height)
        return np.asarray(image.resize((WIDTH, frame.height), Image.Resampling.BILINEAR,
                                       box=bounds), dtype=np.float32)


def landscape(frame, edges):
    height = crop(frame, 'elevation.png') / 10
    trees = crop(frame, 'cover.png')[:, :, 0] / 255
    dy, dx = np.gradient(height)
    light = np.clip((dx + dy) * 2.8 + (height - 150) * 0.15, -28, 32)
    rgb = [base - trees * shade + light for base, shade in [(236, 70), (228, 39), (199, 33)]]
    rgb = np.stack(rgb, axis=2)
    if edges is not None:
        rgb[edges] = rgb[edges] * 0.76 + np.array([52, 65, 53]) * 0.24
    terrain = Image.fromarray(rgb.clip(0, 255).astype('uint8'))
    draw = ImageDraw.Draw(terrain)
    for name, _, line in json.loads((BASE / 'rivers.json').read_text(encoding='utf-8')):
        width = 4 if name in {'Bug', 'Neman', 'Pripyat', 'Prypyat', 'Byarezina'} else 2
        draw.line([frame.pixel(*point) for point in line], fill='#42839a', width=width, joint='curve')
    return terrain


def preview(frame, towns, start, edges=None, spacing=None):
    overview = edges is None
    page = Image.new('RGB', (WIDTH, HEADER + frame.height + 64), PAPER)
    page.paste(landscape(frame, edges), (0, HEADER))
    draw = ImageDraw.Draw(page)

    def label(x, y, text, size, color=INK, bold=False, anchor='lm', halo=0):
        font = ImageFont.truetype('arialbd.ttf' if bold else 'arial.ttf', size)
        draw.text((x, y), text, color, font=font, anchor=anchor, stroke_width=halo, stroke_fill=PAPER)

    draw.rectangle((0, 0, WIDTH, HEADER - 1), fill=INK)
    label(42, 30, 'JUNE FRONT    /    ВОСТОЧНЫЙ ФРОНТ', 20, '#edc580', True)
    title = 'От Варшавы до Вязьмы' if overview else 'Брест — Белосток — Минск'
    label(40, 77, title, 45, PAPER, True)
    label(WIDTH-42, 41, start.strftime('%d.%m.%Y'), 29, PAPER, True, 'rm')
    subtitle = 'Предлагаемые границы сценария' if overview else f'Пробная сетка  /  шаг {spacing} км'
    label(WIDTH-42, 81, subtitle, 23, PAPER, False, 'rm')
    if overview:
        west, east, south, north = PILOT
        left, top = frame.pixel(west, north)
        right, bottom = frame.pixel(east, south)
        draw.rectangle((left, HEADER+top, right, HEADER+bottom), outline=ACCENT, width=4)
    for key, (name, (x, y)) in towns.items():
        if overview and key in {'sedlce', 'slonim', 'nesvizh', 'volkovysk', 'lomza',
                                'novogrudok', 'luninets', 'slutsk', 'molodechno', 'kobrin'}:
            continue
        y += HEADER
        major = key in {'minsk', 'brest', 'bialystok', 'smolensk'}
        radius = 10 if major else 6
        color = ACCENT if major else INK
        draw.circle((x, y), radius, fill=color, outline=PAPER, width=2)
        if major:
            draw.circle((x, y), 14, outline=color, width=2)
        above = key in {'sedlce', 'slonim', 'nesvizh', 'pinsk', 'grodno', 'minsk', 'lida', 'lomza'}
        offset = 33 if major else 24
        if overview and key in {'bobruisk', 'mozyr'}:
            label(x + 13, y, name, 21, color, True, 'lm', 3)
        else:
            if overview and key in {'minsk', 'vilnius'}:
                above = key == 'vilnius'
            label(x, y - offset if above else y + offset, name, 32 if major else 21,
                  color, True, 'mm', 3)

    y = HEADER + frame.height + 32
    if overview:
        draw.rectangle((40, y-10, 78, y+10), outline=ACCENT, width=3)
        label(95, y, 'Участок проверки масштаба  /  Брест — Белосток — Минск', 20, bold=True)
    else:
        label(38, y, 'Высоты и леса  /  Реки  /  Проект границ провинций', 20, bold=True)
    km = 100 if overview else 50
    for i in range(2):
        x = WIDTH - 264 + round(km * frame.scale * i / 2)
        draw.rectangle((x, y-5, x+round(km*frame.scale/2), y+5), fill=INK if i == 0 else PAPER, outline=INK)
    label(WIDTH - 85, y, f'{km} км', 18, bold=True)
    page.save(DATA / ('sector.png' if overview else 'brest_minsk.png'))


if __name__ == '__main__':
    scenario = json.loads((DATA / 'june_1941.json').read_text(encoding='utf-8'))
    start = date.fromisoformat(scenario['date'])
    sector = Frame(SECTOR)
    preview(sector, centres(sector, ['centres.csv', 'sector.csv']), start)
    pilot = Frame(PILOT)
    towns = centres(pilot, ['centres.csv'])
    for spacing in (10, 12, 15):
        ids = grid(pilot, towns, spacing)
        edges, graph = adjacency(ids)
        anchors = {key: int(ids[y, x]) for key, (_, (x, y)) in towns.items()}
        if len(set(anchors.values())) != len(towns):
            raise ValueError('Two centres share a province')
        print(f'{spacing} km, {len(graph)} cells, {len(anchors)} distinct towns')
        for route in scenario['test_routes']:
            count = sum(steps(graph, anchors[a], anchors[b]) for a, b in zip(route, route[1:]))
            print('  ', ' - '.join(route), count)
        if spacing == 12:
            preview(pilot, towns, start, edges, spacing)

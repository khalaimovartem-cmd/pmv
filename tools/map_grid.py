"""Generate a connected, four-neighbour HOI4 province raster."""
import csv
import json
from collections import Counter
from dataclasses import dataclass

import numpy as np
from PIL import Image
from scipy import ndimage as ndi
from skimage.measure import label
from skimage.segmentation import watershed

from geography import DATA, WIDTH, HEIGHT, TAGS, pixel

LAKE = TAGS.index('LAKE')
SIZE = (HEIGHT, WIDTH)


@dataclass
class City:
    id: int
    name: str
    x: int
    y: int
    tag: str
    region: str
    vp: int
    core: str


def cities():
    result = {}
    with (DATA / 'cities.csv').open(encoding='utf-8-sig') as file:
        for row in csv.DictReader(file, delimiter=';'):
            x, y = pixel(float(row['lon']), float(row['lat']))
            city = City(int(row['id']), row['city'], x, y, row['owner'],
                        row['region'], int(row['vp']), row['core'])
            assert city.id == len(result) + 1
            result[city.id] = city
    return result


def noise(rng, spacing):
    grid = rng.normal(size=(HEIGHT//spacing, WIDTH//spacing)).astype('f')
    return ndi.zoom(grid, (HEIGHT/grid.shape[0], WIDTH/grid.shape[1]), order=1)


def trace(points):
    # Stair-step diagonals. Erase short loops at sharp bends in the polyline.
    path = {}
    x, y = points[0]
    for end_x, end_y in points[1:]:
        dx, dy = abs(end_x-x), abs(end_y-y)
        error = dx-dy
        while (x, y) != (end_x, end_y):
            if (y, x) in path:
                while path.popitem()[0] != (y, x):
                    pass
            path[y, x] = None
            if (error > 0 and x != end_x) or y == end_y:
                x += 1 if x < end_x else -1
                error -= 2*dy
            else:
                y += 1 if y < end_y else -1
                error += 2*dx
    path[y, x] = None
    return list(path)


def waterways(land):
    lines = json.loads((DATA / 'rivers.json').read_text(encoding='utf-8'))
    major = {'Vistula', 'Danube', 'Donau', 'Dnipro', 'Daugava', 'Neman',
             'Dniester', 'Oder', 'Elbe', 'Neva', 'Pripyat', 'Volga'}
    raster = np.where(land, 255, 254).astype('uint8')
    occupied = np.zeros(SIZE, bool)
    neighbours = ((0, 1), (0, -1), (-1, 0), (1, 0))
    for name, rank, points in sorted(lines, key=lambda row: (row[1], -len(row[2]))):
        if rank > 10 and name not in {'San', 'Narew', 'Styr', 'Byarezina', 'Łyna'}:
            continue
        path = trace(points)
        width = 9 if name in major else 5 if rank <= 8 else 3
        run = []
        for y, x in path + [(-1, -1)]:
            if 0 < y < HEIGHT-1 and 0 < x < WIDTH-1 and land[y, x] and not occupied[y, x]:
                run.append((y, x))
                continue
            if len(run) >= 25:
                # A red end joins a channel already drawn downstream.
                merge = y >= 0 and occupied[y, x] and raster[y, x] == 255
                for index, (ry, rx) in enumerate(run):
                    raster[ry, rx] = width if index else 0
                    occupied[ry, rx] = True
                    for dy, dx in neighbours:
                        occupied[ry+dy, rx+dx] = True
                if merge:
                    raster[y, x] = 1
            run.clear()
    return raster


def borders(grid, wrap=False):
    for axis in (0, 1):
        a = grid[:-1] if axis == 0 else grid[:, :-1]
        b = grid[1:] if axis == 0 else grid[:, 1:]
        different = a != b
        yield a[different], b[different]
    if wrap:
        yield grid[:, -1], grid[:, 0]


def crosses(grid):
    a, b = grid[:-1, :-1], grid[1:, :-1]
    c, d = grid[:-1, 1:], grid[1:, 1:]
    return np.argwhere((a != b) & (a != c) & (a != d) & (b != c) & (b != d) & (c != d))


def clean(grid, owners, anchors):
    # Relabel after each pass so an isthmus cut by a corner fix cannot leave
    # a disconnected province. Preserve the country boundary when possible.
    for _ in range(24):
        grid = label(grid, background=-1, connectivity=1).astype('int32')
        sizes = np.bincount(grid.ravel())
        country = np.zeros(len(sizes), 'uint8')
        country[grid] = owners
        small = sizes < 65
        small[grid[anchors]] = False
        small[0] = False
        if small.any():
            candidates = {}
            for left, right in borders(grid):
                for a, b in ((left, right), (right, left)):
                    mask = small[a] & ((sizes[a] < sizes[b]) | ~small[b] |
                                       ((sizes[a] == sizes[b]) & (a < b)))
                    for src, dst in zip(a[mask], b[mask]):
                        candidates.setdefault(src, Counter())[dst] += 1
            remap = np.arange(len(sizes), dtype='int32')
            for src, counts in candidates.items():
                remap[src] = max(counts, key=lambda d: (country[d] == country[src], counts[d], sizes[d]))
            grid = remap[grid]
            owners = country[grid]
            continue
        corners = np.vstack([crosses(grid), crosses(grid[:, [-1, 0]]) + [0, WIDTH-1]])
        if not len(corners):
            return grid, country
        for y, x in corners:
            options = []
            for dy, dx in [(0, 0), (1, 0), (0, 1), (1, 1)]:
                row, col = y+dy, (x+dx) % WIDTH
                old = grid[row, col]
                if anchors[row, col]:
                    continue
                new = grid[y+1-dy, col]
                around = grid[max(row-1, 0):row+2, max(col-1, 0):col+2]
                score = (country[old] == country[new], np.count_nonzero(around == new)
                         - np.count_nonzero(around == old))
                options.append((score, row, col, new))
            _, row, col, new = max(options)
            grid[row, col] = new
            owners[row, col] = country[new]
    raise ValueError('Unresolved small provinces or four-way junctions')


def generate(towns):
    rng = np.random.default_rng(19140806)
    owner = np.array(Image.open(DATA / 'borders.png'))
    land = (owner > 0) & (owner != LAKE)
    rivers = waterways(land)
    seeds = np.zeros(SIZE, 'int32')
    for city in towns.values():
        x, y = city.x, city.y
        col, row = max(0, x-24), max(0, y-24)
        mask = owner[row:y+25, col:x+25] == TAGS.index(city.tag)
        inside = ndi.distance_transform_edt(mask)
        ys, xs = np.where(inside >= min(inside.max(), 3))
        assert inside.max() > 0, city
        best = np.argmin((ys+row-y)**2 + (xs+col-x)**2)
        city.x, city.y = int(xs[best]+col), int(ys[best]+row)
        seeds[city.y, city.x] = city.id
    anchors = seeds > 0
    # Jittered hexagonal sampling with higher density in the manoeuvre zone.
    for step, zone in [(29, 'front'), (49, 'rear'), (119, 'sea')]:
        for row, y0 in enumerate(range(step//2, HEIGHT, round(step*.87))):
            for x0 in range(step//2 if row%2 else step, WIDTH, step):
                x, y = np.array([x0, y0]) + rng.integers(-step//4, step//4+1, 2)
                if not (0 <= x < WIDTH and 0 <= y < HEIGHT):
                    continue
                lon, lat = 12+x*24/WIDTH, 61-y*19/HEIGHT
                front = (17 < lon < 29.5 and 48 <= lat < 56.8 or
                         20 < lon < 30 and 44 < lat < 48 or
                         21 < lon < 28 and 56.8 <= lat < 58.8)
                if zone != ('sea' if not land[y, x] else 'front' if front else 'rear'):
                    continue
                r = step//2
                if not seeds[max(0, y-r):y+r, max(0, x-r):x+r].any():
                    seeds[y, x] = 1
    seeds[seeds > 0] = np.arange(1, np.count_nonzero(seeds)+1)
    cost = 4*noise(rng, 9) + 1.6*noise(rng, 3)
    cost[(rivers < 254) & ~ndi.maximum_filter(anchors, size=17)] += 32
    grid = watershed(cost, seeds, compactness=.62)
    # Split at geographic boundaries, including shores of lakes and islands.
    # On a cylindrical map the engine gives inland provinces ports facing
    # the opposite edge, even if the adjacency is blocked. Reserve a thin
    # strip of non-navigable water at the open-sea limits of the crop.
    for edge in (slice(0, 8), slice(-8, None)):
        sea_edge = owner[:, edge] == 0
        owner[:, edge][sea_edge] = LAKE
        # Avoid short slivers where coastal cells meet the map boundary.
        grid[:, edge] = np.where(sea_edge, seeds.max()+1+np.arange(HEIGHT)[:, None]//160,
                                grid[:, edge])
    grid, country = clean(grid * len(TAGS) + owner, owner, anchors)
    sea, _ = ndi.label(country[grid] == 0)
    areas = np.bincount(sea.ravel())
    # Small enclosed saltwater lagoons use the lake mechanics.
    country[grid[areas[sea] < 30000]] = LAKE
    for city in towns.values():
        assert country[grid[city.y, city.x]] == TAGS.index(city.tag), city
    return grid, country, rivers

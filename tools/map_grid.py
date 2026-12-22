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

from geography import (DATA, WIDTH, HEIGHT, LEFT, RIGHT, TAGS, degrees,
                       layer, pixel)

LAKE = TAGS.index('LAKE')
SIZE = (HEIGHT, WIDTH)
# Cell sizes below were chosen on a raster 3840 pixels high.
SCALE = HEIGHT / 3840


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
        path = trace([pixel(*point) for point in points])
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
        small = sizes < 65*SCALE**2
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


def margins(grid, first):
    """Fill the columns outside the theatre with brickwork of numbered cells.

    HOI4 dislikes provinces larger than 1/8 of the map in either direction.
    Shifting every other column by half a cell avoids four-way junctions,
    also across the seam, because the number of columns is even.
    """
    rows = 10
    step = HEIGHT / rows
    columns = max(LEFT, WIDTH-RIGHT) // (WIDTH//9) + 1
    edges = np.concatenate([np.linspace(0, LEFT, columns+1).astype(int),
                            np.linspace(RIGHT, WIDTH, columns+1).astype(int)])
    spans = [span for span in zip(edges, edges[1:]) if span != (LEFT, RIGHT)]
    for index, (start, stop) in enumerate(spans):
        cells = ((np.arange(HEIGHT) + index % 2 * step/2) // step).astype(int)
        grid[:, start:stop] = first + index*(rows+1) + cells[:, None]


def generate(towns):
    rng = np.random.default_rng(19140806)
    owner = layer('borders.png', LAKE)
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
    lats, lons = (axis.ravel() for axis in degrees())
    for size, zone in [(29, 'front'), (49, 'rear'), (119, 'sea')]:
        step = round(size*SCALE)
        for row, y0 in enumerate(range(step//2, HEIGHT, round(step*.87))):
            for x0 in range(LEFT + (step//2 if row%2 else step), RIGHT, step):
                x, y = np.array([x0, y0]) + rng.integers(-step//4, step//4+1, 2)
                if not (LEFT <= x < RIGHT and 0 <= y < HEIGHT):
                    continue
                lon, lat = lons[x], lats[y]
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
    grid = np.zeros(SIZE, 'int32')
    theatre = slice(LEFT, RIGHT)
    grid[:, theatre] = watershed(cost[:, theatre], seeds[:, theatre], compactness=.62)
    margins(grid, seeds.max()+1)
    # Split at geographic boundaries, including shores of lakes and islands.
    grid, country = clean(grid * len(TAGS) + owner, owner, anchors)
    sea, _ = ndi.label(country[grid] == 0)
    areas = np.bincount(sea.ravel())
    # Small enclosed saltwater lagoons use the lake mechanics.
    country[grid[areas[sea] < 30000*SCALE**2]] = LAKE
    for city in towns.values():
        assert country[grid[city.y, city.x]] == TAGS.index(city.tag), city
    return grid, country, rivers

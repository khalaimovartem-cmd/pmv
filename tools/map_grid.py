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
# Distance between the centres of city quarters, pixels.
QUARTER = 12
# Smallest province, pixels. City quarters and named places are exempt.
SMALLEST = 34
SPACING = [(11, 'front'), (19, 'theatre'), (32, 'rear'), (66, 'deep'), (86, 'sea')]
MAJOR_RIVERS = {'Vistula', 'Danube', 'Donau', 'Dnipro', 'Daugava', 'Neman',
                'Dniester', 'Oder', 'Elbe', 'Neva', 'Pripyat', 'Volga'}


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


@dataclass
class Place:
    """A named province: a small town or fort, or a quarter of a city."""
    name: str
    x: int
    y: int
    vp: int
    bunker: int
    coastal: int
    owner: str
    city: int  # number of the city for a quarter, otherwise 0


def table(name):
    with (DATA / name).open(encoding='utf-8-sig') as file:
        yield from csv.DictReader(file, delimiter=';')


def places(towns):
    """City quarters from their offsets, then the towns by coordinates."""
    by_name = {city.name: city for city in towns.values()}
    result = []
    for row in table('quarters.csv'):
        city = by_name[row['city']]
        x = city.x + round(float(row['east'])*QUARTER)
        y = city.y + round(float(row['south'])*QUARTER)
        result.append(Place(f"{row['name']} ({city.name})", x, y, int(row['vp']),
                            int(row['bunker']), int(row['coastal']), city.tag, city.id))
    for row in table('places.csv'):
        x, y = pixel(float(row['lon']), float(row['lat']))
        result.append(Place(row['name'], x, y, int(row['vp']), int(row['bunker']),
                            int(row['coastal']), row['owner'], 0))
    return result


def cities():
    result = {}
    for row in table('cities.csv'):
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
    raster = np.where(land, 255, 254).astype('uint8')
    occupied = np.zeros(SIZE, bool)
    neighbours = ((0, 1), (0, -1), (-1, 0), (1, 0))
    for name, rank, points in sorted(lines, key=lambda row: (row[1], -len(row[2]))):
        if rank > 10 and name not in {'San', 'Narew', 'Styr', 'Byarezina', 'Łyna'}:
            continue
        path = trace([pixel(*point) for point in points])
        width = 9 if name in MAJOR_RIVERS else 5 if rank <= 8 else 3
        run = []
        for y, x in path + [(-1, -1)]:
            if 0 < y < HEIGHT-1 and 0 < x < WIDTH-1 and land[y, x] and not occupied[y, x]:
                run.append((y, x))
                continue
            if len(run) >= 25:
                # A red end joins a channel already drawn downstream.
                merge = y >= 0 and occupied[y, x] and raster[y, x] == 255
                for index, (ry, rx) in enumerate(run):
                    # Widen downstream, from a brook to the full channel.
                    grown = 3 + round((width-3) * min(1, 1.6*index/len(run)))
                    raster[ry, rx] = grown if index else 0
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
    rng = np.random.default_rng(6)
    for attempt in range(24):
        grid = label(grid, background=-1, connectivity=1).astype('int32')
        sizes = np.bincount(grid.ravel())
        country = np.zeros(len(sizes), 'uint8')
        country[grid] = owners
        small = sizes < SMALLEST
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
            # The best fix of one corner may restore its neighbour: break the cycle.
            best = max(options) if attempt < 8 else options[rng.integers(len(options))]
            _, row, col, new = best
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


def settle(point, owner, seeds, gap):
    """Move a point to the nearest free pixel inside its country."""
    radius = 26
    col, row = max(0, point.x-radius), max(0, point.y-radius)
    window = slice(row, point.y+radius+1), slice(col, point.x+radius+1)
    tag = point.owner if isinstance(point, Place) else point.tag
    inside = ndi.distance_transform_edt(owner[window] == TAGS.index(tag))
    free = ndi.distance_transform_edt(seeds[window] == 0)
    if (seeds[window] == 0).all():
        free[:] = np.inf
    allowed = (inside > 0) & (free >= gap)
    assert allowed.any(), point
    inside[~allowed] = 0
    ys, xs = np.where(inside >= min(inside.max(), 2))
    best = np.argmin((ys+row-point.y)**2 + (xs+col-point.x)**2)
    shift = np.hypot(xs[best]+col-point.x, ys[best]+row-point.y)
    point.x, point.y = int(xs[best]+col), int(ys[best]+row)
    return shift


# Countries that only frame the theatre: nobody fights there.
SCENERY = {'SWE', 'NOR', 'DEN', 'ALB', 'TUR'}


def zone(lon, lat, tag):
    """How finely to cut the land. Far from any fighting, cells are large.

    Every province costs time each game day, so the detail goes to the front:
    about 8 km there, 24 km behind it and 50 km in the deep rear.
    """
    if (17.8 < lon < 27.2 and 48.3 <= lat < 55.6 or
            20.8 < lon < 27.2 and 55.6 <= lat < 57.3):
        return 'front'
    if (tag in SCENERY or lon > 32.5 or lat > 59.7 or lon > 30.5 and lat > 56 or
            lon < 15.5 and lat > 48.5):
        return 'deep'
    # Not Silesia, the Hungarian plain or Estonia: the front never came close.
    if (17.4 < lon < 29.5 and 48.3 <= lat < 58 or 22 < lon < 30 and 43.6 < lat < 48.3 or
            18.5 < lon < 23 and 43 < lat < 45.6):
        return 'theatre'
    return 'rear'


def generate(towns, spots):
    rng = np.random.default_rng(19140806)
    owner = layer('borders.png', LAKE)
    land = (owner > 0) & (owner != LAKE)
    rivers = waterways(land)
    seeds = np.zeros(SIZE, 'int32')
    # Towns first: quarters are laid out around the settled centre.
    for city in towns.values():
        x, y = city.x, city.y
        settle(city, owner, seeds, 9)
        for spot in spots:
            if spot.city == city.id:
                spot.x += city.x-x
                spot.y += city.y-y
        seeds[city.y, city.x] = 1
    for spot in spots:
        shift = settle(spot, owner, seeds, 8)
        if shift > 10:
            print(f'{spot.name} moved by {shift:.0f} px')
        seeds[spot.y, spot.x] = 1
    anchors = seeds > 0
    # Jittered hexagonal sampling with higher density in the manoeuvre zone.
    lats, lons = (axis.ravel() for axis in degrees())
    for step, name in SPACING:
        for row, y0 in enumerate(range(step//2, HEIGHT, round(step*.87))):
            for x0 in range(LEFT + (step//2 if row%2 else step), RIGHT, step):
                x, y = np.array([x0, y0]) + rng.integers(-step//4, step//4+1, 2)
                if not (LEFT <= x < RIGHT and 0 <= y < HEIGHT):
                    continue
                if name != (zone(lons[x], lats[y], TAGS[owner[y, x]]) if land[y, x] else 'sea'):
                    continue
                r = step//2
                if not seeds[max(0, y-r):y+r, max(0, x-r):x+r].any():
                    seeds[y, x] = 1
    seeds[seeds > 0] = np.arange(1, np.count_nonzero(seeds)+1)
    cost = 4*noise(rng, 9) + 1.6*noise(rng, 3)
    cost[(rivers < 254) & ~ndi.maximum_filter(anchors, size=7)] += 32
    grid = np.zeros(SIZE, 'int32')
    theatre = slice(LEFT, RIGHT)
    grid[:, theatre] = watershed(cost[:, theatre], seeds[:, theatre], compactness=.62)
    margins(grid, seeds.max()+1)
    # Split at geographic boundaries, including shores of lakes and islands.
    grid, country = clean(grid * len(TAGS) + owner, owner, anchors)
    sea, _ = ndi.label(country[grid] == 0)
    areas = np.bincount(sea.ravel())
    # Small enclosed saltwater lagoons use the lake mechanics.
    country[grid[areas[sea] < 16000]] = LAKE
    for city in towns.values():
        assert country[grid[city.y, city.x]] == TAGS.index(city.tag), city
    for spot in spots:
        assert country[grid[spot.y, spot.x]] == TAGS.index(spot.owner), spot
    return grid, country, rivers

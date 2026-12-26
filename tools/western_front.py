"""Western Front CLI. Select the extent before importing the common map pipeline."""
import argparse
import json
import math
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import geography as geo

MOD = geo.ROOT / 'november_dawn_west'
geo.DATA = DATA = geo.ROOT / 'data/map_west'
geo.WEST, geo.EAST, geo.SOUTH, geo.NORTH = -.75, 9.28, 46.86, 53.83
geo.FRAME = geo.box(geo.WEST, geo.SOUTH, geo.EAST, geo.NORTH)
geo.THEATRE = round((geo.EAST-geo.WEST) * geo.HEIGHT / (geo.NORTH-geo.SOUTH)
                    * math.cos(math.radians((geo.NORTH+geo.SOUTH)/2)))
geo.LEFT = (geo.WIDTH-geo.THEATRE)//2
geo.RIGHT = geo.LEFT + geo.THEATRE
geo.KM_PER_PIXEL = round(111.2 * (geo.NORTH-geo.SOUTH) / geo.HEIGHT, 3)
geo.TAGS = ['SEA', 'FRA', 'GER', 'BEL', 'HOL', 'LUX', 'SWI', 'ENG', 'LAKE']
geo.COUNTRIES = ['France', 'Germany', 'Belgium', 'Netherlands', 'Luxembourg',
                 'Switzerland', 'United Kingdom']

import map_grid as grid
import map_assets as assets
import build_map as export
import check_map


def boundaries():
    # Keep Natural Earth shore detail but restore the pre-Afsluitdijk Zuiderzee.
    land = Image.new('L', (geo.WIDTH, geo.HEIGHT))
    for _, geom in geo.features('land'):
        geo.paint(ImageDraw.Draw(land), geom, 1)
    sea = np.asarray(land) == 0
    owner = geo.political()
    missing = (owner == 0) & ~sea
    nearest = ndi.distance_transform_edt(owner == 0, return_distances=False, return_indices=True)
    owner[missing] = owner[tuple(nearest[:, missing])]
    owner[sea] = 0
    lakes = Image.new('L', land.size)
    for layer in ['lakes', 'eu_lakes']:
        for rec, geom in geo.features(layer):
            if layer == 'lakes' and rec.featurecla == 'Reservoir':
                continue
            if layer == 'eu_lakes' and rec.lke_type != 'N':
                continue
            geo.paint(ImageDraw.Draw(lakes), geom, 1)
    owner[(np.asarray(lakes) == 1) & ~sea] = grid.LAKE
    image = Image.fromarray(owner)
    draw = ImageDraw.Draw(image)
    draw.polygon([geo.pixel(*p) for p in [
        (4.92,52.95), (4.88,52.81), (4.99,52.73), (5.28,52.68),
        (5.07,52.59), (5.04,52.44), (5.00,52.36), (5.17,52.32),
        (5.47,52.27), (5.62,52.38), (5.84,52.49), (5.83,52.56),
        (6.02,52.65), (5.87,52.81), (5.69,52.84), (5.37,52.86),
        (5.41,53.08), (5.18,53.12)]], 0)
    # Keep port approaches open on the coarse land mask. Stop before the
    # first land crossing so railway routes still have continuous banks.
    for channel in [
        [(4.07,51.376), (4.24,51.38), (4.29,51.33), (4.348,51.286), (4.374,51.241)],
        [(4.08,51.998), (4.24,51.916), (4.34,51.896), (4.433,51.904)],
        [(.86,51.49), (.60,51.50), (.44,51.46), (.35,51.45), (.25,51.47),
         (.16,51.51), (.066,51.492), (.021,51.498)],
        [(5.075,52.4), (5.00,52.40), (4.951,52.38)],
    ]:
        draw.line([geo.pixel(*p) for p in channel], 0, 7, joint='curve')
    image.crop((geo.LEFT, 0, geo.RIGHT, geo.HEIGHT)).save(DATA / 'borders.png')


CAPITALS = {'FRA':11, 'ENG':12, 'BEL':13, 'HOL':14, 'LUX':15, 'SWI':16, 'GER':17}
FORTS = {1:6, 2:5, 3:7, 4:5, 5:8, 6:7, 7:6, 8:7, 9:8, 10:7, 11:5, 17:4,
         22:2, 24:2, 25:2, 29:2, 59:3, 62:3, 64:3, 98:4, 99:4, 163:5,
         170:3, 182:3, 194:3, 199:3, 219:2, 253:3}
PORTS = {3,12,14,24,25,26,121,123,126,129,130,131,225,228,229,230,233,245,253,254,
         256,257,260,261,267,270,275}

# Polyline in projected pixels. Distance bands follow the fighting rather than
# a latitude interval. Include the August approach through the Belgian forts.
def density():
    axis = Image.new('L', (geo.WIDTH, geo.HEIGHT), 1)
    draw = ImageDraw.Draw(axis)
    towns = grid.cities()
    for chain in [[131,132,18,30,31,32,19,36,20,21,48,53,22,70,68,5,82,84,23,85,91,92,8],
                  [4,148,2,1], [60,62,64,9]]:
        draw.line([(towns[sid].x, towns[sid].y) for sid in chain], 0)
    distance = ndi.distance_transform_edt(np.asarray(axis))*geo.KM_PER_PIXEL

    def zone(lon, lat, tag):
        x, y = geo.pixel(lon, lat)
        km = distance[y, x]
        if km < 36:
            return 'front'
        if km < 98 or tag in {'BEL', 'LUX'}:
            return 'theatre'
        if km < 174 or tag == 'GER' and lat < 51:
            return 'rear'
        return 'deep'

    return zone


def build():
    grid.zone = density()
    grid.SPACING = [(12, 'front'), (19, 'theatre'), (31, 'rear'), (48, 'deep'), (73, 'sea')]
    grid.MAJOR_RIVERS = {'Rhein', 'Rhine', 'Rhin', 'Maas', 'Seine', 'Waal', 'Thames', 'Loire'}
    assets.WETLANDS = [(2.81,51.06,.20,.14,1.3), (2.31,50.9,.27,.12,.8),
                       (2.41,49.94,.56,.07,.8), (5.8,52.8,.26,.18,.6)]
    export.THEATER = ('nd_western_front', 'Западный фронт')
    export.SEA_POINTS = {'Ла-Манш':(.32,50.26), 'Па-де-Кале и устье Темзы':(1.64,51.37),
                         'Северное море':(3.43,52.87), 'Зёйдерзе':(5.43,52.61),
                         'Германская бухта':(7.37,53.55)}
    export.CAPITALS = CAPITALS
    export.PORTS = PORTS
    export.FORTS = FORTS
    export.COASTAL_FORTS = {24:3,25:3,123:2,253:5,256:2}
    export.resource_table = dict  # No eastern resource assignments.
    return export.build(MOD, lambda world: {})


def check(mod=MOD):
    """Check the files the game consumes and the fixed hand-off to OOB authors."""
    check_map.check(mod)
    directory = mod / 'map'
    definitions, provinces = check_map.read_grid(directory)
    count = len(definitions)
    lakes = np.array([row[4] == 'lake' for row in definitions])
    assert lakes[provinces[:, :geo.LEFT]].all() and lakes[provinces[:, geo.RIGHT:]].all()
    assert 'impassable' not in (directory / 'adjacencies.csv').read_text().lower()
    edges = set()
    for a, b in grid.borders(provinces, wrap=True):
        pairs = np.minimum(a, b).astype('int64')*count + np.maximum(a, b)
        edges.update(np.unique(pairs).tolist())
    assert len(edges) < 65536, len(edges)
    land = {i for i, row in enumerate(definitions) if i and row[4] == 'land'}
    states, histories = check_map.partition(mod / 'history/states', land)
    location = (mod / 'localisation/russian/replace/nd_map_l_russian.yml').read_text(encoding='utf-8-sig')
    towns = grid.cities()
    centres = list(grid.table('centres.csv'))
    assert len(centres) == len(towns) >= 275
    supply = {int(line.split()[1]) for line in (directory / 'supply_nodes.txt').read_text().splitlines()}
    extents = {}
    boxes = ndi.find_objects(provinces)
    for pid, sid in states.items():
        columns = boxes[pid-1][1]
        tag = towns[sid].tag
        low, high = extents.get(tag, (geo.WIDTH, 0))
        extents[tag] = min(columns.start, low), max(columns.stop, high)
    for entry, row, town in zip(centres, grid.table('cities.csv'), towns.values(), strict=True):
        sid = town.id
        assert int(entry['state_id']) == sid and entry['city'] == town.name, entry
        assert all(entry[k] == row[k] for k in ('owner', 'lon', 'lat')), entry
        p = int(provinces[town.y, town.x])
        assert p == int(entry['province_id']) and states[p] == sid and p in supply, entry
        body = histories[sid]
        assert f'ND_DISTRICT_{sid}: "{town.name}"' in location
        assert f'VICTORY_POINTS_{p}: "{town.name}"' in location
        assert int(re.search(r'victory_points\s*=\s*\{\s*(\d+)', body)[1]) == p
        if sid in FORTS:
            assert re.search(rf'\b{p}\s*=\s*\{{[^}}]*\bbunker\s*=\s*{FORTS[sid]}\b', body), town
        if sid in PORTS:
            assert 'naval_base =' in body, town
    for place in grid.places(towns):
        pid = int(provinces[place.y, place.x])
        assert towns[states[pid]].tag == place.owner, place
        assert f'VICTORY_POINTS_{pid}: "{place.name}"' in location, place
        if place.bunker:
            assert f'{pid} = {{ bunker = {place.bunker} ' in histories[states[pid]], place
    for tag, capital in CAPITALS.items():
        assert towns[capital].tag == tag
        path, = (mod / 'history/countries').glob(tag + '*.txt')
        assert re.search(rf'capital\s*=\s*{capital}\b', path.read_text())
    for tag, ids in {'GER': [9,10,*range(163,183),188,189], 'FRA': [4,5,6,7,8,11,23,64,84,85,91],
                     'BEL': [1,2,3,13,18], 'LUX': [15]}.items():
        assert all(towns[sid].tag == tag for sid in ids)
    bookmark, = (mod / 'common/bookmarks').glob('*.txt')
    assert re.findall(r'\bdate\s*=\s*([\d.]+)', bookmark.read_text()) == ['1914.8.1.12']
    width, tag = max((high-low, tag) for tag, (low, high) in extents.items())
    print(f'OK: {geo.WIDTH}x{geo.HEIGHT}, {len(edges)} edges including wrap, widest {tag} '
          f'{width} < {geo.WIDTH//2}, lake margins {geo.LEFT}/{geo.WIDTH-geo.RIGHT}')
    print(f'OK: {len(centres)} fixed state and province IDs, {len(grid.places(towns))} '
          f'named places, {len(PORTS)} ports, fort levels and August ownership')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['build', 'check'])
    if parser.parse_args().action == 'build':
        build()
    check()

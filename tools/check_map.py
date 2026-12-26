"""Check the exported map independently of the generator's in-memory grid."""
import re
import sys
from pathlib import Path

# The western profile must set the projection before map_grid binds its constants.
if __name__ == '__main__':
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    if len(sys.argv) > 1 and Path(sys.argv[1]).name == 'june_front':
        import june_front
        june_front.check(Path(sys.argv[1]))
        sys.exit(0)
    if len(sys.argv) > 1 and Path(sys.argv[1]).name == 'november_dawn_west':
        import western_front
        western_front.check(Path(sys.argv[1]))
        sys.exit(0)

import networkx as nx
import numpy as np
from PIL import Image
from skimage.measure import label

from scipy import ndimage as ndi

import civil_war
from map_grid import DATA, WIDTH, HEIGHT, borders, cities, crosses

OCCUPIED = {}  # country -> the one that holds its land, set by june_front.py


def read_grid(directory):
    definitions = [line.split(';') for line in (directory / 'definition.csv').read_text().splitlines()]
    lookup = np.zeros(2**24, 'uint16')
    for index, row in enumerate(definitions):
        assert len(row) == 8 and int(row[0]) == index
        r, g, b = map(int, row[1:4])
        color = r*65536 + g*256 + b
        assert not lookup[color] and (index == 0 or color)
        lookup[color] = index
    rgb = np.asarray(Image.open(directory / 'provinces.bmp'))
    grid = lookup[(rgb[..., 0].astype('uint32')*256+rgb[..., 1])*256+rgb[..., 2]]
    return definitions, grid


def partition(folder, expected):
    assigned = {}
    files = {}
    for path in folder.glob('*.txt'):
        body = path.read_text(encoding='utf-8')
        index = int(re.search(r'\bid\s*=\s*(\d+)', body)[1])
        assert index not in files, index
        files[index] = body
        for p in map(int, re.search(r'provinces\s*=\s*\{([^}]+)', body)[1].split()):
            assert p not in assigned, (path, p)
            assigned[p] = index
    assert sorted(files) == list(range(1, len(files)+1))
    assert assigned.keys() == expected
    return assigned, files


def check(mod):
    directory = mod / 'map'
    assert WIDTH % 256 == HEIGHT % 256 == 0 and WIDTH*HEIGHT <= 13_238_272
    for name, mode, ratio in [('provinces','RGB',1), ('heightmap','L',1), ('world_normal','RGB',2),
                              ('rivers','P',1), ('terrain','P',1), ('cities','P',1)]:
        with Image.open(directory / (name+'.bmp')) as image:
            assert image.mode == mode and image.size == (WIDTH//ratio, HEIGHT//ratio), name
            assert not image.info.get('compression', 0)
    with Image.open(directory / 'trees.bmp') as image:
        assert image.mode == 'P' and image.size == (WIDTH*75//256, HEIGHT*75//256)
    definitions, grid = read_grid(directory)
    all_ids = set(range(1, len(definitions)))
    land = {i for i in all_ids if definitions[i][4] == 'land'}
    sea = {i for i in all_ids if definitions[i][4] == 'sea'}
    counts = np.bincount(grid.ravel())
    assert counts[0] == 0 and len(counts) == len(definitions) and counts[1:].min() >= 8
    assert label(grid, connectivity=1).max() == len(all_ids)
    assert not len(crosses(grid)) and not len(crosses(grid[:, [-1, 0]]))
    heights = np.asarray(Image.open(directory / 'heightmap.bmp'))
    assert np.array_equal(heights > 95, np.isin(grid, list(land)))
    state, histories = partition(mod / 'history/states', land)
    region, sectors = partition(directory / 'strategicregions', all_ids)
    towns = cities()
    assert towns.keys() == histories.keys()
    for sid, body in histories.items():
        owner = re.search(r'owner\s*=\s*(\w+)', body)[1]
        assert owner == OCCUPIED.get(towns[sid].tag, towns[sid].tag)
        vp = int(re.search(r'victory_points\s*=\s*\{\s*(\d+)', body)[1])
        assert state[vp] == sid
        assert len({region[p] for p in state if state[p] == sid}) == 1
    for path in (mod / 'history/countries').glob('*.txt'):
        capital = int(re.search(r'capital\s*=\s*(\d+)', path.read_text(encoding='utf8'))[1])
        # the countries of civil_war.py own nothing at the start of a game
        assert towns[capital].tag == path.name[:3] or path.name[:3] in civil_war.COUNTRIES, path
    # A wider country is measured around the back of the map: its name lands
    # on the seam instead of its territory.
    columns = [cols for _, cols in ndi.find_objects(grid)]
    extent = {}
    for p, sid in state.items():
        low, high = extent.get(towns[sid].tag, (WIDTH, 0))
        extent[towns[sid].tag] = min(low, columns[p-1].start), max(high, columns[p-1].stop)
    for tag, (low, high) in extent.items():
        assert high-low < WIDTH/2, (tag, high-low)
    for p, (rows, cols) in enumerate(ndi.find_objects(grid), 1):
        assert rows.stop-rows.start < HEIGHT/8 and cols.stop-cols.start < WIDTH/8, p
    graph = nx.Graph()
    graph.add_nodes_from(all_ids)
    for left, right in borders(grid):
        for pair in np.unique(left.astype('int32')*len(definitions) + right):
            graph.add_edge(*divmod(int(pair), len(definitions)))
    assert graph.number_of_edges() < 65536
    for rid in sectors:
        water = {p for p in sea if region[p] == rid}
        assert not water or nx.is_connected(graph.subgraph(water)), rid
    # Only empty water may touch the seam, and no adjacency may span the map.
    assert not (land | sea) & set(np.unique(grid[:, [0, -1]]).tolist())
    centre = [(cols.start+cols.stop)/2 for cols in columns]
    # The game takes the mean of the province centres. When it lies in another region, the game
    # looks for a place along the line to the middle of the region's box, and divides by
    # their horizontal distance: zero crashes it on loading.
    boxes = ndi.find_objects(grid)
    for rid in sectors:
        ids = [p-1 for p in region if region[p] == rid]
        x = int(np.mean([centre[p] for p in ids]))
        y = int(np.mean([HEIGHT - (boxes[p][0].start+boxes[p][0].stop)/2 for p in ids]))
        low, high = min(columns[p].start for p in ids), max(columns[p].stop for p in ids)
        assert region[int(grid[HEIGHT-1-y, x])] == rid or x != low-1 + (high-low+1)//2, f'region {rid} crashes the game'
    for line in (directory / 'adjacencies.csv').read_text().splitlines()[1:-1]:
        a, b = map(int, line.split(';')[:2])
        assert abs(centre[a-1]-centre[b-1]) < WIDTH/8, line
    rails = nx.Graph()
    for line in (directory / 'railways.txt').read_text().splitlines():
        level, length, *route = map(int, line.split())
        assert 1 <= level <= 5 and 2 <= length == len(route) <= 50
        for a,b in zip(route, route[1:]):
            assert graph.has_edge(a, b) and not rails.has_edge(a, b), (a, b)
            assert towns[state[a]].tag == towns[state[b]].tag
            rails.add_edge(a, b)
    nodes = {int(line.split()[1]) for line in (directory / 'supply_nodes.txt').read_text().splitlines()}
    assert nodes <= rails.nodes
    ports = set()
    for line in (directory / 'buildings.txt').read_text().splitlines():
        sid, kind, x, height, y, angle, target = line.split(';')
        p = grid[int(HEIGHT-float(y)), int(float(x))]
        assert state[p] == int(sid)
        if kind == 'naval_base_spawn':
            assert int(target) in sea and graph.has_edge(p, int(target))
            ports.add(p)
    assert ports == {p for p in land if any(q in sea for q in graph[p])}
    print(f'OK: {len(all_ids)} provinces, {len(land)} land, {len(sea)} sea, '
          f'{len(histories)} states, {len(sectors)} regions, {len(nodes)} supply hubs')


if __name__ == '__main__':
    check(Path(sys.argv[1]) if len(sys.argv)>1 else DATA.parents[1] / 'november_dawn')

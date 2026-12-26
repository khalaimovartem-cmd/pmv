"""Build the November Dawn theatre, state history and supply network."""
import calendar
import math
from collections import defaultdict
from pathlib import Path
from types import SimpleNamespace

import networkx as nx
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

from geography import KM_PER_PIXEL, LEFT, RIGHT
from map_grid import (DATA, HEIGHT, WIDTH, LAKE, borders, cities, generate, pixel,
                      places)
from map_assets import textures
from buildings import resources as resource_table

CAPITALS = {'SOV':18, 'GER':1, 'AUS':2, 'ROM':3, 'SER':4, 'MNT':6, 'BUL':7,
            'SWE':8, 'DEN':9, 'ITA':13, 'ALB':14, 'NOR':15, 'TUR':16}
PORTS = {8, 9, 12, 13, 17, 18, 22, 23, 24, 25, 26, 29, 30, 46, 47, 108, 109,
         115, 118, 125, 133, 134, 187, 188, 190, 194, 195, 201, 202, 206, 216,
         219, 220, 221, 222, 223, 224, 232, 261, 262, 263, 264}
# Fort levels in the city itself, 0-10: land forts, then coastal batteries.
# Outer forts and quarters have their own levels in quarters.csv and places.csv.
FORTS = {3: 3, 4: 2, 5: 1, 10: 2, 11: 4, 42: 2, 56: 3, 68: 6, 70: 7, 74: 6, 81: 5,
         91: 2, 109: 2, 118: 6, 120: 2, 125: 2, 127: 4, 128: 5, 130: 4, 138: 1,
         151: 5, 155: 8, 156: 2, 158: 1, 162: 1, 209: 3, 212: 3, 208: 1}
COASTAL_FORTS = {9: 5, 18: 1, 22: 3, 24: 3, 26: 4, 46: 2, 108: 2, 109: 6, 115: 1,
                 134: 1, 187: 2, 188: 7, 190: 2, 194: 1, 201: 1, 206: 1, 221: 3,
                 222: 4, 263: 2, 264: 1}


OUTSIDE = ['За западным краем карты', 'За восточным краем карты']
THEATER = ('nd_eastern_front', 'Восточный фронт')
SEA_POINTS = {
    "Ботнический залив":(19,60.8), "Финский залив":(26.5,59.9),
    "Рижский залив":(23.6,57.6), "Центральная Балтика":(20,57.5),
    "Южная Балтика":(16.5,55.25), "Чёрное море":(31,44),
    "Адриатическое море":(15,43.5),
}


def write(path, content, bom=False):
    path.parent.mkdir(exist_ok=True, parents=True)
    path.write_text(content, encoding='utf-8-sig' if bom else 'utf-8', newline='\r\n')


def centres(grid):
    # Nearest interior pixel to the centre of mass, even on crescent islands.
    result = [(0, 0)]
    for pid, (rows, cols) in enumerate(ndi.find_objects(grid), 1):
        mask = grid[rows, cols] == pid
        y, x = np.where(mask)
        distance = ndi.distance_transform_cdt(np.pad(mask, 1))[1:-1, 1:-1]
        candidates = distance[y, x] >= min(3, distance.max())
        cost = (y-y.mean())**2 + (x-x.mean())**2
        k = np.argmin(np.where(candidates, cost, np.inf))
        result.append((int(x[k]+cols.start), int(y[k]+rows.start)))
    return result


def coastline(grid, country, land):
    coast = {}
    for dy, dx in [(1, 0), (0, 1), (-1, 0), (0, -1)]:
        other = np.roll(grid, (-dy, -dx), (0, 1))
        mask = land[grid] & (country[other] == 0)
        if dy:
            mask[0 if dy < 0 else -1] = False
        if dx:
            mask[:, 0 if dx < 0 else -1] = False
        for y, x in zip(*np.where(mask)):
            pid = int(grid[y, x])
            coast.setdefault(pid, []).append((int(x), int(y), int(other[y, x]), dx, dy))
    return coast


def districts(grid, country, land, centres, hubs, quarters):
    graph = nx.Graph()
    graph.add_nodes_from(np.flatnonzero(land).tolist())
    for starts, stops in borders(grid):
        valid = land[starts] & (country[starts] == country[stops])
        pairs = starts[valid]*len(country) + stops[valid]
        for pair in np.unique(pairs):
            a, b = divmod(int(pair), len(country))
            graph.add_edge(a, b, weight=math.dist(centres[a], centres[b]))
    # Quarters belong to the district of their city.
    by_pid = {p: sid for sid, p in hubs.items()} | quarters
    paths = nx.multi_source_dijkstra_path(graph, list(by_pid), weight='weight')
    state = np.zeros(len(country), dtype='int32')
    for p, path in paths.items():
        state[p] = by_pid[path[0]]
    # Islands without a town use the nearest district of their owner.
    for p in set(graph) - paths.keys():
        candidates = (q for q in by_pid if country[p] == country[q])
        nearest = min(candidates, key=lambda q: math.dist(centres[p], centres[q]))
        state[p] = by_pid[nearest]
    return graph, state


def logistics(directory, graph, hubs, types):
    rails = nx.Graph()
    rails.add_nodes_from(hubs.values())
    for a, b, edge in graph.edges(data=True):
        edge['cost'] = edge['weight'] * (1.7 if 'mountain' in (types[a], types[b]) else 1)

    def connect(line, level):
        for a, b in zip(line, line[1:]):
            old = rails.get_edge_data(a, b, {}).get('level', 0)
            rails.add_edge(a, b, level=max(old, level))

    for line in (DATA / 'railways.txt').read_text(encoding='utf-8').splitlines():
        if not line or line.startswith('#'):
            continue
        level, *stops = map(int, line.split())
        for a, b in zip(stops, stops[1:]):
            assert nx.has_path(graph, hubs[a], hubs[b]), f'No land route {a}-{b}'
            connect(nx.shortest_path(graph, hubs[a], hubs[b], weight='cost'), level)

    # Link branch lines to a trunk without crossing a border or a strait.
    for component in nx.connected_components(graph):
        stations = set(hubs.values()) & component
        if len(stations) < 2:
            continue
        trunk = max(nx.connected_components(rails.subgraph(component)), key=len)
        while stations - trunk:
            costs, paths = nx.multi_source_dijkstra(graph, sorted(trunk), weight='cost')
            closest = min(stations-trunk, key=lambda p: (costs[p], p))
            connect(paths[closest], 1)
            trunk = nx.node_connected_component(rails, closest)
    # Split at junctions. The engine allows at most 50 provinces on a line.
    lines = []
    for level in [3, 2, 1]:
        layer = nx.Graph((a, b) for a, b, d in rails.edges(data=True) if d['level'] == level)
        while layer.number_of_edges():
            start = next((p for p in layer if layer.degree(p) == 1),
                         next(p for p in layer if layer.degree(p)))
            path = [start]
            while layer.degree(path[-1]) and len(path) < 50:
                a = path[-1]
                b = next(iter(layer[a]))
                if b in path:
                    break
                layer.remove_edge(a, b)
                path.append(b)
                if rails.degree(b) != 2 or b in hubs.values():
                    break
            lines.append(f'{level} {len(path)} ' + ' '.join(map(str, path)))
    write(directory / 'railways.txt', '\n'.join(lines)+'\n')
    nodes = sorted(p for p in hubs.values() if rails.degree(p))
    write(directory / 'supply_nodes.txt', ''.join(f'1 {p}\n' for p in nodes))
    print(len(lines), 'railways,', len(nodes), 'hubs')


def nearest_shore(p, graph, coast, state):
    """The province itself, or the closest coastal one in the same district."""
    ring = nx.single_source_shortest_path_length(graph, p, cutoff=6)
    return min((q for q in ring if q in coast and state[q] == state[p]),
               key=lambda q: (ring[q], q))


def state_history(mod, towns, hubs, spots, graph, state, coast, centres, loc, later, economy=None):
    deposits = resource_table() if economy is None else {sid: row.resources for sid, row in economy.items()}
    named = defaultdict(list)
    for p, spot in spots.items():
        named[int(state[p])].append((p, spot))
        loc[f'VICTORY_POINTS_{p}'] = spot.name
    for sid, city in towns.items():
        ids = np.flatnonzero(state == sid)
        label = f'ND_DISTRICT_{sid}'
        loc[label] = city.name
        loc[f'VICTORY_POINTS_{hubs[sid]}'] = city.name
        if economy is None:
            category = 'metropolis' if city.vp >= 20 else 'city' if city.vp >= 10 else 'town'
            industry = 3 if city.vp >= 20 else 1 if city.vp >= 8 else 0
            levels = {'infrastructure': min(5, 2 + city.vp//10),
                      'arms_factory': industry, 'industrial_complex': industry}
        else:
            category = economy[sid].category
            levels = economy[sid].buildings
        buildings_text = ''.join(f'            {key} = {value}\n' for key, value in levels.items())
        province_buildings = defaultdict(list)
        if sid in PORTS:
            options = [p for p in ids if p in coast]
            if options:
                port = min(options, key=lambda p: math.dist(centres[p], (city.x, city.y)))
                province_buildings[port].append(f'naval_base = {max(1, city.vp//6)}')
            else:
                print('No coast in district', sid, city.name)
        if sid in FORTS:
            province_buildings[hubs[sid]].append(f'bunker = {FORTS[sid]}')
        batteries = defaultdict(int)
        if sid in COASTAL_FORTS:
            batteries[nearest_shore(hubs[sid], graph, coast, state)] = COASTAL_FORTS[sid]
        for p, spot in named[sid]:
            if spot.bunker:
                province_buildings[p].append(f'bunker = {spot.bunker}')
            if spot.coastal:
                shore = nearest_shore(p, graph, coast, state)
                batteries[shore] = max(batteries[shore], spot.coastal)
        for p, level in batteries.items():
            province_buildings[p].append(f'coastal_bunker = {level}')
        extra = ''.join(f'            {p} = {{ {" ".join(items)} }}\n'
                        for p, items in province_buildings.items())
        cores = f'\t\tadd_core_of = {city.core}\n' if city.core else ''
        # The game writes one resource per line, so do we.
        resources = ''.join(f'        {kind} = {amount}\n' for kind, amount in deposits.pop(sid, {}).items())
        resources = f'    resources = {{\n{resources}    }}\n' if resources else ''
        points = ''.join(f'\n        victory_points = {{ {p} {spot.vp} }}' for p, spot in named[sid])
        text = f"""state = {{
    id = {sid}
    name = "{label}"
    manpower = {45000 + city.vp*32000 + len(ids)*2600}
    state_category = {category}
{resources}    provinces = {{ {' '.join(map(str, ids))} }}
    history = {{
        owner = {city.tag}
        add_core_of = {city.tag}
{cores}        victory_points = {{ {hubs[sid]} {city.vp} }}{points}
        buildings = {{
{buildings_text}{extra}        }}
{later.get(sid, '')}    }}
}}
"""
        write(mod / f'history/states/{sid}-ND.txt', text)
    assert not deposits, f'resources.csv names missing districts: {sorted(deposits)}'


def naval_sectors(grid, country, centres):
    # Grow each sea sector along water adjacencies, around islands and spits.
    graph = nx.Graph()
    graph.add_nodes_from(np.flatnonzero(country[1:] == 0) + 1)
    for left, right in borders(grid):
        water = (country[left] == 0) & (country[right] == 0)
        for key in np.unique(left[water]*len(country) + right[water]):
            a, b = divmod(int(key), len(country))
            graph.add_edge(a, b, weight=math.dist(centres[a], centres[b]))
    sources = {}
    for name, pos in SEA_POINTS.items():
        anchor = min(graph, key=lambda p: math.dist(centres[p], pixel(*pos)))
        sources[anchor] = name
    paths = nx.multi_source_dijkstra_path(graph, list(sources), weight="weight")
    assert len(paths) == len(graph), "Sea basin missing a sector"
    return {p:sources[path[0]] for p, path in paths.items()}


def region_files(directory, towns, state, country, centres, loc, grid):
    naval_names = naval_sectors(grid, country, centres)
    regions = defaultdict(list)
    for p in range(1, len(country)):
        x, y = centres[p]
        if state[p]:
            name = towns[state[p]].region
        elif not LEFT <= x < RIGHT:
            # Two sectors, because one would stretch across the map seam.
            name = OUTSIDE[x >= RIGHT]
        elif country[p] == LAKE:
            name = min(towns.values(), key=lambda city: math.dist((city.x, city.y), (x, y))).region
        else:
            name = naval_names[p]
        regions[name].append(p)
    positions = []
    for rid, (name, ids) in enumerate(regions.items(), 1):
        key = f'ND_SECTOR_{rid}'
        loc[key] = name
        sea = country[ids[0]] == 0
        naval = '    naval_terrain = water_shallow_sea\n' if sea else ''
        x, y = np.mean([centres[p] for p in ids], axis=0)
        north = 1-y/HEIGHT
        weather = []
        for m, days in enumerate(calendar.mdays[1:]):
            mean = round(15 - north*12 - (10 + 7*north)*math.cos(m*math.pi/6))
            snow = .45 if mean < 2 else .05 if mean < 8 else 0
            weather.append(f"""        period = {{
            between = {{ 0.{m} {days-1}.{m} }}
            temperature = {{ {mean-7} {mean+7} }}
            no_phenomenon = 0.6
            rain_light = 0.25
            rain_heavy = 0.08
            snow = {snow}
            blizzard = {snow/5}
            arctic_water = 0
            mud = {0.35 if m in (2, 3, 9, 10) else 0.05}
            sandstorm = 0
            min_snow_level = 0
        }}
""")
        write(directory / f'strategicregions/{rid}-ND.txt', f"""strategic_region = {{
    id = {rid}
    name = "{key}"
    provinces = {{ {' '.join(map(str, ids))} }}
{naval}    weather = {{
{''.join(weather)}    }}
}}
""")
        anchor = min(ids, key=lambda p: math.dist(centres[p], (x, y)))
        x, y = centres[anchor]
        positions.append(f'{rid};{x:.2f};10.00;{HEIGHT-y:.2f};small\n')
    write(directory / 'weatherpositions.txt', ''.join(positions))
    med = list(regions).index('Адриатическое море') + 1 if 'Адриатическое море' in regions else ''
    write(directory.parent / 'common/defines/nd_geography.lua',
          f'NDefines.NGeography.MEDITERRANEAN_SEA_REGIONS = {{ {med} }}\n'
          f'NDefines.NGame.MAP_SCALE_PIXEL_TO_KM = {KM_PER_PIXEL}\n'
          # Supply fades with every province passed. Ours are several times
          # smaller than vanilla ones, so the penalty is smaller as well.
          'NDefines.NSupply.NODE_STARTING_PENALTY_PER_PROVINCE = 0.12\n'
          'NDefines.NSupply.NODE_ADDED_PENALTY_PER_PROVINCE = 0.05\n'
          'NDefines.NSupply.CAPITAL_STARTING_PENALTY_PER_PROVINCE = 0.14\n'
          'NDefines.NSupply.CAPITAL_ADDED_PENALTY_PER_PROVINCE = 0.12\n')
    playable = [rid for rid, name in enumerate(regions, 1) if name not in OUTSIDE]
    key, label = THEATER
    loc[key.upper()] = label
    write(directory.parent / 'common/ai_faction_theaters/ai_faction_theaters.txt',
          f"""{key} = {{
    name = {key.upper()}
    regions = {{ {' '.join(map(str, playable))} }}
    can_skip_first_region = yes
    cancel = {{ has_war = no }}
    ai_will_do = {{ base = 1 }}
}}
""")
    # The vanilla tutorial highlights Eritrea and provinces outside the crop.
    write(directory.parent / 'tutorial/tutorial.txt', 'tutorial = {}\n')
    print(len(regions), 'strategic regions')


def buildings(directory, grid, state, centres, heights, coast, hubs, country):
    models, units = [], []
    slots = {'arms_factory':6, 'industrial_complex':6, 'air_base':1,
             'anti_air_building':3, 'synthetic_refinery':1, 'nuclear_reactor_spawn':1,
             'rocket_site_spawn':1, 'radar_station':1, 'fuel_silo':1, 'stronghold_network':1}
    docks = set()
    for p, (cx, cy) in enumerate(centres[1:], 1):
        if country[p] == LAKE:
            continue
        sid = state[p]
        if sid:
            for kind in ['bunker', 'supply_node', 'special_project_facility_spawn']:
                models.append(f'{sid};{kind};{cx+.5};{heights[cy,cx]/10};{HEIGHT-cy-.5};0;0\n')
            if p in coast:
                x, y, sea, dx, dy = min(coast[p], key=lambda pt: math.dist(pt[:2], (cx, cy)))
                angle = math.atan2(dx, -dy)
                for kind in ['naval_base_spawn', 'coastal_bunker', 'dockyard',
                             'floating_harbor', 'naval_supply_hub', 'naval_headquarters']:
                    if kind == 'dockyard' and sid in docks:
                        continue
                    target = sea if kind in ('naval_base_spawn', 'floating_harbor') else 0
                    models.append(f'{sid};{kind};{x+.5};9.6;{HEIGHT-y-.5};{angle:.3f};{target}\n')
                docks.add(sid)
            if hubs[sid] == p:
                i = 0
                for kind, count in slots.items():
                    for _ in range(count):
                        x, y = cx + i%5*2-4, cy + i//5*2-4
                        i += 1
                        if not (0 <= x < WIDTH and 0 <= y < HEIGHT and grid[y, x] == p):
                            x, y = cx, cy
                        models.append(f'{sid};{kind};{x+.5};{heights[y,x]/10};{HEIGHT-y-.5};0;0\n')
        for index in (0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 21, 22, 23, 24, 25, 26, 27, 28):
            angle = index * 2.4
            x, y = cx + round(3*math.cos(angle)), cy + round(3*math.sin(angle))
            if index == 0 or not (0 <= x < WIDTH and 0 <= y < HEIGHT and grid[y, x] == p):
                x, y = cx, cy
            units.append(f'{p};{index};{x+.5};{max(9.5, heights[y,x]/10)};{HEIGHT-y-.5};0;0.35\n')
    write(directory / 'unitstacks.txt', ''.join(units))
    write(directory / 'buildings.txt', ''.join(models).rstrip())


def definitions(directory, grid, country, types, land, coast):
    ids = np.arange(len(country), dtype='int64')
    rgb = ((ids*1193047)[:, None] >> [16, 8, 0]).astype('uint8')
    Image.fromarray(rgb[grid]).save(directory / 'provinces.bmp')
    coastal = set(coast)
    for points in coast.values():
        coastal.update(point[2] for point in points)
    lines = ['0;0;0;0;land;false;unknown;0\n']
    for p in range(1, len(country)):
        kind = 'land' if land[p] else 'lake' if country[p] == LAKE else 'sea'
        color = ';'.join(map(str, rgb[p]))
        shore = str(p in coastal).lower()
        lines.append(f'{p};{color};{kind};{shore};{types[p]};{int(country[p]!=0)}\n')
    write(directory / 'definition.csv', ''.join(lines))
    # Do not block the map seam with impassable entries: the game draws a red
    # line between the centres of each pair, here across the whole map. The
    # empty water outside the theatre already stops movement over the seam.
    write(directory / 'adjacencies.csv',
          'From;To;Type;Through;start_x;start_y;stop_x;stop_y;adjacency_rule_name;Comment\n'
          '-1;-1;;-1;-1;-1;-1;-1;-1\n')
    for name in ['positions', 'adjacency_rules', 'ambient_object']:
        write(directory / (name+'.txt'), '')


def build(mod, scenario, *, economy=None):
    """scenario(world) returns dated blocks for the state files: state id -> text."""
    mod = Path(mod)
    directory = mod / 'map'
    directory.mkdir(exist_ok=True, parents=True)
    towns = cities()
    spots = places(towns)
    grid, country, rivers = generate(towns, spots)
    land = (country > 0) & (country != LAKE)
    print(len(country)-1, 'provinces,', sum(land), 'land,', len(towns), 'districts', flush=True)
    heights, types = textures(directory, grid, country, towns, spots, rivers)
    points = centres(grid)
    hubs = {sid:int(grid[c.y, c.x]) for sid, c in towns.items()}
    assert len(set(hubs.values())) == len(hubs)
    named = {int(grid[spot.y, spot.x]): spot for spot in spots}
    assert len(named) == len(spots) and not named.keys() & set(hubs.values())
    quarters = {p: spot.city for p, spot in named.items() if spot.city}
    graph, state = districts(grid, country, land, points, hubs, quarters)
    coast = coastline(grid, country, land)
    loc = {}
    definitions(directory, grid, country, types, land, coast)
    neighbours = defaultdict(set)
    for a, b in borders(grid):
        for key in np.unique(a.astype('int64')*len(country) + b):
            p, q = divmod(int(key), len(country))
            neighbours[p].add(q)
            neighbours[q].add(p)
    world = SimpleNamespace(towns=towns, hubs=hubs, state=state, points=points, neighbours=neighbours)
    state_history(mod, towns, hubs, named, graph, state, coast, points, loc, scenario(world), economy)
    region_files(directory, towns, state, country, points, loc, grid)
    logistics(directory, graph, hubs, types)
    buildings(directory, grid, state, points, heights, coast, hubs, country)
    write(mod / 'localisation/russian/replace/nd_map_l_russian.yml',
          'l_russian:\n'+''.join(f' {k}: "{v}"\n' for k,v in loc.items()), bom=True)
    return world

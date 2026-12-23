"""Indexed bitmaps and colour maps for the 1914 theatre."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from shapely.geometry import MultiPoint

from geography import WIDTH, HEIGHT, TAGS, degrees, layer
from map_grid import SIZE, LAKE, noise

# Graphical terrain. Several textures share one combat terrain: 4 is open
# woodland, 5 farmland, 2 and 17 hills, 6, 10 and 16 bare, wooded and snowy mountains.
TERRAIN = {0: 'plains', 1: 'forest', 2: 'hills', 4: 'forest', 5: 'plains',
           6: 'mountain', 9: 'marsh', 10: 'mountain', 13: 'urban', 14: 'lakes',
           15: 'ocean', 16: 'mountain', 17: 'hills', 20: 'mountain'}
PALETTE = {0: '9fbf60', 1: '236d38', 2: '8f9a4c', 4: '5a9a4a', 5: 'cdbf62',
           6: '906642', 9: '59a6b0', 10: '6b5a3a', 13: 'ffe658', 14: '518dc6',
           15: '193f74', 16: 'e8ecf0', 17: 'b6a36f', 20: '7d7250'}
# Fortresses whose quarters are separate forts in the field, not a city.
CAMPS = {'Осовец', 'Модлин', 'Ивангород'}
# What the player sees instead: counters are read against this ground, so close
# shades replace the darkest and busiest textures of the base game. Dense forest is
# nearly black there, farmland is a mosaic, and mountains are covered with veins.
LOOK = {1: 4, 5: 0, 6: 20, 10: 20}
GROUPS = ['plains', 'forest', 'hills', 'mountain', 'marsh', 'urban', 'lakes', 'ocean']
# Historic wetlands: centre, half-axes in degrees, strength. These only say how
# wet a region was before drainage; relief and rivers decide where the bog lies.
WETLANDS = [
    (25.3, 51.95, 1.7, .55, 1.0), (27.6, 52.05, 2.0, .6, 1.0),  # Pripyat basin
    (25.6, 51.35, 1.2, .45, .8), (29.6, 52.1, 1.1, .45, .7),    # Stokhod, Styr, Mozyr
    (22.7, 53.55, .6, .3, 1.4), (22.5, 53.1, .8, .2, 1.1),      # Biebrza, Narew
    (23.7, 56.8, .5, .16, .9), (26.7, 56.8, .6, .25, .8),       # Tirelis, Lubana
    (24.6, 58.5, .8, .35, .6), (27.4, 59.1, .8, .25, .6),       # Estonia
    (31.4, 58.3, .6, .4, .8), (32.4, 59.9, 1.1, .3, .7),        # Ilmen, Ladoga
    (28.6, 57.2, .7, .4, .5), (30.6, 58.9, .8, .4, .5),         # Pskov, Luga
    (37.5, 58.6, .9, .5, .7), (26.0, 53.1, 1.2, .3, .5),        # Mologa, Shchara
    (29.3, 53.6, .7, .7, .5), (26.8, 54.9, .4, .2, .6),         # Berezina, Naroch
    (29.2, 45.2, .55, .25, 1.0), (21.6, 54.95, .5, .2, .5),     # Danube delta, Nemunas
    (20.2, 47.6, .7, .8, .35), (32.2, 51.3, .8, .4, .4),        # Tisza, Desna
    (34.0, 45.95, .5, .15, .4), (31.0, 51.5, .5, .4, .4),       # Syvash, lower Desna
]
RIVER = {0: '00ff00', 1: 'ff0000', 2: 'fffc00', 3: '00e1ff', 4: '00c8ff',
         5: '0096ff', 6: '0064ff', 7: '0000ff', 8: '0000e1', 9: '0000c8',
         10: '000096', 11: '000064', 12: '005500', 13: '007d00', 14: '009e00',
         15: '18ce00', 254: '7a7a7a', 255: 'ffffff'}
RIVER.update(dict.fromkeys(range(17, 254), '020001'))


def indexed(path, data, palette):
    image = Image.fromarray(data)
    image.putpalette(b''.join(bytes.fromhex(palette.get(i, '000000')) for i in range(256)))
    image.save(path, dpi=(72, 72))
    # Clausewitz expects the implicit 256-entry colour table (BITMAPINFOHEADER).
    with path.open('r+b') as file:
        file.seek(46)
        file.write(bytes(8))


def smooth(data, sigma):
    return ndi.gaussian_filter(data, sigma, truncate=3)


def calm(terrain):
    """The same ground in broad shapes and quiet textures.

    Only for the eye: the combat terrain of a province is counted before this.
    """
    look = terrain.copy()
    for index, other in LOOK.items():
        look[terrain == index] = other
    still = np.isin(look, (13, 14, 15))
    best = np.zeros(SIZE, 'f')
    shape = look.copy()
    for index in np.unique(look[~still]):
        share = smooth((look == index).astype('f'), 2.6)
        wins = share > best
        shape[wins], best[wins] = index, share[wins]
    return np.where(still, look, shape)


def wetlands(cover, altitude, relief, rivers, lon, lat, texture):
    """Flat ground barely above the local streams, in regions that were wet."""
    region = np.zeros(SIZE, 'f')
    for x, y, a, b, strength in WETLANDS:
        d = ((lon-x)/a)**2 + ((lat-y)/b)**2
        np.maximum(region, strength*np.exp(-.5*d), out=region)
    base = smooth(ndi.minimum_filter(altitude, 25), 8)
    low = np.clip(1 - (smooth(altitude, 2)-base) / 30, 0, 1)
    flat = np.clip(1 - relief / 80, 0, 1)
    stream = ndi.distance_transform_edt(rivers >= 254)
    near = np.exp(-stream / 16).astype('f')
    # Mapped modern wetland counts everywhere; drained land needs the prior.
    present = smooth(cover[..., 2], 2.5)
    score = region * low * flat * (.7 + .6*near) + 1.5*present*flat + .16*texture
    return (score > .39) & (altitude < 320) & (relief < 45)


def outline(points, rows, cols):
    """Raster of the convex hull of a few points inside a window."""
    window = Image.new('L', (cols.stop-cols.start, rows.stop-rows.start))
    hull = MultiPoint([(x-cols.start, y-rows.start) for x, y in points]).convex_hull
    draw = ImageDraw.Draw(window)
    if hull.geom_type == 'Polygon':
        draw.polygon(hull.exterior.coords, 1)
    else:
        draw.line([tuple(c) for c in hull.coords]*2, 1)
    return np.asarray(window) > 0


def settlements(towns, places, owner):
    """Built-up ground: one ragged patch for every town.

    A city with quarters is a single body that spans all of them. The forts of
    CAMPS stay apart, because there was no city between them.
    """
    rng = np.random.default_rng(19)
    ragged = noise(rng, 3)
    urban = np.zeros(SIZE, bool)
    glow = np.zeros(SIZE, 'f')
    bodies = []
    for city in towns.values():
        quarters = [(p.x, p.y) for p in places if p.city == city.id]
        if quarters and city.name not in CAMPS:
            bodies.append(([(city.x, city.y)] + quarters, 5.2, city.tag))
        else:
            bodies.append(([(city.x, city.y)], 1.6 + city.vp**.5*.62, city.tag))
            bodies += [([point], 2.8, city.tag) for point in quarters]
    bodies += [([(p.x, p.y)], 1.7, p.owner) for p in places if not p.city]
    for points, radius, tag in bodies:
        xs, ys = zip(*points)
        r = int(radius*2+4)
        rows = slice(max(0, min(ys)-r), min(HEIGHT, max(ys)+r+1))
        cols = slice(max(0, min(xs)-r), min(WIDTH, max(xs)+r+1))
        distance = ndi.distance_transform_edt(~outline(points, rows, cols))
        # Built-up ground does not cross the border: Zemun is not Belgrade.
        home = owner[rows, cols] == TAGS.index(tag)
        urban[rows, cols] |= home & (distance < radius + ragged[rows, cols]*.9)
        halo = glow[rows, cols]
        np.maximum(halo, home*np.exp(-(distance/radius)**2), out=halo)
    return urban, glow


def colour_map(look, cover, h, water, texture, urban):
    """Quiet ground colour: land use in close shades, soft relief, light shores.

    The game multiplies this by the terrain texture, so a dark texture gets a
    lighter colour here. Everything on land ends up in a narrow range of
    brightness, and counters, borders and arrows are the strongest marks.
    """
    colors = np.zeros((21, 3), 'f')
    for index, rgb in {0: (133, 133, 112), 2: (134, 131, 113), 4: (138, 140, 126),
                       9: (126, 128, 116), 13: (134, 126, 116), 14: (72, 108, 122),
                       15: (72, 108, 122), 16: (190, 194, 198), 17: (136, 132, 114),
                       20: (130, 126, 114)}.items():
        colors[index] = rgb
    tint = colors[look]
    tint = np.stack([smooth(tint[..., k], 2) for k in range(3)], axis=2)
    # A hint of what grows there, without field strips.
    trees, crops = smooth(cover[..., 0], 4)[..., None], smooth(cover[..., 1], 4)[..., None]
    tint += trees*np.float32([-10, -4, -8]) + crops*np.float32([5, 3, -4])
    tint += texture[..., None] * 2
    # Light from the north-west, on a smoothed relief.
    dy, dx = np.gradient(smooth(h, 2))
    tint += np.clip((dx+dy) * 5, -14, 14)[..., None]
    shore = np.exp(-ndi.distance_transform_edt(~water)/1.8).astype('f')[..., None]
    tint += shore * np.float32([22, 20, 12])
    # Cities stay a little warmer and lighter than the land around them.
    tint += smooth(urban.astype('f'), .8)[..., None] * np.float32([8, 2, -2])
    tint[water] = colors[15]
    return np.clip(tint, 0, 255).astype('uint8')


def textures(path, grid, country, towns, places, rivers):
    rng = np.random.default_rng(1914)
    owner = country[grid]
    water = (owner == 0) | (owner == LAKE)
    altitude = layer('elevation.png', 0, Image.Resampling.BILINEAR).astype('f') / 10
    altitude[water] = 0
    cover = layer('cover.png', 0).astype('f') / 255
    lat, lon = (axis.astype('f') for axis in degrees())
    texture = noise(rng, 23)*.5 + noise(rng, 7)*.4

    # Sharpen ridges and valleys: at this scale the true relief looks flat.
    detail = altitude - smooth(altitude, 9)
    h = 98 + altitude**.8 * .215 + np.clip(detail*.05, -7, 16)
    h -= 1.2 * smooth((rivers < 254).astype('f'), .8)
    h = np.clip(h, 97, 244)
    distance = ndi.distance_transform_cdt(water)
    h[water] = np.maximum(52, 94-distance[water]*2.1)
    heights = h.round().astype('uint8')
    Image.fromarray(heights).save(path / 'heightmap.bmp')
    # Softer light than the relief itself: ridges must not compete with counters.
    dy, dx = np.gradient(smooth(h, 1.8)[::2, ::2] / 7.5)
    normal = np.stack([-dx, dy, np.ones_like(dx)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    Image.fromarray((127.5 + 127.5*normal).round().astype('uint8')).save(path / 'world_normal.bmp')

    relief = ndi.maximum_filter(altitude, 15) - ndi.minimum_filter(altitude, 15)
    relief = smooth(relief, 3)
    urban, glow = settlements(towns, places, owner)
    trees = smooth(cover[..., 0], 1.3) + .07*texture
    crops = smooth(cover[..., 1], 2) + .06*texture
    # Fields between Pskov, Smolensk and Moscow have grown over since 1914.
    trees -= .15 * np.clip((lon-26)/4, 0, 1) * np.clip((lat-53.5)/2, 0, 1)
    terrain = np.where(crops > .5, 5, 0).astype('uint8')
    terrain[trees > .40] = 4
    terrain[trees > .60] = 1
    bog = wetlands(cover, altitude, relief, rivers, lon, lat, texture)
    # Wooded islands stand above the open mire.
    terrain[bog & ~((trees > .66) & (texture > .12))] = 9
    hills = (relief > 125) | (altitude > 480)
    terrain[hills & (trees <= .5)] = 17
    terrain[hills & (trees <= .5) & (crops > .3)] = 2
    mountain = (relief > 420) | ((altitude > 900) & (relief > 180))
    terrain[mountain] = 6
    terrain[mountain & (trees > .5)] = 10
    terrain[altitude > 2350 + 90*texture] = 16
    terrain[urban] = 13
    terrain[owner == 0] = 15
    terrain[owner == LAKE] = 14
    look = calm(terrain)
    indexed(path / 'terrain.bmp', look, PALETTE)
    indexed(path / 'cities.bmp', np.full(SIZE, 15, 'uint8'), PALETTE)
    # The game samples this layer at 75/256 of the province raster.
    rows = (np.arange(HEIGHT*75//256) + .5) * 256/75
    cols = (np.arange(WIDTH*75//256) + .5) * 256/75
    at = np.ix_(rows.astype(int), cols.astype(int))
    share, ground = trees[at], look[at]
    wood = np.zeros(share.shape, 'uint8')
    # Sparse trees inside the woods only, so that they do not hide small counters.
    wooded = np.isin(ground, (2, 4, 17, 20)) & (altitude[at] < 1650)
    chance = rng.random(share.shape)
    wood[wooded & (share > .42) & (chance < .45*share)] = 5
    wood[wooded & (share > .66) & (chance < .30)] = 6
    indexed(path / 'trees.bmp', wood, {0: 'ff0000', 5: '144736', 6: '22552d'})
    indexed(path / 'rivers.bmp', rivers, RIVER)

    directory = path / 'terrain'
    directory.mkdir(exist_ok=True)
    tint = colour_map(look, cover, h, water, texture, urban)
    half = Image.fromarray(tint).resize((WIDTH//2, HEIGHT//2), Image.Resampling.BOX)
    light = np.clip(glow[::2, ::2]*190, 0, 255).astype('uint8')
    half.putalpha(Image.fromarray(light))
    half.save(directory / 'colormap_rgb_cityemissivemask_a.dds')
    # Pale shallows, a green shelf, dark open sea.
    depth = np.clip(distance[::2, ::2].astype('f') / 58, 0, 1) ** .6
    depth = smooth(depth, 2)
    stops = [0, .25, .6, 1]
    ramp = [(104, 142, 138), (70, 116, 126), (42, 82, 104), (24, 54, 82)]
    ocean = np.stack([np.interp(depth, stops, [c[k] for c in ramp]) for k in range(3)], axis=2)
    ocean = Image.fromarray(ocean.astype('uint8'))
    for level in range(3):
        ocean.convert('RGBA').save(directory / f'colormap_water_{level}.dds')
        ocean = ocean.resize((ocean.width//2, ocean.height//2))

    # Combat terrain: the most common group, not the most common texture.
    group = np.array([GROUPS.index(TERRAIN.get(i, 'plains')) for i in range(18)])
    counts = np.bincount((grid*len(GROUPS) + group[terrain]).ravel(),
                         minlength=len(country)*len(GROUPS)).reshape(-1, len(GROUPS))
    area = counts.sum(axis=1)
    types = counts.argmax(axis=1)
    dry = types < GROUPS.index('mountain')
    types[dry & (counts[:, GROUPS.index('marsh')] > .33*area)] = GROUPS.index('marsh')
    # A small town does not turn the countryside around it into a city.
    for city in towns.values():
        if city.vp >= 10:
            types[grid[city.y, city.x]] = GROUPS.index('urban')
    for place in places:
        if place.city:
            types[grid[place.y, place.x]] = GROUPS.index('urban')
    return heights, np.array(GROUPS)[types]

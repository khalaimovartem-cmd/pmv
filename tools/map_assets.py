"""Indexed bitmaps and colour maps for the 1914 theatre."""
import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

from geography import degrees, layer
from map_grid import WIDTH, HEIGHT, SIZE, LAKE, noise

TERRAIN = {0: 'plains', 1: 'forest', 6: 'mountain', 9: 'marsh', 13: 'urban',
           14: 'lakes', 15: 'ocean', 17: 'hills'}
PALETTE = {0: '9fbf60', 1: '236d38', 6: '906642', 9: '59a6b0', 13: 'ffe658',
           14: '518dc6', 15: '193f74', 17: 'b6a36f'}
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


def textures(path, grid, country, towns, rivers):
    rng = np.random.default_rng(1914)
    altitude = layer('elevation.png', 0, Image.Resampling.BILINEAR).astype('f')
    owner = country[grid]
    water = (owner == 0) | (owner == LAKE)
    altitude[water] = 0
    y, x = degrees()
    h = np.clip(98 + altitude**.79 * .224, 98, 244)
    distance = ndi.distance_transform_cdt(water)
    h[water] = np.maximum(52, 94-distance[water]*1.6)
    heights = h.round().astype('uint8')
    Image.fromarray(heights).save(path / 'heightmap.bmp')
    dy, dx = np.gradient(ndi.gaussian_filter(h, 1.6)[::2, ::2] / 6)
    normal = np.stack([-dx, dy, np.ones_like(dx)], axis=2)
    normal /= np.linalg.norm(normal, axis=2, keepdims=True)
    Image.fromarray((127.5 + 127.5*normal).round().astype('uint8')).save(path / 'world_normal.bmp')

    urban = Image.new('L', (WIDTH, HEIGHT))
    draw = ImageDraw.Draw(urban)
    for city in towns.values():
        radius = round(2 + city.vp**.7)
        draw.ellipse((city.x-radius, city.y-radius, city.x+radius, city.y+radius), 1)
    urban = np.asarray(urban).astype(bool) & ~water
    # Forest and wetland cover is a regional approximation, not a land survey.
    vegetation = noise(rng, 88)*.54 + noise(rng, 23)*.55 + noise(rng, 6)*.32
    polesia = ((x-27.5)/4.3)**2 + ((y-52.04)/.76)**2 < 1
    bogs = polesia | (((x-26.8)/1.9)**2 + ((y-56.9)/.42)**2 < 1)
    forest = vegetation + np.clip((y-53)*.09, -.38, .72) + .25*polesia > .38
    terrain = np.zeros(SIZE, 'uint8')
    terrain[forest] = 1
    terrain[bogs & (vegetation < .14) & (altitude < 185)] = 9
    relief = ndi.maximum_filter(altitude, 19) - ndi.minimum_filter(altitude, 19)
    terrain[(altitude > 385) | (relief > 230)] = 17
    terrain[(altitude > 840) | (relief > 560)] = 6
    terrain[urban] = 13
    terrain[owner == 0] = 15
    terrain[owner == LAKE] = 14
    indexed(path / 'terrain.bmp', terrain, PALETTE)
    indexed(path / 'cities.bmp', np.full(SIZE, 15, 'uint8'), PALETTE)
    trees = np.where((terrain[::3, ::3][:HEIGHT//3, :WIDTH//3] == 1) & (rng.random((HEIGHT//3, WIDTH//3)) < .55),
                     np.where(y[::3][:HEIGHT//3] > 54, 6, 5), 0).astype('uint8')
    indexed(path / 'trees.bmp', trees, {0: 'ff0000', 5: '144736', 6: '22552d'})
    indexed(path / 'rivers.bmp', rivers, RIVER)

    directory = path / 'terrain'
    directory.mkdir(exist_ok=True)
    colors = np.zeros((18, 3), 'f')
    for index, rgb in {0:(128,137,86), 1:(69,98,63), 6:(138,129,111),
                       9:(85,118,92), 13:(124,112,96), 14:(83,113,123),
                       15:(83,113,123), 17:(132,130,86)}.items():
        colors[index] = rgb
    tint = colors[terrain[::2, ::2]] + 7*vegetation[::2, ::2, None]
    texture = Image.fromarray(np.clip(tint, 0, 255).astype('uint8'))
    texture.putalpha(Image.fromarray((urban[::2, ::2]*160).astype('uint8')))
    texture.save(directory / 'colormap_rgb_cityemissivemask_a.dds')
    depth = np.clip(distance[::2, ::2, None] / 72, 0, 1)
    ocean = Image.fromarray(np.uint8([70,118,129] - depth * [40,51,43]))
    for level in range(3):
        ocean.convert('RGBA').save(directory / f'colormap_water_{level}.dds')
        ocean = ocean.resize((ocean.width//2, ocean.height//2))
    counts = np.bincount((grid*18 + terrain).ravel(), minlength=len(country)*18)
    types = counts.reshape(-1, 18).argmax(axis=1)
    for city in towns.values():
        if city.vp >= 10:
            types[grid[city.y, city.x]] = 13
    return heights, types

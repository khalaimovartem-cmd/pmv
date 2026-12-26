"""Fetch only the terrain inputs needed when refreshing June Front."""
import io
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
import june_front as jf

geo = jf.geo
cache = geo.CACHE
cache.mkdir(parents=True, exist_ok=True)
size = (geo.THEATRE, geo.HEIGHT)


def download(name, url, limit=None):
    path = cache / name
    if not path.exists():
        headers = {'Range': f'bytes=0-{limit-1}'} if limit else {}
        for attempt in range(4):
            try:
                with urlopen(Request(url, headers=headers), timeout=35) as stream:
                    data = stream.read(limit or -1)
                path.write_bytes(data)
                break
            except HTTPError as exc:
                if exc.code == 404:
                    raise
                if attempt == 3:
                    raise
            except OSError:
                if attempt == 3:
                    raise
            time.sleep(2**attempt)
    return path


def terrain_tile(pair):
    x, y = pair
    url = f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/6/{x}/{y}.png'
    tile = np.asarray(Image.open(download(f'dem-{x}-{y}.png', url)), dtype=np.float32)
    return tile[..., 0]*256 + tile[..., 1] + tile[..., 2]/256 - 32768


def mosaic(reader, xs, ys):
    with ThreadPoolExecutor(max_workers=6) as pool:
        rows = []
        for y in ys:
            rows.append(np.hstack(list(pool.map(reader, [(x, y) for x in xs]))))
            print(reader.__name__, y, flush=True)
    return np.vstack(rows)


def elevation():
    x = (np.linspace(geo.WEST, geo.EAST, size[0])/360 + .5)*64
    lat = np.linspace(geo.NORTH, geo.SOUTH, size[1])
    y = 32 - 32*np.arcsinh(np.tan(np.deg2rad(lat)))/np.pi
    x0, y0 = int(x[0]), int(y[0])
    tiles = mosaic(terrain_tile, range(x0, int(x[-1])+1), range(y0, int(y[-1])+1))
    coords = np.meshgrid((y-y0)*256-.5, (x-x0)*256-.5, indexing='ij')
    dem = ndi.map_coordinates(tiles, coords, order=1, mode='nearest')
    Image.fromarray((np.maximum(dem, 0)*10).round().astype('uint16')).save(jf.DATA/'elevation.png')


def land_cover(pair):
    import tifffile
    x, y = pair
    name = f'N{y:02d}E{x:03d}'
    url = ('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/'
           f'ESA_WorldCover_10m_2021_v200_{name}_Map.tif')
    try:
        path = download(f'{name}.tif.part', url, 1572864)
    except HTTPError as exc:
        if exc.code != 404:
            raise
        return np.zeros((300, 300, 3), dtype='uint8')
    with tifffile.TiffFile(io.BytesIO(path.read_bytes())) as tif:
        classes = next(p for p in tif.pages if p.shape == (1125, 1125)).asarray()
    layers = []
    for group in [(10,), (40,), (90, 100)]:
        band = Image.fromarray(np.isin(classes, group).astype('uint8')*255)
        layers.append(np.asarray(band.resize((300, 300), Image.Resampling.BOX)))
    return np.dstack(layers)


def cover():
    tiles = mosaic(land_cover, range(9, 63, 3), range(69, 32, -3))
    image = Image.fromarray(tiles[:3700]).resize(size, Image.Resampling.BOX)
    Image.fromarray(np.asarray(image)//16*17).save(jf.DATA/'cover.png')


def vectors():
    for layer in ['land', 'rivers', 'eu_rivers', 'lakes', 'eu_lakes']:
        list(geo.features(layer))
    download('admin.zip', 'https://naturalearth.s3.amazonaws.com/10m_cultural/ne_10m_admin_0_countries.zip')
    geo.rivers()


if __name__ == '__main__':
    for action in sys.argv[1:] or ['vectors', 'elevation', 'cover']:
        {'vectors': vectors, 'elevation': elevation, 'cover': cover}[action]()

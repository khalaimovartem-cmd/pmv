"""Prepare the reusable WGS84 data for November Dawn. Run only to refresh sources."""
import json
from pathlib import Path
from urllib.request import urlretrieve

import numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import shapefile
from shapely.geometry import box, shape

ROOT = Path(__file__).resolve().parents[1]
CACHE = ROOT / 'build/geo'
DATA = ROOT / 'data/map'
# Canvas. HOI4 needs multiples of 256 and at most about 13 238 272 pixels.
WIDTH, HEIGHT = 4608, 2816
# Theatre, degrees. It fills the columns LEFT..RIGHT-1 and the full height.
WEST, EAST, SOUTH, NORTH = 12, 39, 42, 61
# HOI4 joins the west and east edges of the map, and a country wider than half
# of the canvas gets its name laid across that seam. The columns outside the
# theatre are empty water that keeps every country below that limit.
THEATRE = round((EAST-WEST) * HEIGHT / (NORTH-SOUTH) * .6333)
LEFT = (WIDTH-THEATRE) // 2
RIGHT = LEFT + THEATRE
KM_PER_PIXEL = round(111.2 * (NORTH-SOUTH) / HEIGHT, 3)
FRAME = box(WEST, SOUTH, EAST, NORTH)
TAGS = ['SEA', 'SOV', 'GER', 'AUS', 'SWE', 'NOR', 'DEN', 'ITA',
        'MNT', 'SER', 'ALB', 'BUL', 'ROM', 'TUR', 'LAKE']
COUNTRIES = ['Russia', 'Germany', 'Austria-Hungary', 'Sweden', 'Norway',
             'Denmark', 'Italy', 'Montenegro', 'Serbia', 'Albania', 'Bulgaria',
             'Romania', 'Ottoman Empire']


def pixel(lon, lat):
    return (LEFT + round((lon - WEST) * (THEATRE - 1) / (EAST - WEST)),
            round((NORTH - lat) * (HEIGHT - 1) / (NORTH - SOUTH)))


def degrees():
    """Latitude column and longitude row of the canvas, for broadcasting."""
    lon = WEST + (np.arange(WIDTH) - LEFT) * (EAST - WEST) / (THEATRE - 1)
    return np.linspace(NORTH, SOUTH, HEIGHT)[:, None], lon[None]


def layer(name, outside, resample=Image.Resampling.NEAREST):
    """Fit a stored layer to the theatre and fill the columns around it."""
    image = Image.open(DATA / name)
    if image.mode == 'RGB':
        image = image.resize((THEATRE, HEIGHT), resample)
        pad = [(0, 0), (LEFT, WIDTH-RIGHT), (0, 0)]
        return np.pad(np.asarray(image), pad, constant_values=outside)
    dtype = np.asarray(image).dtype
    if resample != Image.Resampling.NEAREST:
        image = image.convert('F')
    result = np.full((HEIGHT, WIDTH), outside, dtype)
    result[:, LEFT:RIGHT] = np.asarray(image.resize((THEATRE, HEIGHT), resample))
    return result


def fetch(name, url):
    path = CACHE / name
    if not path.exists():
        temp = path.with_suffix('.part')
        urlretrieve(url, temp)
        temp.replace(path)
    return path


def features(layer):
    names = {'land': 'land', 'lakes': 'lakes', 'eu_lakes': 'lakes_europe',
             'rivers': 'rivers_lake_centerlines', 'eu_rivers': 'rivers_europe'}
    url = f'https://naturalearth.s3.amazonaws.com/10m_physical/ne_10m_{names[layer]}.zip'
    with shapefile.Reader(str(fetch(layer + '.zip', url))) as reader:
        for record in reader.iterShapeRecords(bbox=FRAME.bounds):
            geom = shape(record.shape)
            if not geom.is_valid:
                geom = geom.buffer(0)
            yield record.record, geom.intersection(FRAME)


def parts(geom):
    if geom.is_empty:
        return
    if hasattr(geom, 'geoms'):
        for sub in geom.geoms:
            yield from parts(sub)
    else:
        yield geom


def paint(draw, geom, value):
    for poly in parts(geom):
        if poly.geom_type == 'Polygon':
            draw.polygon([pixel(*point) for point in poly.exterior.coords], value)
            for hole in poly.interiors:
                draw.polygon([pixel(*point) for point in hole.coords], 0)


def political():
    """Owners of 1914 without coasts, from the map of Jack Kavanagh."""
    borders = Image.new('L', (WIDTH, HEIGHT))
    url = 'https://zenodo.org/api/records/21341486/files/europe_1914_low_res.geojson/content'
    source = json.loads(fetch('europe.geojson', url).read_text(encoding='utf-8'))
    for item in source['features']:
        name = item['properties']['name']
        if name in COUNTRIES:
            geom = shape(item['geometry']).buffer(0).intersection(FRAME)
            paint(ImageDraw.Draw(borders), geom, COUNTRIES.index(name) + 1)
    return np.array(borders)


def boundaries():
    land = Image.new('L', (WIDTH, HEIGHT))
    for _, geom in features('land'):
        paint(ImageDraw.Draw(land), geom, 1)
    sea = np.asarray(land) == 0
    # Different source scales leave narrow coastal gaps. Use the nearest owner.
    owner = political()
    missing = (owner == 0) & ~sea
    nearest = ndi.distance_transform_edt(owner == 0, return_distances=False, return_indices=True)
    owner[missing] = owner[tuple(nearest[:, missing])]
    owner[sea] = 0
    # Åland belonged to the Grand Duchy of Finland. Restore the Austrian
    # Littoral around Trieste where the historical layer follows a later line.
    for west, south, east, north, old, new in [
        (19.45, 59.65, 21.3, 60.65, 'SWE', 'SOV'),
        (13.58, 45.42, 13.99, 45.86, 'ITA', 'AUS'),
    ]:
        x0, y0 = pixel(west, north)
        x1, y1 = pixel(east, south)
        subset = owner[y0:y1, x0:x1]
        subset[subset == TAGS.index(old)] = TAGS.index(new)

    lakes = Image.new('L', land.size)
    draw = ImageDraw.Draw(lakes)
    for layer in ['lakes', 'eu_lakes']:
        for record, geom in features(layer):
            if layer == 'lakes' and record.featurecla == 'Reservoir':
                continue
            if layer == 'eu_lakes' and record.lke_type != 'N':
                continue
            paint(draw, geom, 1)
    # Generalised small lakes omitted in the global layer, southern East Prussia.
    for lon, lat, dx, dy in [(21.73, 53.76, .10, .045), (21.73, 54.10, .054, .069),
                             (21.56, 53.94, .025, .09), (21.82, 53.93, .045, .031),
                             (21.78, 53.63, .027, .046), (21.14, 53.83, .024, .053)]:
        draw.ellipse([pixel(lon-dx, lat+dy), pixel(lon+dx, lat-dy)], 1)
    owner[(np.asarray(lakes) == 1) & ~sea] = TAGS.index('LAKE')
    Image.fromarray(owner[:, LEFT:RIGHT]).save(DATA / 'borders.png')


def elevation():
    # Terrarium zoom 8, exact tile envelope of the map. Stored in decimetres:
    # whole metres are too coarse to tell a bog from the meadow above it.
    x = (np.linspace(WEST, EAST, THEATRE) / 360 + .5) * 256
    y = 128 - 128 * np.arcsinh(np.tan(np.deg2rad(np.linspace(NORTH, SOUTH, HEIGHT)))) / np.pi
    x0, y0 = int(x[0]), int(y[0])
    rows = []
    for row in range(y0, int(y[-1]) + 1):
        tiles = []
        for col in range(x0, int(x[-1]) + 1):
            url = f'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/8/{col}/{row}.png'
            tile = np.asarray(Image.open(fetch(f'tile8-{col}-{row}.png', url)), dtype=np.float32)
            tiles.append(tile[..., 0]*256 + tile[..., 1] + tile[..., 2]/256 - 32768)
        rows.append(np.hstack(tiles))
    x, y = (x - x0) * 256 - .5, (y - y0) * 256 - .5
    mosaic = ndi.gaussian_filter(np.vstack(rows), .8)
    heights = ndi.map_coordinates(mosaic, np.meshgrid(y, x, indexing='ij'),
                                  order=1, mode='nearest')
    Image.fromarray((np.maximum(0, heights)*10).round().astype('uint16')).save(DATA / 'elevation.png')


def rivers():
    lines = []
    for layer in ['rivers', 'eu_rivers']:
        for record, geom in features(layer):
            if 'Canal' in record.featurecla:
                continue
            for line in parts(geom):
                if line.geom_type != 'LineString' or line.length < .20:
                    continue
                points = [[round(v, 4) for v in p[:2]] for p in line.simplify(.006).coords]
                lines.append([record.name, record.scalerank, points])
    (DATA / 'rivers.json').write_text(json.dumps(lines, ensure_ascii=False), encoding='utf-8')


def cover():
    """Shares of trees, fields and wetland from ESA WorldCover 2021."""
    # Imported here: only a refresh of the sources needs it.
    import rasterio
    size = 1125
    south = SOUTH // 3 * 3
    west = WEST // 3 * 3
    rows = []
    for lat in range(south, NORTH, 3):
        tiles = []
        for lon in range(west, EAST, 3):
            path = CACHE / f'cover-N{lat}E{lon:03d}.npy'
            if not path.exists():
                url = ('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/'
                       f'ESA_WorldCover_10m_2021_v200_N{lat:02d}E{lon:03d}_Map.tif')
                try:
                    with rasterio.open(url) as source:
                        np.save(path, source.read(1, out_shape=(size, size)))
                except rasterio.errors.RasterioIOError as error:
                    if '404' not in str(error):
                        raise
                    # Tiles without any land are not published.
                    np.save(path, np.full((size, size), 80, 'uint8'))
            tiles.append(np.load(path))
        rows.append(np.hstack(tiles))
    classes = np.vstack(rows[::-1])
    north = south + 3*len(rows)
    scale = size / 3
    top, left = round((north-NORTH)*scale), round((WEST-west)*scale)
    classes = classes[top:top+round((NORTH-SOUTH)*scale), left:left+round((EAST-WEST)*scale)]
    channels = []
    for wanted in [(10,), (40,), (90, 100)]:
        share = Image.fromarray(np.isin(classes, wanted).astype('uint8')*255)
        share = np.asarray(share.resize((THEATRE, HEIGHT), Image.Resampling.BOX))
        channels.append((share//16*17).astype('uint8'))
    Image.fromarray(np.dstack(channels)).save(DATA / 'cover.png')


if __name__ == '__main__':
    CACHE.mkdir(exist_ok=True, parents=True)
    DATA.mkdir(exist_ok=True, parents=True)
    boundaries()
    elevation()
    cover()
    rivers()

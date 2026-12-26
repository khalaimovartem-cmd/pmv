"""Generalised control at the opening of 22 June. Work only on named source areas."""
import sys
from pathlib import Path

import numpy as np
import shapefile
from PIL import Image, ImageDraw
from scipy import ndimage as ndi

sys.path.insert(0, str(Path(__file__).resolve().parent))
from june_front import geo, DATA

BASE = {
    'SOV': 'UKR BLR UZB KAZ LTU RUS EST LVA GEO AZE ARM MDA TKM KAB',
    'GER': 'CZE DEU NOR POL AUT SRB SVN', 'FIN': 'FIN ALD', 'SWI': 'CHE LIE',
    'HUN': 'HUN', 'ROM': 'ROU', 'SLO': 'SVK', 'CRO': 'HRV BIH',
    'BUL': 'BGR MKD', 'ITA': 'ITA GRC MNE ALB KOS VAT SMR',
    'SWE': 'SWE', 'TUR': 'TUR', 'PER': 'IRN', 'IRQ': 'IRQ', 'SYR': 'SYR',
    'AFG': 'AFG', 'DEN': 'DNK', 'FRA': 'FRA TUN', 'ENG': 'CYP CYN ESB CNM MLT'
}
# Polygon assignments are clipped to modern administrative areas so that
# extending a polyline to the coast cannot change the opposite bank.
CHANGES = [
    ('RUS', 'GER', [(18,53),(23.1,53),(23.1,55.55),(18,55.55)]),
    ('LTU', 'GER', [(20,55.99),(21.07,55.89),(21.39,55.74),(21.61,55.38),
                    (22.52,55.08),(23,54.8),(20,54.6)]),
    ('POL', 'SOV', [(22.8,53.79),(23.14,53.89),(23.46,54.03),(23.55,54.34),
                    (24.3,54.6),(25,54.6),(25,48.8),(22.83,48.8),(22.47,49.19),
                    (22.32,49.43),(22.2,49.62),(22.5,49.69),(22.77,49.79),
                    (22.88,50.02),(23.05,50.19),(23.55,50.39),(24.05,50.36),
                    (24.04,50.91),(23.65,51.25),(23.46,51.65),(23.64,52.09),
                    (23.31,52.28),(22.76,52.38),(22.48,52.37),(22.02,52.65),
                    (21.82,52.70),(21.7,53.05),(21.88,53.3),(22.57,53.66)]),
    ('RUS', 'FIN', [(28.45,69.07),(29.0,69.59),(31.49,69.85),(31.89,69.85),
                    (31.7,69.46),(30.0,67.92),(29.0,68.05)]),
    ('FIN', 'SOV', [(22.7,59.72),(23.04,59.89),(23.17,59.83),(23.04,59.7)]),
    ('SVK', 'HUN', [(17.22,47.72),(17.65,48.17),(18.14,48.18),(18.89,48.12),
                    (19.9,48.38),(20.36,48.59),(20.87,48.6),(21.28,48.76),
                    (21.79,48.52),(22.15,48.95),(22.58,49.13),(22.8,47.57)]),
    ('UKR', 'HUN', [(21.9,49.1),(22.55,49.05),(22.87,49.01),(23.17,48.85),
                    (23.56,48.68),(24.17,48.45),(24.48,48.24),(24.68,47.97),
                    (24.94,47.74),(23.1,47.59),(21.9,48.12)]),
    ('ROU', 'HUN', [(21.3,46.84),(22.0,46.89),(22.53,46.79),(23.63,46.7),
                    (24.42,46.46),(25.3,46.04),(26.32,45.85),(26.22,46.63),
                    (25.5,47.15),(25.03,47.62),(24.92,48.26),(21,48.19)]),
    ('SRB HRV', 'HUN', [(18.47,45.8),(18.89,45.55),(19.83,45.23),(20.24,45.25),
                        (20.07,45.75),(20.14,46.31),(18.5,46.2)]),
    ('SRB', 'CRO', [(19.04,45.57),(19.86,45.2),(20.39,44.84),(19.08,44.92)]),
    ('SVN HRV', 'HUN', [(16.03,46.93),(16.12,46.6),(16.34,46.36),(16.94,46.29),
                        (17.48,46.11),(17.42,46.75)]),
    ('SVN HRV', 'ITA', [(13,46.54),(14.13,46.13),(14.64,46.09),(15.46,45.94),
                        (15.08,45.48),(14.72,45.27),(14.56,44.4),(13,44.44)]),
    ('HRV', 'ITA', [(14.7,44.59),(15.62,44.21),(16.65,43.58),(16.38,43.27),(14.85,43.9)]),
    ('MKD', 'ITA', [(20.1,42.5),(21.21,42.2),(20.99,41.45),(20.92,40.86),(20.2,40.8)]),
    ('GRC', 'BUL', [(23.8,41.7),(23.87,40.76),(25.87,40.7),(26.3,41.85)]),
    ('GRC', 'GER', [(22.36,41.24),(23.87,41.41),(23.87,40.17),(22.4,39.97)]),
    ('GRC', 'GER', [(25.99,40.68),(26.25,41.89),(27,41.9),(27,40.66)]),
    ('GRC', 'GER', [(23.08,37.57),(24.11,37.57),(24.11,38.2),(23.08,38.2)]),
    ('GRC', 'GER', [(23.2,35.87),(25.5,35.83),(25.4,35),(23,35)]),
]


def raster():
    return Image.new('L', (geo.WIDTH, geo.HEIGHT))


def political():
    codes = {code: tag for tag, codes in BASE.items() for code in codes.split()}
    areas = raster()
    with shapefile.Reader(str(geo.CACHE/'admin.zip')) as reader:
        for record in reader.iterShapeRecords(bbox=geo.FRAME.bounds):
            geom = geo.shape(record.shape).buffer(0).intersection(geo.FRAME)
            if not geom.is_empty:
                geo.paint(ImageDraw.Draw(areas), geom, list(codes).index(record.record.ADM0_A3)+1)
    ids = np.asarray(areas)
    owner = np.array([0] + [geo.TAGS.index(tag) for tag in codes.values()], dtype='uint8')[ids]
    for sources, tag, coords in CHANGES:
        mask = raster()
        ImageDraw.Draw(mask).polygon([geo.pixel(*p) for p in coords], 1)
        allowed = [list(codes).index(code)+1 for code in sources.split()]
        owner[(np.asarray(mask) == 1) & np.isin(ids, allowed)] = geo.TAGS.index(tag)
    return owner


def build():
    land = raster()
    for _, geom in geo.features('land'):
        geo.paint(ImageDraw.Draw(land), geom, 1)
    owner = political()
    missing = (owner == 0) & (np.asarray(land) == 1)
    nearest = ndi.distance_transform_edt(owner == 0, return_distances=False, return_indices=True)
    owner[missing] = owner[tuple(nearest[:, missing])]
    owner[np.asarray(land) == 0] = 0
    lakes = raster()
    for layer in ['lakes', 'eu_lakes']:
        for rec, geom in geo.features(layer):
            if layer == 'lakes' and rec.featurecla == 'Reservoir':
                continue
            if layer == 'eu_lakes' and rec.lke_type != 'N':
                continue
            geo.paint(ImageDraw.Draw(lakes), geom, 1)
    owner[(np.asarray(lakes) == 1) & (owner != 0)] = geo.TAGS.index('LAKE')
    image = Image.fromarray(owner)
    draw = ImageDraw.Draw(image)
    # Keep narrow navigation channels open at the scale of the grid.
    for coords in [
        [(29.2,41.45),(29.05,41.13),(29.02,41.02),(28.92,40.85)],
        [(26.8,40.45),(26.45,40.21),(26.22,40.04),(25.99,39.94)],
        [(36.72,45.63),(36.62,45.34),(36.55,45.12),(36.51,44.92)],
        [(12.62,55.06),(12.76,55.6),(12.63,56.04),(12.43,56.27)],
        [(11.1,55.03),(10.9,55.37),(10.75,55.98)],
        [(29.5,60.0),(30.18,59.96)],
        [(14.26,54.04),(14.26,53.79),(14.54,53.66),(14.61,53.46)],
    ]:
        draw.line([geo.pixel(*p) for p in coords], 0, 5)
    image.crop((geo.LEFT, 0, geo.RIGHT, geo.HEIGHT)).save(DATA/'borders.png')


if __name__ == '__main__':
    build()

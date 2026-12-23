"""Refresh the optional western raster inputs from upstream. See WESTERN_FRONT.md."""
import io
import json
import sys
from pathlib import Path
from urllib.request import Request, urlopen

import numpy as np
from PIL import Image
import tifffile

sys.path.insert(0, str(Path(__file__).resolve().parent))
from western_front import DATA, geo, boundaries


def tile(lon, lat):
    name = f"N{lat:02d}{'W' if lon < 0 else 'E'}{abs(lon):03d}"
    path = geo.CACHE / f'wc-{name}.npy'
    if not path.exists():
        url = ('https://esa-worldcover.s3.eu-central-1.amazonaws.com/v200/2021/map/'
               f'ESA_WorldCover_10m_2021_v200_{name}_Map.tif')
        # COG stores the overviews first. Read only the 1:16 overview.
        with urlopen(Request(url, headers={'Range': 'bytes=0-4194303'})) as stream:
            with tifffile.TiffFile(io.BytesIO(stream.read(4194304))) as tif:
                data = next(p for p in tif.pages if p.shape == (2250, 2250)).asarray()
                np.save(path, data)
    return np.load(path)


def cover():
    classes = np.block([[tile(x, y) for x in range(-3, 12, 3)] for y in (51, 48, 45)])
    top, bottom = [round((54-lat)*750) for lat in [geo.NORTH, geo.SOUTH]]
    left, right = [round((lon+3)*750) for lon in [geo.WEST, geo.EAST]]
    classes = classes[top:bottom, left:right]
    channels = []
    for wanted in [(10,), (40,), (90, 100)]:
        share = Image.fromarray(np.isin(classes, wanted).astype('uint8')*255)
        share = share.resize((geo.THEATRE, geo.HEIGHT), Image.Resampling.BOX)
        channels.append((np.asarray(share)//16*17).astype('uint8'))
    Image.fromarray(np.dstack(channels)).save(DATA / 'cover.png')


def rivers():
    geo.rivers()
    path = DATA / 'rivers.json'
    lines = json.loads(path.read_text(encoding="utf-8"))
    for row in lines:
        if row[0] in {'Somme', 'Ill', 'Ruhr', 'Aube', 'Eure', 'Glan', 'Lippe', 'Limmat', 'Reuss'}:
            row[1] = 9
    # Generalised tributaries missing from Natural Earth's Europe layer.
    # "Aire" in that layer continues down the Aisne and the lower Oise.
    lines.extend([
        ['Yser', 9, [[2.34,50.84],[2.43,50.87],[2.58,50.89],[2.65,50.94],
                     [2.77,50.96],[2.857,51.03],[2.82,51.08],[2.729,51.153]]],
        ['Lys', 9, [[2.21,50.54],[2.4,50.63],[2.55,50.59],[2.72,50.616],
                    [2.878,50.69],[3.02,50.77],[3.266,50.83],[3.4,50.90],
                    [3.52,50.98],[3.62,51.01],[3.73,51.05]]],
        ['Sambre', 9, [[3.71,50.03],[3.69,50.11],[3.83,50.19],[3.97,50.28],
                       [4.15,50.30],[4.28,50.34],[4.44,50.41],[4.63,50.45],[4.88,50.46]]],
        ['Oise', 9, [[4.33,49.99],[4.08,49.93],[3.86,49.90],[3.63,49.90],
                     [3.5,49.79],[3.36,49.66],[3.22,49.62],[3.02,49.54],[2.89,49.44],[2.82,49.41]]],
        ['Aisne', 9, [[5.19,48.95],[5.01,49.03],[4.90,49.09],[4.86,49.26],
                      [4.75,49.32],[4.71,49.4]]],
        ['Scarpe', 10, [[2.5,50.34],[2.78,50.30],[2.97,50.29],[3.08,50.37],
                        [3.29,50.42],[3.45,50.45],[3.54,50.5]]],
        ['Canche', 10, [[2.42,50.25],[2.29,50.29],[2.08,50.38],[1.76,50.47],[1.59,50.52]]],
        ['Ourcq', 10, [[3.51,49.17],[3.30,49.18],[3.13,49.13],[3.06,49.05],[3.04,49.00]]],
        ['Meurthe', 9, [[7.00,48.07],[6.94,48.28],[6.84,48.41],[6.74,48.45],
                        [6.50,48.58],[6.30,48.60],[6.20,48.69],[6.13,48.77]]],
        ['Seille', 10, [[6.83,48.78],[6.61,48.78],[6.36,48.86],[6.17,48.94],
                        [6.18,49.12]]],
        ['Vesle', 10, [[4.74,49.03],[4.51,49.08],[4.23,49.15],[4.03,49.25],
                       [3.90,49.29],[3.68,49.31],[3.55,49.35],[3.46,49.41]]],
    ])
    path.write_text(json.dumps(lines, ensure_ascii=False), encoding='utf-8')


if __name__ == '__main__':
    geo.CACHE.mkdir(parents=True, exist_ok=True)
    boundaries()
    rivers()
    geo.elevation()
    cover()

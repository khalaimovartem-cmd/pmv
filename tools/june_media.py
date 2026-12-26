"""Photographs on the loading screens, the moving background of the main menu and the song of June Front.

Sources lie in data/ww2/media: photographs with their list photos.csv, 95 frames of newsreel in
menu_film.mp4 and the song. `python tools/june_media.py` writes them into june_front/, `check`
only checks the result. Needs Pillow, NumPy and ffmpeg (for the film).

Every loading screen of the game and of its DLCs is replaced by a file with the same name. The menu
offers the film and nine photographs (common/frontend/backgrounds). The game can not play video
there, so the film is one sheet of frames, and gfx/FX/jf_menu.shader shows them one after another.
"""
import csv
import re
import shutil
import struct
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parent.parent
MOD = ROOT / 'june_front'
MEDIA = ROOT / 'data/ww2/media'
SCREEN = (1920, 1440)  # the size of the vanilla screens; a wide monitor shows the middle 3/4 of the height
SMALL = (192, 144)
SHEET, FPS = (8, 12), 12  # as in gfx/FX/jf_menu.shader; the last cell is the marker
SOURCE = (960, 720)
FRAME = (784, 440)  # the middle 3/4 of the height, which is all that a 16:9 monitor shows
LIMIT = 16*2**20  # the game refuses a texture whose data takes this much, tested in version 1.20.2
FRAMES = SHEET[0]*SHEET[1] - 1
MARKER = (255, 0, 255)
MENU = [f'load_{i}' for i in range(1, 10)]
# The tone of a silver print, as in june_style.py
SHADOW, LIGHT = np.float32([.985, .995, 1.01]), np.float32([1.03, 1.0, .935])


def photos():
    with (MEDIA / 'photos.csv').open(encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))


def tone(grey):
    """Grey picture to a toned one: cool shadows, warm lights."""
    level = np.arange(256, dtype='f')[:, None]
    table = np.clip(level*(SHADOW + (LIGHT-SHADOW)*level/255), 0, 255).round().astype('uint8')
    return Image.fromarray(table[np.asarray(grey)])


def levels(grey, low, high):
    """Stretch the contrast between two percentiles."""
    a, b = np.percentile(np.asarray(grey), [low, high])
    return grey.point([round(min(max((i-a)/(b-a), 0), 1)*255) for i in range(256)])


def crop(image, size, focus_x, focus_y):
    scale = max(size[0]/image.width, size[1]/image.height)
    w, h = size[0]/scale, size[1]/scale
    left = min(max(focus_x*image.width - w/2, 0), image.width - w)
    top = min(max(focus_y*image.height - h/2, 0), image.height - h)
    left, top = max(left, 0), max(top, 0)
    return image.resize(size, Image.Resampling.LANCZOS,
                        (left, top, min(left+w, image.width), min(top+h, image.height)))


def lift(grey):
    """Move the picture down by the strip that a wide monitor hides, so that a head or a raised hand
    at the upper edge stays visible. The strip is the mirrored edge of the picture itself."""
    pixels = np.asarray(grey)
    strip = round(grey.width*SCREEN[1]/SCREEN[0]/8)
    return Image.fromarray(np.vstack([pixels[strip:0:-1], pixels]))


def save(image, name, packed=False):
    path = MOD / name
    path.parent.mkdir(parents=True, exist_ok=True)
    if packed:
        image.convert('RGB').save(path, pixel_format='DXT1')
        data = bytearray(path.read_bytes())
        # Pillow writes a row length here, the game's own files hold the size of the picture.
        data[20:24] = struct.pack('<I', len(data) - 128)
        path.write_bytes(data)
    else:
        image.convert('RGBA').save(path)


def text(name, body, bom=False):
    path = MOD / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(body, encoding='utf-8-sig' if bom else 'utf-8', newline='\n')


def film():
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-i', str(MEDIA / 'menu_film.mp4'), '-f', 'rawvideo',
                          '-pix_fmt', 'gray', '-'], stdout=subprocess.PIPE, check=True).stdout
    frames = np.frombuffer(raw, 'uint8').reshape(-1, SOURCE[1], SOURCE[0])
    assert len(frames) == FRAMES, len(frames)
    sheet = Image.new('RGB', (SHEET[0]*FRAME[0], SHEET[1]*FRAME[1]), MARKER)
    first = None
    for i, frame in enumerate(frames):
        picture = tone(Image.fromarray(frame).point([min(255, round(max(j-14, 0)*1.3)) for j in range(256)]))
        first = first or picture
        wide = picture.resize(FRAME, Image.Resampling.LANCZOS, (0, SOURCE[1]/8, SOURCE[0], SOURCE[1]*7/8))
        sheet.paste(wide, (i % SHEET[0]*FRAME[0], i//SHEET[0]*FRAME[1]))
    save(sheet, 'gfx/interface/jf_menu_film.dds', packed=True)
    # A still for the case that the game puts the file named in the list into the sprite.
    save(first.resize(SCREEN, Image.Resampling.LANCZOS), 'gfx/loadingscreens/jf_film.dds', packed=True)
    save(first.resize(SMALL, Image.Resampling.LANCZOS), 'gfx/loadingscreens/jf_film_small.dds')


def pictures():
    for row in photos():
        grey = Image.open(MEDIA / row['file']).convert('L')
        x, y = float(row['focus_x']), float(row['focus_y'])
        screen = tone(levels(crop(lift(grey), SCREEN, x, 0) if row['lift'] else crop(grey, SCREEN, x, y), .3, 99.7))
        save(screen, f'gfx/loadingscreens/{row["screen"]}.dds', packed=True)
        if row['screen'] in MENU:
            save(screen.resize(SMALL, Image.Resampling.LANCZOS), f'gfx/loadingscreens/{row["screen"]}_small.dds')
        if row['bookmark']:
            save(tone(levels(crop(grey, (180, 104), x, y), .3, 99.7)), 'gfx/interface/select_date_jf.dds')


def sprite(kind, name, texture, size=None):
    rows = [f'name = "{name}"', f'texturefile = "{texture}"']
    if size:
        rows += ['borderSize = { x=0 y=0 }', 'size = { x=%d y=%d }' % size, 'tilingCenter = no',
                 'effectFile = "gfx/FX/jf_menu.shader"']
    return f'\t{kind} = {{\n' + ''.join(f'\t\t{row}\n' for row in rows) + '\t}\n'


def lists():
    head = '# Written by tools/june_media.py\n'
    screen = 'corneredTileSpriteType'
    text('common/frontend/backgrounds/base_backgrounds.txt', head +
         'jf_film = {\n\tgfx = "GFX_jf_menu_film"\n}\n' + ''.join(f'{name} = {{}}\n' for name in MENU))
    text('interface/frontendmainviewbg.gfx', head + 'spriteTypes = {\n' +
         sprite(screen, 'GFX_frontend_bg', 'gfx/interface/jf_menu_film.dds', SCREEN) + '}\n')
    text('interface/frontendmainviewbg_basic.gfx', head + 'spriteTypes = {\n' +
         sprite(screen, 'GFX_frontend_bg_basic', 'gfx/loadingscreens/load_1.dds', SCREEN) +
         sprite(screen, 'GFX_frontend_bg_basic_small', 'gfx/loadingscreens/load_1_small.dds', SMALL)
         .replace('jf_menu.shader', 'buttonstate.shader') + '}\n')
    text('interface/jf_media.gfx', head + 'spriteTypes = {\n' +
         sprite(screen, 'GFX_jf_menu_film', 'gfx/interface/jf_menu_film.dds', SCREEN) +
         sprite('spriteType', 'GFX_jf_film_small', 'gfx/loadingscreens/jf_film_small.dds') +
         sprite('spriteType', 'GFX_select_date_jf', 'gfx/interface/select_date_jf.dds') + '}\n')


def song():
    (MOD / 'music').mkdir(exist_ok=True)
    shutil.copyfile(MEDIA / 'sacred_war.ogg', MOD / 'music/jf_sacred_war.ogg')
    head = '# Written by tools/june_media.py\n'
    text('music/jf_music.asset', head + 'music = {\n\tname = "jf_sacred_war"\n\tfile = "jf_sacred_war.ogg"\n\tvolume = 0.65\n}\n')
    # Often for the Soviet side at war, never for its enemies.
    text('music/jf_songs.txt', head + '''music_station = "base_music"

music = {
	song = "jf_sacred_war"

	chance = {
		modifier = {
			factor = 6

			has_war = yes
			has_government = communism
		}
		modifier = {
			factor = 0

			has_government = fascism
		}
	}
}
''')
    for language, title in (('russian', 'Священная война (А. Александров, В. Лебедев-Кумач)'),
                            ('english', 'The Sacred War (A. Alexandrov, V. Lebedev-Kumach)')):
        text(f'localisation/{language}/jf_music_l_{language}.yml', f'l_{language}:\n jf_sacred_war: "{title}"\n', bom=True)


def write():
    film()
    pictures()
    lists()
    song()


def check():
    rows = photos()
    names = [row['screen'] for row in rows]
    assert len(set(names)) == len(names) and set(MENU) <= set(names)
    assert sum(bool(row['bookmark']) for row in rows) == 1
    for row in rows:
        assert row['author'] and row['license'] and row['source'].startswith('https://'), row
    for name in names + ['jf_film']:
        with Image.open(MOD / f'gfx/loadingscreens/{name}.dds') as image:
            assert image.size == SCREEN, name
    for name in MENU + ['jf_film']:
        with Image.open(MOD / f'gfx/loadingscreens/{name}_small.dds') as image:
            assert image.size == SMALL, name
    with Image.open(MOD / 'gfx/interface/jf_menu_film.dds') as image:
        assert image.size == (SHEET[0]*FRAME[0], SHEET[1]*FRAME[1])
        r, g, b = image.convert('RGB').getpixel((image.width - FRAME[0]//2, image.height - FRAME[1]//2))
        assert min(r, b) - g > 128, 'no marker in the last cell of the film'
    for path in (MOD / 'gfx').rglob('*.dds'):
        assert path.stat().st_size - 128 < LIMIT, f'{path}: the game will not load a texture of this size'
    shader = (MOD / 'gfx/FX/jf_menu.shader').read_text(encoding='utf-8')
    assert f'{FRAMES}.0' in shader and f'Time * {FPS}.0' in shader
    for path in [*(MOD / 'interface').glob('*.gfx'), *(MOD / 'music').glob('*.*t'),
                 *(MOD / 'common/frontend/backgrounds').glob('*.txt'), MOD / 'gfx/FX/jf_menu.shader']:
        body = re.sub(r'#[^\n]*', '', path.read_text(encoding='utf-8-sig'))
        assert body.count('{') == body.count('}'), path
    bookmark = (MOD / 'common/bookmarks/june_1941.txt').read_text(encoding='utf-8-sig')
    assert 'picture = GFX_select_date_jf' in bookmark
    keys = re.findall(r'\b(?:name|desc|history) = (JF_\w+)', bookmark)
    for language in ('russian', 'english'):
        words = (MOD / f'localisation/{language}/replace/jf_l_{language}.yml').read_text(encoding='utf-8-sig')
        texts = dict(re.findall(r'(?m)^ (\w+): "(.*)"$', words))
        for key in keys:
            # Seven lines fit under the date, about nine in the window of a country.
            assert 0 < len(texts[key]) <= (430 if key == 'JF_DESCRIPTION' else 400), (language, key, len(texts[key]))
    assert (MOD / 'music/jf_sacred_war.ogg').read_bytes()[:4] == b'OggS'
    print(f'OK: {len(names)} loading screens, {len(MENU)} photographs and a film in the menu, 1 song')


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['check']):
        raise SystemExit(__doc__)
    if not sys.argv[1:]:
        write()
    check()

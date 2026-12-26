"""The main menu and the quotations of June Front.

`python tools/june_menu.py` writes the result into june_front/, `check` only checks it. Needs Pillow
and NumPy.

data/ww2/quotes.csv holds the quotations with their sources. Those with a button belong to the menu:
a photograph stands beside each button and shows its quotation under the cursor. All of them appear on the loading screens in place of the quotations of the game.

The menu is the vanilla window from data/game/frontendmainview.gui. The game looks up its elements by
name, so nothing is deleted from it: what must not be seen is moved far off the screen. The panels,
the buttons and the coloured signs are drawn here. The notice
"Couldn't verify ownership" stays: it is the game's own integrity check, not a part of the menu.
"""
import csv
import math
import re
import shutil
import sys

import numpy as np
from PIL import Image, ImageChops, ImageDraw, ImageFilter

from june_media import MEDIA, MOD, ROOT, crop, levels, photos, save, text, tone

VANILLA = ROOT / 'data/game/frontendmainview.gui'
QUOTES = ROOT / 'data/ww2/quotes.csv'
EDGE, GAP = 20, 14
PHOTO, BUTTON, ICON = 300, 380, 72  # widths; a photograph is as high as its button
BUTTON_X = EDGE + PHOTO + 4
ICON_X = BUTTON_X + BUTTON + GAP
# The panels: the window, its buttons and their height
MAIN = ['single_player_button', 'multi_player_button', 'exit_button']
SINGLE = ['sp_continue_button', 'sp_new_button', 'sp_load_button', 'sp_tutorial_button', 'sp_back_button']
PANELS = (('mainmenu_panel_bottom', MAIN, 112), ('mainmenu_single_player', SINGLE, 84))
# The other buttons of the main menu are signs beside it: their colour and the words under the cursor
ICONS = {'settings_button': ((44, 84, 118), 'OPTIONS'),
         'career_profile_button': ((138, 34, 30), 'MENU_BAR_CAREER_PROFILE'),
         'friends_button': ((62, 104, 52), 'MENU_BAR_FRIENDS'),
         'credits_button': ((160, 108, 28), 'FE_CREDITS')}
BRASS, FINE = (176, 146, 88), 4  # drawn four times larger, then reduced
AWAY = -6000
TIPS = 163  # LOADING_TIP_0 to LOADING_TIP_162 in the game, version 1.20.2
HIDDEN = ['mainmenu_dlc_ownership', 'frontend_game_logo', 'frontend_dev_logo', 'pdx_int_logo',
          'mainmenu_social_buttons', 'position_without_social_gui', 'subscription_position',
          'subscription_position_without_social_gui', 'social_view_interface_window', 'first_row', 'second_row',
          'subscription_divider', 'subscription_widget', 'subscription_widget_simp_chinese',
          'subscription_widget_subscribed', 'version_label', 'version_label_subscription_position']


def quotes():
    with QUOTES.open(encoding='utf-8-sig') as file:
        return list(csv.DictReader(file))


def element(body, name):
    """The start and the end of the inside of the element with this name."""
    found = list(re.finditer(r'name\s*=\s*"%s"' % re.escape(name), body))
    assert len(found) == 1, (name, len(found))
    depth, start = 0, found[0].start()
    while depth >= 0:
        start -= 1
        depth += {'}': 1, '{': -1}.get(body[start], 0)
    depth, end = 0, found[0].end()
    while depth >= 0:
        depth += {'{': 1, '}': -1}.get(body[end], 0)
        end += 1
    return start + 1, end - 1


def put(body, name, key, value):
    """Set the element's own `key = { ... }`, not the one of an element inside it."""
    start, end = element(body, name)
    inside = body[start:end]
    for match in re.finditer(r'\b%s\s*=\s*\{[^}]*\}' % key, inside):
        before = inside[:match.start()]
        if before.count('{') == before.count('}'):
            return body[:start + match.start()] + f'{key} = {{ {value} }}' + body[start + match.end():]
    raise AssertionError((name, key))


def place(body, name, x, y):
    return put(body, name, 'position', f'x = {x} y = {y}')


def inside(body, name):
    start, end = element(body, name)
    return body[start:end]


def value(body, name, key, new):
    """Set the first `key = "..."` inside the element."""
    start, end = element(body, name)
    changed, count = re.subn(r'\b%s\s*=\s*"[^"]*"' % key, lambda _: f'{key} = {new}', body[start:end], count=1)
    assert count == 1, (name, key)
    return body[:start] + changed + body[end:]


def panel_size(buttons, height):
    side = GAP + ICON if buttons is MAIN else 0
    return BUTTON_X + BUTTON + side + EDGE, EDGE*2 + len(buttons)*(height + GAP) - GAP


def window():
    # Comments go first: some of them hold brackets and old elements.
    body = re.sub(r'#[^\n]*', '', VANILLA.read_text(encoding='utf-8'))
    for name in HIDDEN:
        body = place(body, name, AWAY, AWAY)
    row = {}
    for panel, buttons, high in PANELS:
        pictures = ''
        for i, name in enumerate(buttons):
            y = row[name] = EDGE + i*(high + GAP)
            body = place(body, name, BUTTON_X, y)
            body = value(body, name, 'quadTextureSprite', f'"GFX_jf_menu_button_{high}"')
            body = value(body, name, 'font' if 'text = "FE_' in inside(body, name) else 'buttonFont', '"hoi_36header"')
            pictures += (f'\n\t\ticonType = {{\n\t\t\tname = "jf_{name}"\n\t\t\tposition = {{ x = {EDGE} y = {y} }}\n'
                         f'\t\t\tspriteType = "GFX_jf_{name}"\n\t\t\tpdx_tooltip = "JF_QUOTE_{name}"\n\t\t}}\n')
        width, height = panel_size(buttons, high)
        body = put(body, panel, 'size', f'width = {width} height = {height}')
        body = value(body, panel, 'quadTextureSprite', f'"GFX_jf_{panel}"')  # the first one is its background
        if buttons is MAIN:
            body = place(body, 'subscription_size', width, height)
        end = element(body, panel)[1]
        body = body[:end].rstrip() + '\n' + pictures + '\t' + body[end:]
    height = panel_size(MAIN, PANELS[0][2])[1]
    step = (height - EDGE*2 - ICON)/(len(ICONS) - 1)
    for i, (name, (_, words)) in enumerate(ICONS.items()):
        y = row[name] = round(EDGE + i*step)
        body = place(body, name, ICON_X, y)
        body = value(body, name, 'quadTextureSprite', f'"GFX_jf_{name}"')
        body = value(body, name, 'buttonText', f'""\n\t\t\tpdx_tooltip = "{words}"')
    # What the game draws on the buttons moves with them.
    body = place(body, 'single_player_button_warn', BUTTON_X + BUTTON - 44, row['single_player_button'] + 10)
    body = place(body, 'career_profile_button_star', 12 - EDGE, row['career_profile_button'] + 4)
    for side, x in (('left', 24), ('right', BUTTON - 24 - 41)):
        for layer in ('', '_overlay'):
            body = place(body, f'sp_continue_flag_{side}{layer}', BUTTON_X + x, row['sp_continue_button'] + 28)
    # A developer's button, hidden in the normal game
    body = place(body, 'nudge_button', EDGE, height + EDGE)
    return re.sub(r'[ \t]+\n', '\n', body)


def noise(size, seed):
    grain = np.random.default_rng(seed).normal(0, 1, (size[1], size[0]))
    # Long strokes from left to right, as on brushed and worn metal
    strokes = np.cumsum(np.pad(grain, ((0, 0), (24, 0)), mode='wrap'), axis=1)
    return grain*2 + (strokes[:, 24:] - strokes[:, :-24])*.55


def shade(size, top, bottom, seed, alpha=255):
    """A plate: a gradient from top to bottom with worn metal on it."""
    level = np.linspace(0, 1, size[1])[:, None, None]
    body = np.array(top)*(1 - level) + np.array(bottom)*level + noise(size, seed)[:, :, None]
    plate = Image.fromarray(np.clip(body, 0, 255).astype('uint8'))
    plate.putalpha(alpha)
    return plate


def button(high):
    """Three states side by side in the order of the game: normal, pressed, under the cursor."""
    strip = Image.new('RGBA', (BUTTON*3, high))
    states = (((56, 60, 54), (30, 33, 30), (112, 26, 22), (104, 92, 64), 0),
              ((30, 32, 29), (40, 43, 39), (92, 20, 18), (140, 116, 70), 0),
              ((84, 80, 62), (46, 43, 34), (176, 36, 28), (222, 186, 112), 70))
    for i, (top, bottom, red, line, glow) in enumerate(states):
        plate = shade((BUTTON, high), top, bottom, high)
        if glow:
            light = np.zeros((high, BUTTON, 4), 'uint8')
            light[:, :, :3] = (190, 60, 36)
            light[:, :, 3] = (np.linspace(1, 0, BUTTON)**2*glow).astype('uint8')
            plate = Image.alpha_composite(plate, Image.fromarray(light))
        draw = ImageDraw.Draw(plate)
        draw.rectangle((0, 0, 9, high), fill=red)
        draw.line((10, 0, 10, high), fill=(14, 14, 13))
        draw.rectangle((0, 0, BUTTON - 1, high - 1), outline=(12, 12, 11))
        draw.rectangle((1, 1, BUTTON - 2, high - 2), outline=line)
        # Corner marks of a printed form
        for x, way in ((18, 1), (BUTTON - 9, -1)):
            for y, down in ((8, 1), (high - 9, -1)):
                draw.line((x, y, x + way*14, y), fill=line)
                draw.line((x, y, x, y + down*10), fill=line)
        strip.paste(plate, (i*BUTTON, 0))
    return strip


def backing(size):
    plate = shade(size, (30, 31, 29), (16, 17, 16), 7, alpha=232)
    draw = ImageDraw.Draw(plate)
    w, h = size
    draw.rectangle((0, 0, w - 1, h - 1), outline=(8, 8, 8, 255), width=2)
    draw.rectangle((3, 3, w - 4, h - 4), outline=(96, 82, 54, 255))
    for x, way in ((3, 1), (w - 4, -1)):
        for y, down in ((3, 1), (h - 4, -1)):
            draw.line((x, y, x + way*34, y), fill=BRASS, width=3)
            draw.line((x, y, x, y + down*34), fill=BRASS, width=3)
    return plate


def star(draw, x, y, radius, fill):
    draw.polygon([(x + math.sin(math.pi*i/5)*(radius if i % 2 == 0 else radius*.42),
                   y - math.cos(math.pi*i/5)*(radius if i % 2 == 0 else radius*.42)) for i in range(10)], fill=fill)


def figure(name):
    """The drawing on a sign as a mask, on a field of 72 x 72 points."""
    k = FINE
    mask = Image.new('L', (ICON*k, ICON*k))
    draw = ImageDraw.Draw(mask)
    box = lambda *points: tuple(point*k for point in points)
    if name == 'settings_button':
        for i in range(8):
            a = math.pi*i/4
            across, along = (math.cos(a), math.sin(a)), (-math.sin(a), math.cos(a))
            draw.polygon([((36 + across[0]*r + along[0]*w)*k, (36 + across[1]*r + along[1]*w)*k)
                          for r, w in ((13, -5.5), (23, -4), (23, 4), (13, 5.5))], fill=255)
        draw.ellipse(box(20, 20, 52, 52), fill=255)
        draw.ellipse(box(29, 29, 43, 43), fill=0)
    elif name == 'career_profile_button':
        draw.polygon([(x*k, y*k) for x, y in ((25, 12), (47, 12), (47, 26), (36, 33), (25, 26))], fill=255)
        for x in (31, 39):
            draw.rectangle(box(x, 12, x + 2, 29), fill=90)
        star(draw, 36*k, 45*k, 16*k, 255)
    elif name == 'friends_button':
        for x, y, size, tone_ in ((25, 27, .86, 150), (47, 27, .86, 150), (36, 30, 1, 255)):
            if tone_ == 255:
                draw.ellipse(box(x - 10, y - 11, x + 10, y + 9), fill=0)
                draw.pieslice(box(x - 19, y + 9, x + 19, y + 47), 180, 360, fill=0)
            draw.ellipse(box(x - 8*size, y - 9*size, x + 8*size, y + 7*size), fill=tone_)
            draw.pieslice(box(x - 16*size, y + 11*size, x + 16*size, y + 43*size), 180, 360, fill=tone_)
    else:  # a newsreel camera for the authors
        draw.ellipse(box(16, 13, 34, 31), fill=255)
        draw.ellipse(box(34, 15, 50, 31), fill=255)
        for x, y in ((25, 22), (42, 23)):
            draw.ellipse(box(x - 3, y - 3, x + 3, y + 3), fill=0)
        draw.rounded_rectangle(box(17, 32, 47, 52), 3*k, fill=255)
        draw.polygon([(x*k, y*k) for x, y in ((49, 40), (58, 34), (58, 51), (49, 45))], fill=255)
        for x in (24, 40):
            draw.line(box(32, 52, x, 61), fill=255, width=3*k)
    return mask


def sign(name, colour):
    k, big = FINE, (ICON*FINE, ICON*FINE)
    strip = Image.new('RGBA', (ICON*3, ICON))
    mask = figure(name)
    for i, (light, line, ink) in enumerate(((1, (120, 104, 70), (232, 222, 196)), (.68, (150, 126, 78), (196, 186, 160)),
                                            (1.38, (236, 202, 128), (255, 248, 226)))):
        top, bottom = (tuple(min(255, c*light*part) for c in colour) for part in (1.12, .62))
        plate = shade(big, top, bottom, 3)
        draw = ImageDraw.Draw(plate)
        draw.rectangle((0, 0, big[0] - 1, big[1] - 1), outline=(12, 12, 11), width=k)
        draw.rectangle((k, k, big[0] - k - 1, big[1] - k - 1), outline=line, width=k)
        shadow = ImageChops.offset(mask, k, 2*k).filter(ImageFilter.GaussianBlur(k)).point([v*6//10 for v in range(256)])
        plate.paste((0, 0, 0, 255), (0, 0), shadow)
        plate.paste((*ink, 255), (0, 0), mask)
        strip.paste(plate.resize((ICON, ICON), Image.Resampling.LANCZOS), (i*ICON, 0))
    return strip


def write():
    rows, focus = quotes(), {row['file']: row for row in photos()}
    shutil.rmtree(MOD / 'gfx/interface/menu', ignore_errors=True)
    sprites = '# Written by tools/june_menu.py\nspriteTypes = {\n'

    def add(name, image, frames=1):
        nonlocal sprites
        save(image, f'gfx/interface/menu/{name}.dds')
        states = '\t\tnoOfFrames = 3\n\t\teffectFile = "gfx/FX/buttonstate_onlydisable.lua"\n' if frames == 3 else ''
        kind = 'textSpriteType' if frames == 3 else 'spriteType'
        sprites += f'\t{kind} = {{\n\t\tname = "GFX_{name}"\n\t\ttexturefile = "gfx/interface/menu/{name}.dds"\n{states}\t}}\n'

    high = {name: height for _, buttons, height in PANELS for name in buttons}
    for row in rows:
        if not row['button']:
            continue
        photo, size = focus[row['photo']], (PHOTO, high[row['button']])
        grey = Image.open(MEDIA / row['photo']).convert('L')
        # The strip is wider than a loading screen, so some photographs are cut at another height.
        picture = tone(levels(crop(grey, (size[0] - 4, size[1] - 4), float(photo['focus_x']), float(row['focus_y'] or photo['focus_y'])), .3, 99.7))
        card = Image.new('RGB', size, (12, 12, 11))
        card.paste((104, 92, 64), (1, 1, size[0] - 1, size[1] - 1))
        card.paste(picture, (2, 2))
        add(f'jf_{row["button"]}', card)
    for panel, buttons, height in PANELS:
        add(f'jf_{panel}', backing(panel_size(buttons, height)))
        add(f'jf_menu_button_{height}', button(height), 3)
    for name, (colour, _) in ICONS.items():
        add(f'jf_{name}', sign(name, colour), 3)
    text('interface/jf_menu.gfx', sprites + '}\n')
    text('interface/frontendmainview.gui', '# Written by tools/june_menu.py from the vanilla window\n' + window())
    for language in ('russian', 'english'):
        marks = '«»' if language == 'russian' else '“”'
        lines = [f'l_{language}:']
        # Russian puts the full stop after the quotation mark, before the author's name it is dropped.
        words_of = lambda row: re.sub(r'(?<!\.)\.$', '', row[language]) if language == 'russian' else row[language]
        full = [f'{marks[0]}{words_of(row)}{marks[1]}\\n{row["author_" + language]}' for row in rows]
        lines += [f' JF_QUOTE_{row["button"]}: "{words}"' for row, words in zip(rows, full) if row['button']]
        text(f'localisation/{language}/jf_menu_l_{language}.yml', '\n'.join(lines) + '\n', bom=True)
        lines = [f'l_{language}:'] + [f' LOADING_TIP_{i}: "{full[i % len(full)]}"' for i in range(TIPS)]
        text(f'localisation/{language}/replace/jf_tips_l_{language}.yml', '\n'.join(lines) + '\n', bom=True)


def check():
    rows = quotes()
    assert [row['button'] for row in rows if row['button']] == MAIN + SINGLE
    body = (MOD / 'interface/frontendmainview.gui').read_text(encoding='utf-8')
    assert body.count('{') == body.count('}')
    vanilla = re.sub(r'#[^\n]*', '', VANILLA.read_text(encoding='utf-8'))
    names = lambda source: sorted(re.findall(r'name\s*=\s*"([^"]+)"', source))
    # The game needs every element of its own window.
    assert [name for name in names(body) if not name.startswith('jf_')] == names(vanilla)
    for name in HIDDEN:
        start, end = element(body, name)
        assert f'position = {{ x = {AWAY} y = {AWAY} }}' in body[start:end], name
    for row in rows:
        assert row['source'].startswith('https://'), row
        assert '"' not in row['russian'] + row['english'] and max(len(row['russian']), len(row['english'])) < 125, row
    sprites = (MOD / 'interface/jf_menu.gfx').read_text(encoding='utf-8')
    for name in set(re.findall(r'"(GFX_jf_\w+)"', body)):
        assert f'"{name}"' in sprites and (MOD / f'gfx/interface/menu/{name[4:]}.dds').exists(), name
    for language in ('russian', 'english'):
        words = (MOD / f'localisation/{language}/replace/jf_tips_l_{language}.yml').read_text(encoding='utf-8-sig')
        assert len(re.findall(r'(?m)^ LOADING_TIP_\d+: "[^"]+"$', words)) == TIPS
    print(f'OK: {len(MAIN + SINGLE)} buttons with photographs, {len(ICONS)} signs, {len(rows)} quotations, {TIPS} loading tips')


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['check']):
        raise SystemExit(__doc__)
    if not sys.argv[1:]:
        write()
    check()

"""The main menu and the quotations of June Front.

`python tools/june_menu.py` writes the result into june_front/, `check` only checks it. Needs Pillow
and NumPy.

data/ww2/quotes.csv holds the quotations with their sources. The first twelve belong to the buttons
of the menu: a photograph stands beside each button and shows its quotation under the cursor. All of
them appear on the loading screens in place of the quotations of the game.

The menu is the vanilla window from data/game/frontendmainview.gui. The game looks up its elements by
name, so nothing is deleted from it: what must not be seen is moved far off the screen. The notice
"Couldn't verify ownership" stays: it is the game's own integrity check, not a part of the menu.
"""
import csv
import re
import sys

from PIL import Image

from june_media import MEDIA, MOD, ROOT, crop, levels, photos, save, text, tone

VANILLA = ROOT / 'data/game/frontendmainview.gui'
QUOTES = ROOT / 'data/ww2/quotes.csv'
PICTURE = (112, 64)
LEFT, TOP, STEP = 16, 16, 74
BUTTON_X = LEFT + PICTURE[0] + 10
BUTTON_Y = 14  # from the top of the photograph to the top of the button
WIDTH = BUTTON_X + 288 + LEFT
AWAY = -6000
TIPS = 163  # LOADING_TIP_0 to LOADING_TIP_162 in the game, version 1.20.2
MAIN = ['single_player_button', 'multi_player_button', 'settings_button', 'career_profile_button',
        'friends_button', 'credits_button', 'exit_button']
SINGLE = ['sp_continue_button', 'sp_new_button', 'sp_load_button', 'sp_tutorial_button', 'sp_back_button']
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


def window():
    # Comments go first: some of them hold brackets and old elements.
    body = re.sub(r'#[^\n]*', '', VANILLA.read_text(encoding='utf-8'))
    for name in HIDDEN:
        body = place(body, name, AWAY, AWAY)
    for buttons, panel in ((MAIN, 'mainmenu_panel_bottom'), (SINGLE, 'mainmenu_single_player')):
        pictures = ''
        for i, name in enumerate(buttons):
            y = TOP + i*STEP
            body = place(body, name, BUTTON_X, y + BUTTON_Y)
            pictures += (f'\n\t\ticonType = {{\n\t\t\tname = "jf_{name}"\n\t\t\tposition = {{ x = {LEFT} y = {y} }}\n'
                         f'\t\t\tspriteType = "GFX_jf_{name}"\n\t\t\tpdx_tooltip = "JF_QUOTE_{name}"\n\t\t}}\n')
        height = TOP*2 + (len(buttons) - 1)*STEP + PICTURE[1]
        body = put(body, panel, 'size', f'width = {WIDTH} height = {height}')
        if panel == 'mainmenu_panel_bottom':
            body = place(body, 'subscription_size', WIDTH, height)
        end = element(body, panel)[1]
        body = body[:end].rstrip() + '\n' + pictures + '\t' + body[end:]
    row = {name: TOP + i*STEP + BUTTON_Y for names in (MAIN, SINGLE) for i, name in enumerate(names)}
    # What the game draws on the buttons moves with them.
    body = place(body, 'single_player_button_warn', BUTTON_X + 264, row['single_player_button'] + 4)
    body = place(body, 'career_profile_button_star', -37, row['career_profile_button'] + 17)
    for side, x in (('left', 19), ('right', 229)):
        for layer in ('', '_overlay'):
            body = place(body, f'sp_continue_flag_{side}{layer}', BUTTON_X + x, row['sp_continue_button'] + 4)
    # A developer's button, hidden in the normal game
    body = place(body, 'nudge_button', BUTTON_X, TOP*3 + len(MAIN)*STEP)
    return re.sub(r'[ \t]+\n', '\n', body)


def write():
    rows, focus = quotes(), {row['file']: row for row in photos()}
    sprites = '# Written by tools/june_menu.py\nspriteTypes = {\n'
    for row in rows:
        if not row['button']:
            continue
        name, photo = f'jf_{row["button"]}', focus[row['photo']]
        grey = Image.open(MEDIA / row['photo']).convert('L')
        inside = (PICTURE[0] - 4, PICTURE[1] - 4)
        picture = tone(levels(crop(grey, inside, float(photo['focus_x']), float(photo['focus_y'])), .3, 99.7))
        card = Image.new('RGB', PICTURE, (18, 18, 17))
        card.paste((128, 124, 112), (1, 1, PICTURE[0] - 1, PICTURE[1] - 1))
        card.paste(picture, (2, 2))
        save(card, f'gfx/interface/menu/{name}.dds')
        sprites += f'\tspriteType = {{\n\t\tname = "GFX_{name}"\n\t\ttexturefile = "gfx/interface/menu/{name}.dds"\n\t}}\n'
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
        if row['button']:
            with Image.open(MOD / f'gfx/interface/menu/jf_{row["button"]}.dds') as image:
                assert image.size == PICTURE
    for language in ('russian', 'english'):
        words = (MOD / f'localisation/{language}/replace/jf_tips_l_{language}.yml').read_text(encoding='utf-8-sig')
        assert len(re.findall(r'(?m)^ LOADING_TIP_\d+: "[^"]+"$', words)) == TIPS
    print(f'OK: {len(MAIN + SINGLE)} buttons with photographs, {len(rows)} quotations, {TIPS} loading tips')


if __name__ == '__main__':
    if sys.argv[1:] not in ([], ['check']):
        raise SystemExit(__doc__)
    if not sys.argv[1:]:
        write()
    check()

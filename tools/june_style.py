"""The look of June Front: a tinted photograph around the portraits of its commanders.

Three parts. The colour tables of the camera (gfx/world) lighten the whole map and tone its
colours a little, like a hand-tinted print. The windows of the game are almost monochrome, and portrait
frames become white paper borders. The minimap shows this theatre instead of the world.

`python tools/june_style.py "A:\\SteamLibrary\\steamapps\\common\\Hearts of Iron IV"` reads the
textures of an installed game and writes them into june_front/. Needed after a game update or after
a change of this file. `minimap` instead of the path draws only the minimap: run it when borders on
the map change. `countries` writes only the colours of countries. `check` checks the result. Needs
Pillow, NumPy and SciPy.
"""
import re
import sys
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = Path(__file__).resolve().parent.parent
MOD = ROOT / 'june_front'
LUMA = np.float32([.299, .587, .114])
# Silver print: neutral shadows, warm paper in the lights.
SHADOW, LIGHT = np.float32([.985, .995, 1.01]), np.float32([1.03, 1.0, .935])
PAPER = np.float32([226, 221, 208])

# How much colour is left on the map, by hue: red, yellow, green, cyan, blue, magenta.
# Pure bright colours keep .20 more: see tone().
MAP_KEEP = [.85, .80, .80, .75, .75, .80]
# Lower is lighter: 1 leaves the brightness of the game. The fill of countries with colour is in
# common/defines/jf_graphics.lua.
MAP_GAMMA = .88
# Countries of the theatre: the Soviet Union is the strongest colour, its neighbours are equally calm.
# Other countries keep the colours of the game.
COUNTRIES = {
    'SOV': (165, 22, 30), 'SWE': (84, 126, 168), 'FIN': (196, 202, 212), 'DEN': (150, 118, 98),
    'SLO': (138, 146, 172), 'HUN': (190, 122, 98), 'ROM': (188, 170, 94), 'BUL': (92, 134, 74),
    'CRO': (160, 96, 138), 'ITA': (76, 122, 74)}
UI_KEEP = [.50, 0, 0, 0, 0, .10]
STATE_KEEP = [.75, .60, .60, .50, .55, .60]
# Colour tells the player something here: priorities, alerts, states of a line, front groups.
STATEFUL = re.compile(r'speed_step|topbar_alert_bg|theater/|theatre_selection|unit_entry_bg|date_pause|'
                      r'production_item|production_win_top|land_battle_bg|minimap')
FRAMES = ['pol_leader_frame', 'diplo_leader_frame', 'event_leader_frame', 'leader_frame_0_75',
          'leader_frame_0_6', 'land_battle_leader_frame', 'unitcontrol/unit_leader_portrait_frame']
WORLD = """colorcorrection colorcorrection_asia colorcorrection_farrange colorcorrection_farrange_night
colorcorrection_green colorcorrection_green_night colorcorrection_green_night3 colorcorrection_japan
colorcorrection_medi colorcorrection_midrange colorcorrection_southafrica colorcorrection_southafrica_night
colorcorrection_standard colorcorrection_water colorcorrection_water_night colorcorrection_winter
colorcorrection_winter_asia""".split()
WINDOWS = {
    '': """add_national_goal_button button_123x34 button_148x34 button_221x34 button_261x34 button_359x34
        button_94x31 button_type_1 button_type_4 category_header closebutton construction_entry_bg
        construction_header_bg construction_screen_top country_selection_bg country_selection_entry
        country_selection_minor_entry date_pause_button date_pause_button_bg deployment_division_bg
        diplo_countrylist_entry diplo_details_header diplo_filter_area_bg diplo_flag_frame diplo_leader_frame
        diplo_nat_spirits_bg diplo_relations_bg diplo_top_bg_diplo_tab diplo_upper_win_bg event_leader_frame
        event_option_entry event_report_bottom_win event_report_bottom_win_2 event_report_tileable_midsection
        event_report_top_win generic_entry_bg_small generic_header generic_header_small generic_popup_win
        government_button header_bg idea_entry_bg idea_entry_bg_2 idea_entry_bg_3 idea_group_header
        ingameclock_bg land_battle_bg land_battle_leader_frame large_flag_frame leader_frame_0_6
        leader_frame_0_75 leader_selection_active_entry_bg leader_selection_bg leader_selection_entry_bg
        logistics_entry_bg logistics_equipment_entry_bg logistics_win_bottom main_close_button
        main_screens_bottom marshal_selection_active_entry_bg marshal_selection_entry_bg menu menu_top_bg
        military_deployment_conveyor_bg naval_production_item occupied_list_entry onmap_unit_counter
        overview_top_strip pol_goal_bg pol_leader_frame pol_piechart_bg pol_view_bg
        pol_view_bg_no_dlc production_item production_item_collapsed production_win_bottom production_win_top
        production_win_top_new research_line_active_bg research_line_bg research_top_win screens_bg
        scroll_drager scrollbar_slider small_flag_frame_thin small_flag_frame_thin2 tab_large tab_medium
        theatre_selection_background theatre_settings_bg tooltip_tile unit_stats_bg""",
    'stateview/': 'building_entry_stateview stateview_bg ww_building_standing_entry_stateview ww_stateview_bg',
    'theater/': 'assign_group_button theater_group_bg theatre_dropdown_bottom theatre_dropdown_middle',
    'tiles/': """marble_tiled_bg marble_tiled_bg_edges outliner_tile tiled_bg tiled_bg_1_scrollbar
        tiled_bg_noframe tiled_decisions_bg_small tiled_focus_bg tiled_generic_bg_1 tiled_generic_overlay_bg1
        tiled_generic_overlay_bg1_small tiled_header_1 tiled_mini_dialog tiled_mini_dialog_grey
        tiled_mini_dialog_with_header tiled_paper_bg tiled_paper_bg2 tiled_paper_flat_bg tiled_paper_w_frame_bg
        tiled_plain_bg tiled_plain_bg2 tiled_plain_bg_small tiled_research_bg tiled_special_cut_bg
        tiled_window tiled_window2_1b_border tiled_window2_2b_border tiled_window_1_scrollbar
        tiled_window_1b_border tiled_window_1b_thin_border tiled_window_2_scrollbars tiled_window_2b_border
        tiled_window_pol_goal tiled_window_small tiled_window_small_selectable tiled_window_thin_border
        tiled_window_thin_border2 tiled_window_transparent tiled_window_w_close tiles_dialog
        tiling_sort_button tiling_sort_button_2frames""",
    'topbar/': """airoverview_button armyoverview_button armyoverview_buttons_bg background background_extended
        navyoverview_button speed_step topbar_date_overlay""",
    'topbar/toolbar/': """button_depressed button_pressed construction_button deployment_button
        diplomacy_button intelligence_button international_market_button ledger_button production_button
        science_button staff_office_button topbar_alert_bg topbar_decisionview_button trade_button""",
    'unitcontrol/': """army_end_bg army_group_back_bg army_group_bg army_group_group_bg army_hq_bg army_mid_bg
        battleplantools_bg battleplantools_bg_new battleplantools_bg_without_floating_harbor group_add_leader
        group_add_leader_bg group_add_marshal group_add_marshal_bg group_leader_portrait_frame
        leader_army_group_frame leader_group_frame multi_group_bg unit_entry_bg unit_leader_portrait_frame
        unit_list_header""",
}
TEXTURES = [folder + name for folder, names in WINDOWS.items() for name in names.split()]
# Gold of headers and values becomes the ivory of photographic paper; red and green are quieter.
GOLD = {(255, 189, 0), (219, 203, 71), (238, 201, 35), (238, 203, 35)}
FONT_COLOURS = dict.fromkeys(GOLD, (238, 214, 158)) | {
    (0, 159, 3): (118, 178, 104), (255, 50, 50): (232, 84, 70), (35, 206, 255): (158, 196, 208)}
# Black fonts stand on light paper, so their colours are dark.
INK_COLOURS = {'G': (40, 104, 36), 'R': (150, 30, 24), 'Y': (116, 80, 24), 'H': (116, 80, 24)}


def tone(rgb, keep, contrast=0., signal=0.):
    """A toned print of an RGB array (0-255) that keeps some colour, by hue.

    `signal` is how much more of a pure bright colour stays: arrows, selection, supply.
    """
    rgb = rgb.astype('f')
    grey = (rgb @ LUMA)[..., None] / 255
    curve = grey + contrast * (grey*grey*(3 - 2*grey) - grey)
    silver = 255 * curve * (SHADOW*(1-grey) + LIGHT*grey)
    high, low = rgb.max(-1), rgb.min(-1)
    span = np.where(high > low, high - low, 1)
    r, g, b = rgb[..., 0], rgb[..., 1], rgb[..., 2]
    hue = np.where(high == r, (g-b)/span % 6, np.where(high == g, (b-r)/span + 2, (r-g)/span + 4))
    share = np.interp(hue, range(7), list(keep) + [keep[0]]).astype('f')[..., None]
    share += signal * np.clip((high-low)/255 - .45, 0, .3)[..., None] / .3
    return np.clip(silver + share * (rgb - 255*grey), 0, 255)


def grade(rgb):
    """What a colour on the screen looks like in this mod."""
    return tone(255 * (rgb/255)**MAP_GAMMA, MAP_KEEP, .10, .20)


def table(source):
    """A 32x32x32 colour table. The game stretches its output from .04-.80 to 0-1."""
    data = bytearray(source.read_bytes())
    assert data[2] == 2 and data[16] == 24 and len(data) >= 18 + data[0] + 1024*32*3, source
    start = 18 + data[0]
    bgr = np.frombuffer(bytes(data[start:start + 1024*32*3]), 'uint8').reshape(-1, 3)
    screen = (bgr[:, ::-1]/255 - .04) / .76
    inside = np.clip(screen, 0, 1)
    out = .04 + .76*grade(inside*255)/255
    # Values that the game clips keep their distance, so that gradients stay smooth.
    out += .76 * (screen-inside).mean(axis=1, keepdims=True)
    out = np.clip(out*255, 0, 255).round().astype('uint8')
    data[start:start + 1024*32*3] = out[:, ::-1].tobytes()
    return bytes(data)


def countries():
    """A full copy of the game file: a mod can only replace it whole."""
    text = (ROOT / 'data/game/colors.txt').read_text(encoding='utf-8-sig')
    for tag, colour in COUNTRIES.items():
        text, found = re.subn(r'(?m)^(%s\s*=\s*\{\s*color\s*=\s*)\w+\s*\{[^}]*\}' % tag,
                              r'\g<1>rgb { %d %d %d }' % colour, text)
        assert found == 1, tag
    path = MOD / 'common/countries/colors.txt'
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8')


def paper_border(rgb, alpha):
    """The opaque ring of a portrait frame becomes the white border of a print."""
    solid = alpha > 200
    inside = ndi.distance_transform_edt(np.pad(solid, 1))[1:-1, 1:-1]
    ring = solid & (inside <= 5)
    grain = np.random.default_rng(1941).normal(0, 3, alpha.shape)
    paper = PAPER + grain[..., None]
    # A darker line along both edges separates the paper from the window and from the photograph.
    paper = paper * np.where(inside <= 1, .62, 1)[..., None]
    out = np.where(ring[..., None], paper, rgb)
    return np.clip(out, 0, 255)


def texture(name, source):
    pixels = np.asarray(Image.open(source).convert('RGBA'))
    keep = STATE_KEEP if STATEFUL.search(name) else UI_KEEP
    rgb, alpha = tone(pixels[..., :3], keep, .15), pixels[..., 3]
    if name in FRAMES:
        rgb = paper_border(rgb, alpha)
    return Image.fromarray(np.dstack([rgb.round().astype('uint8'), alpha]))


def save(image, name):
    path = MOD / name
    path.parent.mkdir(parents=True, exist_ok=True)
    image.save(path)


def fonts(text):
    """core.gfx with other text colours. Nothing else in the file changes."""
    line = re.compile(r'(?m)^(\s*(\w)\s*=\s*)\{\s*(\d+)\s+(\d+)\s+(\d+)\s*\}')

    def light(match):
        colour = tuple(int(match[i]) for i in (3, 4, 5))
        return match[1] + '{ %d %d %d }' % FONT_COLOURS.get(colour, colour)

    def ink(match):
        return match[1] + '{ %d %d %d }' % INK_COLOURS[match[2]] if match[2] in INK_COLOURS else match[0]

    def font(match):
        block = match[0]
        if '0xff000000' not in block:
            return line.sub(light, block)
        if 'textcolors' in block:
            return line.sub(ink, block)
        end = '\r\n' if '\r\n' in block else '\n'
        rows = ''.join(f'\t\t\t{key} = {{ %d %d %d }}{end}' % value for key, value in INK_COLOURS.items())
        return block[:-1].rstrip('\t') + f'\t\ttextcolors = {{{end}{rows}\t\t}}{end}\t}}'

    # A font block ends with a brace after a single tab.
    start = text.index('bitmapfonts')
    head, body = text[:start], text[start:]
    globals_end = body.index('}', body.index('textcolors', body.index('{')) + 12)
    first = body.index('\tbitmapfont')
    assert globals_end < first
    return head + line.sub(light, body[:first]) + re.sub(r'(?ms)^\tbitmapfont = \{.*?^\t\}', font, body[first:])


def minimap():
    """The theatre in the size of the vanilla minimap: 268x97 for the whole width of the map."""
    terrain = np.asarray(Image.open(MOD / 'map/terrain.bmp'))
    height = np.asarray(Image.open(MOD / 'map/heightmap.bmp')).astype('f')
    colours = np.asarray(Image.open(MOD / 'map/provinces.bmp').convert('RGB')).astype('uint32')
    code = colours[..., 0] << 16 | colours[..., 1] << 8 | colours[..., 2]
    province = np.zeros(1 << 24, 'uint16')
    for row in (MOD / 'map/definition.csv').read_text(encoding='utf-8-sig').splitlines():
        cell = row.split(';')
        if len(cell) > 3 and cell[0].isdigit():
            province[int(cell[1]) << 16 | int(cell[2]) << 8 | int(cell[3])] = int(cell[0])
    owner, tags = np.zeros(1 << 16, 'uint8'), []
    for path in sorted((MOD / 'history/states').glob('*.txt')):
        text = path.read_text(encoding='utf-8-sig')
        tag = re.search(r'owner\s*=\s*(\w+)', text)[1]
        if tag not in tags:
            tags.append(tag)
        owner[[int(i) for i in re.search(r'provinces\s*=\s*\{([^}]*)\}', text)[1].split()]] = tags.index(tag) + 1
    country = owner[province[code]]
    water = np.isin(terrain, (14, 15))
    step = (country.shape[1]/268, country.shape[0]/97)
    size = [2*int(step[1]) + 1, 2*int(step[0]) + 1]
    land = np.where(water, 0, country)
    # A border as wide as a pixel of the small picture, only between two countries.
    lowest = np.where(land == 0, 255, land)
    edge = ~water & (ndi.maximum_filter(land, [s//2 for s in size]) != ndi.minimum_filter(lowest, [s//2 for s in size]))
    dy, dx = np.gradient(ndi.gaussian_filter(height, 4))
    light = np.clip(168 + (dx+dy)*22, 120, 205)
    grey = np.where(water, 52, np.where(edge, 78, light))
    small = Image.fromarray(grey.astype('uint8')).resize((268, 97), Image.Resampling.BOX)
    rgb = tone(np.repeat(np.asarray(small)[..., None], 3, axis=2), UI_KEEP)
    save(Image.fromarray(rgb.round().astype('uint8')).convert('RGBA'), 'gfx/minimap/minimap.dds')


def install(game):
    game = Path(game)
    for name in WORLD:
        path = MOD / f'gfx/world/{name}.tga'
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(table(game / f'gfx/world/{name}.tga'))
    for name in TEXTURES:
        save(texture(name, game / f'gfx/interface/{name}.dds'), f'gfx/interface/{name}.dds')
    save(texture('border', game / 'gfx/minimap/border.dds'), 'gfx/minimap/border.dds')
    core = (game / 'interface/core.gfx').read_bytes().decode('utf-8')
    (MOD / 'interface/core.gfx').write_bytes(fonts(core).encode('utf-8'))
    countries()
    minimap()


def check():
    names = [f'gfx/interface/{name}.dds' for name in TEXTURES] + ['gfx/minimap/minimap.dds', 'gfx/minimap/border.dds']
    for name in names:
        with Image.open(MOD / name) as image:
            assert image.mode == 'RGBA' and image.tile, name
            if name.endswith('minimap.dds'):
                assert image.size == (268, 97), image.size
    for name in WORLD:
        data = (MOD / f'gfx/world/{name}.tga').read_bytes()
        assert data[2] == 2 and data[12:17] == bytes([0, 4, 32, 0, 24]), name
    core = (MOD / 'interface/core.gfx').read_text(encoding='utf-8-sig')
    bare = re.sub(r'#[^\n]*', '', core)
    assert bare.count('{') == bare.count('}')
    assert not any('%d %d %d' % gold in core for gold in GOLD)
    colours = (MOD / 'common/countries/colors.txt').read_text(encoding='utf-8')
    assert colours.count('{') == colours.count('}')
    for tag, colour in COUNTRIES.items():
        assert re.search(r'(?m)^%s\s*=\s*\{\s*color\s*=\s*rgb \{ %d %d %d \}' % (tag, *colour), colours), tag
    print(f'OK: {len(names)} textures, {len(WORLD)} colour tables, text colours')


if __name__ == '__main__':
    if len(sys.argv) != 2:
        raise SystemExit(__doc__)
    if sys.argv[1] == 'minimap':
        minimap()
    elif sys.argv[1] == 'countries':
        countries()
    elif sys.argv[1] != 'check':
        install(sys.argv[1])
    check()

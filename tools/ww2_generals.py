"""Heads of state and commanders of 22 June 1941, for June Front.

Reads data/ww2/nd_1941_generals.csv and data/ww2/portraits/. tools/june_front.py calls install()
at the end of a build.

`python tools/ww2_generals.py` checks the tables and the mod, `python tools/ww2_generals.py install`
renews the people in june_front/ without building the map again. Needs Pillow.
"""
import csv
import os
import re
import sys
import textwrap
from collections import Counter

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, 'data', 'ww2')
MOD = os.path.join(ROOT, 'june_front')
FOLDER = DATA + '/portraits'
SKILLS = ('attack', 'defense', 'planning', 'logistics')
ROLES = {'fm': 'field_marshal', 'gen': 'corps_commander'}
IDEOLOGIES = {'SOV': 'stalinism', 'GER': 'nazism', 'ROM': 'fascism_ideology', 'FIN': 'conservatism',
              'HUN': 'fascism_ideology', 'ITA': 'fascism_ideology', 'SLO': 'fascism_ideology'}
PARTIES = {'stalinism': 'communism', 'nazism': 'fascism', 'fascism_ideology': 'fascism', 'conservatism': 'democratic'}
PLACEHOLDER = 'GFX_nd41_portrait_placeholder'
SOURCE, LARGE, SMALL = (416, 560), (156, 210), (38, 51)
# Vanilla trait ids, https://hoi4commands.com/trait
TRAITS = set('''armor_officer bearer_of_artillery brave brilliant_strategist career_officer cavalry_leader cavalry_officer
harsh_leader infantry_leader infantry_officer inflexible_strategist old_guard organizer panzer_leader paratrooper
politically_connected ranger sick trait_cautious trait_engineer trait_mountaineer trait_reckless trickster
unyielding_defender war_hero winter_specialist'''.split())
OPPOSITE = [{'trait_cautious', 'trait_reckless'}, {'brilliant_strategist', 'inflexible_strategist'}]
LICENCES = r'Public domain|CC0|No restrictions|No known (copyright )?restrictions|CC BY(-SA)? \d|Attribution'
CAP = 36  # units of one general
BEGIN, END = '# generals: begin', '# generals: end'
VANILLA_BEGIN, VANILLA_END = '# vanilla characters: begin', '# vanilla characters: end'
# The focus trees come from the base game. A tooltip of add_field_marshal_role and its kin with
# `character = X` crashes the game when X is not recruited, so everybody those focuses name joins here.
# The first recruit of a party leads it: rulers of 1941 stand first, after our own people.
VANILLA = {
    'AFG': 'AFG_mohammed_zahir_shah AFG_mohammad_hashim_khan AFG_mohammed_daoud_khan AFG_sardar_shah_wali_khan '
           'AFG_provisional_government',
    'BUL': 'BUL_boris_iii BUL_georgi_ivanov_kyoseivanov BUL_ferdinand_i',
    'FIN': 'FIN_kyosti_kallio FIN_carl_mannerheim FIN_vilho_annala FIN_prince_wolfgang_von_hesse',
    'FRA': 'FRA_leon_blum FRA_rene_nicod',
    'GER': 'GER_vincenz_muller',
    'HUN': 'HUN_miklos_horthy HUN_otto_von_habsburg HUN_franz_friedrich HUN_joseph_august_von_habsburg HUN_mihaly_karolyi',
    'IRQ': 'IRQ_faisal_ii IRQ_ghazi_i IRQ_ahmed_barzani IRQ_mustafa_barzani',
    'ITA': 'ITA_benito_mussolini ITA_grand_council ITA_vittorio_emanuele_iii ITA_alcide_de_gasperi ITA_dino_grandi '
           'ITA_italo_balbo ITA_prince_umberto ITA_antonio_gramsci ITA_comitato_di_liberazione_nazionale',
    'PER': 'PER_davud_monshizadeh',
    'ROM': 'ROM_ion_antonescu ROM_king_michael ROM_constantin_bratianu ROM_constantin_ion_parhon ROM_petru_groza',
    'SOV': 'SOV_iosif_stalin SOV_lev_trotsky SOV_supreme_soviet SOV_konstantin_rodzayevsky SOV_metropolitan_meletius',
    'SWE': 'SWE_per_albin_hansson SWE_nordic_defense_council_leader SWE_king_gustaf_v',
    'SWI': 'SWI_federal_council SWI_federal_assembly SWI_robert_tobler SWI_rolf_henne',
    'TUR': 'TUR_ismet_inonu TUR_fevzi_cakmak TUR_sevket_sureyya_aydemir TUR_abdulmejid_ii TUR_hazi_aslanov',
}
# They command under our own names already, or were dead by June 1941.
NO_COMMAND = {'FIN': ['FIN_carl_mannerheim'], 'HUN': ['HUN_miklos_horthy'], 'ITA': ['ITA_benito_mussolini', 'ITA_italo_balbo'],
              'ROM': ['ROM_ion_antonescu']}


def table(name):
    with open(f'{DATA}/{name}', encoding='utf-8-sig', newline='') as file:
        return list(csv.DictReader(file))


PEOPLE = table('nd_1941_generals.csv')
SOURCES = {row['key']: row for row in table('portraits/sources.csv')}


def of(tag):
    return [person for person in PEOPLE if person['tag'] == tag]


def recruits(tag):
    return ''.join(f'recruit_character = {person["key"]}\n' for person in of(tag))


def vanilla(tag):
    text = ''.join(f'recruit_character = {key}\n' for key in VANILLA[tag].split())
    text += ''.join(f'{key} = {{ remove_unit_leader_role = yes }}\n' for key in NO_COMMAND.get(tag, []))
    # The flag of the base game hides him from the advisors.
    return text + ('set_global_flag = trotsky_dead\n' if tag == 'SOV' else '')


def blocks(tag):
    text = f'{BEGIN}\n{recruits(tag)}{END}\n' if tag in IDEOLOGIES else ''
    return text + (f'{VANILLA_BEGIN}\n{vanilla(tag)}{VANILLA_END}\n' if tag in VANILLA else '')


def sprite(key):
    return 'GFX_nd41_portrait_' + key.removeprefix('ND41_') if key in SOURCES else PLACEHOLDER


def path(key, size=''):
    return f'gfx/leaders/ND41/{key.lower()}{size}.dds'


def character(person):
    key, name = person['key'], sprite(person['key'])
    if person['role'] == 'lead':
        body = (f'portraits = {{\n\tcivilian = {{ large = {name} }}\n}}\ncountry_leader = {{\n\tideology = {IDEOLOGIES[person["tag"]]}\n'
                '\ttraits = { }\n\texpire = "1965.1.1.1"\n\tid = -1\n}\n')
    else:
        skills = ''.join(f'\t{skill}_skill = {person[skill]}\n' for skill in SKILLS)
        body = (f'portraits = {{\n\tarmy = {{ large = {name} small = {name}_small }}\n}}\n{ROLES[person["role"]]} = {{\n'
                f'\ttraits = {{ {person["traits"]} }}\n\tskill = {person["skill"]}\n{skills}\tlegacy_id = -1\n}}\n')
    return f'\t{key} = {{\n\t\tname = {key}\n{textwrap.indent(body, chr(9) * 2)}\t}}\n'


def write(mod, tags=None):
    """Writes characters, names, sprites and pictures of the countries that are on the map."""
    from PIL import Image

    def save(name, text, encoding='utf-8'):
        os.makedirs(os.path.dirname(f'{mod}/{name}'), exist_ok=True)
        with open(f'{mod}/{name}', 'w', encoding=encoding, newline='\n') as file:
            file.write(text)

    people = [person for person in PEOPLE if tags is None or person['tag'] in tags]
    save('common/characters/nd_1941_characters.txt', '# Written by tools/ww2_generals.py from data/ww2/nd_1941_generals.csv\ncharacters = {\n'
         + ''.join(map(character, people)) + '}\n')
    save('localisation/russian/nd_1941_characters_l_russian.yml', 'l_russian:\n'
         + ''.join(f' {person["key"]}: "{person["name"]}"\n' for person in people), 'utf-8-sig')
    sprites = ''
    pictures = [('ND41_placeholder', PLACEHOLDER)] + [(person['key'], sprite(person['key'])) for person in people if person['key'] in SOURCES]
    for key, name in pictures:
        with Image.open(f'{FOLDER}/{key}.jpg') as source:
            photo = source.convert('L').convert('RGBA')
        width, height = photo.size
        # The small icon shows the head only.
        head = photo.crop((round(width * .16), round(height * .06), round(width * .84), round(height * .74)))
        for size, picture, shape in (('', photo, LARGE), ('_small', head, SMALL)):
            os.makedirs(f'{mod}/gfx/leaders/ND41', exist_ok=True)
            picture.resize(shape, Image.LANCZOS).save(f'{mod}/{path(key, size)}')
            sprites += f'\tspriteType = {{ name = "{name}{size}" texturefile = "{path(key, size)}" }}\n'
    save('interface/nd_1941_portraits.gfx', 'spriteTypes = {\n' + sprites + '}\n')


def country(mod, tag):
    return f'{mod}/history/countries/{tag} - June.txt'


def install(mod):
    """Adds everybody to a built mod. Only the blocks between the marks in history/countries are replaced."""
    write(mod)
    for tag in sorted(set(IDEOLOGIES) | set(VANILLA)):
        with open(country(mod, tag), encoding='utf-8', newline='') as file:
            text = file.read()
        end = '\r\n' if '\r\n' in text else '\n'
        for begin, finish in ((BEGIN, END), (VANILLA_BEGIN, VANILLA_END)):
            text = re.sub(f'{begin}.*?{finish}\r?\n', '', text, flags=re.S)
        block = blocks(tag).replace('\n', end)
        text, count = re.subn(r'^capital = \d+\r?\n', lambda line: line[0] + block, text, count=1, flags=re.M)
        assert count, f'{tag}: no capital'
        with open(country(mod, tag), 'w', encoding='utf-8', newline='') as file:
            file.write(text)


def check_mod(mod):
    """Everybody is recruited once, by the right country, and a head of state belongs to its ruling party."""
    errors = []
    with open(f'{mod}/common/characters/nd_1941_characters.txt', encoding='utf-8') as file:
        written = set(re.findall(r'^\t(ND41_\w+) = \{', file.read(), re.M))
    if written != {person['key'] for person in PEOPLE}:
        errors.append('mod: characters differ from the table, run install')
    with open(f'{mod}/interface/nd_1941_portraits.gfx', encoding='utf-8') as file:
        textures = dict(re.findall(r'name = "(\w+)" texturefile = "([^"]+)"', file.read()))
    for person in PEOPLE:
        if textures.get(sprite(person['key'])) is None:
            errors.append(f'{person["key"]}: no sprite')
    errors += [f'{name}: no file' for name in textures.values() if not os.path.exists(f'{mod}/{name}')]
    for tag, ideology in IDEOLOGIES.items():
        with open(country(mod, tag), encoding='utf-8') as file:
            text = file.read()
        party = re.search(r'ruling_party = (\w+)', text)[1]
        if party != PARTIES[ideology]:
            errors.append(f'{tag}: {ideology} does not rule, {party} does')
    for tag in sorted(set(IDEOLOGIES) | set(VANILLA)):
        with open(country(mod, tag), encoding='utf-8') as file:
            text = file.read()
        if blocks(tag) not in text or text.count('recruit_character') != blocks(tag).count('recruit_character'):
            errors.append(f'{tag}: recruits')
    return errors


def check():
    from PIL import Image

    errors = [f'{key} twice' for key, count in Counter(person['key'] for person in PEOPLE).items() if count > 1]
    errors += [f'{tag}: {name} twice' for (tag, name), count in Counter((p['tag'], p['name']) for p in PEOPLE).items() if count > 1]
    if {person['tag'] for person in PEOPLE} != set(IDEOLOGIES):
        errors.append('countries')
    for tag in IDEOLOGIES:
        if sum(person['role'] == 'lead' for person in of(tag)) != 1:
            errors.append(f'{tag}: head of state')
    for person in PEOPLE:
        key, traits = person['key'], person['traits'].split()
        if not re.fullmatch(r'ND41_[a-z_]+', key) or not person['name'] or not person['post'] or person['confidence'] not in ('A', 'B'):
            errors.append(f'{key}: columns')
        if person['role'] == 'lead':
            continue
        values = [int(person[name]) for name in SKILLS]
        # A commander of level n has about 3n + 1 points, as in the base game.
        if person['role'] not in ROLES or min(values) < 1 or abs(sum(values) - 3 * int(person['skill']) - 1) > 1:
            errors.append(f'{key}: role or skills')
        if set(traits) - TRAITS or len(traits) != len(set(traits)) or any(pair <= set(traits) for pair in OPPOSITE):
            errors.append(f'{key}: traits {traits}')
    keys = {person['key'] for person in PEOPLE}
    files = {name[:-4] for name in os.listdir(FOLDER) if name.endswith('.jpg')}
    if files != set(SOURCES) | {'ND41_placeholder'}:
        errors.append(f'portraits without a source or a file: {files ^ set(SOURCES)}')
    for key, row in SOURCES.items():
        if key not in keys or not row['page'].startswith('https://') or not re.match(LICENCES, row['status']):
            errors.append(f'{key}: portrait source')
        if row['status'].startswith(('CC BY', 'Attribution')) and not row['author']:
            errors.append(f'{key}: the licence needs an author')
        if key in files and Image.open(f'{FOLDER}/{key}.jpg').size != SOURCE:
            errors.append(f'{key}: portrait size')
    return errors


def check_units():
    """The generals must be able to lead every regiment, with half of the places free for growth."""
    name = 'nd_1941_oob_divisions.csv'
    if not os.path.exists(f'{DATA}/{name}'):
        return []
    units = Counter()
    for row in table(name):
        units[row['tag']] += len(row['units'].split(';'))
    return [f'{tag}: too few generals for {count} units' for tag, count in units.items()
            if count > sum(person['role'] == 'gen' for person in of(tag)) * CAP / 2]


if __name__ == '__main__':
    if sys.argv[1:] == ['install']:
        install(MOD)
    found = check() + check_units() + check_mod(MOD)
    for tag in IDEOLOGIES:
        people = [person for person in of(tag) if person['role'] != 'lead']
        print(tag, len(people), 'commanders,', sum(person['key'] in SOURCES for person in people), 'with a portrait')
    print('errors:', found)
    sys.exit(bool(found))

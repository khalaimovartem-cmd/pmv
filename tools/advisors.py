"""Political advisors of 1914, read from data/nd_1914_advisors.csv.

Everyone is a character with the advisor role in the political_advisor slot and one
trait of their own. Generals and the Russian staff are defined elsewhere.
Photographs lie in data/advisors, data/advisors/sources.csv names their origin.
"""
import csv
import os

from PIL import Image, ImageDraw

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data')
FOLDER = DATA + '/advisors'
SIZE = (65, 67)
PLACEHOLDER = 'GFX_nd_adv_placeholder'


def read(path):
    with open(path, encoding='utf-8-sig', newline='') as table:
        return list(csv.DictReader(table))


PEOPLE = read(DATA + '/nd_1914_advisors.csv')
SOURCES = {row['key']: row for row in read(FOLDER + '/sources.csv')}


def of(tag):
    return [person for person in PEOPLE if person['tag'] == tag]


def recruits(tag):
    return ''.join(f'recruit_character = ND_adv_{person["key"]}\n' for person in of(tag))


def modifiers(person):
    return [pair.split('=') for pair in person['modifiers'].split()]


def sprite(key):
    return f'GFX_nd_adv_{key}' if key in SOURCES else PLACEHOLDER


def path(key):
    return f'gfx/interface/ideas/ND/nd_adv_{key}.dds'


def character(person):
    key = person['key']
    available = f'\t\t\tavailable = {{ {person["available"]} }}\n' if person['available'] else ''
    return (f'\tND_adv_{key} = {{\n\t\tname = ND_adv_{key}\n'
            f'\t\tportraits = {{\n\t\t\tcivilian = {{ small = {sprite(key)} }}\n\t\t}}\n'
            '\t\tadvisor = {\n\t\t\tslot = political_advisor\n'
            f'\t\t\tidea_token = nd_adv_{key}_idea\n'
            f'\t\t\tallowed = {{ original_tag = {person["tag"]} }}\n{available}'
            f'\t\t\ttraits = {{ nd_adv_{key} }}\n\t\t\tcost = {person["cost"]}\n'
            '\t\t\tai_will_do = { factor = 1 }\n\t\t}\n\t}\n')


def trait(person):
    lines = ''.join(f'\t\t{name} = {value}\n' for name, value in modifiers(person))
    return f'\tnd_adv_{person["key"]} = {{\n\t\trandom = no\n{lines}\t}}\n'


def picture(photo=None):
    """A photograph on a paper card, like the advisor pictures of the game."""
    card = Image.new('RGBA', SIZE, (0, 0, 0, 0))
    draw = ImageDraw.Draw(card)
    draw.rectangle((6, 2, 58, 65), fill='#d9d0b8', outline='#3a352b')
    if photo:
        card.paste(photo.resize((47, 58), Image.LANCZOS), (9, 5))
    else:
        draw.rectangle((9, 5, 55, 62), fill='#4b4a45')
        draw.ellipse((23, 14, 41, 37), fill='#8d897d')
        draw.pieslice((13, 40, 51, 84), 180, 360, fill='#8d897d')
    return card


def write(w, loc, mod):
    w('common/characters/nd_advisors.txt',
      '# Generated from data/nd_1914_advisors.csv\ncharacters = {\n' + ''.join(map(character, PEOPLE)) + '}\n')
    w('common/country_leader/nd_advisor_traits.txt',
      '# Generated from data/nd_1914_advisors.csv\nleader_traits = {\n' + ''.join(map(trait, PEOPLE)) + '}\n')
    pictures = {PLACEHOLDER: ('placeholder', picture())}
    for key in SOURCES:
        with Image.open(f'{FOLDER}/{key}.jpg') as photo:
            pictures[sprite(key)] = key, picture(photo.convert('L').convert('RGB'))
    text = ''
    for name, (key, image) in pictures.items():
        os.makedirs(os.path.dirname(f'{mod}/{path(key)}'), exist_ok=True)
        image.save(f'{mod}/{path(key)}')
        text += f'\tspriteType = {{\n\t\tname = "{name}"\n\t\ttexturefile = "{path(key)}"\n\t}}\n'
    w('interface/nd_advisors.gfx', 'spriteTypes = {\n' + text + '}\n')
    words = {}
    for person in PEOPLE:
        key = person['key']
        words[f'ND_adv_{key}'] = person['name']
        words[f'nd_adv_{key}_idea'] = person['name']
        words[f'nd_adv_{key}'] = person['title']
        words[f'nd_adv_{key}_desc'] = person['note']
    loc('localisation/russian/nd_advisors_l_russian.yml', words)

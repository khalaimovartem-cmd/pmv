"""Portraits of the people in data/nd_1914_generals.csv.

data/portraits/<key>.jpg is a photograph cropped to 26:35, otherwise unchanged.
data/portraits/sources.csv names the source page, author, date and status of each
one. People without a photograph keep the placeholder.
"""
import csv
import os

from PIL import Image

FOLDER = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'portraits')
LARGE, SMALL = (156, 210), (38, 51)
PLACEHOLDER = 'GFX_nd_portrait_placeholder'

with open(FOLDER + '/sources.csv', encoding='utf-8-sig', newline='') as table:
    SOURCES = {row['key']: row for row in csv.DictReader(table)}


def sprite(key):
    return 'GFX_nd_portrait_' + key.removeprefix('ND_') if key in SOURCES else PLACEHOLDER


def path(key, size=''):
    return f'gfx/leaders/ND/{key.lower()}{size}.dds'


def sprites():
    """(sprite name, texture path) for the .gfx file."""
    return [(sprite(key) + size, path(key, size)) for key in SOURCES for size in ('', '_small')]


def write(mod):
    for key in SOURCES:
        with Image.open(f'{FOLDER}/{key}.jpg') as source:
            photo = source.convert('L').convert('RGBA')
        os.makedirs(os.path.dirname(f'{mod}/{path(key)}'), exist_ok=True)
        photo.resize(LARGE, Image.LANCZOS).save(f'{mod}/{path(key)}')
        # The small icon shows the head only.
        width, height = photo.size
        head = photo.crop((round(width * .16), round(height * .06), round(width * .84), round(height * .74)))
        head.resize(SMALL, Image.LANCZOS).save(f'{mod}/{path(key, "_small")}')

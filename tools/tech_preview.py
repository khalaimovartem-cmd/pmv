"""Pictures of the technology window for checking the layout without the game: build/tech_*.png"""
import os

from PIL import Image, ImageDraw, ImageFont

import tech_icons
from tech import CELL, LEFT, ROW, TOP, next_in_row, slot
from tech_tree import FOLDERS, START, T, YEARS

OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')
font = lambda size: ImageFont.truetype('DejaVuSans-Bold.ttf', size)


def wrap(pen, text, face, width):
    lines = ['']
    for word in text.split():
        if pen.textlength(lines[-1] + ' ' + word, font=face) > width:
            lines.append('')
        lines[-1] = (lines[-1] + ' ' + word).strip()
    return '\n'.join(lines)


def folder(name, tag=None):
    _, title, _, rows = FOLDERS[name]
    width, height = LEFT + CELL * 3 * len(YEARS) + 20, TOP + ROW * len(rows) + 20
    image = Image.new('RGB', (width, height), '#23272a')
    pen = ImageDraw.Draw(image)
    for i, year in enumerate(YEARS):
        x = LEFT - 66 + i * CELL * 3
        if i % 2 == 0:
            pen.rectangle((x, 10, x + CELL * 3, height - 10), fill='#31332f')
        pen.text((x + CELL * 1.5, 44), str(year), font=font(28), fill='#d8d2bd', anchor='mm')
    pen.text((24, 30), title, font=font(19), fill='#eba53c')
    for i, row in enumerate(rows):
        pen.multiline_text((24, TOP + i * ROW + 12), wrap(pen, row, font(16), 196), font=font(16), fill='#d8d2bd')
    mine = {k: v for k, v in T.items() if v['folder'] == name}
    point = lambda v: (LEFT + slot(v)[0] * CELL + 36, TOP + slot(v)[1] * CELL + 36)
    for k, v in mine.items():
        if next_in_row(k):
            pen.line((point(v), point(T[next_in_row(k)])), fill='#8d8566', width=4)
    for k, v in mine.items():
        x, y = point(v)
        known = tag and k in START[tag]
        fill, edge = ('#4c5a3a', '#a9c06a') if known else ('#3d4144', '#7c7f80')
        icon = tech_icons.render((v['equipment'] or [k])[0])
        if v['equipment']:
            pen.rectangle((x - 92, y - 43, x + 91, y + 41), fill=fill, outline=edge, width=2)
            text = v['name']
            while pen.textlength(text, font=font(12)) > 160:
                text = text[:-1]
            pen.text((x - 86, y - 39), text, font=font(12), fill='white')
            image.paste(icon, (x - 73, y - 18), icon)
        else:
            pen.rectangle((x - 36, y - 36, x + 36, y + 36), fill=fill, outline=edge, width=2)
            image.paste(icon, (x - 32, y - 32), icon)
    return image


if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    pages = [folder(name, 'GER') for name in FOLDERS]
    for name, page in zip(FOLDERS, pages):
        page.save(f'{OUT}/tech_{name}.png')

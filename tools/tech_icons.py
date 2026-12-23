"""Draws the technology and equipment icons of 1914-1922. No picture of the base game is used.

Sizes follow the base game: 64x64 for a method, 144x50 for a thing that is produced.
Coordinates below are in final pixels; everything is drawn SCALE times larger,
then gets an outline and a light from above.
"""
import math
import os

from PIL import Image, ImageChops, ImageDraw, ImageFilter

from tech_tree import BASE_NAMES, EQUIPMENT, START, T

SCALE = 8
STEEL, DARK, LIGHT, WOOD, OLIVE, CLOTH = '#80878c', '#3a3f43', '#b4babd', '#8a5a30', '#6f7348', '#c8b88c'
BRASS, RED, EARTH, GAS, PAPER, WHITE = '#c79f45', '#a5352b', '#6f5638', '#aebb4e', '#e2d9bd', '#eeeae0'
GREEN, BLUE, FIRE, BLACK, SKIN, FIELD = '#55643a', '#5a7894', '#e08a2c', '#1f2224', '#d0a684', '#7d8464'


class Art:
    def __init__(self, width, height):
        self.size = width, height
        self.image = Image.new('RGBA', (width * SCALE, height * SCALE), (0, 0, 0, 0))
        self.pen = ImageDraw.Draw(self.image)

    @staticmethod
    def _flat(points):
        return [(x * SCALE, y * SCALE) for x, y in points]

    def poly(self, color, *points):
        self.pen.polygon(self._flat(points), fill=color)

    def box(self, color, x, y, w, h, r=0):
        self.pen.rounded_rectangle((x * SCALE, y * SCALE, (x + w) * SCALE - 1, (y + h) * SCALE - 1), r * SCALE, fill=color)

    def disc(self, color, x, y, rx, ry=None):
        ry = ry or rx
        self.pen.ellipse(((x - rx) * SCALE, (y - ry) * SCALE, (x + rx) * SCALE, (y + ry) * SCALE), fill=color)

    def ring(self, color, x, y, r, width):
        self.pen.ellipse(((x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE), outline=color, width=round(width * SCALE))

    def arc(self, color, x, y, r, a, b, width):
        self.pen.arc(((x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE), a, b, fill=color, width=round(width * SCALE))

    def pie(self, color, x, y, r, a, b):
        self.pen.pieslice(((x - r) * SCALE, (y - r) * SCALE, (x + r) * SCALE, (y + r) * SCALE), a, b, fill=color)

    def line(self, color, width, *points):
        flat = self._flat(points)
        self.pen.line(flat, fill=color, width=round(width * SCALE), joint='curve')
        r = width * SCALE / 2
        for x, y in (flat[0], flat[-1]):
            self.pen.ellipse((x - r, y - r, x + r, y + r), fill=color)

    def cut(self, *points):
        self.pen.polygon(self._flat(points), fill=(0, 0, 0, 0))

    # ---- parts used by many icons
    def wheel(self, x, y, r, spokes=10, rim=WOOD, hub=DARK):
        self.ring(DARK, x, y, r, 1)
        self.ring(rim, x, y, r - .8, max(1.2, r * .14))
        for i in range(spokes):
            a = 2 * math.pi * i / spokes
            self.line(rim, max(.8, r * .08), (x, y), (x + (r - 1.5) * math.cos(a), y + (r - 1.5) * math.sin(a)))
        self.disc(hub, x, y, max(1.4, r * .2))

    def gear(self, color, x, y, r, teeth=10, hole=None):
        points = []
        for i in range(teeth * 4):
            a = 2 * math.pi * (i - .5) / (teeth * 4)
            q = r if i % 4 < 2 else r * .8
            points.append((x + q * math.cos(a), y + q * math.sin(a)))
        self.poly(color, *points)
        self.disc(hole or DARK, x, y, r * .3)

    def shell(self, x, y, w, h, body=STEEL, band=BRASS):
        """Standing artillery shell, x and y are the middle of the base."""
        self.box(body, x - w / 2, y - h * .62, w, h * .62)
        self.poly(body, *[(x + w / 2 * math.cos(math.pi * i / 16), y - h * .62 - h * .38 * math.sin(math.pi * i / 16) ** 1.5) for i in range(17)])
        self.box(BRASS, x - w * .16, y - h, w * .32, h * .1)
        self.box(band, x - w / 2, y - h * .16, w, h * .07)

    def burst(self, x, y, r, n=9, outer=FIRE, inner='#f6d06a'):
        for color, k in ((outer, 1), (inner, .6)):
            self.poly(color, *[(x + r * k * (1 if i % 2 == 0 else .52) * math.cos(math.pi * i / n - 1.57),
                                y + r * k * (1 if i % 2 == 0 else .52) * math.sin(math.pi * i / n - 1.57)) for i in range(2 * n)])

    def cloud(self, color, x, y, w):
        for dx, dy, r in ((-.32, .04, .2), (-.08, -.08, .27), (.2, -.02, .22), (.38, .08, .14), (0, .1, .22)):
            self.disc(color, x + dx * w, y + dy * w, r * w)

    def helmet(self, x, y, w, color=FIELD):
        self.pie(color, x, y, w * .4, 180, 360)
        self.box(color, x - w * .5, y - w * .04, w, w * .1, w * .05)

    def spade(self, x, y, length, angle=0):
        def at(px, py):
            a = math.radians(angle)
            return x + px * math.cos(a) - py * math.sin(a), y + px * math.sin(a) + py * math.cos(a)
        self.line(WOOD, 3, at(0, -length / 2), at(0, length / 4))
        self.line(WOOD, 3, at(-4, -length / 2), at(4, -length / 2))
        self.poly(STEEL, at(-6, length * .15), at(6, length * .15), at(6, length * .4), at(0, length * .55), at(-6, length * .4))

    def cross(self, x, y, r, color=RED):
        self.box(color, x - r / 3, y - r, r * 2 / 3, r * 2)
        self.box(color, x - r, y - r / 3, r * 2, r * 2 / 3)

    def mountain(self, y=56):
        self.poly('#6d7780', (4, y), (24, 14), (36, 34), (44, 24), (61, y))
        self.poly(WHITE, (24, 14), (16, 30), (21, 27), (25, 33), (29, 27), (32, 28))
        self.poly(WHITE, (44, 24), (39, 33), (44, 31), (49, 34))

    def badge(self, number):
        """Roman number in the corner for the later steps of one line."""
        w = 5 + sum(3.4 if c == 'I' else 7 for c in number)
        x, y = self.size[0] - w - 1, self.size[1] - 14
        self.box('#201a12', x, y, w, 13, 2)
        x += 2.6
        for c in number:
            if c == 'I':
                self.box('#eba53c', x, y + 2.5, 2, 8)
                x += 3.4
            else:
                self.line('#eba53c', 1.7, (x + .8, y + 3.3), (x + 3, y + 9.8), (x + 5.2, y + 3.3))
                x += 7

    def finish(self):
        """Light from above, dark outline, final size."""
        w, h = self.size
        alpha = self.image.getchannel('A')
        shape = alpha.point(lambda v: 255 if v > 90 else 0)
        grey = Image.composite(self.image.convert('L'), Image.new('L', self.image.size, 0), shape)
        soft = grey.filter(ImageFilter.GaussianBlur(SCALE * .55))
        lit = ImageChops.subtract(soft, ImageChops.offset(soft, SCALE // 2, SCALE), 1.4, 128)
        wash = Image.linear_gradient('L').resize(self.image.size).point(lambda v: 150 - v * 52 // 255)
        rgb = self.image.convert('RGB')
        for layer in (lit, wash):
            rgb = ImageChops.overlay(rgb, Image.merge('RGB', (layer,) * 3))
        edge = shape.resize((w * 4, h * 4), Image.BOX).filter(ImageFilter.MaxFilter(9)).filter(ImageFilter.GaussianBlur(1))
        out = Image.new('RGBA', (w * 4, h * 4), (18, 17, 14, 0))
        out.putalpha(edge.point(lambda v: v * 215 // 255))
        rgb.putalpha(alpha)
        out.alpha_composite(rgb.resize((w * 4, h * 4), Image.LANCZOS))
        # premultiplied, so that transparent pixels do not darken the border
        return out.convert('RGBa').resize((w, h), Image.LANCZOS).convert('RGBA')


ICONS = {}


def small(*keys):
    def register(draw):
        for i, key in enumerate(keys):
            ICONS[key] = (64, 64, draw, i)
        return draw
    return register


def wide(*keys):
    def register(draw):
        for i, key in enumerate(keys):
            ICONS[key] = (144, 50, draw, i)
        return draw
    return register


# ================================================================ produced things
@wide('infantry_equipment_0', 'nd_infantry_equipment_1916', 'nd_infantry_equipment_1918', 'nd_infantry_equipment_1922')
def firearms(a, i):
    if i == 0:  # bolt action rifle with a bayonet
        a.poly(WOOD, (4, 27), (24, 21), (44, 22), (92, 21), (92, 26), (50, 28), (40, 31), (34, 28), (26, 30), (7, 40))
        a.box(STEEL, 40, 19, 70, 3)
        a.box(DARK, 40, 17.5, 16, 5)
        a.line(LIGHT, 2, (50, 20), (55, 27))
        a.poly(DARK, (42, 27), (52, 27), (50, 34), (44, 34))
        a.poly(LIGHT, (106, 17.5), (140, 20), (106, 22))
        a.box(BRASS, 68, 20.5, 2.5, 6)
        a.box(BRASS, 88, 20.5, 2.5, 6)
    elif i == 1:  # light machine gun
        a.poly(WOOD, (4, 22), (30, 19), (30, 27), (20, 30), (7, 36))
        a.box(STEEL, 28, 17, 36, 10, 1)
        a.box(DARK, 62, 16, 52, 9, 3)
        for x in range(68, 112, 7):
            a.disc(LIGHT, x, 20.5, 1.6)
        a.box(STEEL, 112, 18.5, 22, 4)
        a.disc(DARK, 50, 34, 10)
        a.disc(STEEL, 50, 34, 6.5)
        a.poly(WOOD, (32, 26), (39, 26), (35, 38), (29, 38))
        a.line(DARK, 2.4, (104, 24), (96, 45))
        a.line(DARK, 2.4, (104, 24), (113, 45))
    elif i == 2:  # submachine gun with a drum
        a.poly(WOOD, (12, 24), (36, 18), (86, 18), (86, 27), (52, 28), (46, 32), (38, 29), (16, 39))
        a.box(DARK, 82, 15, 36, 10, 3)
        for x in range(87, 116, 6):
            a.disc(LIGHT, x, 20, 1.5)
        a.box(STEEL, 48, 14.5, 36, 5, 1)
        a.box(STEEL, 118, 18, 7, 4)
        a.box(DARK, 72, 25, 7, 10)
        a.disc(DARK, 76, 38, 9.5)
        a.disc(STEEL, 76, 38, 6)
        a.line(LIGHT, 2, (56, 15), (56, 11))
    else:  # automatic rifle
        a.poly(WOOD, (4, 25), (28, 20), (90, 20), (90, 27), (48, 29), (38, 32), (32, 29), (8, 39))
        a.box(STEEL, 40, 16, 34, 6, 1)
        a.box(STEEL, 74, 18, 56, 3)
        a.box(DARK, 90, 21, 22, 2.5)
        a.poly(DARK, (56, 26), (67, 26), (72, 44), (62, 46))
        a.poly(WOOD, (80, 26), (87, 26), (86, 38), (81, 38))
        a.line(LIGHT, 2, (62, 17), (62, 12))
        a.box(DARK, 124, 13, 2, 6)


@wide('artillery_equipment_1', 'nd_artillery_equipment_1916', 'nd_artillery_equipment_1918', 'nd_artillery_equipment_1922')
def field_gun(a, i):
    color = (OLIVE, '#77804f', FIELD, '#5f7060')[i]
    tilt, length = ((4, 52), (14, 56), (9, 66), (22, 62))[i]
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    at = lambda along, up: (62 + along * c + up * s, 24 - along * s + up * c)
    a.poly(color, (62, 27), (68, 32), (12, 46), (6, 46), (4, 42))
    if i == 3:
        a.poly(DARK, (60, 30), (66, 33), (30, 47), (22, 47))
    a.poly(DARK, at(-16, -5), at(8, -5), at(8, 3), at(-16, 3))
    a.poly(STEEL, at(6, -4), at(length, -2.6), at(length, 1), at(6, 2))
    a.poly(color, at(-6, 2), at(34, 2), at(34, 5.5), at(-6, 5.5))
    if i:
        a.poly(DARK, at(length - 5, -4), at(length + 1, -4), at(length + 1, 2.4), at(length - 5, 2.4))
    a.poly(color, (72, 6), (78, 7), (80, 36), (73, 36))
    r = 14 if i < 3 else 12
    if i < 3:
        a.wheel(68, 49 - r, r, 12)
    else:
        a.disc(BLACK, 68, 49 - r, r)
        a.disc(color, 68, 49 - r, r * .62)
        a.disc(DARK, 68, 49 - r, 2.6)


@wide('nd_anti_air_equipment_1915', 'nd_anti_air_equipment_1917')
def anti_air(a, i):
    tilt = math.radians(52)
    c, s = math.cos(tilt), math.sin(tilt)
    at = lambda along, up: (66 + along * c + up * s, 30 - along * s + up * c)
    length = 36 + 1 * i
    a.poly(DARK, at(-14, -5), at(6, -5), at(6, 5), at(-14, 5))
    a.poly(STEEL, at(4, -3.4), at(length, -2.2), at(length, 2.2), at(4, 3.4))
    a.poly(OLIVE, at(-4, 4), at(20, 3), at(20, 6.5), at(-4, 7.5))
    if i == 0:
        a.poly(OLIVE, (56, 28), (74, 28), (80, 46), (50, 46))
        a.box(WOOD, 34, 44, 62, 5, 1)
        a.disc(BRASS, 60, 34, 4)
    else:
        a.poly(OLIVE, (56, 28), (74, 28), (77, 39), (53, 39))
        a.box(OLIVE, 24, 37, 88, 5, 1)
        for x in (34, 102):
            a.wheel(x, 41, 8, 10, STEEL)
        a.line(BRASS, 1.6, (56, 30), (45, 22))


@wide('gw_armored_car_equipment', 'nd_armored_car_equipment_1916', 'nd_armored_car_equipment_1920')
def armoured_car(a, i):
    color = (OLIVE, FIELD, '#5f7060')[i]
    a.poly(color, (24, 40), (24, 29), (46, 26), (50, 15), (104, 15), (112, 26), (114, 40))
    a.box(DARK, 54, 19, 12, 3)
    a.line(DARK, 1, (72, 16), (72, 39))
    a.line(DARK, 1, (92, 16), (92, 39))
    if i == 0:
        a.box(color, 74, 5, 22, 11, 2)
        a.box(DARK, 56, 9, 20, 2.6)
    elif i == 1:
        for x in (64, 90):
            a.box(color, x, 5, 18, 11, 2)
            a.box(DARK, x - 14 if x == 64 else x + 16, 9, 15, 2.4)
    else:
        a.box(color, 72, 3, 28, 13, 3)
        a.box(STEEL, 40, 7, 34, 4)
        a.box(DARK, 38, 6, 5, 6)
        a.box(DARK, 78, 1, 8, 3)
    for x in (39, 98):
        a.disc(BLACK, x, 39, 10)
        a.disc(LIGHT if i else WOOD, x, 39, 6)
        a.disc(DARK, x, 39, 2)
    for x in range(28, 112, 8):
        a.disc(LIGHT, x, 31.5, .7)


@wide('motorized_equipment_0', 'motorized_equipment_1')
def truck(a, i):
    color = (GREEN, FIELD)[i]
    a.box(DARK, 18, 33, 108, 4)
    a.box(color, 20, 21, 20, 13, 2)
    a.box(BRASS if i == 0 else DARK, 17, 20, 4, 15, 1)
    a.box(color, 40, 26, 22, 8)
    a.box(WOOD, 64, 22, 62, 12)
    for x in range(74, 126, 10):
        a.line(DARK, .8, (x, 23), (x, 33))
    if i == 0:
        a.line(DARK, 1.6, (47, 26), (52, 17))
        a.box(DARK, 54, 20, 8, 8, 2)
    else:
        a.poly(color, (44, 26), (46, 10), (63, 10), (63, 26))
        a.poly(PAPER, (47, 22), (48.5, 13), (57, 13), (57, 22))
        a.poly(CLOTH, (65, 22), (66, 5), (124, 5), (125, 22))
        for x in (80, 95, 110):
            a.line('#9d8f69', 1.2, (x, 6), (x, 21))
    for x in (34, 106):
        a.wheel(x, 39, 10 - i * .5, 10, WOOD if i == 0 else STEEL)


@wide('nd_heavy_tank_equipment_1916', 'nd_heavy_tank_equipment_1918')
def heavy_tank(a, i):
    color = (OLIVE, '#77804f')[i]
    a.poly(DARK, (14, 26), (40, 5), (112, 5), (128, 16), (128, 27), (108, 48), (34, 48))
    a.poly(color, (21, 26), (43, 10), (109, 10), (121, 18), (121, 25), (105, 43), (37, 43))
    for x in range(44, 108, 9):
        a.box(BLACK, x, 5.2, 3, 3)
        a.box(BLACK, x, 44.6, 3, 3)
    a.box(color, 50, 0, 24, 8, 1)
    a.box(DARK, 54, 2, 7, 2)
    a.poly(FIELD, (64, 19), (90, 19), (92, 35), (62, 35))
    a.box(STEEL, 34, 24, 34, 4.5)
    if i:
        a.box(DARK, 30, 23, 6, 6.5)
        a.box(color, 88, 1, 18, 7, 1)
        a.line(WOOD, 4, (60, 2), (112, 2))
    else:
        a.box(DARK, 90, 26, 16, 2.6)
    for x in range(46, 108, 8):
        a.disc(LIGHT, x, 14, .8)


@wide('nd_light_tank_equipment_1918', 'nd_light_tank_equipment_1922')
def light_tank(a, i):
    color = (GREEN, '#5f7060')[i]
    if i == 0:
        a.poly(DARK, (28, 22), (46, 20), (104, 28), (110, 40), (98, 48), (46, 48), (26, 32))
        a.poly(color, (34, 25), (47, 25), (99, 32), (103, 39), (96, 43), (48, 43), (33, 31))
        a.disc(WOOD, 37, 30, 9)
        a.disc(DARK, 37, 30, 2)
        a.poly(color, (48, 26), (56, 19), (92, 19), (104, 27))
        a.line(DARK, 3, (106, 30), (118, 40), (124, 38))
        a.box(color, 58, 4, 24, 16, 5)
        a.box(DARK, 64, 1, 11, 4, 2)
        a.box(STEEL, 38, 10, 22, 4.5)
    else:
        a.box(DARK, 26, 30, 90, 18, 9)
        for x in range(37, 112, 11):
            a.disc(color, x, 40, 4.6)
        a.poly(color, (28, 31), (42, 20), (104, 20), (114, 31))
        a.box(color, 56, 6, 32, 15, 4)
        a.box(DARK, 64, 2, 12, 5, 2)
        a.box(STEEL, 28, 11, 30, 4)
        a.box(DARK, 104, 23, 12, 3)


def aeroplane(a, x, y, color, wings=2, length=46, nose='round', gun=False, metal=False):
    """Seen from the side with the wings slightly from above, nose to the left."""
    k = length / 46
    f = lambda px, py: (x + px * k, y + py * k)
    far = color if metal else '#a99a72'
    if wings == 3:
        a.poly(far, f(-18, -17), f(2, -17), f(5, -15), f(-15, -15))
    a.poly(color, f(-22, -4), f(-6, -6), f(26, -2), f(38, -1), f(38, 2), f(24, 3), f(-14, 7), f(-22, 5))
    a.poly(RED if not metal else DARK, f(28, -1), f(34, -13), f(42, -12), f(41, 2))
    a.poly(color, f(24, 0), f(41, 0), f(44, 3), f(28, 3))
    if nose == 'round':
        a.box(STEEL, *f(-26, -6.5), 7 * k, 13 * k, 3 * k)
    elif nose == 'line':
        a.poly(STEEL, f(-28, -2), f(-10, -6), f(-10, 6), f(-28, 4))
    a.poly(DARK, f(2, -6), f(12, -5), f(10, -2), f(2, -2))
    if gun:
        a.line(BLACK, 1.8 * k, f(-20, -8), f(0, -7))
    levels = {1: [-3], 2: [-14, 5], 3: [-17, -5, 6]}[wings]
    for n, level in enumerate(levels):
        d = 2 * (len(levels) - 1 - n)
        shade = '#a08c5c' if wings == 1 else color
        a.poly(shade, f(-19 - d, level), f(-1 - d, level - 2), f(6 - d, level + 2), f(-15 - d, level + 4.5))
    if wings > 1:
        for px in (-15, -4, 1):
            a.line(DARK, 1.1 * k, f(px, levels[0] + 3), f(px + 2, levels[-1] + 1))
    a.line(WOOD, 1.8 * k, f(-28 if nose == 'line' else -27, -15), f(-28 if nose == 'line' else -27, 15))
    a.line(DARK, 1.4 * k, f(-13, 7), f(-16, 14))
    a.line(DARK, 1.4 * k, f(-6, 7), f(-15, 14))
    a.disc(BLACK, *f(-15, 15), 4 * k)
    a.disc(LIGHT, *f(-15, 15), 1.7 * k)


def top_plane(a, y, span, color, body, engines=(0,), chord=11, tail=22, twin_tail=False, roundel=RED):
    """Biplane bomber seen from above, nose up."""
    a.box('#8f8260', 72 - span / 2 + 3, y + 3, span - 6, chord, 4)
    a.box(color, 72 - span / 2, y, span, chord, 4)
    a.poly(color, (72 - body / 2, y - 9), (72 + body / 2, y - 9), (72 + body / 3, y + chord + tail - 8), (72 - body / 3, y + chord + tail - 8))
    a.box(color, 72 - 17, y + chord + tail - 13, 34, 7, 3)
    for x in ((72 - 12, 72 + 12) if twin_tail else (72,)):
        a.box(RED, x - 1.3, y + chord + tail - 14, 2.6, 10, 1)
    for e in engines:
        if e:
            a.box(DARK, 72 + e - 3, y - 5, 6, chord + 6, 2)
            a.line(WOOD, 1.6, (72 + e - 8, y - 6), (72 + e + 8, y - 6))
    a.disc(DARK, 72, y - 5, body * .28)
    a.disc(DARK, 72, y + chord + 2, body * .22)
    for side in (-1, 1):
        x = 72 + side * (span / 2 - 10)
        a.disc(WHITE, x, y + chord / 2, 4)
        a.disc(roundel, x, y + chord / 2, 2.4)


@wide('nd_recon_plane_1914_equipment', 'nd_recon_plane_1916_equipment')
def recon_plane(a, i):
    if i == 0:  # dove shaped monoplane from above
        a.poly(CLOTH, (72, 10), (46, 6), (18, 12), (2, 27), (30, 23), (68, 25), (76, 25), (114, 23), (142, 27), (126, 12), (98, 6))
        for x in range(20, 130, 10):
            a.line('#a4966f', .7, (x, 11), (x, 23))
        a.poly(CLOTH, (69, 20), (75, 20), (73.5, 36), (84, 47), (60, 47), (70.5, 36))
        a.poly(CLOTH, (68, 4), (76, 4), (75, 26), (69, 26))
        a.disc(DARK, 72, 14, 2.8)
        a.disc(DARK, 72, 21, 2.4)
        a.line(WOOD, 2, (62, 4), (82, 4))
    else:
        aeroplane(a, 66, 26, CLOTH, 2, 60, 'line')
        a.disc(SKIN, 74, 17, 3)
        a.line(BLACK, 1.8, (78, 17), (92, 11))


@wide('nd_fighter_1915_equipment', 'nd_fighter_1916_equipment', 'nd_fighter_1917_equipment', 'nd_fighter_1918_equipment', 'nd_fighter_1922_equipment')
def fighter(a, i):
    if i == 0:
        aeroplane(a, 64, 25, CLOTH, 1, 62, 'round', gun=True)
        a.line(DARK, 1, (52, 17), (60, 4))
    elif i == 1:
        aeroplane(a, 64, 26, '#b08a55', 2, 57, 'line', gun=True)
    elif i == 2:
        aeroplane(a, 64, 27, '#b0433a', 3, 55, 'round', gun=True)
        a.poly(WHITE, (100, 24), (106, 12), (114, 13), (113, 26))
    elif i == 3:
        aeroplane(a, 64, 26, FIELD, 2, 58, 'line', gun=True)
        a.box(WHITE, 88, 24.5, 5, 4)
    else:
        aeroplane(a, 64, 26, '#98a1a6', 2, 58, 'line', gun=True, metal=True)


@wide('nd_attack_plane_1917_equipment', 'nd_attack_plane_1918_equipment')
def attack_plane(a, i):
    aeroplane(a, 60, 22, (OLIVE, '#8d959a')[i], 2, 56, 'line', metal=bool(i))
    a.disc(SKIN, 70, 14, 3)
    a.line(BLACK, 1.8, (74, 14), (88, 9))
    for x in ((112, 122) if i == 0 else (108, 118, 128)):
        a.poly(DARK, (x - 2.5, 32), (x + 2.5, 32), (x + 2.5, 42), (x, 47), (x - 2.5, 42))
        a.poly(STEEL, (x - 4, 29), (x + 4, 29), (x + 2.5, 34), (x - 2.5, 34))


@wide('nd_bomber_1914_equipment', 'nd_bomber_1916_equipment', 'nd_bomber_1918_equipment', 'nd_bomber_1922_equipment')
def bomber(a, i):
    if i == 0:
        top_plane(a, 13, 138, CLOTH, 11, (-44, -24, 24, 44), 10, 24, roundel=BLUE)
    elif i == 1:
        top_plane(a, 14, 116, '#b7a678', 10, (-22, 22), 11, 22)
    elif i == 2:
        top_plane(a, 13, 142, '#7f7a86', 12, (-32, 32), 13, 22, True, '#26282b')
    else:
        top_plane(a, 13, 132, '#9aa2a7', 11, (-36, 0, 36), 12, 23, True)


@wide('train_equipment_1', 'train_equipment_2', 'train_equipment_3', 'railway_gun_equipment_1')
def train(a, i):
    a.box(EARTH, 0, 47.5, 144, 2.5)
    a.box(DARK, 0, 46, 144, 1.8)
    if i < 2:
        color = (BLACK, '#4c5458')[i]
        a.box(color, 26, 16, 58, 16, 6)
        a.box(DARK, 18, 32, 84, 4)
        a.box(DARK if i else BRASS, 33, 4, 8, 13, 1)
        a.box(BRASS if i == 0 else color, 52, 10, 10, 8, 4)
        a.box(GREEN if i == 0 else color, 82, 7, 22, 27, 1)
        a.box(PAPER, 87, 12, 11, 9)
        a.box(DARK, 79, 4, 28, 4, 1)
        a.box(WOOD if i else GREEN, 110, 18, 30, 17, 1)
        a.poly(BLACK, (112, 18), (118, 12), (134, 12), (138, 18))
        for x in (30, 118, 132):
            a.disc(STEEL, x, 40, 5.6)
            a.disc(DARK, x, 40, 2)
        for x in (48, 66, 84):
            a.disc(RED if i == 0 else STEEL, x, 37, 8.4)
            a.disc(DARK, x, 37, 3)
        a.line(LIGHT, 2.4, (48, 38), (86, 38))
        a.poly(RED if i == 0 else DARK, (16, 32), (24, 32), (22, 45), (10, 45))
        if i == 0:
            a.disc(BRASS, 26, 24, 4)
    elif i == 2:
        a.poly(OLIVE, (4, 38), (8, 20), (62, 20), (66, 38))
        a.poly(OLIVE, (74, 38), (78, 16), (136, 16), (140, 38))
        a.box(OLIVE, 20, 8, 24, 13, 3)
        a.box(STEEL, 0, 12, 22, 4)
        a.box(OLIVE, 96, 4, 22, 13, 3)
        a.box(DARK, 116, 8, 18, 2.6)
        a.box(DARK, 64, 34, 12, 4)
        for x in (14, 26, 38, 50, 88, 100, 112, 124):
            a.box(BLACK, x, 27, 6, 3)
        for x in (14, 28, 44, 58, 84, 98, 116, 130):
            a.disc(STEEL, x, 41, 5)
            a.disc(DARK, x, 41, 1.8)
    else:
        a.poly(STEEL, (40, 28), (134, 1), (136, 6), (48, 34))
        a.poly(DARK, (30, 26), (62, 18), (68, 28), (38, 36))
        a.poly(OLIVE, (8, 38), (18, 30), (44, 30), (50, 22), (66, 30), (120, 32), (126, 38))
        a.box(DARK, 6, 36, 122, 4)
        for x in (14, 26, 38, 50, 84, 96, 108, 120):
            a.disc(STEEL, x, 42, 4.6)
            a.disc(DARK, x, 42, 1.7)


@wide('support_equipment_1')
def supplies(a, i):
    a.box(WOOD, 14, 24, 40, 24, 1)
    for y in (31, 39):
        a.line(DARK, .8, (15, y), (53, y))
    a.box(DARK, 18, 24, 3, 24)
    a.box(DARK, 47, 24, 3, 24)
    a.box('#5c3d22', 60, 14, 26, 34, 2)
    a.box(BLACK, 63, 8, 20, 5, 2)
    a.box(BLACK, 71, 10, 4, 6)
    a.disc(BRASS, 67, 22, 3.4)
    a.disc(BRASS, 79, 22, 3.4)
    a.box(DARK, 85, 28, 7, 2.5)
    a.spade(106, 25, 42, 18)
    a.line(WOOD, 3, (118, 47), (130, 10))
    a.arc(STEEL, 124, 28, 20, 250, 330, 4)


# ================================================================ methods: infantry
@small('nd_grenades_1915')
def stick_grenade(a, i):
    a.line(WOOD, 6, (12, 54), (38, 24))
    a.poly(DARK, (30, 20), (44, 6), (57, 18), (43, 32))
    a.line(STEEL, 1.4, (35, 19), (45, 29))
    a.line(BRASS, 2, (11, 55), (6, 48))


@small('nd_rifle_grenades_1917')
def rifle_grenade(a, i):
    a.poly(WOOD, (2, 50), (12, 62), (36, 38), (30, 32))
    a.line(STEEL, 4, (22, 42), (42, 22))
    a.poly(DARK, (34, 22), (42, 30), (50, 22), (42, 14))
    a.poly(OLIVE, (42, 14), (50, 22), (61, 11), (60, 4), (53, 3))


@small('nd_platoon_tactics_1920')
def platoon(a, i):
    for x, y in ((32, 20), (14, 32), (50, 32)):
        a.helmet(x, y, 20)
        a.disc(SKIN, x, y + 4, 5)
    a.line(BRASS, 3, (32, 32), (32, 46))
    for sx in (-1, 1):
        a.line(RED, 3.4, (32 + 18 * sx, 44), (32 + 16 * sx, 56), (32 + 6 * sx, 57))
    a.poly(BRASS, (25, 45), (39, 45), (32, 54))


@small('nd_machine_guns_1914', 'nd_machine_guns_1915')
def machine_gun(a, i):
    a.line(DARK, 3, (24, 30), (8, 56))
    a.line(DARK, 3, (28, 30), (30, 58))
    a.line(DARK, 3, (28, 30), (50, 56))
    a.box(STEEL, 8, 18, 22, 13, 1)
    a.box(OLIVE, 28, 19, 27, 9, 4)
    a.box(DARK, 54, 22, 8, 3)
    a.box(WOOD, 3, 20, 5, 9, 1)
    a.line(BRASS, 4, (18, 31), (16, 40), (20, 46))
    if i:
        a.badge('II')


@small('nd_trench_mortars_1916', 'nd_light_mortars_1918')
def mortar(a, i):
    if i == 0:
        a.box(WOOD, 6, 50, 50, 8, 1)
        a.poly(DARK, (14, 36), (30, 28), (50, 50), (14, 50))
        a.poly(STEEL, (18, 34), (32, 8), (48, 16), (36, 42))
        a.disc(BLACK, 40, 12, 9, 5)
        a.disc(RED, 16, 16, 8)
    else:
        a.box(DARK, 6, 53, 24, 6, 1)
        a.line(STEEL, 8, (17, 52), (40, 14))
        a.line(DARK, 2.4, (35, 24), (38, 58))
        a.line(DARK, 2.4, (35, 24), (54, 58))
        a.poly(BRASS, (47, 2), (56, 6), (53, 16), (44, 12))


@small('nd_heavy_mg_1920')
def heavy_mg(a, i):
    a.wheel(26, 48, 11, 10, STEEL)
    a.box(STEEL, 8, 24, 24, 13, 1)
    a.box(DARK, 30, 26, 32, 6)
    a.box(BLACK, 58, 24, 5, 10)
    a.poly(OLIVE, (32, 12), (38, 12), (40, 44), (32, 44))
    for x in (12, 20, 28):
        a.poly(BRASS, (x - 2.5, 20), (x - 2.5, 9), (x, 3), (x + 2.5, 9), (x + 2.5, 20))


@small('nd_trench_raids_1915')
def trench_raid(a, i):
    a.line(WOOD, 5, (10, 56), (44, 18))
    a.disc(DARK, 47, 14, 9)
    for k in range(8):
        t = k * math.pi / 4
        a.poly(LIGHT, (47 + 8 * math.cos(t - .25), 14 + 8 * math.sin(t - .25)), (47 + 14 * math.cos(t), 14 + 14 * math.sin(t)),
               (47 + 8 * math.cos(t + .25), 14 + 8 * math.sin(t + .25)))
    a.poly(LIGHT, (14, 6), (24, 10), (46, 42), (40, 46))
    a.line(DARK, 3, (36, 48), (50, 38))
    a.line(WOOD, 6, (46, 46), (55, 58))


@wide('nd_assault_equipment_1')
def assault_gear(a, i):
    a.box(STEEL, 8, 8, 26, 38, 3)
    a.box(BLACK, 14, 15, 14, 3, 1)
    a.helmet(58, 22, 34)
    a.line(BLACK, 3, (50, 44), (72, 30))
    a.line(BLACK, 3, (50, 32), (72, 42))
    for x in (92, 110, 128):
        a.line(WOOD, 4.5, (x - 6, 44), (x, 22))
        a.box(DARK, x - 5, 8, 12, 15, 2)


@wide('nd_flamethrower_equipment_1')
def flamethrower(a, i):
    a.box(STEEL, 10, 8, 16, 38, 7)
    a.box(DARK, 28, 14, 10, 32, 5)
    a.line(BLACK, 3, (18, 8), (30, 4), (46, 12), (52, 30))
    a.line(STEEL, 4, (48, 30), (92, 22))
    a.poly(FIRE, (90, 24), (102, 8), (108, 15), (122, 4), (124, 14), (140, 14), (130, 24), (138, 34), (118, 33), (106, 38))
    a.poly('#f6d06a', (94, 24), (106, 15), (118, 13), (122, 22), (114, 29), (104, 30))


@wide('nd_gas_equipment_1')
def gas_equipment(a, i):
    a.cloud(GAS, 108, 22, 56)
    for x in (12, 32, 52):
        a.box(STEEL, x, 15, 15, 33, 5)
        a.box(DARK, x + 5, 8, 5, 8)
        a.box(BRASS, x + 2, 5, 11, 3, 1)
        a.box(GAS, x, 28, 15, 4)
    a.line(BLACK, 3, (60, 10), (74, 8), (86, 18))


@small('nd_hunters_1915', 'nd_hunters_1918')
def hunters(a, i):
    a.box(WOOD, 13, 44, 6, 16)
    a.poly(GREEN, (0, 48), (16, 20), (32, 48))
    a.poly(GREEN, (4, 32), (16, 6), (28, 32))
    a.disc(SKIN, 46, 30, 6)
    a.pie(FIELD, 46, 28, 8, 180, 360)
    a.poly(FIELD, (37, 38), (55, 38), (58, 60), (35, 60))
    a.line(WOOD, 3.6, (32, 56), (60, 26))
    if i:
        a.badge('II')


@small('nd_ski_1916')
def skis(a, i):
    a.line(WOOD, 5, (12, 58), (44, 14), (52, 10))
    a.line(WOOD, 5, (52, 58), (20, 14), (12, 10))
    a.line(DARK, 5, (24, 42), (29, 35))
    a.line(DARK, 5, (40, 42), (35, 35))
    for k in range(3):
        t = math.pi * k / 3
        a.line(WHITE, 2, (32 - 9 * math.cos(t), 10 - 9 * math.sin(t)), (32 + 9 * math.cos(t), 10 + 9 * math.sin(t)))


@small('nd_infiltration_1918')
def infiltration(a, i):
    for x in (6, 28, 50):
        a.box(EARTH, x, 26, 9, 12, 2)
    for x, bend in ((21, -1), (43, 1)):
        a.line(BRASS, 4.4, (x, 60), (x, 34), (x + 3 * bend, 20))
        a.poly(BRASS, (x + 3 * bend - 8, 20), (x + 3 * bend + 8, 20), (x + 4 * bend, 6))
    for x in (10, 32, 54):
        a.disc(RED, x, 23, 3.4)


def horse(a, x=0, y=0, color='#6b4326'):
    a.poly(color, (x + 14, y + 60), (x + 18, y + 38), (x + 12, y + 30), (x + 16, y + 18), (x + 30, y + 8), (x + 34, y + 2), (x + 38, y + 9),
           (x + 46, y + 18), (x + 56, y + 32), (x + 52, y + 39), (x + 45, y + 36), (x + 36, y + 32), (x + 40, y + 46), (x + 46, y + 60))
    a.poly(BLACK, (x + 14, y + 40), (x + 9, y + 28), (x + 15, y + 15), (x + 31, y + 6), (x + 22, y + 18), (x + 19, y + 34))
    a.disc(BLACK, x + 39, y + 18, 1.8)
    a.line(BRASS, 1.8, (x + 34, y + 12), (x + 40, y + 31), (x + 53, y + 31))


@small('nd_cavalry_1914', 'nd_cavalry_1920')
def cavalry(a, i):
    if i == 0:
        a.line(LIGHT, 3, (8, 58), (56, 6))
    horse(a, 0, 1)
    if i:
        a.line(LIGHT, 3, (5, 8), (22, 24), (30, 44))
        a.badge('IV')


@small('nd_cavalry_1915')
def dismounted(a, i):
    horse(a, -10, 6, '#7a5232')
    a.disc(SKIN, 50, 26, 6)
    a.pie(FIELD, 50, 25, 8, 180, 360)
    a.poly(FIELD, (42, 34), (58, 34), (61, 62), (40, 62))
    a.line(WOOD, 3.4, (44, 52), (62, 30))


@small('nd_cavalry_1917')
def tachanka(a, i):
    a.poly(WOOD, (6, 32), (54, 32), (58, 22), (62, 24), (56, 42), (10, 42))
    a.wheel(17, 48, 11, 10)
    a.wheel(47, 48, 11, 10)
    a.box(STEEL, 18, 19, 14, 9, 1)
    a.box(OLIVE, 4, 20, 16, 6, 3)
    a.poly(DARK, (22, 27), (29, 27), (33, 33), (18, 33))
    a.disc(SKIN, 42, 16, 5)
    a.poly(FIELD, (36, 21), (48, 21), (49, 33), (34, 33))
    a.pie(FIELD, 42, 14, 6, 180, 360)


@small('nd_mountain_troops_1914', 'nd_mountain_troops_1916', 'nd_mountain_troops_1918')
def mountains(a, i):
    a.mountain(58)
    if i == 0:
        for k in range(8):
            t = math.pi * k / 4
            a.disc(WHITE, 46 + 6 * math.cos(t), 50 + 6 * math.sin(t), 4)
        a.disc(BRASS, 46, 50, 4)
    elif i == 1:
        a.line(BLACK, 1.6, (2, 14), (62, 38))
        a.line(BLACK, 1.6, (34, 27), (34, 34))
        a.box(RED, 27, 34, 14, 11, 2)
        a.badge('II')
    else:
        a.line(WOOD, 4, (10, 58), (32, 22))
        a.arc(LIGHT, 24, 38, 19, 270, 350, 5)
        a.badge('III')


# ================================================================ support
@small('nd_maintenance_1915', 'nd_maintenance_1917')
def maintenance(a, i):
    a.gear(STEEL, 34, 32, 24, 10)
    a.line(LIGHT, 7, (12, 54), (42, 20))
    a.disc(LIGHT, 46, 15, 10)
    a.cut((46, 15), (50, 0), (64, 14))
    if i:
        a.badge('II')


@small('nd_engineers_1914')
def engineers(a, i):
    a.spade(24, 31, 50, -35)
    a.line(WOOD, 4, (16, 58), (44, 14))
    a.poly(STEEL, (30, 8), (56, 6), (62, 22), (50, 16), (38, 14))


@small('nd_engineers_1915')
def barbed_wire(a, i):
    for x in (12, 50):
        a.line(WOOD, 4, (x - 7, 60), (x + 7, 10))
        a.line(WOOD, 4, (x + 7, 60), (x - 7, 10))
    for y in (20, 34, 48):
        a.line(LIGHT, 1.8, (3, y), (20, y + 4), (40, y - 3), (61, y + 2))
        for x in (24, 32, 40):
            a.line(LIGHT, 1.4, (x - 3, y - 4), (x + 3, y + 5))
            a.line(LIGHT, 1.4, (x + 3, y - 4), (x - 3, y + 5))


@small('nd_engineers_1916')
def dugout(a, i):
    a.poly(EARTH, (3, 24), (16, 12), (48, 12), (61, 24), (61, 60), (3, 60))
    a.poly(BLACK, (16, 60), (16, 30), (48, 30), (48, 60))
    for x in (14, 46):
        a.box(WOOD, x, 28, 5, 32)
    a.box(WOOD, 10, 25, 45, 6, 1)
    for k in range(4):
        a.box('#8d7450', 21 + k * 1.5, 54 - k * 7, 23 - k * 3, 4)


@small('nd_engineers_1918')
def pontoon(a, i):
    a.poly(BLUE, (2, 42), (62, 42), (62, 60), (2, 60))
    a.line(LIGHT, 1.4, (6, 54), (16, 52), (26, 55), (38, 52), (58, 55))
    a.box(WOOD, 2, 28, 60, 6)
    for x in range(8, 62, 8):
        a.line(DARK, .9, (x, 28), (x, 34))
    for x in (6, 26, 46):
        a.poly(DARK, (x - 3, 36), (x + 15, 36), (x + 11, 47), (x + 1, 47))
    for x in (6, 32, 57):
        a.line(DARK, 1.8, (x, 28), (x, 16))
    a.line(CLOTH, 1.3, (6, 17), (32, 17), (57, 17))


@small('nd_recon_1914')
def binoculars(a, i):
    for x in (18, 46):
        a.poly(BLACK, (x - 7, 10), (x + 7, 10), (x + 12, 52), (x - 12, 52))
        a.box(BRASS, x - 8, 6, 16, 6, 2)
        a.disc(BLUE, x, 52, 11, 5)
        a.disc(LIGHT, x - 3, 51, 3, 1.6)
    a.box(DARK, 24, 20, 16, 8, 2)
    a.disc(BRASS, 32, 24, 4)


@small('nd_recon_1916')
def balloon(a, i):
    a.disc(CLOTH, 30, 20, 27, 15)
    a.poly(CLOTH, (48, 14), (62, 6), (60, 32), (48, 28))
    a.arc('#a4966f', 30, 20, 20, 200, 340, 1.4)
    for x in (18, 42):
        a.line(DARK, 1, (x, 33), (30, 49))
    a.box(WOOD, 24, 48, 13, 11, 1)
    a.disc(SKIN, 30, 46, 3.4)


@small('nd_recon_1918')
def photo_recon(a, i):
    a.poly(PAPER, (4, 12), (50, 6), (56, 48), (10, 55))
    a.line(EARTH, 2, (10, 24), (18, 21), (20, 28), (30, 24), (32, 31), (52, 26))
    a.line(EARTH, 2, (13, 40), (24, 37), (27, 44), (38, 40), (54, 38))
    a.ring(RED, 34, 18, 5, 1.6)
    a.ring(BRASS, 42, 42, 13, 3.4)
    a.line(WOOD, 5, (51, 51), (60, 61))


@small('nd_hospital_1914')
def tent(a, i):
    a.poly(CLOTH, (3, 56), (12, 24), (32, 8), (52, 24), (61, 56))
    a.poly('#8d7f5b', (26, 56), (32, 34), (38, 56))
    a.disc(WHITE, 32, 24, 9)
    a.cross(32, 24, 6.4)


@small('nd_hospital_1916')
def triage(a, i):
    a.line(WOOD, 3.4, (4, 44), (60, 44))
    a.box(CLOTH, 12, 38, 40, 7, 3)
    a.disc(SKIN, 16, 34, 5)
    a.poly(FIELD, (22, 30), (48, 33), (50, 39), (22, 39))
    a.line(DARK, 2.4, (14, 45), (14, 56))
    a.line(DARK, 2.4, (50, 45), (50, 56))
    a.disc(WHITE, 40, 16, 12)
    a.cross(40, 16, 8)


@small('nd_hospital_1918')
def transfusion(a, i):
    a.box(DARK, 27, 2, 10, 6, 2)
    a.box(WHITE, 18, 7, 28, 33, 6)
    a.box(RED, 20, 18, 24, 20, 5)
    a.line(RED, 2.4, (32, 40), (32, 50), (44, 56), (56, 50))
    a.line(LIGHT, 2, (56, 50), (62, 44))
    a.cross(32, 28, 6, WHITE)


@small('nd_logistics_1915')
def wagon(a, i):
    a.poly(CLOTH, (8, 32), (10, 12), (24, 5), (40, 5), (54, 12), (56, 32))
    for x in (22, 40):
        a.line('#9d8f69', 1.3, (x, 7), (x, 32))
    a.box(WOOD, 6, 32, 52, 10)
    a.wheel(17, 47, 11, 10)
    a.wheel(47, 47, 11, 10)


@small('nd_logistics_1916')
def light_railway(a, i):
    a.poly(EARTH, (2, 62), (22, 38), (42, 38), (62, 62))
    for k in range(4):
        w = 13 + k * 6
        a.box(WOOD, 32 - w, 41 + k * 5.6, 2 * w, 2.6)
    a.line(LIGHT, 2, (27, 38), (14, 62))
    a.line(LIGHT, 2, (37, 38), (50, 62))
    a.poly(DARK, (14, 20), (50, 20), (44, 36), (20, 36))
    for x in (21, 32, 43):
        a.shell(x, 22, 7, 17)
    a.box(BLACK, 22, 36, 20, 4, 1)


@small('nd_logistics_1918')
def convoy(a, i):
    for x, y, k in ((30, 8, .6), (6, 24, 1)):
        a.box(CLOTH, x + 16 * k, y, 34 * k, 18 * k, 3)
        a.box(OLIVE, x, y + 7 * k, 17 * k, 14 * k, 2)
        a.box(PAPER, x + 4 * k, y + 9 * k, 8 * k, 5 * k)
        a.box(DARK, x, y + 19 * k, 51 * k, 4 * k)
        for w in (9, 41):
            a.disc(BLACK, x + w * k, y + 25 * k, 6.5 * k)
            a.disc(LIGHT, x + w * k, y + 25 * k, 3 * k)


@small('nd_signals_1915')
def field_phone(a, i):
    a.box(WOOD, 8, 24, 48, 34, 3)
    a.box('#6d4524', 12, 29, 40, 25, 2)
    a.disc(BRASS, 24, 41, 7)
    a.disc(BRASS, 41, 41, 7)
    a.line(BLACK, 6, (14, 14), (50, 14))
    a.poly(BLACK, (6, 10), (18, 10), (17, 22), (7, 22))
    a.poly(BLACK, (46, 10), (58, 10), (57, 22), (47, 22))
    a.line(STEEL, 3, (56, 46), (62, 46), (62, 38))


@small('nd_signals_1917', 'nd_signals_1920')
def field_radio(a, i):
    a.line(DARK, 2.6, (32, 40), (32, 6))
    for r in (9, 16):
        a.arc(BRASS, 32, 12, r, -50, 50, 2.4)
        a.arc(BRASS, 32, 12, r, 130, 230, 2.4)
    a.box((WOOD, OLIVE)[i], 10, 34, 44, 26, 3)
    a.disc(LIGHT, 21, 44, 5)
    a.disc(LIGHT, 36, 44, 5)
    a.line(BLACK, 1.2, (21, 44), (24, 41))
    a.line(BLACK, 1.2, (36, 44), (33, 41))
    a.box(BLACK, 15, 52, 26, 4, 1)
    if i:
        a.badge('III')
    else:
        a.badge('II')


@small('nd_police_1915', 'nd_police_1917')
def gorget(a, i):
    a.arc(LIGHT, 32, 16, 24, 170, 370, 2)
    a.poly(LIGHT, (6, 20), (16, 22), (24, 30), (40, 30), (48, 22), (58, 20), (54, 44), (32, 60), (10, 44))
    a.poly(DARK, (12, 27), (22, 34), (42, 34), (52, 27), (49, 41), (32, 54), (15, 41))
    a.burst(32, 42, 8, 6, BRASS, BRASS)
    if i:
        a.badge('II')


# ================================================================ artillery and chemistry
@small('nd_shells_1915')
def shells(a, i):
    a.shell(17, 60, 17, 46)
    a.shell(47, 60, 17, 46)
    a.shell(32, 60, 21, 56, '#8f8a5c')


@small('nd_creeping_barrage_1917')
def barrage(a, i):
    a.box(EARTH, 2, 48, 60, 12, 2)
    for x, r in ((12, 9), (31, 12), (51, 15)):
        a.burst(x, 46 - r * .6, r)
    for x in (12, 26, 40):
        a.poly(BRASS, (x, 51), (x + 8, 54.5), (x, 58))


@small('nd_sound_ranging_1920')
def sound_ranging(a, i):
    a.poly(BRASS, (8, 6), (34, 24), (30, 32), (4, 34))
    a.disc(DARK, 7, 20, 5, 14)
    a.line(BLACK, 3, (32, 28), (42, 40))
    a.box(WOOD, 28, 38, 32, 22, 2)
    a.box(PAPER, 31, 41, 26, 16)
    a.line(RED, 1.6, (32, 49), (38, 49), (40, 43), (43, 55), (46, 45), (48, 49), (56, 49))


@small('nd_heavy_howitzers_1914')
def howitzer(a, i):
    a.poly(OLIVE, (26, 34), (34, 40), (8, 58), (2, 54))
    a.poly(DARK, (18, 34), (28, 24), (36, 34), (26, 42))
    a.poly(STEEL, (26, 26), (47, 5), (56, 13), (35, 36))
    a.wheel(36, 45, 15, 12)


@small('nd_siege_mortars_1915')
def siege_mortar(a, i):
    a.box(DARK, 4, 50, 56, 10, 2)
    a.poly(OLIVE, (12, 50), (20, 32), (44, 32), (52, 50))
    a.poly(STEEL, (18, 34), (28, 4), (50, 10), (42, 40))
    a.disc(BLACK, 39, 7, 11, 4.5)
    a.disc(BRASS, 31, 38, 5)


@small('nd_drumfire_1916')
def drumfire(a, i):
    for x, y in ((14, 18), (48, 16), (31, 10)):
        a.burst(x, y, 12)
    for x in (4, 24, 44):
        a.poly(STEEL, (x, 44), (x + 13, 28), (x + 17, 31), (x + 8, 47))
        a.wheel(x + 8, 51, 8, 8)


@small('nd_surprise_fire_1918')
def surprise_fire(a, i):
    a.disc(BRASS, 28, 34, 25)
    a.box(BRASS, 24, 3, 8, 7, 1)
    a.disc(PAPER, 28, 34, 20)
    a.pie(RED, 28, 34, 18, -90, 0)
    for k in range(12):
        t = math.pi * k / 6
        a.line(DARK, 1.4, (28 + 16 * math.cos(t), 34 + 16 * math.sin(t)), (28 + 18.5 * math.cos(t), 34 + 18.5 * math.sin(t)))
    a.line(BLACK, 2.4, (28, 20), (28, 34), (38, 34))
    a.burst(50, 50, 13)


@small('nd_searchlights_1918')
def searchlight(a, i):
    a.poly('#e9dfa0', (30, 34), (40, 1), (63, 8), (42, 40))
    a.poly(DARK, (14, 38), (30, 26), (44, 42), (28, 54))
    a.disc(WHITE, 36, 34, 6, 10)
    a.box(OLIVE, 14, 50, 26, 5, 1)
    a.disc(BLACK, 18, 57, 5)
    a.disc(BLACK, 36, 57, 5)


@small('nd_gas_1916', 'nd_gas_1917')
def gas_shell(a, i):
    a.cloud((GAS, '#c99a2e')[i], 34, 22, 56)
    a.shell(32, 61, 20, 48, '#67707a', GAS)
    if i == 0:
        a.cross(32, 41, 6, '#4f8a4a')
    else:
        for t in (45, 135):
            c, s = 7 * math.cos(math.radians(t)), 7 * math.sin(math.radians(t))
            a.line('#e8c23c', 3.2, (32 - c, 41 - s), (32 + c, 41 + s))


@small('nd_masks_1915')
def gauze(a, i):
    a.disc(SKIN, 32, 30, 20, 26)
    a.pie(FIELD, 32, 24, 23, 180, 360)
    a.box(FIELD, 7, 21, 50, 5, 2)
    a.disc(BLACK, 24, 31, 2.4)
    a.disc(BLACK, 40, 31, 2.4)
    a.box(WHITE, 15, 36, 34, 17, 5)
    a.line(LIGHT, 1.2, (18, 42), (46, 42))
    a.line(LIGHT, 1.2, (18, 47), (46, 47))


@small('nd_masks_1916', 'nd_masks_1917')
def gas_mask(a, i):
    a.disc((CLOTH, OLIVE)[i], 30, 26, 21, 24)
    for x in (21, 39):
        a.disc(DARK, x, 24, 8)
        a.disc(BLUE, x, 24, 5.6)
        a.disc(WHITE, x - 1.6, 22, 1.6)
    if i == 0:
        a.box(STEEL, 20, 42, 20, 19, 2)
        a.line(DARK, 1.2, (21, 48), (39, 48))
    else:
        a.disc(DARK, 30, 42, 6)
        a.line(DARK, 6, (30, 44), (30, 54), (44, 54))
        a.box(STEEL, 43, 40, 18, 21, 3)
        a.line(DARK, 1.2, (45, 46), (60, 46))


# ================================================================ motors and armour
@small('nd_truck_columns_1916')
def road_column(a, i):
    a.poly('#8b8069', (2, 62), (30, 6), (36, 6), (62, 62))
    a.line(WHITE, 1.4, (32, 12), (32, 58))
    for x, y, k in ((29, 10, .35), (22, 22, .55), (34, 38, .9)):
        a.box(CLOTH, x, y, 20 * k, 11 * k, 2)
        a.box(OLIVE, x + 1 * k, y + 9 * k, 18 * k, 9 * k, 1)
        a.box(BLACK, x + 1 * k, y + 16 * k, 4 * k, 6 * k)
        a.box(BLACK, x + 15 * k, y + 16 * k, 4 * k, 6 * k)


@small('nd_tank_tactics_1917')
def tank_mass(a, i):
    for x, y, k in ((18, 4, .62), (2, 22, .8), (22, 38, .8)):
        p = lambda px, py: (x + px * k, y + py * k)
        a.poly(DARK, p(0, 14), p(14, 0), p(42, 0), p(50, 7), p(50, 14), p(39, 27), p(10, 27))
        a.poly(OLIVE, p(5, 14), p(16, 4), p(40, 4), p(45, 9), p(45, 13), p(36, 23), p(13, 23))
        a.box(OLIVE, *p(18, -3), 11 * k, 5 * k)
        a.line(STEEL, 2.4 * k, p(6, 14), p(26, 14))


@small('nd_anti_tank_1917')
def ap_bullet(a, i):
    a.poly(BRASS, (8, 48), (18, 58), (40, 36), (30, 26))
    a.poly(STEEL, (30, 26), (40, 36), (56, 20), (59, 7), (46, 10))
    a.poly(LIGHT, (37, 25), (41, 29), (52, 17), (54, 12), (49, 14))
    a.line(DARK, 3, (5, 51), (15, 61))


@small('nd_anti_tank_1918')
def at_rifle(a, i):
    a.poly(WOOD, (2, 46), (10, 58), (30, 40), (44, 32), (38, 25), (24, 32))
    a.line(STEEL, 4, (24, 36), (60, 8))
    a.line(DARK, 2.4, (45, 21), (40, 48))
    a.line(DARK, 2.4, (45, 21), (58, 44))
    a.line(LIGHT, 2.4, (28, 34), (34, 42))
    a.box(DARK, 22, 41, 5, 10)


# ================================================================ air
@small('nd_synchroniser_1915')
def synchroniser(a, i):
    a.box(DARK, 3, 14, 34, 7, 2)
    a.box(STEEL, 34, 15.5, 10, 4)
    a.line(FIRE, 2.2, (48, 17.5), (62, 17.5))
    a.poly(WOOD, (34, 42), (40, 42), (45, 62), (36, 63))
    a.poly(WOOD, (37, 41), (42, 37), (62, 30), (63, 37))
    a.poly(WOOD, (36, 38), (32, 43), (13, 37), (15, 30))
    a.disc(STEEL, 38, 40, 7)
    a.disc(BRASS, 38, 40, 3)


@small('nd_aero_engines_1916')
def rotary_engine(a, i):
    for k in range(7):
        t = 2 * math.pi * k / 7 - 1.57
        c, s = math.cos(t), math.sin(t)
        a.line(STEEL, 10, (32 + 12 * c, 32 + 12 * s), (32 + 23 * c, 32 + 23 * s))
        for r in (15, 19, 23):
            a.line(DARK, 1.3, (32 + r * c - 5 * s, 32 + r * s + 5 * c), (32 + r * c + 5 * s, 32 + r * s - 5 * c))
    a.disc(DARK, 32, 32, 11)
    a.disc(BRASS, 32, 32, 6)


def mini_plane(a, x, y, k, color):
    p = lambda px, py: (x + px * k, y + py * k)
    a.poly(color, p(-12, -2), p(12, -2), p(12, 3), p(-12, 3))
    a.poly(color, p(-2, -7), p(2, -7), p(1.2, 13), p(-1.2, 13))
    a.poly(color, p(-5, 10), p(5, 10), p(4, 13), p(-4, 13))
    a.line(WOOD, 1.2 * k, p(-4, -7), p(4, -7))


@small('nd_formation_flying_1917')
def formation(a, i):
    mini_plane(a, 32, 14, 1.15, RED)
    for x, y in ((15, 29), (49, 29)):
        mini_plane(a, x, y, 1.05, CLOTH)
    mini_plane(a, 32, 46, 1, CLOTH)


@small('nd_metal_airframe_1920')
def corrugated(a, i):
    a.poly('#98a1a6', (4, 40), (50, 6), (61, 18), (16, 56))
    for k in range(7):
        a.line(DARK, 1, (9 + k * 7, 36.5 - k * 5.1), (21 + k * 7, 51 - k * 5.6))
    a.line(WOOD, 5, (6, 58), (30, 58))
    for k in range(4):
        a.disc(LIGHT, 22 + k * 11, 48 - k * 9.2, 1.4)


# ================================================================ science and fortification
@small('nd_telegraph_1914')
def telegraph(a, i):
    a.box(WOOD, 5, 44, 54, 13, 2)
    a.line(BRASS, 5, (12, 30), (50, 27))
    a.box(BRASS, 26, 27, 8, 18, 1)
    a.disc(BLACK, 51, 23, 8, 4)
    a.box(BRASS, 49, 26, 4, 8)
    a.box(DARK, 46, 40, 10, 5, 1)
    a.line(PAPER, 5, (6, 12), (58, 12))
    for x, w in ((10, 2), (17, 8), (30, 2), (37, 8), (50, 2)):
        a.box(BLACK, x, 11, w, 2)


@small('nd_radio_intercept_1915')
def headphones(a, i):
    a.arc(DARK, 32, 30, 23, 180, 360, 5)
    a.box(BLACK, 4, 27, 13, 21, 5)
    a.box(BLACK, 47, 27, 13, 21, 5)
    a.box(PAPER, 20, 36, 24, 24, 1)
    for y in (42, 47, 52):
        a.line(RED if y == 47 else DARK, 1.6, (24, y), (40, y))


@small('nd_vacuum_tubes_1917')
def tube(a, i):
    a.disc('#a9bcc4', 32, 23, 18, 20)
    a.box('#a9bcc4', 22, 30, 20, 15, 3)
    a.box(DARK, 27, 14, 10, 16, 1)
    a.line(FIRE, 2, (24, 34), (24, 15), (28, 10), (36, 10), (40, 15), (40, 34))
    a.box(BRASS, 20, 43, 24, 10, 2)
    for x in (24, 30, 36, 40):
        a.box(DARK, x - 1, 53, 2, 8)
    a.disc(WHITE, 23, 14, 3, 5)


@small('nd_radio_network_1920')
def radio_mast(a, i):
    a.line(DARK, 3, (20, 60), (32, 14), (44, 60))
    for y, w in ((50, 9.4), (40, 6.8), (30, 4.2)):
        a.line(DARK, 1.8, (32 - w, y), (32 + w, y))
        a.line(DARK, 1.2, (32 - w, y), (32 + w * .7, y - 10))
    a.disc(RED, 32, 12, 4)
    for r in (12, 20, 28):
        a.arc(BRASS, 32, 12, r, -35, 35, 2.6)
        a.arc(BRASS, 32, 12, r, 145, 215, 2.6)


@small('nd_fortresses_1914')
def fortress(a, i):
    points = []
    for k in range(16):  # eight bastions around a gun turret
        t = math.pi * k / 8 + .39
        r = 30 if k % 2 == 0 else 21
        points.append((32 + r * math.cos(t), 34 + r * math.sin(t)))
    a.poly('#a3573d', *points)
    a.poly(GREEN, *[(32 + (x - 32) * .68, 34 + (y - 34) * .68) for x, y in points])
    a.disc('#9c988c', 32, 34, 8)
    a.disc(DARK, 32, 34, 4)


@small('nd_trench_lines_1915')
def trenches(a, i):
    a.box(GREEN, 2, 4, 60, 56, 3)
    for y in (16, 42):
        points = [(2 + k * 10, y + (6 if k % 2 else 0)) for k in range(7)]
        a.line(EARTH, 7, *points)
        a.line(BLACK, 3, *points)
    a.line(EARTH, 5, (24, 20), (28, 30), (22, 42))
    a.line(BLACK, 2, (24, 20), (28, 30), (22, 42))
    for x in range(6, 62, 7):
        a.line(LIGHT, 1, (x - 2, 7), (x + 2, 11))
        a.line(LIGHT, 1, (x + 2, 7), (x - 2, 11))


@small('nd_pillboxes_1916')
def pillbox(a, i):
    a.poly('#9c988c', (6, 52), (10, 24), (18, 16), (46, 16), (54, 24), (58, 52))
    a.poly('#b9b5a9', (10, 24), (18, 16), (46, 16), (54, 24))
    a.box(BLACK, 18, 31, 28, 7, 1)
    a.box(STEEL, 30, 33, 14, 3)
    a.poly(EARTH, (0, 60), (6, 50), (58, 50), (64, 60))


@small('nd_defence_in_depth_1917')
def depth(a, i):
    for y, n, color in ((12, 5, LIGHT), (28, 3, BRASS), (46, 2, RED)):
        for k in range(n):
            x = 32 + (k - (n - 1) / 2) * (54 / n)
            a.box(color, x - 4.5, y - 4.5, 9, 9, 2)
    a.line(DARK, 1.6, (4, 20), (60, 20))
    a.line(DARK, 1.6, (4, 37), (60, 37))
    a.line(RED, 3, (32, 60), (32, 48))
    a.poly(RED, (25, 50), (39, 50), (32, 39))


@small('nd_fortified_regions_1920')
def fortified_region(a, i):
    a.poly(PAPER, (3, 10), (22, 5), (42, 11), (61, 5), (61, 54), (42, 60), (22, 54), (3, 59))
    a.line(BLUE, 3, (8, 14), (20, 26), (16, 38), (30, 50), (34, 57))
    for x, y in ((27, 14), (32, 25), (30, 35), (43, 44), (48, 53)):
        a.pie(RED, x, y + 3, 5.4, 180, 360)
        a.box(BLACK, x - 5, y + 2, 10, 2)


@small('nd_war_science_1914', 'nd_war_science_1920')
def staff_books(a, i):
    a.box((RED, BLUE)[i], 6, 44, 48, 13, 2)
    a.box(PAPER, 9, 47, 46, 7)
    a.box(GREEN, 10, 32, 44, 12, 2)
    a.box(PAPER, 13, 35, 42, 6)
    a.line(BRASS, 3, (32, 5), (20, 31))
    a.line(BRASS, 3, (32, 5), (44, 31))
    a.disc(BRASS, 32, 6, 4)
    a.line(BRASS, 2, (25, 20), (39, 20))
    if i:
        a.badge('IV')


@small('nd_war_science_1915')
def flask(a, i):
    a.poly('#b7c7cc', (26, 6), (38, 6), (38, 24), (56, 54), (52, 60), (12, 60), (8, 54), (26, 24))
    a.poly('#6f9a57', (20, 36), (44, 36), (54, 54), (51, 58), (13, 58), (10, 54))
    a.box(LIGHT, 23, 3, 18, 5, 2)
    for x, y, r in ((26, 46, 3), (36, 42, 2.4), (38, 51, 3.4)):
        a.disc('#b9d49a', x, y, r)


@small('nd_war_science_1917')
def laboratory(a, i):
    a.box(DARK, 10, 54, 42, 6, 2)
    a.arc(DARK, 30, 36, 21, -80, 80, 6)
    a.line(BRASS, 9, (21, 12), (33, 36))
    a.line(DARK, 5, (18, 6), (21, 12))
    a.box(DARK, 18, 43, 26, 4, 1)
    a.disc(STEEL, 47, 32, 5)


# ================================================================ industry
@small('nd_machine_tools_1914')
def lathe(a, i):
    a.box(DARK, 4, 42, 56, 8, 1)
    a.poly(DARK, (8, 50), (18, 50), (20, 60), (6, 60))
    a.poly(DARK, (46, 50), (56, 50), (58, 60), (44, 60))
    a.box(GREEN, 4, 18, 17, 24, 2)
    a.disc(STEEL, 21, 30, 4, 9)
    a.box(LIGHT, 23, 26, 22, 8)
    a.box(GREEN, 47, 24, 11, 18, 2)
    a.poly(BRASS, (45, 27), (49, 25), (49, 35), (45, 33))
    a.poly(STEEL, (32, 36), (38, 36), (38, 42), (32, 42))
    a.wheel(12, 12, 8, 6, STEEL)


@small('nd_shell_lines_1915')
def shell_line(a, i):
    a.box(DARK, 2, 46, 60, 7, 3)
    for x in (9, 24, 40, 55):
        a.disc(STEEL, x, 55, 5)
    for x in (11, 32, 53):
        a.shell(x, 46, 13, 36)


@small('nd_standard_parts_1916')
def parts(a, i):
    a.gear(STEEL, 21, 22, 18, 9)
    a.gear(BRASS, 45, 42, 16, 9)
    a.poly(LIGHT, (6, 44), (15, 40), (24, 44), (24, 54), (15, 59), (6, 54))
    a.disc(DARK, 15, 49, 4.6)


@small('nd_electric_drive_1918')
def electric_motor(a, i):
    a.box(DARK, 8, 52, 46, 7, 1)
    a.box(GREEN, 8, 22, 38, 32, 9)
    for x in range(15, 44, 6):
        a.line(DARK, 1.6, (x, 25), (x, 51))
    a.box(STEEL, 46, 35, 14, 6)
    a.poly('#f2c63c', (30, 2), (18, 32), (28, 32), (22, 54), (43, 24), (32, 24), (39, 2))


@small('nd_conveyor_1920')
def conveyor(a, i):
    a.box(DARK, 2, 44, 60, 10, 5)
    for x in (9, 24, 40, 55):
        a.disc(LIGHT, x, 49, 3.4)
    a.box(OLIVE, 6, 30, 22, 10, 2)
    a.box(OLIVE, 12, 21, 11, 11, 2)
    for x in (11, 23):
        a.disc(BLACK, x, 40, 4)
    a.box(OLIVE, 38, 31, 22, 7, 2)
    a.disc(BLACK, 43, 40, 4)
    a.disc(BLACK, 55, 40, 4)
    a.line(STEEL, 3, (49, 3), (49, 17))
    a.poly(BRASS, (42, 17), (56, 17), (58, 26), (52, 22), (46, 22), (40, 26))


def factory(a, chimneys, color='#a3573d'):
    for k in range(chimneys):
        x = 44 + k * 9 - (chimneys - 1) * 6
        a.poly('#8a4a35', (x, 34), (x + 1, 12), (x + 6, 12), (x + 7, 34))
        a.cloud('#8b8c8c', x + 4, 8, 11)
    a.poly(color, (4, 60), (4, 34), (17, 25), (17, 34), (30, 25), (30, 34), (60, 34), (60, 60))
    for x in (9, 20, 31, 42, 52):
        a.box('#f0d27a', x, 42, 5.4, 7)
    a.box(DARK, 26, 51, 10, 9)


@small('nd_war_industry_1915', 'nd_war_industry_1916', 'nd_war_industry_1918', 'nd_war_industry_1922')
def war_industry(a, i):
    factory(a, 1 + min(i, 2), ('#a3573d', '#9a5a44', '#8a6a58', '#7f8488')[i])
    if i:
        a.badge(('II', 'III', 'IV')[i - 1])


@small('nd_women_workers_1915')
def women_workers(a, i):
    a.disc('#6b3f22', 32, 25, 15, 16)
    a.disc(SKIN, 32, 28, 11, 13)
    a.pie(RED, 32, 21, 16, 180, 360)
    a.poly(RED, (46, 18), (56, 14), (55, 25), (46, 23))
    a.poly(BLUE, (8, 62), (14, 46), (26, 42), (38, 42), (50, 46), (56, 62))
    a.poly(PAPER, (24, 44), (32, 52), (40, 44), (40, 62), (24, 62))


@small('nd_labour_service_1917')
def labour_service(a, i):
    a.poly(PAPER, (12, 4), (46, 4), (54, 12), (54, 52), (12, 52))
    for y in (16, 22, 28):
        a.line(DARK, 1.6, (18, y), (47, y))
    a.disc(RED, 42, 41, 7)
    a.line(WOOD, 4, (8, 60), (34, 34))
    a.poly(STEEL, (27, 25), (42, 40), (36, 46), (21, 31))


@small('nd_construction_1914')
def concrete(a, i):
    a.poly('#a8a499', (4, 34), (20, 20), (60, 20), (60, 44), (44, 58), (4, 58))
    a.poly('#8b887e', (44, 34), (60, 20), (60, 44), (44, 58))
    for x in (12, 23, 34):
        a.line(EARTH, 2.8, (x, 34), (x, 8))
    a.line(EARTH, 2, (10, 14), (38, 14))


@small('nd_construction_1916')
def road_works(a, i):
    a.box(EARTH, 2, 52, 60, 8, 2)
    a.spade(19, 28, 46, 18)
    a.line(WOOD, 4, (54, 54), (38, 16))
    a.arc(STEEL, 41, 30, 17, 215, 320, 6)
    a.badge('II')


@small('nd_construction_1920')
def crane(a, i):
    a.box(DARK, 4, 54, 34, 6, 3)
    a.box(BRASS, 8, 36, 26, 18, 2)
    a.box(PAPER, 24, 40, 7, 7)
    a.line(DARK, 3.4, (24, 38), (52, 6))
    a.line(DARK, 1.6, (12, 36), (30, 18), (52, 6))
    a.line(BLACK, 1.4, (52, 6), (52, 32))
    a.box('#a8a499', 43, 32, 18, 11, 1)


@small('nd_mining_1914')
def jackhammer(a, i):
    a.poly('#4c4740', (2, 62), (12, 48), (30, 52), (46, 44), (62, 62))
    a.line(DARK, 4, (18, 8), (40, 8))
    a.box(STEEL, 22, 8, 14, 26, 3)
    a.box(DARK, 25, 33, 8, 7)
    a.poly(LIGHT, (27, 40), (31, 40), (30, 56), (28, 56))
    a.line(BLACK, 3, (36, 14), (50, 16), (54, 30), (62, 32))


@small('nd_mining_1916')
def substitutes(a, i):
    a.box(STEEL, 6, 20, 22, 38, 3)
    for y in (30, 46):
        a.line(DARK, 1.8, (6, y), (28, y))
    a.box(CLOTH, 34, 30, 25, 28, 6)
    a.line(EARTH, 2, (40, 31), (53, 31))
    a.arc(BRASS, 34, 18, 13, 190, 330, 3.4)
    a.poly(BRASS, (40, 14), (54, 12), (49, 25))
    a.box(BLACK, 40, 42, 13, 3)


@small('nd_mining_1918')
def coal_cutter(a, i):
    a.poly(BLACK, (36, 4), (62, 2), (62, 60), (38, 60), (33, 40), (40, 24))
    a.box(BRASS, 4, 34, 26, 18, 3)
    a.box(DARK, 2, 52, 30, 7, 3)
    a.line(STEEL, 6, (28, 42), (46, 30))
    a.gear(LIGHT, 47, 29, 11, 9)


@small('nd_mining_1922')
def excavator(a, i):
    a.box(DARK, 4, 52, 32, 8, 4)
    a.box(RED, 6, 28, 26, 24, 2)
    a.box(PAPER, 22, 32, 7, 8)
    a.box(DARK, 9, 18, 5, 11)
    a.line(STEEL, 4, (28, 40), (50, 10))
    a.line(DARK, 3, (38, 26), (54, 38))
    a.poly(DARK, (46, 34), (62, 32), (60, 46), (50, 48))


@small('nd_fuel_depots_1915')
def fuel_tank(a, i):
    a.box(LIGHT, 6, 22, 38, 38)
    a.disc(LIGHT, 25, 60, 19, 3)
    a.disc(WHITE, 25, 22, 19, 6)
    a.line(STEEL, 1.2, (6, 40), (44, 40))
    a.line(DARK, 1.4, (36, 24), (36, 60))
    a.line(DARK, 1.4, (40, 24), (40, 60))
    a.disc(BLACK, 54, 50, 7, 8)
    a.poly(BLACK, (47.5, 47), (54, 32), (60.5, 47))


@small('nd_refining_1917')
def refinery(a, i):
    a.box(STEEL, 8, 14, 13, 46, 5)
    a.box(STEEL, 27, 5, 13, 55, 5)
    for y in (22, 34, 46):
        a.line(DARK, 1.4, (8, y), (21, y))
        a.line(DARK, 1.4, (27, y - 6), (40, y - 6))
    a.line(BRASS, 3, (21, 28), (27, 28))
    a.line(BRASS, 3, (40, 14), (52, 14), (52, 40))
    a.disc(BLACK, 52, 52, 8, 9)
    a.poly(BLACK, (44.6, 49), (52, 34), (59.4, 49))


# ================================================================ output
FOLDER = 'gfx/interface/technologies/nd'


def render(key):
    width, height, draw, index = ICONS[key]
    art = Art(width, height)
    draw(art, index)
    return art.finish()


def save(mod):
    """Write every icon, return (sprite, file) pairs."""
    os.makedirs(os.path.join(mod, FOLDER), exist_ok=True)
    used = {(v['equipment'] or [k])[0] for k, v in T.items()}
    assert used | set(EQUIPMENT) | set(BASE_NAMES) == set(ICONS), (used | set(EQUIPMENT) | set(BASE_NAMES)) ^ set(ICONS)
    sprites = []
    for key in ICONS:
        path = f'{FOLDER}/{key}.dds'
        render(key).save(os.path.join(mod, path))
        sprites.append((f'GFX_{key}_medium', path))
        if key in BASE_NAMES:  # the base game has national pictures of later models under these names
            sprites += [(f'GFX_{tag}_{key}_medium', path) for tag in START]
    for key, v in T.items():
        if v['equipment']:
            sprites.append((f'GFX_{key}_medium', f'{FOLDER}/{v["equipment"][0]}.dds'))
    column = Image.new('RGBA', (32, 32), (196, 178, 128, 22))
    ImageDraw.Draw(column).rectangle((0, 0, 31, 31), outline=(196, 178, 128, 46))
    os.makedirs(os.path.join(mod, 'gfx/interface/techtree'), exist_ok=True)
    column.save(os.path.join(mod, 'gfx/interface/techtree/nd_column.dds'))
    return sprites


def sheet(path, zoom=1):
    """Contact sheet for looking at the icons."""
    small_ones = [k for k in ICONS if ICONS[k][0] == 64]
    wide_ones = [k for k in ICONS if ICONS[k][0] == 144]
    rows = -(-len(small_ones) // 16)
    image = Image.new('RGB', (16 * 72 + 8, rows * 72 + -(-len(wide_ones) // 7) * 62 + 16), '#4a4d46')
    for n, k in enumerate(wide_ones):
        icon = render(k)
        image.paste(icon, (8 + n % 7 * 162, 8 + n // 7 * 62), icon)
    top = 16 + -(-len(wide_ones) // 7) * 62
    for n, k in enumerate(small_ones):
        icon = render(k)
        image.paste(icon, (8 + n % 16 * 72, top + n // 16 * 72), icon)
    image.resize((image.width * zoom, image.height * zoom), Image.LANCZOS).save(path)


if __name__ == '__main__':
    out = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'build')
    os.makedirs(out, exist_ok=True)
    sheet(os.path.join(out, 'tech_icons.png'))

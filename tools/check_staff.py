"""Checks the General Staff window: names used in one file must exist in the others.

python tools/check_staff.py [mod folder]
"""
import os
import re
import sys

import staff

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/november_dawn'
FILES = {name: f'{MOD}/{path}' for name, path in dict(
    ideas='common/ideas/nd_staff_ideas.txt', effects='common/scripted_effects/nd_staff_effects.txt',
    script='common/scripted_guis/nd_staff_scripted_gui.txt', texts='common/scripted_localisation/nd_staff_scripted_loc.txt',
    gui='interface/nd_staff.gui', gfx='interface/nd_staff.gfx', loc='localisation/russian/nd_staff_l_russian.yml',
    decisions='common/decisions/nd_staff_decisions.txt').items()}
T = {name: open(path, encoding='utf-8-sig').read() for name, path in FILES.items()}
sprites = T['gfx'] + open(f'{MOD}/interface/nd_sprites.gfx', encoding='utf-8').read()
errors = []


def need(ok, text):
    if not ok:
        errors.append(text)


for name, text in T.items():
    if name != 'loc':
        need(text.count('{') == text.count('}'), f'{name}: braces')
ideas = set(re.findall(r'^\t\t(ND_staff_\w+) = \{', T['ideas'], re.M))
need(len(ideas) == sum(len(p[3]) for p in staff.POSTS), 'ideas: count')
for name in ('effects', 'script', 'texts'):
    used = set(re.findall(r'(?:has_idea|add_ideas|remove_ideas) = (\w+)', T[name]))
    need(used <= ideas, f'{name}: unknown ideas {used - ideas}')
calls = set(re.findall(r'(nd_staff_clear_\w+) = yes', T['script']))
need(calls == set(re.findall(r'^(nd_staff_clear_\w+) = ', T['effects'], re.M)), 'clear effects')
elements = set(re.findall(r'name = "(\w+)"', T['gui']))
windows = set(re.findall(r'window_name = "(\w+)"', T['script']))
need(windows <= elements, f'windows {windows - elements}')
for section in ('effects', 'triggers', 'properties'):
    for body in re.findall(rf'^\t\t{section} = \{{\n(.*?)^\t\t\}}', T['script'], re.M | re.S):
        for key in re.findall(r'^\t\t\t(\w+) = \{', body, re.M):
            need(re.sub(r'_(click_enabled|click|visible)$', '', key) in elements, f'{section}: no element {key}')
defined = set(re.findall(r'name = (\w+)', T['texts']))
keys = set(re.findall(r'^ (\w+): ', T['loc'], re.M))
for name in ('script', 'gui', 'loc'):
    used = set(re.findall(r'\[(\w+)\]', T[name]))
    need(used <= defined, f'{name}: undefined {used - defined}')
for key in re.findall(r'localization_key = (\w+)', T['texts']):
    need(key in keys or f'"{key}"' in sprites, f'texts: no text or sprite {key}')
for key in re.findall(r'(?:text|buttonText|pdx_tooltip) = "(ND_\w+)"', T['gui']):
    need(key in keys, f'gui: no text {key}')
for sprite in re.findall(r'"(GFX_nd_\w+)"', T['gui']):
    need(f'"{sprite}"' in sprites, f'gui: no sprite {sprite}')
for path in re.findall(r'texturefile = "([^"]+)"', T['gfx']):
    need(os.path.isfile(f'{MOD}/{path}'), f'no file {path}')
setup = open(f'{MOD}/common/scripted_effects/nd_1914_effects.txt', encoding='utf-8').read()
need('nd_staff_setup = yes' in setup, 'setup is not called')
faces = sum(staff.photo(k) != staff.portraits.PLACEHOLDER for p in staff.POSTS for k, *_ in p[3])
print(len(staff.POSTS), 'posts,', len(ideas), 'officers,', faces, 'portraits')
print('\n'.join(errors) or 'OK')
sys.exit(bool(errors))

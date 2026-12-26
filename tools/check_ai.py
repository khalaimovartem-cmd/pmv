"""Checks the AI scripts written by tools/ai.py. Pass -v to see the calendar of every country."""
import datetime
import os
import re
import sys
from pathlib import Path

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ai

args = [a for a in sys.argv[1:] if a != '-v']
R = Path(args[0]) if args else Path(__file__).resolve().parents[1] / 'november_dawn'
errors = []
# Types used here, from common/ai_strategy/_documentation.md of the game 1.20.
TYPES = set('''front_control front_unit_request force_concentration_target_weight force_concentration_front_factor
force_concentration_factor force_defend_ally_borders dont_defend_ally_borders invade area_priority role_ratio unit_ratio
equipment_production_factor equipment_production_surplus_management equipment_production_min_factories_archetype
garrison_reinforcement_priority template_prio pp_spend_amount pp_spend_priority equipment_market_for_sale_threshold'''.split())


def read(pattern):
    return '\n'.join(p.read_text(encoding='utf-8-sig') for p in sorted(R.glob(pattern)))


def day(text):
    return datetime.date(*map(int, text.split('.')))


def check(good, message):
    if not good:
        errors.append(message)


general, fronts = read('common/ai_strategy/nd_general.txt'), read('common/ai_strategy/nd_fronts.txt')
templates = read('common/ai_templates/*.txt')
descriptor = (R / 'descriptor.mod').read_text(encoding='utf-8')
for folder in ('ai_strategy', 'ai_strategy_plans', 'ai_templates'):
    check(f'replace_path="common/{folder}"' in descriptor and list((R / 'common' / folder).glob('*.txt')),
          f'{folder} is switched off but not replaced')

names = re.findall(r'^(\w+) = \{', general + '\n' + fronts, re.M)
check(len(names) == len(set(names)), 'strategy defined twice')
check(set(re.findall(r'\btype = (\w+)', general + fronts)) - {'front'} <= TYPES, 'unknown strategy type')
owned = {int(re.search(r'id = (\d+)', p.read_text(encoding='utf-8-sig'))[1]) for p in (R / 'history/states').glob('*.txt')}
used = {int(s) for s in re.findall(r'\b(?:state|controls_state) = (\d+)', fronts)}
check(used <= owned, f'unknown states {used - owned}')
for text in re.split(r'\n(?=\w+ = \{)', fronts):
    if '= {' in text:
        check('abort_when_not_enabled = yes' in text and 'is_historical_focus_on = yes' in text, f'never stops: {text[:40]}')

technologies = set(re.findall(r'^\t(\w+) = \{', read('common/technologies/*.txt'), re.M))
equipment = set(re.findall(r'^\t(\w+) = \{', read('common/units/equipment/*.txt'), re.M))
companies = set(re.findall(r'^\t(nd_\w+) = \{', read('common/units/nd_support_companies.txt'), re.M))
check(set(re.findall(r'has_tech = (\w+)', general + templates)) <= technologies, 'unknown technology')
asked = set(re.findall(r'has_equipment = \{ (\w+)', general + templates)) | set(re.findall(r'archetype\n\t\tid = (\w+)', general))
check(asked <= equipment, f'unknown equipment {asked - equipment}')
check(set(re.findall(r'(nd_\w+_company) = 1', templates)) <= companies, 'unknown company')
check(set(re.findall(r'replace_with = (\w+)', templates)) <= set(re.findall(r'^\t(\w+) = \{', templates, re.M)), 'broken template chain')
# A line regiment of the AI is as large as the largest one the country starts with.
for path in (R / 'history/units').glob('ND_*_1914.txt'):
    tag = path.name[3:6]
    start = max(b.count('infantry = {') for b in path.read_text(encoding='utf-8-sig').split('division_template')[1:])
    wanted = int(re.search(rf'nd_{tag}_infantry_1914 = .*?infantry = (\d)', templates, re.S)[1])
    check(start == wanted, f'{tag}: {start} battalions at the start, the AI builds {wanted}')

for c in ai.CAMPAIGNS:
    check(day(c.start) < day(c.end), f'{c.tag} {c.key}: dates')
    check((day(c.end) - day(c.start)).days >= 8, f'{c.tag} {c.key}: too short')
    check(c.execution in ('careful', 'balanced', 'rush', 'rush_weak'), f'{c.tag} {c.key}: execution')
    for enemy in c.enemies.split():
        for other in ai.CAMPAIGNS:
            if other is not c and other.tag == c.tag and enemy in other.enemies.split():
                check(day(other.end) < day(c.start) or day(c.end) < day(other.start), f'{c.tag}: {c.key} overlaps {other.key}')
        for key, tag, enemies, start, end, _ in ai.RETREATS:
            if tag == c.tag and enemy in enemies.split():
                check(day(end) < day(c.start) or day(c.end) < day(start), f'{c.tag}: {c.key} during {key}')
check(set(ai.SECTORS) == {s for c in ai.CAMPAIGNS for s in c.sectors.split()}, 'unused sector')

if '-v' in sys.argv:
    for tag in ai.TAGS:
        print(tag)
        for c in sorted((c for c in ai.CAMPAIGNS if c.tag == tag), key=lambda c: day(c.start)):
            print(f'  {day(c.start)} - {day(c.end)}  {c.enemies:8} {c.execution:9} {c.note}')
print(len(names), 'strategies', len(ai.CAMPAIGNS), 'offensives; errors:', errors)
sys.exit(bool(errors))

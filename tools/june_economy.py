"""June 1941 regional production and economic laws for June Front."""
import csv
import re
from collections import Counter, defaultdict
from dataclasses import dataclass

SLOTS = {'pastoral': 1, 'rural': 2, 'town': 4, 'large_town': 5, 'city': 6,
         'large_city': 8, 'metropolis': 10, 'megalopolis': 12}
INDUSTRY = ('industrial_complex', 'arms_factory', 'dockyard', 'synthetic_refinery', 'fuel_silo')
RESOURCES = ('coal', 'oil', 'steel', 'aluminium', 'tungsten', 'chromium')


@dataclass
class Economy:
    category: str
    buildings: dict
    resources: dict


def load(data, towns, ports):
    result = {}
    with (data/'economy.csv').open(encoding='utf-8-sig', newline='') as file:
        reader = csv.DictReader(file, delimiter=';')
        for row in reader:
            sid = int(row['state_id'])
            city = towns[sid]
            if sid in result or (city.name, city.tag) != (row['city'], row['tag']):
                raise ValueError(f'Inconsistent state {sid} on line {reader.line_num}')
            category = row['category']
            levels = {key: int(row[key]) for key in ('infrastructure', *INDUSTRY)}
            resources = {key: int(row[key]) for key in RESOURCES}
            if min(*levels.values(), *resources.values()) < 0 or not 1 <= levels['infrastructure'] <= 5:
                raise ValueError(f'Invalid building or resource level in {city.name}')
            if sum(levels[key] for key in INDUSTRY) > SLOTS[category] or levels['synthetic_refinery'] > 3:
                raise ValueError(f'Building limit in {city.name}')
            if levels['dockyard'] and city.name not in ports:
                raise ValueError(f'No seaport for dockyards in {city.name}')
            result[sid] = Economy(category, {k:v for k,v in levels.items() if v},
                                  {k:v for k,v in resources.items() if v})
    if result.keys() != towns.keys():
        raise ValueError(f'Missing economic data for {towns.keys() - result.keys()}')
    return result


# Initial laws and mutually exclusive industry branches are scenario choices.
def country_history(tag):
    if tag in {'GER', 'ITA', 'ENG'}:
        law = 'war_economy'
    elif tag in {'SOV', 'FIN', 'HUN', 'ROM', 'BUL', 'SLO', 'CRO', 'SWE', 'TUR'}:
        law = 'partial_economic_mobilisation'
    elif tag in {'SWI', 'DEN', 'FRA'}:
        law = 'low_economic_mobilisation'
    else:
        law = 'civilian_economy'
    trade = 'limited_exports' if tag in {'GER', 'SOV', 'ITA', 'FIN', 'HUN', 'BUL', 'SLO'} else 'export_focus'
    tier = 3 if tag in {'GER', 'SOV', 'ITA', 'ENG', 'FRA', 'SWE', 'SWI'} else 2
    if tag in {'SYR', 'AFG', 'IRQ', 'PER', 'CRO'}:
        tier = 1
    branch = 'dispersed_industry' if tag in {'GER', 'ENG', 'FIN', 'SWI'} else 'concentrated_industry'
    tech = ['basic_machine_tools', branch, 'construction1', 'excavation1', 'fuel_silos', 'fuel_refining']
    if tier >= 2:
        tech += ['improved_machine_tools', branch+'2', 'construction2', 'excavation2', 'fuel_refining2']
    if tier >= 3:
        tech += ['advanced_machine_tools', branch+'3', 'construction3', 'excavation3', 'fuel_refining3']
    if tag in {'GER', 'SOV', 'ITA', 'ENG', 'FRA'}:
        tech += ['synth_oil_experiments', 'oil_processing', 'rubber_processing']
    if tag == 'GER':
        tech += ['improved_oil_processing', 'improved_rubber_processing']
    if tag == 'ROM':
        tech.append('fuel_refining3')
    lines = ''.join(f'    {key} = 1\n' for key in tech)
    return f'add_ideas = {{ {law} {trade} }}\nset_technology = {{\n{lines}}}\n'


def check(mod, data, towns, ports):
    expected = load(data, towns, ports)
    totals = defaultdict(Counter)
    coast = {int(line.split(';')[0]) for line in (mod/'map/buildings.txt').read_text().splitlines()
             if ';dockyard;' in line}
    for sid, economy in expected.items():
        city = towns[sid]
        body = (mod/f'history/states/{sid}-ND.txt').read_text(encoding='utf-8')
        assert re.search(r'state_category\s*=\s*(\w+)', body)[1] == economy.category, city.name
        assert not economy.buildings.get('dockyard') or sid in coast, city.name
        for keys, values in [(INDUSTRY + ('infrastructure',), economy.buildings), (RESOURCES, economy.resources)]:
            for key in keys:
                matches = re.findall(rf'\b{key}\s*=\s*(-?\d+)', body)
                assert matches == ([str(values[key])] if key in values else []), (city.name, key)
            totals[city.tag].update(values)
    print('tag', *INDUSTRY, *RESOURCES)
    for tag, counts in sorted(totals.items()):
        body = (mod/f'history/countries/{tag} - June.txt').read_text(encoding='utf-8')
        assert country_history(tag) in body, tag
        print(tag, *(counts[k] for k in INDUSTRY + RESOURCES))

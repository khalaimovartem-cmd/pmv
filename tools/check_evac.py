"""Plays the scripts of the Soviet evacuation (tools/june_evac.py) without the game.

A small interpreter runs june_front/**/jf_evac.txt on the real map: regions, neighbours, borders of
provinces, factories. It knows only the commands that these files use and stops at any other one.
It checks the logic of the scripts, not how the game itself reads them.

    python tools/check_evac.py
"""
import datetime
import json
import re
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import june_evac as evac

D, DAY = datetime.date, datetime.timedelta(1)
START = D(1941, 6, 22)
KINDS = ('arms_factory', 'industrial_complex')
CATEGORY = 'jf_evac_category'
ALL = [c.state for c in evac.CITIES]


def parse(text):
    tokens = re.findall(r'"[^"]*"|[{}=<>]|[^\s{}=<>"]+', re.sub(r'#.*', '', text))
    position = 0

    def block():
        nonlocal position
        result = []
        while position < len(tokens) and tokens[position] != '}':
            key, operator = tokens[position], tokens[position + 1]
            assert operator in '=<>', (key, operator)
            position += 2
            if tokens[position] == '{':
                position += 1
                value = block()
                position += 1
            else:
                value = tokens[position]
                position += 1
            result.append((key, operator, value))
        return result
    tree = block()
    assert position == len(tokens)
    return tree


def get(block, key, default=None):
    return next((value for name, _, value in block if name == key), default)


FILES = evac.outputs()
TRIGGERS = {k: v for k, _, v in parse(FILES['common/scripted_triggers/jf_evac.txt'])}
EFFECTS = {k: v for k, _, v in parse(FILES['common/scripted_effects/jf_evac.txt'])}
DECISIONS = {k: v for k, _, v in parse(FILES['common/decisions/jf_evac.txt'])[0][2]}
VISIBLE = get(parse(FILES['common/decisions/categories/jf_evac.txt'])[0][2], 'visible')
EVENTS = {get(v, 'id'): v for k, _, v in parse(FILES['events/jf_evac.txt']) if k == 'country_event'}
DAILY = get(get(parse(FILES['common/on_actions/jf_evac.txt'])[0][2], 'on_daily_SOV'), 'effect')

REGION = evac.owners()
PROVINCES = defaultdict(list)
for province, state in REGION.items():
    PROVINCES[state].append(province)
NEAR = defaultdict(set)
for a, b in evac.contacts():
    a, b = REGION.get(a), REGION.get(b)
    if a and b and a != b:
        NEAR[a].add(b)
        NEAR[b].add(a)
SLOTS = {'pastoral': 1, 'rural': 2, 'town': 4, 'large_town': 5, 'city': 6, 'large_city': 8, 'metropolis': 10, 'megalopolis': 12}
ROADS = {}
AXIS = {'GER', 'ROM', 'ITA', 'FIN', 'HUN', 'SLO'}


class World:
    def __init__(self, ai=False):
        self.d = {'day': START.isoformat(), 'owner': {}, 'control': {}, 'levels': {}, 'extra': {}, 'damage': {},
                  'flags': {}, 'state_flags': {}, 'variables': {}, 'war': True, 'power': {'SOV': 1000, 'GER': 0},
                  'decisions': {}, 'missions': {}, 'used': [], 'events': [], 'ai': ai}
        for path in (evac.MOD / 'history/states').glob('*.txt'):
            body = path.read_text(encoding='utf-8')
            state = re.search(r'\bid = (\d+)', body)[1]
            self.d['owner'][state] = self.d['control'][state] = re.search(r'owner = (\w+)', body)[1]
            levels = {k: int(n) for k, n in re.findall(r'\b(industrial_complex|arms_factory|dockyard|synthetic_refinery|fuel_silo) = (\d+)', body)}
            self.d['levels'][state] = {k: levels.get(k, 0) for k in (*KINDS, 'other')}
            self.d['levels'][state]['other'] = sum(levels.values()) - sum(levels.get(k, 0) for k in KINDS)
            self.d['extra'][state] = SLOTS[re.search(r'state_category = (\w+)', body)[1]]
        self.provinces = {}
        self.temp, self.arrays = {}, {}

    # --- the parts of the game that the scripts touch
    def controls(self, province):
        return self.provinces.get(province, self.d['control'][str(REGION[province])])

    def enemy(self, tag):
        return self.d['war'] and tag in AXIS

    def plants(self, *states):
        return sum(self.d['levels'][str(s)][k] for s in states or self.d['levels'] for k in KINDS)

    def take(self, *states, tag='GER'):
        for state in states:
            self.d['control'][str(state)] = tag

    def number(self, name):
        if re.fullmatch(r'-?\d+(\.\d+)?', name):
            return float(name)
        if match := re.fullmatch(r'(\d+)\.(\w+)_level', name):
            return self.d['levels'][match[1]][match[2]]
        if name.endswith('^num'):
            return len(self.arrays.get(name[:-4], []))
        return self.temp[name] if name in self.temp else self.d['variables'].get(name, 0)

    # --- triggers
    def true(self, block, scope):
        return all(self.test(item, scope) for item in block)

    def test(self, item, scope):
        key, op, value = item
        d = self.d
        if key == 'OR':
            return any(self.test(x, scope) for x in value)
        if key in ('AND', 'hidden_trigger'):
            return self.true(value, scope)
        if key == 'custom_trigger_tooltip':
            return self.true([x for x in value if x[0] != 'tooltip'], scope)
        if key == 'NOT':
            return not any(self.test(x, scope) for x in value)
        if key == 'always':
            return value == 'yes'
        if key in TRIGGERS:
            assert value == 'yes'
            return self.true(TRIGGERS[key], scope)
        if key.isdigit():
            return self.true(value, key)
        if key == 'date':
            parts = [int(x) for x in value.split('.')]
            then = datetime.datetime(*parts[:3], *(parts[3:] or [0]))
            now = datetime.datetime.combine(D.fromisoformat(d['day']), datetime.time(4))
            return now > then if op == '>' else now < then
        if key == 'check_variable':
            (name, compare, other), = value
            a, b = self.number(name), self.number(other)
            return a > b if compare == '>' else a < b if compare == '<' else a == b
        if scope in ('SOV', 'GER') or scope in AXIS or not scope.isdigit():
            if key == 'has_country_flag':
                assert scope == 'SOV'
                if isinstance(value, str):
                    return value in d['flags']
                since = d['flags'].get(get(value, 'flag'))
                return since is not None and (D.fromisoformat(d['day']) - D.fromisoformat(since)).days > int(get(value, 'days'))
            if key == 'has_war_with':
                other = scope if value == 'SOV' else value
                assert 'SOV' in (scope, value)
                return self.enemy(other)
            if key == 'original_tag':
                return scope == value
            if key == 'controls_state':
                return d['control'][value] == scope
            if key == 'owns_state':
                return d['owner'][value] == scope
            if key == 'controls_province':
                return self.controls(int(value)) == scope
            if key == 'any_controlled_state':
                return any(self.true(value, s) for s, tag in d['control'].items() if tag == scope)
        else:
            if key in KINDS:
                level = d['levels'][scope][key]
                return level > int(value) if op == '>' else level < int(value)
            if key == 'is_controlled_by':
                return d['control'][scope] == value
            if key == 'is_owned_by':
                return d['owner'][scope] == value
            if key == 'CONTROLLER':
                return self.true(value, d['control'][scope])
            if key == 'any_neighbor_state':
                return any(self.true(value, str(s)) for s in NEAR[int(scope)])
            if key == 'has_state_flag':
                return value in d['state_flags'].get(scope, [])
            if key == 'free_building_slots':
                assert get(value, 'include_locked') == 'yes'
                return 25 - sum(d['levels'][scope].values()) > int(get(value, 'size'))
        raise NotImplementedError((key, value, scope))

    # --- effects
    def run(self, block, scope):
        passed = True
        for key, op, value in block:
            if key == 'if' or key in ('else_if', 'else') and not passed:
                passed = key == 'else' or self.true(get(value, 'limit'), scope)
                if passed:
                    self.run([x for x in value if x[0] != 'limit'], scope)
            elif key not in ('else_if', 'else'):
                self.do(key, value, scope)

    def pair(self, value):
        (name, _, number), = value
        return name, self.number(number)

    def do(self, key, value, scope):
        d = self.d
        if key == 'jf_evac_find_roads':
            # The same borders give the same roads.
            borders = tuple(d['control'].values())
            if borders not in ROADS:
                self.run(EFFECTS[key], scope)
                ROADS[borders] = d['state_flags'], self.arrays
            d['state_flags'], self.arrays = ({k: list(v) for k, v in part.items()} for part in ROADS[borders])
        elif key in EFFECTS:
            assert value == 'yes'
            self.run(EFFECTS[key], scope)
        elif key == 'hidden_effect':
            self.run(value, scope)
        elif key == 'custom_effect_tooltip':
            pass
        elif key.isdigit() or key == 'GER':
            self.run(value, key)
        elif key == 'for_loop_effect':
            for _ in range(int(get(value, 'end'))):
                self.run([x for x in value if x[0] != 'end'], scope)
        elif key == 'while_loop_effect':
            for _ in range(1000):
                if not self.true(get(value, 'limit'), scope):
                    break
                self.run([x for x in value if x[0] != 'limit'], scope)
            else:
                raise RuntimeError('endless loop')
        elif key == 'for_each_scope_loop':
            for item in list(self.arrays.get(get(value, 'array'), [])):
                self.run([x for x in value if x[0] != 'array'], item)
        elif key == 'every_neighbor_state':
            for state in sorted(NEAR[int(scope)]):
                if self.true(get(value, 'limit'), str(state)):
                    self.run([x for x in value if x[0] != 'limit'], str(state))
        elif key == 'random_controlled_state':
            state = next(s for s, tag in d['control'].items() if tag == scope and self.true(get(value, 'limit'), s))
            self.run([x for x in value if x[0] != 'limit'], state)
        elif key == 'clear_temp_array':
            self.arrays[value] = []
        elif key == 'add_to_temp_array':
            assert value[0][2] == 'THIS'
            self.arrays.setdefault(value[0][0], []).append(scope)
        elif key == 'set_state_flag':
            d['state_flags'].setdefault(scope, []).append(value)
        elif key == 'clr_state_flag':
            d['state_flags'][scope].remove(value)
            if not d['state_flags'][scope]:
                del d['state_flags'][scope]
        elif key == 'round_temp_variable':
            number = self.temp[value]
            self.temp[value] = int(abs(number) + .5)*(1 if number > 0 else -1)
        elif key == 'clamp_temp_variable':
            name = get(value, 'var')
            self.temp[name] = min(max(self.temp[name], float(get(value, 'min'))), float(get(value, 'max')))
        elif key.endswith('_temp_variable'):
            name, number = self.pair(value)
            old = self.temp.get(name, 0)
            self.temp[name] = {'set': number, 'add_to': old + number, 'subtract_from': old - number,
                               'multiply': old*number}[key[:-len('_temp_variable')]]
        elif key.endswith('_variable'):
            assert scope == 'SOV'
            name, number = self.pair(value)
            old = d['variables'].get(name, 0)
            d['variables'][name] = {'set': number, 'add_to': old + number, 'subtract_from': old - number}[key[:-len('_variable')]]
        elif key == 'set_country_flag':
            assert scope == 'SOV'
            d['flags'][value] = d['day']
        elif key == 'clr_country_flag':
            d['flags'].pop(value, None)
        elif key == 'add_political_power':
            d['power'][scope] += int(value)
        elif key == 'remove_building':
            assert d['levels'][scope][get(value, 'type')] >= int(get(value, 'level'))
            d['levels'][scope][get(value, 'type')] -= int(get(value, 'level'))
        elif key == 'add_extra_state_shared_building_slots':
            d['extra'][scope] = min(d['extra'][scope] + int(value), 25)
        elif key == 'add_building_construction':
            kind, level = get(value, 'type'), int(get(value, 'level'))
            assert get(value, 'instant_build') == 'yes' and d['levels'][scope][kind] + level <= 20
            d['levels'][scope][kind] += level
            assert sum(d['levels'][scope].values()) <= d['extra'][scope], ('no slot', scope)
        elif key == 'damage_building':
            d['damage'].setdefault(scope, {})[get(value, 'type')] = d['day']
        elif key == 'activate_mission':
            assert value not in d['missions'] and value in DECISIONS
            d['missions'][value] = int(get(DECISIONS[value], 'days_mission_timeout'))
        elif key == 'country_event':
            number = get(value, 'id')
            assert number not in [n for _, _, n in d['events']], number
            d['events'].append((d['day'], scope, number))
            self.run([x for x in get(EVENTS[number], 'option') if x[0] != 'name'], scope)
        else:
            raise NotImplementedError((key, value, scope))

    # --- the game
    def offered(self, name):
        block = DECISIONS[name]
        return (name not in self.d['used'] and self.true(VISIBLE, 'SOV') and self.true(get(block, 'visible'), 'SOV')
                and self.true(get(block, 'available'), 'SOV') and self.d['power']['SOV'] >= int(get(block, 'cost')))

    def click(self, name):
        if not self.offered(name):
            return False
        block = DECISIONS[name]
        self.d['used'].append(name)
        self.d['power']['SOV'] -= int(get(block, 'cost'))
        self.temp, self.arrays = {}, {}
        self.run(get(block, 'complete_effect'), 'SOV')
        if get(block, 'days_remove'):
            self.d['decisions'][name] = int(get(block, 'days_remove'))
        return True

    def weight(self, name):
        block = get(DECISIONS[name], 'ai_will_do')
        result = int(get(block, 'base'))
        for value in (v for k, _, v in block if k == 'modifier'):
            if self.true([x for x in value if x[0] not in ('add', 'factor')], 'SOV'):
                result = result + int(get(value, 'add')) if get(value, 'add') else result*int(get(value, 'factor'))
        return result

    def tick(self, days=1, broken=False):
        """broken: the game forgets the timers, only the daily script works."""
        for _ in range(days):
            d = self.d
            d['day'] = (D.fromisoformat(d['day']) + DAY).isoformat()
            self.temp, self.arrays = {}, {}
            self.run(DAILY, 'SOV')
            missions = [] if broken else list(d['missions'])
            for name in [] if broken else list(d['decisions']):
                self.temp = {}
                d['decisions'][name] -= 1
                if self.true(get(DECISIONS[name], 'cancel_trigger'), 'SOV'):
                    del d['decisions'][name]
                    self.run(get(DECISIONS[name], 'cancel_effect'), 'SOV')
                elif d['decisions'][name] == 0:
                    del d['decisions'][name]
                    self.run(get(DECISIONS[name], 'remove_effect'), 'SOV')
            for name in missions:
                self.temp = {}
                d['missions'][name] -= 1
                if d['missions'][name] == 0:
                    del d['missions'][name]
                    self.run(get(DECISIONS[name], 'timeout_effect'), 'SOV')
            if d['ai']:
                choice = [n for n in DECISIONS if get(DECISIONS[n], 'ai_will_do') and self.offered(n) and self.weight(n)]
                if choice:
                    self.click(max(choice, key=self.weight))
            assert not d['state_flags'], 'marks were left on the map'
            busy = sum(f'jf_evac_train_{s}' in d['flags'] for s in ALL)
            assert busy == d['variables'].get('jf_evac_trains', 0) <= evac.TRAINS

    def carried(self):
        v = self.d['variables']
        return int(sum(v.get(f'jf_evac_{k}_{s}', 0) for k in ('arms', 'civ') for s in ALL
                       if {f'jf_evac_train_{s}', f'jf_evac_build_{s}'} & self.d['flags'].keys()))

    def reload(self):
        other = World.__new__(World)
        other.d = json.loads(json.dumps(self.d))
        other.provinces, other.temp, other.arrays = dict(self.provinces), {}, {}
        return other


FRESH = []


def fresh():
    if not FRESH:
        FRESH.append(World())
        FRESH[0].tick(3)
    return FRESH[0].reload()


def near(state):
    """Regions of the front that make a city threatened, without the city itself."""
    return [s for s in sorted(NEAR[state]) if s not in ALL]


def main():
    base = World()
    total = base.plants()
    base.tick(1)
    assert not base.d['events'] and not base.offered('jf_evac_move_245')
    base.tick(1)
    assert base.d['events'] == [('1941-06-24', 'SOV', 'jf_evac.1')]
    count = evac.plants()

    # Every city: arrives in full, falls on the way, falls behind the assembled plants.
    for c in evac.CITIES:
        name, n = f'jf_evac_move_{c.state}', count[c.state]
        most, half = -(-4*n//5), n//2
        for fall in (None, 1, 20, 21, 22, 81):
            for broken in (False, True):
                w = fresh()
                if c.state == evac.MOSCOW:
                    assert not w.offered(name)
                    w.take(evac.GATES[0])
                rear, before, other = w.plants(c.to), w.plants(), dict(w.d['levels'][str(c.state)])
                w.tick()
                assert w.d['variables'][f'jf_evac_send_{c.state}'] == n and w.d['variables'][f'jf_evac_save_{c.state}'] == most
                assert w.click(name) and not w.click(name) and w.plants(c.state) == 0
                assert w.d['levels'][str(c.state)]['other'] == other['other'] and w.carried() == n
                for day in range(1, 86):
                    if day == fall:
                        w.take(c.state)
                    w.tick(broken=broken)
                    assert not w.click(name) and not w.click(f'jf_evac_blow_{c.state}')
                saved = most if fall is None or fall > 21 else half
                late = broken and fall == 22  # the spare timer is two days slower
                assert w.plants(c.to) - rear == (half if late else saved), (c.en, fall, broken, w.plants(c.to) - rear)
                assert w.plants() == before - n + w.plants(c.to) - rear and w.carried() == 0
                assert not any(number != 'jf_evac.1' for _, _, number in w.d['events'])

    # The plants stand on the 81st day, not earlier.
    w = fresh()
    w.click('jf_evac_move_245')
    w.tick(80)
    assert w.plants(622) == 3
    w.tick()
    assert w.plants(622) == 8

    # Three trains, then a free one.
    w = fresh()
    assert [w.click(f'jf_evac_move_{s}') for s in (245, 103, 517, 91)] == [True, True, True, False]
    w.tick(21)
    assert w.click('jf_evac_move_91')

    # Encirclement: all neighbours lost, a pocket of two regions, one road left.
    for c in evac.CITIES:
        w = fresh()
        w.take(evac.GATES[1])
        w.take(*[s for s in NEAR[c.state]])
        w.tick()
        assert not w.offered(f'jf_evac_move_{c.state}') and w.offered(f'jf_evac_blow_{c.state}'), c.en
        inner = next(s for s in sorted(NEAR[c.state]) if s not in evac.GATES)
        w = fresh()
        w.take(evac.GATES[1])
        w.take(*[s for s in NEAR[c.state] | NEAR[inner] if s not in (inner, c.state)])
        w.tick()
        assert not w.offered(f'jf_evac_move_{c.state}'), ('pocket', c.en)
        w = fresh()
        w.take(evac.GATES[1])
        w.take(*[s for s in NEAR[c.state] if s != inner])
        w.tick()
        linked = w.offered(f'jf_evac_move_{c.state}')
        for p in PROVINCES[inner]:
            w.provinces[p] = 'GER'
        w.tick()
        assert not w.offered(f'jf_evac_move_{c.state}'), ('border', c.en)
        assert linked or not [s for s in NEAR[inner] if s != c.state and w.d['control'][str(s)] == 'SOV'], c.en

    # Blown up: damaged for the enemy, nothing for the USSR, no trophies.
    w = fresh()
    assert not w.offered('jf_evac_blow_59')
    w.take(near(59)[0])
    assert w.click('jf_evac_blow_59') and not w.offered('jf_evac_move_59')
    w.tick(5)
    w.take(59)
    w.tick()
    assert w.d['damage']['59'] == dict.fromkeys(KINDS, w.d['day']) and w.plants(59) == count[59]
    w.tick(90)
    assert w.plants() == total and len(w.d['events']) == 1

    # Not in time: the plants stay, one event for Germany even after a counter-attack.
    w = fresh()
    w.take(59)
    w.tick()
    w.take(59, tag='SOV')
    w.tick(2)
    w.take(59)
    w.tick(2)
    assert [e[1:] for e in w.d['events'][1:]] == [('GER', f'jf_evac.{11 + ALL.index(59)}')]
    assert w.plants() == total and w.d['power']['GER'] == evac.TROPHY

    # The rear is lost or full: the plants go elsewhere, or wait for a place.
    w = fresh()
    w.click('jf_evac_move_21')
    w.take(607)
    w.tick(90)
    assert w.plants(621) == 5 + 3
    w = fresh()
    w.click('jf_evac_move_21')
    w.d['levels']['607']['other'], w.d['extra']['607'] = 21, 25
    w.tick(90)
    assert w.plants(607) == 3 + 1 and w.plants(621) == 5 + 2
    w = fresh()
    w.click('jf_evac_move_21')
    keep = {s: v['other'] for s, v in w.d['levels'].items()}
    for v in w.d['levels'].values():
        v['other'] += 25
    w.tick(90)
    assert w.carried() == 3
    for s, v in w.d['levels'].items():
        v['other'] = keep[s]
    w.tick()
    assert w.carried() == 0 and w.plants(607) == 3 + 3

    # The truce: half of the train, the rest in the Soviet rear, no trophies, no new decisions.
    w = fresh()
    w.take(39)
    w.tick()
    assert w.click('jf_evac_move_241') and w.click('jf_evac_move_18')
    w.tick(21)
    assert w.click('jf_evac_move_245')
    w.tick(5)
    before = w.plants()
    w.d['war'] = False
    for s in ALL + [602, 607]:
        w.d['owner'][str(s)] = w.d['control'][str(s)] = 'RKO'
    w.tick(90)
    assert w.plants() == before + 8 + 6 + 3 and w.carried() == 0 and len(w.d['events']) == 1
    assert w.plants(602) == 5 and not any(w.offered(n) for n in DECISIONS if '_build_' not in n)

    # The end of 1942: no new trains, the last one arrives.
    w = fresh()
    w.tick((D(1942, 12, 31) - D.fromisoformat(w.d['day'])).days)
    assert w.click('jf_evac_move_18')
    w.tick(2)
    assert not w.offered('jf_evac_move_245') and w.true(VISIBLE, 'SOV')
    w.tick(80)
    assert w.plants(628) == 4 + 6 and not w.true(VISIBLE, 'SOV')

    # A campaign of the AI on the historical dates, with a save and a reload every day.
    falls = {59: (6, 28), 20: (7, 28), 91: (9, 19), 103: (8, 25), 517: (10, 3), 260: (10, 20), 21: (10, 6), 245: (10, 24), 39: (10, 12), 244: (10, 17)}
    results = []
    for saves in (False, True):
        w = World(ai=True)
        w.d['power']['SOV'] = 30
        orders = []
        for _ in range(300):
            today = D.fromisoformat(w.d['day']) + DAY
            for s, day in falls.items():
                gone = D(1941, *day)
                if today == gone:
                    w.take(s)
                for n in NEAR[s]:  # the front stands next to a city five weeks before it falls
                    if today == gone - 35*DAY and n not in falls and n not in ALL and n % 2:
                        w.take(n)
            if today == D(1941, 8, 5):
                w.take(24, 433)
            before = len(w.d['used'])
            w.d['power']['SOV'] += 1
            w.tick()
            orders += [(w.d['day'], n) for n in w.d['used'][before:]]
            if saves:
                w = w.reload()
        results.append(json.dumps([w.d, orders]))
        assert w.carried() == 0
    assert results[0] == results[1], 'a save changes the course'
    for day, name in orders:
        print(day, name)
    for _, tag, number in w.d['events'][1:]:
        print(tag, evac.CITIES[int(number[8:]) - 11].en, 'captured with its plants')
    print(f'plants: {total} -> {w.plants()}')
    print('OK: no plant is doubled or lost, every city moves once, a save changes nothing')


if __name__ == '__main__':
    main()

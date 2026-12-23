"""Living front and city events: texts, triggers and a small play-through of the generated script.

The play-through reads the files of the mod, not the tables: a city falls, comes back, falls again too soon,
and is occupied before the game starts. The right countries must get the right window with at least one answer.
"""
import glob, os, re, sys

import city_events as cities
import front_events as front
import scenario_1916 as s

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = (sys.argv[1] if len(sys.argv) > 1 else ROOT + '/november_dawn') + '/'
errors = []


def read(path):
    with open(path, encoding='utf-8-sig') as f:
        return f.read()


def get(block, key, default=None):
    return next((v for k, _, v in block if k == key), default)


def every(block, key):
    return [v for k, _, v in block if k == key]


def walk(block):
    for key, _, value in block:
        yield key, value
        if isinstance(value, list):
            yield from walk(value)


script = {p[len(MOD):].replace(os.sep, '/'): s.parse(read(p)) for d in ('common', 'events') for p in glob.glob(f'{MOD}{d}/**/*.txt', recursive=True)}
loc = {k: v for p in glob.glob(MOD + 'localisation/russian/*.yml') for k, v in re.findall(r'^ ([\w.]+): "(.*)"$', read(p), re.M)}
events = {get(v, 'id'): (k, v) for block in script.values() for k, _, v in block if k in ('country_event', 'news_event') and isinstance(v, list)}
mine = {n: e for n, e in events.items() if n.startswith(('nd_front.', 'nd_city.'))}

# ---- events, texts, spirits
fired = {get(v, 'id') if isinstance(v, list) else v for name, block in script.items() for k, v in walk([x for x in block if not name.startswith('events') or x[0] not in ('country_event', 'news_event')])
         if k in ('country_event', 'news_event')}
fired |= {get(v, 'id') for _, body in mine.values() for k, v in walk(body) if k in ('country_event', 'news_event')}
if set(mine) != {n for n in fired if n.startswith(('nd_front.', 'nd_city.'))}:
    errors.append(f'defined and fired events differ: {set(mine) ^ {n for n in fired if n.startswith(("nd_front.", "nd_city."))}}')
used = set()
for n, (_, body) in mine.items():
    if get(body, 'hidden') == 'yes':
        continue
    keys = [get(body, 'title'), get(body, 'desc')] + [get(o, 'name') for o in every(body, 'option')]
    used |= set(keys)
    if n.startswith('nd_front.') and int(n.split('.')[1]) < front.JUDGE and len(keys) < 4:
        errors.append(f'{n}: no choice')
    if not get(body, 'picture'):
        errors.append(f'{n}: no picture')
    if len(loc.get(keys[1], '')) > 420:
        errors.append(f'{n}: long text')
tips = {v for block in script.values() for k, v in walk(block) if k == 'custom_effect_tooltip' and isinstance(v, str) and v.startswith('nd_')}
errors += [f'no text {k}' for k in sorted((used | tips) - set(loc))]
own = {k for k in loc if k.startswith(('nd_front.', 'nd_city.', 'nd_front_'))}
errors += [f'text without use {k}' for k in sorted(own - used - tips)]
ideas = {k: get(v, 'modifier', []) for name, block in script.items() if '/ideas/' in name for i in every(block, 'ideas') for g in i if isinstance(g[2], list)
         for k, _, v in g[2] if isinstance(v, list)}
timed = {get(v, 'idea') for block in script.values() for k, v in walk(block) if k in ('add_timed_idea', 'modify_timed_idea')}
errors += [f'no spirit {k}' for k in timed - set(ideas) if k.startswith('ND_')] + [f'spirit without use {k}' for k in ideas if k.startswith('ND_FRONT_') and k not in timed]
known = {m for k, ms in ideas.items() if not k.startswith('ND_FRONT_') for m, _, _ in ms}
errors += [f'{k}: modifier {m} is new to the mod, check its name' for k, ms in ideas.items() if k.startswith('ND_FRONT_') for m, _, _ in ms if m not in known]
# The scenario of 1917 sets its own flag. Its absence must not break the other two.
flags = {'nd_scenario_1917'} | {v if isinstance(v, str) else get(v, 'flag') for block in script.values() for k, v in walk(block) if k in ('set_country_flag', 'set_global_flag')}
for path in ('common/scripted_effects/nd_front_effects.txt', 'common/scripted_effects/nd_city_effects.txt'):
    errors += [f'flag {v} is never set' for k, v in walk(script[path]) if k in ('has_country_flag', 'has_global_flag') and v not in flags]
focuses = {get(v, 'id') for block in script.values() for k, v in walk(block) if k == 'focus' and isinstance(v, list)}
errors += [f'no focus {v}' for k, v in walk(script['common/scripted_effects/nd_front_effects.txt']) if k == 'has_completed_focus' and v not in focuses]

# ---- a small world to run the city script in
effects = {k: v for name, block in script.items() if 'scripted_effects' in name for k, _, v in block if k.startswith('nd_city')}
SIDES = {**dict.fromkeys(s.CENTRAL, 'central'), **dict.fromkeys(s.ENTENTE, 'entente'), 'ROM': 'entente'}


class World:
    def __init__(self):
        self.controller = {str(cities.STATE[n]): cities.TABLE[n][0] for n in cities.CITIES}
        self.owner, self.flags, self.windows = dict(self.controller), set(), []
        self.root = self.old = None

    def war(self, a, b):
        return a in SIDES and b in SIDES and SIDES[a] != SIDES[b]

    def scope(self, key, here):
        return {'ROOT': self.root, 'FROM': self.old, 'CONTROLLER': self.controller.get(here)}.get(key, key)

    def test(self, key, value, here):
        if key in ('NOT', 'OR', 'AND'):
            found = [self.test(k, v, here) for k, _, v in value]
            return not any(found) if key == 'NOT' else any(found) if key == 'OR' else all(found)
        if isinstance(value, list):
            return self.all(value, self.scope(key, here))
        value = self.scope(value, here)
        if key in ('has_global_flag', 'has_country_flag'):
            return (value if 'global' in key else f'{here}:{value}') in self.flags
        return {'is_owned_by': lambda: self.owner[here] == value, 'is_controlled_by': lambda: self.controller[here] == value,
                'has_war_with': lambda: self.war(here, value), 'tag': lambda: here == value, 'has_capitulated': lambda: value == 'no',
                'is_in_faction_with': lambda: here != value and SIDES.get(here, here) == SIDES.get(value, value)}[key]()

    def all(self, block, here):
        return all(self.test(k, v, here) for k, _, v in block)

    def run(self, block, here):
        done = False
        for key, _, value in block:
            if key in ('if', 'else_if', 'else'):
                done = done and key != 'if'
                if not done and self.all(get(value, 'limit', []), here):
                    done = True
                    self.run([x for x in value if x[0] != 'limit'], here)
            elif key in ('set_global_flag', 'set_country_flag', 'clr_global_flag'):
                name = get(value, 'flag') if isinstance(value, list) else value
                name = name if 'global' in key else f'{here}:{name}'
                self.flags.discard(name) if key.startswith('clr') else self.flags.add(name)
            elif key == 'news_event':
                body = events[get(value, 'id')][1]
                readers = [here]
                if get(body, 'major') == 'yes':
                    readers = [t for t in [*SIDES, 'SWE'] if self.all(get(body, 'show_major', []), t)]
                self.windows += [(get(value, 'id'), t) for t in readers]
            elif isinstance(value, list):
                self.run(value, self.scope(key, here))
            else:
                raise KeyError(key)

    def take(self, state, tag):
        """The state changes hands. Returns the windows and the answers in them."""
        self.root, self.old, self.windows = tag, self.controller[state], []
        self.controller[state] = tag
        self.run(effects['nd_city_check'], tag)
        result = {}
        for n, reader in self.windows:
            self.root = reader
            result[reader] = n, [get(o, 'name').split('.')[1] for o in every(events[n][1], 'option') if self.all(get(o, 'trigger'), reader)]
        return result

    def rest(self):
        self.flags = {f for f in self.flags if 'quiet' not in f and '_told_' not in f}


FALL, OWNER, RETURN = {'parade', 'stores', 'order'}, {'counterattack', 'new_line'}, {'parade', 'refugees'}
for name in cities.CITIES:
    state, (owner, _), world, own_event = str(cities.STATE[name]), cities.TABLE[name], World(), cities.OWN_EVENT.get(name, ())
    enemy = next(t for t in (('GER', 'AUS') if SIDES[owner] == 'entente' else ('SOV', 'ITA')) if t != owner)
    fall, back = f'nd_city.{state}', f'nd_city.{cities.BACK + int(state)}'
    for tag, flag, _ in own_event:
        world.flags.add(f'{tag}:{flag}')
    for step, tag, event, holder, other in ((1, enemy, fall, FALL, OWNER), (2, owner, back, RETURN, None), (3, enemy, None, 0, 0), (4, owner, None, 0, 0),
                                            (5, enemy, fall, FALL, OWNER)):
        got = world.take(state, tag)
        if step in (3, 4):
            if got:
                errors.append(f'{name}: news again at step {step}')
        else:
            loser = enemy if tag == owner else owner
            if {n for n, _ in got.values()} != {event} or set(got[tag][1]) != holder or loser not in got or (other and set(got[loser][1]) != other):
                errors.append(f'{name}: step {step}: {got}')
            errors += [f'{name}: {t} sees {a}' for t, (_, a) in got.items() if t not in (tag, loser) and len(a) != 1]
            if cities.CITIES[name][0] != ('SWE' in got):
                errors.append(f'{name}: wrong readers {list(got)}')
        if step in (1, 4):
            world.rest()
    # the window of the focus tree replaces the first news
    world = World()
    for tag, _, _ in own_event:
        if tag in (got := world.take(state, enemy)):
            errors.append(f'{name}: {tag} gets two windows')
        world = World()
    # occupied before the game
    world.controller[state] = enemy
    world.run(effects['nd_city_mark'], None)
    if world.take(state, enemy):
        errors.append(f'{name}: news about an old occupation')
    if not world.take(state, owner):
        errors.append(f'{name}: no news about the liberation')

print(len(mine), 'events of the front and the cities,', len(cities.CITIES), 'cities,', sum(k.startswith('ND_FRONT_') for k in ideas), 'spirits; errors:', errors)
sys.exit(bool(errors))

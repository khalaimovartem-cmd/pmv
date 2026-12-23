"""Plays the Russian focus tree through several courses of the war.

Reads the generated scripts with a small interpreter (only what the tree uses) and checks that
no focus depends on a date, every state exists, and no branch is locked for good.
"""
import datetime, glob, os, re, sys

args = [a for a in sys.argv[1:] if a != '-v']
R = (args[0] if args else os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/november_dawn') + '/'
P = 'ND_RUS_'


def parse(text):
    toks = re.findall(r'"(?:\\.|[^"\\])*"|[{}=<>]|[^\s{}=<>"]+', re.sub(r'#.*', '', text))
    pos = 0

    def block():
        nonlocal pos
        out = []
        while pos < len(toks) and toks[pos] != '}':
            key = toks[pos]; pos += 1
            if pos < len(toks) and toks[pos] in '=<>':
                op = toks[pos]; pos += 1
                if toks[pos] == '{':
                    pos += 1; val = block(); pos += 1
                else:
                    val = toks[pos]; pos += 1
                out.append((key, op, val))
            else:
                out.append((key, None, None))
        return out
    return block()


def load(pattern):
    return [x for p in sorted(glob.glob(R + pattern, recursive=True)) for x in parse(open(p, encoding='utf-8-sig').read())]


def get(b, k, d=None):
    return next((v for key, _, v in b if key == k), d)


tree = get(load('common/national_focus/nd_rus_focus.txt'), 'focus_tree')
FOCUS = {get(f, 'id')[len(P):]: f for k, _, f in tree if k == 'focus'}
EFFECT = {k: v for k, _, v in load('common/scripted_effects/*.txt')}
EVENT = {get(e, 'id'): e for k, _, e in load('events/*.txt') if k == 'country_event'}
PLAN = [k[len(P):] for k, _, _ in get(get(load('common/ai_strategy_plans/nd_rus_plans.txt'), 'nd_rus_historical_plan'), 'ai_national_focuses')]
STATES = {get(s, 'id') for k, _, s in load('history/states/*.txt') if k == 'state'}
DAY0, DAY1916, DAY1917 = datetime.date(1914, 8, 6), datetime.date(1916, 1, 1), datetime.date(1917, 3, 1)


class Game:
    def __init__(self, course, plan=None, idle_until=DAY0, start=DAY0):
        self.idle_until = idle_until
        self.day, self.flags, self.ideas, self.done, self.vars = start, set(), set(), {}, {}
        self.course, self.plan, self.queue, self.log = course, plan, [], []
        self.lost, self.taken, self.wars, self.casualties = set(), set(), {'GER', 'AUS'}, 0
        self.current, self.left, self.world = None, 0, set()
        if start == DAY0:
            self.run([('nd_rus_setup', '=', 'yes'), ('nd_rus_schedule_1914', '=', 'yes')])
        else:  # the later scenarios
            held = holders(start)
            self.lost, self.taken = ({s for s in STATES if (OWNER[s] == 'SOV') == mine and (held[s] == 'SOV') != mine} for mine in (True, False))
            self.wars, self.casualties = {'GER', 'AUS', 'TUR', 'BUL'}, 2 * (start - DAY0).days
            self.run([(f'nd_scenario_{start.year}_sov', '=', 'yes')])

    def owns(self, s):
        owner = OWNER[s]
        return (owner == 'SOV' and s not in self.lost) or s in self.taken

    def num(self, x):
        return float(self.vars.get(x, 0) if re.match('[a-z]', x) else x)

    def cmp(self, a, op, b):
        return {'=': a == b, '<': a < b, '>': a > b}[op]

    def test(self, b):
        return all(self.one(*x) for x in b)

    def one(self, k, op, v):
        if k in ('AND', 'custom_trigger_tooltip'):
            return self.test([x for x in v if x[0] != 'tooltip'])
        if k == 'OR': return any(self.one(*x) for x in v)
        if k == 'NOT': return not any(self.one(*x) for x in v)
        if k == 'date': return self.cmp(self.day, op, datetime.date(*map(int, v.split('.'))))
        if k == 'has_country_flag': return v in self.flags
        if k == 'has_idea': return v in self.ideas
        if k == 'has_completed_focus': return v[len(P):] in self.done
        if k == 'controls_state': return self.owns(v)
        if k == 'has_war_with': return v in self.wars
        if k == 'has_war': return bool(self.wars) == (v == 'yes')
        if k == 'casualties_k': return self.cmp(self.casualties, op, float(v))
        if k == 'has_manpower': return False
        if k == 'is_historical_focus_on': return True
        if k == 'check_variable': return all(self.cmp(self.num(a), o, self.num(c)) for a, o, c in v)
        if k == 'ROM': return 'ROM' in self.flags
        if k == 'has_global_flag': return v in self.world
        # The countries of civil_war.py do not exist here, check_1917.py plays them.
        if k == 'country_exists' or k in NEW: return False
        if k in ('is_in_faction', 'is_faction_leader'): return ('nd_civ_left' not in self.world) == (v == 'yes')
        if k in ('SER', 'ITA', 'GER', 'AUS', 'TUR', 'BUL', 'POL'): return False
        if k in STATES: return False  # building checks inside a state
        raise ValueError(f'unknown trigger {k}')

    def run(self, b):
        chain = False
        for k, _, v in b:
            if k in ('if', 'else_if', 'else'):
                if k == 'if': chain = False
                if not chain and self.test(get(v, 'limit', [])):
                    chain = True
                    self.run([x for x in v if x[0] != 'limit'])
            elif k == 'hidden_effect': self.run(v)
            elif k == 'unlock_national_focus': self.done[v[len(P):]] = self.day
            elif k == 'set_country_flag': self.flags.add(v)
            elif k == 'leave_faction': self.world.add('nd_civ_left')
            elif k == 'set_global_flag': self.world.add(v)
            elif k == 'add_ideas': self.ideas |= {v} if isinstance(v, str) else {x for x, _, _ in v}
            elif k == 'remove_ideas': self.ideas.discard(v)
            elif k == 'swap_ideas': self.ideas.discard(get(v, 'remove_idea')); self.ideas.add(get(v, 'add_idea'))
            elif k in ('set_variable', 'set_temp_variable'): self.vars[v[0][0]] = self.num(v[0][2])
            elif k in ('add_to_variable', 'add_to_temp_variable'): self.vars[v[0][0]] = self.num(v[0][0]) + self.num(v[0][2])
            elif k == 'clamp_variable':
                n = get(v, 'var'); self.vars[n] = min(max(self.num(n), float(get(v, 'min'))), float(get(v, 'max')))
            elif k == 'country_event': self.queue.append((self.day + datetime.timedelta(int(get(v, 'days', 0))), get(v, 'id')))
            elif k in EFFECT and v == 'yes': self.run(EFFECT[k])

    def fire(self):
        while any(d <= self.day for d, _ in self.queue):
            i = next(i for i, (d, _) in enumerate(self.queue) if d <= self.day)
            e = EVENT[self.queue.pop(i)[1]]
            if get(e, 'title'): self.log.append((self.day, get(e, 'id')))
            self.run(get(e, 'immediate', []))
            opts = [v for k, _, v in e if k == 'option']
            if opts: self.run(opts[0])

    def open(self, k):
        f = FOCUS[k]
        if k in self.done: return False
        if any(x[2][len(P):] in self.done for key, _, b in f if key == 'mutually_exclusive' for x in b): return False
        if any(not any(x[2][len(P):] in self.done for x in b) for key, _, b in f if key == 'prerequisite'): return False
        return self.test(get(f, 'available', []))

    def choose(self):
        ready = [k for k in FOCUS if self.open(k)]
        if self.plan: return next((k for k in self.plan if k in ready), None)
        planned = next((k for k in PLAN if k in ready), None)
        if planned: return planned
        def weight(k):
            w = get(FOCUS[k], 'ai_will_do')
            return all(self.test([x for x in m if x[0] != 'factor']) is False for key, _, m in w if key == 'modifier')
        return next((k for k in ready if weight(k)), None)

    def play(self, until=datetime.date(1918, 6, 1)):
        while self.day < until:
            changed = False
            for when, what, names in self.course:
                if when == self.day:
                    ids = {ID[n] for n in names if n in ID}
                    if what == 'lose': self.lost |= ids; self.taken -= ids; changed = True
                    if what == 'take': self.taken |= ids; self.lost -= ids; changed = True
                    if what == 'war': self.wars |= set(names)
                    if what == 'flag': self.flags |= set(names)
            if changed: self.run([('nd_rus_check_front', '=', 'yes')])
            if self.day.day == 1: self.run([('nd_rus_monthly', '=', 'yes')])
            self.casualties += 2
            self.fire()
            if self.current and not self.test(get(FOCUS[self.current], 'available', [])): self.current = None
            if not self.current and self.day >= self.idle_until:
                self.current = self.choose()
                if self.current: self.left = int(get(FOCUS[self.current], 'cost')) * 7
            elif self.current:
                self.left -= 1
                if not self.left:
                    self.done[self.current] = self.day; k = self.current; self.current = None
                    self.run(get(FOCUS[k], 'completion_reward', []))
                    self.fire()
            if self.day == datetime.date(1917, 3, 7): self.before_march = (self.vars['nd_rus_tension'], self.vars['nd_rus_army_trust'])
            self.day += datetime.timedelta(1)
        return self


sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import civil_war
from conditions import CITIES
ID = {n: str(i) for n, i in CITIES.items()}
OWNER = {get(s, 'id'): get(get(s, 'history'), 'owner') for k, _, s in load('history/states/*.txt') if k == 'state'}
HISTORY = {get(s, 'id'): get(s, 'history') for k, _, s in load('history/states/*.txt') if k == 'state'}
NEW = set(civil_war.COUNTRIES)


def holders(start):
    """Who holds the states on this day: the dated blocks of the state files add up."""
    held = dict(OWNER)
    for sid, body in HISTORY.items():
        for key, _, dated in body:
            if re.fullmatch(r'\d+\.\d+\.\d+', key) and datetime.date(*map(int, key.split('.'))) < start:
                held[sid] = get(dated, 'controller', get(dated, 'owner', held[sid]))
    return held


err = []
raw = open(R + 'common/national_focus/nd_rus_focus.txt', encoding='utf-8-sig').read()
if re.search(r'\bdate\b', raw): err.append('a focus still depends on a date')
for path in glob.glob(R + 'common/**/nd_rus_*.txt', recursive=True):
    for s in re.findall(r'controls_state = (\d+)', open(path, encoding='utf-8-sig').read()):
        if s not in STATES: err.append(f'{os.path.basename(path)}: no state {s}')

scripts = ''.join(open(p, encoding='utf-8-sig').read() for d in ('common', 'events') for p in glob.glob(R + d + '/**/*.txt', recursive=True))
unset = set(re.findall(r'has_country_flag = (nd_\w+)', scripts)) - set(re.findall(r'set_country_flag = (?:\{ flag = )?(nd_\w+)', scripts))
if unset: err.append(f'flags never set: {unset}')

D = datetime.date
TURKEY = (D(1914, 10, 29), 'war', ['TUR']); ROMANIA = (D(1916, 8, 27), 'flag', ['ROM'])
POLAND = ['Варшава', 'Ивангород', 'Люблин', 'Ломжа', 'Белосток', 'Модлин', 'Осовец', 'Лодзь', 'Холм']
FORTS = ['Ковно', 'Брест-Литовск', 'Вильно', 'Либава', 'Митава', 'Шавли']
COURSES = {
    'historical': [(D(1914, 9, 3), 'take', ['Львов', 'Тарнополь']), TURKEY, (D(1914, 12, 6), 'lose', ['Лодзь']),
                   (D(1915, 5, 8), 'lose', ['Либава']), (D(1915, 6, 22), 'lose', ['Львов']), (D(1915, 8, 5), 'lose', POLAND),
                   (D(1915, 8, 20), 'lose', FORTS), ROMANIA, (D(1917, 9, 3), 'lose', ['Рига'])],
    'victorious': [(D(1914, 9, 3), 'take', ['Львов', 'Тарнополь']), TURKEY, ROMANIA],
    'static front': [TURKEY],
    'early collapse': [TURKEY, (D(1914, 9, 1), 'lose', POLAND + FORTS), (D(1915, 3, 1), 'lose', ['Луцк', 'Ровно', 'Рига'])],
}
# focuses that every course of the war must be able to reach before March 1917
KEY = 'rebuild_army special_council shell_program ministry_of_trust responsible_ministry sturmer_cabinet okhrana petrograd_garrison'.split()


def path_to(goal, seen=()):
    """Shortest list of focuses that leads to the goal, first options first."""
    out = []
    for key, _, b in FOCUS[goal]:
        if key == 'prerequisite':
            out.append(min((path_to(x[2][len(P):]) for x in b), key=len))
    return [y for i, y in enumerate(sum(out, [])) if y not in sum(out, [])[:i]] + [goal]


for name, course in COURSES.items():
    g = Game(course).play()
    print(f'\n{name}: {len(g.done)} focuses, tension and trust before March 1917:', *g.before_march)
    if name == 'historical' or '-v' in sys.argv:
        print('  events:', ', '.join(f'{e[7:]} {d:%m.%Y}' for d, e in g.log))
        print('  focuses:', ', '.join(f'{k} {d:%m.%Y}' for k, d in g.done.items()))
    if name == 'historical' and 'nd_rus_february_happened' not in g.flags: err.append('historical course: no revolution')
    if 'rebuild_army' not in g.done: err.append(f'{name}: AI never reaches rebuild_army')
    for goal in KEY:
        # army branch: any of the alternatives will do
        plans = [path_to(goal)]
        if goal == 'petrograd_garrison':  # needs army trust, so the shells come first
            plans = [['general_mobilization', 'galicia_first', 'war_economy', 'private_industry', 'foreign_orders', 'special_council', 'shell_program'] + plans[0]]
        if goal == 'rebuild_army':
            plans = [['general_mobilization', 'galicia_first', 'warsaw_ivangorod', a, b, c, goal]
                     for a in ('carpathian_battle', 'strategic_defence') for b in ('great_retreat', 'hold_fortresses') for c in ('tsar_stavka',)]
        if not any(goal in Game(course, p).play(D(1917, 3, 1)).done for p in plans): err.append(f'{name}: {goal} cannot be reached')
# The empire can be saved, but only when the work starts in 1915.
SAVE = '''sacred_union general_mobilization galicia_first war_economy private_industry rail_order foreign_orders prohibition special_council
progressive_bloc zemgor shell_program rolling_stock ministry_of_trust responsible_ministry land_for_soldiers grain_levy'''.split()
for name in ('historical', 'victorious', 'static front'):
    early, late = (Game(COURSES[name], SAVE, start).play(D(1917, 4, 1)) for start in (DAY0, D(1916, 3, 1)))
    print(f'saving the empire, {name}: tension {early.before_march[0]:.0f} from 1914, {late.before_march[0]:.0f} from March 1916')
    if 'nd_rus_february_averted' not in early.flags: err.append(f'{name}: the revolution cannot be averted')
    if 'nd_rus_february_averted' in late.flags: err.append(f'{name}: the revolution is averted without preparation')
# The later scenarios begin where the historical course arrives, and go on without a halt.
RIGA = (D(1917, 9, 3), 'lose', ['Рига'])
for start, ahead in ((DAY1916, [ROMANIA, RIGA]), (DAY1917, [RIGA])):
    year = start.year
    told, made = Game(COURSES['historical']).play(start), Game([], start=start)
    for what in ('flags', 'ideas'):
        odd = {x for x in getattr(told, what) ^ getattr(made, what) if not x.startswith('ND_staff_') and x != 'ROM'}  # officers are not part of the tree
        if odd: err.append(f'{year}: {what} {odd}')
    if set(told.done) != set(made.done): err.append(f'{year}: focuses {set(told.done) ^ set(made.done)}')
    for name in ('nd_rus_tension', 'nd_rus_army_trust', 'nd_rus_war_months'):
        if abs(told.vars[name] - made.vars[name]) > 5: err.append(f'{year}: {name} {made.vars[name]}, history {told.vars[name]}')
    g = Game(ahead, start=start).play()
    later = [d for d in g.done.values() if d > start]
    print(f'\n{year}: {len(later)} more focuses, tension and trust before March 1917:', *g.before_march)
    print('  events:', ', '.join(f'{e[3:]} {d:%m.%Y}' for d, e in g.log))
    if year == 1917: print('  focuses:', ', '.join(f'{k} {d:%d.%m.%Y}' for k, d in g.done.items() if d > start))
    if year == 1916 and len([d for d in later if d < D(1917, 3, 1)]) < 8: err.append('1916: AI stops')
    if year == 1917 and len(later) < 8: err.append('1917: AI stops')
    for flag in ('february', 'october'):
        if f'nd_rus_{flag}_happened' not in g.flags: err.append(f'{year}: no {flag} revolution')
    if any(d < start + datetime.timedelta(5) for d, _ in g.log): err.append(f'{year}: events of the past fire again')
print('\nerrors:', err)
sys.exit(bool(err))

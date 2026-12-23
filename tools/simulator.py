"""A small interpreter of the generated scripts: several countries play their focus trees in one world.

Used by check_trees.py and check_1917.py. The first command line argument is the folder of the mod.
A course is a list of (day, what, names): what happens in the war without any script.
"""
import datetime, glob, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from conditions import CITIES

args = [a for a in sys.argv[1:] if a != '-v']
R = (args[0] if args else os.path.dirname(os.path.dirname(os.path.abspath(__file__))) + '/november_dawn') + '/'
TAGS = ('GER', 'AUS', 'SER', 'ROM', 'BUL', 'ITA')
LATER = ('SOV', 'WRS', 'UKR')  # trees that only check_1917.py plays
LOW = {t: 'nd_' + t.lower() for t in TAGS + LATER} | {'SOV': 'nd_rus'}
NEW = {'WRS', 'UKR', 'FIN', 'POL', 'EST', 'LAT', 'LIT'}  # they appear after October 1917, civil_war.py
COUNTRIES = {'GER', 'AUS', 'SER', 'SOV', 'TUR', 'BUL', 'ROM', 'ITA', 'MNT'} | NEW
D, DAY = datetime.date, datetime.timedelta(1)
START, START_1916, START_1917 = D(1914, 8, 6), D(1916, 1, 1), D(1917, 3, 1)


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


def every(b, k):
    return [v for key, _, v in b if key == k]


FOCUS, PLAN = {}, {}
for t in TAGS + LATER:
    tree = get(load(f'common/national_focus/{LOW[t]}_focus.txt'), 'focus_tree')
    FOCUS[t] = {get(f, 'id'): f for f in every(tree, 'focus')}
    PLAN[t] = [k for k, _, _ in get(load(f'common/ai_strategy_plans/{LOW[t]}_plans.txt')[0][2], 'ai_national_focuses')]
EFFECT = {k: v for k, _, v in load('common/scripted_effects/*.txt')}
EVENT = {get(e, 'id'): e for k, _, e in load('events/*.txt') if k == 'country_event'}
OWNER = {get(s, 'id'): get(get(s, 'history'), 'owner') for k, _, s in load('history/states/*.txt') if k == 'state'}

STATE = {get(s, 'id'): get(s, 'history') for k, _, s in load('history/states/*.txt') if k == 'state'}


def on_the_day(start):
    """Owners and holders of the states: the dated blocks of the state files add up."""
    owner, holder = dict(OWNER), dict(OWNER)
    for sid, body in STATE.items():
        for key, _, dated in body:
            if re.fullmatch(r'\d+\.\d+\.\d+', key) and D(*map(int, key.split('.'))) < start:
                owner[sid] = get(dated, 'owner', owner[sid])
                holder[sid] = get(dated, 'controller', get(dated, 'owner', holder[sid]))
    return owner, holder


# Effects without influence on the course of the tree. Anything outside this list is a typo or needs a look.
INERT = set('''add_political_power add_stability add_war_support add_command_power army_experience air_experience add_manpower add_popularity
add_equipment_to_stockpile add_tech_bonus add_opinion_modifier custom_effect_tooltip recruit_character promote_character set_politics set_cosmetic_tag
release name ai_chance log retire_character add_field_marshal_role add_corps_commander_role set_capital load_focus_tree inherit_technology
transfer_units_fraction delete_units give_military_access add_offsite_building add_research_slot drop_cosmetic_tag every_state set_nationality picture trigger ENG FRA'''.split())
# Regiments of neutrals.py: they do not change the course of a tree.
INERT |= {'nd_1914_mobilise_italy', 'nd_1914_mobilise_bulgaria', 'nd_1914_austrian_frontier_guard'}
STATE_EFFECTS = {'add_extra_state_shared_building_slots', 'add_building_construction', 'create_unit', 'add_core_of', 'add_claim_by'}


class World:
    def __init__(self, course, plans=None, peace=False, start=START, tags=TAGS):
        self.course, self.plans, self.peace = course, plans or {}, peace
        self.day, self.tags = start, tags
        self.control, self.owner = dict(OWNER), dict(OWNER)
        self.flags = {t: set() for t in COUNTRIES}
        self.ideas = {t: {} for t in COUNTRIES}  # idea -> last day
        self.vars, self.queue, self.log = {}, [], []
        self.done = {t: {} for t in tags}
        self.current = {t: None for t in tags}
        self.left = dict.fromkeys(tags, 0)
        self.idle = dict.fromkeys(tags, 0)
        self.capitulated, self.world, self.losses, self.root = set(), set(), 0, None
        self.dirty = True  # something has changed since the countries last looked at their trees
        self.side = {'SOV': 'E', 'SER': 'E', 'MNT': 'E', 'GER': 'C', 'AUS': 'C'}
        self.wars = {frozenset(p) for p in (('AUS', 'SER'), ('GER', 'SOV'), ('AUS', 'SOV'), ('AUS', 'MNT'), ('GER', 'SER'))}
        if start == START:
            for t in tags: self.root = t; self.run([(f'{LOW[t]}_setup', '=', 'yes')], t)
            self.run([x for x in EFFECT['nd_1914_neutrals_schedule'] if x[0] == 'ROM'], 'SOV')
        else:  # the later scenarios
            self.owner, self.control = on_the_day(start)
            self.side |= {'ITA': 'E', 'TUR': 'C', 'BUL': 'C'}
            if start == START_1917: self.side['ROM'] = 'E'
            self.side = {t: x for t, x in self.side.items() if self.exists(t)}
            self.wars = {frozenset((a, b)) for a, x in self.side.items() for b, y in self.side.items() if x < y}
            self.losses = 2 * (start - START).days
            for t in tags:
                self.root = t
                if self.exists(t): self.run([(f'nd_scenario_{start.year}_{t.lower()}', '=', 'yes')], t)

    def exists(self, tag): return tag in self.owner.values()

    def at_war(self, a, b=None):
        return frozenset((a, b)) in self.wars if b else any(a in w for w in self.wars)

    def num(self, x):
        return float(self.vars.get(x, 0) if re.match('[a-z]', x) else x)

    def test(self, b, tag, frm=None):
        return all(self.one(k, op, v, tag, frm) for k, op, v in b)

    def one(self, k, op, v, tag, frm):
        if k in ('AND', 'custom_trigger_tooltip'): return self.test([x for x in v if x[0] != 'tooltip'], tag, frm)
        if k == 'OR': return any(self.one(*x, tag, frm) for x in v)
        if k == 'NOT': return not any(self.one(*x, tag, frm) for x in v)
        if k in COUNTRIES or k in OWNER: return self.test(v, k, tag)
        if k == 'is_owned_by': return self.owner[tag] == v
        if k == 'is_controlled_by': return self.control[tag] == v
        if k == 'FROM': return self.test(v, frm, tag)
        if k == 'has_country_flag': return v in self.flags[tag]
        if k == 'has_idea': return v in self.ideas[tag]
        if k == 'has_completed_focus': return v in self.done.get(tag, ())
        if k == 'controls_state': return self.control[v] == tag
        if k == 'has_war_with': return self.at_war(tag, v)
        if k == 'has_war': return self.at_war(tag) == (v == 'yes')
        if k == 'has_capitulated': return (tag in self.capitulated) == (v == 'yes')
        if k == 'country_exists': return self.exists(v)
        if k == 'exists': return self.exists(tag) == (v == 'yes')
        if k == 'has_global_flag': return v in self.world
        if k == 'date': return {'<': self.day < D(*map(int, v.split('.'))), '>': self.day > D(*map(int, v.split('.')))}[op]
        if k == 'casualties_k': return self.losses > float(v)
        if k in ('has_manpower', 'any_controlled_state', 'free_building_slots', 'has_character', 'has_template'): return False
        if k == 'is_in_faction': return (tag in self.side) == (v == 'yes')
        if k == 'is_in_faction_with': return tag in self.side and self.side.get(v) == self.side[tag]
        if k == 'is_faction_leader': return (tag in ('SOV', 'GER')) == (v == 'yes')
        if k == 'is_historical_focus_on': return True
        if k == 'check_variable': return all({'=': x == y, '<': x < y, '>': x > y}[o] for a, o, c in v for x, y in [(self.num(a), self.num(c))])
        if tag in OWNER: return False  # buildings of a state
        raise ValueError(f'unknown trigger {k}')

    def run(self, b, tag, frm=None):
        chain = False
        for k, _, v in b:
            if k in ('if', 'else_if', 'else'):
                if k == 'if': chain = False
                if not chain and self.test(get(v, 'limit', []), tag, frm):
                    chain = True
                    self.run([x for x in v if x[0] != 'limit'], tag, frm)
            elif k == 'hidden_effect': self.run(v, tag, frm)
            elif k == 'unlock_national_focus': self.done[tag][v] = self.day
            elif k == 'set_country_flag': self.flags[tag].add(v)
            elif k == 'clr_country_flag': self.flags[tag].discard(v)
            elif k == 'set_global_flag': self.world.add(v)
            elif k == 'annex_country':
                gone = get(v, 'target')
                self.owner = {s: tag if o == gone else o for s, o in self.owner.items()}
                self.control = {s: tag if o == gone else o for s, o in self.control.items()}
                self.wars = {w for w in self.wars if gone not in w}
            elif k == 'swap_ideas': self.ideas[tag].pop(get(v, 'remove_idea'), None); self.ideas[tag][get(v, 'add_idea')] = D.max
            elif k == 'transfer_state': self.owner[v] = self.control[v] = tag
            elif k == 'add_to_faction': self.side[v] = self.side[tag]
            elif k == 'add_ideas':
                for i in [v] if isinstance(v, str) else [x for x, _, _ in v]: self.ideas[tag][i] = D.max
            elif k == 'add_timed_idea': self.ideas[tag][get(v, 'idea')] = self.day + DAY * int(get(v, 'days'))
            elif k == 'remove_ideas': self.ideas[tag].pop(v, None)
            elif k in ('set_variable', 'set_temp_variable'): self.vars[v[0][0]] = self.num(v[0][2])
            elif k in ('add_to_variable', 'add_to_temp_variable'): self.vars[v[0][0]] = self.num(v[0][0]) + self.num(v[0][2])
            elif k == 'clamp_variable':
                n = get(v, 'var'); self.vars[n] = min(max(self.num(n), float(get(v, 'min'))), float(get(v, 'max')))
            elif k == 'country_event': self.queue.append((self.day + DAY * int(get(v, 'days', 0)), get(v, 'id'), tag, self.root))
            elif k == 'white_peace': self.wars.discard(frozenset((tag, v)))
            elif k == 'declare_war_on': self.wars.add(frozenset((tag, get(v, 'target'))))
            elif k == 'leave_faction': self.side.pop(tag, None)
            elif k == 'set_faction_leader': pass
            elif k in COUNTRIES: self.run(v, k, tag)
            elif k == 'FROM': self.run(v, frm, tag)
            elif k in OWNER:
                # tools/unit_templates.py puts `TAG = { nd_template_TAG_1 = yes }` before a new unit
                bad = {x for x, _, y in v if not (x in COUNTRIES and all(e.startswith('nd_template_') for e, _, _ in y))} - STATE_EFFECTS
                if bad: raise ValueError(f'unknown state effect {bad}')
            elif k in EFFECT and v == 'yes': self.run(EFFECT[k], tag, frm)
            elif k not in INERT: raise ValueError(f'unknown effect {k}')

    def fire(self):
        while True:
            i = next((i for i, q in enumerate(self.queue) if q[0] <= self.day), None)
            if i is None: return
            _, id, tag, frm = self.queue.pop(i)
            if not re.match('nd_civ|' + '|'.join(LOW[t] for t in self.tags), id) or not self.exists(tag): continue
            e = EVENT[id]
            self.log.append((self.day, id))
            self.dirty = True
            self.root = tag  # FROM of the events that this one sends
            self.run(get(e, 'immediate', []), tag, frm)
            opts = every(e, 'option')
            # `peace`: the unlikely answers, an enemy who accepts peace and a republic in Sofia
            unlikely = self.peace if id == 'nd_bul.3' else id in ('nd_ger.30', 'nd_aus.30', 'nd_ita.30', 'nd_bul.30') and not self.peace
            if opts: self.run(opts[unlikely], tag, frm)

    def open(self, k, t):
        f, done = FOCUS[t][k], self.done[t]
        if k in done or t in self.capitulated and get(f, 'available_if_capitulated') != 'yes': return False
        if any(x in done for b in every(f, 'mutually_exclusive') for x in every(b, 'focus')): return False
        if any(not any(x in done for x in every(b, 'focus')) for b in every(f, 'prerequisite')): return False
        return self.test(get(f, 'available', []), t)

    def choose(self, t):
        ready = [k for k in FOCUS[t] if self.open(k, t)]
        if t in self.plans: return next((k for k in self.plans[t] if k in ready), None)
        planned = next((k for k in PLAN[t] if k in ready), None)
        if planned: return planned
        return next((k for k in ready if not any(self.test([x for x in m if x[0] != 'factor'], t) for m in every(get(FOCUS[t][k], 'ai_will_do'), 'modifier'))), None)

    def play(self, until=D(1919, 6, 1)):
        while self.day < until:
            changed = False
            for when, what, names in self.course:
                if when != self.day: continue
                self.dirty = True
                if what == 'flag': self.flags['SOV'].add(names)
                elif what == 'peace': self.wars = {w for w in self.wars if names not in w}; self.side.pop(names, None)
                elif what == 'war':
                    a, side, foes = names
                    if f'nd_{a.lower()}_chosen' in self.flags[a]: continue  # it has made its choice in the tree
                    self.side[a] = side
                    self.wars |= {frozenset((a, b)) for b in foes if b in self.side}
                    # the event of neutrals.py calls the same effect as the focus
                    if a in self.tags: self.run([(f"nd_{a.lower()}_enter_{'entente' if side == 'E' else 'central'}", '=', 'yes')], a)
                elif what == 'fall': self.capitulated.add(names); changed = True
                elif what == 'free': self.capitulated.discard(names)
                else:
                    for n in names: self.control[str(CITIES[n])] = what
                    changed = True
            for t in self.tags:
                if any(d <= self.day for d in self.ideas[t].values()):
                    self.ideas[t] = {i: d for i, d in self.ideas[t].items() if d > self.day}
                    self.dirty = True
                if not self.exists(t): continue
                self.root = t
                if changed: self.run([(LOW[t] + ('_check_front' if t == 'SOV' else '_check_events'), '=', 'yes')], t)
                if self.day.day == 1: self.run([(LOW[t] + '_monthly', '=', 'yes')], t)
            if 'nd_civ_started' in self.world and (changed or self.day.day == 1):  # as in nd_civ_on_actions.txt
                self.root = 'SOV'
                self.run([('nd_civ_check', '=', 'yes')], 'SOV')
                if 'nd_ger_revolution' in self.flags['GER'] and 'nd_civ_borderlands' not in self.world: self.run([('nd_civ_new_states', '=', 'yes')], 'GER')
            if self.day.day == 1: self.dirty = True
            self.fire()
            look, self.dirty = self.dirty, False
            for t in self.tags:
                if not self.exists(t): continue
                self.root = t
                c = self.current[t]
                if look and c and not self.test(get(FOCUS[t][c], 'available', []), t): c = self.current[t] = None
                if not c:
                    c = self.current[t] = self.choose(t) if look else None
                    self.idle[t] += not c
                    if c: self.left[t] = int(get(FOCUS[t][c], 'cost')) * 7
                else:
                    self.left[t] -= 1
                    if not self.left[t]:
                        self.done[t][c] = self.day; self.current[t] = None
                        self.run(get(FOCUS[t][c], 'completion_reward', []), t)
                        self.fire()
                        look = self.dirty = True
            self.losses += 2
            self.day += DAY
        return self


TURKEY = (D(1914, 10, 29), 'war', ('TUR', 'C', ['SOV']))
ITALY = (D(1915, 5, 23), 'war', ('ITA', 'E', ['AUS']))
BULGARIA = (D(1915, 10, 14), 'war', ('BUL', 'C', ['SER']))
ROMANIA = (D(1916, 8, 27), 'war', ('ROM', 'E', ['AUS', 'GER', 'BUL']))
OCTOBER = [(D(1917, 3, 8), 'flag', 'nd_rus_february_happened'), (D(1917, 11, 7), 'flag', 'nd_rus_october_happened')]
HISTORY = [
    (D(1914, 8, 20), 'SOV', ['Гумбиннен', 'Инстербург']), (D(1914, 9, 3), 'SOV', ['Львов', 'Тарнополь', 'Броды', 'Стрый']), (D(1914, 9, 13), 'GER', ['Гумбиннен', 'Инстербург']),
    TURKEY, (D(1914, 12, 2), 'AUS', ['Белград', 'Ужице']), (D(1914, 12, 15), 'SER', ['Белград', 'Ужице']), (D(1915, 3, 22), 'SOV', ['Перемышль']),
    (D(1915, 5, 8), 'GER', ['Либава']), ITALY, (D(1915, 6, 3), 'AUS', ['Перемышль', 'Стрый']), (D(1915, 6, 22), 'AUS', ['Львов', 'Броды']),
    (D(1915, 8, 1), 'GER', ['Митава']), (D(1915, 8, 5), 'GER', ['Варшава', 'Люблин', 'Ивангород']), (D(1915, 8, 18), 'GER', ['Ковно']), (D(1915, 9, 18), 'GER', ['Вильно']),
    (D(1915, 10, 9), 'AUS', ['Белград', 'Ужице']), BULGARIA, (D(1915, 11, 5), 'BUL', ['Ниш', 'Приштина']), (D(1915, 11, 6), 'AUS', ['Крагуевац']), (D(1915, 11, 25), 'fall', 'SER'),
    ROMANIA, (D(1916, 9, 6), 'BUL', ['Силистрия']), (D(1916, 10, 22), 'BUL', ['Констанца']), (D(1916, 11, 21), 'GER', ['Крайова']),
    (D(1916, 12, 6), 'GER', ['Плоешти', 'Бухарест']), (D(1916, 12, 22), 'BUL', ['Тулча']), *OCTOBER, (D(1917, 9, 3), 'GER', ['Рига']), (D(1917, 10, 28), 'AUS', ['Удине']), (D(1918, 3, 3), 'peace', 'SOV'),
    (D(1918, 11, 1), 'ITA', ['Удине']), (D(1918, 11, 3), 'ITA', ['Триест']), (D(1918, 11, 1), 'SER', ['Белград', 'Крагуевац', 'Ниш', 'Ужице', 'Приштина']), (D(1918, 11, 1), 'free', 'SER')]

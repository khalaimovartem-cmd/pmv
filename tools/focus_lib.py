"""Shared builder of the national focus trees of all countries except Russia.

The trees themselves are in focus_<tag>.py, gen_trees.py writes them.
States are named by city (data/map/cities.csv). No focus may depend on a calendar date.
"""
import csv, os, re
from conditions import city
import portraits

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = ROOT + '/build/focus/november_dawn'
ICON = 'GFX_goal_generic_'
MEN, WORK, MORALE = 'generic_manpower_bonus', 'generic_production_bonus', 'generic_morale_bonus'


def lines(*parts):
    return '\n'.join(p for p in parts if p)


def pretty(text):
    out, depth = [], 0
    for line in text.split('\n'):
        line = line.strip()
        closing = line.startswith('}')
        depth -= closing
        if line: out.append('\t' * depth + line)
        code = line.split('#')[0]
        depth += code.count('{') - code.count('}') + closing
    assert depth == 0, (depth, text[:300])
    return '\n'.join(out) + '\n'


# Sprites of the event pictures come from the chronicle; an event names one only if it exists.
_gfx = ROOT + '/november_dawn/interface/nd_chronicle.gfx'
SPRITES = set(re.findall(r'"(GFX_\w+)"', open(_gfx, encoding='utf-8-sig').read())) if os.path.exists(_gfx) else set()


def write(path, text, bom=False):
    path = f'{OUT}/{path}'
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8-sig' if bom else 'utf-8', newline='\n') as f:
        f.write(text)


# ---- effects that need no country
pp = lambda v: f'add_political_power = {v}'
stab = lambda v: f'add_stability = {v}'
ws = lambda v: f'add_war_support = {v}'
cp = lambda v: f'add_command_power = {v}'
xp = lambda v: f'army_experience = {v}'
mp = lambda v: f'add_manpower = {v}'
pop = lambda ideology, v: f'add_popularity = {{ ideology = {ideology} popularity = {v} }}'


def when(limit, *effects):
    return f'if = {{\nlimit = {{\n{limit}\n}}\n' + lines(*effects) + '\n}'


# ---- triggers
def controls(name):
    return f'controls_state = {city(name)}'


def russia_holds(name):
    return f'SOV = {{ {controls(name)} }}'


def any_of(*scripts):
    return 'OR = {\n' + '\n'.join('AND = {\n' + s + '\n}' if '\n' in s and not s.startswith('OR') else s for s in scripts) + '\n}'


def none_of(*scripts):
    return '\n'.join(f'NOT = {{ {s} }}' for s in scripts)


class Tree:
    def __init__(self, tag, country, variable, variable_name, growth_is_bad, start, show_x):
        self.tag, self.country = tag, country
        self.low = 'nd_' + tag.lower()
        self.P = f'ND_{tag}_'
        self.var, self.var_name, self.bad, self.start, self.show_x = f'{self.low}_{variable}', variable_name, growth_is_bad, start, show_x
        self.focuses, self.ideas, self.events, self.loc, self.opinions = {}, {}, [], {}, {}
        self.effects, self.onces, self.start_ideas, self.monthly, self.plan = '', [], [], '', []
        self.characters, self.decisions, self.flags, self.crisis_text = '', '', {}, ''
        self.months = f'{self.low}_war_months'
        self.age = None  # a neutral country counts the months of the European war too, see count_from_1914()
        self._tips = {}
        self.name = None  # focus being defined
        self.closed_by = None  # flag that closes the ordinary branches

    # ---- triggers with a Russian tooltip
    def tip(self, text, script):
        if text not in self._tips:
            self._tips[text] = f'{self.low}_need_{len(self._tips) + 1}'
            self.loc[self._tips[text]] = text
        return f'custom_trigger_tooltip = {{\ntooltip = {self._tips[text]}\n{script}\n}}', text

    def happened(self, flag, title):
        return self.tip(f'Произошло событие «{title}»', f'has_country_flag = {self.low}_{flag}')

    def after(self, months):
        return f'check_variable = {{ {self.months} > {months - 1} }}'

    def count_from_1914(self):
        self.age = f'{self.low}_europe_months'

    def clock(self, months):
        """The European war has lasted this long, whether or not the country takes part."""
        return f'check_variable = {{ {self.age} > {months - 1} }}'

    def level(self, value):
        return f'check_variable = {{ {self.var} > {value - 1} }}'

    def holds(self, *names):
        if len(names) == 1: return controls(names[0]), names[0] + ' под контролем'
        return self.tip('Под контролем хотя бы один город: ' + ', '.join(names), any_of(*map(controls, names)))

    def russia_lost(self, *names):
        text = f'Россия не удерживает город {names[0]}' if len(names) == 1 else 'Россия потеряла хотя бы один город: ' + ', '.join(names)
        return self.tip(text, any_of(*(none_of(russia_holds(n)) for n in names)))

    def war(self, tag, name):
        return f'has_war_with = {tag}', 'война: ' + name

    # ---- effects
    def idea(self, id, name, desc, mods, pic=MORALE, start=False):
        self.ideas[self.P + id] = (mods, None, pic)
        self.loc[self.P + id], self.loc[self.P + id + '_desc'] = name, desc
        if start: self.start_ideas.append(self.P + id)

    def _own(self, suffix, mods, target, pic):
        id = f'{self.P}{self.name}{suffix}'
        self.ideas[id] = (mods, target, pic)
        return id

    def timed(self, days, mods='', against=None, pic=MORALE):
        return f'add_timed_idea = {{ idea = {self._own("_idea", mods, against, pic)} days = {days} }}'

    def lasting(self, mods, pic=MORALE):
        return f'add_ideas = {self._own("_idea", mods, None, pic)}'

    def claims(self, *names): return '\n'.join(f'{city(n)} = {{ add_claim_by = {self.tag} }}' for n in names)
    def cores(self, *names): return '\n'.join(f'{city(n)} = {{ add_core_of = {self.tag} }}' for n in names)

    def annex(self, owners, *names):
        """Takes the districts that still belong to one of the owners."""
        return '\n'.join(when(f'{city(n)} = {{ ' + any_of(*(f'is_owned_by = {o}' for o in owners.split())) + ' }', f'transfer_state = {city(n)}') for n in names)

    def add(self, id): return f'if = {{ limit = {{ NOT = {{ has_idea = {self.P}{id} }} }} add_ideas = {self.P}{id} }}'
    def remove(self, *ids): return '\n'.join(f'if = {{ limit = {{ has_idea = {self.P}{i} }} remove_ideas = {self.P}{i} }}' for i in ids)

    def factory(self, name, kind='arms_factory', n=1):
        s = city(name)
        return when(f'controls_state = {s}', f'{s} = {{ add_extra_state_shared_building_slots = {n} add_building_construction = {{ type = {kind} level = {n} instant_build = yes }} }}')

    def fort(self, name, n=1):
        s = city(name)
        return when(f'controls_state = {s}', f'{s} = {{ add_building_construction = {{ type = bunker level = {n} instant_build = yes province = {{ all_provinces = yes limit_to_border = yes }} }} }}')

    def stock(self, kind, n):
        return f'add_equipment_to_stockpile = {{ type = {kind} amount = {n} producer = {self.tag} }}'

    def rifles(self, n): return self.stock('infantry_equipment_0', n)
    def guns(self, n): return self.stock('artillery_equipment_1', n)
    def trains(self, n): return self.stock('train_equipment_1', n)

    def tech(self, category, uses=1):
        key = f'{self.P}{self.name}_bonus'
        self.loc[key] = 'Исследования: ' + self.title
        return f'add_tech_bonus = {{ name = {key} bonus = 0.5 uses = {uses} category = {category} }}'

    def opinion(self, tags, v):
        m = f'{self.low}_opinion_' + ('plus' if v > 0 else 'minus') + f'_{abs(v)}'
        self.opinions[m] = v
        return '\n'.join(f'if = {{ limit = {{ country_exists = {t} }} {t} = {{ add_opinion_modifier = {{ target = {self.tag} modifier = {m} }} }} }}' for t in tags.split())

    def flag(self, name): return f'set_country_flag = {self.low}_{name}'
    def fire(self, n, days=0, ns=None): return f'country_event = {{ id = {ns or self.low}.{n}' + (f' days = {days}' if days else '') + ' }'
    def note(self, key, text):
        self.loc[f'{self.low}_{key}_tt'] = text
        return f'custom_effect_tooltip = {self.low}_{key}_tt'

    def change(self, v):
        if not v: return ''
        key = f"{self.var}_{'up' if v > 0 else 'down'}_{abs(v)}"
        self.loc[key] = f"{self.var_name}: {'§R' if (v > 0) == self.bad else '§G'}{'+' if v > 0 else '−'}{abs(v)}§!"
        return f'custom_effect_tooltip = {key}\nhidden_effect = {{\nset_temp_variable = {{ {self.low}_change = {v} }}\n{self.low}_change_crisis = yes\n}}'

    # ---- definitions
    def focus(self, id, x, y, weeks, pre, excl, title, desc, rewards, icon, filter, cond=(), v=0, branch=None, ai=None, exile=False):
        """pre: 'a|b;c' means (a or b) and c. rewards: a function that gets the tree. ai: when a historical AI may take a side branch.
        branch: the flag that opens the focus after the ordinary tree is closed."""
        assert id not in self.focuses, id
        self.name, self.title = id, title
        self.loc[self.P + id], self.loc[self.P + id + '_desc'] = title, desc
        body = [r for r in rewards(self) if r]
        if self.P + id + '_idea' in self.ideas:
            self.loc[self.P + id + '_idea'], self.loc[self.P + id + '_idea_desc'] = title, desc
        self.focuses[id] = dict(x=x, y=y, weeks=weeks, pre=[g.split('|') for g in pre.split(';') if g], ex=set(excl.split()), title=title, desc=desc,
                                rewards=body, icon=icon, filter=filter, cond=list(cond), v=v, branch=branch, ai=ai, exile=exile)

    def event(self, n, title, desc, options, immediate='', hidden=False, picture=''):
        """options: (text, effect, ai weight)."""
        id = f'{self.low}.{n}'
        text = f'country_event = {{\nid = {id}\n'
        if hidden:
            self.events.append(text + 'hidden = yes\nis_triggered_only = yes\nimmediate = {\n' + immediate + '\n}\n}')
            return
        self.loc[id + '.t'], self.loc[id + '.d'] = title, desc
        text += f'title = {id}.t\ndesc = {id}.d\nis_triggered_only = yes\n'
        if f'GFX_nd_report_{picture}' in SPRITES: text += f'picture = GFX_nd_report_{picture}\n'
        if immediate: text += 'immediate = {\n' + immediate + '\n}\n'
        for letter, (name, effect, ai) in zip('abc', options):
            self.loc[f'{id}.{letter}'] = name
            text += f'option = {{\nname = {id}.{letter}\nai_chance = {{ base = {ai} }}\n{effect}\n}}\n'
        self.events.append(text + '}')

    def once(self, flag, n, limit, title, desc, options, picture=''):
        """An event that comes one time, as soon as the course of the war meets the limit."""
        self.event(n, title, desc, options, picture=picture)
        guard = none_of(f'has_country_flag = {self.closed_by}') if self.closed_by and self.closed_by != f'{self.low}_{flag}' else ''
        self.onces.append(when(lines(none_of(f'has_country_flag = {self.low}_{flag}'), guard, limit), self.flag(flag), self.fire(n)))
        return self.happened(flag, title)

    def leader(self, id, name, ideology):
        """A later leader. build.py recruits them in the history file of the country."""
        self.loc[id] = name
        self.characters += f'''{id} = {{\nname = {id}\nportraits = {{\ncivilian = {{ large = {portraits.sprite(id)} }}\n}}
country_leader = {{\nideology = {ideology}\ntraits = {{ }}\nexpire = "1965.1.1.1"\nid = -1\n}}\n}}\n'''
        return f'promote_character = {id}'

    def decision(self, id, title, desc, cost, effect, cooldown, available='has_war = yes'):
        key = f'{self.low}_{id}'
        self.loc[key], self.loc[key + '_desc'] = title, desc
        self.decisions += f'''{key} = {{\nicon = generic_political_discourse\nallowed = {{ original_tag = {self.tag} }}\navailable = {{\n{available}\n}}
cost = {cost}\ndays_re_enable = {cooldown}\nai_will_do = {{ base = 5 }}\ncomplete_effect = {{\n{effect}\n}}\n}}\n'''

    # ---- output
    def check(self):
        f = self.focuses
        for k, a in f.items():
            for e in a['ex']:
                assert e in f, (k, e)
                f[e]['ex'].add(k)
                assert f[e]['y'] == a['y'], f'{k} and {e} exclude each other on different rows'
            for p in sum(a['pre'], []):
                assert p in f, (k, p)
                assert f[p]['y'] < a['y'], f'{k} is not below {p}'
        cells = sorted((a['y'], a['x'], k) for k, a in f.items())
        for (y, x, k), (y2, x2, k2) in zip(cells, cells[1:]):
            assert y != y2 or x2 - x >= 2, f'{k} and {k2} overlap'
        assert set(self.plan) <= set(f), set(self.plan) - set(f)
        assert len(set(self.plan)) == len(self.plan)

    def write(self):
        self.check()
        P, low, tag = self.P, self.low, self.tag
        s = f'''# Generated by tools/gen_trees.py from tools/focus_{tag.lower()}.py.
focus_tree = {{
id = {low}_focus_tree
country = {{
factor = 0
}}
default = no
continuous_focus_position = {{ x = 50 y = 1500 }}
initial_show_position = {{ x = {self.show_x} y = 0 }}
'''
        for k, a in self.focuses.items():
            s += f"focus = {{\nid = {P}{k}\nicon = {ICON}{a['icon']}\nx = {a['x']}\ny = {a['y']}\ncost = {a['weeks']}\n"
            for g in a['pre']: s += 'prerequisite = { ' + ' '.join(f'focus = {P}{p}' for p in g) + ' }\n'
            if a['ex']: s += 'mutually_exclusive = { ' + ' '.join(f'focus = {P}{e}' for e in sorted(a['ex'])) + ' }\n'
            gate = a['branch'] and f"has_country_flag = {a['branch']}" or self.closed_by and none_of(f'has_country_flag = {self.closed_by}')
            conds = [c for c in [gate] if c] + [c for c, _ in a['cond']]
            if conds: s += 'available = {\n' + '\n'.join(conds) + '\n}\n'
            if a['exile']: s += 'available_if_capitulated = yes\n'
            s += f"search_filters = {{ FOCUS_FILTER_{a['filter']} }}\nai_will_do = {{\nbase = {10 if k in self.plan else 5}\n"
            if k not in self.plan and a['ex']:
                s += 'modifier = {\nfactor = 0\nis_historical_focus_on = yes\n'
                if a['ai']: s += 'NOT = {\nAND = {\n' + a['ai'] + '\n}\n}\n'
                s += '}\n'
            s += '}\ncompletion_reward = {\n' + lines(*a['rewards'], self.change(a['v'])) + '\n}\n}\n'
        write(f'common/national_focus/{low}_focus.txt', pretty(s + '}').replace('\n\tfocus = {', '\n\n\tfocus = {'))

        s = 'ideas = {\ncountry = {\n'
        for k, (mods, target, pic) in self.ideas.items():
            s += f'{k} = {{\npicture = {pic}\nallowed = {{ always = no }}\nallowed_civil_war = {{ always = yes }}\nremoval_cost = -1\n'
            if mods: s += 'modifier = {\n' + mods.replace('; ', '\n') + '\n}\n'
            if target: s += f'targeted_modifier = {{ tag = {target[0]} attack_bonus_against = {target[1]:.2f} }}\n'
            s += '}\n'
        write(f'common/ideas/{low}_ideas.txt', pretty(s + '}\n}'))
        if self.opinions:
            write(f'common/opinion_modifiers/{low}_opinion_modifiers.txt',
                  pretty('opinion_modifiers = {\n' + '\n'.join(f'{k} = {{ value = {v} }}' for k, v in self.opinions.items()) + '\n}'))
        write(f'events/{low}_events.txt', pretty(f'add_namespace = {low}\n' + '\n'.join(self.events)).replace('\ncountry_event', '\n\ncountry_event'))
        if self.characters:
            write(f'common/characters/{low}_characters.txt', pretty('characters = {\n' + self.characters + '}'))

        write(f'common/scripted_effects/{low}_effects.txt', pretty(f'''# {self.var_name}: monthly change and the events that open focuses.
# {low}_setup is called once from nd_1914_focus_trees (scope: {tag}).
{low}_setup = {{
set_variable = {{ {self.var} = {self.start} }}
set_variable = {{ {self.months} = 0 }}
{f'set_variable = {{ {self.age} = 0 }}' if self.age else ''}
add_ideas = {{ {' '.join(self.start_ideas)} }}
}}
# Input: temp variable {low}_change
{low}_change_crisis = {{
add_to_variable = {{ {self.var} = {low}_change }}
clamp_variable = {{ var = {self.var} min = 0 max = 100 }}
{self.levels}
}}
{low}_monthly = {{
{f'add_to_variable = {{ {self.age} = 1 }}' if self.age else ''}
if = {{
limit = {{ has_war = yes }}
add_to_variable = {{ {self.months} = 1 }}
{self.monthly}
{low}_change_crisis = yes
}}
{low}_check_events = yes
}}
# Called every month and when a state changes hands on this country's fronts.
{low}_check_events = {{
{lines(*self.onces)}
}}
{self.effects}''').replace('\n}\n', '\n}\n\n'))

        category = f'{low}_crisis_category'
        write(f'common/decisions/categories/{low}_categories.txt', pretty(f'''{category} = {{
icon = generic_political_actions
allowed = {{ original_tag = {tag} }}
visible = {{ has_global_flag = nd_scenario_1914 }}
visible_when_empty = yes
priority = 100
}}'''))
        write(f'common/decisions/{low}_decisions.txt', pretty(f'{category} = {{\n{self.decisions}}}'))
        self.loc[category] = 'Положение страны'
        self.loc[category + '_desc'] = f'{self.var_name}: [?{self.var}|0] из 100\\n\\n{self.crisis_text}'

        plan = f'{low}_historical_plan'
        self.loc[plan], self.loc[plan + '_desc'] = f'{self.country}, исторический путь', 'Порядок фокусов для исторической партии.'
        write(f'common/ai_strategy_plans/{low}_plans.txt', pretty(
            f'{plan} = {{\nname = {plan}\ndesc = {plan}_desc\nenable = {{\noriginal_tag = {tag}\nhas_global_flag = nd_scenario_1914\nis_historical_focus_on = yes\n}}\nai_national_focuses = {{\n'
            + '\n'.join(P + k for k in self.plan) + '\n}\nweight = {\nfactor = 1.0\n}\n}'))
        for k, v in self.loc.items(): assert '"' not in v and v, k
        write(f'localisation/russian/{low}_focus_l_russian.yml', 'l_russian:\n' + ''.join(f' {k}: "{v}"\n' for k, v in self.loc.items()), True)

        with open(f'{ROOT}/data/{low}_focuses.csv', 'w', encoding='utf-8-sig', newline='') as f_:
            t = csv.writer(f_, lineterminator='\n')
            t.writerow('id,title,x,y,cost,days,prerequisite_and_groups,mutually_exclusive,start_condition,variable_change,historical_ai'.split(','))
            for k, a in self.focuses.items():
                t.writerow([P + k, a['title'], a['x'], a['y'], a['weeks'], a['weeks'] * 7,
                            ' AND '.join('(' + ' OR '.join(P + p for p in g) + ')' for g in a['pre']), ' '.join(P + e for e in sorted(a['ex'])),
                            '; '.join(x for _, x in a['cond']), a['v'], int(k in self.plan)])
        print(tag, len(self.focuses), 'focuses', len(self.ideas), 'ideas', len(self.events), 'events')

    def two_levels(self, first, second, low_is_bad=False):
        """Ideas that follow the variable: ids with thresholds, the second is the worse one."""
        def reached(v): return f'check_variable = {{ {self.var} < {v} }}' if low_is_bad else self.level(v)
        (a, va), (b, vb) = first, second
        self.levels = lines(
            f'if = {{\nlimit = {{ {reached(vb)} }}', self.remove(a), self.add(b), '}',
            f'else_if = {{\nlimit = {{ {reached(va)} }}', self.remove(b), self.add(a), '}',
            'else = {', self.remove(a, b), '}')

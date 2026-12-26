"""National focus trees of the separate mod june_front.

The trees are in june_focus_sov.py, june_focus_ger.py and june_focus_allies.py. This file turns
them into game files. States are named by city (data/map_ww2/cities.csv). The course of the war
opens the focuses. Only the war plans of june_focus_plans.py also wait for their season.

Lasting effects of a branch add up in one national spirit (a dynamic modifier with variables),
the way the trees of the base game do it, so that a country does not collect dozens of spirits.

Run `python tools/june_focus.py` to write the files, with `check` to check them.
"""
import csv
import re
import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
ROOT = Path(__file__).resolve().parents[1]
MOD = ROOT / 'june_front'
HEAD = '# Written by tools/june_focus.py\n'
# Names of the base game that the trees use: icons, pictures of spirits, modifiers with a ready tooltip.
NAMES = ROOT / 'data/game/focus_names.txt'
CITIES, PLACES = {}, {}
with open(ROOT / 'data/map_ww2/cities.csv', encoding='utf-8-sig', newline='') as source:
    for row in csv.DictReader(source, delimiter=';'):
        CITIES[row['city']] = (int(row['id']), row['owner'])
        PLACES[row['city']] = (float(row['lon']), float(row['lat']))

SPIRITS = {
    'state': ('Тыл и государство', 'Home Front and State'),
    'army': ('Армия военного времени', 'Wartime Army'),
    'air': ('Военная авиация', 'Air Force at War'),
    'economy': ('Военная промышленность', 'War Industry'),
}
PLAN_TAKEN = 'jf_plan_taken'  # country flag, read by the dated campaigns of june_ai.py
START = date(1941, 6, 22)
TRUCE = 'NOT = { has_global_flag = jf_aa_truce_done }'  # set by the truce of tools/june_truce.py


def pretty(text):
    out, depth = [], 0
    for line in text.split('\n'):
        line = line.strip()
        closing = line.startswith('}')
        if line:
            out.append('\t' * (depth - closing) + line)
        code = line.split('#')[0]
        depth += code.count('{') - code.count('}')
        assert depth >= 0, line
    assert depth == 0, text[:300]
    return '\n'.join(out) + '\n'


def city(name):
    return CITIES[name][0]


# ---- conditions
def holds(*names):
    """The country controls every one of these cities."""
    return '\n'.join(f'controls_state = {city(name)}' for name in names)


def holds_any(*names):
    return 'OR = {\n' + holds(*names) + '\n}'


def lost_any(*names):
    return 'OR = {\n' + '\n'.join(f'NOT = {{ controls_state = {city(name)} }}' for name in names) + '\n}'


def region(*boxes):
    """States whose city lies in one of the boxes (west, east, south, north)."""
    return [name for name, (lon, lat) in PLACES.items() if any(w <= lon <= e and s <= lat <= n for w, e, s, n in boxes)]


def after(year, month, day):
    return f'date > {year}.{month}.{day}'


def done(*ids):
    """Other focuses of the tree. In 'a|b' one is enough. The class puts in the full names."""
    return [('OR = {\n' + '\n'.join(f'has_completed_focus = @{id}' for id in group.split('|')) + '\n}') if '|' in group
            else f'has_completed_focus = @{group}' for group in ids]


def soviets_in(*names):
    """The Red Army has come this far. A country also sees the end when it is close to surrender."""
    return ('OR = {\nsurrender_progress > 0.2\n'
            + '\n'.join(f'SOV = {{ controls_state = {city(name)} }}' for name in names) + '\n}')


# ---- effects that need no country
def pp(value): return f'add_political_power = {value}'
def stability(value): return f'add_stability = {value}'
def war_support(value): return f'add_war_support = {value}'
def command(value): return f'add_command_power = {value}'
def army_xp(value): return f'army_experience = {value}'
def air_xp(value): return f'air_experience = {value}'
def navy_xp(value): return f'navy_experience = {value}'
def men(value): return f'add_manpower = {value}'
def fuel(value): return f'add_fuel = {value}'


def where(name, effect):
    state = city(name)
    return f'if = {{\nlimit = {{\ncontrols_state = {state}\nowns_state = {state}\n}}\n{state} = {{\n{effect}\n}}\n}}'


def build(kind, **places):
    """Factories and the like, each with its own new slot."""
    return '\n'.join(where(name.replace('_', ' '), f'add_extra_state_shared_building_slots = {level}\n'
                     f'add_building_construction = {{\ntype = {kind}\nlevel = {level}\ninstant_build = yes\n}}')
                     for name, level in places.items())


def guns_against_planes(*names):
    return '\n'.join(where(name, 'add_building_construction = {\ntype = anti_air_building\nlevel = 2\ninstant_build = yes\n}')
                     for name in names)


def forts(*names, level=1):
    """Land may be held without being owned, so only control matters here."""
    return '\n'.join(f'if = {{\nlimit = {{ controls_state = {city(name)} }}\n{city(name)} = {{\nadd_building_construction = {{\n'
                     f'type = bunker\nlevel = {level}\ninstant_build = yes\nprovince = {{ all_provinces = yes }}\n}}\n}}\n}}' for name in names)


def resource(name, kind, amount):
    return where(name, f'add_resource = {{\ntype = {kind}\namount = {amount}\n}}')


def law(name, *better):
    has = '\n'.join(f'NOT = {{ has_idea = {idea} }}' for idea in (name, *better))
    return f'if = {{\nlimit = {{\n{has}\n}}\nadd_ideas = {name}\n}}'


def cores(tag, *names):
    return '\n'.join(f'{city(name)} = {{ add_core_of = {tag} }}' for name in names)


def railway(start, finish):
    return f'build_railway = {{\nlevel = 1\nbuild_only_on_allied = yes\nfallback = yes\nstart_state = {city(start)}\ntarget_state = {city(finish)}\n}}'


def ask_peace():
    """The Soviet Union answers the event, so that no player is taken out of the war against his will."""
    return 'custom_effect_tooltip = jf_focus_ask_peace_tt\nhidden_effect = {\nSOV = { country_event = { id = jf_focus.1 days = 1 } }\n}'


class Tree:
    def __init__(self, tag, enemy, show_x, pictures, historical_out=()):
        self.tag, self.enemy, self.show_x, self.pictures = tag, enemy, show_x, pictures
        self.low, self.prefix = f'jf_{tag.lower()}', f'JF_{tag}_'
        self.focuses, self.ideas, self.sums, self.plans = {}, {}, {}, {}
        self.deadlines = {}  # focus -> date by which the historical AI has to finish it
        self.now = None

    # ---- effects of the focus that is being defined
    def lasting(self, spirit, **mods):
        key = f'{self.low}_{spirit}'
        text = f'if = {{\nlimit = {{ NOT = {{ has_dynamic_modifier = {{ modifier = {key} }} }} }}\nadd_dynamic_modifier = {{ modifier = {key} }}\n}}'
        out = [f'hidden_effect = {{\n{text}\n}}', f'custom_effect_tooltip = {key}_tt']
        for mod, value in mods.items():
            self.sums.setdefault(spirit, {}).setdefault(mod, []).append((self.now, value))
            out.append(f'add_to_variable = {{\n{key}_{mod} = {value}\ntooltip = {mod}_tt\n}}')
        return '\n'.join(out + ['hidden_effect = { force_update_dynamic_modifier = yes }'])

    def state(self, **mods): return self.lasting('state', **mods)
    def army(self, **mods): return self.lasting('army', **mods)
    def air(self, **mods): return self.lasting('air', **mods)
    def economy(self, **mods): return self.lasting('economy', **mods)

    def timed(self, days, picture='generic_morale_bonus', **mods):
        """A spirit for one operation. It ends with the war."""
        name = f'{self.prefix}{self.now}_spirit'
        self.ideas[name] = (picture, mods)
        return f'add_timed_idea = {{\nidea = {name}\ndays = {days}\n}}'

    def plan(self, days, where, places, attack=0.0, breakthrough=0.0, defence=0.0, orders='balanced', **mods):
        """A war plan: a spirit, a stronger bonus in the states of the plan and orders for the AI.

        where: the states for the tooltip. orders: how the AI attacks there, or 'hold' for a defence along the whole front.
        A new plan ends the one before it, and the bonus of the states goes away together with the spirit."""
        name, states = f'{self.prefix}{self.now}', [city(place) for place in places]
        local = {'army_attack_factor': attack, 'breakthrough_factor': breakthrough, 'army_defence_factor': defence}
        self.plans[self.now] = dict(days=days, where=where, states=states, local={k: v for k, v in local.items() if v}, orders=orders)
        return ['@END_PLANS', self.timed(days, 'generic_morale_bonus', **mods), f'custom_effect_tooltip = {name}_tt',
                f'hidden_effect = {{\nset_country_flag = {PLAN_TAKEN}\n' + '\n'.join(
                    f'{state} = {{ add_dynamic_modifier = {{ modifier = {name}_region scope = {self.tag} days = {days} }} }}' for state in states) + '\n}']

    def end_plans(self, id):
        others = [f'{self.prefix}{other}_spirit' for other in self.plans if other != id]
        return 'hidden_effect = {\n' + '\n'.join(f'if = {{\nlimit = {{ has_idea = {idea} }}\nremove_ideas = {idea}\n}}' for idea in others) + '\n}'

    def tech(self, *categories, bonus=0.5, uses=1):
        names = '\n'.join(f'category = {name}' for name in categories)
        return f'add_tech_bonus = {{\nname = {self.prefix}{self.now}\nbonus = {bonus}\nuses = {uses}\n{names}\n}}'

    def doctrine(self, category='land_doctrine'):
        return f'add_doctrine_cost_reduction = {{\nname = {self.prefix}{self.now}\ncost_reduction = 0.25\nuses = 1\ncategory = {category}\n}}'

    def stock(self, **equipment):
        return '\n'.join(f'add_equipment_to_stockpile = {{\ntype = {kind}\namount = {amount}\nproducer = {self.tag}\n}}' for kind, amount in equipment.items())

    def give(self, tags, **equipment):
        """Weapons from the country's own depots."""
        return '\n'.join(f'if = {{\nlimit = {{ country_exists = {tag} }}\nsend_equipment = {{\nequipment = {kind}\namount = {amount}\ntarget = {tag}\n}}\n}}'
                         for tag in tags.split() for kind, amount in equipment.items())

    def friends(self, tags, bad=False):
        sign = 'bad' if bad else 'good'
        return '\n'.join(f'if = {{\nlimit = {{ country_exists = {tag} }}\n{tag} = {{ add_opinion_modifier = {{ target = {self.tag} modifier = jf_focus_{sign} }} }}\n}}'
                         for tag in tags.split())

    def units(self, name, place, template, count, experience=0.2):
        division = (f'create_unit = {{\ndivision = "name = \\"{name}\\" division_template = \\"{template}\\" start_experience_factor = {experience} '
                    f'start_equipment_factor = 0.8 start_manpower_factor = 0.9"\nowner = {self.tag}\ncount = {count}\n}}')
        state = city(place)
        return (f'if = {{\nlimit = {{ has_template = "{template}" }}\nif = {{\nlimit = {{ controls_state = {state} }}\n{state} = {{\n{division}\n}}\n}}\n'
                f'else = {{\ncapital_scope = {{\n{division}\n}}\n}}\n}}')

    def focus(self, id, x, y, weeks, pre, icon, kind, title, english, desc, effects, needs=(), against='', ai=10, side=False):
        """pre: 'a|b;c' means (a or b) and c. effects: a function without arguments. side: the historical AI leaves it alone."""
        assert id not in self.focuses, id
        self.now = id
        body = effects()
        body = [body] if isinstance(body, str) else list(body)
        needs = [needs] if isinstance(needs, str) else list(needs)
        if f'{self.prefix}{id}_spirit' in self.ideas:
            needs.insert(0, f'has_war_with = {self.enemy}')
        self.focuses[id] = dict(x=x, y=y, weeks=weeks, pre=[group.split('|') for group in pre.split(';') if group], icon=icon, kind=kind, title=title,
                                english=english, desc=desc, body=body, needs=needs, against=set(against.split()), ai=ai, side=side)

    # ---- output
    def tree(self):
        name = lambda ids: ' '.join(f'focus = {self.prefix}{id}' for id in ids)
        text = f'''focus_tree = {{
id = {self.low}_focus_tree
# The trees of the base game ask for 10 to 50
country = {{
factor = 0
modifier = {{
add = 1000
original_tag = {self.tag}
}}
}}
default = no
reset_on_civilwar = no
continuous_focus_position = {{ x = 50 y = 1500 }}
initial_show_position = {{ x = {self.show_x} y = 0 }}
'''
        needed = set().union(*map(self.way, self.plans)) - set(self.plans)  # so that an AI without history has a plan to choose
        for id, a in self.focuses.items():
            text += f"\nfocus = {{\nid = {self.prefix}{id}\nicon = {a['icon']}\nx = {a['x']}\ny = {a['y']}\ncost = {a['weeks']}\n"
            text += ''.join(f'prerequisite = {{ {name(group)} }}\n' for group in a['pre'])
            if a['against']:
                text += f"mutually_exclusive = {{ {name(sorted(a['against']))} }}\n"
            if a['needs']:
                text += 'available = {\n' + '\n'.join(a['needs']).replace('@', self.prefix) + '\n}\n'
            text += f"search_filters = {{ {' '.join('FOCUS_FILTER_' + kind for kind in a['kind'].split())} }}\nai_will_do = {{\nbase = {30 if id in needed else a['ai']}\n"
            if a['side']:
                text += 'modifier = {\nfactor = 0\nis_historical_focus_on = yes\n}\n'
            text += '}\ncompletion_reward = {\n' + '\n'.join(a['body']).replace('@END_PLANS', self.end_plans(id)) + '\n}\n}\n'
        return HEAD + '\nfocus_tree'.join(re.sub(r'\n(\tfocus = \{)', r'\n\n\1', pretty(text + '}')).split('\nfocus_tree'))

    def way(self, id):
        """Everything the historical AI must finish to have this focus, itself included."""
        found, queue = set(), [id]
        while queue:
            id = queue.pop()
            if id not in found:
                found.add(id)
                queue += [next(p for p in group if not self.focuses[p]['side']) for group in self.focuses[id]['pre']]
                needs = re.findall(r'has_completed_focus = @(\w+)', '\n'.join(self.focuses[id]['needs']))
                queue += [p for p in needs if not self.focuses[p]['side']]
        return found

    def order(self):
        """The order that the historical AI follows: row by row, but what has a deadline goes ahead when time runs short.

        The AI takes the first focus that is available, so the war plans, which wait for their season, stand at the top."""
        rank = lambda id: (self.focuses[id]['y'], -self.focuses[id]['ai'], self.focuses[id]['x'])
        weeks = lambda ids: sum(self.focuses[id]['weeks'] for id in ids)
        left = sorted((id for id, a in self.focuses.items() if not a['side'] and id not in self.plans), key=rank)
        limits = [((date(*day) - START).days / 7 * 0.93, self.way(id)) for id, day in self.deadlines.items()]
        plans, order, now = [id for id in sorted(self.plans, key=rank) if not self.focuses[id]['side']], [], 0
        while left:
            turn = left[0]
            for limit, _ in sorted(limits, key=lambda pair: pair[0]):
                must = set().union(*(way for end, way in limits if end <= limit)) & set(left)
                if must and now + weeks(must | {turn}) > limit:
                    turn = min(must, key=rank)
                    break
            left.remove(turn)
            order.append(turn)
            now += self.focuses[turn]['weeks']
        done = {id: weeks(order[:number]) for number, id in enumerate(order, 1)}
        for (limit, way), id in zip(limits, self.deadlines):
            assert max(done[p] for p in way if p in done) <= limit, f'{self.tag}: the historical AI is late with {id}'
        return plans + order


def trees():
    import june_focus_allies
    import june_focus_ger
    import june_focus_plans  # adds the war plans to the two trees
    import june_focus_sov
    assert june_focus_plans
    return [june_focus_sov.T, june_focus_ger.T, *june_focus_allies.TREES]


PEACE = ('FIN', 'ROM', 'HUN', 'ITA', 'SLO')
EVENTS = '''add_namespace = jf_focus

# A country of the Axis asks the Soviet Union for peace. FROM is that country.
country_event = {
	id = jf_focus.1
	title = jf_focus.1.t
	desc = jf_focus.1.d
	picture = GFX_report_event_generic_sign_treaty1
	is_triggered_only = yes
	trigger = { has_war_with = FROM }

	option = {
		name = jf_focus.1.a
		ai_chance = { base = 80 }
		FROM = {
			if = {
				limit = {
					is_in_faction = yes
					is_faction_leader = no
				}
				leave_faction = yes
			}
			white_peace = { tag = SOV }
			country_event = { id = jf_focus.2 }
		}
	}
	option = {
		name = jf_focus.1.b
		ai_chance = { base = 20 }
		FROM = { country_event = { id = jf_focus.3 } }
	}
}

country_event = {
	id = jf_focus.2
	title = jf_focus.2.t
	desc = jf_focus.2.d
	picture = GFX_report_event_generic_sign_treaty1
	is_triggered_only = yes

	option = { name = jf_focus.2.a }
}

country_event = {
	id = jf_focus.3
	title = jf_focus.3.t
	desc = jf_focus.3.d
	picture = GFX_report_event_generic_sign_treaty1
	is_triggered_only = yes

	option = { name = jf_focus.3.a }
}
'''
EVENT_TEXT = {
    'jf_focus_ask_peace_tt': ('СССР получит предложение о мире. Если Москва согласится, страна выйдет из Оси и из войны.',
                              'The Soviet Union receives an offer of peace. If it agrees, the country leaves the Axis and the war.'),
    'jf_focus.1.t': ('[FROM.GetName]: просьба о мире', '[FROM.GetName] Asks for Peace'),
    'jf_focus.1.d': ('Через нейтральное посольство пришло предложение прекратить огонь. Страна готова порвать с Германией, если Красная армия остановится.',
                     'An offer of a ceasefire has come through a neutral embassy. The country is ready to break with Germany if the Red Army stops.'),
    'jf_focus.1.a': ('Прекратить огонь', 'Cease fire'),
    'jf_focus.1.b': ('Говорить будем в их столице', 'We shall talk in their capital'),
    'jf_focus.2.t': ('Москва согласна', 'Moscow Agrees'),
    'jf_focus.2.d': ('Советская сторона приняла условия. Война на Востоке для нас окончена, союз с Германией расторгнут.',
                     'The Soviet side has accepted the terms. The war in the East is over for us, and so is the alliance with Germany.'),
    'jf_focus.2.a': ('Наконец-то', 'At last'),
    'jf_focus.3.t': ('Москва отказала', 'Moscow Refuses'),
    'jf_focus.3.d': ('Советская сторона не намерена останавливаться. Войска остаются на фронте.',
                     'The Soviet side does not intend to stop. The troops stay at the front.'),
    'jf_focus.3.a': ('Держаться', 'Hold on'),
}


LOCAL = {'army_attack_factor': ('атака', 'attack'), 'breakthrough_factor': ('прорыв', 'breakthrough'), 'army_defence_factor': ('оборона', 'defence')}


def percent(value):
    return f'{value * 100:+.0f}%'


def plan_orders(every):
    """The AI attacks where its plan is, as long as the spirit of the plan lasts."""
    text = HEAD + '# Above the dated campaigns of tools/june_ai.py, which have priority 100.\n\n'
    strategy = lambda kind, lines: f'ai_strategy = {{\ntype = {kind}\n' + '\n'.join(lines) + '\n}\n'
    for t in every:
        for id, plan in t.plans.items():
            states = [f'state = {state}' for state in plan['states']]
            attack = plan['orders'] != 'hold'
            front = states + ['ratio = 0.1'] if attack else [f'tag = {t.enemy}', 'ratio = 0.25']
            execution = plan['orders'] if attack else 'careful'
            body = strategy('front_control', front + ['priority = 110', 'ordertype = front', f'execution_type = {execution}',
                                                      f'execute_order = {"yes" if attack else "no"}', f'manual_attack = {"yes" if attack else "no"}'])
            body += strategy('front_unit_request', states + ['value = 60'])
            if attack:
                body += strategy('force_concentration_target_weight', states + ['value = 100'])
                body += strategy('force_concentration_front_factor', states + ['value = 50'])
                body += strategy('force_concentration_factor', ['value = 20'])
            text += pretty(f'jf_plan_{t.tag}_{id} = {{\nallowed = {{ original_tag = {t.tag} }}\nenable = {{\nhas_war_with = {t.enemy}\n'
                           f'has_idea = {t.prefix}{id}_spirit\n}}\nabort_when_not_enabled = yes\n\n{body}}}') + '\n'
    return text


def outputs():
    every = trees()
    files = {f'common/national_focus/{t.low}_focus.txt': t.tree() for t in every}
    russian, english = {}, {}

    ideas = ''
    for t in every:
        for name, (picture, mods) in t.ideas.items():
            ideas += (f'{name} = {{\npicture = {picture}\nallowed = {{ always = no }}\nremoval_cost = -1\n'
                      f'cancel = {{ NOT = {{ has_war_with = {t.enemy} }} }}\nmodifier = {{\n' + ''.join(f'{k} = {v}\n' for k, v in mods.items()) + '}\n}\n')
    files['common/ideas/jf_focus.txt'] = HEAD + pretty('ideas = {\ncountry = {\n' + ideas + '}\n}')

    text = ''
    for t in every:
        for spirit, mods in t.sums.items():
            key = f'{t.low}_{spirit}'
            text += f'{key} = {{\nenable = {{ always = yes }}\nicon = GFX_idea_{t.pictures[spirit]}\n' + ''.join(f'{m} = {key}_{m}\n' for m in mods) + '}\n\n'
            for out, number in ((russian, 0), (english, 1)):
                out[key] = SPIRITS[spirit][number]
                out[key + '_desc'] = ('Складывается из завершённых фокусов.', 'The sum of completed focuses.')[number]
                out[key + '_tt'] = ('Национальный дух', 'National spirit')[number] + f' «§Y{SPIRITS[spirit][number]}§!»:'
    for t in every:
        for id, plan in t.plans.items():
            key = f'{t.prefix}{id}'
            text += (f'{key}_region = {{\nenable = {{ always = yes }}\nremove_trigger = {{ {t.tag} = {{ NOT = {{ has_idea = {key}_spirit }} }} }}\n'
                     'icon = GFX_modifiers_generic_military_plans\n' + ''.join(f'{k} = {v}\n' for k, v in plan['local'].items()) + '}\n\n')
            a = t.focuses[id]
            for out, number in ((russian, 0), (english, 1)):
                bonus = ', '.join(f'{LOCAL[k][number]} §G{percent(v)}§!' for k, v in plan['local'].items())
                out[key + '_region'] = (a['title'], a['english'])[number]
                out[key + '_region_desc'] = ('Область военного плана.', 'A region of the war plan.')[number]
                out[key + '_tt'] = (f"§YОбласти плана§!: {plan['where'][0]}. Там на {plan['days']} дней {bonus}. Прежний военный план прекращается.",
                                    f"§YRegions of the plan§!: {plan['where'][1]}. For {plan['days']} days there: {bonus}. The previous war plan ends.")[number]
    files['common/ai_strategy/jf_plans.txt'] = plan_orders(every)
    files['common/dynamic_modifiers/jf_focus.txt'] = HEAD + re.sub(r'\n(\w+ = \{\n)', r'\n\n\1', pretty(text))

    files['common/opinion_modifiers/jf_focus.txt'] = HEAD + pretty('opinion_modifiers = {\njf_focus_good = {\nvalue = 20\n}\njf_focus_bad = {\nvalue = -20\n}\n}')
    files['common/ai_strategy_plans/jf_focus.txt'] = HEAD + pretty(''.join(
        f'{t.low}_history = {{\nname = {t.low}_history\ndesc = {t.low}_history\nenable = {{\noriginal_tag = {t.tag}\nis_historical_focus_on = yes\n}}\n'
        'ai_national_focuses = {\n' + ''.join(f'{t.prefix}{id}\n' for id in t.order()) + '}\nweight = {\nfactor = 1.0\n}\n}\n' for t in every))
    files['events/jf_focus.txt'] = HEAD + EVENTS

    for key, (ru, en) in EVENT_TEXT.items():
        russian[key], english[key] = ru, en
    for t in every:
        russian[f'{t.low}_history'] = 'Восточный фронт: ход войны'
        english[f'{t.low}_history'] = 'Eastern Front: course of the war'
        for id, a in t.focuses.items():
            name = t.prefix + id
            for out, title in ((russian, a['title']), (english, a['english'])):
                out[name], out[name + '_desc'] = title, a['desc'] if out is russian else ' '
                if name + '_spirit' in t.ideas:
                    out[name + '_spirit'], out[name + '_spirit_desc'] = title, out[name + '_desc']
    for language, table in (('russian', russian), ('english', english)):
        for key, value in table.items():
            assert value and '"' not in value and '\n' not in value, key
        files[f'localisation/{language}/jf_focus_l_{language}.yml'] = f'\ufeffl_{language}:\n' + ''.join(f' {k}: "{v}"\n' for k, v in table.items())
    return files


def ancestors(focuses, id):
    seen, queue = set(), [id]
    while queue:
        for group in focuses[queue.pop()]['pre']:
            new = set(group) - seen
            seen |= new
            queue += new
    return seen


def check_trees():
    known = {}
    for line in NAMES.read_text(encoding='utf-8').splitlines():
        if line and not line.startswith('#'):
            kind, name = line.split()
            known.setdefault(kind, set()).add(name)
    technologies = (ROOT / 'data/game/00_technology.txt').read_text(encoding='utf-8-sig')
    for t in trees():
        focuses, ids = t.focuses, set(t.focuses)
        for id, a in focuses.items():
            for other in a['against']:
                assert id in focuses[other]['against'] and focuses[other]['y'] == a['y'], f'{t.tag}: {id} and {other} exclude each other on one side or on different rows'
            for group in a['pre']:
                assert set(group) <= ids, f'{t.tag} {id}: unknown {set(group) - ids}'
                assert all(focuses[p]['y'] < a['y'] for p in group), f'{t.tag}: {id} is not below {group}'
            assert a['y'] == 0 or a['pre'], f'{t.tag}: {id} hangs in the air'
            # Two focuses that exclude each other must not both be required
            must = {group[0] for group in a['pre'] if len(group) == 1}
            for p in must:
                assert not focuses[p]['against'] & must, f'{t.tag}: {id} can never open'
                assert not a['against'] & ancestors(focuses, p), f'{t.tag}: {id} excludes its own way'
            if not a['side']:  # the historical AI must be able to come here
                assert all(any(not focuses[p]['side'] for p in group) for group in a['pre']), f'{t.tag}: the historical AI cannot reach {id}'
            assert a['icon'] in known['icon'], f'{t.tag} {id}: icon {a["icon"]}'
            for kind in a['kind'].split():
                assert kind in known['filter'], (id, kind)
            body = '\n'.join(a['body'])
            for name in re.findall(r'category = (\w+)', body):
                assert re.search(rf'\b{name}\b', technologies), (id, name)
            for name in re.findall(r'type = (\w+_equipment\w*)', body) + re.findall(r'equipment = (\w+)', body):
                assert name in known['equipment'], (id, name)
            for name in re.findall(r'has_completed_focus = @(\w+)', '\n'.join(a['needs'])):
                assert name in ids, (id, name)
            for word in ('ERROR', 'None'):
                assert word not in body, id
        cells = sorted((a['y'], a['x'], id) for id, a in focuses.items())
        for (y, x, id), (y2, x2, id2) in zip(cells, cells[1:]):
            assert y != y2 or x2 - x >= 2, f'{t.tag}: {id} and {id2} overlap'
        for id, plan in t.plans.items():
            assert 8 <= len(plan['states']) <= 120 and set(plan['local']) <= known['modifier'], id
        for spirit, mods in t.sums.items():
            assert t.pictures[spirit] in known['picture'], t.pictures[spirit]
            for mod in mods:
                assert mod in known['tooltip'], f'{t.tag}: {mod} has no ready tooltip in the base game'
        for name, (picture, mods) in t.ideas.items():
            assert picture in known['picture'], (name, picture)
            assert mods and set(mods) <= known['modifier'], (name, set(mods) - known['modifier'])
        # Towns that get factories, forts or resources must be the country's own at the start or named in the conditions
        for id, a in focuses.items():
            for state in map(int, re.findall(r'^owns_state = (\d+)', '\n'.join(a['body']), re.M)):
                owner = next(owner for number, owner in CITIES.values() if number == state)
                assert owner == t.tag, f'{t.tag} {id}: builds in state {state}, which belongs to {owner}'


def check():
    check_trees()
    used = {}
    for name, text in outputs().items():
        path = MOD / name
        assert path.read_text(encoding='utf-8') == text, f'{name}: run tools/june_focus.py'
        assert text.count('{') == text.count('}'), name
    for path in (MOD / 'localisation/russian').rglob('*.yml'):
        for key in re.findall(r'^ ([\w.]+):', path.read_text(encoding='utf-8-sig'), re.M):
            assert used.setdefault(key, path) == path or 'jf_focus' not in f'{used[key]}{path}', f'{key} is in {used[key]} and {path}'
    templates = '\n'.join(p.read_text(encoding='utf-8') for p in (MOD / 'history/units').glob('JF_*.txt'))
    for t in trees():
        for id, a in t.focuses.items():
            for template in re.findall(r'has_template = "([^"]+)"', '\n'.join(a['body'])):
                assert f'name = "{template}"' in templates, f'{t.tag} {id}: no template {template}'
        choices = sum(bool(a['against']) for a in t.focuses.values()) // 2
        weeks = sum(a['weeks'] for a in t.focuses.values())
        print(f'{t.tag}: {len(t.focuses)} focuses, {choices} choices, {weeks} weeks in all, {len(t.ideas)} timed spirits, {len(t.plans)} war plans')
    print('OK: focus trees')


def write():
    check_trees()
    for name, text in outputs().items():
        path = MOD / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8', newline='\n')
    check()


if __name__ == '__main__':
    if sys.argv[1:] in ([], ['write']):
        write()
    elif sys.argv[1:] == ['check']:
        check()
    else:
        raise SystemExit('usage: python tools/june_focus.py [write|check]')

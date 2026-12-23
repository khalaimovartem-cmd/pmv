"""Plays the trees of all countries except Russia through several courses of the war.

simulator.py runs the generated scripts for all these countries in one world. The script checks that
triggers and effects are known, no focus depends on a date, the historical plan does not stall
and every focus can be reached in at least one course. Pass -v to see the dates.
"""
import datetime, itertools, multiprocessing, os, re, sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from simulator import (BULGARIA, D, FOCUS, HISTORY, ITALY, OCTOBER, R, ROMANIA, START_1916, START_1917, TAGS, TURKEY, World, every, get)

COURSES = {
    'historical': HISTORY,
    'static front': [TURKEY],
    'Russia attacks': [TURKEY, ITALY, ROMANIA, (D(1914, 8, 20), 'SOV', ['Гумбиннен', 'Инстербург', 'Лётцен', 'Алленштейн', 'Танненберг', 'Кёнигсберг']),
                       (D(1914, 9, 3), 'SOV', ['Львов', 'Тарнополь', 'Броды', 'Стрый', 'Рава-Русская', 'Перемышль', 'Ярослав', 'Дукла', 'Горлице', 'Тарнов']),
                       (D(1916, 1, 10), 'SER', ['Сараево', 'Мостар', 'Нови-Сад'])],
    'quick victory': [TURKEY, BULGARIA, (D(1914, 10, 20), 'GER', ['Варшава', 'Либава', 'Ковно']), (D(1914, 11, 20), 'AUS', ['Белград', 'Ужице', 'Люблин', 'Крагуевац']),
                      (D(1914, 12, 1), 'AUS', ['Ниш', 'Приштина']), (D(1914, 12, 20), 'fall', 'SER'), *OCTOBER, (D(1918, 3, 3), 'peace', 'SOV')],
    # for a Bulgaria that chooses the Entente and a Romania that keeps the word of its king
    'Balkans the other way': [TURKEY, (D(1916, 3, 1), 'BUL', ['Странджа']), (D(1916, 10, 1), 'ROM', ['Кишинёв', 'Бельцы', 'Измаил'])],
}


def paths(tag, goal):
    """Consistent sets of focuses that lead to the goal, in the order of the rows."""
    F = FOCUS[tag]
    out = []

    def walk(todo, chosen):
        if len(out) >= 24: return
        while todo and todo[0] in chosen: todo = todo[1:]
        if not todo:
            if not any(x in chosen for k in chosen for b in every(F[k], 'mutually_exclusive') for x in every(b, 'focus')): out.append(chosen)
            return
        k = todo[0]
        for pick in itertools.product(*(every(b, 'focus') for b in every(F[k], 'prerequisite'))):
            walk(list(pick) + todo[1:], chosen | {k})
    walk([goal], frozenset())
    return [sorted(s, key=lambda k: int(get(F[k], 'y'))) for s in out]


def reachable(task):
    """Only the focuses that lead to the goal are taken."""
    t, goal = task
    return any(goal in World(course, {t: p}, peace).play(D(1920, 1, 1)).done[t]
               for course, peace in itertools.product(COURSES.values(), (False, True)) for p in paths(t, goal)[:6])


err = []
for t in TAGS:
    if re.search(r'\bdate\b', open(f'{R}common/national_focus/nd_{t.lower()}_focus.txt', encoding='utf-8-sig').read()): err.append(f'{t}: a focus depends on a date')

reached = {t: set() for t in TAGS}
for name, course in COURSES.items():
    w = World(course).play()
    print(f'\n{name}: events', ', '.join(f'{e[3:]} {d:%m.%Y}' for d, e in w.log))
    for t in TAGS:
        reached[t] |= set(w.done[t])
        print(f'  {t}: {len(w.done[t])} focuses, idle {w.idle[t]} days')
        if '-v' in sys.argv: print('    ', ', '.join(f'{k[7:]} {d:%m.%Y}' for k, d in w.done[t].items()))
        early = [k for k, d in w.done[t].items() if d < D(1916, 1, 1)]
        if len(early) < 8: err.append(f'{name}: {t} finishes only {len(early)} focuses before 1916')

goals = []
for t in TAGS:
    for goal in FOCUS[t]:
        if goal not in reached[t]: goals.append((t, goal))
with multiprocessing.get_context('fork').Pool() as pool:
    for (t, goal), found in zip(goals, pool.map(reachable, goals, chunksize=1)):
        if not found: err.append(f'{t}: never reached {goal}')
# A country that prepares in time keeps its order, a country that does nothing falls.
SAVE = {'GER': ('nd_ger_revolution', 'peoples_kaiser', 'haber_bosch bread_cards war_taxes union_talks cruiser_rules ersatz easter_message erzberger_mission'),
        'AUS': ('nd_aus_collapse', 'monarchy_endures', 'emperors_manifesto recall_reichsrat national_regiments polish_legions amnesty peoples_manifesto'),
        'ITA': ('nd_ita_revolution', 'orlando', 'spare_infantry bread_cards catholics neither_support boselli battisti flour_for_turin'),
        'BUL': ('nd_bul_uprising', 'soldiers_families', 'pernik_coal danube_road food_directorate close_border hear_the_village morava new_lands greek_border'),
        'ROM': ('nd_rom_mutiny', 'marasesti', 'capital_in_jassy berthelot typhus_wards land_for_soldiers marasti oituz triangle_of_death crown_council bratianu_cabinet new_king memory_of_1907 union_cabinet reforms_of_1917')}
for t, (fall, goal, relief) in SAVE.items():
    relief = [f'ND_{t}_{k}' for k in relief.split()]
    route = next(p for p in paths(t, f'ND_{t}_{goal}') if not any(x in p + relief for k in p + relief for b in every(FOCUS[t][k], 'mutually_exclusive') for x in every(b, 'focus')))
    plan = sorted(set(route + relief), key=lambda k: int(get(FOCUS[t][k], 'y')))
    # without its capital Romania has to hold out only until the end of 1918
    if fall in World(HISTORY, {t: plan}).play(*[D(1919, 1, 1)] * (t == 'ROM')).flags[t]: err.append(f'{t} cannot be saved')
    if fall not in World(HISTORY, {t: []}).play().flags[t]: err.append(f'{t} survives without any effort')
# The later scenarios begin where the historical course arrives, and go on without a halt.
LATE = {1916: {'GER': {'ND_GER_gas_regiments'}, 'ITA': {'ND_ITA_heavy_guns'}}, 1917: {'ROM': {'ND_ROM_capital_in_jassy'}}}  # a few days short of their end
KNOWN = {1916: {'ND_SER_scutari', 'ND_GER_gas_regiments_idea', 'ND_ITA_heavy_guns_idea'}, 1917: {'nd_ger_america', 'ND_GER_america', 'ND_GER_hunger_1'}}
# America enters the war in April 1917, the tree hurries: its event and 8 points of exhaustion are still ahead
for start in (START_1916, START_1917):
    year, tags = start.year, [t for t in TAGS if t != 'SER' or start == START_1916]
    told, made = World(HISTORY).play(start), World([], start=start)
    for t in tags:
        kept = {k for k, d in told.ideas[t].items() if d == D.max}
        for what, old, new, known in (('focuses', set(told.done[t]), set(made.done[t]), LATE[year].get(t, set())), ('flags', told.flags[t], made.flags[t], set()),
                                      ('ideas', kept, set(made.ideas[t]), set())):
            if (odd := (old ^ new) - known - KNOWN[year]): err.append(f'{year}: {t} {what} {odd}')
    for name in ('nd_ger_exhaustion', 'nd_aus_discord', 'nd_ita_weariness', 'nd_bul_hardship', 'nd_rom_resolve', 'nd_ger_war_months', 'nd_aus_war_months',
                 *(f'nd_{t}_{x}_months' for t in ('ita', 'bul', 'rom') for x in ('europe', 'war'))):
        # Romania has already moved the capital to Jassy and got its reward
        if abs(told.vars[name] - made.vars[name]) > (9 if year == 1917 and name in ('nd_rom_resolve', 'nd_ger_exhaustion') else 5): err.append(f'{year}: {name} {made.vars[name]}, history {told.vars[name]}')
    w = World([x for x in HISTORY if x[0] > start], start=start).play()
    print(f'\n{year}: events', ', '.join(f'{e[3:]} {d:%m.%Y}' for d, e in w.log))
    for t in tags:
        later = [d for d in w.done[t].values() if start < d < D(1918, 6, 1)]
        print(f'  {t}: {len(later)} more focuses before June 1918, idle {w.idle[t]} days')
        if len(later) < (5 if year == 1916 else 3): err.append(f'{year}: {t} stops')
    if any(d < start + datetime.timedelta(5) for d, _ in w.log): err.append(f'{year}: events of the past fire again')
print('\nerrors:', err)
sys.exit(bool(err))

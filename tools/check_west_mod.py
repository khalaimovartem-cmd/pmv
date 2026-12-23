"""Checks the scenario of november_dawn_west/ with the scripts written for the Eastern Front.

The shared checkers read tables of the Eastern Front, west_setup.py swaps them first. What only the
Eastern Front has (Russia, the civil war) is left out. Then the four trees play several courses of the war.
Run: python tools/check_west_mod.py [-v]
"""
import contextlib
import io
import itertools
import os
import re
import sys
import traceback
import types

import west_setup as west
import west_ai  # noqa: F401  replaces the calendar in ai.py
import west_build
import west_events
import build_map
import scenario_1916

VERBOSE = '-v' in sys.argv
TOOLS = west.ROOT + '/tools/'
sys.modules['civil_war'] = types.SimpleNamespace(COUNTRIES=(), PEOPLE=[])
build_map.CAPITALS = dict(west.CAPITALS)
west_events.cities_of_the_west()
scenario_1916.CENTRAL, scenario_1916.ENTENTE = ('GER',), ('FRA', 'ENG', 'BEL')
errors = []


def run(name, allowed=(), changes=()):
    """Runs a checker on the western mod and keeps the errors that are not in `allowed`."""
    with open(f'{TOOLS}{name}.py', encoding='utf-8') as source:
        code = source.read()
    for old, new in changes:
        assert old in code, f'{name}.py has changed: {old[:60]}'
        code = code.replace(old, new)
    space, shown, old_argv = {'__name__': name, '__file__': f'{TOOLS}{name}.py'}, io.StringIO(), sys.argv
    sys.argv, failed = [name, west.MOD], False
    try:
        with contextlib.redirect_stdout(shown):
            exec(compile(code, name, 'exec'), space)
    except SystemExit as stop:
        failed = bool(stop.code)
    except Exception as error:
        errors.append(f'{name}: {error!r}')
        traceback.print_exc(limit=-2)
        return space
    finally:
        sys.argv = old_argv
    if name.startswith('simulator'):
        return space
    found = space.get('errors', space.get('err'))
    if found is None:
        found = [shown.getvalue()] if failed else []
    left = [str(e) for e in found if not any(re.fullmatch(rule, str(e), re.S) for rule in allowed)]
    errors.extend(f'{name}: {e[:600]}' for e in left)
    print(f'{name:16} {"FAILED" if left else "ok"}  {shown.getvalue().strip().splitlines()[-1][:110] if not found else ""}')


SIMULATOR = (
    ("TAGS = ('GER', 'AUS', 'SER', 'ROM', 'BUL', 'ITA')", "TAGS = ('GER', 'FRA', 'ENG', 'BEL')"),
    ("LATER = ('SOV', 'WRS', 'UKR')", 'LATER = ()'), (" | {'SOV': 'nd_rus'}", ''),
    ("COUNTRIES = {'GER', 'AUS', 'SER', 'SOV', 'TUR', 'BUL', 'ROM', 'ITA', 'MNT'} | NEW", f'COUNTRIES = {set(west.CAPITALS)}'),
    ('START, START_1916, START_1917 = D(1914, 8, 6)', 'START, START_1916, START_1917 = D(1914, 8, 1)'),
    ("self.side = {'SOV': 'E', 'SER': 'E', 'MNT': 'E', 'GER': 'C', 'AUS': 'C'}", "self.side = {'FRA': 'E', 'GER': 'C'}"),
    ("self.wars = {frozenset(p) for p in (('AUS', 'SER'), ('GER', 'SOV'), ('AUS', 'SOV'), ('AUS', 'MNT'), ('GER', 'SER'))}", 'self.wars = set()'),
    ("self.run([x for x in EFFECT['nd_1914_neutrals_schedule'] if x[0] == 'ROM'], 'SOV')", "self.run(EFFECT['nd_1914_schedule'], 'SWI')"),
    ("tag in ('SOV', 'GER')", "tag in ('FRA', 'GER')"), ("'nd_civ|'", "'nd_1914|'"),
    ("        if k == 'FROM': return self.test(v, frm, tag)\n", "        if k == 'FROM': return self.test(v, frm, tag)\n        if k == 'CONTROLLER': return self.test(v, self.control[tag])\n        if k == 'tag': return tag == v\n"),
    ('release name ai_chance', 'capital_scope release name ai_chance'),
    ("set_nationality picture trigger ENG FRA'''", "set_nationality picture trigger'''"),
    ("self.flags['SOV'].add(names)", 'self.world.add(names)'), ("elif what == 'fall': self.capitulated.add(names)", "elif what == 'fall': self.capitulated.add(names)"),
)


def trees():
    s = run('simulator', changes=SIMULATOR)
    D, World, FOCUS, get, every = (s[k] for k in ('D', 'World', 'FOCUS', 'get', 'every'))
    tags = s['TAGS']
    belgium = [(D(1914, 8, 17), 'GER', ['Льеж']), (D(1914, 8, 20), 'GER', ['Брюссель']), (D(1914, 8, 24), 'GER', ['Намюр', 'Шарлеруа', 'Монс'])]
    france = [(D(1914, 8, 27), 'GER', ['Лилль', 'Камбре', 'Седан', 'Бриэ']), (D(1914, 9, 1), 'GER', ['Сен-Кантен', 'Лан', 'Суассон']), (D(1914, 9, 4), 'GER', ['Реймс', 'Амьен', 'Шато-Тьерри'])]
    marne = [(D(1914, 9, 13), 'FRA', ['Реймс', 'Амьен', 'Шато-Тьерри', 'Суассон'])]
    sea = [(D(1914, 10, 10), 'GER', ['Антверпен', 'Гент']), (D(1914, 10, 15), 'GER', ['Остенде', 'Брюгге'])]
    end = [(D(1918, 3, 24), 'GER', ['Перонн', 'Бапом']), (D(1918, 5, 29), 'GER', ['Суассон', 'Шато-Тьерри']), (D(1918, 7, 21), 'FRA', ['Шато-Тьерри']), (D(1918, 8, 2), 'FRA', ['Суассон']),
           (D(1918, 8, 31), 'FRA', ['Перонн', 'Бапом']), (D(1918, 10, 10), 'FRA', ['Камбре', 'Лан', 'Сен-Кантен']), (D(1918, 10, 17), 'FRA', ['Лилль']), (D(1918, 10, 19), 'BEL', ['Остенде', 'Брюгге'])]
    history = belgium + france + marne + sea + end
    alsace = ['Мюлуз', 'Кольмар', 'Страсбург', 'Мец', 'Саарбург']
    courses = {
        'historical': history,
        'static front': [],
        'Paris falls': belgium + france + [(D(1914, 9, 10), 'GER', ['Париж', 'Верден', 'Кале', 'Дюнкерк', 'Руан'])] + sea,
        'to the Rhine': [(D(1914, 9, 1), 'FRA', alsace), (D(1915, 6, 1), 'FRA', ['Саарбрюккен', 'Трир', 'Кёльн', 'Ахен'])],
        'Belgium is free': belgium + sea + [(D(1916, 9, 1), 'BEL', ['Брюссель', 'Льеж', 'Намюр', 'Антверпен', 'Гент', 'Остенде', 'Брюгге', 'Монс', 'Шарлеруа'])],
    }
    names = {n for course in courses.values() for _, what, ns in course if what in tags for n in ns}
    errors.extend(f'trees: no city {n}' for n in names - set(west.CITIES))

    def paths(tag, goal):
        F, out = FOCUS[tag], []

        def walk(todo, chosen):
            if len(out) >= 24:
                return
            while todo and todo[0] in chosen:
                todo = todo[1:]
            if not todo:
                if not any(x in chosen for k in chosen for b in every(F[k], 'mutually_exclusive') for x in every(b, 'focus')):
                    out.append(chosen)
                return
            for pick in itertools.product(*(every(b, 'focus') for b in every(F[todo[0]], 'prerequisite'))):
                walk(list(pick) + todo[1:], chosen | {todo[0]})
        walk([goal], frozenset())
        return [sorted(p, key=lambda k: int(get(F[k], 'y'))) for p in out]

    reached = {t: set() for t in tags}
    for name, course in courses.items():
        w = World(course).play()
        print(f'\n{name}: events', ', '.join(f'{e[3:]} {d:%d.%m.%Y}' for d, e in w.log if not e.startswith('nd_1914') or int(e[8:]) < 30))
        print('  at war at the end:', sorted('-'.join(sorted(x)) for x in w.wars), sorted(w.world))
        for t in tags:
            reached[t] |= set(w.done[t])
            print(f'  {t}: {len(w.done[t])} focuses, idle {w.idle[t]} days, variables', {k: v for k, v in w.vars.items() if k.startswith(f'nd_{t.lower()}_')})
            if VERBOSE:
                print('    ', ', '.join(f'{k[7:]} {d:%m.%Y}' for k, d in w.done[t].items()))
            if len([d for d in w.done[t].values() if d < D(1916, 1, 1)]) < 8:
                errors.append(f'{name}: {t} finishes only a few focuses before 1916')
    for t in tags:
        for goal in FOCUS[t]:
            if goal not in reached[t] and not any(goal in World(course, {t: p}, peace).play(D(1920, 1, 1)).done[t]
                                                  for course, peace in itertools.product(courses.values(), (False, True)) for p in paths(t, goal)[:6]):
                errors.append(f'{t}: never reached {goal}')


def wars():
    """Troops of an arrival land in a district of a friend, never of a neutral or an enemy."""
    allies = {'FRA', 'ENG', 'BEL'}
    for group in [*west_build.waves.values(), *west_build.america.values(), west_build.FROM_THE_EAST]:
        for tag, state, *_ in group:
            if west.OWNER[state] != tag and not {west.OWNER[state], tag} <= allies:
                errors.append(f'{tag} lands in {west.OWNER[state]} {state}')
    for tag, state, *_ in west_build.at_start:
        if west.OWNER[state] != tag:
            errors.append(f'{tag} starts in {west.OWNER[state]} {state}')
    print('at the start', len(west_build.at_start), 'regiments, later', sum(map(len, west_build.waves.values())), 'and', sum(map(len, west_build.america.values())), 'American')


if __name__ == '__main__':
    run('check', (r'localisation/english/replace/ndw_l_english.yml header', r'dup (NDW_|GER_neutrality)\w*', r'unit \d+ (ENG|FRA)', r'events .*'))  # the last two: wars() and trees()
    run('check_focus')
    run('check_ai', ('GER: 4 battalions .*',), (("glob('ND_*_1914.txt')", "glob('ND_[!L]*_1914.txt')"),))  # Luxembourg never recruits, a German Ersatz brigade is larger than a regiment
    run('check_tech')
    run('check_generals', (r'portraits without .*', r"LUX \{'lead': 1\}", 'HOL too few .*'), (  # one of two folders, a neutral army without a war
        (" + read('common/characters/nd_rus_characters.txt')", ''), ("ger|aus|rom", 'ger|fra|eng|aus|rom'), ("read('localisation/russian/nd_rus_focus_l_russian.yml')", "''"),
        ("read('localisation/russian/replace/nd_civil_war_countries_l_russian.yml')", "''"), ('(1914, 1916, 1917)', '(1914,)')))
    run('check_buildings', changes=(
        ("assert factories['GER'] > factories['AUS']", ''),
        ("# Lands beyond the map", "for state, mines in MINES.items():\n    supply[OWNER[state]].update(mines)\n# Lands beyond the map"),
        ('import civil_war\n', 'import civil_war\nimport west_setup\nOWNER = west_setup.OWNER\nMINES = {west_setup.CITIES[k]: v for k, v in west_setup.MINES.items()}\n')))
    run('check_advisors', (r'photographs .*', 'LUX has no advisors'),  # the folder also has the faces of the Eastern Front
        (("MODIFIERS = set('''", "MODIFIERS = set('''army_org_factor research_speed_factor supply_consumption_factor "),))
    run('check_abilities')
    run('check_units')
    run('check_front', changes=(("('SOV', 'ITA')", "('FRA', 'ENG')"), (", 'ROM': 'entente'}", '}'), ("[*SIDES, 'SWE']", "[*SIDES, 'SWI']"), ("('SWE' in got)", "('SWI' in got)")))
    wars()
    trees()
    print('\nerrors:', *errors, sep='\n  ')
    sys.exit(bool(errors))

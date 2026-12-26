"""Check the Kyiv/Moscow chain. Optionally pass two historical-run logs (start, September reload)."""
from datetime import date, timedelta
from pathlib import Path
import re
import sys

ROOT = Path(__file__).resolve().parents[1] / 'june_front'


def script(folder):
    text = (ROOT / folder / 'jf_kiev.txt').read_text(encoding='utf-8')
    assert text.count('{') == text.count('}'), folder
    return text


def check():
    actions = script('common/on_actions')
    events = script('events')
    effects = script('common/scripted_effects')
    modifiers = script('common/dynamic_modifiers')
    ideas = script('common/ideas')
    ai = script('common/ai_strategy')
    regions = {
        'hold': {91, 97, 98},
        'south': {91, 97, 98, 99, 101, 102, 500, 501, 503},
        'center': {20, 21, 39, 241, 449, 450},
        'flank': {64, 98, 99},
    }
    regions['stand'] = regions['hold']
    regions['broad'] = regions['south'] | regions['center']
    for sid in set.union(*regions.values()):
        state = (ROOT / f'history/states/{sid}-ND.txt').read_text(encoding='utf-8')
        assert re.search(rf'^\s*id\s*=\s*{sid}\b', state, re.M), sid
    for key, ids in regions.items():
        body = effects.split(f'jf_kiev_apply_{key} = {{')[1].split('\n}')[0]
        actor = 'GER' if key in ('south', 'center', 'broad') else 'SOV'
        days = {'hold': 70, 'stand': 30}.get(key, 45)
        assert {int(s) for s in re.findall(r'^\s*(\d+) =', body, re.M)} == ids
        assert body.count(f'scope = {actor} days = {days}') == len(ids)
        strategy = ai.split(f'jf_kiev_ai_{key} = {{')[1].split('\n}')[0]
        assert {int(s) for s in re.findall(r'state = (\d+)', strategy)} == ids
    flags = set(re.findall(r'flag = (jf_kiev_\w+_ai)\b', events))
    assert flags == set(re.findall(r'has_country_flag = (\w+)', ai)) and len(flags) == 8
    windows = re.findall(
            r'NOT = \{ date < (1941\.[\d.]+) \}\s+date < (1941\.[\d.]+)\s+'
            r'NOT = \{ has_global_flag = (\w+) \}', actions)
    assert len(windows) == 3
    for start, end, guard in windows:
        first = date(*map(int, start.split('.')))
        assert date(*map(int, end.split('.'))) - first == timedelta(days=21), start
        assert actions.count(f'set_global_flag = {guard}') == 1
    assert set(re.findall(r'NOT = \{ date < (\S+)', actions)) == {'1941.7.29', '1941.8.21', '1941.9.11'}
    assert actions.count('NOT = { has_global_flag =') == 3
    assert events.count('fire_only_once = yes') == 7
    assert 'cancel = { has_global_flag = jf_aa_truce_done }' in ideas
    assert 'NOT = { has_global_flag = jf_aa_truce_done }' in effects
    assert 'remove_ideas = jf_kiev_shock' in effects
    assert 'set_global_flag = jf_aa_truce_done' not in actions + events + effects
    assert 'date < 1941.10.1' in effects and 'date < 1941.12.1' in effects
    assert events.count('factor = 0 is_historical_focus_on = yes') == 4
    assert re.findall(r'base = (\d+)', events) == ['20', '80', '80', '10', '10', '20', '80']
    keys = set(re.findall(r'(?:title|desc|name|custom_effect_tooltip) = (jf_kiev\S+)', events))
    keys.update(re.findall(r'^\s*(jf_kiev_\w+) = \{', modifiers + '\n' + ideas, re.M))
    for language in ('english', 'russian'):
        loc = ROOT / f'localisation/{language}/jf_kiev.events_l_{language}.yml'
        assert loc.read_bytes().startswith(b'\xef\xbb\xbf')
        found = re.findall(r'^ (jf_kiev\S+): ".+"$', loc.read_text(encoding='utf-8-sig'), re.M)
        assert len(found) == len(set(found)) and keys <= set(found), keys - set(found)
    gfx = (ROOT / 'interface/jf_kiev.gfx').read_text(encoding='utf-8')
    for i in range(1, 6):
        image = f'gfx/event_pictures/jf_kiev.{i}.tga'
        assert image in gfx and f'GFX_jf_kiev_{i}' in events
        w, h = (210, 176) if i < 4 else (397, 153)
        assert (ROOT / image).stat().st_size == 18 + w*h*3
    print('OK: 16 states, 3 decision windows, 8 AI strategies, 2 languages, 5 pictures')


def history(path):
    return re.findall(r'JF Kiev: (.+)', Path(path).read_text(encoding='utf-8', errors='replace'))


if __name__ == '__main__':
    check()
    if len(sys.argv) == 3:
        before, replay = map(history, sys.argv[1:])
        for marker in ('event 1', 'choice hold', 'event 2', 'choice south'):
            assert before.count(marker) == 1 and marker not in replay, marker
        for marker in ('event 3', 'choice stand', 'kiev news', 'pocket', 'lost time', 'moscow news'):
            assert before.count(marker) == replay.count(marker) == 1, marker
        print('OK: historical branch, September reload and one-time consequences')

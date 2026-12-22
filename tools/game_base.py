"""Refresh data/game from an installed copy of the game. Needed only after a big game update.

python tools/game_base.py "A:\\SteamLibrary\\steamapps\\common\\Hearts of Iron IV"
"""
import os, re, shutil, sys

DST = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'game')
FILES = ['interface/countrytechtreeview.gui', 'common/technology_tags/00_technology.txt',
         'common/countries/colors.txt', 'common/countries/cosmetic.txt'] + [
    f'common/units/equipment/{name}.txt' for name in ('infantry', 'artillery', 'support', 'motorized', 'railway_gun', 'trains')]


def technology_ids(folder):
    """Top level keys of `technologies = { ... }` in every file."""
    ids = []
    for name in sorted(os.listdir(folder)):
        if not name.endswith('.txt'):
            continue
        depth, previous, before = 0, '', ''
        text = re.sub(r'#[^\n]*', '', open(os.path.join(folder, name), encoding='utf-8-sig').read())
        for token in re.findall(r'"[^"]*"|[{}=]|[^\s{}="]+', text):
            if token == '{':
                if depth == 1 and previous == '=':
                    ids.append(before)
                depth += 1
            elif token == '}':
                depth -= 1
            elif token != '=':
                before = token
            previous = token
    return list(dict.fromkeys(ids))


if __name__ == '__main__':
    game = sys.argv[1]
    os.makedirs(DST, exist_ok=True)
    for path in FILES:
        shutil.copyfile(os.path.join(game, path), os.path.join(DST, os.path.basename(path)))
    ids = technology_ids(os.path.join(game, 'common', 'technologies'))
    with open(os.path.join(DST, 'technology_ids.txt'), 'w', encoding='utf-8', newline='\n') as out:
        out.write('\n'.join(ids) + '\n')
    print(len(ids), 'technologies')

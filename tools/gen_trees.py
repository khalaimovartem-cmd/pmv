"""Writes the focus trees of all countries except Russia and the civil war events to build/focus. Run after gen.py, before build.py."""
import os, struct
from focus_lib import OUT, pretty, write
import civil_war, focus_ger, focus_aus, focus_ser, focus_rom, focus_bul, focus_ita, focus_wrs, focus_ukr

TREES = [m.T for m in (focus_ger, focus_aus, focus_ser, focus_rom, focus_bul, focus_ita, focus_wrs, focus_ukr)]


def flag(name, bands):
    """Uncompressed 32-bit TGA, bottom-up, BGRA. A list of bands goes from top to bottom, a tuple from left to right."""
    for sub, w, h in (('', 82, 52), ('medium/', 41, 26), ('small/', 10, 7)):
        if isinstance(bands, tuple):
            rows = b''.join(bytes((*bands[x * len(bands) // w][::-1], 255)) for x in range(w)) * h
        else:
            rows = b''.join(bytes((*bands[(h - 1 - r) * len(bands) // h][::-1], 255)) * w for r in range(h))
        path = f'{OUT}/gfx/flags/{sub}{name}.tga'
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'wb') as f:
            f.write(bytes([0, 0, 2, 0, 0, 0, 0, 0]) + struct.pack('<HHHH', 0, 0, w, h) + bytes([32, 8]) + rows)


if __name__ == '__main__':
    for t in TREES:
        t.write()
        for name, bands in t.flags.items(): flag(name, bands)
    civil_war.write_scripts()
    monthly = '\n'.join(f'''on_monthly_{t.tag} = {{
effect = {{
if = {{
limit = {{ has_global_flag = nd_scenario_1914 }}
{t.low}_monthly = yes
}}
}}
}}''' for t in TREES)
    # ROOT is the new controller, FROM the old one
    front = '\n'.join(f'''if = {{
limit = {{
has_global_flag = nd_scenario_1914
OR = {{
tag = {t.tag}
FROM = {{ tag = {t.tag} }}
}}
}}
{t.tag} = {{ {t.low}_check_events = yes }}
}}''' for t in TREES)
    write('common/on_actions/nd_trees_on_actions.txt', pretty(f'on_actions = {{\n{monthly}\non_state_control_changed = {{\neffect = {{\n{front}\n}}\n}}\n}}'))

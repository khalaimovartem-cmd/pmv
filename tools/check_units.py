"""Every create_unit follows a check that its template exists: tools/unit_templates.py."""
import glob
import os
import re
import sys

from unit_templates import ORDER, read

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MOD = sys.argv[1] if len(sys.argv) > 1 else ROOT + '/november_dawn'
errors, orders = [], 0
restored = {key: name for key, name in re.findall(
    r'^(nd_template_\w+) = \{\n\tif = \{\n\t\tlimit = \{ NOT = \{ has_template = "([^"]+)" \} \}', read(MOD + '/common/scripted_effects/nd_unit_templates.txt'), re.M)}
for path in glob.glob(MOD + '/common/**/*.txt', recursive=True) + glob.glob(MOD + '/events/*.txt'):
    ready = set()
    for line in read(path).split('\n'):
        ready |= {(tag, restored.get(key)) for tag, key in re.findall(r'(\w+) = \{ (nd_template_\w+) = yes \}', line)}
        m = ORDER.search(line)
        if m:
            orders += 1
            if (m[2], m[1]) not in ready:
                errors.append(f'{path}: {m[2]} {m[1]} is not checked')
        else:
            ready = set()
            if 'create_unit = {' in line:
                errors.append(f'{path}: an order that the script cannot read: {line.strip()[:80]}')
print(orders, 'orders,', len(restored), 'templates; errors:', errors)
sys.exit(bool(errors))

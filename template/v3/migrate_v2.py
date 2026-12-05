#!/usr/bin/env python3
"""Convert an old (template/briefing.html) content JSON to the v3 schema: adds "group" to each section.
  python3 template/v3/migrate_v2.py old.json new.json
Groups are inferred from the section id/kicker; check the printed table and edit if one is wrong.
Drops meta.accent / meta.accentDark (the v3 design has fixed colours)."""
import json, sys, importlib.util, os
if len(sys.argv) != 3: sys.exit(__doc__)
here = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(here, 'fill.py'), encoding='utf-8').read().split('def main():')[0]
ns = {}; exec(src, ns)
d = json.load(open(sys.argv[1], encoding='utf-8'))
for k in ('accent', 'accentDark'): d.get('meta', {}).pop(k, None)
for s in d['sections']:
    if not s.get('group'): s['group'] = ns['infer_group'](s) or 'companies'
    print(f"{s['id']:14} -> {s['group']}")
json.dump(d, open(sys.argv[2], 'w', encoding='utf-8'), ensure_ascii=False, indent=1)

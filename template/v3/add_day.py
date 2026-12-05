#!/usr/bin/env python3
"""Register a day on the JCAI Studio homepage (briefings.json).

  python3 template/v3/add_day.py content.json YYYY-MM-DD/briefing.html

Prepends (or updates) that date in briefings.json at the repo root. The homepage reads this file;
the first entry is the Latest hero. Do not edit root index.html. Exits 1 on error, writes nothing.
"""
import json, re, sys, os, html

def plain(v, lang='en'):
    s = v if isinstance(v, str) else (v or {}).get(lang) or (v or {}).get('en') or ''
    s = re.sub(r'<[^>]+>', ' ', s)
    s = html.unescape(s)
    return re.sub(r'\s+', ' ', s).strip()

def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    src, out = sys.argv[1], sys.argv[2]
    data = json.load(open(src, encoding='utf-8'))
    # date and href from the output path: .../YYYY-MM-DD/briefing.html
    out_abs = os.path.abspath(out)
    folder = os.path.basename(os.path.dirname(out_abs))
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', folder):
        sys.exit(f'output path must be inside a YYYY-MM-DD folder, got {folder!r}')
    href = folder + '/' + os.path.basename(out_abs)
    m = data.get('meta') or {}
    en = plain(m.get('lede') or m.get('title'), 'en')
    zh = plain(m.get('lede') or m.get('title'), 'zh')
    if not en:
        sys.exit('content.json has no lede or title to use as a summary')
    entry = {'date': folder, 'href': href, 'summary': {'en': en, 'zh': zh or en}}
    if data.get('audio'):
        entry['audio'] = True

    here = os.path.dirname(os.path.abspath(__file__))
    root = os.path.abspath(os.path.join(here, '..', '..'))
    path = os.path.join(root, 'briefings.json')
    if os.path.exists(path):
        blob = json.load(open(path, encoding='utf-8'))
        if isinstance(blob, list):
            items = blob
        else:
            items = blob.get('briefings') or []
    else:
        items = []
    items = [x for x in items if x.get('date') != folder]
    items.insert(0, entry)
    items.sort(key=lambda x: x.get('date') or '', reverse=True)
    json.dump({'briefings': items}, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    print(f'wrote {path}: {len(items)} days, latest {items[0]["date"]}')

if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""Fill briefing.html with a content JSON.

  python3 fill.py content.json OUT.html [--template path/to/briefing.html]

The template keeps all data in ONE block (<!--DATA-START-->…<!--DATA-END-->). This script validates the
JSON, swaps that block, and updates <title> and the meta description. Nothing else in the page changes.
Exit code 1 + messages on any validation error.
"""
import json, re, sys, os, html
here = os.path.dirname(os.path.abspath(__file__))
args = sys.argv[1:]
tpl = os.path.join(here, 'briefing.html')
if '--template' in args:
    i = args.index('--template'); tpl = args[i+1]; del args[i:i+2]
if len(args) != 2:
    sys.exit(__doc__)
src, out = args
data = json.load(open(src, encoding='utf-8'))
err = []
def bi(path, v, req=True):
    if v is None:
        if req: err.append(f'{path}: missing')
        return
    if isinstance(v, str): return          # plain string = same in both languages
    if not (isinstance(v, dict) and isinstance(v.get('en'), str) and isinstance(v.get('zh'), str) and v['en'].strip() and v['zh'].strip()):
        err.append(f'{path}: needs non-empty "en" and "zh"')
def walk(path, v):                         # any dict with en/zh must have both
    if isinstance(v, dict):
        if ('en' in v) != ('zh' in v): err.append(f'{path}: only one of en/zh present')
        for k, x in v.items(): walk(f'{path}.{k}', x)
    elif isinstance(v, list):
        for i, x in enumerate(v): walk(f'{path}[{i}]', x)
walk('$', data)
m = data.get('meta') or {}
for k in ('storage', 'title', 'dateline'):
    if k not in m: err.append(f'meta.{k}: missing')
if m.get('storage') and not re.fullmatch(r'[a-z][a-z0-9-]*', m['storage']): err.append('meta.storage: lowercase slug')
bi('meta.title', m.get('title')); bi('meta.dateline', m.get('dateline'))
for k in ('eyebrow', 'brand', 'lede'): bi('meta.'+k, m.get(k), False)
a = data.get('audio')
if a:
    for l in ('en', 'zh'):
        x = (a or {}).get(l) or {}
        if not x.get('src'): err.append(f'audio.{l}.src: missing')
        if not isinstance(x.get('dur'), (int, float)): err.append(f'audio.{l}.dur: number (seconds) required')
        if x.get('src') and not os.path.exists(os.path.join(os.path.dirname(os.path.abspath(out)), x['src'])):
            print(f'warning: audio file not found next to output: {x["src"]}', file=sys.stderr)
secs = data.get('sections') or []
if not secs: err.append('sections: empty')
ids = set(); last = {'en': -1, 'zh': -1}
for i, s in enumerate(secs):
    p = f'sections[{i}]'
    sid = s.get('id') or f's{i+1}'
    if sid in ids: err.append(f'{p}.id: duplicate {sid}')
    ids.add(sid)
    bi(p+'.title', s.get('title'))
    if not any(s.get(k) for k in ('paras', 'bullets', 'rows', 'items', 'dek', 'stat', 'quote')): err.append(f'{p}: no body content')
    if a and s.get('t'):
        for l in ('en', 'zh'):
            t = s['t'].get(l)
            if not isinstance(t, (int, float)): err.append(f'{p}.t.{l}: number'); continue
            if t < last[l]: err.append(f'{p}.t.{l}: {t} goes backwards (previous {last[l]})')
            last[l] = t
            if t > a[l]['dur']: err.append(f'{p}.t.{l}: {t} is beyond audio length {a[l]["dur"]}')
    elif a and not s.get('t'): print(f'warning: {p} has no "t" (no Listen button)', file=sys.stderr)
    for r in s.get('rows') or []: bi(p+'.rows.text', r.get('text'))
    if s.get('photo') and not s['photo'].get('src'): err.append(p+'.photo.src missing')
if err:
    print('\n'.join('ERROR '+e for e in err), file=sys.stderr); sys.exit(1)
blob = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/').replace('<!--', '<\\!--')
page = open(tpl, encoding='utf-8').read()
block = '<!--DATA-START--><script type="application/json" id="brief-data">' + blob + '</script><!--DATA-END-->'
page, n = re.subn(r'<!--DATA-START-->.*?<!--DATA-END-->', lambda _: block, page, count=1, flags=re.S)
if n != 1: sys.exit('template has no DATA-START/DATA-END block')
def plain(v, l='en'): return html.unescape(re.sub(r'<[^>]+>', '', v if isinstance(v, str) else v[l]))
title = f"{plain(m['title'])} · {plain(m['dateline'])}"
page = re.sub(r'<title>.*?</title>', lambda _: '<title>' + html.escape(title, quote=False) + '</title>', page, count=1, flags=re.S)
desc = plain(m.get('lede') or m['title'])[:200]
page = re.sub(r'<meta name="description" content="[^"]*">', lambda _: '<meta name="description" content="' + html.escape(desc) + '">', page, count=1)
open(out, 'w', encoding='utf-8').write(page)
print(f'wrote {out}: {len(secs)} sections, {len(page)//1024} KB')

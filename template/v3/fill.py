#!/usr/bin/env python3
"""Fill template/v3/briefing.html (Neighbourly Notes design) with one content JSON.

  python3 template/v3/fill.py content.json OUT.html [--template path/to/briefing.html]

All page data lives in ONE block (<!--DATA-START-->...<!--DATA-END-->). This script validates the JSON, swaps that
block, and updates <title> and the meta description. Exit code 1 + messages (nothing written) on any error.
Warnings (missing source link, missing Listen time, audio file not next to the output) do not block.
"""
import json, re, sys, os, html

GROUPS = ['companies', 'china', 'education', 'onx', 'concept', 'notes']
CHINA = {'deepseek', 'alibaba', 'bytedance', 'tencent', 'baidu', 'moonshot', 'kimi', 'zhipu', 'minimax', 'chinatelecom',
         'qwen', 'doubao', 'huawei', 'xiaomi', 'sensetime', 'iflytek', 'china'}
EDU = re.compile(r'school|education|teacher|student|pisa|vce|vcaa|unesco|korea|europe|virginia|hong kong|australia|university|classroom', re.I)

def infer_group(s):
    sid = (s.get('id') or '').lower()
    if sid == 'onx': return 'onx'
    if sid == 'gaps': return 'notes'
    if sid == 'concept': return 'concept'
    if sid == 'schools' or sid in ('korea', 'europe', 'virginia', 'pisa', 'hongkong'): return 'education'
    if sid in CHINA: return 'china'
    k = s.get('kicker')
    k = (k.get('en') if isinstance(k, dict) else k) or ''
    if re.search(r'\b(china|chinese)\b', k, re.I): return 'china'
    if EDU.search(k): return 'education'
    return None

def main():
    args = sys.argv[1:]
    here = os.path.dirname(os.path.abspath(__file__))
    tpl = os.path.join(here, 'briefing.html')
    if '--template' in args:
        i = args.index('--template'); tpl = args[i + 1]; del args[i:i + 2]
    if len(args) != 2: sys.exit(__doc__)
    src, out = args
    data = json.load(open(src, encoding='utf-8'))
    err, warn = [], []

    def bi(path, v, req=True):
        if v is None:
            if req: err.append(f'{path}: missing')
            return
        if isinstance(v, str):
            if req and not v.strip(): err.append(f'{path}: empty')
            return
        if not (isinstance(v, dict) and isinstance(v.get('en'), str) and isinstance(v.get('zh'), str) and v['en'].strip() and v['zh'].strip()):
            err.append(f'{path}: needs non-empty "en" and "zh"')

    def walk(path, v):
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
    for k in ('eyebrow', 'brand', 'lede'): bi('meta.' + k, m.get(k), False)

    a = data.get('audio')
    outdir = os.path.dirname(os.path.abspath(out))
    if a:
        for l in ('en', 'zh'):
            x = (a or {}).get(l) or {}
            if not x.get('src'): err.append(f'audio.{l}.src: missing')
            if not isinstance(x.get('dur'), (int, float)) or x.get('dur', 0) <= 0: err.append(f'audio.{l}.dur: number (seconds) required')
            if x.get('src') and not os.path.exists(os.path.join(outdir, x['src'])):
                warn.append(f'audio file not found next to output: {x["src"]}')

    secs = data.get('sections') or []
    if not secs: err.append('sections: empty')
    ids = set(); seen = set()
    for i, s in enumerate(secs):
        p = f'sections[{i}]'
        sid = s.get('id')
        if not sid or not re.fullmatch(r'[a-z0-9][a-z0-9-]*', sid): err.append(f'{p}.id: lowercase slug required')
        elif sid in ids: err.append(f'{p}.id: duplicate {sid}')
        ids.add(sid)
        g = s.get('group')
        if g is None:
            g = infer_group(s)
            if g is None: g = 'companies'; warn.append(f'{p} ({sid}): no "group"; defaulted to companies')
            else: warn.append(f'{p} ({sid}): no "group"; inferred "{g}" (set it explicitly)')
            s['group'] = g
        elif g not in GROUPS: err.append(f'{p}.group: "{g}" is not one of {GROUPS}')
        seen.add(s['group'])
        bi(p + '.title', s.get('title'))
        if s.get('kicker') is not None: bi(p + '.kicker', s.get('kicker'), False)
        if not any(s.get(k) for k in ('paras', 'bullets', 'rows', 'items', 'dek', 'stat', 'quote')): err.append(f'{p}: no body content')
        for r in s.get('rows') or []: bi(p + '.rows.text', r.get('text'))
        for it in s.get('items') or []:
            for pp in it.get('paras') or []: bi(p + '.items.paras', pp)
        if s.get('photo') and not s['photo'].get('src'): err.append(p + '.photo.src missing')
        srcs = list(s.get('sources') or []) + [x for it in (s.get('items') or []) for x in (it.get('sources') or [])]
        for x in srcs:
            if not str(x.get('href', '')).startswith('https://') and not str(x.get('href', '')).startswith('http://'): err.append(f'{p}: source link needs an http(s) href: {x}')
            bi(p + '.sources.label', x.get('label'))
        if not srcs and s['group'] != 'notes': warn.append(f'{p} ({sid}): no source link')
        for it in s.get('items') or []:
            if not it.get('sources'): warn.append(f'{p} ({sid}): an item has no source link')
        if a:
            t = s.get('t')
            if t:
                for l in ('en', 'zh'):
                    v = t.get(l)
                    if not isinstance(v, (int, float)): err.append(f'{p}.t.{l}: number required'); continue
                    if v < 0 or v > a[l]['dur']: err.append(f'{p}.t.{l}: {v} is outside the audio length {a[l]["dur"]}')
            else: warn.append(f'{p} ({sid}): no "t" (no Listen button)')
    for l in ('en', 'zh'):
        if a:
            ts = [(s['t'][l], s['id']) for s in secs if isinstance(s.get('t'), dict) and isinstance(s['t'].get(l), (int, float))]
            if len(set(v for v, _ in ts)) != len(ts): err.append(f'audio {l}: two stories share the same start time')
    if err:
        print('\n'.join('ERROR ' + e for e in err), file=sys.stderr); sys.exit(1)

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
    page = re.sub(r'<meta property="og:title" content="[^"]*">', lambda _: '<meta property="og:title" content="' + html.escape(title) + '">', page, count=1)
    page = re.sub(r'<meta property="og:description" content="[^"]*">', lambda _: '<meta property="og:description" content="' + html.escape(desc) + '">', page, count=1)
    open(out, 'w', encoding='utf-8').write(page)
    for w in warn: print('warning:', w, file=sys.stderr)
    print(f'wrote {out}: {len(secs)} stories in {len(seen)} groups, {len(page)//1024} KB')

main()

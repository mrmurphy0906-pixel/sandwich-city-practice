"""Optional: let the owner edit the site from a Google Sheet instead of the Google Sheet.

If sheet.json has a sheet_id, build.py calls apply() which reads three tabs of that Google Sheet
(Menu, Sections, Info) and overlays them on content/*.json. If the sheet can't be read for any
reason, the site is built from content/*.json exactly as before, so a bad edit never takes the site down.
"""
import csv, hashlib, io, json, os, re, urllib.parse, urllib.request

YES = {'y', 'yes', 'true', 'x', '1', '✓'}
LISTS = {'hours', 'catering_offer', 'menu_note', 'package', 'news', 'gallery', 'review'}

def _rows(base, cfg, tab):
    try:
        override = os.environ.get('SHEET_BASE')
        if override:
            txt = open(os.path.join(override, tab + '.csv'), encoding='utf-8-sig').read()
        else:
            url = ('https://docs.google.com/spreadsheets/d/%s/gviz/tq?tqx=out:csv&sheet=%s'
                   % (cfg['sheet_id'], urllib.parse.quote(tab)))
            req = urllib.request.Request(url, headers={'User-Agent': 'site-builder'})
            txt = urllib.request.urlopen(req, timeout=30).read().decode('utf-8-sig')
        if txt.lstrip().lower().startswith('<!doctype') or txt.lstrip().startswith('<html'):
            raise ValueError('sheet is not shared (got a web page instead of data)')
        return [r for r in csv.reader(io.StringIO(txt)) if any(c.strip() for c in r)][1:]
    except Exception as ex:
        print(f'  [sheet] could not read tab "{tab}": {ex}')
        return None

def _slug(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')

def _photo(value, base):
    """Turn what the owner typed in a Photo cell into a path under photos/."""
    v = (value or '').strip()
    if not v:
        return ''
    m = re.search(r'drive\.google\.com/(?:file/d/|open\?id=|uc\?(?:export=\w+&)?id=)([\w-]+)', v)
    if m:
        v = 'https://drive.google.com/uc?export=download&id=' + m.group(1)
    if v.startswith('http'):
        name = 'photos/sheet-' + hashlib.md5(v.encode()).hexdigest()[:10] + '.jpg'
        if os.path.exists(base + name):
            return name
        try:
            data = urllib.request.urlopen(urllib.request.Request(v, headers={'User-Agent': 'site-builder'}), timeout=30).read()
            try:
                from PIL import Image
                im = Image.open(io.BytesIO(data)).convert('RGB')
                if im.width > 900:
                    im = im.resize((900, round(im.height * 900 / im.width)))
                im.save(base + name, quality=82, optimize=True)
            except ImportError:
                open(base + name, 'wb').write(data)
            return name
        except Exception as ex:
            print(f'  [sheet] could not download photo {v}: {ex}')
            return ''
    return v if v.startswith('photos/') else 'photos/' + v.lstrip('/')

def _parts(v, n):
    p = [x.strip() for x in v.split('|')]
    return (p + [''] * n)[:n]

def apply(site, menu, base):
    try:
        cfg = json.load(open(base + 'sheet.json', encoding='utf-8'))
    except Exception:
        return site, menu
    if not (cfg.get('sheet_id') or os.environ.get('SHEET_BASE')):
        return site, menu
    print('Reading the Google Sheet...')
    site = json.loads(json.dumps(site)); site.setdefault('images', {})

    info = _rows(base, cfg, 'Info')
    if info:
        lists = {k: [] for k in LISTS}
        for r in info:
            key = r[0].strip().lower().replace(' ', '_'); val = (r[1] if len(r) > 1 else '').strip()
            if not key:
                continue
            if key in LISTS:
                if val:
                    lists[key].append(val)
            elif key.startswith('image_'):
                if val:
                    site['images'][key[6:]] = _photo(val, base)
            else:
                site[key] = val
        if lists['hours']:
            site['hours'] = [dict(zip(('days', 'time'), _parts(h, 2))) for h in lists['hours']]
        if lists['catering_offer']:
            site['catering_offers'] = lists['catering_offer']
        if lists['menu_note']:
            site['menu_notes'] = lists['menu_note']
        if lists['package']:
            site['catering_packages'] = [dict(zip(('title', 'price', 'detail', 'photo'), _parts(p, 4))) for p in lists['package']]
            for p in site['catering_packages']:
                p['photo'] = _photo(p['photo'], base)
        if lists['review']:
            site['reviews'] = [dict(zip(('quote', 'name', 'source'), _parts(r, 3))) for r in lists['review']]
        if lists['news']:
            site['news'] = [dict(zip(('title', 'source', 'url'), _parts(n, 3))) for n in lists['news']]
        if lists['gallery']:
            site['gallery'] = [dict(zip(('photo', 'caption'), _parts(g, 2))) for g in lists['gallery']]
            for g in site['gallery']:
                g['photo'] = _photo(g['photo'], base)

    rows = _rows(base, cfg, 'Menu')
    if rows:
        secs = _rows(base, cfg, 'Sections') or []
        cats, order = {}, []
        def cat(title):
            if title not in cats:
                cats[title] = {'id': _slug(title), 'title': title, 'short': title, 'note': '', 'items': []}
                order.append(title)
            return cats[title]
        for r in secs:
            r += [''] * 3
            c = cat(r[0].strip())
            c['short'] = r[1].strip() or c['title']; c['note'] = r[2].strip()
            c['id'] = _slug(c['short'])
        for r in rows:
            r += [''] * 7
            if not r[0].strip() or not r[1].strip():
                continue
            it = {'name': r[1].strip(), 'price': r[2].strip(), 'description': r[3].strip(),
                  'photo': _photo(r[4], base), 'home': r[5].strip().lower() in YES,
                  'featured': r[6].strip().lower() in YES}
            cat(r[0].strip())['items'].append(it)
        menu = [cats[t] for t in order if cats[t]['items']]
    print('  Sheet read OK.' if (info or rows) else '  Sheet not read; using the saved content instead.')
    return site, menu

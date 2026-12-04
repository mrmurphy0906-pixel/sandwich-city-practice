"""Builds the website pages from content/site.json and content/menu.json.

You normally never run this by hand: Netlify runs it after every change saved in the
Google Sheet. To preview on your own computer: python3 build.py
"""
import json, os, re
from html import escape as e

BASE = os.path.dirname(os.path.abspath(__file__)) + '/'
SITE = json.load(open(BASE + 'content/site.json', encoding='utf-8'))
MENU = json.load(open(BASE + 'content/menu.json', encoding='utf-8'))['categories']

import sheet_loader
SITE, MENU = sheet_loader.apply(SITE, MENU, BASE)

# ---------- helpers ----------
def g(key, default=''):
    return SITE.get(key, default) or default

def find(name):
    for ext in ('jpg', 'jpeg', 'png', 'webp', 'svg'):
        if os.path.exists(f'{BASE}photos/{name}.{ext}'):
            return f'photos/{name}.{ext}'
    return None

def img_path(key):
    p = (SITE.get('images', {}) or {}).get(key, '')
    if p:
        p = p.lstrip('/')
        if os.path.exists(BASE + p):
            return p
    return find(key)

def slot(key, alt, cls='slot'):
    p = img_path(key)
    return f'<img class="{cls}" src="{e(p)}" alt="{e(alt)}" loading="lazy">' if p else ''

def paras(text, cls=''):
    c = f' class="{cls}"' if cls else ''
    return ''.join(f'<p{c}>{e(p.strip())}</p>' for p in re.split(r'\n\s*\n', text or '') if p.strip())

def item_photo(it):
    p = (it.get('photo') or '').lstrip('/')
    if p and os.path.exists(BASE + p):
        return p
    slug = re.sub(r'[^a-z0-9]+', '-', it['name'].lower()).strip('-')
    return find(slug)

def items(lst, home_only=False):
    out = []
    for it in lst:
        if home_only and not it.get('home'):
            continue
        ph = item_photo(it)
        body = (f'<div class="row"><span class="name">{e(it["name"])}</span><span class="dots"></span>'
                f'<span class="price">{e(it["price"])}</span></div>')
        if it.get('description'):
            body += f'<p>{e(it["description"])}</p>'
        if ph:
            out.append(f'<li class="has-photo"><a class="zoom" href="{e(ph)}" title="Click to enlarge"><img class="thumb" src="{e(ph)}" alt="{e(it["name"])}" loading="lazy"></a><div>{body}</div></li>')
        else:
            out.append(f'<li>{body}</li>')
    return '\n'.join(out)

# ---------- site facts ----------
NAME = g('name', 'Our Business')
LEGAL = g('legal_name', NAME)
PHONE = g('phone')
FAX = g('fax')
TEL = '+1' + re.sub(r'\D', '', PHONE) if PHONE else ''
ADDR = g('address'); CITYNAME = g('city'); STATE = g('state')
CITY = f'{CITYNAME}, {STATE}'.strip(', ')
MAPQ = re.sub(r'\s+', '+', f'{ADDR} {CITYNAME} {STATE}'.strip())
HOURS = SITE.get('hours', []) or []
CLOSED = g('closed_note')
HOURS_SHORT = '<br>'.join(f'{e(h["days"])}, {e(h["time"])}' for h in HOURS)
HOURS_LINES = '<br>'.join(f'{e(h["days"])}: {e(h["time"])}' for h in HOURS) + (f'<br>{e(CLOSED)}' if CLOSED else '')
HOURS_ONE = '; '.join(f'{h["days"]}, {h["time"]}' for h in HOURS)
NAV = [('index.html', 'Home'), ('menu.html', 'Menu'), ('about.html', 'About'), ('catering.html', 'Catering'), ('news.html', 'Photos & News'), ('visit.html', 'Visit')]
SCHEMA = json.dumps({"@context": "https://schema.org", "@type": "Restaurant", "name": NAME, "servesCuisine": "Deli",
    "telephone": TEL, "faxNumber": '+1' + re.sub(r'\D', '', FAX) if FAX else '',
    "address": {"@type": "PostalAddress", "streetAddress": ADDR, "addressLocality": CITYNAME, "addressRegion": STATE}})

FB_ICON = '<svg class="fb-icon" viewBox="0 0 24 24" width="22" height="22" aria-hidden="true"><path fill="#1877f2" d="M9.101 23.691v-7.98H6.627v-3.667h2.474v-1.58c0-4.085 1.848-5.978 5.858-5.978.401 0 .955.042 1.468.103a8.68 8.68 0 0 1 1.141.195v3.325a8.623 8.623 0 0 0-.653-.036 26.805 26.805 0 0 0-.733-.009c-.707 0-1.259.096-1.675.309a1.686 1.686 0 0 0-.679.622c-.258.42-.374.995-.374 1.752v1.297h3.919l-.386 2.103-.287 1.564h-3.246v8.245C19.396 23.238 24 18.179 24 12.044c0-6.627-5.373-12-12-12s-12 5.373-12 12c0 5.628 3.874 10.35 9.101 11.647Z"/></svg>'
FB = f'<p class="social"><a href="{e(g("facebook"))}" target="_blank" rel="noopener">{FB_ICON}<span>Find us on Facebook</span></a></p>' if g('facebook') else ''
LIGHTBOX = '''var lb=document.createElement('div');lb.className='lightbox';lb.innerHTML='<img alt="">';document.body.appendChild(lb);
document.addEventListener('click',function(ev){var a=ev.target.closest&&ev.target.closest('a.zoom');if(a){ev.preventDefault();lb.firstChild.src=a.href;lb.classList.add('on');}else if(lb.classList.contains('on')){lb.classList.remove('on');}});
document.addEventListener('keydown',function(ev){if(ev.key==='Escape')lb.classList.remove('on');});'''.replace('{','{{').replace('}','}}')

_URL = (os.environ.get('URL') or g('site_url')).rstrip('/')
OG = (f'<meta property="og:image" content="{e(_URL)}/og.jpg">\n<meta name="twitter:card" content="summary_large_image">' if _URL else '')

def page(fname, title, desc, body, hero=''):
    logo = img_path('logo')
    brand = f'<img class="logo" src="{e(logo)}" alt="{e(NAME)}">' if logo else e(NAME)
    nav = ''.join(f'<a href="{h}"' + (' class="active"' if h == fname else '') + f'>{t}</a>' for h, t in NAV)
    back = '' if fname == 'index.html' else '<p class="back"><a class="btn btn-outline-dark" href="index.html">&larr; Back to home</a></p>'
    announce = f'<div class="announce">{e(g("announcement"))}</div>' if g('announcement') else ''
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e(title)}</title>
<meta name="description" content="{e(desc)}">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Playfair+Display:wght@600;700;800&family=Lora:ital,wght@0,400;0,600;0,700;1,400&display=swap" rel="stylesheet">
<link rel="icon" type="image/png" href="favicon.png">
<link rel="apple-touch-icon" href="apple-touch-icon.png">
<meta property="og:title" content="{e(title)}">
<meta property="og:description" content="{e(desc)}">
<meta property="og:type" content="website">
{OG}
<link rel="stylesheet" href="styles.css">
<script type="application/ld+json">{SCHEMA}</script>
</head>
<body>
<header class="site-header">
  <a class="brand" href="index.html">{brand}</a>
  <nav id="nav">{nav}</nav>
  <a class="btn btn-small" href="tel:{TEL}">Call<span class="num"> {e(PHONE)}</span></a>
  <button class="menu-btn" id="menuBtn" aria-label="Open menu" aria-expanded="false" aria-controls="nav"><span></span><span></span><span></span></button>
</header>
{announce}
<main>
{hero}
{body.replace('%BACK%', back)}
</main>
<a class="callbar" href="tel:{TEL}">Call to order &middot; {e(PHONE)}</a>
<footer class="site-footer">{FB}<p>&copy; <span id="y">2026</span> {e(LEGAL)}. All rights reserved.</p></footer>
<script>
{LIGHTBOX}
document.getElementById('y').textContent=new Date().getFullYear();
var b=document.getElementById('menuBtn'),n=document.getElementById('nav');
b.addEventListener('click',function(){{var o=n.classList.toggle('open');b.setAttribute('aria-expanded',o);b.setAttribute('aria-label',o?'Close menu':'Open menu');}});
n.addEventListener('click',function(e){{if(e.target.tagName==='A'){{n.classList.remove('open');b.setAttribute('aria-expanded','false');}}}});
</script>
</body>
</html>
"""

def sec(inner, cls=''):
    return f'<section class="section {cls}">{inner}</section>'

INFO = f"""<section class="infobar">
  <div><strong>Address</strong><span>{e(ADDR)}, {e(CITYNAME)}, {e(g('state_abbr', STATE))}</span></div>
  <div><strong>Hours</strong><span>{HOURS_SHORT}</span></div>
  <div><strong>Phone</strong><span><a href="tel:{TEL}">{e(PHONE)}</a></span></div>
""" + (f'  <div><strong>Fax your order</strong><span>{e(FAX)}</span></div>\n' if FAX else '') + "</section>"

COMBO = f"""<div class="deal-box">{slot('combo', 'A sandwich with chips and a pop')}
    <h2>Combo special</h2>
    <p>{e(g('combo_intro'))}</p>
    <div class="two">
      <div><h3>{e(g('chips_title'))}</h3><p>{e(g('chips_text'))}</p></div>
      <div><h3>{e(g('pop_title'))}</h3><p>{e(g('pop_text'))}</p></div>
    </div></div>""" if g('combo_intro') else ''

def write(fname, html):
    open(BASE + fname, 'w', encoding='utf-8').write(html)

# ---------- HOME ----------
hero_img = img_path('hero')
hero_style = (f' style="background-image:linear-gradient(rgba(60,10,10,.7),rgba(60,10,10,.7)),url({e(hero_img)});background-size:cover;background-position:center"' if hero_img else '')
_logo = img_path('logo')
HERO_LOGO = f'<div class="hero-logo"><img src="{e(_logo)}" alt="{e(NAME)}"></div>' if _logo else ''
HERO = f"""<section class="hero"{hero_style}>
  <div class="hero-inner">
    <div class="hero-text">
    <p class="eyebrow">{e(g('hero_eyebrow'))}</p>
    <h1>{e(g('hero_headline'))}</h1>
    <p class="lead">{e(g('hero_subhead'))}</p>
    <div class="actions">
      <a class="btn" href="tel:{TEL}">Call in your order</a>
      <a class="btn btn-outline" href="menu.html">See the menu</a>
    </div>
    </div>
    {HERO_LOGO}
  </div>
</section>"""

home = INFO + sec(f"""{slot('about', 'Inside ' + NAME, 'slot photo-right')}<h2>About {e(NAME)}</h2>
  {paras(g('about_intro'))}
  <p><a class="btn" href="about.html">More about us</a></p>""")

photo_items = [it for c in MENU for it in c['items'] if it.get('featured') and item_photo(it)][:5] or [it for c in MENU for it in c['items'] if item_photo(it)][:4]
if photo_items:
    strip = ''.join(f'<figure><a class="zoom" href="{e(item_photo(it))}"><img src="{e(item_photo(it))}" alt="{e(it["name"])}" loading="lazy"></a><figcaption>{e(it["name"])}</figcaption></figure>' for it in photo_items)
    home += sec(f'<h2>From the counter</h2><div class="strip">{strip}</div><p class="more"><a class="btn" href="menu.html">See the full menu</a></p>')
if COMBO:
    home += sec(COMBO, 'deal')

menu_home = ''
for c in MENU:
    li = items(c['items'], home_only=True)
    if li:
        menu_home += f'<h3 class="mini">{e(c["title"])}</h3><ul class="menu">{li}</ul>'
home += sec(f"""<h2>Menu</h2>
  <p>Gourmet sandwiches, hot paninis, fresh salads, homemade soups and sides. Everything is made to order.</p>
  {menu_home}
  <p class="more"><a class="btn" href="menu.html">See the full menu</a></p>""")
home += sec(f"""<h2>Catering</h2>
  <p>{e(g('catering_intro'))}</p>
  <p><a class="btn" href="catering.html">Catering details</a></p>""", 'section-alt')
FAXFORM = '<a class="btn btn-outline-dark" href="Sandwich_City_Fax_Order.pdf" target="_blank" rel="noopener">Fax order form (PDF)</a>' if os.path.exists(BASE + 'Sandwich_City_Fax_Order.pdf') else ''
home += sec(f"""<h2>Ways to order</h2>
  <div class="cards">
    <div class="card"><h3>Call ahead</h3><p>Call <a href="tel:{TEL}">{e(PHONE)}</a> and we&rsquo;ll have it ready.</p></div>
    {('<div class="card"><h3>Fax your order</h3><p>Fax to ' + e(FAX) + '. Print our order form to fill out.</p><p>' + FAXFORM + '</p></div>') if FAX else ''}
    <div class="card"><h3>Dine in or carry out</h3><p>{HOURS_SHORT}</p></div>
  </div>""")
RV = ''.join(f'<blockquote>&ldquo;{e(r["quote"])}&rdquo;<cite>{e(r.get("name",""))}{(", " + e(r["source"])) if r.get("source") else ""}</cite></blockquote>' for r in SITE.get('reviews', []) if r.get('quote'))
if RV:
    home += sec(f'<h2>What customers say</h2><div class="reviews">{RV}</div>')
home += sec(f"""<h2>Visit us</h2>
  <p><strong>{e(ADDR)}</strong>, {e(CITY)}<br>{HOURS_SHORT}</p>
  <p><a class="btn" href="visit.html">Hours &amp; directions</a></p>""")
write('index.html', page('index.html', f'{NAME} | {CITYNAME}, {g("state_abbr", STATE)}',
    f'{g("hero_eyebrow")}. {g("hero_subhead")} Call {PHONE}.', home, HERO))

# ---------- MENU ----------
jump = ''.join(f'<a href="#{e(c["id"])}">{e(c.get("short") or c["title"])}</a>' for c in MENU) + ('<a href="#combo">Combo</a>' if COMBO else '')
cats = ''
for c in MENU:
    note = f'<p class="note">{e(c["note"])}</p>' if c.get('note') else ''
    cats += f'<h2 class="cat" id="{e(c["id"])}">{e(c["title"])}</h2>{note}<ul class="menu">{items(c["items"])}</ul>'
notes = ''.join(f'<p class="note">{e(n)}</p>' for n in SITE.get('menu_notes', []))
if g('specials_note'):
    notes += f'<p class="note special">{e(g("specials_note"))}</p>'
sweets = f'<h2 class="cat">Sweets</h2><p>{e(g("sweets_text"))}</p>' if g('sweets_text') else ''
fax_line = f' or fax your order to {e(FAX)}' if FAX else ''
menu = sec(f"""%BACK%<h1>Menu</h1>
  {notes}
  <p class="jump">{jump}</p>
  {cats}
  {sweets}
  <div id="combo" class="deal-space">{COMBO}</div>
  <h2 class="cat">Ordering</h2>
  <p>Call <a href="tel:{TEL}">{e(PHONE)}</a>{fax_line}. Dine in, carry out, or delivery to local businesses (see catering).</p>
  <p><a class="btn" href="tel:{TEL}">Call in your order</a> {FAXFORM}</p>""")
write('menu.html', page('menu.html', f'Menu | {NAME}, {CITY}', f'Full {NAME} menu: sandwiches, salads, soups and sides in {CITY}.', menu))

# ---------- ABOUT ----------
ABOUT_GAL = ''.join(f'<figure><a class="zoom" href="{e(x["photo"])}"><img src="{e(x["photo"])}" alt="Inside {e(NAME)}" loading="lazy"></a></figure>' for x in SITE.get('gallery', []) if os.path.exists(BASE + (x.get('photo') or '-')))
ABOUT_GAL = f'<h2>Take a look inside</h2><div class="strip gallery">{ABOUT_GAL}</div><p><a class="btn btn-outline-dark" href="news.html">More photos</a></p>' if ABOUT_GAL else ''
about = sec(f"""%BACK%<h1>About {e(NAME)}</h1>
  {slot('about', 'Inside ' + NAME, 'slot photo-right')}
  <p class="big">{e(g('about_intro'))}</p>
  {paras(g('about_body'))}
  {ABOUT_GAL}
  <h2>More than sandwiches</h2>
  <ul class="checks">
    <li><strong>Homemade soups:</strong> lemon rice and chili daily, plus two more soups of the day</li>
    <li><strong>Fresh salads:</strong> Greek, Chef, House and Chicken Caesar</li>
    <li><strong>Sides:</strong> potato salad, macaroni salad, coleslaw and Greek pasta salad</li>
    <li><strong>Sweets:</strong> {e(g('sweets_text'))}</li>
  </ul>
  <h2>Make it your way</h2>
  <ul class="checks">
    <li>Choose your bread: French roll, wheat, rye or pretzel bun</li>
    <li>Extra meat $2.00 or extra cheese $1.50</li>
    <li>Add chips and a pop to any sandwich for just $1 more</li>
    <li>Half a sandwich and a bowl of soup for $7.99, or a half salad instead</li>
  </ul>
  <h2>Ways to order</h2>
  <div class="cards">
    <div class="card"><h3>Dine in or carry out</h3><p>Open {HOURS_SHORT.replace('<br>', '; ')}</p></div>
    <div class="card"><h3>Call or fax ahead</h3><p>Call <a href="tel:{TEL}">{e(PHONE)}</a>{(' or fax your order to ' + e(FAX)) if FAX else ''} to order ahead.</p></div>
    <div class="card"><h3>Delivery &amp; catering</h3><p>We deliver to local businesses from 11 a.m. to 2 p.m. ($15 minimum), with party platters and bagged lunches for larger occasions.</p></div>
  </div>
  <h2>Come see us</h2>
  <p>We don&rsquo;t do much advertising, because our food does that for us. Stop in and say hello.</p>
  <p>{e(ADDR)}, {e(CITY)}</p>
  <div class="actions"><a class="btn" href="menu.html">See the menu</a><a class="btn btn-outline-dark" href="catering.html">Catering</a><a class="btn btn-outline-dark" href="visit.html">Hours &amp; directions</a></div>""")
write('about.html', page('about.html', f'About | {NAME}, {CITY}', f'About {NAME} in {CITY}.', about))

# ---------- CATERING ----------
pk = ''.join(f'<div class="card pack">' + (f'<a class="zoom" href="{e(p["photo"])}"><img src="{e(p["photo"])}" alt="{e(p["title"])}" loading="lazy"></a>' if p.get('photo') and os.path.exists(BASE + p['photo']) else '') + f'<h3>{e(p["title"])}</h3><p class="price">{e(p["price"])}</p><p>{e(p["detail"])}</p></div>' for p in SITE.get('catering_packages', []))
pk = f'<h2>Prices</h2><div class="cards">{pk}</div>' if pk else ''
offers = ''.join(f'<li>{e(o)}</li>' for o in SITE.get('catering_offers', []))
cat = sec(f"""%BACK%<h1>Catering</h1>
  {slot('catering', 'Party platter')}
  <p>{e(g('catering_intro'))}</p>
  {pk}
  <h2>What we offer</h2>
  <ul class="checks">{offers}</ul>
  <h2>How to order</h2>
  <p>Call <a href="tel:{TEL}">{e(PHONE)}</a>{fax_line}.</p>
  <div class="actions"><a class="btn" href="tel:{TEL}">Call to order catering</a><a class="btn btn-outline-dark" href="menu.html">See the menu</a></div>""")
write('catering.html', page('catering.html', f'Catering | {NAME}, {CITY}', f'Catering from {NAME} in {CITY}.', cat))

# ---------- PHOTOS & NEWS ----------
gal = ''.join(f'<figure><a class="zoom" href="{e(x["photo"])}"><img src="{e(x["photo"])}" alt="{e(x.get("caption") or "Sandwich City photo")}" loading="lazy"></a>' + (f'<figcaption>{e(x["caption"])}</figcaption>' if x.get('caption') else '') + '</figure>' for x in SITE.get('gallery', []) if os.path.exists(BASE + (x.get('photo') or '-')))
news = ''.join(f'<li><a href="{e(n["url"])}" target="_blank" rel="noopener">{e(n["title"])}</a><span>{e(n.get("source",""))}</span></li>' for n in SITE.get('news', []))
fbl = f'<p><a class="btn" href="{e(g("facebook"))}" target="_blank" rel="noopener">{FB_ICON} Follow us on Facebook</a></p>' if g('facebook') else ''
nw = sec(f"""%BACK%<h1>Photos &amp; News</h1>
  {('<h2>Photos</h2><p>Click a photo to enlarge it.</p><div class="strip gallery">' + gal + '</div>') if gal else ''}
  {('<h2>In the news</h2><ul class="news">' + news + '</ul>') if news else ''}
  {fbl}""")
write('news.html', page('news.html', f'Photos & News | {NAME}, {CITY}', f'Photos and news about {NAME} in {CITY}.', nw))

# ---------- VISIT ----------
visit = sec(f"""%BACK%<h1>Visit us</h1>
  {slot('logo', NAME, 'visit-logo')}
  {slot('storefront', NAME + ' storefront')}
  <div class="two">
    <div>
      <h2>Address</h2><p><strong>{e(ADDR)}</strong><br>{e(CITY)}</p>
      <h2>Hours</h2><p>{HOURS_LINES}</p>
      <h2>Contact</h2><p>Phone: <a href="tel:{TEL}">{e(PHONE)}</a>{('<br>Fax orders: ' + e(FAX)) if FAX else ''}</p>
      <p><a class="btn" href="https://www.google.com/maps/search/?api=1&query={MAPQ}" target="_blank" rel="noopener">Get directions</a></p>
    </div>
    <iframe class="map" title="Map to {e(NAME)}" loading="lazy" src="https://www.google.com/maps?q={MAPQ}&amp;output=embed"></iframe>
  </div>""")
write('visit.html', page('visit.html', f'Hours & Directions | {NAME}, {CITY}', f'Hours, address and directions for {NAME}, {ADDR}, {CITY}.', visit))
if _URL:
    pages = ['index', 'menu', 'about', 'catering', 'news', 'visit']
    open(BASE + 'sitemap.xml', 'w').write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + ''.join(f'<url><loc>{_URL}/{"" if p == "index" else p + ".html"}</loc></url>\n' for p in pages) + '</urlset>\n')
    open(BASE + 'robots.txt', 'w').write(f'User-agent: *\nAllow: /\nSitemap: {_URL}/sitemap.xml\n')
print('Built 6 pages.')

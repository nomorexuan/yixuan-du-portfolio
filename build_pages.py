#!/usr/bin/env python3
"""Build static sub-pages for the cargo replica from DOM dumps in /tmp/dump."""
import json, os, re, html, hashlib, urllib.request, urllib.parse, sys

ROOT = os.path.dirname(os.path.abspath(__file__))
DUMP = '/tmp/dump'
ASSETS = os.path.join(ROOT, 'assets')

# 最后一个字段是该页的代表色（原站 Cargo 给每个项目页的 backdrop 渐变色）。
# 首页 / ABOUT / With Blender 原站没有渐变，留空字符串。
PAGES = [
    ('about', 'about.html', 'About', 'About', ''),
    ('spongelike', 'spongelike-museum.html', '1. Spongelike Museum', 'Spongelike Museum', '#F8FF3E'),
    ('ideal', 'ideal-museum.html', '2. the ideal museum', 'The Ideal Museum', '#F9FF5E'),
    ('apple', 'the-apple.html', '1. “The Apple”', '“The Apple”', '#DE0000'),
    ('minnesota', 'designing-minnesota.html', '2. Designing Minnesota', 'Designing Minnesota', '#F8FF3E'),
    ('mapping', 'mapping-the-world.html', '3. Mapping the World', 'Mapping the World', '#BAD9EB'),
    ('itis', 'it-is-but-it-shouldnt-be.html', "4. It is but it shouldn't be", "It is but it shouldn't be", '#FFAA53'),
    ('beatles', 'beatles-book.html', '5. Beatles Book', 'Beatles Book', '#FF5E8D'),
    ('blender', 'practice-with-blender.html', '1. With Blender', 'With Blender', ''),
]

NAV = '''<aside class="nav" aria-label="Index">
  <h1 class="type">
    <a href="index.html">YIXUAN</a> DU<br><br>
    ①BOOK DESIGN
    <ol>
      <li><a href="the-apple.html">“The Apple”</a></li>
      <li><a href="designing-minnesota.html">Designing Minnesota</a></li>
      <li><a href="mapping-the-world.html">Mapping the World</a></li>
      <li><a href="it-is-but-it-shouldnt-be.html">It is but it shouldn't be</a></li>
      <li><a href="beatles-book.html">Beatles Book</a></li>
    </ol>
    <br>
    ❷POSTER
    <ol>
      <li><a href="ideal-museum.html">The Ideal Museum</a></li>
      <li><a href="spongelike-museum.html">Spongelike Museum</a></li>
    </ol>
    <br><br>
    ③3D/MOTION
    <ol>
      <li><a href="practice-with-blender.html">With Blender</a></li>
    </ol>
    <br><br><br>
    <a class="about" href="about.html"><span class="pen">✎</span>ABOUT</a><br><br>
    <a href="mailto:dyx200146@gmail.com">Email</a>
    <div class="mq"><div class="mq__inner"><span>dyx200146@gmail.com</span><span>dyx200146@gmail.com</span></div></div>
    <a href="https://www.instagram.com/yixuan._.du/">Instagram</a>
    <div class="mq"><div class="mq__inner"><span>@yixuan._.du</span><span>@yixuan._.du</span></div></div>
    <a href="https://www.behance.net/dyx200146">Behance</a>
    <div class="mq"><div class="mq__inner"><span>behance.net/dyx200146</span><span>behance.net/dyx200146</span></div></div>
  </h1>
</aside>'''

PAGE_TMPL = '''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{title} — Profilio Yixuan Du</title>
<link rel="icon" href="data:,">
<link rel="stylesheet" href="style.css">
</head>
<body{body_attr}>
{nav}
<main class="feed feed--page">
{body}
</main>
<script src="script.js"></script>
</body>
</html>
'''


ALIGN = """<script>
/* vertical rhythm: snap every top-level block to the y measured on the original page */
(function () {
  var main = document.querySelector('.feed--page');
  if (!main) return;
  function align() {
    [].slice.call(main.children).forEach(function (el) {
      el.style.marginTop = '0px';
      var target = parseFloat(el.getAttribute('data-y'));
      if (isNaN(target)) return;
      var abs = el.getBoundingClientRect().top + window.scrollY;
      el.style.marginTop = Math.max(0, target - abs) + 'px';
    });
  }
  window.addEventListener('load', align);
  window.addEventListener('resize', align);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(align);
  setTimeout(align, 400);
  setTimeout(align, 1200);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', align);
  else align();
})();
</script>"""


def clean(t):
    t = t.replace('\xa0', ' ')
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'\s+([.,!?:;)\]])', r'\1', t)
    t = re.sub(r'\(\s+', '(', t)
    return t


def norm(s):
    return re.sub(r'[^a-z0-9]+', '-', s.lower()).strip('-')


def fetch(src, slug, idx):
    """download a media url into assets/<slug>/, return relative path"""
    m = re.match(r'https://freight\.cargo\.site/w/\d+/(.+)$', src)
    name = src.split('/')[-1].split('?')[0]
    name = re.sub(r'[^A-Za-z0-9._-]', '', name) or 'file'
    folder = os.path.join(ASSETS, slug)
    os.makedirs(folder, exist_ok=True)
    ext = os.path.splitext(name)[1].lower()
    out = os.path.join(folder, '%02d%s' % (idx, ext))
    if not os.path.exists(out):
        url = src
        if m:
            big = 1600
            url = re.sub(r'/w/\d+/', '/w/%d/' % big, src)
        req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
        try:
            with urllib.request.urlopen(req, timeout=90) as r, open(out, 'wb') as f:
                f.write(r.read())
        except Exception as e:
            print('  ! download failed', url[:90], e)
            try:
                req = urllib.request.Request(src, headers={'User-Agent': 'Mozilla/5.0'})
                with urllib.request.urlopen(req, timeout=90) as r, open(out, 'wb') as f:
                    f.write(r.read())
            except Exception as e2:
                print('  ! retry failed', e2)
                return None
    return 'assets/%s/%s' % (slug, os.path.basename(out))


SCALE = 855.0 / 846.0


def box(item):
    w = max(1.0, item.get('w') or 1) * SCALE
    h = max(1.0, item.get('h') or 1) * SCALE
    return 'width:%.1fpx;height:%.1fpx;object-fit:cover;object-position:center' % (w, h)


def is_video(item):
    return item.get('t') == 'VIDEO' or '.mp4' in (item.get('s') or '')


def build(slug, out_file, label, nav_label, accent=''):
    d = json.load(open(os.path.join(DUMP, slug + '.json')))
    allm = [m for m in d.get('media', d.get('all', [])) if m.get('s') and not m['s'].startswith('data:')]
    galleries = d.get('galleries', [])
    # resolve items for galleries that reported none (shadow dom)
    for g in galleries:
        g.setdefault('items', [])
    for g in galleries:
        if not g['items']:
            g['items'] = [m for m in allm if g['y'] - 6 <= m['y'] <= g['y'] + g['h'] + 6]

    for g in galleries:
        seen, uniq = set(), []
        for i in g['items']:
            if i['s'] in seen or i['s'].startswith('data:'):
                continue
            seen.add(i['s'])
            uniq.append(i)
        g['items'] = uniq

    # drop a still image that sits exactly under a video (cargo renders poster + video)
    vids = [m for m in allm if is_video(m)]
    def under_video(m):
        if is_video(m):
            return False
        for v in vids:
            if abs(v['x'] - m['x']) < 6 and abs(v['y'] - m['y']) < 6 and abs(v['w'] - m['w']) < 8:
                return True
        return False
    allm = [m for m in allm if not under_video(m)]

    # ordered elements
    els = []
    for b in d['blocks']:
        for part in re.split(r'\n+', b['tx']):
            t = clean(part)
            if t:
                els.append({'k': 'text', 'y': b['y'], 'h': b['h'], 'fs': b['fs'], 't': t,
                            'x': b.get('x', 564), 'w': b.get('w', 846)})
    for g in galleries:
        g.setdefault('items', [])
    for g in galleries:
        if not g['items']:
            continue
        els.append({'k': 'gal', 'y': g['y'], 'h': g['h'], 'c': g['c'], 'items': g['items']})
    els.sort(key=lambda e: e['y'])

    # merge consecutive text els that share y (split from one block)
    merged, i = [], 0
    while i < len(els):
        e = els[i]
        if e['k'] == 'text':
            group = [e]
            j = i + 1
            while j < len(els) and els[j]['k'] == 'text' and abs(els[j]['y'] - e['y']) < 2:
                group.append(els[j])
                j += 1
            if len(group) > 1:
                merged.append({'k': 'textgroup', 'y': e['y'], 'h': e['h'], 'fs': e['fs'],
                               'x': e.get('x', 564), 'w': e.get('w', 846),
                               'parts': [g['t'] for g in group]})
                i = j
                continue
        merged.append(e)
        i += 1

    body, cursor, idx = [], 0, 1
    used = {}
    for e in merged:
        gap = e['y'] - cursor
        mt = max(0, min(gap, 600))
        style = ' style="margin-top:%dpx" data-y="%d"' % (mt, round(e['y']))
        fs = e.get('fs', 16)
        cls = 't36' if fs >= 35 else ('t34' if fs >= 30 else 'cap')
        if e.get('w', 846) < 700 and e.get('x', 564) > 610:
            cls += ' center'
        if e['k'] == 'textgroup':
            inner = ''.join('<p class="%s">%s</p>' % (cls, html.escape(p)) for p in e['parts'])
            body.append('<div class="blk"%s>%s</div>' % (style, inner))
        elif e['k'] == 'text':
            body.append('<div class="blk"%s><p class="%s">%s</p></div>' % (style, cls, html.escape(e['t'])))
        else:
            cls_g = e['c'].split('.')[0]
            body.append('<div class="blk blk--gal"%s>%s</div>' % (style, render_gallery(e, slug, idx, used)))
        cursor = e['y'] + e['h']

    body_attr = ' style="--accent:%s"' % accent if accent else ''
    doc = PAGE_TMPL.format(title=html.escape(nav_label), nav=NAV,
                           body='\n'.join(body), body_attr=body_attr)
    doc = doc.replace('</body>', ALIGN + '</body>')
    open(os.path.join(ROOT, out_file), 'w').write(doc)
    print('%-28s %5d bytes  %d blocks' % (out_file, len(doc), len(merged)))


def src_for(item, slug, counter):
    key = item['s']
    if key in counter:
        return counter[key]
    path = fetch(key, slug, len(counter) + 1)
    counter[key] = path
    return path


def render_gallery(g, slug, idx, used):
    counter = used
    cls = g['c'].split('.')[0]
    items = g['items']
    W = 846.0
    if cls == 'GALLERY-COLUMNIZED':
        parts = ['<div class="cols">']
        for it in items:
            p = src_for(it, slug, counter)
            if not p:
                continue
            if is_video(it):
                parts.append('<video autoplay muted loop playsinline controls preload="metadata" src="%s"></video>' % p)
            else:
                parts.append('<img src="%s" style="%s" alt="">' % (p, box(it)))
        parts.append('</div>')
        return ''.join(parts)

    # group by rows
    rows, cur = [], []
    for it in sorted(items, key=lambda m: (m['y'], m['x'])):
        if cur and abs(it['y'] - cur[0]['y']) > 12:
            rows.append(cur)
            cur = []
        cur.append(it)
    if cur:
        rows.append(cur)

    xmin = min(m['x'] for m in items)
    xmax = max(m['x'] + m['w'] for m in items)

    if cls == 'GALLERY-SLIDESHOW' or (len(rows) == 1 and xmax - xmin > 1.6 * W and len(items) > 1):
        slides = [m for m in sorted(items, key=lambda m: m['x'])]
        parts = ['<div class="slideshow" data-slideshow><div class="slideshow__track">']
        for it in slides:
            p = src_for(it, slug, counter)
            if not p:
                continue
            if is_video(it):
                parts.append('<video autoplay muted loop playsinline controls preload="metadata" src="%s"></video>' % p)
            else:
                parts.append('<img src="%s" alt="">' % p)
        parts.append('</div><button class="slideshow__nav slideshow__nav--prev" type="button" aria-label="Previous image"></button>'
                     '<button class="slideshow__nav slideshow__nav--next" type="button" aria-label="Next image"></button>'
                     '<div class="slideshow__count">1 / %d</div></div>' % len(slides))
        return ''.join(parts)

    parts = ['<div class="row">']
    for row in rows:
        row = sorted(row, key=lambda m: m['x'])
        gap = 0
        if len(row) > 1:
            gap = max(0, row[1]['x'] - (row[0]['x'] + row[0]['w']))
        parts.append('<div class="row__line" style="gap:%dpx">' % gap)
        for it in row:
            p = src_for(it, slug, counter)
            if not p:
                continue
            w = it['w'] / W * 100
            if is_video(it):
                parts.append('<video style="%s" autoplay muted loop playsinline controls preload="metadata" src="%s"></video>' % (box(it), p))
            else:
                parts.append('<img style="%s" src="%s" alt="">' % (box(it), p))
        parts.append('</div>')
    parts.append('</div>')
    return ''.join(parts)


if __name__ == '__main__':
    only = sys.argv[1:] or None
    for slug, out_file, label, nav_label, accent in PAGES:
        if only and slug not in only:
            continue
        src = os.path.join(DUMP, slug + '.json')
        if not os.path.exists(src):
            print('missing dump', slug)
            continue
        build(slug, out_file, label, nav_label, accent)

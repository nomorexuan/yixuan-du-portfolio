# -*- coding: utf-8 -*-
"""按原站实测数据重建作品集九个子页。

数据来源
  geometry : snapshots/page_spec.json      每个媒体的 x/y/w/h + 原站 DOM 顺序
  structure: orig_shots/orig-<slug>.html   原站 DOM：哪些是 gallery、各自多少张
  text     : snapshots/pristine/<slug>.html  未改动的复刻版文案块（文案逐字保留）
  text y/h : snapshots/original.json        原站右栏文本元素的 x/y/w/h/文案

产物：每个顶层 .blk 都带上原站实测的 data-y；页内对齐脚本用「带符号 margin」把
每个块吸到该 y，于是 1440 宽下与原站逐像素对齐，而窄屏仍然自然流排。
"""
import json
import pathlib
import re
import difflib
import sys

from bs4 import BeautifulSoup

ROOT = pathlib.Path(__file__).resolve().parent.parent
S = pathlib.Path('/workspace/work/snapshots')
PRIS = S / 'pristine'
ORIG = pathlib.Path('/workspace/work/orig_shots')

CONTENT_W = 864.0          # 右栏宽度 @1440 视口
CONTENT_X = 576.0          # 右栏左边缘 @1440 视口
FULL_W = 0.92 * CONTENT_W  # 宽于此值视为独占一行的整宽图
ROW_TOL = 2.0              # 同一行的 y 容差
COL_TOL = 2.0              # 同一列的 x 容差

GALLERY_KIND = {
    'gallery-slideshow': 'slideshow',
    'gallery-justify': 'justify',
    'gallery-grid': 'grid',
    'gallery-columnized': 'columnized',
}

PAGES = {
    'the-apple': '%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-',
    'designing-minnesota': '%E2%86%92-2-designing-minnesota',
    'mapping-the-world': '%E2%86%92-3-mapping-the-world',
    'it-is-but-it-shouldnt-be': '%E2%86%92-4-it-is-but-it-shouldn' + chr(39) + 't-be',
    'beatles-book': '%E2%86%92-5-beatles-book',
    'ideal-museum': '2-the-ideal-museum',
    'spongelike-museum': '1-spongelike-museum',
    'practice-with-blender': '%E2%86%92-1-practice-with-blender',
    'about': 'about',
}


# --------------------------------------------------------------- 文本工具
def norm(s):
    return re.sub(r'\s+', ' ', s or '').strip()


def key(s):
    s = norm(s).lower()
    for a, b in (('\u2019', "'"), ('\u2018', "'"), ('\u201c', '"'), ('\u201d', '"'),
                 ('\u2013', '-'), ('\u2014', '-'), ('\xa0', ' ')):
        s = s.replace(a, b)
    return s


def url_key(u):
    from urllib.parse import unquote
    return unquote(u or '').rstrip('/')


def load_els():
    out = {}
    for name in ('original.json', 'orig_ideal-museum.json', 'orig_it-is-but-it-shouldnt-be.json'):
        p = S / name
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding='utf-8'))
        for pg in (d['pages'] if 'pages' in d else [d]):
            if pg.get('els'):
                out[url_key(pg['url'])] = pg['els']
    return out


def enrich_texts(slug, els):
    """测量数据里的文本被截断到 160 字，这里用原站 HTML 的完整文案补全。"""
    p = ORIG / ('orig-%s.html' % slug)
    if not p.exists():
        return els
    soup = BeautifulSoup(p.read_text(errors='replace'), 'html.parser')
    cands = soup.find_all('bodycopy')
    if not cands:
        return els
    body = max(cands, key=lambda b: len(b.find_all('media-item')))
    full = []
    for el in body.find_all(['h1', 'h2', 'h3', 'p', 'span', 'div', 'figcaption']):
        s = key(el.get_text(' ', strip=True))
        if len(s) > 40:
            full.append(s)
    for e in els:
        s = key(e.get('txt'))
        if len(s) < 150:
            continue
        for f in full:
            if f.startswith(s[:70]):
                e['full_txt'] = f
                break
    # 行内子元素（原站里 <i>Reader</i> 这种）属于上一段，不能单独成块
    inline_tags = ('i', 'em', 'b', 'strong', 'span', 'a')
    for e in els:
        s = key(e.get('txt'))
        if not s:
            continue
        for el in body.find_all(True):
            if key(el.get_text(' ', strip=True)) != s:
                continue
            par = el.parent
            if el.name in inline_tags and par is not None and par.name in (
                    'h1', 'h2', 'h3', 'p', 'span', 'div', 'figcaption'):
                e['inline'] = el.name
                e['inline_parent'] = key(par.get_text(' ', strip=True))
            break
    return els


CAPTION_GAP = 7.8          # 原站 media-item 里「媒体 → 说明文字」的间距


def resolve_captions(sp, els):
    """原站 media-item 的外框含下方说明文字，实测盒高因此偏大。

    若某个文本元素的 y 落在媒体盒内部，说明它是该媒体的 caption，
    媒体自身高度 = caption.y − 媒体.y − 间距。
    """
    fixed = []
    for slug, page in sp.items():
        cands = right_col(els)
        for b in page['blocks']:
            ms = [b] if b['kind'] == 'solo' else b['members']
            for m in ms:
                if not m.get('w') or not m.get('y'):
                    continue
                top = m['y']
                bottom = top + m['h']
                for e in cands:
                    if top < e['y'] < bottom - 1:
                        nh = e['y'] - top - CAPTION_GAP
                        if nh > 20 and nh > m['h'] * 0.5:
                            fixed.append('%s %s h %.1f -> %.1f' % (
                                slug, m['file'].split('/')[-1], m['h'], nh))
                            m['h'] = round(nh, 1)
                        break
    return fixed


def right_col(els):
    """原站右栏（x>=570）的文本元素，按 y 排序。"""
    out = [e for e in els
           if e.get('x') is not None and e['x'] >= 565
           and 'marquee' not in (e.get('cls') or '')
           and e.get('txt') and e['txt'].strip()]
    return sorted(out, key=lambda e: (e['y'], e['x']))


def match_el(txt, cands):
    """把一段文案对到原站最贴切的元素上。"""
    t = key(txt)
    if len(t) < 3:
        return None
    best = None
    for e in cands:
        rt = key(e.get('full_txt') or e['txt'])
        if not rt:
            continue
        if t in rt:
            score = 2.0 + len(t) / len(rt)
        elif rt in t:
            score = 1.0 + len(rt) / len(t)
        else:
            r = difflib.SequenceMatcher(None, t[:90], rt[:90]).ratio()
            if r < 0.6:
                continue
            score = r
        if best is None or score > best[0]:
            best = (score, e)
    return best[1] if best else None


# --------------------------------------------------------------- 原站 DOM 结构
def dom_groups(slug):
    """按原站 DOM 顺序给出媒体分组：gallery(类型, 张数) 或独立 media-item。

    相邻的独立 media-item 合并成一段 seq（原站对它们用同一套流排规则）。
    """
    p = ORIG / ('orig-%s.html' % slug)
    if not p.exists():
        return None
    soup = BeautifulSoup(p.read_text(errors='replace'), 'html.parser')
    # 页面里有多个 bodycopy：第一个是左侧导航栏，取媒体最多的那个（右栏）
    cands = soup.find_all('bodycopy')
    if not cands:
        return None
    body = max(cands, key=lambda b: len(b.find_all('media-item')))
    raw = []

    def walk(node):
        for ch in getattr(node, 'children', []):
            name = getattr(ch, 'name', None)
            if name in GALLERY_KIND:
                raw.append(('gallery', GALLERY_KIND[name], len(ch.find_all('media-item'))))
                continue
            if name == 'media-item':
                raw.append(('solo', 'solo', 1))
                walk(ch)          # caption 里可能嵌套 gallery（mapping 的做法）
                continue
            walk(ch)

    walk(body)
    out = []
    for kind, sub, n in raw:
        if kind == 'solo' and out and out[-1][0] == 'seq':
            out[-1][2] += n
        elif kind == 'solo':
            out.append(['seq', 'seq', n])
        else:
            out.append(['gallery', sub, n])
    return out


# --------------------------------------------------------------- 媒体工具
def pct(v, base=CONTENT_W):
    return v / base * 100.0


def media_style(m, base=CONTENT_W):
    return ('width:%.4f%%;height:auto;aspect-ratio:%d/%d;'
            'object-fit:cover;object-position:center' % (pct(m['w'], base), round(m['w']), round(m['h'])))


# 原站用 eye-roll 效果的媒体：滚动到位时图片才逐渐"睁开"
EYE_ROLL_FILES = {
    'assets/apple/03.png', 'assets/apple/06.png',
    'assets/apple/08.png', 'assets/apple/10.png',
}

# 原站 designing-minnesota 的 flying-object：一张图从视口外飞过，边飞边转
FLYING_HTML = (
    '<div class="flying" aria-hidden="true">'
    '<div class="flying__flier flying__flier--1"><span class="flying__spin">'
    '<img src="assets/flying/flying.jpg" alt="" decoding="async"></span></div>'
    '<div class="flying__flier flying__flier--2"><span class="flying__spin">'
    '<img src="assets/flying/flying.jpg" alt="" decoding="async"></span></div>'
    '<div class="flying__flier flying__flier--3"><span class="flying__spin">'
    '<img src="assets/flying/flying.jpg" alt="" decoding="async"></span></div>'
    '<div class="flying__flier flying__flier--4"><span class="flying__spin">'
    '<img src="assets/flying/flying.jpg" alt="" decoding="async"></span></div>'
    '</div>'
)


def media_tag(m, extra='', lazy=True, base=CONTENT_W):
    f = m.get('file') or ''
    style = media_style(m, base) + extra
    if f.lower().endswith(('.mp4', '.mov', '.webm')):
        return ('<video style="%s" src="%s" autoplay muted loop playsinline '
                'controls preload="metadata"></video>' % (style, f))
    if f in EYE_ROLL_FILES:
        # 原站 eye-roll：动画发生在外层壳（figure）上，壳才是对应原站 media-item 的那个盒
        return ('<span class="er" style="%s"><img style="width:100%%;height:100%%;'
                'object-fit:cover;object-position:center" src="%s" alt="" loading="%s" '
                'decoding="async"></span>' % (style, f, 'lazy' if lazy else 'eager'))
    return ('<img style="%s" src="%s" alt="" loading="%s" decoding="async">'
            % (style, f, 'lazy' if lazy else 'eager'))


def rows_of(members):
    rows = []
    for m in sorted(members, key=lambda z: z['y']):
        if rows and abs(rows[-1][0]['y'] - m['y']) <= ROW_TOL:
            rows[-1].append(m)
        else:
            rows.append([m])
    return [sorted(r, key=lambda z: z['x']) for r in rows]


def cols_of(members):
    cols = []
    for m in sorted(members, key=lambda z: (z['x'], z['y'])):
        if cols and abs(cols[-1][0]['x'] - m['x']) <= COL_TOL:
            cols[-1].append(m)
        else:
            cols.append([m])
    for c in cols:
        c.sort(key=lambda z: z['y'])
    return cols


def is_masonry(items):
    """原站有两种排布：justify（同行等高、整行铺满）与砌石（同列等宽、逐列堆叠）。

    判据：能按 x 分列且每列宽度一致 → 砌石；否则按行。
    """
    cols = cols_of(items)
    if len(cols) < 2:
        return False
    for c in cols:
        ws = [m['w'] for m in c]
        if max(ws) - min(ws) > 2.0:
            return False
        for a, b in zip(c, c[1:]):
            if b['y'] < a['y'] + a['h'] - 1.0:
                return False
    return True


def render_row(items, lazy=True):
    """一行：flex 行内每个媒体按实测宽度占位，间距用逐项 margin-left 还原。"""
    out = ['<div class="row__line">']
    prev = None
    for m in items:
        extra = ''
        if prev is None:
            off = m['x'] - CONTENT_X
            if abs(off) > 1.0:
                extra += ';margin-left:%.2fpx' % off
        else:
            gap = m['x'] - (prev['x'] + prev['w'])
            if abs(gap) > 0.05:
                extra += ';margin-left:%.2fpx' % gap
        out.append(media_tag(m, extra, lazy=lazy))
        prev = m
    out.append('</div>')
    return ''.join(out)


def render_cols(cols, lazy=True):
    """多列：每列一个 flex 子盒，列内按实测 y 堆叠。"""
    out = ['<div class="mcol" style="display:flex;align-items:flex-start">']
    prev_x = None
    prev_w = None
    for col in cols:
        cw = max(m['w'] for m in col)
        extra = ''
        if prev_x is None:
            off = col[0]['x'] - CONTENT_X
            if abs(off) > 1.0:
                extra = ';margin-left:%.2fpx' % off
        else:
            gap = col[0]['x'] - (prev_x + prev_w)
            if abs(gap) > 0.05:
                extra = ';margin-left:%.2fpx' % gap
        out.append('<div class="mcol__col" style="width:%.4f%%;flex:0 0 %.4f%%%s">'
                   % (pct(cw), pct(cw), extra))
        prev_bottom = None
        for m in col:
            e = ''
            if prev_bottom is not None:
                gap = m['y'] - prev_bottom
                if abs(gap) > 0.05:
                    e += ';margin-top:%.2fpx' % gap
            out.append(media_tag(m, e, lazy=lazy, base=cw))
            prev_bottom = m['y'] + m['h']
        out.append('</div>')
        prev_x = col[0]['x']
        prev_w = cw
    out.append('</div>')
    return ''.join(out)


def resolve_slideshow(members):
    """还原原站无限轮播轨道的真实顺序与初始位移。

    原站把末尾若干张排到首张之前（无限循环的「克隆」段），因此实测 x 里会出现
    负数/小于右栏左边界的成员；把它们转到轨道开头并整体左移即可复现。

    实测 x 一律不改（规格是原站测量记录）；只有测不到尺寸/位置的成员才回填推算值。
    """
    n = len(members)
    known = [m for m in members if m['x']]
    xs = set(round(m['x'], 1) for m in known)
    stacked = len(xs) == 1 and len(known) >= 2      # scrub 轮播：所有幻灯叠在同一位置
    base_y = min((m['y'] for m in known if m['y']), default=0.0)
    if stacked:
        k = 0
        order = list(members)
        for i, m in enumerate(order):
            if not m['x']:
                m['x'] = CONTENT_X
            if not m['w']:
                m['w'] = CONTENT_W
                m['h'] = CONTENT_W
            if not m['y']:
                m['y'] = base_y
        return order, k, True
    before = [m for m in known if m['x'] < CONTENT_X]
    k = len(before)
    order = (members[n - k:] + members[:n - k]) if k else list(members)
    for i, m in enumerate(order):
        if not m['x']:
            m['x'] = CONTENT_X + (i - k) * CONTENT_W   # 未测到位置的成员：回填推算值
            m['w'] = CONTENT_W
            m['h'] = CONTENT_W
        if not m['y']:
            m['y'] = base_y
    return order, k, False


def render_slideshow(members, k, stacked=False):
    mode = ' data-mode="stacked"' if stacked else ''
    cls = 'slideshow slideshow--stacked' if stacked else 'slideshow'
    parts = ['<div class="%s" data-slideshow%s data-start="%d"><div class="slideshow__track">'
             % (cls, mode, k)]
    for m in members:
        parts.append(media_tag(m, lazy=False))
    parts.append('</div>')
    parts.append('<button class="slideshow__nav slideshow__nav--prev" type="button" aria-label="Previous image"></button>')
    parts.append('<button class="slideshow__nav slideshow__nav--next" type="button" aria-label="Next image"></button>')
    parts.append('<div class="slideshow__count">1 / %d</div></div>' % len(members))
    return ''.join(parts)


# --------------------------------------------------------------- 分组
def make_units(members, kind):
    """一组媒体 → 若干排版单元。"""
    units = []
    if kind in ('justify', 'grid'):
        for r in rows_of(members):
            units.append({'kind': 'row', 'items': r, 'y': r[0]['y']})
        return units
    if kind == 'columnized':
        cols = cols_of(members)
        return [{'kind': 'cols', 'cols': cols, 'y': min(m['y'] for m in members)}]
    if kind == 'slideshow':
        ms, k, stacked = resolve_slideshow(members)
        return [{'kind': 'slideshow', 'members': ms, 'start': k,
                 'stacked': stacked, 'y': min(m['y'] for m in ms if m['y'])}]
    # 独立 media-item：整宽图各自成行，其余按 justify / 砌石判定
    chunk = []
    for m in sorted(members, key=lambda z: (z['y'], z['x'])):
        if m['w'] >= FULL_W:
            if chunk:
                units.extend(make_seq_units(chunk))
                chunk = []
            units.append({'kind': 'row', 'items': [m], 'y': m['y']})
        else:
            chunk.append(m)
    if chunk:
        units.extend(make_seq_units(chunk))
    return units


def make_seq_units(chunk):
    """独立媒体的一段：同列等宽 → 砌石；否则按行。"""
    if len(chunk) == 1:
        return [{'kind': 'row', 'items': chunk, 'y': chunk[0]['y']}]
    if is_masonry(chunk):
        return [{'kind': 'cols', 'cols': cols_of(chunk), 'y': min(m['y'] for m in chunk)}]
    rows = rows_of(chunk)
    return [{'kind': 'row', 'items': r, 'y': r[0]['y']} for r in rows]


def group_units(spec_blocks, groups):
    """按原站 DOM 分组切分规格，再转成排版单元。"""
    flat = []
    for b in spec_blocks:
        ms = [b] if b['kind'] == 'solo' else b['members']
        for m in ms:
            if not m.get('w'):
                # 原站的装饰性 flying-object / 未测到尺寸的元素，不进常规流
                continue
            flat.append(m)
    units = []
    if not groups:
        for b in spec_blocks:
            ms = [b] if b['kind'] == 'solo' else b['members']
            units.extend(make_units(ms, b['kind'] if b['kind'] != 'solo' else 'seq'))
        return units, flat
    i = 0
    for kind, sub, n in groups:
        chunk = flat[i:i + n]
        i += n
        if not chunk:
            continue
        if kind == 'seq':
            units.extend(make_seq_units(chunk))
        else:
            units.extend(make_units(chunk, sub))
    if i < len(flat):
        print('   ! 多余 %d 个未归属媒体：%s' % (len(flat) - i,
                                          ' '.join(m['file'].split('/')[-1] for m in flat[i:])))
    return units, flat


# --------------------------------------------------------------- 文本块
def text_blocks(slug, cands):
    """从原版页面取出文案块，并给每块配上原站实测的 y / 高度。"""
    soup = BeautifulSoup((PRIS / (slug + '.html')).read_text(encoding='utf-8'), 'html.parser')
    feed = soup.select_one('main.feed--page')
    out = []
    for el in feed.find_all('div', recursive=False):
        if el.find(['img', 'video']):
            continue
        ps = el.find_all('p')
        if not ps:
            continue
        ys, hs = [], []
        last = None
        inline = None
        inline_parent = None
        for p in ps:
            e = match_el(p.get_text(' ', strip=True), cands)
            if e is not None:
                last = e
                if e.get('inline'):
                    inline = e['inline']
                    inline_parent = e.get('inline_parent')
            if last is not None:
                ys.append(last['y'])
                hs.append(last['y'] + (last.get('h') or 0))
        y = min(ys) if ys else None
        bottom = max(hs) if hs else None
        out.append({'el': el, 'y': y, 'bottom': bottom, 'owner': last,
                    'inline': inline, 'inline_parent': inline_parent})
    # 同一个原站元素被拆成多段时合并回一块（原站用 <br><br> 分段，合并后自然排）
    merged = []
    for tb in out:
        if tb.get('inline') and merged:
            prev = merged[-1]
            # 只有当行内元素的父段落正是上一块时，才并进去
            owner = prev.get('owner')
            owner_txt = key(owner.get('full_txt') or owner['txt']) if owner else ''
            parent_txt = tb.get('inline_parent') or ''
            same_para = bool(parent_txt) and (owner_txt.startswith(parent_txt[:60])
                                             or parent_txt.startswith(owner_txt[:60])
                                             or parent_txt[:60] in owner_txt)
            ps_prev = prev['el'].find_all('p')
            ps_cur = tb['el'].find_all('p')
            if same_para and ps_prev and ps_cur:
                frag = ''.join(p.decode_contents() for p in ps_cur)
                tag = tb['inline']
                if tag in ('i', 'em', 'b', 'strong'):
                    # 原站实测：句末标点在行内标签之外（直接文本里能看到那个句点）
                    m = re.match(r'^(.*?)([.,;:!?]+)$', frag, re.S)
                    if m:
                        frag = '<%s>%s</%s>%s' % (tag, m.group(1), tag, m.group(2))
                    else:
                        frag = '<%s>%s</%s>' % (tag, frag, tag)
                # 原站实测：行内元素前有空格（"...which called " 的空格在被替换处）
                if not ps_prev[-1].get_text().endswith((' ', '\n', '\t')):
                    ps_prev[-1].append(' ')
                ps_prev[-1].append(BeautifulSoup(frag, 'html.parser'))
                prev['y'] = prev['y'] if prev['y'] is not None else tb['y']
                continue
        if merged and tb['owner'] is not None and merged[-1]['owner'] is tb['owner']:
            prev = merged[-1]
            prev['el'].append(tb['el'])
            if tb['y'] is not None:
                prev['y'] = min(prev['y'], tb['y']) if prev['y'] is not None else tb['y']
            if tb['bottom'] is not None:
                prev['bottom'] = max(prev['bottom'], tb['bottom']) if prev['bottom'] is not None else tb['bottom']
        else:
            merged.append(tb)
    return merged


ALIGN_JS = """<script>
/* vertical rhythm: snap every top-level block to the y measured on the original page */
(function () {
  var main = document.querySelector('.feed--page');
  if (!main) return;
  function align() {
    var blocks = [].slice.call(main.children);
    var bottom = 0;
    blocks.forEach(function (el) {
      el.style.marginTop = '0px';
      var h = el.getBoundingClientRect().height;
      var top = bottom;
      var target = parseFloat(el.getAttribute('data-y'));
      if (isNaN(target)) { bottom = top + h; return; }
      el.style.marginTop = (target - top) + 'px';
      bottom = target + h;
    });
  }
  function schedule() { align(); requestAnimationFrame(align); }
  window.addEventListener('load', schedule);
  window.addEventListener('resize', schedule);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(schedule);
  [].slice.call(document.images).forEach(function (im) {
    if (im.complete) return;
    im.addEventListener('load', schedule);
    im.addEventListener('error', schedule);
  });
  setTimeout(schedule, 300);
  setTimeout(schedule, 900);
  setTimeout(schedule, 2000);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', schedule);
  else schedule();
})();
</script>"""


# --------------------------------------------------------------- 主流程
def unit_html(u):
    if u['kind'] == 'slideshow':
        return render_slideshow(u['members'], u['start'], u.get('stacked'))
    if u['kind'] == 'cols':
        return render_cols(u['cols'])
    if u['kind'] == 'row':
        return render_row(u['items'])
    raise ValueError(u['kind'])


def fix_captions(slug, sp, cands):
    for b in sp['blocks']:
        ms = [b] if b['kind'] == 'solo' else b['members']
        for m in ms:
            if not m.get('w') or not m.get('y'):
                continue
            top = m['y']
            bottom = top + m['h']
            for e in cands:
                if top < e['y'] < bottom - 1:
                    # 只认真正的说明文字：正文较长，或元素本身就是 caption/figcaption
                    txt = (e.get('full_txt') or e.get('txt') or '')
                    cls = (e.get('cls') or '').lower()
                    if len(txt) < 25 and 'caption' not in cls and e.get('tag') != 'figcaption':
                        continue
                    nh = e['y'] - top - CAPTION_GAP
                    if nh > 20 and nh > m['h'] * 0.5:
                        print('   · caption 修正 %s %s h %.1f -> %.1f' % (
                            slug, m['file'].split('/')[-1], m['h'], nh))
                        m['h'] = round(nh, 1)
                    break


def merge_punct_paragraphs(el):
    """原站的句末标点紧跟上一句同一行（"...Glasgow School of Art."），
    复刻版却把句点单独放了一个 <p>，渲染会多出一行。"""
    ps = el.find_all('p')
    i = 1
    while i < len(ps):
        p = ps[i]
        t = p.get_text(' ', strip=True)
        if t and not re.sub(r'[^\w]', '', t):
            prev = ps[i - 1]
            prev.append(t)
            p.decompose()
            ps = el.find_all('p')
            continue
        i += 1


def restore_inline_italics(el, cands, y, bottom):
    """原站里 <i>Sichuan Fine Arts Institute</i> 这类行内斜体，复刻版做成了纯文本。
    这里按原站实测把对应文字包回 <i>。
    只处理落在本块纵向范围内、且在右栏的行内元素，避免把正文里同名的普通词误包。"""
    inls = []
    for e in cands:
        tag = (e.get('tag') or '').lower()
        cls = (e.get('cls') or '').lower()
        t = (e.get('txt') or '').strip()
        if tag not in ('i', 'em', 'b', 'strong'):
            continue
        if 'marquee' in cls or 'marquee' in tag or 'caption' in cls:
            continue
        if len(t) < 3:
            continue
        if y is not None and bottom is not None and not (y - 1 <= e['y'] <= bottom + 1):
            continue
        inls.append((tag, t))
    if not inls:
        return
    for p in el.find_all('p'):
        if p.find(['i', 'em', 'b', 'strong']):
            continue
        html = p.decode_contents()
        for tag, txt in inls:
            if key(txt) not in key(p.get_text(' ', strip=True)):
                continue
            m = re.search(re.escape(txt), html, re.I)
            if not m:
                continue
            html = (html[:m.start()] + '<%s>%s</%s>' % (tag, m.group(0), tag)
                    + html[m.end():])
            p.clear()
            p.append(BeautifulSoup(html, 'html.parser'))
            break


def rebuild(slug, sp, els_by_url, dry=False):
    path = ROOT / (slug + '.html')
    raw = path.read_text(encoding='utf-8')
    ms = raw.index('<main class="feed feed--page">')
    me = raw.index('</main>', ms)
    head, tail = raw[:ms], raw[me:]
    tail = re.sub(r'<script>\s*/\* vertical rhythm:.*?</script>', ALIGN_JS, tail, flags=re.S)

    url = PAGES.get(slug)
    raw_els = enrich_texts(slug, els_by_url.get(url_key('https://yixuandu.cargo.site/' + url), [])) if url else []
    cands = right_col(raw_els)
    fix_captions(slug, sp, cands)

    blocks = []
    for tb in text_blocks(slug, cands):
        el = tb['el']
        restore_inline_italics(el, cands, tb.get('y'), tb.get('bottom'))
        merge_punct_paragraphs(el)
        y = tb['y']
        style = (el.get('style') or '')
        style = re.sub(r'data-y="-?[\d.]+"', '', style).strip()
        style = re.sub(r'margin-top:-?[\d.]+px', '', style).strip()
        if tb['bottom'] is not None and tb['y'] is not None:
            h = tb['bottom'] - tb['y']
            if h > 0:
                style = (style + ';' if style else '') + 'min-height:%.1fpx' % h
        blocks.append({'kind': 'text', 'y': y if y is not None else 0.0,
                       'html': '<div class="%s" style="%s" data-y="%s">%s</div>' % (
                           ' '.join(el.get('class') or []) or 'blk', style,
                           ('%.1f' % y) if y is not None else '0',
                           ''.join(str(p) for p in el.find_all('p')))})

    groups = dom_groups(slug)
    units, flat = group_units(sp['blocks'], groups)
    for u in units:
        blocks.append({'kind': 'media', 'y': u['y'],
                       'html': '<div class="blk blk--gal" style="margin-top:0px" data-y="%.1f">%s</div>'
                               % (u['y'], unit_html(u))})

    blocks.sort(key=lambda b: b['y'])
    parts = [b['html'] for b in blocks]

    out = head + '<main class="feed feed--page">\n' + '\n'.join(parts) + '\n' + tail
    if slug == 'designing-minnesota':
        # 飞行物体放在 main 之外：不进文档流，页高与几何校验都不受影响
        out = out.replace('</main>', '</main>\n' + FLYING_HTML, 1)
    if not dry:
        path.write_text(out, encoding='utf-8')
    ntext = sum(1 for b in blocks if b['kind'] == 'text')
    return '块 %d (文本 %d 媒体 %d)' % (len(blocks), ntext, len(blocks) - ntext)


def main():
    spath = S / 'page_spec.json'
    spec = json.loads(spath.read_text(encoding='utf-8'))
    els = load_els()
    dry = '--dry' in sys.argv
    only = [a for a in sys.argv[1:] if not a.startswith('--')] or None
    for slug, sp in spec.items():
        if only and slug not in only:
            continue
        print('%-28s %s' % (slug, rebuild(slug, sp, els, dry=dry)))
    if not dry:
        # 轮播里未测到尺寸的成员在此被补全，回写规格保持单一事实源
        spath.write_text(json.dumps(spec, ensure_ascii=False, indent=1), encoding='utf-8')


if __name__ == '__main__':
    main()

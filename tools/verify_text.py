# -*- coding: utf-8 -*-
"""文本保真校验：复刻版文案块的位置 vs 原站实测文本元素。

原站实测（original.json 等）里每个文本元素单独记录 x/y/h/txt，行内元素
（<i>Reader</i> 这类）单独成一条，且原站文本被截断到 160 字。

复刻版把行内元素并回了上一段，所以不能拿「一条实测元素 ↔ 一个复刻块」硬对齐。
做法：
  1. 把原站实测元素分组成「原站块」：行内元素并入垂直范围包含它的宿主块；
  2. 动态规划把原站块序列切成若干连续段，一段对应一个复刻块
     （匹配条件：段内文字 ⊆ 复刻块文字，且覆盖相似度足够高）；
  3. 每段的期望 y = 段内元素的最小 y，与复刻块实际 y 比较。
"""
import json
import pathlib
import re
import sys
import difflib
from collections import Counter

from playwright.sync_api import sync_playwright

S = pathlib.Path('/workspace/work/snapshots')
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 4174
BASE = sys.argv[2] if len(sys.argv) > 2 else None   # 可选：直接校验线上地址
TOL = 2.0
INLINE_TAGS = ('i', 'em', 'b', 'strong', 'span', 'a', 'small', 'u', 'sub', 'sup')

URLS = {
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


def words(s):
    return re.findall(r'[0-9a-z]+', (s or '').lower())


def alnum(s):
    return ''.join(words(s))


def load_els():
    from urllib.parse import unquote
    out = {}
    for name in ('original.json', 'orig_ideal-museum.json', 'orig_it-is-but-it-shouldnt-be.json'):
        p = S / name
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding='utf-8'))
        for pg in (d['pages'] if 'pages' in d else [d]):
            if pg.get('els'):
                out[unquote(pg['url']).rstrip('/')] = pg['els']
    return out


def group_blocks(els):
    """原站实测元素 -> 原站块：行内元素并入垂直范围包含它的宿主块。"""
    blocks = []
    for e in sorted(els, key=lambda e: (e['y'], e['x'])):
        tag = (e.get('tag') or '').lower()
        cls = (e.get('cls') or '').lower()
        host = None
        if tag in INLINE_TAGS and 'caption' not in cls:
            for b in reversed(blocks):
                if (b['y'] <= e['y']
                        and e['y'] + (e.get('h') or 0) <= b['y'] + b['h'] + 1
                        and e['x'] >= b['x'] - 1):
                    host = b
                    break
        if host is None:
            blocks.append({'y': e['y'], 'h': e.get('h') or 0, 'x': e['x'],
                           'txt': e['txt'], 'words': Counter(words(e['txt']))})
        else:
            host['txt'] = host['txt'] + ' ' + e['txt']
            host['words'] = host['words'] + Counter(words(e['txt']))
            host['h'] = max(host['h'], e['y'] + (e.get('h') or 0) - host['y'])
    return blocks


def seg_of(blocks, k, j):
    """原站块 blocks[k:j] 合成一段：合并文字 + 段顶 y + 段底。"""
    seg = {'y': min(b['y'] for b in blocks[k:j]),
           'bottom': max(b['y'] + b['h'] for b in blocks[k:j]),
           'txt': ' '.join(b['txt'] for b in blocks[k:j])}
    wc = Counter()
    for b in blocks[k:j]:
        wc = wc + b['words']
    seg['words'] = wc
    return seg


def seg_matches(seg, rep):
    """段内文字必须被复刻块覆盖。

    两处宽容：原站实测文本被截断到 160 字，末尾会切出半个词（uploade / on），
    只宽容最后一个词；原站文本被行内元素切开，词序与复刻版不同，所以按词频比。
    """
    sw, rw = seg['words'], rep['words']
    if not sw or not rw:
        return False
    items = list(sw.items())
    for i, (w, c) in enumerate(items):
        if rw.get(w, 0) >= c:
            continue
        if i == len(items) - 1:
            continue          # 截断残词
        return False
    # 段不能只覆盖复刻块的一小截（否则短块会被长块抢走）
    # 原站实测文本被截断在 160 字符，长段落里段只占复刻全文的 1/6 也算合法
    if sum(sw.values()) < 0.12 * sum(rw.values()):
        return False
    return True


def align(blocks, reps):
    """DP：把原站块序列切成 m 段对应 m 个复刻块，最小化总纵向误差。"""
    n, m = len(blocks), len(reps)
    INF = float('inf')
    dp = [[INF] * (n + 1) for _ in range(m + 1)]
    back = [[None] * (n + 1) for _ in range(m + 1)]
    dp[0][0] = 0.0
    segs = {}
    for i in range(1, m + 1):
        rep = reps[i - 1]
        for j in range(1, n + 1):
            for k in range(j):
                if dp[i - 1][k] == INF:
                    continue
                sk = (k, j)
                seg = segs.get(sk)
                if seg is None:
                    seg = segs[sk] = seg_of(blocks, k, j)
                if not seg_matches(seg, rep):
                    continue
                cost = dp[i - 1][k] + abs(seg['y'] - rep['y'])
                if cost < dp[i][j] - 1e-9:
                    dp[i][j] = cost
                    back[i][j] = k
    if dp[m][n] == INF:
        return None
    pairs = []
    j = n
    for i in range(m, 0, -1):
        k = back[i][j]
        pairs.append((k, j, segs[(k, j)]))
        j = k
    pairs.reverse()
    return pairs


# 有意偏离原站的排版改动：这些文本块允许整体下移/上移（值为偏移量 px）。
# 例：ideal-museum 的 ② Screen Prints 段改了排版，下方 caption 随之整体下移。
Y_EXCEPTIONS = {
    'ideal-museum': [('The most “non-architecture”', 1538.4)],
    # about 页正文栏收窄后，第二段多折一行，后面整块下移 24.6px
    'about': [('Visual/Graphic designer', 60.9)],
}


def main():
    els_by_url = load_els()
    bad = 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage'])
        pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page()
        for slug, url in URLS.items():
            from urllib.parse import unquote
            key = unquote('https://yixuandu.cargo.site/' + url).rstrip('/')
            src = els_by_url.get(key, [])
            els = [e for e in src
                   if e.get('x') is not None and e['x'] >= 565
                   and 'marquee' not in (e.get('cls') or '')
                   and 'marquee' not in (e.get('tag') or '')
                   and e.get('txt') and e['txt'].strip()]
            if not els:
                print('== %-28s (原站无文本实测数据，跳过)' % slug)
                continue
            blocks = group_blocks(els)
            url = (BASE.rstrip('/') + '/%s.html' % slug) if BASE \
                else ('http://127.0.0.1:%d/%s.html' % (PORT, slug))
            pg.goto(url, wait_until=('domcontentloaded' if BASE else 'load'), timeout=120000)
            pg.wait_for_timeout(1500)
            rep = pg.evaluate("""() => {
              const out = [];
              document.querySelectorAll('main.feed--page > div.blk').forEach(el => {
                if (el.querySelector('img,video')) return;
                const r = el.getBoundingClientRect();
                out.push({txt: el.innerText, y: r.top + scrollY, h: r.height});
              });
              return out;
            }""")
            reps = [{'txt': r['txt'], 'y': r['y'], 'h': r['h'],
                     'words': Counter(words(r['txt']))} for r in rep if words(r['txt'])]
            issues = []
            pairs = align(blocks, reps)
            if pairs is None:
                issues.append(('无法对齐', '原站块 %d / 复刻块 %d' % (len(blocks), len(reps)), 0, 0))
            else:
                excused = 0
                for (k, j, seg), r in zip(pairs, reps):
                    exp = seg['y']
                    for pref, delta in Y_EXCEPTIONS.get(slug, []):
                        if (r['txt'] or '').lstrip().startswith(pref):
                            exp += delta
                            excused += 1
                            break
                    dy = abs(exp - r['y'])
                    if dy > TOL:
                        issues.append(('dy=%.1f' % dy, r['txt'][:44], r['y'], exp))
            print('== %-28s 文本块 %d  原站块 %d  不符 %d  有意改动 %d' % (slug, len(reps), len(blocks), len(issues), excused))
            for it in issues[:6]:
                print('     !', it)
            bad += len(issues)
        b.close()
    print('\n文本问题数:', bad)
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

# -*- coding: utf-8 -*-
"""文本保真校验：复刻版文案块的 y/高度 vs 原站实测文本元素。"""
import json
import pathlib
import sys
import difflib

from playwright.sync_api import sync_playwright
from bs4 import BeautifulSoup

S = pathlib.Path('/workspace/work/snapshots')
R = pathlib.Path('/workspace/work/portfolio')
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 4174
TOL = 2.0

URLS = {
    'the-apple': '%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-',
    'designing-minnesota': '%E2%86%92-2-designing-minnesota',
    'mapping-the-world': '%E2%86%92-3-mapping-the-world',
    'it-is-but-it-shouldnt-be': None,
    'beatles-book': '%E2%86%92-5-beatles-book',
    'ideal-museum': '2-the-ideal-museum',
    'spongelike-museum': '1-spongelike-museum',
    'practice-with-blender': '%E2%86%92-1-practice-with-blender',
    'about': 'about',
}


def norm(s):
    return ' '.join((s or '').split()).lower()


def load_els():
    out = {}
    for name in ('original.json', 'orig_ideal-museum.json'):
        p = S / name
        if not p.exists():
            continue
        d = json.loads(p.read_text(encoding='utf-8'))
        for pg in (d['pages'] if 'pages' in d else [d]):
            if pg.get('els'):
                out[pg['url']] = pg['els']
    return out


def main():
    els_by_url = load_els()
    bad = 0
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage'])
        pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page()
        for slug, url in URLS.items():
            if not url:
                print('== %-28s (原站无文本实测数据，跳过)' % slug)
                continue
            els = [e for e in els_by_url.get('https://yixuandu.cargo.site/' + url, [])
                   if e.get('x') is not None and e['x'] >= 570 and e.get('txt') and e['txt'].strip()]
            pg.goto('http://127.0.0.1:%d/%s.html' % (PORT, slug), wait_until='load', timeout=60000)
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
            issues = []
            cursor = 0
            for r in rep:
                t = norm(r['txt'])
                if not t:
                    continue
                hit = None
                for i in range(cursor, len(els)):
                    et = norm(els[i]['txt'])
                    if not et:
                        continue
                    if et in t:
                        hit = i
                        break
                    if len(t) > 20 and difflib.SequenceMatcher(None, t[:80], et[:80]).ratio() > 0.75:
                        hit = i
                        break
                if hit is None:
                    issues.append(('未匹配', t[:44], r['y'], None))
                    continue
                cursor = hit + 1
                want = els[hit]['y']
                dy = abs(want - r['y'])
                if dy > TOL:
                    issues.append(('dy=%.1f' % dy, t[:44], r['y'], want))
            print('== %-28s 文本块 %d  不符 %d' % (slug, len(rep), len(issues)))
            for it in issues[:6]:
                print('     !', it)
            bad += len(issues)
        b.close()
    print('\n文本问题数:', bad)
    return 0 if bad == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

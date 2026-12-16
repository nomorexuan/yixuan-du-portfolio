#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""垂直节奏：从「绝对 y 吸附」改成「常量间距流动」。

为什么要改
----------
原站 Cargo 是自然流排：块与块之间的间距是常量，与视口宽度无关。
实测 ideal-museum 页（原站 cargo.site）：
    1440 宽：② Screen Prints 标题底 3705.4 → 两列媒体 3739.1（间距 33.7）
              左列 22@3739 → 25@3996 → 27@4766（列内间距都是 13）
    1130 宽：标题底 ~3346 → 两列媒体 3379（间距仍是 33）
              左列 22@3379 → 25@3583 → 27@4188（列内间距仍是 13）
两个宽度下间距一模一样 —— 原站只是让内容流下去。

复刻版原来把每个顶层块钉死在 1440 实测的绝对 y（data-y）上，
而图片是按 % 跟着视口缩放的。窄屏下图片变矮、被钉住的文字块不动，
两者之间就漏出大片空白：1130 宽时 ② Screen Prints 段下方空了 310px。

怎么改
------
把「吸到绝对 y」换成「吸到常量间距」：
    margin_i = y_i - (y_{i-1} + h_{i-1})      （h 用 1440 下的实测块高）
    margin_0 = 0
累加可精确还原 1440 的每个 y（望远镜求和），所以：
    · 1440 宽下逐像素不变；
    · 其它宽度下按原站那样自然流排，不再漏空白。

用法：
    python3 tools/flow_rhythm.py            # 预览：只算不写
    python3 tools/flow_rhythm.py --apply    # 写回 HTML
"""
import argparse
import json
import pathlib
import re
import sys

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = 4174

NEW_SCRIPT = """<script>
/* vertical rhythm: constant gap between blocks (原站是自然流排，间距不随宽度变)
   data-gap = 与上一块之间的间距（1440 实测反推），累加可还原 1440 的原始 y。 */
(function () {
  var main = document.querySelector('.feed--page');
  if (!main) return;
  function align() {
    [].slice.call(main.children).forEach(function (el) {
      var g = parseFloat(el.getAttribute('data-gap'));
      el.style.marginTop = isNaN(g) ? '0px' : g + 'px';
    });
  }
  window.addEventListener('load', align);
  window.addEventListener('resize', align);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(align);
  setTimeout(align, 300);
  setTimeout(align, 900);
  setTimeout(align, 2000);
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', align);
  else align();
})();
</script>"""

OLD_SCRIPT_RE = re.compile(r'<script>\s*/\* vertical rhythm.*?</script>', re.S)


def pages():
    out = []
    for f in sorted(ROOT.glob('*.html')):
        html = f.read_text(encoding='utf-8')
        if '<main class="feed feed--page">' not in html:
            continue
        if 'data-y="' not in html:
            continue
        out.append(f)
    return out


def measure(pg, url):
    """1440 宽下量每个顶层块的数据 y 与渲染高度。"""
    pg.goto(url, wait_until='load', timeout=120000)
    pg.wait_for_timeout(800)
    pg.evaluate("() => { document.querySelectorAll('main.feed--page img[loading=lazy]').forEach(e => e.loading='eager'); }")
    H = pg.evaluate('document.documentElement.scrollHeight')
    y = 0
    while y < H + 1200:
        pg.evaluate('(v)=>window.scrollTo(0,v)', y)
        pg.wait_for_timeout(80)
        y += 900
    pg.wait_for_timeout(1500)
    pg.evaluate('()=>window.scrollTo(0,0)')
    pg.wait_for_timeout(600)
    return pg.evaluate("""() => {
      const main = document.querySelector('.feed--page');
      return [...main.children].map(el => ({
        y: parseFloat(el.getAttribute('data-y')),
        h: el.getBoundingClientRect().height,
        cap: el.getAttribute('data-cap') || ''
      }));
    }""")


def compute_gaps(blocks):
    """margin_i = y_i - (y_{i-1} + h_{i-1})；首块 0。"""
    gaps = []
    for i, b in enumerate(blocks):
        if i == 0:
            gaps.append(0.0)
        else:
            prev = blocks[i - 1]
            gaps.append(round(b['y'] - (prev['y'] + prev['h']), 1))
    return gaps


def apply_to_file(path, gaps):
    html = path.read_text(encoding='utf-8')
    m = re.search(r'<main class="feed feed--page">(.*?)</main>', html, re.S)
    if not m:
        raise SystemExit('%s: 找不到 feed--page' % path.name)
    body = m.group(1)
    pieces = re.split(r'(<div class="blk[^>]*?data-y="[\d.]+"[^>]*?>)', body)
    idx = [i for i, s in enumerate(pieces) if s.startswith('<div class="blk')]
    if len(idx) != len(gaps):
        raise SystemExit('%s: 顶层块 %d 个，但量到 %d 个' % (path.name, len(idx), len(gaps)))
    for k, i in enumerate(idx):
        tag = pieces[i]
        if 'data-gap=' in tag:
            tag = re.sub(r'data-gap="[\d.]+"', '', tag)
        tag = tag[:-1] + ' data-gap="%s">' % ('%.1f' % gaps[k])
        pieces[i] = tag
    new_body = ''.join(pieces)
    html = html[:m.start(1)] + new_body + html[m.end(1):]
    if OLD_SCRIPT_RE.search(html):
        html = OLD_SCRIPT_RE.sub(lambda _: NEW_SCRIPT, html, count=1)
    else:
        html = html.replace('</body>', NEW_SCRIPT + '</body>')
    path.write_text(html, encoding='utf-8')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--apply', action='store_true')
    ap.add_argument('--port', type=int, default=PORT)
    ap.add_argument('--pages', default='',
                    help='只处理这些页面（逗号分隔的 html 文件名）；默认全部')
    ap.add_argument('--max-overlap', type=float, default=1.0,
                    help='允许的负间距下限（px）：超过说明该页原本就是重叠排版，不适合改流动')
    args = ap.parse_args()

    report = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage'])
        pg = b.new_context(viewport={'width': 1440, 'height': 900}).new_page()
        only = [x.strip() for x in args.pages.split(',') if x.strip()]
        for f in pages():
            if only and f.name not in only:
                continue
            url = 'http://127.0.0.1:%d/%s' % (args.port, f.name)
            blocks = measure(pg, url)
            if any(b['y'] is None for b in blocks):
                print('%-28s 跳过：有块没有 data-y' % f.name)
                continue
            gaps = compute_gaps(blocks)
            report[f.name] = {'blocks': blocks, 'gaps': gaps}
            neg = [g for g in gaps if g < -args.max_overlap]
            print('%-28s 块 %2d  间距 min=%.1f max=%.1f  重叠块 %d'
                  % (f.name, len(blocks), min(gaps), max(gaps), len(neg)))
            if neg:
                print('%-28s 跳过：存在真实重叠（原站就是重叠排版），改成流动会破坏 1440 版式' % '')
                continue
            if args.apply:
                apply_to_file(f, gaps)
        b.close()

    print()
    if args.apply:
        for name in report:
            print('已写入 data-gap:', name)
    else:
        print('（预览模式，未写文件；加 --apply 生效）')
    pathlib.Path('/workspace/work/snapshots/flow_rhythm_report.json').write_text(
        json.dumps(report, ensure_ascii=False, indent=1), encoding='utf-8')
    return 0


if __name__ == '__main__':
    sys.exit(main())

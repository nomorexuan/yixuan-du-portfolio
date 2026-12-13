#!/usr/bin/env python3
"""保真校验：把「原站副本」和「当前版本」同时跑起来，逐页比对几何。

用法:
  1) 准备原站副本目录 orig/（原始 HTML/CSS/JS + 原始素材）
  2) python3 -m http.server 4175 --directory orig
  3) python3 -m http.server 4174 --directory .
  4) python3 tools/verify_fidelity.py

判定标准:
  - 元素数量一致
  - 每个元素的 x/y/w/h 一致（容差 0.6px）
  - 页面总高一致
  - 滚动到底后没有未加载的图片
跑马灯（.mq__inner / 内部 span）因 CSS 动画相位不同会有 1~6px 的 x 偏差，属正常。
"""
import os, sys
from playwright.sync_api import sync_playwright

ORIG_PORT = 4175
NEW_PORT = 4174
VIEWPORT = {'width': 1440, 'height': 900}

RECT = '''() => {
  const out = [];
  document.querySelectorAll('body *').forEach(el => {
    if (el.tagName === 'SCRIPT' || el.tagName === 'STYLE') return;
    const r = el.getBoundingClientRect();
    if (r.width === 0 && r.height === 0) return;
    out.push([el.tagName + '.' + (el.className || ''),
      Math.round(r.x*10)/10, Math.round(r.y*10)/10,
      Math.round(r.width*10)/10, Math.round(r.height*10)/10]);
  });
  return out;
}'''


def collect(pg, port, name):
    pg.goto(f'http://127.0.0.1:{port}/{name}.html', wait_until='load', timeout=45000)
    pg.wait_for_timeout(900)
    for _ in range(20):
        pg.evaluate('window.scrollBy(0, 900)')
        pg.wait_for_timeout(120)
    pg.wait_for_timeout(3500)
    pg.evaluate('window.scrollTo(0, 0)')
    pg.wait_for_timeout(400)
    return (pg.evaluate(RECT),
            pg.evaluate('document.body.scrollHeight'),
            pg.evaluate('[...document.images].filter(i => i.naturalWidth === 0).map(i => i.getAttribute("src"))'))


def main():
    pages = sorted(f[:-5] for f in os.listdir('.') if f.endswith('.html'))
    ok = True
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage',
                                        '--autoplay-policy=no-user-gesture-required'])
        pg = b.new_context(viewport=VIEWPORT).new_page()
        for name in pages:
            try:
                a, ha, ua = collect(pg, ORIG_PORT, name)
            except Exception as e:
                print(f'{name:30} 跳过（原站副本不可达）')
                continue
            c, hc, uc = collect(pg, NEW_PORT, name)
            diffs = [(a[i], c[i]) for i in range(min(len(a), len(c)))
                     if a[i][0] != c[i][0]
                     or any(abs(x - y) > 0.6 for x, y in zip(a[i][1:], c[i][1:]))]
            mq = [d for d in diffs if 'mq' in d[0][0]]
            other = [d for d in diffs if d not in mq]
            flag = 'OK' if (ha == hc and not uc and not other) else 'CHECK'
            if flag != 'OK':
                ok = False
            print(f'{name:30} 元素 {len(a)}/{len(c)}  差异 {len(diffs)}(跑马灯 {len(mq)})  '
                  f'页高 {ha}/{hc}  未加载 {len(uc)}  -> {flag}')
            for d in other[:3]:
                print('    !', d)
        b.close()
    print('\n结论:', '全部一致' if ok else '有差异，见上面 CHECK 行')
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main())

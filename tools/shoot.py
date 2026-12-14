# -*- coding: utf-8 -*-
"""逐页截图（桌面 + 移动），顺带抓控制台报错。"""
import pathlib
import sys
from playwright.sync_api import sync_playwright

OUT = pathlib.Path('/workspace/work/shots_new')
OUT.mkdir(parents=True, exist_ok=True)
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 4174
PAGES = ['index', 'the-apple', 'designing-minnesota', 'mapping-the-world', 'it-is-but-it-shouldnt-be',
         'beatles-book', 'ideal-museum', 'spongelike-museum', 'practice-with-blender', 'about']

with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage',
                                '--autoplay-policy=no-user-gesture-required'])
    for tag, vp in (('d', {'width': 1440, 'height': 900}), ('m', {'width': 390, 'height': 844})):
        pg = b.new_context(viewport=vp, device_scale_factor=1).new_page()
        errs = []
        pg.on('console', lambda m: errs.append(m.text) if m.type == 'error' else None)
        pg.on('pageerror', lambda e: errs.append(str(e)))
        for slug in PAGES:
            errs.clear()
            pg.goto('http://127.0.0.1:%d/%s.html' % (PORT, slug), wait_until='load', timeout=60000)
            pg.wait_for_timeout(1500)
            # 滚到底触发懒加载
            h = pg.evaluate('document.documentElement.scrollHeight')
            y = 0
            while y < h + 800:
                pg.evaluate('(v)=>window.scrollTo(0,v)', y)
                pg.wait_for_timeout(120)
                y += 700
            pg.wait_for_timeout(1200)
            pg.evaluate('()=>window.scrollTo(0,0)')
            pg.wait_for_timeout(600)
            pg.screenshot(path=str(OUT / ('%s-%s.png' % (slug, tag))), full_page=True)
            print('%-26s %s  控制台错误 %d %s' % (slug, tag, len(errs), errs[:2]))
        pg.close()
    b.close()
print('截图目录:', OUT)

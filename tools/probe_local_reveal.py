#!/usr/bin/env python3
"""复刻版：入场显现（时间驱动）+ 指针旋转中心点复测。"""
import math, sys
from playwright.sync_api import sync_playwright

PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 4174
URL = 'http://127.0.0.1:%d/the-apple.html' % PORT

STATE = """
() => {
  const out = [];
  document.querySelectorAll('.er').forEach(el => {
    const img = el.querySelector('img');
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(img);
    out.push({top:+r.top.toFixed(2), h:+r.height.toFixed(2), rot: cs.rotate, op: cs.opacity, ty: cs.translate, er: el.style.getPropertyValue('--er')});
  });
  return out;
}
"""

def show(tag, st):
    for i, s in enumerate(st):
        print('  %s #%d top=%7.2f er=%-4s op=%-8s ty=%-10s rot=%s' % (tag, i, s['top'], s['er'] or '-', s['op'], s['ty'], s['rot']))

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage'])
        pg = b.new_context(viewport={'width':1440,'height':900}).new_page()
        pg.goto(URL, wait_until='load', timeout=60000)
        pg.wait_for_timeout(1200)
        show('load ', pg.evaluate(STATE))
        pg.evaluate('window.scrollTo(0, 252)')
        pg.wait_for_timeout(120)
        show('t+0.1', pg.evaluate(STATE))
        pg.wait_for_timeout(300)
        show('t+0.4', pg.evaluate(STATE))
        pg.wait_for_timeout(400)
        show('t+0.8', pg.evaluate(STATE))
        pg.wait_for_timeout(1200)
        show('t+2.0', pg.evaluate(STATE))
        # 中心点复测
        pg.evaluate('window.scrollTo(0, 1100)'); pg.wait_for_timeout(600)
        st = pg.evaluate(STATE)
        cx = 731.0 + 145.98/2
        print('center x=%.2f' % cx)
        for mx, my in [(cx, 200), (cx, 200.0), (cx+100, 200)]:
            pg.mouse.move(mx, my); pg.wait_for_timeout(150)
            s = pg.evaluate(STATE)[0]
            print('  mouse=(%.0f,%.0f) rot=%s' % (mx, my, s['rot']))
        b.close()

if __name__ == '__main__':
    main()
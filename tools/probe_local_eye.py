#!/usr/bin/env python3
"""复刻版本地验证：指针跟随旋转的角度是否与原站公式一致 + 入场显现是否按预期触发。"""
import json, math, pathlib, sys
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
    out.push({
      rect: {x: +r.x.toFixed(2), y: +r.y.toFixed(2), w: +r.width.toFixed(2), h: +r.height.toFixed(2)},
      rot: cs.rotate, tr: cs.transform, ty: cs.translate, op: cs.opacity,
      er: el.style.getPropertyValue('--er'), errot: el.style.getPropertyValue('--er-rot')
    });
  });
  return out;
}
"""

def deg(v):
    try:
        return float(str(v).replace('deg','').strip())
    except Exception:
        return None

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage'])
        pg = b.new_context(viewport={'width':1440,'height':900}).new_page()
        pg.goto(URL, wait_until='load', timeout=60000)
        pg.wait_for_timeout(1500)
        pg.evaluate('window.scrollTo(0, 1100)')
        pg.wait_for_timeout(1200)
        st = pg.evaluate(STATE)
        print('er count =', len(st))
        if not st:
            print('NO_ER'); b.close(); sys.exit(3)
        e = st[0]
        cx = e['rect']['x'] + e['rect']['w']/2
        cy = e['rect']['y'] + e['rect']['h']/2
        print('shell rect=(%.2f,%.2f %.2fx%.2f) center=(%.2f,%.2f)' % (e['rect']['x'], e['rect']['y'], e['rect']['w'], e['rect']['h'], cx, cy))
        print('er=%s errot=%s op=%s ty=%s' % (e['er'], e['errot'], e['op'], e['ty']))
        bad = 0
        for mx, my in [(cx+300, cy), (cx, cy+300), (cx-300, cy), (cx, cy-300), (cx+200, cy+200), (cx, cy), (200,200), (1200,120), (cx+150, cy-90)]:
            pg.mouse.move(mx, my)
            pg.wait_for_timeout(120)
            s = pg.evaluate(STATE)[0]
            exp = (math.degrees(math.atan2(my-cy, mx-cx)) + 90) % 360
            got = deg(s['rot'])
            if got is None: got = 0.0
            diff = (got - exp + 180) % 360 - 180
            flag = 'OK ' if abs(diff) < 0.5 else 'BAD'
            if abs(diff) >= 0.5: bad += 1
            print('%s mouse=(%4.0f,%4.0f) exp=%7.2f got=%7.2f diff=%+6.2f  op=%s' % (flag, mx, my, exp, got, diff, s['op']))
        # 入场显现：滚回上方，看是否触发
        pg.evaluate('window.scrollTo(0, 0)')
        pg.wait_for_timeout(400)
        pg.evaluate('window.scrollTo(0, 250)')
        pg.wait_for_timeout(150)
        s = pg.evaluate(STATE)
        print('after scroll250: ' + ' | '.join('er=%s op=%s ty=%s' % (x['er'], x['op'], x['ty']) for x in s))
        pg.wait_for_timeout(1400)
        s = pg.evaluate(STATE)
        print('after +1.4s   : ' + ' | '.join('er=%s op=%s ty=%s' % (x['er'], x['op'], x['ty']) for x in s))
        b.close()
    print('BAD =', bad)

if __name__ == '__main__':
    main()
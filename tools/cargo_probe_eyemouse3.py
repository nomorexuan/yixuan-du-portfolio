#!/usr/bin/env python3
"""系统测 eye-roll 鼠标跟随：先在元素附近游走激活，再逐点测旋转角。"""
import json, os, pathlib, sys, math, re
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')

STATE = r"""
() => {
  function deep(root, out) {
    for (const el of root.querySelectorAll('*')) {
      out.push(el);
      if (el.shadowRoot) deep(el.shadowRoot, out);
    }
    return out;
  }
  const res = [];
  for (const el of deep(document, [])) {
    if (el.tagName !== 'MEDIA-ITEM') continue;
    if ((el.getAttribute('uses') || '') !== 'eye-roll') continue;
    const r = el.getBoundingClientRect();
    const item = {slot: el.getAttribute('slot'), x: r.x, y: r.y, w: r.width, h: r.height,
                  img: null, host: {tr: getComputedStyle(el).transform, origin: getComputedStyle(el).transformOrigin}};
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        const part = n.getAttribute('part') || '';
        if (part === 'media' || part === 'sizing-frame' || part === 'figure') {
          const cs = getComputedStyle(n);
          item[part] = {tr: cs.transform, dur: cs.transitionDuration, prop: cs.transitionProperty};
        }
      }
    }
    res.push(item);
  }
  return res;
}
"""


def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,body:t.slice(0,300),j:j}; }''', {'email':email,'password':password})
    pg.close(); return res


def rot(tr):
    m = re.search(r'matrix(([^)]+))', tr or '')
    if not m:
        return None
    v = [float(x) for x in m.group(1).split(',')]
    return math.degrees(math.atan2(v[1], v[0])), math.hypot(v[0], v[1]), v[4], v[5]


def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage','--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width':1440,'height':900})
        page = ctx.new_page()
        res = login_api(page, email, password)
        d = res['j']; jd = d.get('jdata') or {}
        tok = d.get('access_token') or jd.get('access_token')
        if not tok:
            print('登录失败'); sys.exit(2)
        ctx.add_init_script('try { localStorage.setItem(\'c3-auth\', JSON.stringify('+json.dumps({'access_token':tok,'id':d.get('id') or jd.get('id')})+')); } catch(e) {}')
        page.goto(BASE+'/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-', wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(5000)
        page.evaluate('window.scrollTo(0, 1100)')
        page.wait_for_timeout(900)
        st = page.evaluate(STATE)
        e = st[0]
        print('slot-1 rect=(%.0f,%.0f %.0fx%.0f)' % (e['x'], e['y'], e['w'], e['h']))
        print('media transition: prop=%s dur=%s' % (e['media'].get('prop'), e['media'].get('dur')))
        cx, cy = e['x'] + e['w']/2, e['y'] + e['h']/2
        print('元素中心 (%.0f, %.0f)' % (cx, cy))
        # 先在元素附近游走（模拟真人），再逐点测
        seq = [(cx-40, cy-30), (cx+40, cy+30), (cx, cy), (cx-150, cy), (cx+150, cy),
               (cx, cy-150), (cx, cy+150), (cx-300, cy), (cx+300, cy),
               (cx, cy-300), (cx, cy+300), (cx, cy), (200, 200), (1200, 120), (cx, cy)]
        for mx, my in seq:
            page.mouse.move(mx, my)
            page.wait_for_timeout(1000)
            s = page.evaluate(STATE)
            it = s[0]
            pr = rot(it['media']['tr'])
            dx, dy = mx - cx, my - cy
            va = math.degrees(math.atan2(dy, dx))
            if pr:
                print('mouse=(%5.0f,%5.0f) d=(%+5.0f,%+5.0f) 向量角=%7.1f  实测=%7.1f scale=%.3f 差=%6.1f  tx=%.1f ty=%.1f' % (
                    mx, my, dx, dy, va, pr[0], pr[1], (pr[0]-va+180)%360-180, pr[2], pr[3]))
            else:
                print('mouse=(%5.0f,%5.0f) d=(%+5.0f,%+5.0f) 向量角=%7.1f  无 transform' % (mx, my, dx, dy, va))
            out.append({'mouse': [mx,my], 'dx': dx, 'dy': dy, 'vec': va,
                        'rot': pr[0] if pr else None, 'scale': pr[1] if pr else None})
        b.close()
    (OUT / 'eye_mouse3.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    main()

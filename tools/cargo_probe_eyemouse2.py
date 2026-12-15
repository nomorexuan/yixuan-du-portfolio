#!/usr/bin/env python3
"""精确测 eye-roll 的鼠标跟随旋转：角度怎么由鼠标位置决定。"""
import json, os, pathlib, sys, math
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
    const out2 = {slot: el.getAttribute('slot'), x: r.x, y: r.y, w: r.width, h: r.height, img: null};
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        if ((n.getAttribute('part') || '') === 'media') {
          const cs = getComputedStyle(n);
          out2.img = {tr: cs.transform, origin: cs.transformOrigin, transition: cs.transition.slice(0,90)};
        }
      }
    }
    res.push(out2);
  }
  return res;
}
"""


def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,body:t.slice(0,300),j:j}; }''', {'email':email,'password':password})
    pg.close(); return res


def parse(tr):
    import re
    m = re.search(r'matrix\(([^)]+)\)', tr or '')
    if not m:
        return None
    v = [float(x) for x in m.group(1).split(',')]
    a, b = v[0], v[1]
    ang = math.degrees(math.atan2(b, a))
    scale = math.hypot(a, b)
    return ang, scale, v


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
        page.wait_for_timeout(4000)
        page.evaluate('window.scrollTo(0, 1000)')
        page.wait_for_timeout(2500)
        st = page.evaluate(STATE)
        print('找到 eye-roll 媒体:', len(st))
        e = st[0]
        print('slot-1 rect=(%.0f,%.0f %.0fx%.0f)  img transition=%s origin=%s' % (
            e['x'], e['y'], e['w'], e['h'], e['img']['transition'], e['img']['origin']))
        cx, cy = e['x'] + e['w']/2, e['y'] + e['h']/2
        pts = [(200,200), (1200,100), (1200,700), (100,700), (cx-120, cy), (cx+120, cy), (cx, cy-120), (cx, cy+120), (cx,cy)]
        for mx, my in pts:
            page.mouse.move(mx, my)
            page.wait_for_timeout(1100)
            s = page.evaluate(STATE)
            img = s[0]['img']
            pr = parse(img['tr'])
            dx, dy = mx - cx, my - cy
            vang = math.degrees(math.atan2(dy, dx))
            if pr:
                print('mouse=(%5.0f,%5.0f) 相对中心=(%+6.0f,%+6.0f) 向量角=%7.1f°  实测旋转=%7.1f° scale=%.3f  差=%7.1f°' % (
                    mx, my, dx, dy, vang, pr[0], pr[1], (pr[0]-vang+180)%360-180))
            else:
                print('mouse=(%5.0f,%5.0f) 无 transform' % (mx, my))
            out.append({'mouse': [mx,my], 'center': [cx,cy], 'dx': dx, 'dy': dy,
                        'vectorAngle': vang, 'rot': pr[0] if pr else None,
                        'scale': pr[1] if pr else None})
        b.close()
    (OUT / 'eye_mouse2.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    main()

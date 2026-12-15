#!/usr/bin/env python3
"""查原站 the-apple：media-item 内的 figcaption 是否随 figure 一起位移/淡入。"""
import json, os, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
PAGE_URL = BASE + '/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'

PROBE = """
() => {
  const out = [];
  for (const el of document.querySelectorAll('media-item')) {
    const cap = el.querySelector('figcaption');
    if (!cap) continue;
    const r = el.getBoundingClientRect();
    const cr = cap.getBoundingClientRect();
    const cs = getComputedStyle(cap);
    const fig = el.shadowRoot && el.shadowRoot.querySelector('[part="figure"]');
    const fc = fig ? getComputedStyle(fig) : null;
    const sf = el.shadowRoot && el.shadowRoot.querySelector('[part="sizing-frame"]');
    out.push({
      host: {y:+r.y.toFixed(2), h:+r.height.toFixed(2)},
      cap: {y:+cr.y.toFixed(2), h:+cr.height.toFixed(2), op: cs.opacity, tr: cs.transform},
      figTr: fc ? fc.transform : null,
      sfOp: sf ? getComputedStyle(sf).opacity : null
    });
  }
  return out;
}
"""

def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,j:j}; }''', {'email':email,'password':password})
    pg.close(); return res

def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage'])
        ctx = b.new_context(viewport={'width':1440,'height':900})
        page = ctx.new_page()
        res = login_api(page, email, password)
        j = res['j']; jd = j.get('jdata') or {}
        tok = j.get('access_token') or jd.get('access_token')
        if not tok: print('LOGIN_FAIL'); sys.exit(2)
        ctx.add_init_script('try { localStorage.setItem("c3-auth", JSON.stringify(' + json.dumps({'access_token': tok, 'id': j.get('id') or jd.get('id')}) + ')); } catch(e) {})')
        page.goto(PAGE_URL, wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(7000)
        print('title =', page.title())
        print('media count =', page.evaluate('document.querySelectorAll("media-item").length'))
        print('figcaption count =', page.evaluate('document.querySelectorAll("figcaption").length'))
        for sy in [0, 150, 300, 450, 600, 750, 900]:
            page.evaluate('window.scrollTo(0, %d)' % sy)
            page.wait_for_timeout(250)
            st = page.evaluate(PROBE)
            if st:
                s = st[0]
                print('scrollY=%4d host y=%8.2f h=%7.2f | cap y=%8.2f h=%6.2f op=%s tr=%s | figTr=%s sfOp=%s' % (
                    sy, s['host']['y'], s['host']['h'], s['cap']['y'], s['cap']['h'], s['cap']['op'], s['cap']['tr'], s['figTr'], s['sfOp']))
            else:
                print('scrollY=%4d  (no media-item with figcaption found)' % sy)
        b.close()

if __name__ == '__main__':
    main()
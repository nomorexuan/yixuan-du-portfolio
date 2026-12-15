#!/usr/bin/env python3
"""判别原站 media-item 显现是滚动驱动还是入场时间动画：停在同一滚动位置，观察进度随时间变化。"""
import json, os, pathlib, sys, time
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')
PAGE_URL = BASE + '/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'

PROBE = r"""
() => {
  const el = document.querySelector('media-item[uses="eye-roll"]');
  if (!el) return null;
  const r = el.getBoundingClientRect();
  const fig = el.shadowRoot.querySelector('[part="figure"]');
  const sf = el.shadowRoot.querySelector('[part="sizing-frame"]');
  const f = getComputedStyle(fig), s = getComputedStyle(sf);
  const m = f.transform.match(/matrix\(([^)]+)\)/);
  const v = m ? m[1].split(',').map(Number) : [1,0,0,1,0,0];
  return {vtop: +r.top.toFixed(2), ty: +v[5].toFixed(4), op: +parseFloat(s.opacity).toFixed(5)};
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
        ctx.add_init_script('try { localStorage.setItem("c3-auth", JSON.stringify(' + json.dumps({'access_token': tok, 'id': j.get('id') or jd.get('id')}) + ')); } catch(e) {}')
        page.goto(PAGE_URL, wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(7000)
        for sy in [200, 244, 252, 260, 270]:
            page.evaluate('window.scrollTo(0, %d)' % sy)
            page.wait_for_timeout(150)
            line = []
            for k in range(6):
                d = page.evaluate(PROBE)
                line.append('t=+%.1fs p=%.4f (ty=%.2f)' % (0.15 + k*0.5, 1-d['ty']/40.0, d['ty']))
                page.wait_for_timeout(500)
            print('scrollY=%d  %s' % (sy, ' | '.join(line)))
        b.close()
    print('DONE')

if __name__ == '__main__':
    main()

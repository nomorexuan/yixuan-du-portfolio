#!/usr/bin/env python3
"""密集采样原站 media-item 的滚动显现曲线：figure ty / sizing-frame opacity vs 元素顶位置。"""
import json, os, pathlib, sys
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
  return {vtop: +r.top.toFixed(2), h: +r.height.toFixed(2), ty: +v[5].toFixed(4), op: +parseFloat(s.opacity).toFixed(5)};
}
"""

def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,j:j}; }''', {'email':email,'password':password})
    pg.close(); return res

def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
    rows = []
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
        for sy in range(180, 420, 4):
            page.evaluate('window.scrollTo(0, %d)' % sy)
            page.wait_for_timeout(120)
            d = page.evaluate(PROBE)
            if d: rows.append(dict(scrollY=sy, **d))
        b.close()
    (OUT / 'eye_reveal_dense.json').write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding='utf-8')
    # 拟合：ty = 40*(1-p)，op = p  =>  p = 1 - ty/40
    print('scrollY  vtop    ty      op')
    prev = None
    for r in rows:
        pp = 1 - r['ty']/40.0
        if abs(pp - (prev if prev is not None else -1)) > 0.002 or r['ty'] == 40 or r['ty'] == 0:
            print('%7d %7.2f %7.3f %7.4f   p=%.4f' % (r['scrollY'], r['vtop'], r['ty'], r['op'], pp))
        prev = pp
    print('DONE', len(rows))

if __name__ == '__main__':
    main()

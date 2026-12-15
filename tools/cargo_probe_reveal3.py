#!/usr/bin/env python3
"""精确采样原站 media-item 入场显现的时间曲线（触发后每 80ms 采一次）。"""
import json, os, pathlib, sys, time
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')
PAGE_URL = BASE + '/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'

PROBE = """
() => {
  const el = document.querySelector('media-item[uses="eye-roll"]');
  if (!el) return null;
  const fig = el.shadowRoot.querySelector('[part="figure"]');
  const sf = el.shadowRoot.querySelector('[part="sizing-frame"]');
  const f = getComputedStyle(fig), s = getComputedStyle(sf);
  const m = f.transform.match(/matrix\\(([^)]+)\\)/);
  const v = m ? m[1].split(',').map(Number) : [1,0,0,1,0,0];
  return {top: +el.getBoundingClientRect().top.toFixed(2), ty: +v[5].toFixed(4), op: +parseFloat(s.opacity).toFixed(5)};
}
"""

def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,j:j}; }''', {'email':email,'password':password})
    pg.close(); return res

def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
    runs = []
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
        for trial in range(3):
            page.reload(wait_until='domcontentloaded', timeout=90000)
            page.wait_for_timeout(6500)
            page.evaluate('window.scrollTo(0, 230)')
            page.wait_for_timeout(1200)
            t0 = time.time()
            page.evaluate('window.scrollTo(0, 258)')
            seq = []
            for k in range(26):
                d = page.evaluate(PROBE)
                if d: seq.append({'ms': round((time.time()-t0)*1000), 'p': round(1-d['ty']/40.0, 4), 'top': d['top']})
                page.wait_for_timeout(70)
            runs.append(seq)
            print('--- trial', trial)
            for s in seq: print('   %5d ms  p=%.4f  top=%.1f' % (s['ms'], s['p'], s['top']))
        b.close()
    (OUT / 'eye_reveal_time.json').write_text(json.dumps(runs, ensure_ascii=False, indent=1), encoding='utf-8')
    print('DONE')

if __name__ == '__main__':
    main()
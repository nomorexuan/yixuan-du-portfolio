#!/usr/bin/env python3
"""实测原站 media-item 在不同滚动位置的表现：figure transform / sizing-frame opacity / media transform。
对比 eye-roll 与普通 media-item，判断「滚动显现」是否通用。"""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')
PAGE_URL = BASE + '/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'

STATE = r"""
() => {
  const res = [];
  for (const el of document.querySelectorAll('media-item')) {
    const r = el.getBoundingClientRect();
    const item = {
      slot: el.getAttribute('slot'), uses: el.getAttribute('uses') || '',
      rect: {x: +r.x.toFixed(1), y: +r.y.toFixed(1), w: +r.width.toFixed(1), h: +r.height.toFixed(1)},
      hostTr: getComputedStyle(el).transform,
      hostTrans: getComputedStyle(el).transitionDuration + ' / ' + getComputedStyle(el).transitionProperty,
      parts: {}, img: null
    };
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('[part]')) {
        const part = n.getAttribute('part');
        const s2 = getComputedStyle(n);
        if (part === 'figure' || part === 'sizing-frame' || part === 'media' || part.indexOf('caption') === 0) {
          item.parts[part] = {tr: s2.transform, op: s2.opacity, trans: s2.transitionDuration + '/' + s2.transitionProperty, orig: s2.transformOrigin};
        }
      }
      const img = el.shadowRoot.querySelector('img');
      if (img) item.img = {nw: img.naturalWidth, nh: img.naturalHeight, complete: img.complete, src: (img.currentSrc||'').slice(-60)};
    }
    res.push(item);
  }
  return res;
}
"""


def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,j:j}; }''', {'email':email,'password':password})
    pg.close(); return res


def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage'])
        ctx = b.new_context(viewport={'width':1440,'height':900})
        page = ctx.new_page()
        res = login_api(page, email, password)
        j = res['j']; jd = j.get('jdata') or {}
        tok = j.get('access_token') or jd.get('access_token')
        if not tok:
            print('LOGIN_FAIL'); sys.exit(2)
        ctx.add_init_script('try { localStorage.setItem("c3-auth", JSON.stringify(' + json.dumps({'access_token': tok, 'id': j.get('id') or jd.get('id')}) + ')); } catch(e) {}')
        page.goto(PAGE_URL, wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(7000)
        for sy in [0, 150, 241, 280, 341, 420, 700, 1100]:
            page.evaluate('window.scrollTo(0, %d)' % sy)
            page.wait_for_timeout(700)
            st = page.evaluate(STATE)
            eyes = [s for s in st if s['uses'] == 'eye-roll']
            norms = [s for s in st if s['uses'] != 'eye-roll']
            print('=== scrollY=%d  items=%d eye=%d' % (sy, len(st), len(eyes)))
            for tag, group in (('EYE', eyes[:2]), ('NRM', norms[:2])):
                for s in group:
                    p_ = s['parts']
                    fig = p_.get('figure', {}); sf = p_.get('sizing-frame', {}); md = p_.get('media', {})
                    print('  %s slot=%-12s rect=(%.1f,%.1f %.1fx%.1f) figTr=%s sfOp=%s mdTr=%s host=%s' % (
                        tag, s['slot'], s['rect']['x'], s['rect']['y'], s['rect']['w'], s['rect']['h'],
                        fig.get('tr'), sf.get('op'), md.get('tr'), s['hostTr']))
                    print('      figTrans=%s sfTrans=%s mdOrig=%s img=%s' % (fig.get('trans'), sf.get('trans'), md.get('orig'), json.dumps(s['img'], ensure_ascii=False)))
            out.append({'scrollY': sy, 'items': st})
        b.close()
    (OUT / 'eye_scroll_compare.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('DONE')

if __name__ == '__main__':
    main()

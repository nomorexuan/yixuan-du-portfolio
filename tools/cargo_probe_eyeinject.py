#!/usr/bin/env python3
"""给原站的 eye-roll 媒体注入真实图片（无头下 Cargo 不加载真实图），
再测 mousemove 会不会让它旋转。"""
import json, os, pathlib, sys, math, re
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')

MEDIA = {
    'slot-1': ('H1696678058081095545388072678448', '-12.png'),
    'slot-4': ('G1696678058099542289461782230064', '-13.png'),
    'slot-6': ('J1696678058117989033535491781680', '-14.png'),
    'slot-8': ('H1696678058025755313166944023600', '-8.png'),
}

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
                  sv: getComputedStyle(el).getPropertyValue('--scroll-progress').trim()};
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        const part = n.getAttribute('part') || '';
        if (part === 'media') {
          const cs = getComputedStyle(n);
          item.media = {tr: cs.transform, natW: n.naturalWidth, natH: n.naturalHeight,
                        src: (n.src || '').slice(0, 70)};
        }
        if (part === 'figure') item.figure = {tr: getComputedStyle(n).transform};
        if (part === 'sizing-frame') item.sf = {op: getComputedStyle(n).opacity};
      }
    }
    res.push(item);
  }
  return res;
}
"""

INJECT = r"""
(pairs) => {
  function deep(root, out) {
    for (const el of root.querySelectorAll('*')) {
      out.push(el);
      if (el.shadowRoot) deep(el.shadowRoot, out);
    }
    return out;
  }
  const all = deep(document, []);
  const log = [];
  for (const el of all) {
    if (el.tagName !== 'MEDIA-ITEM') continue;
    const slot = el.getAttribute('slot');
    const p = pairs[slot];
    if (!p || !el.shadowRoot) continue;
    for (const n of el.shadowRoot.querySelectorAll('img[part=media]')) {
      const u = 'https://freight.cargo.site/w/1600/i/' + p[0] + '/' + p[1];
      n.src = u;
      log.push({slot: slot, url: u});
    }
  }
  return log;
}
"""


def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,body:t.slice(0,300),j:j}; }''', {'email':email,'password':password})
    pg.close(); return res


def rot(tr):
    m = re.search(r'(?<!3d)matrix(([^)]+))', tr or '')
    if not m:
        return None
    v = [float(x) for x in m.group(1).split(',')]
    return math.degrees(math.atan2(v[1], v[0])), math.hypot(v[0], v[1]), v[4], v[5]


def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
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
        page.evaluate('window.scrollTo(0, 1100)'); page.wait_for_timeout(900)
        log = page.evaluate(INJECT, MEDIA)
        print('注入', len(log), '张图:', [l['slot'] for l in log])
        page.wait_for_timeout(3500)
        st = page.evaluate(STATE)
        for it in st:
            m = it.get('media', {})
            print('  %-8s natW=%-5s natH=%-5s tr=%-30s sfop=%s' % (
                it['slot'], m.get('natW'), m.get('natH'), (m.get('tr') or '')[:28], it.get('sf', {}).get('op')))
        if st:
            e = st[0]
            cx, cy = e['x'] + e['w']/2, e['y'] + e['h']/2
            print('元素中心 (%.0f,%.0f)' % (cx, cy))
            for mx, my in ((cx,cy), (cx+120,cy+60), (cx-140,cy-40), (cx,cy+160), (200,200), (cx,cy)):
                page.mouse.move(mx, my)
                page.wait_for_timeout(600)
                s = page.evaluate(STATE)
                if not s: continue
                it = s[0]
                pr = rot(it.get('media', {}).get('tr'))
                pf = rot(it.get('figure', {}).get('tr'))
                print('mouse=(%5.0f,%5.0f) d=(%+5.0f,%+5.0f) media=%-30s figure=%s' % (
                    mx, my, mx-cx, my-cy,
                    ('%.1fdeg s=%.3f' % (pr[0], pr[1])) if pr else 'none',
                    ('%.1fdeg' % pf[0]) if pf else 'none'))
        b.close()


if __name__ == '__main__':
    main()

#!/usr/bin/env python3
"""eye-roll 到底跟什么走：滚动进度 vs 鼠标位置，分别测 media 的旋转角。"""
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
                  sv: getComputedStyle(el).getPropertyValue('--scroll-progress').trim(),
                  hostTr: getComputedStyle(el).transform};
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        const part = n.getAttribute('part') || '';
        if (part === 'media' || part === 'sizing-frame' || part === 'figure') {
          const cs = getComputedStyle(n);
          item[part] = {tr: cs.transform, op: cs.opacity, origin: cs.transformOrigin,
                        dur: cs.transitionDuration};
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
        print('--- A. 滚动过程中连续采样 ---')
        page.evaluate('window.scrollTo(0, 300)')
        page.wait_for_timeout(1500)
        for y in (700, 1100, 500, 1000):
            page.evaluate('window.scrollTo(0,%d)' % y)
            for k in range(22):
                s = page.evaluate(STATE)
                if not s:
                    continue
                it = s[0]
                pr = rot(it.get('media', {}).get('tr'))
                pf = rot(it.get('figure', {}).get('tr'))
                print('to=%-5s k=%-3d sv=%-8s media=%-26s figure=%-26s sfop=%s' % (
                    y, k, it['sv'][:7],
                    ('%.1fdeg s=%.3f' % (pr[0], pr[1])) if pr else 'none',
                    ('%.1fdeg s=%.3f' % (pf[0], pf[1])) if pf else 'none',
                    it.get('sizing-frame', {}).get('op')))
                page.wait_for_timeout(70)
        print('--- B. 同一滚动位置下移动鼠标 ---')
        page.evaluate('window.scrollTo(0, 700)'); page.wait_for_timeout(800)
        for mx, my in ((200,200), (1200,700), (200,700), (1200,200), (700,450)):
            page.mouse.move(mx, my)
            page.wait_for_timeout(700)
            s = page.evaluate(STATE)
            if not s:
                continue
            it = s[0]
            pr = rot(it.get('media', {}).get('tr'))
            print('mouse=(%4d,%4d) media=%-34s host=%s' % (mx, my,
                ('%.1fdeg s=%.3f tx=%.1f ty=%.1f' % (pr[0], pr[1], pr[2], pr[3])) if pr else 'none',
                it['hostTr'][:36]))
        b.close()
    (OUT / 'eye_roll3.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    main()

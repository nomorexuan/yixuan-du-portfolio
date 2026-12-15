#!/usr/bin/env python3
"""精细复测：① flying-object 的逐帧轨迹（50ms）② eye-roll 的滚动映射（10px 步进）。"""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')

FLIER = r"""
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
    const cls = String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '');
    if (!/^flier/.test(cls)) continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    res.push({cls: cls.slice(0,30), x: Math.round(r.x*10)/10, y: Math.round(r.y*10)/10,
              tr: cs.transform, anim: cs.animationName, iter: cs.animationIterationCount});
  }
  return res;
}
"""

EYE = r"""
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
    const cs = getComputedStyle(el);
    let fig = null, sf = null;
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        const part = n.getAttribute('part') || '';
        if (part === 'figure') fig = getComputedStyle(n).transform;
        if (part === 'sizing-frame') sf = getComputedStyle(n).opacity;
      }
    }
    res.push({slot: el.getAttribute('slot'), vtop: Math.round(r.y*10)/10,
              docY: Math.round((r.y + window.scrollY)*10)/10,
              sv: cs.getPropertyValue('--scroll-progress').trim(),
              fig: fig, sfop: sf});
  }
  return res;
}
"""


def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => { const fd=new FormData(); fd.append('email',a.email); fd.append('password',a.password); fd.append('network','c3'); const r=await fetch('/dispatch/admin/login',{method:'POST',body:fd,credentials:'include'}); const t=await r.text(); let j={}; try{j=JSON.parse(t);}catch(e){} return {status:r.status,body:t.slice(0,300),j:j}; }''', {'email':email,'password':password})
    pg.close(); return res


def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
    out = {}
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
        # ① flying 精细轨迹
        page.goto(BASE+'/%E2%86%92-2-designing-minnesota', wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(1500)
        series = []
        for i in range(560):
            s = page.evaluate(FLIER)
            if s:
                series.append({'t': round(i*0.05, 3), 'els': s})
            page.wait_for_timeout(50)
        out['flier'] = series
        print('flier 精细采样 %d 帧' % len(series))
        # ② eye-roll 细粒度滚动
        page.goto(BASE+'/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-', wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(5000)
        eye = []
        for y in range(0, 1700, 10):
            page.evaluate('window.scrollTo(0,%d)' % y)
            page.wait_for_timeout(120)
            s = page.evaluate(EYE)
            if s:
                eye.append({'scrollY': y, 'items': s})
        out['eye'] = eye
        print('eye 采样 %d 帧' % len(eye))
        b.close()
    (OUT / 'precise.json').write_text(json.dumps(out, ensure_ascii=False), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    main()

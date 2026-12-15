#!/usr/bin/env python3
"""看清 flying-object 的动画结构：每个 flier 的 anim/dur/delay/iter 随时间怎么变。"""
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
    if (!/flier|flying-object/.test(cls)) continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    res.push({cls: cls.slice(0,40), x: Math.round(r.x), y: Math.round(r.y),
              w: Math.round(r.width), h: Math.round(r.height),
              anim: cs.animationName, dur: cs.animationDuration, delay: cs.animationDelay,
              iter: cs.animationIterationCount, state: cs.animationPlayState,
              fill: cs.animationFillMode});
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
        page.goto(BASE+'/%E2%86%92-2-designing-minnesota', wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(1200)
        series = []
        for i in range(320):
            s = page.evaluate(FLIER)
            series.append({'t': round(i*0.06, 2), 'els': s})
            page.wait_for_timeout(60)
        b.close()
    (OUT / 'flier_anim.json').write_text(json.dumps(series, ensure_ascii=False), encoding='utf-8')
    print('采样 %d 帧' % len(series))
    prev = None
    for s in series:
        sig = tuple(sorted((e['cls'], e['anim'], e['dur'], e['delay'], e['iter'], e['state']) for e in s['els']))
        if sig != prev:
            print('t=%-6s' % s['t'], [(e['cls'], e['anim'], e['dur'], e['delay'], e['iter']) for e in s['els']])
            prev = sig


if __name__ == '__main__':
    main()

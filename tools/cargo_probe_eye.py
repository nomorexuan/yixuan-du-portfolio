#!/usr/bin/env python3
"""实测 eye-roll：滚动采样 the-apple 页 4 个 eye-roll media-item 的内部样式变化。"""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')

PROBE = r"""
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
    const uses = el.getAttribute('uses') || '';
    if (uses !== 'eye-roll') continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const inner = [];
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        const ir = n.getBoundingClientRect();
        const ics = getComputedStyle(n);
        if (ir.width < 2 && ir.height < 2) continue;
        inner.push({tag: n.tagName.toLowerCase(),
                    cls: String(n.className && n.className.baseVal !== undefined ? n.className.baseVal : n.className || '').slice(0,40),
                    part: n.getAttribute('part') || '',
                    x: Math.round(ir.x), y: Math.round(ir.y), w: Math.round(ir.width), h: Math.round(ir.height),
                    tr: ics.transform, clip: ics.clipPath, ov: ics.overflow,
                    op: ics.opacity, objpos: ics.objectPosition, radius: ics.borderRadius,
                    mask: ics.maskImage.slice(0,60), filter: ics.filter,
                    varScroll: ics.getPropertyValue('--scroll-progress').trim(),
                    src: (n.getAttribute('src')||'').slice(0,40)});
      }
    }
    res.push({hash: el.getAttribute('hash'), slot: el.getAttribute('slot'),
              x: Math.round(r.x), y: Math.round(r.y + window.scrollY),
              w: Math.round(r.width), h: Math.round(r.height),
              tr: cs.transform, clip: cs.clipPath,
              varScroll: cs.getPropertyValue('--scroll-progress').trim(),
              inner: inner});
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
        page.goto(BASE+'/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-', wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(6000)
        if 'private' in page.evaluate('document.body.innerText.slice(0,60)').lower():
            print('密码墙'); sys.exit(3)
        first = page.evaluate(PROBE)
        print('eye-roll 数量:', len(first))
        for f in first:
            print('  hash=%s slot=%s docY=%s %sx%s scrollVar=%s tr=%s' % (
                f['hash'][:12], f['slot'], f['y'], f['w'], f['h'], f['varScroll'], f['tr'][:40]))
            for i in f['inner']:
                print('      %-10s part=%-12s %sx%s tr=%-30s clip=%-24s op=%s scroll=%s' % (
                    i['tag'], i['part'], i['w'], i['h'], i['tr'][:28], i['clip'][:22], i['op'], i['varScroll']))
        ys = sorted(set(f['y'] for f in first))
        samples = []
        for y in ys:
            for dy in (-500, -300, -150, 0, 150, 300, 500):
                page.evaluate('window.scrollTo(0, %d)' % max(0, y + dy - 450))
                page.wait_for_timeout(350)
                s = page.evaluate(PROBE)
                samples.append({'scrollY': max(0, y + dy - 450), 'items': s})
                page.screenshot(path=str(pathlib.Path('/workspace/work/shots_orig') / ('apple_eye_%d.png' % max(0, y+dy-450))))
        out['first'] = first
        out['samples'] = samples
        b.close()
    (OUT / 'eye_roll.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done, samples', len(samples))


if __name__ == '__main__':
    main()

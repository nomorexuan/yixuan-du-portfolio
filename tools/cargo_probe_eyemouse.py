#!/usr/bin/env python3
"""实测原站 eye-roll 的鼠标跟随：鼠标移动时这些媒体会不会旋转/位移。"""
import json, os, pathlib, sys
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
    const cs = getComputedStyle(el);
    const inner = [];
    if (el.shadowRoot) {
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        const part = n.getAttribute('part') || '';
        if (!part) continue;
        const ics = getComputedStyle(n);
        const ir = n.getBoundingClientRect();
        inner.push({part: part, tr: ics.transform, op: ics.opacity,
                    x: Math.round(ir.x), y: Math.round(ir.y),
                    w: Math.round(ir.width), h: Math.round(ir.height)});
      }
    }
    res.push({slot: el.getAttribute('slot'), hash: el.getAttribute('hash'),
              x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
              tr: cs.transform, sv: cs.getPropertyValue('--scroll-progress').trim(),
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
        page.wait_for_timeout(5000)
        if 'private' in page.evaluate('document.body.innerText.slice(0,60)').lower():
            print('密码墙'); sys.exit(3)
        page.evaluate('window.scrollTo(0, 1100)')
        page.wait_for_timeout(900)
        st = page.evaluate(STATE)
        print('eye-roll 媒体数', len(st))
        for e in st:
            print('  slot=%-8s rect=(%s,%s %sx%s) tr=%s' % (e['slot'], e['x'], e['y'], e['w'], e['h'], e['tr'][:40]))
            for i in e['inner']:
                print('      part=%-14s tr=%-34s op=%s rect=(%s,%s)' % (i['part'], i['tr'][:32], i['op'], i['x'], i['y']))
        # 鼠标移动测试
        first = st[0]
        cx, cy = first['x'] + first['w']/2, first['y'] + first['h']/2
        tests = [('未移动', None, None), ('元素中心', cx, cy), ('左 80', cx-80, cy), ('右 80', cx+80, cy),
                 ('上 60', cx, cy-60), ('下 60', cx, cy+60), ('远离', 200, 200), ('元素中心2', cx, cy)]
        seq = []
        for name, mx, my in tests:
            if mx is not None:
                page.mouse.move(mx, my)
                page.wait_for_timeout(450)
            s = page.evaluate(STATE)
            seq.append({'name': name, 'mouse': [mx, my], 'state': s})
            e0 = s[0] if s else {}
            inn = e0.get('inner', [])
            print('  %-10s mouse=%-14s media.tr=%-28s %s' % (
                name, str((mx,my)), (e0.get('tr') or '')[:26],
                ' | '.join('%s:%s' % (i['part'][:8], (i['tr'] or '')[:24]) for i in inn)))
        out['seq'] = seq
        out['init'] = st
        b.close()
    (OUT / 'eye_mouse.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    main()

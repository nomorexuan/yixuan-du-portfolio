#!/usr/bin/env python3
"""实测原站 eye-roll：指针跟随旋转。确认哪一层在转 + 验证角度公式。"""
import json, os, pathlib, sys, math, re
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')
PAGE_URL = BASE + '/%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'

STATE = r"""
() => {
  function deep(root, out) {
    for (const el of root.querySelectorAll('*')) { out.push(el); if (el.shadowRoot) deep(el.shadowRoot, out); }
    return out;
  }
  const res = [];
  for (const el of deep(document, [])) {
    if (el.tagName !== 'MEDIA-ITEM') continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    const item = {
      slot: el.getAttribute('slot'),
      uses: el.getAttribute('uses') || '',
      rect: {x: r.x, y: r.y, w: r.width, h: r.height},
      hostTr: cs.transform,
      hostOrigin: cs.transformOrigin,
      rotateVar: null,
      parts: {},
      caption: null,
      lightDom: el.innerHTML.slice(0, 120)
    };
    if (el.shadowRoot) {
      for (const st of el.shadowRoot.querySelectorAll('style')) {
        const t = st.textContent || '';
        const m = t.match(/--rotate-transform:\s*rotate\(\s*(-?[\d.]+)deg/);
        if (m) item.rotateVar = parseFloat(m[1]);
      }
      for (const n of el.shadowRoot.querySelectorAll('*')) {
        const part = n.getAttribute('part');
        const cls = (typeof n.className === 'string') ? n.className : '';
        if (!part && !cls) continue;
        const s2 = getComputedStyle(n);
        const key = part ? 'part:' + part : 'cls:' + cls;
        item.parts[key] = {tr: s2.transform, op: s2.opacity, ty: s2.translate, disp: s2.display};
      }
    }
    const cap = el.querySelector('figcaption') || el.querySelector('.caption');
    if (cap) { const s3 = getComputedStyle(cap); item.caption = {tr: s3.transform, op: s3.opacity, txt: (cap.textContent||'').slice(0,30)}; }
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


def ang(tr):
    m = re.search(r'matrix\(([^)]+)\)', tr or '')
    if not m: return None
    v = [float(x) for x in m.group(1).split(',')]
    return math.degrees(math.atan2(v[1], v[0])), round(math.hypot(v[0], v[1]), 4)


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
            print('LOGIN_FAIL', res['status'], str(j)[:200]); sys.exit(2)
        ctx.add_init_script('try { localStorage.setItem("c3-auth", JSON.stringify(' + json.dumps({'access_token': tok, 'id': j.get('id') or jd.get('id')}) + ')); } catch(e) {}')
        for attempt in range(4):
            page.goto(PAGE_URL, wait_until='domcontentloaded', timeout=90000)
            page.wait_for_timeout(6000)
            if 'This site is private' in (page.content() or ''):
                print('private wall, reload', attempt); page.reload(wait_until='domcontentloaded'); page.wait_for_timeout(5000); continue
            break
        # 滚到第一个 eye-roll（slot-1）
        page.evaluate('window.scrollTo(0, 1100)')
        page.wait_for_timeout(1200)
        st = page.evaluate(STATE)
        eyes = [s for s in st if s['uses'] == 'eye-roll']
        print('eye-roll count =', len(eyes))
        if not eyes:
            print('NO_EYE'); print(json.dumps(st[:3], ensure_ascii=False)[:1500]); b.close(); sys.exit(3)
        e = eyes[0]
        print('slot=%s rect=(%.1f,%.1f %.1fx%.1f) hostTr=%s' % (e['slot'], e['rect']['x'], e['rect']['y'], e['rect']['w'], e['rect']['h'], e['hostTr']))
        print('  parts:', json.dumps(e['parts'], ensure_ascii=False)[:900])
        print('  caption:', json.dumps(e['caption'], ensure_ascii=False))
        print('  lightDom:', e['lightDom'])
        cx, cy = e['rect']['x'] + e['rect']['w']/2, e['rect']['y'] + e['rect']['h']/2
        print('center=(%.1f,%.1f)' % (cx, cy))
        pts = [(cx+300, cy), (cx, cy+300), (cx-300, cy), (cx, cy-300), (cx+200, cy+200), (cx, cy), (200,200), (1200,120)]
        for mx, my in pts:
            page.mouse.move(mx, my)
            page.wait_for_timeout(350)
            s2 = page.evaluate(STATE)
            it = [x for x in s2 if x['uses'] == 'eye-roll']
            if not it: print('gone'); continue
            it = it[0]
            dx, dy = mx - cx, my - cy
            exp = (math.degrees(math.atan2(dy, dx)) + 90) % 360
            rv = it['rotateVar']
            media = it['parts'].get('part:media') or {}
            fig = it['parts'].get('cls:figure') or {}
            ma = ang(media.get('tr'))
            ha = ang(it['hostTr'])
            print('mouse=(%4.0f,%4.0f) exp=%6.1f rotateVar=%s media=%s(%s) host=%s(%s) figTr=%s cap=%s' % (
                mx, my, exp, ('%.1f' % rv) if rv is not None else 'None',
                media.get('tr'), ('%.1f' % ma[0]) if ma else '-',
                it['hostTr'], ('%.1f' % ha[0]) if ha else '-',
                fig.get('tr'), (it['caption'] or {}).get('tr')))
            out.append({'mouse': [mx,my], 'expected': exp, 'rotateVar': rv, 'hostTr': it['hostTr'],
                        'mediaTr': media.get('tr'), 'captionTr': (it['caption'] or {}).get('tr'),
                        'parts': it['parts'], 'rect': it['rect']})
        b.close()
    (OUT / 'eye_follow.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('DONE')

if __name__ == '__main__':
    main()

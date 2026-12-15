#!/usr/bin/env python3
"""给原站动态元素录帧：截多张图 + dump 带 animation 的元素详情。"""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/shots_orig')
OUT.mkdir(parents=True, exist_ok=True)

TARGETS = [
    ('designing-minnesota', '%E2%86%92-2-designing-minnesota'),
    ('the-apple', '%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'),
    ('index', ''),
]

ANIM = r"""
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
    const cs = getComputedStyle(el);
    if (!cs.animationName || cs.animationName === 'none') continue;
    const r = el.getBoundingClientRect();
    res.push({
      tag: el.tagName.toLowerCase(),
      cls: String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || ''),
      x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
      name: cs.animationName, dur: cs.animationDuration, delay: cs.animationDelay,
      iter: cs.animationIterationCount, timing: cs.animationTimingFunction,
      pos: cs.position, tr: cs.transform, op: cs.opacity,
      bg: cs.backgroundColor, bgimg: cs.backgroundImage.slice(0, 120),
      border: cs.border, radius: cs.borderRadius, z: cs.zIndex,
      html: el.outerHTML.slice(0, 400),
    });
  }
  return res;
}
"""

KF = r"""
() => {
  const out = [];
  for (const sheet of document.styleSheets) {
    let rules;
    try { rules = sheet.cssRules; } catch (e) { continue; }
    for (const r of rules) {
      if (r.type === CSSRule.KEYFRAMES_RULE) {
        const frames = [];
        for (const f of r.cssRules) frames.push(f.cssText.slice(0, 160));
        out.push({name: r.name, frames});
      }
    }
  }
  return out;
}
"""


def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => {
      const fd = new FormData();
      fd.append('email', a.email); fd.append('password', a.password); fd.append('network', 'c3');
      const r = await fetch('/dispatch/admin/login', {method:'POST', body: fd, credentials:'include'});
      const t = await r.text(); let j = {}; try { j = JSON.parse(t); } catch(e) {}
      return {status: r.status, body: t.slice(0,300), j: j};
    }''', {'email': email, 'password': password})
    pg.close()
    return res


def main():
    email, password = os.environ.get('CARGO_EMAIL'), os.environ.get('CARGO_PASSWORD')
    allinfo = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage',
                                        '--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width':1440,'height':900})
        page = ctx.new_page()
        res = login_api(page, email, password)
        d = res['j']; jd = d.get('jdata') or {}
        tok = d.get('access_token') or jd.get('access_token')
        if not tok:
            print('登录失败'); sys.exit(2)
        ctx.add_init_script('try { localStorage.setItem(\'c3-auth\', JSON.stringify(' +
                            json.dumps({'access_token': tok, 'id': d.get('id') or jd.get('id')}) + ')); } catch(e) {}')
        for slug, url in TARGETS:
            full = BASE + ('/' + url if url else '/')
            page.goto(full, wait_until='domcontentloaded', timeout=90000)
            page.wait_for_timeout(4500)
            txt = page.evaluate('document.body.innerText.replace(/\\s+/g,\' \').slice(0,60)')
            if 'private' in txt.lower():
                print('  ! 密码墙', slug); continue
            anims = page.evaluate(ANIM)
            kfs = page.evaluate(KF)
            allinfo[slug] = {'anims': anims, 'keyframes': kfs}
            print('== %-24s 动画元素 %d' % (slug, len(anims)))
            for a in anims:
                print('   %-34s %-12s dur=%-8s delay=%-7s rect=(%s,%s %sx%s) pos=%s' % (
                    a['tag'] + '.' + a['cls'][:26], a['name'], a['dur'], a['delay'],
                    a['x'], a['y'], a['w'], a['h'], a['pos']))
                print('      html:', a['html'][:220].replace('\n', ' '))
            if kfs:
                print('   keyframes:', [k['name'] for k in kfs])
                for k in kfs:
                    if k['name'] in ('fly1-80', 'spin') or 'fly' in k['name'] or 'spin' in k['name']:
                        for f in k['frames']:
                            print('      ', f[:150])
            # 连拍
            for i in range(6):
                page.screenshot(path=str(OUT / ('%s_f%d.png' % (slug, i))), clip={'x':576,'y':0,'width':864,'height':900})
                page.wait_for_timeout(700)
        b.close()
    pathlib.Path('/workspace/work/snapshots/orig_anim.json').write_text(
        json.dumps(allinfo, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    main()

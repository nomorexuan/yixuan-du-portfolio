#!/usr/bin/env python3
"""登录 Cargo 原站，探测「趣味交互」：CSS 动画 / 过渡 / :hover 规则 / 滚动视差 / 特殊元素。

用法：CARGO_EMAIL=... CARGO_PASSWORD=... python3 tools/cargo_probe_interactions.py
输出：/workspace/work/snapshots/interactions.json
"""
import json, os, pathlib, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')

PAGES = [
    ('index', ''),
    ('the-apple', '%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'),
    ('designing-minnesota', '%E2%86%92-2-designing-minnesota'),
    ('mapping-the-world', '%E2%86%92-3-mapping-the-world'),
    ('it-is-but-it-shouldnt-be', '%E2%86%92-4-it-is-but-it-shouldn' + chr(39) + 't-be'),
    ('beatles-book', '%E2%86%92-5-beatles-book'),
    ('ideal-museum', '2-the-ideal-museum'),
    ('spongelike-museum', '1-spongelike-museum'),
    ('practice-with-blender', '%E2%86%92-1-practice-with-blender'),
    ('about', 'about'),
]

PROBE = r"""
() => {
  function deep(root, out) {
    for (const el of root.querySelectorAll('*')) {
      out.push(el);
      if (el.shadowRoot) deep(el.shadowRoot, out);
    }
    return out;
  }
  const els = deep(document, []);
  const anims = [], trans = [], cursor = [], special = [];
  for (const el of els) {
    const cs = getComputedStyle(el);
    const tag = el.tagName.toLowerCase();
    const cls = (el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className) || '';
    const desc = tag + (cls ? '.' + String(cls).split(/\s+/).slice(0,3).join('.') : '');
    if (cs.animationName && cs.animationName !== 'none') {
      anims.push({el: desc, name: cs.animationName, dur: cs.animationDuration,
                  delay: cs.animationDelay, iter: cs.animationIterationCount,
                  timing: cs.animationTimingFunction, fill: cs.animationFillMode});
    }
    if (cs.transitionDuration && cs.transitionDuration.split(',').some(d => parseFloat(d) > 0)) {
      trans.push({el: desc, prop: cs.transitionProperty, dur: cs.transitionDuration,
                  timing: cs.transitionTimingFunction});
    }
    if (cs.cursor && cs.cursor !== 'auto' && cs.cursor !== 'default') {
      cursor.push({el: desc, cursor: cs.cursor});
    }
    if (/flying|marquee|magnetic|tilt|drag|cursor|follow|parallax/i.test(String(cls) + ' ' + tag)) {
      special.push({el: desc, tag: tag, cls: String(cls), pos: cs.position,
                    transform: cs.transform, left: cs.left, top: cs.top, w: cs.width, h: cs.height});
    }
  }
  // 样式表里的 :hover / :active 规则
  const hoverRules = [];
  function walkRules(rules, sheetHref) {
    for (const r of rules) {
      if (r.cssRules) { walkRules(r.cssRules, sheetHref); continue; }
      if (r.selectorText && /:(hover|active|focus-within|mouseenter)/.test(r.selectorText)) {
        hoverRules.push({sel: r.selectorText.slice(0, 160),
                         css: (r.style.cssText || '').slice(0, 220),
                         href: (sheetHref || '').split('/').pop()});
      }
    }
  }
  for (const sheet of document.styleSheets) {
    try { walkRules(sheet.cssRules, sheet.href); } catch (e) {}
  }
  return {anims, trans, cursor, special, hoverRules,
          nEls: els.length,
          video: els.filter(e => e.tagName === 'VIDEO').length,
          canvas: els.filter(e => e.tagName === 'CANVAS').length};
}
"""

PARALLAX = r"""
() => {
  function deep(root, out) {
    for (const el of root.querySelectorAll('*')) {
      out.push(el);
      if (el.shadowRoot) deep(el.shadowRoot, out);
    }
    return out;
  }
  const rows = [];
  for (const el of deep(document, [])) {
    const r = el.getBoundingClientRect();
    if (r.width < 4 || r.height < 4) continue;
    const cs = getComputedStyle(el);
    rows.push({tag: el.tagName.toLowerCase(),
               cls: String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '').slice(0,40),
               x: Math.round(r.x), y: Math.round(r.y), w: Math.round(r.width), h: Math.round(r.height),
               pos: cs.position});
  }
  return rows;
}
"""


def login_api(page, email, password):
    pg = page.context.new_page()
    pg.goto('https://cargo.site/', wait_until='domcontentloaded', timeout=60000)
    res = pg.evaluate('''async (a) => {
      const fd = new FormData();
      fd.append('email', a.email); fd.append('password', a.password);
      fd.append('network', 'c3');
      try {
        const r = await fetch('/dispatch/admin/login', {method:'POST', body: fd, credentials:'include'});
        const t = await r.text();
        let j = {}; try { j = JSON.parse(t); } catch(e) {}
        return {status: r.status, body: t.slice(0, 300), j: j};
      } catch(e) { return {status: -1, body: String(e), j: {}}; }
    }''', {'email': email, 'password': password})
    pg.close()
    return res


def main():
    email = os.environ.get('CARGO_EMAIL')
    password = os.environ.get('CARGO_PASSWORD')
    if not (email and password):
        print('需要 CARGO_EMAIL / CARGO_PASSWORD')
        sys.exit(1)
    result = {}
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage',
                                        '--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        res = login_api(page, email, password)
        data = res['j']
        jd = data.get('jdata') or {}
        tok = data.get('access_token') or jd.get('access_token')
        if not tok:
            print('登录失败:', res['body'][:200])
            sys.exit(2)
        uid = data.get('id') or jd.get('id')
        ctx.add_init_script('try { localStorage.setItem(\'c3-auth\', JSON.stringify(' +
                            json.dumps({'access_token': tok, 'id': uid}) + ')); } catch(e) {}')
        for slug, url in PAGES:
            full = BASE + ('/' + url if url else '/')
            try:
                page.goto(full, wait_until='domcontentloaded', timeout=90000)
                page.wait_for_timeout(4500)
                txt = page.evaluate('document.body.innerText.replace(/\\s+/g, \' \').slice(0, 80)')
                if 'private' in txt.lower() or 'password' in txt.lower():
                    print('  ! %s 被密码墙拦住' % slug)
                    continue
                page.wait_for_timeout(1200)
                probe = page.evaluate(PROBE)
                before = page.evaluate(PARALLAX)
                page.evaluate('window.scrollTo(0, 900)')
                page.wait_for_timeout(900)
                after = page.evaluate(PARALLAX)
                page.evaluate('window.scrollTo(0, 0)')
                page.wait_for_timeout(500)
                # 滚动后相对视口位置变了 => 视差/滚动动画
                bmap = {}
                for r in before:
                    bmap.setdefault((r['tag'], r['cls'], r['x'], r['y']), []).append(r)
                moved = []
                for r2 in after:
                    for r1 in bmap.get((r2['tag'], r2['cls'], r2['x'], r2['y']), []):
                        pass
                # 直接比较：按 (tag,cls) 匹配第一次出现
                bfirst = {}
                for r in before:
                    bfirst.setdefault((r['tag'], r['cls'], r['x']), r)
                for r2 in after:
                    k = (r2['tag'], r2['cls'], r2['x'])
                    if k in bfirst:
                        r1 = bfirst[k]
                        if r1['y'] - r2['y'] not in (900, 899, 901, 0):
                            moved.append({'tag': r2['tag'], 'cls': r2['cls'],
                                          'dy': r1['y'] - r2['y'], 'pos': r2['pos']})
                probe['scrollMoved'] = moved[:40]
                probe['scrollMovedCount'] = len(moved)
                result[slug] = probe
                print('== %-26s 元素 %-5d 动画 %-3d 过渡 %-4d hover规则 %-4d 视差 %-3d 特殊 %-3d' % (
                    slug, probe['nEls'], len(probe['anims']), len(probe['trans']),
                    len(probe['hoverRules']), probe['scrollMovedCount'], len(probe['special'])))
            except Exception as e:
                print('  ! %s 出错: %s' % (slug, str(e)[:120]))
        b.close()
    (OUT / 'interactions.json').write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding='utf-8')
    print('已写入', OUT / 'interactions.json')


if __name__ == '__main__':
    main()

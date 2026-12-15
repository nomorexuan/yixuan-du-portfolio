#!/usr/bin/env python3
"""滚动采样：找出用户实际用到的滚动动画 / 过渡（scrollAnimation* / scrollTransition*）。"""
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
    const anims = [];
    for (const prop of ['animationName', 'transitionProperty']) {
      const v = cs[prop];
      if (v && v !== 'none' && v !== 'all' && v !== 'opacity') {
        anims.push(prop + '=' + v);
      }
    }
    if (cs.animationName && cs.animationName !== 'none') anims.push('ANIM:' + cs.animationName);
    if (!anims.length) continue;
    const r = el.getBoundingClientRect();
    const cls = String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '');
    if (!cls && el.tagName === 'DIV' && !anims.join().match(/scroll|fly|spin/i)) continue;
    res.push({
      tag: el.tagName.toLowerCase(), cls: cls.slice(0, 70),
      x: Math.round(r.x), y: Math.round(r.y + window.scrollY),
      w: Math.round(r.width), h: Math.round(r.height),
      info: anims.join(' | '),
      html: el.outerHTML.slice(0, 260).replace(/\s+/g, ' '),
    });
  }
  return res;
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
    out = {}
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
        for slug, url in PAGES:
            page.goto(BASE + ('/' + url if url else '/'), wait_until='domcontentloaded', timeout=90000)
            page.wait_for_timeout(4000)
            txt = page.evaluate('document.body.innerText.replace(/\\s+/g,\' \').slice(0,50)')
            if 'private' in txt.lower():
                print('  ! 密码墙', slug); continue
            h = page.evaluate('document.documentElement.scrollHeight')
            found = {}
            y = 0
            while y < h + 800:
                page.evaluate('window.scrollTo(0, %d)' % y)
                page.wait_for_timeout(420)
                for r in page.evaluate(ANIM):
                    key = (r['tag'], r['cls'], r['info'])
                    if key not in found:
                        found[key] = r
                y += 400
            page.evaluate('window.scrollTo(0, 0)')
            out[slug] = list(found.values())
            interesting = [r for r in found.values()
                           if re.search(r'scroll(Animation|Transition)|fly|spin|helix|conveyor|rebound|twist|hinge|loopTranslate', r['info'], re.I)]
            print('== %-26s 命中 %-4d 其中滚动类 %d' % (slug, len(found), len(interesting)))
            for r in interesting[:14]:
                print('    %-30s %s' % (r['tag'] + '.' + r['cls'][:22], r['info'][:90]))
                print('        ', r['html'][:170])
        b.close()
    pathlib.Path('/workspace/work/snapshots/scroll_anim.json').write_text(
        json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    import re
    main()

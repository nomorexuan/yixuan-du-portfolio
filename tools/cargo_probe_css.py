#!/usr/bin/env python3
"""从原站主样式表里提取 eye-roll / flying-object 相关的 CSS 规则。"""
import json, os, pathlib, re, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
OUT = pathlib.Path('/workspace/work/snapshots')

DUMP = r"""
() => {
  const out = [];
  for (const sheet of document.styleSheets) {
    let rules; let href = sheet.href || '(inline)';
    try { rules = sheet.cssRules; } catch (e) { continue; }
    const walk = (rs, path) => {
      for (const r of rs) {
        if (r.cssRules) { walk(r.cssRules, path + '/' + (r.conditionText || r.name || '?')); continue; }
        const sel = r.selectorText || '';
        const css = r.cssText || '';
        if (/eye|roll|flight|flier|flying|spinner|scroll-progress/i.test(sel + ' ' + css)) {
          out.push({href: href.split('/').pop(), path, sel: sel.slice(0, 300),
                    css: css.slice(0, 900), type: r.type});
        }
      }
    };
    walk(rules, '');
  }
  return out;
}
"""

KF = r"""
() => {
  const out = [];
  for (const sheet of document.styleSheets) {
    let rules;
    try { rules = sheet.cssRules; } catch (e) { continue; }
    for (const r of rules) {
      if (r.type === CSSRule.KEYFRAMES_RULE && /fly|spin|eye|roll/i.test(r.name)) {
        out.push({name: r.name, frames: Array.from(r.cssRules).map(f => f.cssText.slice(0, 400))});
      }
    }
  }
  return out;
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
        for slug, url in (('the-apple','%E2%86%92-1-%E2%80%9Cthe-apple%E2%80%9D-'),('designing-minnesota','%E2%86%92-2-designing-minnesota')):
            page.goto(BASE+'/'+url, wait_until='domcontentloaded', timeout=90000)
            page.wait_for_timeout(6000)
            rules = page.evaluate(DUMP)
            kfs = page.evaluate(KF)
            out[slug] = {'rules': rules, 'keyframes': kfs}
            print('==', slug, '规则', len(rules), 'keyframes', len(kfs))
            seen = set()
            for r in rules:
                sig = (r['sel'], r['css'][:80])
                if sig in seen: continue
                seen.add(sig)
                print('  [%s] %s' % (r['href'], r['sel'][:200]))
                print('      ', r['css'][:600].replace('\n', ' '))
            for k in kfs:
                print('  @keyframes', k['name'])
                for f in k['frames']:
                    print('      ', f[:260])
        b.close()
    (OUT / 'orig_css_rules.json').write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding='utf-8')
    print('done')


if __name__ == '__main__':
    main()

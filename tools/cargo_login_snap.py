#!/usr/bin/env python3
"""登录 Cargo 原站并采集几何快照。

三种方式，任选其一（用环境变量传，别写进代码）：
  A. 邮箱密码：  CARGO_EMAIL=... CARGO_PASSWORD=... python3 tools/cargo_login_snap.py
  B. 登录链接：  CARGO_MAGIC_URL='https://cargo.site/?t=xxx&c=yyy&signature=zzz' python3 tools/cargo_login_snap.py
  C. 站点密码：  CARGO_SITE_PASSWORD=... python3 tools/cargo_login_snap.py

输出: /workspace/work/snapshots/original.json
"""
import json, os, pathlib, sys, urllib.parse
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path('/workspace/work/snapshots')
OUT.mkdir(parents=True, exist_ok=True)
SNAP_JS = (ROOT / 'tools' / 'cargo_snapshot.js').read_text(encoding='utf-8')
SNAP_SRC = SNAP_JS[SNAP_JS.index('function snap(doc, win)'):SNAP_JS.index('async function openFrame(url)')]


def measure(page, win, doc):
    win = win or page.evaluate('window')
    return page.evaluate('(function () {' + SNAP_SRC + ' return snap(document, window); })()')


def scroll_all(page):
    page.wait_for_timeout(2200)
    try:
        page.wait_for_function('document.fonts && document.fonts.status === \'loaded\'', timeout=8000)
    except Exception:
        pass
    h = page.evaluate('document.documentElement.scrollHeight')
    y = 0
    while y < h + 1500:
        page.evaluate('window.scrollTo(0, ' + str(y) + ')')
        page.wait_for_timeout(240)
        y += 700
    page.evaluate('window.scrollTo(0, 0)')
    page.wait_for_timeout(1200)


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
        return {status: r.status, body: t.slice(0, 400), j: j};
      } catch(e) { return {status: -1, body: String(e), j: {}}; }
    }''', {'email': email, 'password': password})
    pg.close()
    return res


def main():
    token_file = pathlib.Path('/workspace/work/cargo_token.txt')
    uid_file = pathlib.Path('/workspace/work/cargo_uid.txt')
    file_token = token_file.read_text().strip() if token_file.exists() else ''
    file_uid = uid_file.read_text().strip() if uid_file.exists() else ''
    email = os.environ.get('CARGO_EMAIL')
    password = os.environ.get('CARGO_PASSWORD')
    magic = os.environ.get('CARGO_MAGIC_URL')
    sitepw = os.environ.get('CARGO_SITE_PASSWORD')
    pages_out = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage',
                                        '--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        if file_token:
            print('使用本地 token 进入 ...')
            ctx.add_init_script('try { localStorage.setItem(\'c3-auth\', JSON.stringify({' + json.dumps({'access_token': file_token, 'id': file_uid}) + '})); } catch(e) {}')
        elif magic:
            print('用登录链接进入 ...')
            page.goto(magic, wait_until='domcontentloaded', timeout=90000)
            page.wait_for_timeout(4000)
        elif email and password:
            print('用邮箱密码登录 ...')
            res = login_api(page, email, password)
            data = res['j']
            jd = data.get('jdata') or {}
            safe = {k: ('***' if k in ('access_token', 'token', 'jwt', 'bounce_jwt') else v)
                    for k, v in list(data.items()) + list(jd.items())}
            print('  登录接口返回:', res['status'], str(safe)[:160])
            tok = data.get('access_token') or jd.get('access_token')
            if not tok:
                print('  ! 没拿到 access_token，错误信息:', res['body'][:200])
                sys.exit(2)
            uid = data.get('id') or jd.get('id')
            # 不落盘 token：光有 localStorage token 进不去，还要 cookie
            ctx.add_init_script('try { localStorage.setItem(\'c3-auth\', JSON.stringify({' + json.dumps({'access_token': tok, 'id': uid}) + '})); } catch(e) {}')
        elif sitepw:
            print('用站点密码进入 ...')
        else:
            print('没给任何凭据，请设置 CARGO_EMAIL/CARGO_PASSWORD 或 CARGO_MAGIC_URL 或 CARGO_SITE_PASSWORD')
            sys.exit(1)
        # 进入站点
        page.goto(BASE + '/', wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(3500)
        if sitepw:
            try:
                page.fill('input[type=password]', sitepw, timeout=8000)
                page.keyboard.press('Enter')
                page.wait_for_timeout(4000)
            except Exception as e:
                print('  ! 找不到密码输入框:', str(e)[:80])
        txt = page.evaluate('document.body.innerText.replace(/\\s+/g, \' \').slice(0, 200)')
        print('  当前页面文字:', txt[:160])
        scroll_all(page)
        data = page.evaluate('(function () {' + SNAP_SRC + ' return snap(document, window); })()')
        pages_out.append(data)
        print('  首页元素', len(data['els']))
        # 收集导航链接
        hrefs = page.evaluate('''() => Array.from(new Set(Array.from(document.querySelectorAll('a[href]'))
            .map(a => a.getAttribute('href')).filter(h => h && h.indexOf('http') !== 0)))''')
        print('  导航链接', len(hrefs))
        for h in hrefs:
            if h.strip() in ('', '/'):
                continue
            if h.startswith('mailto:') or h.startswith('http') or h.startswith('#'):
                continue
            url = BASE + ('/' + h.lstrip('/') if not h.startswith('/') else h)
            try:
                page.goto(url, wait_until='domcontentloaded', timeout=90000)
                page.wait_for_timeout(2500)
                scroll_all(page)
                d = page.evaluate('(function () {' + SNAP_SRC + ' return snap(document, window); })()')
                pages_out.append(d)
                print('  +', url, '元素', len(d['els']))
            except Exception as e:
                print('  ! 跳过', h, str(e)[:80])
        b.close()
    (OUT / 'original.json').write_text(json.dumps({'site': 'yixuandu.cargo.site', 'pages': pages_out}, ensure_ascii=False), encoding='utf-8')
    print('已写出', OUT / 'original.json', '共', len(pages_out), '页')


if __name__ == '__main__':
    main()

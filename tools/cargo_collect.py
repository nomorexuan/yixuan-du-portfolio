#!/usr/bin/env python3
"""用账号密码登录 Cargo（走 cookie 鉴权），采集原站几何快照。

用法:
  CARGO_EMAIL=... CARGO_PASSWORD=... python3 tools/cargo_collect.py

输出: /workspace/work/snapshots/original.json
"""
import json, os, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = pathlib.Path('/workspace/work/snapshots')
OUT.mkdir(parents=True, exist_ok=True)
SNAP_JS = (ROOT / 'tools' / 'cargo_snapshot.js').read_text(encoding='utf-8')
SNAP_SRC = SNAP_JS[SNAP_JS.index('function snap(doc, win)'):SNAP_JS.index('async function openFrame(url)')]
EVAL = '(function () {' + SNAP_SRC + ' return snap(document, window); })()'


def login_cookies():
    """登录并把 .cargo.site 的 cookie 取出来（不打印内容）"""
    hdr = pathlib.Path('/workspace/work/_login_hdr.txt')
    for attempt in range(5):
        subprocess.run([
            'curl', '-s', '--max-time', '45', '-D', str(hdr), '-o', '/dev/null',
            '-X', 'POST', 'https://cargo.site/dispatch/admin/login',
            '-F', 'email=' + os.environ.get('CARGO_EMAIL', ''),
            '-F', 'password=' + os.environ.get('CARGO_PASSWORD', ''),
            '-F', 'network=c3'],
        check=True, capture_output=True)
        txt = hdr.read_text(errors='ignore')
        cookies = {}
        for line in txt.splitlines():
            if not line.lower().startswith('set-cookie:'):
                continue
            nv = line.split(':', 1)[1].strip()
            name, _, val = nv.partition('=')
            cookies[name.strip()] = val.split(';')[0].strip()
        if 'cv2_0:access_token' in cookies:
            hdr.unlink(missing_ok=True)
            return cookies
        print('  登录未返回 token，重试', attempt + 1)
    return {}


def scroll_all(page):
    page.wait_for_timeout(2500)
    try:
        page.wait_for_function('document.fonts && document.fonts.status === "loaded"', timeout=8000)
    except Exception:
        pass
    h = page.evaluate('document.documentElement.scrollHeight')
    y = 0
    while y < h + 1500:
        page.evaluate('window.scrollTo(0, ' + str(y) + ')')
        page.wait_for_timeout(240)
        y += 700
    page.evaluate('window.scrollTo(0, 0)')
    page.wait_for_timeout(1300)


def main():
    cookies = login_cookies()
    if not cookies:
        print('登录失败');
        sys.exit(1)
    print('登录成功，cookie 数:', len(cookies))
    pages_out = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage',
                                        '--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send('Network.enable')
        cdp.send('Network.setCookies', {'cookies': [
            {'name': k, 'value': v, 'domain': '.cargo.site', 'path': '/',
             'secure': True, 'httpOnly': True}
            for k, v in cookies.items()]})
        print('cookie 已注入浏览器')
        page.goto(BASE + '/', wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(6000)
        txt = page.evaluate('document.body.innerText.replace(/\\s+/g, " ").slice(0, 200)')
        print('页面文字:', txt[:150])
        scroll_all(page)
        d = page.evaluate(EVAL)
        pages_out.append(d)
        print('  首页元素', len(d['els']), '高', d['scrollH'])
        hrefs = page.evaluate('''() => Array.from(new Set(Array.from(document.querySelectorAll("a[href]"))
            .map(a => a.getAttribute("href")).filter(h => h && h.indexOf("http") !== 0)))''')
        print('  导航链接', len(hrefs))
        for h in hrefs:
            hh = h.strip()
            if hh in ('', '/', 'homepage') or hh.startswith('mailto:') or hh.startswith('http'):
                continue
            if not hh.startswith('/'):
                hh = '/' + hh
            try:
                page.goto(BASE + hh, wait_until='domcontentloaded', timeout=90000)
                page.wait_for_timeout(2500)
                scroll_all(page)
                dd = page.evaluate(EVAL)
                pages_out.append(dd)
                print('  +', hh, '元素', len(dd['els']))
            except Exception as e:
                print('  ! 跳过', hh, str(e)[:70])
        b.close()
    (OUT / 'original.json').write_text(json.dumps({'site': 'yixuandu.cargo.site', 'pages': pages_out}, ensure_ascii=False), encoding='utf-8')
    print('已写出', OUT / 'original.json', '共', len(pages_out), '页')


if __name__ == '__main__':
    main()

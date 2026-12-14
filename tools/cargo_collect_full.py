#!/usr/bin/env python3
"""登录原站，把图片 URL 换成可直接访问的 freight 地址，等图加载完再量/截图。"""
import json, os, pathlib, subprocess, sys, urllib.request
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
SHOT = pathlib.Path('/workspace/work/shots_orig')
SHOT.mkdir(parents=True, exist_ok=True)
SNAP_JS = pathlib.Path('/workspace/work/portfolio/tools/cargo_snapshot.js').read_text(encoding='utf-8')
SNAP_SRC = SNAP_JS[SNAP_JS.index('function snap(doc, win)'):SNAP_JS.index('async function openFrame(url)')]

PAGES = [
    ('index', '/'),
    ('the-apple', '/\u2192-1-\u201cthe-apple\u201d-'),
    ('mapping', '/\u2192-3-mapping-the-world'),
    ('ideal-museum', '/2-the-ideal-museum'),
    ('practice-with-blender', '/\u2192-1-practice-with-blender'),
]


def login_cookies():
    hdr = pathlib.Path('/workspace/work/_login_hdr.txt')
    for _ in range(5):
        subprocess.run(['curl', '-s', '--max-time', '45', '-D', str(hdr), '-o', '/dev/null',
                        '-X', 'POST', 'https://cargo.site/dispatch/admin/login',
                        '-F', 'email=' + os.environ.get('CARGO_EMAIL', ''),
                        '-F', 'password=' + os.environ.get('CARGO_PASSWORD', ''),
                        '-F', 'network=c3'], check=True, capture_output=True)
        cookies = {}
        for line in hdr.read_text(errors='ignore').splitlines():
            if not line.lower().startswith('set-cookie:'):
                continue
            nv = line.split(':', 1)[1].strip()
            name, _, val = nv.partition('=')
            cookies[name.strip()] = val.split(';')[0].strip()
        if 'cv2_0:access_token' in cookies:
            hdr.unlink(missing_ok=True)
            return cookies
    return {}


def media_names(hashes):
    out = {}
    for h in hashes:
        try:
            req = urllib.request.Request('https://api.cargo.site/v1/media/' + h, headers={'User-Agent': 'Mozilla/5.0'})
            d = json.load(urllib.request.urlopen(req, timeout=25))
            nm = d.get('display_name')
            if nm:
                out[h] = 'https://freight.cargo.site/w/1600/i/' + h + '/' + nm
        except Exception:
            pass
    return out


def main():
    cookies = login_cookies()
    if not cookies:
        print('登录失败');
        sys.exit(1)
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox', '--disable-dev-shm-usage',
                                        '--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width': 1440, 'height': 900})
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send('Network.enable')
        cdp.send('Network.setCookies', {'cookies': [
            {'name': k, 'value': v, 'domain': '.cargo.site', 'path': '/', 'secure': True, 'httpOnly': True}
            for k, v in cookies.items()]})
        for slug, purl in PAGES:
            for attempt in range(4):
                page.goto(BASE + purl, wait_until='domcontentloaded', timeout=90000)
                page.wait_for_timeout(3500)
                if 'This site is private' not in page.evaluate('document.body.innerText'):
                    break
                page.wait_for_timeout(3000)
            # 滚动触发懒加载
            h = page.evaluate('document.documentElement.scrollHeight')
            y = 0
            while y < h + 2000:
                page.evaluate('window.scrollTo(0, ' + str(y) + ')')
                page.wait_for_timeout(320)
                y += 600
            page.wait_for_timeout(2500)
            # 收集 hash -> 真实图片地址
            hashes = page.evaluate('''() => Array.from(new Set(Array.from(document.querySelectorAll('*'))
                .map(e => e.getAttribute && e.getAttribute('hash')).filter(Boolean)))''')
            urls = media_names(hashes)
            print('  ', slug, 'hash', len(hashes), '解析出地址', len(urls))
            if urls:
                page.evaluate('''(urls) => {
                  document.querySelectorAll('*').forEach(e => {
                    const h = e.getAttribute && e.getAttribute('hash');
                    if (!h || !urls[h]) return;
                    const u = urls[h];
                    if (e.tagName === 'IMG') { e.src = u; }
                    else { e.style.backgroundImage = 'url(' + u + ')';
                           e.style.backgroundSize = e.style.backgroundSize || 'cover';
                           e.style.backgroundPosition = 'center'; }
                  });
                }''', {'urls': urls})
                page.wait_for_timeout(5000)
            page.evaluate('window.scrollTo(0, 0)')
            page.wait_for_timeout(1500)
            d = page.evaluate('(function () {' + SNAP_SRC + ' return snap(document, window); })()')
            pathlib.Path('/workspace/work/snapshots/orig_' + slug + '.json').write_text(json.dumps(d, ensure_ascii=False), encoding='utf-8')
            page.screenshot(path=str(SHOT / (slug + '-imgfull.png')), full_page=True)
            print('     高', d['scrollH'], '媒体', len(d.get('media', [])))
        b.close()


if __name__ == '__main__':
    main()

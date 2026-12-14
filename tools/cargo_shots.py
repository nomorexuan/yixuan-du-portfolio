#!/usr/bin/env python3
"""登录 Cargo 原站并截图（用于和复刻版逐屏对比）。

用法: CARGO_EMAIL=... CARGO_PASSWORD=... python3 tools/cargo_shots.py
"""
import json, os, pathlib, subprocess, sys
from playwright.sync_api import sync_playwright

BASE = 'https://yixuandu.cargo.site'
SHOT = pathlib.Path('/workspace/work/shots_orig')
SHOT.mkdir(parents=True, exist_ok=True)

PAGES = [
    ("index", "/"),
    ("the-apple", "/\u2192-1-\u201cthe-apple\u201d-"),
    ("mapping", "/\u2192-3-mapping-the-world"),
    ("ideal-museum", "/2-the-ideal-museum"),
    ("practice-with-blender", "/\u2192-1-practice-with-blender"),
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


def scroll_all(page):
    page.wait_for_timeout(2500)
    h = page.evaluate('document.documentElement.scrollHeight')
    y = 0
    while y < h + 1500:
        page.evaluate('window.scrollTo(0, ' + str(y) + ')')
        page.wait_for_timeout(240)
        y += 700
    page.evaluate('window.scrollTo(0, 0)')
    page.wait_for_timeout(1200)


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
                txt = page.evaluate('document.body.innerText')
                if 'This site is private' not in txt:
                    break
                print('     仍在密码墙，重试', attempt + 1)
                page.wait_for_timeout(3000)
            scroll_all(page)
            page.screenshot(path=str(SHOT / (slug + '-top.png')), clip={'x': 0, 'y': 0, 'width': 1440, 'height': 500})
            page.screenshot(path=str(SHOT / (slug + '-full.png')), full_page=True)
            h = page.evaluate('document.documentElement.scrollHeight')
            print('  ', slug, '高', h)
        b.close()
    print('截图已存到', SHOT)


if __name__ == '__main__':
    main()

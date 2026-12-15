#!/usr/bin/env python3
"""下载 Cargo 原站媒体文件（素材下载器）。

用法：python3 tools/cargo_fetch_media.py <hash> <display_name> [输出路径]
例：  python3 tools/cargo_fetch_media.py Y1987357951183978596079598023728 A4-collection-print_-1.jpg

坑：用 Playwright 的 ctx.request.get() 带登录 cookie 去拿 CDN 文件会 **403**（触发风控），
用 urllib / curl 直连（不带 cookie）完全正常。display_name 从
https://api.cargo.site/v1/media/<hash> 拿（那个接口需要登录）。
"""
import pathlib
import sys
import urllib.request

FREIGHT = 'https://freight.cargo.site/w/1600/i/%s/%s'


def main():
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(1)
    h, dn = sys.argv[1], sys.argv[2]
    out = pathlib.Path(sys.argv[3]) if len(sys.argv) > 3 else pathlib.Path(dn)
    url = FREIGHT % (h, dn)
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0'})
    data = urllib.request.urlopen(req, timeout=60).read()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(data)
    print('%s  %d bytes  ->  %s' % (url, len(data), out))


if __name__ == '__main__':
    main()

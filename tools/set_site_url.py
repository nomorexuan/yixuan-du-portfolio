#!/usr/bin/env python3
"""把 __SITE__ 占位替换成真实站点地址（无尾斜杠）。
用法: python3 tools/set_site_url.py https://example.com
"""
import sys, pathlib

ROOT = pathlib.Path(__file__).resolve().parent.parent

def main():
    if len(sys.argv) < 2:
        print("用法: python3 tools/set_site_url.py <base-url>")
        sys.exit(1)
    base = sys.argv[1].rstrip("/")
    n = 0
    for p in list(ROOT.glob("*.html")) + [ROOT / "robots.txt", ROOT / "sitemap.xml"]:
        if not p.exists():
            continue
        s = p.read_text(encoding="utf-8")
        if "__SITE__" in s:
            p.write_text(s.replace("__SITE__", base), encoding="utf-8")
            n += 1
            print("  updated", p.name)
    print("done:", n, "files")


if __name__ == "__main__":
    main()

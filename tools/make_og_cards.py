#!/usr/bin/env python3
"""生成 1200x630 分享卡片 -> assets/og/<slug>.jpg
用法: python3 tools/make_og_cards.py
"""
import os, urllib.parse, pathlib
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
TPL = ROOT / "tools" / "og-card.html"
OUT = ROOT / "assets" / "og"
OUT.mkdir(parents=True, exist_ok=True)

# slug, title, img(相对 template), num, cat, fit
CARDS = [
    ("index",        "Yixuan Du",            "../assets/3.jpg",        "",  "SELECTED WORK",  "cover"),
    ("about",        "About",                "../assets/about/01.jpg", "",  "BIOGRAPHY",      "cover"),
    ("the-apple",    "\u201cThe Apple\u201d", "../assets/apple/01.jpg", "1", "BOOK DESIGN",  "cover"),
    ("designing-minnesota", "Designing\nMinnesota", "../assets/minnesota/01.jpg", "2", "BOOK DESIGN", "cover"),
    ("mapping-the-world",   "Mapping the World", "../assets/mapping/02.jpg", "3", "BOOK DESIGN", "cover"),
    ("it-is-but-it-shouldnt-be", "It is but it shouldn\u2019t be", "../assets/itis/01.jpg", "4", "BOOK DESIGN", "cover"),
    ("beatles-book", "Beatles Book",         "../assets/beatles/01.jpg","5", "BOOK DESIGN",   "cover"),
    ("ideal-museum", "The Ideal Museum",     "../assets/1.jpg",         "1", "POSTER",        "cover"),
    ("ideal-museum-reader", "The Ideal Museum-\nReader", "../assets/idealreader/reader1-01.jpg", "6", "BOOK DESIGN", "cover"),
    ("spongelike-museum", "Spongelike Museum", "../assets/2.jpg",         "2", "POSTER",        "cover"),
    ("practice-with-blender", "Practice with Blender", "../assets/blender/01.jpg", "1", "3D / MOTION", "cover"),
]

def main():
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        pg = b.new_page(viewport={"width": 1200, "height": 630}, device_scale_factor=1)
        for slug, title, img, num, cat, fit in CARDS:
            qs = urllib.parse.urlencode({"title": title, "img": img, "num": num, "cat": cat, "fit": fit})
            pg.goto(f"file://{TPL}?{qs}", wait_until="load", timeout=30000)
            pg.wait_for_function("document.body.getAttribute('data-ready')==='1'", timeout=15000)
            pg.wait_for_timeout(350)
            out = OUT / f"{slug}.jpg"
            pg.screenshot(path=str(out), type="jpeg", quality=88)
            print(f"  {out.relative_to(ROOT)}  {out.stat().st_size//1024}KB")
        b.close()

if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""用与原站完全相同的测量逻辑，给复刻版出一份快照 JSON。
注入 tools/cargo_snapshot.js 里的 snap 函数，保证两边口径一致。

用法: python3 tools/snapshot_local.py [端口]
"""
import json, pathlib, sys, time
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parent.parent
PORT = int(sys.argv[1]) if len(sys.argv) > 1 else 4174
PAGES = ["index.html", "about.html", "the-apple.html", "designing-minnesota.html",
         "mapping-the-world.html", "it-is-but-it-shouldnt-be.html", "beatles-book.html",
         "ideal-museum.html", "spongelike-museum.html", "practice-with-blender.html"]


def main():
    js = (ROOT / "tools" / "cargo_snapshot.js").read_text(encoding="utf-8")
    # 只取 snap 函数那一段（从 function snap 到 return {...}）
    start = js.index("function snap(doc, win)")
    end = js.index("async function openFrame(url)")
    snap_src = js[start:end]
    out = []
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage",
                                        "--autoplay-policy=no-user-gesture-required"])
        ctx = b.new_context(viewport={"width": 1440, "height": 900})
        pg = ctx.new_page()
        for name in PAGES:
            pg.goto(f"http://127.0.0.1:{PORT}/{name}", wait_until="load", timeout=60000)
            pg.wait_for_timeout(900)
            pg.evaluate("(function () {\n" + snap_src + "\nwindow.__snap = snap;\n})()")
            h = pg.evaluate("document.documentElement.scrollHeight")
            y = 0
            while y < h + 1200:
                pg.evaluate(f"window.scrollTo(0, {y})")
                pg.wait_for_timeout(220)
                y += 700
            pg.evaluate("window.scrollTo(0, 0)")
            pg.wait_for_timeout(1000)
            data = pg.evaluate("window.__snap(document, window)")
            data["url"] = name
            out.append(data)
            print("  %-30s 元素 %4d  图 %3d  高 %s" % (name, len(data["els"]), len(data["imgs"]), data["scrollH"]))
        b.close()
    dst = pathlib.Path("/workspace/work/snapshots")
    dst.mkdir(parents=True, exist_ok=True)
    (dst / "replica.json").write_text(json.dumps({"site": "replica", "pages": out}, ensure_ascii=False),
                                       encoding="utf-8")
    print("已写出 /workspace/work/snapshots/replica.json")


if __name__ == "__main__":
    main()

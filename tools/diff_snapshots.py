#!/usr/bin/env python3
"""对比原站快照与复刻版快照，列出差异。

用法:
  python3 tools/diff_snapshots.py <原站快照.json> [复刻版快照.json]

复刻版快照缺省用 /workspace/work/snapshots/replica.json
"""
import json, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
REPLICA = pathlib.Path("/workspace/work/snapshots/replica.json")

ALIAS = [
    ("apple", "the-apple.html"),
    ("minnesota", "designing-minnesota.html"),
    ("mapping", "mapping-the-world.html"),
    ("itis", "it-is-but-it-shouldnt-be.html"),
    ("beatles", "beatles-book.html"),
    ("ideal", "ideal-museum.html"),
    ("spongelike", "spongelike-museum.html"),
    ("blender", "practice-with-blender.html"),
    ("about", "about.html"),
]


def norm(s):
    return " ".join((s or "").split()).lower()


def key_for(url, title):
    u = (url or "").lower()
    t = (title or "").lower()
    if u.rstrip("/").endswith("yixuandu.cargo.site") or u.rstrip("/") == "":
        return "index.html"
    for k, v in ALIAS:
        if k in u or k in t:
            return v
    return None


def texts(page):
    out = []
    for e in page.get("els", []):
        t = norm(e.get("txt"))
        if not t:
            continue
        out.append({"txt": t[:90], "x": e["x"], "y": e["y"], "w": e["w"], "h": e["h"],
                    "fs": e.get("fs", ""), "tag": e.get("tag", ""), "cls": e.get("cls", "")})
    return out


def cmp_page(orig, repl, label):
    o, r = texts(orig), texts(repl)
    print("=" * 78)
    print("{}  原站元素 {}/复刻 {} | 文本块 {}/{} | 原站高 {} 复刻高 {}".format(
        label, len(orig.get("els", [])), len(repl.get("els", [])), len(o), len(r),
        orig.get("scrollH"), repl.get("scrollH")))
    used = set()
    missing = []
    diffs = []
    for ot in o:
        best = None
        bestd = 1e9
        for j, rt in enumerate(r):
            if j in used:
                continue
            if ot["txt"] == rt["txt"]:
                d = abs(ot["y"] - rt["y"])
                if d < bestd:
                    best = j
                    bestd = d
        if best is None:
            missing.append(ot)
            continue
        used.add(best)
        rt = r[best]
        dd = []
        if abs(ot["x"] - rt["x"]) > 1.5:
            dd.append("x {}→{}".format(ot["x"], rt["x"]))
        if abs(ot["y"] - rt["y"]) > 3:
            dd.append("y {}→{}".format(ot["y"], rt["y"]))
        if ot["fs"] and rt["fs"] and abs(ot["fs"] - rt["fs"]) > 0.6:
            dd.append("字号 {}→{}".format(ot["fs"], rt["fs"]))
        if dd:
            diffs.append((ot["txt"][:46], "; ".join(dd)))
    print("  文本差异 {} 处 | 原站有而复刻缺 {} 段".format(len(diffs), len(missing)))
    for t, d in diffs[:25]:
        print("    · {}  {}".format(t.ljust(46), d))
    for t in missing[:12]:
        print("    - 缺失: {}".format(t["txt"][:60]))
    oi, ri = orig.get("imgs", []), repl.get("imgs", [])
    print("  图片/视频 原站 {} 个 / 复刻 {} 个".format(len(oi), len(ri)))
    om = [m for m in oi if m["x"] > 560]
    rm = [m for m in ri if m["x"] > 560]
    print("  右栏媒体 原站 {} / 复刻 {}".format(len(om), len(rm)))
    for k in range(min(len(om), len(rm))):
        a1, b1 = om[k], rm[k]
        if abs(a1["w"] - b1["w"]) > 2 or abs(a1["h"] - b1["h"]) > 2:
            print("    · 媒体盒{}: 原站 {:.0f}x{:.0f} @y{:.0f}  复刻 {:.0f}x{:.0f} @y{:.0f}".format(
                k, a1["w"], a1["h"], a1["y"], b1["w"], b1["h"], b1["y"]))


def main():
    if len(sys.argv) < 2:
        print("用法: python3 tools/diff_snapshots.py <原站快照.json> [复刻版快照.json]")
        return
    orig = json.loads(pathlib.Path(sys.argv[1]).read_text(encoding="utf-8"))
    rp = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else REPLICA
    repl = json.loads(rp.read_text(encoding="utf-8"))
    rmap = {p["url"]: p for p in repl["pages"]}
    for op in orig["pages"]:
        k = key_for(op.get("url", ""), op.get("title", ""))
        if not k or k not in rmap:
            print("-- 未匹配: {}".format(op.get("url")))
            continue
        cmp_page(op, rmap[k], k)


if __name__ == "__main__":
    main()

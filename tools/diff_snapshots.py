#!/usr/bin/env python3
"""原站 vs 复刻版：逐行文本 + 媒体盒子的差异清单。

用法: python3 tools/diff_snapshots.py [原站快照.json] [复刻版快照.json]
"""
import difflib, json, pathlib, sys

REPLICA = pathlib.Path('/workspace/work/snapshots/replica.json')
ORIGINAL = pathlib.Path('/workspace/work/snapshots/original.json')
RIGHT_X = 560.0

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


def fsnum(s):
    try:
        return float(str(s).replace("px", "").strip())
    except Exception:
        return 0.0


def key_for(url, title):
    u = (url or "").lower()
    t = (title or "").lower()
    if u.rstrip("/").endswith("yixuandu.cargo.site") or u.rstrip("/") == "":
        return "index.html"
    for k, v in ALIAS:
        if k in u or k in t:
            return v
    return None


def lines_of(page, right_only=True):
    """把 DOM 里的文字碎片按行合并（Cargo 会把一句话拆成多个 span）"""
    items = []
    for e in page.get("els", []):
        t = norm(e.get('txt'))
        if not t:
            continue
        if right_only and e['x'] < RIGHT_X:
            continue
        items.append({'txt': t, 'x': e['x'], 'y': e['y'], 'fs': e.get('fs', ''), 'h': e['h']})
    items.sort(key=lambda z: (round(z['y'], 1), z['x']))
    out = []
    for it in items:
        if out and abs(out[-1]['y'] - it['y']) < 3 and 0 <= it['x'] - out[-1]['xend'] < 60:
            out[-1]['txt'] = norm(out[-1]['txt'] + ' ' + it['txt'])
            out[-1]['xend'] = max(out[-1]['xend'], it['x'] + 10)
        else:
            it['xend'] = it['x'] + 10
            out.append(it)
    for o in out:
        o['txt'] = o['txt'][:110]
    return out


def media_of(page):
    """媒体盒子：原站用 background-image，复刻版用 img/video"""
    res = []
    for m in page.get('media', []):
        if m['x'] < RIGHT_X:
            continue
        res.append({'y': m['y'], 'w': m['w'], 'h': m['h'], 'bg': m.get('bg', '')})
    if not res:
        for m in page.get('imgs', []):
            if m['x'] < RIGHT_X:
                continue
            res.append({'y': m['y'], 'w': m['w'], 'h': m['h'], 'bg': m.get('src', '')})
    res.sort(key=lambda z: (z['y'], z['w']))
    ded = []
    for r in res:
        if ded and abs(ded[-1]['y'] - r['y']) < 2 and abs(ded[-1]['w'] - r['w']) < 3:
            if r['h'] > ded[-1]['h']:
                ded[-1] = r
            continue
        ded.append(r)
    return ded


def cmp_page(o, r, label):
    ol, rl = lines_of(o), lines_of(r)
    om, rm = media_of(o), media_of(r)
    print("=" * 76)
    print("{}   原站高 {}  复刻高 {}   差 {}".format(label, o.get("scrollH"), r.get("scrollH"),
        (r.get('scrollH') or 0) - (o.get('scrollH') or 0)))
    print("   文本行 原站 {} / 复刻 {}    媒体盒 原站 {} / 复刻 {}".format(len(ol), len(rl), len(om), len(rm)))
    sm = difflib.SequenceMatcher(a=[x['txt'] for x in ol], b=[x['txt'] for x in rl])
    diffs = []
    missing = []
    extra = []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag == 'equal':
            for k in range(i2 - i1):
                A, B = ol[i1 + k], rl[j1 + k]
                dd = []
                if abs(A['x'] - B['x']) > 1.5:
                    dd.append("x {}→{}".format(A["x"], B["x"]))
                if abs(A['y'] - B['y']) > 3:
                    dd.append("y {}→{}".format(A["y"], B["y"]))
                if fsnum(A['fs']) and fsnum(B['fs']) and abs(fsnum(A['fs']) - fsnum(B['fs'])) > 0.6:
                    dd.append("字号 {}→{}".format(A["fs"], B["fs"]))
                if dd:
                    diffs.append((A["txt"][:44], "; ".join(dd)))
        elif tag == 'delete':
            for k in range(i1, i2):
                missing.append(ol[k]['txt'][:70])
        elif tag == 'insert':
            for k in range(j1, j2):
                extra.append(rl[k]['txt'][:70])
    print("   位置/字号差异 {} 处 | 原站有复刻无 {} 段 | 复刻多出 {} 段".format(len(diffs), len(missing), len(extra)))
    for t, d in diffs[:18]:
        print("     · {}  {}".format(t.ljust(46), d))
    for t in missing[:8]:
        print("     - 原站有: {}".format(t))
    for t in extra[:6]:
        print("     + 复刻多: {}".format(t))
    if om and rm:
        n = min(len(om), len(rm))
        bad = []
        for k in range(n):
            A, B = om[k], rm[k]
            if abs(A['w'] - B['w']) > 3 or abs(A['h'] - B['h']) > 3:
                bad.append("盒{}: 原站 {:.0f}x{:.0f} @y{:.0f} 复刻 {:.0f}x{:.0f} @y{:.0f}".format(
                    k, A['w'], A['h'], A['y'], B['w'], B['h'], B['y']))
        print("   媒体盒尺寸差异 {} / {} 个".format(len(bad), n))
        for t in bad[:10]:
            print("     · {}".format(t))
    print()


def main():
    op = pathlib.Path(sys.argv[1]) if len(sys.argv) > 1 else ORIGINAL
    rp = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else REPLICA
    orig = json.loads(op.read_text(encoding='utf-8'))
    repl = json.loads(rp.read_text(encoding='utf-8'))
    rmap = {p['url']: p for p in repl['pages']}
    for o in orig['pages']:
        k = key_for(o.get('url', ''), o.get('title', ''))
        if not k or k not in rmap:
            print("-- 未匹配:", o.get("url"))
            continue
        cmp_page(o, rmap[k], k)


if __name__ == '__main__':
    main()

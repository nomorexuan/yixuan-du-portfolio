#!/usr/bin/env python3
"""给每个页面补齐 SEO / 分享卡 / favicon / 懒加载。
幂等：重复执行不会重复插入。
域名用 __SITE__ 占位，部署时用 tools/set_site_url.py 替换成绝对地址。
用法: python3 tools/polish_meta.py
"""
import re, pathlib
NL = chr(10)

ROOT = pathlib.Path(__file__).resolve().parent.parent
SITE = "__SITE__"

PAGES = {
    "index.html": dict(
        title="Profilio Yixuan Du",
        desc="Portfolio of Yixuan Du — visual & graphic designer. Book design, poster series and 3D / motion work.",
        ogdesc="Book design, poster series and 3D / motion work by Yixuan Du.",
        img="assets/og/index.jpg",
        alt="Selected works by Yixuan Du — The Ideal Museum poster",
    ),
    "about.html": dict(
        title="About — Profilio Yixuan Du",
        desc="Yixuan Du — visual/graphic designer, graduate of Sichuan Fine Arts Institute, now studying communication design at Glasgow School of Art. Zines, publications, posters and packaging.",
        ogdesc="Visual/graphic designer making zines, publications, posters and packages.",
        img="assets/og/about.jpg",
        alt="Yixuan Du — about",
    ),
    "the-apple.html": dict(
        title="“The Apple” — Profilio Yixuan Du",
        desc="“The Apple” — a work composed of four visual experiments that explore the visual recontextualization of signs and images.",
        ogdesc="Four visual experiments on the recontextualization of signs and images.",
        img="assets/og/the-apple.jpg",
        alt="“The Apple” — book design by Yixuan Du",
    ),
    "designing-minnesota.html": dict(
        title="Designing Minnesota — Profilio Yixuan Du",
        desc="Designing Minnesota — ten book copies made with a limited budget and equipment, based on the lecture Minnesota by Design.",
        ogdesc="Ten book copies made with a limited budget, based on Minnesota by Design.",
        img="assets/og/designing-minnesota.jpg",
        alt="Designing Minnesota — book copies by Yixuan Du",
    ),
    "mapping-the-world.html": dict(
        title="Mapping the World — Profilio Yixuan Du",
        desc="Mapping the World — a book design project based on the reading and research of six books from Project 2.",
        ogdesc="A book design project built on the reading and research of six books.",
        img="assets/og/mapping-the-world.jpg",
        alt="Mapping the World — book design by Yixuan Du",
    ),
    "it-is-but-it-shouldnt-be.html": dict(
        title="It is but it shouldn&#x27;t be — Profilio Yixuan Du",
        desc="It is but it shouldn't be — a group work by five designers: a book design about satire on the Anthropocene and animal protection.",
        ogdesc="A group book by five designers, a satire on the Anthropocene and animal protection.",
        img="assets/og/it-is-but-it-shouldnt-be.jpg",
        alt="It is but it shouldn't be — group book by Yixuan Du",
    ),
    "beatles-book.html": dict(
        title="Beatles Book — Profilio Yixuan Du",
        desc="Beatles Book — an expandable Beetle Box publication created in Tom's workshop, inspired by the form and flight of a beetle.",
        ogdesc="An expandable Beetle Box publication inspired by the form and flight of a beetle.",
        img="assets/og/beatles-book.jpg",
        alt="Beatles Book — expandable publication by Yixuan Du",
    ),
    "ideal-museum.html": dict(
        title="The Ideal Museum — Profilio Yixuan Du",
        desc="The Ideal Museum — reimagining how Chinese artifacts are interpreted and experienced through speculative design and editorial experimentation.",
        ogdesc="Reimagining how Chinese artifacts are interpreted, through six speculative-design posters.",
        img="assets/og/ideal-museum.jpg",
        alt="The Ideal Museum — poster series by Yixuan Du",
    ),
    "spongelike-museum.html": dict(
        title="Spongelike Museum — Profilio Yixuan Du",
        desc="Spongelike Museum — a series of poster works related to the project The Ideal Museum; other works will be uploaded in the future.",
        ogdesc="A poster series related to the project The Ideal Museum.",
        img="assets/og/spongelike-museum.jpg",
        alt="Spongelike Museum — poster series by Yixuan Du",
    ),
    "practice-with-blender.html": dict(
        title="With Blender — Profilio Yixuan Du",
        desc="Practice with Blender — 3D and motion studies by Yixuan Du.",
        ogdesc="3D and motion studies by Yixuan Du.",
        img="assets/og/practice-with-blender.jpg",
        alt="Practice with Blender — 3D and motion study by Yixuan Du",
    ),
}

HEAD_BLOCK = """<!-- og -->
<meta property="og:type" content="website">
<meta property="og:site_name" content="Profilio Yixuan Du">
<meta property="og:locale" content="en_US">
<meta property="og:title" content="{title}">
<meta property="og:description" content="{ogdesc}">
<meta property="og:url" content="{site}/{page}">
<meta property="og:image" content="{site}/{img}">
<meta property="og:image:secure_url" content="{site}/{img}">
<meta property="og:image:type" content="image/jpeg">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta property="og:image:alt" content="{alt}">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{title}">
<meta name="twitter:description" content="{ogdesc}">
<meta name="twitter:image" content="{site}/{img}">
<link rel="canonical" href="{site}/{page}">
<!-- /og -->"""


def patch(path, cfg, page):
    s = path.read_text(encoding="utf-8")

    # 1. title
    s = re.sub(r"<title>.*?</title>", "<title>" + cfg["title"] + "</title>", s, count=1, flags=re.S)

    # 2. description
    desc_tag = '<meta name="description" content="' + cfg["desc"] + '">'
    if re.search(r'<meta name="description"[^>]*>', s):
        s = re.sub(r'<meta name="description"[^>]*>', desc_tag, s, count=1)
    else:
        s = s.replace("</head>", "  " + desc_tag + NL + "</head>", 1)

    # 3. og / twitter block（先删旧的，保证可重跑）
    s = re.sub(r"<!-- og -->.*?<!-- /og -->" + NL + "?", "", s, flags=re.S)
    block = HEAD_BLOCK.format(site=SITE, page=page, title=cfg["title"], ogdesc=cfg["ogdesc"], img=cfg["img"], alt=cfg["alt"])
    s = s.replace("</head>", "  " + block + NL + "</head>", 1)

    # 4. favicon
    s = re.sub(r'<link rel="icon"[^>]*>', '<link rel="icon" href="assets/favicon.svg" type="image/svg+xml">', s, count=1)

    # 5. theme-color
    if "theme-color" not in s:
        s = s.replace("</head>", '  <meta name="theme-color" content="#ffffff">' + NL + "</head>", 1)

    # 6. 懒加载：只在「盒子尺寸确定」且「不在横向轮播里」的图上加
    #    - 横向轮播（.slideshow__track）的图在视口外，Chrome 会跳过加载，而轨道不能横向滚动
    #      => 轮播图必须 eager，否则可能白板（实测 assets/apple/23.jpg 不加载）
    #    - 没有确定宽高的图加载前高度为 0，会造成页面渐进撑高（与原站行为不一致）
    s = re.sub(r'\s*(loading|decoding|fetchpriority)="[^"]*"', "", s)
    state = {"first": True}

    def determinate(tag):
        if re.search(r'\bwidth="\d', tag) and re.search(r'\bheight="\d', tag):
            return True
        st = re.search(r'style="([^"]*)"', tag)
        if st and "width:" in st.group(1) and "height:" in st.group(1):
            return True
        return False

    lines = s.split("\n")
    for li, line in enumerate(lines):
        if "<img" not in line:
            continue
        carousel = "slideshow__track" in line
        def fix_img(m, carousel=carousel, li=li):
            tag = m.group(0)
            if state["first"]:
                state["first"] = False
                return tag.replace("<img", '<img fetchpriority="high" decoding="async"', 1)
            if carousel or not determinate(tag):
                return tag
            return tag.replace("<img", '<img loading="lazy" decoding="async"', 1)
        lines[li] = re.sub(r"<img[^>]*>", fix_img, line)
    s = "\n".join(lines)

    # 7. 首屏图预加载
    if page == "index.html" and 'rel="preload"' not in s:
        s = s.replace("</head>", '  <link rel="preload" as="image" href="assets/1.jpg">' + NL + "</head>", 1)

    path.write_text(s, encoding="utf-8")
    print("  patched " + page)


def main():
    for page, cfg in PAGES.items():
        p = ROOT / page
        if p.exists():
            patch(p, cfg, page)
        else:
            print("  !! missing " + page)


if __name__ == "__main__":
    main()

# 交接说明（给后续接手的 AI / 开发者）

本仓库是作品集站 **https://yixuandu.cargo.site/** 的静态复刻，目标是脱离 Cargo 平台、可独立部署。所有结论都以原站实测为准，不是凭印象重设计。

## 一、项目目标与硬约束

- **忠实复刻**，不要重设计：版式、顺序、文案、图片归属都按原站；改样式是微调，不是换一套设计。
- 文案逐字保留，**包括原站自己的拼写错误**，例如 `boocopies`、标题 `Profilio Yixuan Du`（不要顺手改成 Profilio / copies）。
- 原站是私有站点，需要已登录的浏览器标签才能抓到 DOM；匿名访问会返回 “This site is private.”。
- 原站正文字体 Diatype Variable 是 Cargo 独占授权，**不可用、不可再分发**；已替换为 MiSans（可商用），不要改回 Diatype。
- 素材版权属于作者本人，仅用于这个作品集复刻。

## 二、目录与页面对应

| 仓库文件 | 原站路径 |
| --- | --- |
| `index.html` | `/` 首页 |
| `about.html` | `/about` |
| `the-apple.html` | `/→-1-“the-apple”-` |
| `designing-minnesota.html` | `/→-2-designing-minnesota` |
| `mapping-the-world.html` | `/→-3-mapping-the-world` |
| `it-is-but-it-shouldnt-be.html` | `/→-4-it-is-but-it-shouldn't-be` |
| `beatles-book.html` | `/→-5-beatles-book` |
| `ideal-museum.html` | `/2-the-ideal-museum` |
| `spongelike-museum.html` | `/1-spongelike-museum` |
| `practice-with-blender.html` | `/→-1-practice-with-blender` |

其他文件：`style.css`（首页 + 子页共用）、`script.js`（时钟 / 轮播 / 点图放大）、`build_pages.py`（子页生成器）、`assets/`（首页素材在根目录，子页素材按 slug 分文件夹；字体在 `assets/fonts/`）。

## 三、本地运行

```bash
cd yixuan-du-portfolio
python3 -m http.server 4174
# 打开 http://127.0.0.1:4174/
```

直接双击 `index.html` 也能看，但建议起本地服务，视频和字体缓存更稳。

## 四、实测得到的关键事实（改布局时不要推翻）

- 桌面视口 1425px：左栏 570px（40%，固定、内部滚动），右栏 855px（60%，长滚动）。
- 首页主字号 36.288px、行高 1；描述 18.6624px；小字 15.552px；列表行首 x=102，行距 36.29px。
- 子页右栏内容起点 x=564，宽 846；`build_pages.py` 里的缩放系数 `SCALE = 855/846`。
- 子页每个顶块带 `data-y="<原站 y>"`，页面末尾的内联脚本把块顶对齐到原站坐标，避免换行差异导致整页越走越偏；对齐在 `load`、`document.fonts.ready`、`resize` 和延时回调里各跑一次。
- 图片按原站盒子等比裁切（`object-fit:cover`），不要改成按原始比例自由拉伸。
- 媒体解析方式：DOM 里 `<media-item hash="…">` 的 hash → 调 `https://api.cargo.site/v1/media/<hash>` 拿 `display_name / width / height / file_type`：
  - 图片：`https://freight.cargo.site/w/1600/i/<hash>/<display_name>`
  - 视频：`https://freight.cargo.site/m/<hash>/<display_name>`（mp4/mov/webm）
- 同一位置若同时有占位图和视频，只保留视频（生成器里有去重逻辑）。
- 画廊类型：`MEDIA-ITEM`（整幅单图）、`GALLERY-JUSTIFY`、`GALLERY-GRID`、`GALLERY-SLIDESHOW`（横向滑动）、`GALLERY-COLUMNIZED`（三栏）。
- 视频统一 `autoplay muted loop playsinline controls`；首页 Minnesota 是三图轮播，点左右半区切换，计数 1/3。
- 移动端断点 <900px：左栏取消固定、整页堆叠。

## 五、字体现状

- 自托管 `assets/fonts/misans-latin-regular.woff2`（约 60KB），CSS 字体栈：
  `"MiSans Latin","MiSans","Helvetica Neue",Helvetica,Arial,"PingFang SC",sans-serif`
- MiSans 比原站 Diatype 窄约 8%，未做字形拉伸；子页正文加了 `letter-spacing:-.01em` 让换行位置贴近原站。
- MiSans Latin 自带 ①②③；**❷（U+2777）、☺、✎、↳** 没有字形，回退系统字体；❷ 回退到 PingFang SC 的实心黑圈，与原站一致。

## 六、已知缺口（接手时优先核对）

1. ~~**超长页尾部间距**~~：已在第十一节重建解决——九个子页媒体盒几何与原站实测逐个对齐（误差 <1.5px）。
2. **图标**：笑脸 ☺、铅笔 ✎、箭头 ↳ 是 Unicode 近似，原站是 Cargo 自绘 icon；如需一致，可重绘成内联 SVG。
3. 原站标题拼写 `Profilio Yixuan Du` 保持原样，未改。

## 七、不在仓库里的中间文件（如需重建要重新生成）

- `/tmp/dump/<slug>.json`：抓取到的页面结构化数据，字段：
  `blocks[{y, h, fs, tx}]`、`galleries[{c, y, h}]`、`media[{t, s, x, y, w, h}]`。
- 生成器 `build_pages.py` 依赖这些 JSON；仓库里只放了生成结果（HTML + 素材），没放 JSON 本身。要从原站重新抓时，先按上面的 media hash 流程补回 JSON，再跑 `python3 build_pages.py`。
- 与原站的对比截图、`/tmp/collect.py` 本地回传服务脚本，属于上一台机器的临时文件，未提交。

## 八、线上部署

- 已用 GitHub Pages 从 `main` 分支根目录发布：`https://nomorexuan.github.io/yixuan-du-portfolio/`
- 仓库根目录有 `.nojekyll`，不要删；后续 `git push` 到 main 会自动重新构建。
- 在国内直连 github.io 可能超时，需要代理；这不是站点问题。

---

## 九、2026-12-14 追加：打磨与工具（本次提交）

这一轮**没有动版式**：把原站副本和新版本同时跑起来，逐元素比对 x/y/w/h、页面总高、未加载图片数，
10 页全部一致（唯一差异是联系区跑马灯的 CSS 动画相位，1~6px）。`style.css` / `script.js` 字节未变，
正文文案一字未改，**标题拼写 `Profilio Yixuan Du` 保持原样**。

新增内容：

- `tools/polish_meta.py` — 批量补 title / description / og / twitter / favicon / 懒加载（幂等，可重跑）
- `tools/make_og_cards.py` + `tools/og-card.html` — 生成 1200×630 分享卡 → `assets/og/*.jpg`
- `tools/optimize_assets.py` — 素材瘦身（PNG → JPEG），原图自动备份到仓库外
- `tools/set_site_url.py` — 把 `__SITE__` 占位替换成正式域名
- `tools/verify_fidelity.py` — 保真校验：原站副本 vs 当前版本，逐元素比对几何
- `assets/og/`、`assets/favicon.svg`、`robots.txt`、`sitemap.xml`、`preview/`（各页截图）

两个**必须注意**的坑（已在脚本里处理，手改素材时别踩）：

1. 重编码 JPEG 会丢 EXIF 方向标记。`assets/apple/21.jpeg`、`22.jpeg` 带 `orientation=6`，
   浏览器按标记旋转显示；丢标记后这两张在页面里从 486px 变成 1222px，整页高度 +1153px。
   `optimize_assets.py` 会跳过带方向标记的文件。
2. 横向轮播（`.slideshow__track`）里的图不能加 `loading=lazy`。轨道是 `display:flex` + `overflow:hidden`，
   视口外的图 Chrome 直接跳过加载，而轨道不能横向滚动 → 那一格永远白板（实测 `assets/apple/23.jpg` 不加载）。

另外：`build_pages.py` 重跑会重新下载原站原图（多数是 PNG）。若跑过 `optimize_assets.py`，
需要再跑一次优化并同步 HTML 里的图片路径，否则页面会退回大体积原图。

线上：GitHub Pages `https://nomorexuan.github.io/yixuan-du-portfolio/`（push 到 main 自动重建）。

---

## 十、2026-12-14 追加：项目子页左侧的代表色渐变带（本次提交）

原站每个**项目子页**左边缘都有一条横向渐变带，之前复刻时漏掉了，这次按原站 1:1 还原：

- 原站实现是 Cargo 的 backdrop 层：`.backdrop-contents`（sticky，100vh）里放一个
  `.gradient`（绝对定位铺满视口），计算样式为
  `linear-gradient(270deg, #fff 0%, #fff 0%, #fff 22%, #fff 78%, <代表色> 100%, <代表色> 100%)`。
  `270deg` 朝左，所以 **0% 在右、100% 在左**：左侧 22% 是过渡带，最左边缘是代表色，其余全白。
- 这层是 fixed 的，滚动时不动；且在内容**下面**（移动端正文会压在这条带上）。
- 代表色逐页不同：

  | 页面 | 代表色 |
  | --- | --- |
  | `the-apple.html` | `#DE0000` |
  | `designing-minnesota.html` | `#F8FF3E` |
  | `mapping-the-world.html` | `#BAD9EB` |
  | `it-is-but-it-shouldnt-be.html` | `#FFAA53` |
  | `beatles-book.html` | `#FF5E8D` |
  | `ideal-museum.html` | `#F9FF5E` |
  | `spongelike-museum.html` | `#F8FF3E` |

  首页 / ABOUT / With Blender **原站没有**这条带，不要给它们加。

- 复刻版的做法：`style.css` 里用 `body::before` 做一层 fixed 的负层级渐变层，
  `.nav` 背景改成 transparent 让它透上来；代表色由各子页在 `<body style="--accent:#XXXXXX">` 上给出，
  `build_pages.py` 的 `PAGES` 表最后一个字段也是这个色值（重跑生成器不会丢）。
- 验证方式：原站与复刻版同视口截图，左边缘剖面逐像素一致（x=0/5/60/160/300/340 全部相同）。
---

## 十一、2026-12-14 追加：按原站实测重建九个子页版式（本次提交）

这一轮把**每个子页**的媒体排布按原站实测重建了一遍。之前手工拼的版面有大量错位
（列宽只有 1/3、网格塌成一列、轮播首图不对、正文压在图上等）。

### 生成与校验流水线

| 文件 | 作用 |
| --- | --- |
| `tools/rebuild_pages.py` | **主生成器**：读规格 + 原站 DOM + 原版文案，重新生成九个子页的 `<main>` |
| `tools/verify_geometry.py` | 几何保真校验：逐媒体盒比对 x/y/w/h（容差 1.5px）+ 页面总高 |
| `tools/verify_text.py` | 文案块 y 与原站文本元素对齐校验 |
| `tools/shoot.py` | 逐页截图（桌面 1440 / 移动 390）+ 控制台报错检查 |

规格数据（仓库外，需重新采集时见第七节）：

- `/workspace/work/snapshots/page_spec.json` — **权威规格**：每个媒体的 file/x/y/w/h 与原站 DOM 顺序
- `/workspace/work/snapshots/orig_shots/orig-<slug>.html` — 原站服务端 HTML（决定 gallery 分组与 slot 顺序）
- `/workspace/work/snapshots/original.json` — 原站实测元素表（x/y/w/h/文案），文本被截断到 160 字，
  生成器会用原站 HTML 的完整文案补全
- `/workspace/work/snapshots/pristine/<slug>.html` — 重建前的复刻页面，作为**文案来源**（文案逐字不动）

跑法：

```bash
cd /workspace/work/portfolio
python3 tools/rebuild_pages.py            # 重建九页
python3 -m http.server 4174 &            # 起本地服务
python3 tools/verify_geometry.py 4174     # 期望：总问题数 0
python3 tools/verify_text.py 4174
```

### 这一轮摸清的原站排版规则（别再推翻）

1. **media-item 的实测盒高含下方说明文字**：原站 `<media-item>` 里图片和 figcaption 在同一个盒子里，
   间距 7.8px。测到的盒高 = 媒体高 + 7.8 + 说明文字高；媒体自身高度要减掉这段，
   否则正文会压在图上（The Apple 首图就是这个问题）。
2. **轮播是无限循环轨道**：末尾若干张会被排到首张之前。实测 x 落在右栏左边界的那些就是「排在前面」的，
   复刻版用 `data-start` 记录张数并整体左移（Mapping / It is 各 3 张，Ideal 2 张，The Apple 后段 1 张）。
3. **带 `transition-type="scrub"` 的轮播是叠放式**：所有幻灯在同一位置，用 `data-mode="stacked"` + 透明度切换。
4. **justify 画廊**：同一行等高，整行宽和 + gap 正好铺满右栏；行与行之间由行高差决定。
5. **columnized / 独立 media-item**：原站是「最短列优先」的砌石，列宽可不等；
   独立 media-item 连成一段时按 x 分列（列内等宽才算砌石，否则按行）。
6. **grid 画廊**：固定列数 + 固定 gutter，按行排。
7. **原站 page-content 的上下 padding 是 0**，所以复刻版 `.feed--page` 也设 `padding-bottom:0`
   （此前多出的 80px 底边距会让每页都偏高）。
8. **对齐脚本改用带符号 margin**：原来只会把块往下顶，块本身比原站高时就拉不回来；
   现在 margin-top 可为负，块顶能精确落到 `data-y`。
9. **窄屏要能换行**：桌面 `.row__line` 是 `flex-wrap:nowrap`（否则整行宽度会溢出），
   <900px 断点必须回到 `wrap`；旧版在 768/1440 下都有横向溢出，本轮一并修掉。

### 本轮结果

- 九个子页媒体盒几何：**0 处不符**（复刻版 vs 原站实测，容差 1.5px）
- 页面总高：the-apple / designing-minnesota / spongelike / about **完全一致**；
  其余五页差 20~130px，是原站 bodycopy 末尾的 `<br>` 空行留下的尾部留白，内容位置不受影响。
- 文案块 y：除 Designing Minnesota 标题行（同行的两种字号元素导致校验器误报）外全部对齐。
- 文案一字未改，含原站拼写 `Profilio Yixuan Du`；新增的 `mp4_*` / `fix_*` 素材来自原站 freight 实发版本。

## 十二、2026-12-14 追加：文案块保真校验 + 行内元素还原（本次提交）

### 为什么重写文案校验器

原来的 `tools/verify_text.py` 是「一条原站实测元素 ↔ 一个复刻文案块」硬对齐，
结果两边都是假象：mapping 页报 1 处「错位」，实际文案位置是对的。
根因有三个，都记在这里，别再踩：

1. **原站的行内元素是单独一条实测记录**。`<i>Reader</i>`、`<i>Sichuan Fine Arts Institute</i>`
   这种原站实测里单独成条，复刻版已经把它并回上一段，
   于是「Reader」这个短词会抢走下一段的匹配，dy 报出几百像素的假错位。
2. **原站实测文本被截断到 160 字符**，末尾常切出半个词（`uploade`、`on`、`althou`），
   严格词频包含会直接判负。
3. **行内元素把父段落的文字切开了**：原站直接文本是 `...which called .`，
   复刻版是 `...which called Reader.`，两者词序不同、词数不同，不能按连续子串匹配。

现在的做法：

- 先把原站实测元素**分组成「原站块」**：行内元素（`i/em/b/span/a/...`，且 class 不含 `caption`）
  并入垂直范围包含它的宿主块；跑马灯（`marquee`）一律排除（class 可能为空，要连 tag 一起判）。
- 再用**动态规划**把原站块序列切成若干连续段，一段对应一个复刻块：
  段内词频必须被复刻块覆盖（只宽容最后一个截断残词），
  且段不能只占复刻块 12% 以下（否则短块会被长块抢走）；
  DP 的目标是**最小化总纵向误差**，所以「两个原站块合并成一个复刻块」会自动被选出来。
- 九个子页现在**文案块 dy 全部为 0**（容差 2px）。
- 校验器做过负对照：故意把一个块的 `data-y` 改 40px → 精确报 `dy=40.0`；
  故意删掉一个文案块 → 报「无法对齐」。不是假绿。

### 行内元素还原的三个坑（这轮修掉了）

1. **合并时必须补空格**。原站直接文本 `...which called .` 说明空格在被行内元素替换掉的那个位置，
   复刻版拼回去时漏了空格，渲染成 `calledReader.`。
2. **句末标点在行内标签之外**。原站是 `<i>Reader</i>.`，不是 `<i>Reader.</i>`。
3. **原站的斜体要还原**。about 页 `Sichuan Fine Arts Institute` / `Glasgow School of Art`
   原站是 `<i>`，复刻版做成了纯文本。`rebuild_pages.py` 现在会按原站实测把这些文字包回 `<i>`，
   **且只处理落在本块纵向范围内、且在右栏的行内元素**——否则 mapping 的 caption 里
   恰好有个普通词 "reader"，会被误包成斜体。

### 另一个坑：只含标点的独立段落

原站句末标点紧跟上一句同一行（`...Glasgow School of Art.`），
复刻版却把那个句点单独放了一个 `<p>`，渲染会多出一行。
`merge_punct_paragraphs()` 会把只含标点的 `<p>` 并回上一段（全站只有 about 一处）。

### 已知未复刻：原站的 `text-icon` 装饰图标

原站在 about 页标题旁（x=737, y=-5.5, 43.5×43.5）有一个粗笔画弯箭头图标，
左栏 ABOUT 旁每页都有一个对话气泡图标（x=0, y=689.6, 43.5×43.5）。
这些是 **Cargo 平台专有的图标字形**，服务端 HTML 里没有内容、无头浏览器里也画不出来，
用 Unicode 近似字符（`↵`/`⏎`/…）笔画粗细和形状都对不上。
**本轮刻意没做**——与其放个半像的图标，不如保持现状；如需还原，只能照着原站截图手工描 SVG 路径。

### 本轮数据

- it-is 页原站文本实测数据单独存 `snapshots/orig_it-is-but-it-shouldnt-be.json`（在仓库外），
  `original.json` 保持还原版不动；`rebuild_pages.py` / `verify_text.py` 都读它。
- `tools/cargo_login_snap.py` 修了三处：token 在 `jdata` 里、导航链接缺前导斜杠、token 不落盘
  （单 token 进不去，必须走邮箱密码登录 + CDP `Network.setCookies`，cookie 名带冒号）。

## 十三、2026-12-15 追加：还原原站的趣味交互（本次提交）

原站的"趣味"其实只有两处 Cargo 组件效果，用户在复刻版里没找到，本轮补上。
排查方法写在 `tools/cargo_probe_*.py`（登录原站 → 穿 shadow DOM 采样 → 抓轨迹）。

### 1. eye-roll（the-apple，4 张图）

原站 `the-apple` 有 4 个 `media-item` 带 `uses="eye-roll"`，
对应复刻版的 `assets/apple/03.png / 06.png / 08.png / 10.png`
（原站素材 `H1696678… / G1696678… / J1696678… / H1696678…`，
与复刻版同名素材**像素完全一致**，平均像素差 0.00）。

#### 机制：eye-roll = **指针跟随旋转**（上一版理解错了，本节已更正）

直接读 Cargo 前端 bundle 拿实现，**这是最快的路子，别再靠猜**：

- bundle 地址在原站 HTML 里：`https://build.cargo.site/frontend/<hash>/index.js`
  （本项目当时是 `22eabf`，在 orig-*.html 里搜 build.cargo.site 就能取到）。
- 在 index.js 里搜 `eye-roll` → 命中 `usesKeys={…,"eye-roll":_O,…}`，
  `_O` 就是实现类，核心逻辑：

```js
np = new Map;                       // baseNode -> 组件实例
SO = t => {                          // window 的 pointermove 处理器
  np.forEach((o, s) => {
    o.locateEyeball();               // 120ms 防抖地更新 rect
    let {rect: l} = o.state;
    if (o.props['roll-independently'] === true) {   // 默认值就是 true
      let c = Math.atan2(t.clientY - (l.top + l.height*.5),
                          t.clientX - (l.left  + l.width*.5)) * (180/Math.PI) + 90;
      o.setState({eyeRotation: c});
    }
    // roll-independently=false 时才改用所有元素的平均中心
  });
};
// 渲染时写进 CSS 变量：--rotate-transform: rotate(<eyeRotation>deg)
// host 的 transform: var(--base-translate) var(--rotate-transform)
// transform-origin: center center
```

即：**每个元素独立按自己的中心算**「指向指针」的角度，公式 =
`atan2(指针Y - 中心Y, 指针X - 中心X) * 180/π + 90`（+90 是因为素材默认朝上）。

实测逐点吻合（`tools/cargo_probe_eyefollow.py`）：

| 指针 | 原站 rotate | 公式值 |
|------|------------|--------|
| 元素正右方 | 90.0 | 90.0 |
| 元素正下方 | 180.0 | 180.0 |
| 元素正左方 | -90.0 | -90.0 |
| 元素中心 | 90.0 | 90.0 |
| (200,200)，元素中心 (804,108) | 261.4 | 261.4 |

**旋转发生在 media-item 整盒（host）上，不是图片自己转**；
原站那 4 张图没有 figcaption，盒 = 图，所以复刻版把 `rotate` 挂内部 img 上等价。

#### 复刻实现

- `.er` 外壳不带 transform（几何校验量的就是它，必须稳定），
  内部 img 用**独立 transform 属性**：`rotate: var(--er-rot, 0deg)` 跟手即时旋转，
  `translate: 0 calc((1 - var(--er,0)) * 40px)` 管显现。
  拆成两个属性是因为显现有缓动、旋转不能有缓动（否则手指会拖影）。
- `script.js` 的 `eyeRoll()` 监听 `window` 的 `pointermove`，按上面的公式写 `--er-rot`。
- 原来外壳的 `overflow:hidden` 去掉了：原站不裁剪，旋转后图角本来就该露在盒外。

#### 入场显现（是 Cargo media-item 的通用行为，不是 eye-roll 的一部分）

上一版把「滚动显现」当成 eye-roll 的效果，**其实是 media-item 的通用入场动画**：
实测原站普通 media-item（无 eye-roll）与 eye-roll 项的
`figure` 位移 / `sizing-frame` 透明度**完全同值**。

而且它是**时间驱动**、不是滚动进度驱动（原地不动等 2.6s，进度自己走完）：

- 触发：元素顶进入视口底下方约 40px（实测 37.27px 未触发、41.27px 已触发）
- 时长 ≈ 840ms，缓动 ≈ `cubic-bezier(.4, .1, .4, .9)`
  （对实测曲线做网格拟合，RMSE 0.0077）
- 表现：内部 figure 由下方 40px 滑入 + 淡入（opacity 0→1）

复刻版用 CSS transition 实现：`--er` 由 0 切到 1，
`transition: translate 840ms cubic-bezier(.4,.1,.4,.9), opacity 840ms …`。

**（下面这条已过时：显现已推广到全站所有媒体，见下一节。）**
（其余图是静态的）。是否全站补上等用户定夺 —— 属于全站视觉改动。

#### 入场显现：已推广到全站所有媒体（2026-12-15 追加）

上一版只给 the-apple 那 4 张 eye-roll 图做了显现；实测原站发现这个显现是
Cargo **media-item 的通用行为**（普通 media-item 与 eye-roll 项数值完全相同），
所以复刻版给全部媒体都补上了。

**实现要点**：

- 显现的位移/淡入**直接加在媒体元素上**（`.mv`），不套壳。
  套壳会破坏 flex item 的 `min-width:auto`：轮播（gallery-slideshow）里那排图
  原本靠「不能收缩到固有宽度以下」才排成原站那样（ideal-museum 的 6 张图各 864px），
  套壳后会被压缩成一排 144px 小图 —— 几何校验直接报 40 处不符。
- 旋转用独立 transform 属性 `rotate`（跟手、不能有缓动），
  显现用 `translate` + `opacity`（840ms 缓动），两者互不干扰。
- 触发判定用**布局位置**（rect.top 减去当前 translate），否则会晚 40px 才触发。
- 图注：原站的说明文字在 media-item 内部（`figcaption slot="caption"`，
  the-apple 1 处、mapping 2 处、it-is 1 处），随媒体一起滑入，但**本身不淡入**
  （原站 opacity 挂 sizing-frame 上）。复刻版用 `data-cap` 把媒体与图注块关联，
  触发时一起动。图注反查规则：规格里媒体的盒高已扣掉图注段，
  所以图注的 y 正好 = 媒体底 + CAPTION_GAP（7.8px）。
- 几何校验比较的是**稳定态**：测量前先把 `--mv` 置 1、`--er-rot` 置 0，
  否则显现中的位移会污染坐标。页高同理（原站量的是稳定态）。

**已知差异**：原站未显现的媒体会在页面底部多撑出 40px（figure 滑出外框），
复刻版也一样 —— 页面加载瞬间的滚动高度比稳定态多 40px，显现完就恢复。
#### 踩过的坑

- 别用「滚动进度」解释显现：之前按 10px 步进采样拟合出「43px 起、63px 走完」，
  其实是采样间隔（120ms）刚好接近动画时长，采样点跟着动画时间走，才拟合成位置相关。
  **采样间隔必须远小于动画时长**，否则会把时间动画误判成滚动映射。
- 指针移到视口外（如 y = -128）时浏览器不派发 pointermove，
  角度会停在上一帧 —— 原站同样如此，不是复刻版的 bug。
- 页面加载时浏览器可能补发一次 (0,0) 的 pointermove，
  于是元素一加载就指向左上角；真实浏览器里就是用户光标位置，原站同理。
- `getBoundingClientRect()` 量的是**变换后**的盒子：外壳一旦自己带 rotate，
  显现进度就会被旋转后的 AABB 带偏 → 所以旋转放内部 img、外壳保持干净。

#### 排查工具

- `tools/cargo_probe_eyefollow.py`：原站指针跟随旋转逐点对照（角度公式验证）
- `tools/cargo_probe_eyesroll.py`：原站滚动位置 × figure/sizing-frame 状态
- `tools/cargo_probe_reveal3.py`：原站显现动画的时间曲线（70ms 步进）
- `tools/probe_local_eye.py` / `probe_local_reveal.py`：复刻版本地对照
### 2. flying-object（designing-minnesota）—— 已按用户要求移除

原站该页确实有一个 `position:fixed; z-index:9999` 的飞行层，一张 A4 印刷图
从视口左外侧斜飞过屏幕、边飞边自转（spinner 34s 一圈），四条路径轮流飞、间隔 4.26s。
但用户看后明确要求**去掉**，本轮已从复刻版彻底移除：
`style.css` 的 `.flying` 规则与 fly1~fly4 / spin 关键帧、`designing-minnesota.html` 的飞行层、
`tools/rebuild_pages.py` 的生成逻辑，以及素材 `assets/flying/flying.jpg`。
重建页面不会再把它带回来（`grep -o flying | wc -l` = 0）。

### 3. 顺带确认的

- 原站**没有**数字时钟，复刻版 index 的时钟是当初自己加的，属于加分项，保留。
- 原站除跑马灯、图片点击放大外，**没有别的 hover 效果**（实测 hover 前后 computed style 全等）。
- 原站主样式表里那一大堆 `scrollAnimation*` / `scrollTransition*` keyframes
  是 Cargo 平台的预设库，**用户一个都没用**（滚动全页采样，命中 0）。
- `text-icon`（about 标题旁的弯箭头、左栏对话气泡）是 Cargo 专有图标字形，**仍未还原**（见第十二节）。

### 素材下载（踩过的坑）

`https://freight.cargo.site/w/1600/i/<hash>/<display_name>` **用 curl 直连完全正常**
（200 / image/jpeg），但用 Playwright 的 `ctx.request.get()` 会 **403**
（带着登录 cookie 反而触发风控）。别用带 cookie 的请求去拿 CDN 文件。
`display_name` 从 `https://api.cargo.site/v1/media/<hash>` 拿（要登录）。

## 十四、2026-12-16 追加：窄屏版式对齐原站 + ② Screen Prints 排版调整（本次提交）

### 1. 用户报的问题

「ideal-museum.html 这个空白太大了」—— ② Screen Prints 段下方空出一大片。
用户要求：「把两个横版的图片换一下排版直接上下排布变成一列，竖版的还是两列」。

### 2. 根因（实测得出，不是猜的）

复刻版把每个顶层块的 y 钉死在 1440 实测的绝对值（`data-y`）上，
而图片是按 % 跟着视口缩放的。窄屏下图片变矮、被钉住的文字块不动，
两者之间就漏出空白。实测空白随视口宽度线性增长：
1440 → 34px，1280 → 177px，1130 → 310px，1000 → 426px。

原站对照实测（登录 cargo.site 后量）：

- 1440 宽：② Screen Prints 标题底 3705.4 → 两列媒体 3739.1（间距 33.7）；
  左列 22@3739 → 25@3996 → 27@4766（列内间距都是 13）
- 1130 宽：标题底 ~3346 → 两列媒体 3379（间距仍是 33）；
  左列 22@3379 → 25@3583 → 27@4188（列内间距仍是 13）

**两个宽度下间距完全一样 → 原站是自然流排，不是钉死的。**

### 3. 改动一：竖向节奏改成常量间距流动（`tools/flow_rhythm.py`）

`margin_i = y_i - (y_{i-1} + h_{i-1})`（h 用 1440 实测块高），
累加可精确还原 1440 的每个 y，所以 1440 逐像素不变，
其它宽度下像原站一样自然流排。间距落在每个块的 `data-gap` 属性，
页内脚本改成按 `data-gap` 设 margin-top（不再是吸到绝对 y）。

**只能用在这几页**：about / beatles-book / ideal-museum-reader / ideal-museum /
practice-with-blender / the-apple。

mapping-the-world / it-is-but-it-shouldnt-be / spongelike-museum / designing-minnesota
**不能改**：它们用「文字块 min-height 预留空间 + 媒体压上来」模拟 Cargo 的
「图注压在图上」结构（mapping 的文字块 min-height:2924.6px，负间距 -2868px），
改成流动会破坏这个结构。`tools/flow_rhythm.py` 会自动检测负间距并跳过这类页。

### 4. 改动二：桌面字号改为固定值（对齐原站）

实测原站的 computed font-size 在 1000 / 1130 / 1440 三个宽度下**都是 36.288px**
（t34 33.696px、cap 15.552px），根本不随视口缩放，变的只有栏宽；
段落块高只因换行增加（75→93、145→181）。
复刻版原来写的是 `clamp(32px, 2.55vw, 36.29px)`，窄屏下缩到 32px → 版式比原站矮一截。
`style.css` 加了 `body.fs-fixed{--fs:36.29px}`（移动断点仍走 8.27vw），
本轮先只在 ideal-museum.html 上启用。

效果：1130 宽下该段与原站的偏差从 -201px 缩到 **-17px**，整页 4560 vs 原站 4614。
文本块的 min-height 同时从 px 改成 em（`tools/em_minheight.py`），让它随字号缩放。

### 5. 改动三：② Screen Prints 排版（按用户要求）

两张横版图 27/26 从「左右各一列」改成「上下排成一列」，竖版 25/24 保持两列。
给了四个方案：A 接左列 / B 接右列 / C 居中单独一列 / D 竖排并占满整栏；
**当前落地的是 D**。D 方案下 27/26 各占满 864px 整栏，
段高从 1308.9 变成 2097.8px，下方 caption 随之下移 789.1px。

**这是有意偏离原站**，所以给两个校验器加了白名单（只报告、不计错）：

- `tools/verify_geometry.py` 的 `MEDIA_EXCEPTIONS`：ideal-museum 的 22~27.jpg
- `tools/verify_text.py` 的 `Y_EXCEPTIONS`：ideal-museum 的 caption 允许整体下移 789.1px

### 6. 结果

- 1440 宽：几何校验 0 问题、文本校验 0 问题（6 张图与 caption 记为「有意改动」）
- 1130 宽：媒体段底 → caption 顶 = 33.7px（同原站的常量间距），空白消失

### 7. 还欠着的事（下一轮可以接着做）

- 全站字号固定 + 其余安全页转流动（the-apple / beatles-book / about / ideal-museum-reader / blender）
- 四张重叠页（mapping / itis / spongelike / minnesota）的预留高度要改成随宽度缩放，
  否则全局固定字号后它们在窄屏会压字

## 十五、2026-12-16 追加：把「钉死 y」的节奏在安全页上全站改掉（本次提交）

用户又报：ideal-museum-reader.html「图片之间的空隙太大了」。
和 ② Screen Prints 那一轮同一个根因：这页还用着「每个块钉死在 1440 实测绝对 y」
的旧节奏，图按 % 缩、行位置不动，中间就漏出空白。

实测（1165 宽，相邻块间距；1440 的设计值是 13px）：

- ideal-museum-reader：13 处大空隙，最大 189px
- the-apple：13 处，最大 307px
- beatles-book：7 处，最大 294px
- it-is / mapping / spongelike / minnesota：同样有（但这 4 页不能直接改，见下）

改法（复用第十四节的 tools/flow_rhythm.py + em_minheight.py）：

- ideal-museum-reader / the-apple / beatles-book / about / practice-with-blender
  五页转成常量间距流动，并启用 body.fs-fixed（桌面固定字号，与原站一致）。
- 1440 宽逐像素不变（几何校验 0、文案校验 0）。
- 1165 宽下大空隙消失：reader 13 处 → 4 处（全是 44px 的设计间距）、
  the-apple 13 处 → 6 处（剩下的是原站本来就有的大间距）、beatles-book 7 处 → 0 处。

**mapping-the-world / it-is-but-it-shouldnt-be / spongelike-museum / designing-minnesota
这 4 页还不能改**：它们用「文字块 min-height 预留空间 + 媒体压上来」模拟 Cargo 的
「图注压在图上」（spongelike 的文字块 min-height:729.7px，第一张图压在它里面）。
要把媒体移进那个块里、让预留高度随宽度缩放，才能改 —— 单独一轮做。
这 4 页目前仍保留 clamp 字号（不启用 fs-fixed），否则文字在窄屏撑大会压到媒体。

## 十六、2026-12-16 追加：Reader 页照片顺序调整（本次提交）

用户要求把 reader1-07.jpg 与 reader1-08.jpg（两张黄色封面主图）移到图片序列的第 2、3 位。
调整后的完整顺序：01 → 07 | 08 → 02 | 03 → 04 | 05 → 06。

行结构随顺序重新分组（按横竖排配对）：

- 第 1 行：01（横版 100%）
- 第 2 行：07 | 08（竖版双列 49.2477%）← 移上来的两张
- 第 3 行：02 | 03（竖版双列）
- 第 4 行：04 | 05（竖 23.6576% + 横 74.8403%，两图等高 363.6px、底边对齐）
- 第 5 行：06（横版 100%）

顺带修掉一个老错：原第 4 行那张 05 的 aspect-ratio 写成了 2560/1486（06 的比例），
图片被裁掉 3%；新行里 05 用的是正确的 2560/1439。
data-y 参考坐标已按 1440 实测回写。

## 十七、2026-12-16 追加：修掉照片重排时带进来的脏标记（本次提交）

用户反馈「图片之间出现了一些 > 符号」。排查：是我上一轮改照片顺序时脚本拼错，
两个 bug（都只影响 ideal-museum-reader.html）：

1. **img 标签多拼了一个 `>`**：`<img ... decoding="async">>`。多出来的 `>` 成了文本节点，
   以正文字号（36px）显示在图片之间。共 7 处（16 张图里我重写的那 7 张）。
2. **data-y 属性写重**：回写 1440 参考坐标时正则替换写成了 `data-y="data-y="855.8""`。
   布局靠 data-gap 所以没塌，但参考坐标失效。20 个块都中招。

修法：`decoding="async">><` → `decoding="async">`，`data-y="data-y="X""` → `data-y="X"`。

另加 `tools/verify_markup.py`：全站标记体检（正文里不能有游离的 `>`、不能有重复属性、
img 标签只能有一个结尾 `>` 且引号成对、data-gap 不能混用、data-y 必须可解析）。
这次两个 bug 就是它抓出来的，现在 10 页全过。

## 十八、2026-12-17 追加：② Screen Prints 顶行两张横图也改成竖排整栏（本次提交）

用户要求：「这两张图片我也想用这种方式排布」—— 指 ② Screen Prints 顶行的
22.jpg（三张海报铺在桌上那张）和 23.jpg（黄色海报实拍）。

改法：把这两张从左右两列里抽出来，单独一个 `display:flex;flex-direction:column`
的容器竖排，各占满 864px 整栏；竖版 25.jpg / 24.jpg 保持左右两列不动。

改后的 ② 段顺序（1440 实测）：

- 22.jpg  x576  y3739  864x495
- 23.jpg  x576  y4247  864x486   （与 22 间距 13px）
- 25.jpg  x576  y4746  426x757   两列，间距 13px，位置与原站一致
- 24.jpg  x1015 y4746  425x757
- 27.jpg  x576  y5516  864x572
- 26.jpg  x576  y6101  864x486

段高 2097.8 → 2847.5px，下方 caption「The most “non-architecture”…」随之下移
789.1 + 749.3 = 1538.4px（原站 y=5081.7 → 现在 6620.1）。

白名单更新（有意偏离原站，只报告不计错）：

- tools/verify_geometry.py 的 MEDIA_EXCEPTIONS：ideal-museum 的 22~27.jpg（本来就在）
- tools/verify_text.py 的 Y_EXCEPTIONS：caption 偏移 789.1 → 1538.4

校验：1440 宽几何 0 问题 / 文案 0 问题 / 标记 0 问题；1130 宽媒体段底 → caption 顶
仍是 33.7px 常量间距。回退 = git revert 本次提交。

### 坑：给这个站截图必须先滚完整页

`.mv` 媒体有入场显现动画（没进过视口的图 opacity=0）。只滚到局部就截，拍出来是空白。
上一轮我发的那两张图就是这么废的，还害我一度误判成「动画中途状态」。
正确做法：整页滚一遍（步长 700px，每步 150ms）→ 等 1.8s → 滚回顶部 → 等 1.2s → 再截。

## 十九、2026-12-20 追加：about 页加右侧 CV 侧边栏（本次提交）

用户要求：参考 https://8886592.cargo.site/（Cargo「~Graphic F947」模板）的右侧栏，
在 about 页做一个侧边栏，把简历的工作经历 / 获奖经历写上去，两边能一起滑动。

版式按参考站实测抄：右栏宽 480/1440、正文 11.664px、标签列 227 : 内容列 240、
栏目之间一条 1px 细横线。

实现：

- about.html 包一层 `.about-wrap`（flex），左边原 `<main class="feed feed--page">`，
  右边新加 `<aside class="cv">`；`.cv` 里每栏 = `.cv__sec`（grid: 88px 标签 + 1fr 内容），
  顶部一条 1px rgba(0,0,0,.22) 横线。
- 侧边栏 `position:sticky; top:0; max-height:100vh; overflow-y:auto` → 吸顶跟随，
  内容超高时侧边栏内部可滚。
- 宽度 `clamp(260px, 34%, 330px)`：1440 下实测 294px。
- **窄于 1180px 时侧边栏整体落到正文下方**（`.about-wrap` 变 block），
  正文栏保持原站宽度（1130 下仍是 678px），不让正文被挤成窄条。
- 栏目：Education / Employment / Awards / Contact。
  Education 的学校名与「Graduated / Currently studying」照 about 页原有文案抄，
  没编年份和学位；Employment / Awards 先留空位，等简历内容。

有意偏离原站，已记账：

- tools/verify_geometry.py 的 MEDIA_EXCEPTIONS：about 的 01.jpg
  （正文栏 864 → 538，照片 864x734 → 538x457，y 411 → 532）
- tools/verify_text.py 的 Y_EXCEPTIONS：about 的 'Visual/Graphic designer' 偏移 24.6px
  （第二段多折一行，后面整块下移）

校验：1440 宽几何 0 问题 / 文案 0 问题 / 标记 0 问题。

### 坑：本地 portfolio 副本里有一批没推的手机端重排

`/workspace/work/portfolio` 下有 `mobile.js` / `mobile-spec.js`（Dec 18 18:05 建的，
另一个会话做的）和 style.css 里对应的 @media 规则，**从没提交、没推、没被人看过**。
本次提交只从 upstream 原版重做侧边栏改动，**没有把这批东西带进去**。
要推手机端那套得单独评审 + 单独一个 commit。

## 二十、2026-12-20 追加：about 侧边栏排版与全站统一（本次提交）

用户要求：「统一一下字体，字号不用统一但是大一点，字重统一」。

改的是第十九节那套侧边栏的排版：

- **字体**：显式用 MiSans Latin + MiSans，中文按 MiSans → PingFang SC → Microsoft YaHei
  → Noto Sans SC 依次回退。简历内容是中文，不写清楚回退链会落到随机系统字体，
  跟英文对不上（原来侧边栏直接继承 body 的栈）。
- **字号**：11.664px → `calc(var(--fs) * 0.441)`，即全站最小字号 `.cap` 那一档
  （桌面 16px / 移动 14.2px）。次级信息 `.cv__meta` 用 .93em。
- **字重**：全部 400。并且**去掉次级信息的灰色**（原来 rgba(0,0,0,.5)）——
  颜色一浅看着就像另一个字重，现在层级只靠字号和位置表达。
- **行高 1.38 / 字距 -0.01em**：跟 `.feed--page` 与 `.cap` 对齐。
- 侧边栏宽度随之从 294px 加到 328px（clamp(300px, 38%, 380px)），正文栏 538 → 504px。

记账同步更新：

- tools/verify_geometry.py 的 MEDIA_EXCEPTIONS（about 的 01.jpg）：照片 864x734 → 504x428，
  y 411 → 569
- tools/verify_text.py 的 Y_EXCEPTIONS（about 的 'Visual/Graphic designer'）：
  偏移 24.6 → 60.9px（正文栏收窄后第二段多折一行）

校验：1440 宽几何 0 问题 / 文案 0 问题 / 标记 0 问题。

## 二十一、2026-12-21 追加：正式部署到 Cloudflare Pages + 接上 GitHub 自动部署

用户要把作品集发到 Cloudflare Pages。

### 部署产物

- 项目 `yixuan-du-portfolio` → **https://yixuan-du-portfolio.pages.dev**
- 账号 Dyx200146@gmail.com's Account（Account ID 640343f84c9926f3c5b0bd7cd204c161）
- Cloudflare Pages 会把 `.html` **308 跳到无扩展名**（about.html → /about），
  比对线上内容要带 `curl -L`，分享链接直接用无扩展名那种。
- 部署产物目录 `/workspace/work/cf-deploy`（只放站点文件）。
  wrangler 装在 **/workspace/work/wrangler**（npm i wrangler --prefix），
  因为全局 npm 目录会被沙箱重置掉，命令要用绝对路径
  `/workspace/work/wrangler/node_modules/.bin/wrangler`。

### 接 GitHub 自动部署（关键坑）

1. `wrangler pages deploy` 建出来的是 **Direct Upload 型**项目：**没有 source、没法接 Git**。
   API 会直接回：`You cannot update the 'source' object in a Direct Uploads project.`
2. 正确做法是删掉 Direct Upload 型项目，用同名 + `source.type=github` 重建 ——
   `POST /accounts/{id}/pages/projects` 带 source.github 配置即可（前提是 Cloudflare 的
   GitHub App 已经装到那个仓库上；用户用 GitHub 登录 Cloudflare 时就带上了）。
   同名重建后 **pages.dev 子域名立刻就回来了**，不用等。
3. 建完不会自动构建，要手动触发一次：
   `POST /accounts/{id}/pages/projects/{name}/deployments` 带
   `deployment_trigger.type=github` + commit_hash。
4. 之后 **push 到 main 会自动触发构建**（部署历史里 trigger 显示 `github:push`）——已实测。

### 主域名切换

页面里的 canonical / og:url / og:image:secure_url / sitemap.xml / robots.txt
原来写死 `https://nomorexuan.github.io/yixuan-du-portfolio`，66 处全部换成
`https://yixuan-du-portfolio.pages.dev`。GitHub Pages 那份仍然可访问（内容一样）。

### .assetsignore 的坑

仓库根目录加了 `.assetsignore`（排除 tools/ preview/ HANDOFF.md README.md 等）。
**实测：Cloudflare 的 Git 构建不吃 .assetsignore**（只有 Direct Upload 认），
所以这些文件目前仍会被发布 —— 与 GitHub Pages 现在的行为一致。
想让发布内容更干净，只能改用「构建命令 + 输出目录 public/」把站点文件挑出来，
但那会引入构建步骤，暂时没做。

## 二十二、2026-12-21 追加：手机端按原站实测重排 + 主域名切到 yixuandu.com

### 手机端（本次提交）

新增 `mobile.js` + `mobile-spec.js`，`style.css` 里换成新的手机端规则块。

- **只在 `max-width:899px` 生效**：JS 只往元素上写 CSS 自定义属性（`--mg/--mw/--mh/--mx/--my/--mar/--mml/--mmt/--mbar/--cmmt/--cmml`）
  和一个 class（`is-mabs`），**从不改行内样式**；真正的 width/height/margin/aspect-ratio/position
  全部由 `style.css` 里 `@media (max-width:899px)` 的规则消费。视口回到桌面宽度时桌面零影响。
- **规格来自原站 390 宽实测**（登录 cargo 原站后逐块量出来的盒位置/尺寸/比例），不是拍脑袋定的。
- **纵向用「锚点」还原**：规格里每个块带 `a/t`（块顶对齐原站某个 y）或 `a/b`（块底对齐原站某个块底，
  用于原站 media-item 里包着的图注）。运行时按顺序排：目标位置放得下就精确对齐，放不下（复刻版文字比原站高）
  就顺延；顺延只影响这一块，后面的块仍各自对齐原站，所以偏差不会一路累积。
- **桌面保真校验保持 0 问题**（`python3 tools/verify_geometry.py <port>` / `tools/verify_text.py <port>`）。
- 已知差异：MiSans 比原站 Diatype 宽，同样字号下文字多折 1–2 行，
  it-is-but-it-shouldnt-be / designing-minnesota / beatles-book 三页首图比原站低 25~72px，后续图片仍对齐原站。
  ideal-museum 的 ② Screen Prints 按桌面端已批准的 D 方案，手机端不套原站盒。

### 主域名

- 正式地址 **https://yixuandu.com**（域名在 Cloudflare Registrar）。
- 托管仍是 Cloudflare Pages 项目 `yixuan-du-portfolio`，push 到 GitHub main 自动构建。
- **踩坑：通过 Pages API 加自定义域名不会自动建 DNS 记录**
  （`POST /accounts/{id}/pages/projects/{name}/domains` 加完状态卡在 `pending`，
  `verification_data.error_message` = "CNAME record not set"）。官方文档写明只有控制台添加、
  且 zone 在 Cloudflare 时才自动建。要手动补一条：`CNAME @ → yixuan-du-portfolio.pages.dev`（已代理）。
- **www 域名**：`www.yixuandu.com` 作为第二个自定义域名挂上，同样手动补 CNAME，现在能正常访问同一份内容。
  注意 **Pages 的 `_redirects` 不支持跨主机名跳转**（官方明确：source 只能是路径，不能是主机名或绝对 URL），
  所以没用它做 www→主域名。想强制 301 要用 Cloudflare 的「单条重定向规则」
  （控制台 Rules → Redirect Rules：源 `https://www.yixuandu.com/*`，目标 `https://yixuandu.com/${1}`，状态 301）。
  暂时不做也能用：www 与主域名内容一致，且各页 canonical 都指向 `https://yixuandu.com`，不会被当成重复内容。
- canonical / og:url / og:image:secure_url / sitemap.xml / robots.txt 现在指向 `https://yixuandu.com`。

### 文案

- 标题由原站的 `Profilio Yixuan Du` 改成 `Portfolio Yixuan Du`（11 个页面的 title / og / twitter 共 44 处）。
  这是**唯一一处主动偏离原站文案**的地方，经用户 2026-12-21 确认；其余文案仍逐字保留原站，
  包括 `boocopies` 这类原站自己的拼写错误。

## 二十三、2026-12-22 追加：字体子集化并内联，修掉首屏「先粗后细」

### 现象

每次打开页面，文字先用替代字体（Helvetica/Arial）渲染一遍——明显比 MiSans 更粗、也更宽，
字体加载完才换成 MiSans Latin（变细、字形也变），看着像「闪了一下」。

### 原因

- `@font-face` 只声明了 `assets/fonts/misans-latin-regular.woff2`（61KB），页面没有 preload 字体。
  浏览器要等 `style.css` 解析完才知道要加载字体，这段时间就用系统字体渲染。
- Cloudflare Pages 给静态资源的缓存是 `max-age=14400, must-revalidate`，
  每次打开都要重新验证，所以「闪」是每次都出现，不只是第一次。

### 做法

1. 用 fontTools 把字体裁成站点实际用到的 369 个字符（**61KB → 14.5KB**）：

   ```bash
   python3 -m fontTools.subset assets/fonts/misans-latin-regular.woff2 \
     --text-file=_charset.txt --output-file=_misans-subset.woff2 \
     --flavor=woff2 --layout-features='*' --name-IDs='*' \
     --notdef-glyph --notdef-outline --recommended-glyphs
   ```

   `_charset.txt` = 全部页面/脚本里出现过的字符 + 全部可打印 ASCII（兜底）。
   **以后给站点加新文字时，如果出现子集里没有的字符，记得重新生成子集。**

2. 把子集 **base64 内联进 `style.css` 的 `@font-face`**：字体和样式表同时到达，
   首屏就用正确字体，不再有替代字体那一下（也就不用 preload 了，preload 标签已撤掉）。

3. 原始字体文件保留在 `assets/fonts/misans-latin-regular.woff2`（子集的来源，不要删）。

### 验证

- 替换前后逐个文字块量渲染尺寸（宽/高）：**94 个块 0 差异**，排版没变。
- 限速（300ms 延迟 / 400kbps）下对比首屏截图与最终截图：**像素差 0**（修前有 14.7% 的像素在闪）。
- 桌面几何/文本保真校验仍是 **0 问题**。
- 副作用：`style.css` 12.7KB → 32.8KB，但首访总字节从 13+61=74KB 降到 33KB，还少一次请求。

## 二十四、2026-12-25 追加：ideal-museum 两段正文之间插入《海报折叠》视频（本次提交）

### 需求

用户要把《海报折叠.mp4》放在 ideal-museum 页 `For my graduation project…` 与
`I hope to explore…` 两段正文之间（用户截图里的箭头位置）。

### 做法

1. **ideal-museum.html**：原来「两段合并」的文本块（`min-height:6.170em`）拆成三块：
   p1（132.4 高）/ 视频块 / p2（110.4 高）。视频块占满 864px 栏宽、16:9（486 高），
   前后各留 21.8px（本站「文字→媒体」常量间距）。属性：
   `autoplay muted loop playsinline controls preload="metadata"`。
2. **视频文件**：源文件 1920×1080 / h264 / 45.3s / 53.5MB。
   压到 **1920×1080 / crf24 / preset slow / aac 128k / faststart = 14.7MB**。
   （试过 1600+crf22 = 14.0MB，只省 0.7MB 但小字明显更糊，选保细节。）
   `assets/ideal/poster-fold.mp4`。
3. **手机端**：`mobile-spec.js` 的规格是**按块序号索引**的（`blocks[i]` 对应第 i 个 `.blk`），
   插入 2 个块后必须补 2 条规格，否则后面所有块都会套错别人的规格
   （实测：视频被当成 390×390 的方形块，轮播/图库整段错位）。
   补的两条是「视频块」和「p2 文本块」，都没有原站锚点（`a`/`t`），
   因为原站没有这段内容。
4. **mobile.js 新增 shift 机制**：插入内容后，后面的块如果还按原站 y 锚点对齐，
   锚点会落在当前位置上方 → 触发「顺延」→ 间距退化成「上一块底 + 最小间距」
   （实测轮播图上方只剩 5px、`① Posters in Museum` 标题直接贴着图）。
   所以规格里加 `shift:[{from:11, dy:252.4}]`，从第 11 块起锚点统一 +dy，
   后半段回到原站节奏（轮播上方 62.4px、标题 27.3px；原站 64 / 27.9）。
   桌面端同一件事记在 `tools/verify_geometry.py` 的 `CONTENT_OFFSETS` 里。

### 关键数字

| | 桌面 1440 | 手机 390 |
| --- | --- | --- |
| 视频块 | 864×486 | 390×219.4（16:9，不裁切） |
| 下方内容整体位移 | **+548.4px** | **+252.4px** |
| 桌面 548.4 的来源 | 视频占位 486+21.8×2 = 529.6，再加撑开的 18.8（原两段正文之间 -18.9 的行盒重叠） | — |

### 校验器新增的记账机制

两个校验器都不能「假装没变」，插入内容是**有意的偏离**，必须显式记账：

- `tools/verify_geometry.py`
  - `CONTENT_OFFSETS = {'ideal-museum': [(1740.3, 548.4)]}`：原站 y ≥ 阈值的媒体，复刻版期望 y += 偏移。
  - `EXTRA_MEDIA = {'ideal-museum': {'assets/ideal/poster-fold.mp4': (576.0, 1670.5, 864.0, 486.0)}}`：
    原站没有的新媒体**按期望几何校验**（不是放行），比对了 x/y/w/h。
- `tools/verify_text.py`
  - `CONTENT_OFFSETS`：同上，对文本块生效。
  - `EXTRA_BLOCKS = {'ideal-museum': [('I hope to explore the cultural display', 2178.3)]}`：
    原站把两段正文合并在**同一个 span 元素**里（实测 h=223.9，txt 截断到 160 字），
    复刻版拆开后，后一段在原站实测里没有独立元素，DP 无法 1:1 对齐，
    只能把它排除出 DP、单独按期望 y 校验。

### 验证

- 桌面：几何 **0 问题**、文案 **0 问题**、标记 **0 问题**。
- 手机端 390：块 0–8 与改动前**逐像素一致**；后半段间距回到原站节奏。
- 线上：HTML 与本地仅差 Cloudflare 的**邮箱地址混淆**（见下）；
  视频 `content-length: 14718678`、`content-type: video/mp4`、`accept-ranges: bytes`，
  尾 32KB md5 与本地一致；线上手机端与本地**0 差异**，页高同为 5349。
- 视频在本地 Chromium 里确认在播（readyState 4、currentTime 前进、45.3s、1920×1080）。

### 坑（下次别再踩）

- **mobile-spec.js 按块序号索引**：插入/删除任何 `.blk` 都必须同步补/删规格条目，
  否则整段手机端版式错位，而且症状很隐蔽（看起来只是某块尺寸不对）。
- **Cloudflare Pages 默认开启「邮箱地址混淆」**：线上 HTML 里 `dyx200146@gmail.com`
  被改写成 `/cdn-cgi/l/email-protection#…`，并注入一段 `email-decode.min.js`。
  比对线上 HTML 与本地时要把这处算进去（这是 Pages 行为，不是我们改的）。
- **沙箱下载大文件会被截断**（>100KB），所以线上截图里视频是黑屏（请求被拦/被截）；
  判文件是否一致要用 `Range` 头取尾 32KB 比 md5。
- **入场动画会污染测量**：`.mv` 有 `translate: 0 40px` 的显现动画，
  没进过视口的媒体盒量出来会偏 40px。量块（`.blk`）用 `getBoundingClientRect()`
  没问题，量媒体要先把 `--mv` 归零（校验器里已经这么做）。
- **`data-y` 的约定**：flow 页上 `data-y` 保留**原站 y**（不是复刻版实际 y），
  `data-gap` 存常量间距；插入的新块没有原站 y，`data-y` 记自己的位置，
  下方原站块的 `data-y` 不动（下移量记在校验器的 `CONTENT_OFFSETS` 里）。


## 二十五、2026-12-25 追加：designing-minnesota 文字压到图上 —— 转常量间距流动修掉（本次提交）

### 现象（用户报）

`https://yixuandu.com/designing-minnesota` 顶部正文最后一行
「…and equipment.」被下面的轮播图压掉一半。1440 宽实测重叠 **33.4px**，
1000/900 宽重叠 35.3px，1100/1280 宽 3.3~7.8px。

### 根因

这页当年是「钉死 y」结构：每个顶层块用 `data-y` + 页面脚本把 margin-top
算成 `(target - 累计底)`，块被钉在原站实测的绝对 y 上。

- 原站首块文字：`h1` 145.1px = **4 行**（「→ 2.」1 行 + 正文 3 行），
  整块占 193.1px（预留在 `min-height` 里）。
- 复刻版首块文字：**7 行**、254.1px。多出来的 2 行是
  「Designing」「Minnesota」—— 原站这两行其实是 `div.flying-obj` 里那个
  **48px 的飞行动画标题**（`191b28b` 按用户要求移除飞行动画时被留成了静态两行），
  加上 MiSans 比 Diatype 宽、正文本身也多半行。
- 文字比预留高度高 61px，而下面的轮播被钉在 `data-y="214.7"` →
  钉位脚本算出 **margin-top: -33.4px**，把图往回拉，正好压住最后一行。

也就是说：**不是图片画错了，是「固定预留高度 + 绝对钉位」这套结构扛不住文字变高**。
原站 1440 宽没有这个问题（Diatype 更窄，文字正好放得下）。

### 做法：转成常量间距流动（和另外 6 页同一套）

- `designing-minnesota.html`
  - 钉位脚本 → 常量间距脚本（与 the-apple 等页逐字相同）。
  - 四个块加 `data-gap`，取值用**原站实测间距**：首块 `-6.0`（原站首块 y 就是 -6）、
    文字→轮播 `27.6`、轮播→图注 `21.8`、图注→图库 `43.5`。
  - `min-height` px → em（193.1 → 5.320em、93.3 → 2.571em，和 `tools/em_minheight.py` 一致）。
  - `data-y` 保留原站 y 当标注（与其它流动页一致）。
- `tools/verify_geometry.py` / `tools/verify_text.py`：CONTENT_OFFSETS 加
  `'designing-minnesota': [(214.7, 61.1)]` —— 下方内容整体下移 61.1px
  （1440 实测 275.7-214.7 = 61.0、920.3-859.1 = 61.2），属有意偏离，显式记账。

### 为什么不是「把标题两行删掉」

删掉那两行，首块就回到原站的 5 行，轮播能留在原站的 214.7、与原站**逐像素一致**；
代价是页面上从此没有「Designing Minnesota」这个大标题（它在原站是飞行动画，
用户当初只要求去掉飞过屏幕的 A4 印刷图，标题被顺手留成了静态两行）。
本次选了**保留标题 + 下方下移 61px**；要换成另一种，改回两行 `<p class="t36">` 即可。

### 验证

- 1440 / 1280 / 1100 / 1000 / 900 宽实测：**任何宽度都不再压字**。
- 几何 0 问题、文案 0 问题、标记 0 问题。
- 手机端 390：改动前后**逐块一致**（0 差异，页高同为 3623）——
  手机端由 `mobile.js` 的 `--mg` + `!important` 接管，与桌面 `data-gap` 无关。
- 其它页未受影响（全站三个校验器一起跑，全 0）。

### 留个心眼

- `data-gap` 要用**原站的间距**，不能用复刻版高度反算：
  这页首块比原站高 61px，反算会得到负间距，图照样压上来。
- 其余 3 页（mapping-the-world / it-is-but-it-shouldnt-be / spongelike-museum）
  仍是钉位结构，暂时没转 —— 它们用「文字块 min-height 预留空间 + 媒体压上来」
  模拟 Cargo 的「图注压在图上」，要转得先把媒体移进块里、让预留高度随宽度缩放。
- 这页**没有**加 `body.fs-fixed`（另外 6 个流动页有）：
  原站字号在所有宽度都是 36.288px 固定，加了更接近原站；
  但那会改变窄屏字号，属于超出「修重叠」范围的改动，先没动。


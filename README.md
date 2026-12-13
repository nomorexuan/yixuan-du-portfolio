# Yixuan Du — Cargo 站点复刻

原站：https://yixuandu.cargo.site/ （Cargo 平台，私有站点）
本目录是脱离 Cargo、可独立部署的静态复刻版，含首页 + 9 个子页。

## 运行

```bash
cd cargo-replica
python3 -m http.server 4174
# 打开 http://127.0.0.1:4174/
```

直接双击 `index.html` 也能看，但建议起本地服务（视频 / 字体缓存更稳）。
注意：`python3 -m http.server` 不支持 Range 请求，视频拖动会卡；部署到正式环境就没这问题。

## 页面

| 文件 | 对应原站 |
| --- | --- |
| `index.html` | 首页 `/` |
| `about.html` | `/about` |
| `the-apple.html` | `/→-1-“the-apple”-` |
| `designing-minnesota.html` | `/→-2-designing-minnesota` |
| `mapping-the-world.html` | `/→-3-mapping-the-world` |
| `it-is-but-it-shouldnt-be.html` | `/→-4-it-is-but-it-shouldnt-be` |
| `beatles-book.html` | `/→-5-beatles-book` |
| `ideal-museum.html` | `/2-the-ideal-museum` |
| `spongelike-museum.html` | `/1-spongelike-museum` |
| `practice-with-blender.html` | `/→-1-practice-with-blender` |

左栏索引的 9 个入口全部指向本地页面，站内互跳不再回原站。

## 文件

- `index.html` / `*.html` — 各页结构，文案逐字来自原站（含原站自己的拼写）
- `style.css` — 首页 + 子页共用版式（左栏 40% 固定 / 右栏 60% 长滚动）
- `script.js` — 实时时钟、作品图轮播、图片点开放大
- `build_pages.py` — 子页生成器（读 DOM 抓取数据 → 下载素材 → 出 HTML），可重跑
- `assets/` — 原站素材：首页 9 个 + 各子页按目录分开
- `assets/og/` — 各页 1200×630 分享卡片（og:image / twitter:image）
- `assets/favicon.svg` — 站点图标（黑底白 Y）
- `preview/` — 各页复刻版截图，用于比对
- `tools/` — 维护脚本（见下）
- `robots.txt` / `sitemap.xml` — 爬虫配置（sitemap 地址随部署域名生成）

## 线上地址

- 当前线上：https://7c6balbj408ih.space.mcode.cn （平台按部署生成域名，地址可能随重新部署变化）
- 长期域名建议用 GitHub Pages：`https://nomorexuan.github.io/yixuan-du-portfolio/`
  （仓库已带 `.nojekyll`，仓库设置里打开 Pages 即可），
  换域名后跑一次 `python3 tools/set_site_url.py https://nomorexuan.github.io/yixuan-du-portfolio` 再提交。

> 注意：平台每次部署会生成新的域名，所以**已部署版本里的 og/canonical 一律用根相对路径**
> （`/assets/og/index.jpg`），这样无论部署到哪个域名都自洽；只有绑定固定域名后才需要写绝对地址。
## 部署

1. 填上正式域名（把 HTML / robots.txt / sitemap.xml 里的 `__SITE__` 换成真实地址）：

```bash
python3 tools/set_site_url.py https://your-domain.com
```

2. 整个目录传上去即可，纯静态、无构建步骤：
   - **GitHub Pages**：仓库已带 `.nojekyll`，仓库设置里打开 Pages（main 分支 / root），地址为 `https://<user>.github.io/<repo>/`
   - **任意静态托管**（Vercel / Netlify / 对象存储 / Nginx）直接指到根目录

3. `__SITE__` 占位符被替换后不会重复生效；要换域名就先全局搜回 `__SITE__` 再跑一次脚本。

## 维护脚本（tools/）

| 脚本 | 作用 |
| --- | --- |
| `make_og_cards.py` | 生成 1200×630 分享卡片 → `assets/og/*.jpg`（依赖 Playwright） |
| `polish_meta.py` | 批量补 title / description / og / twitter / favicon / 懒加载（幂等） |
| `optimize_assets.py` | 素材瘦身：RGBA 与大 PNG → JPEG（白底压平），超大 JPEG 重编码 |
| `set_site_url.py` | 把 `__SITE__` 占位替换成正式域名 |
| `backup.sh` | 备份到 GitHub：一次提交 + 推送，历史只追加不覆盖 |
| `verify_fidelity.py` | 保真校验：原站副本 vs 当前版本，逐元素比对几何 |
| `og-card.html` | 分享卡片模板（Playwright 截图用） |

> `build_pages.py` 重跑会重新下载原站原图（多数是 PNG）。若之前跑过 `optimize_assets.py`，
> 需要再跑一次优化并同步 HTML 里的图片路径，否则页面会退回大体积原图。

## 复刻方法

不是「看着像」重画，而是「测绘—重建」：

1. 在已登录的原站里量取真实几何：左右栏 570/1425 与 855/1425，主字号 36.288px、行高 1，描述 18.6624px，行首 x=102（首页）/ x=564（子页）。
2. 首页按实测重排；子页用页面 DOM 抓取（文本块 / 画廊类型 / 每个媒体的 x,y,w,h）落到本地 JSON，再由 `build_pages.py` 生成 HTML。
3. 子页每个区块用 `data-y` 记录原站坐标，加载后由内联脚本把块顶对齐到原站 y，避免因换行差异导致整页越走越偏。
4. 图片按原站盒子等比裁切（`object-fit:cover`），横滑画廊 / 三栏画廊 / 整幅单图分别还原。
5. 媒体地址走 Cargo 公开的 media 接口按 hash 取原始文件名，因此每张图都是原站那一张，不靠猜。

## 与原站的对应关系（首页）

| 区域 | 复刻实现 |
| --- | --- |
| 左栏索引 | `position:fixed` + 内部滚动，`h1` 内用 `<br>` + `<ol>` 排版，字号 clamp(32px, 2.55vw, 36.29px) |
| 顶部元信息 | 实时 24 小时制时钟、笑脸、`↳ 2025`，整体在右栏居中 |
| 项目流 | 标题 `❷-2/The Ideal Museum` 等沿用原站编号写法（含原站 ①/❷ 混用） |
| Designing Minnesota | 三图轮播，点击图片左右半区切换，悬停显示 1/3 |
| Mapping the World | 视频 autoplay + muted + loop + controls，poster 用原站封面 |
| 联系区 | 标签 + 无限跑马灯（邮箱 / Instagram / Behance） |
| 移动端 | <900px 时左栏取消固定、整页堆叠，字号切到 8.27vw（≈32px @390） |

## 性能与 SEO（2026-12 打磨）

- 每页独立 `<title>` / `description`；首页标题由原站拼写 `Profilio` 改为 `Portfolio`
- 每页配 1200×630 分享卡（`og:image` + `twitter:card=summary_large_image`），微信 / X / LinkedIn 分享都有图
- 首图 `fetchpriority=high` + `<link rel=preload>`，其余图片 `loading=lazy decoding=async`
- `assets/favicon.svg` 站点图标 + `theme-color` + `robots.txt` + `sitemap.xml`
- 视频重新编码（H.264 CRF 24、去掉全静音音轨、faststart）：`assets/8.mp4` 15.9MB → 5.5MB
- 素材瘦身：RGBA 与大尺寸 PNG 白底压平成 JPEG，图片总重 236MB → 129MB（页面观感不变）

## 保真校验（2026-12）

这个仓库的第一原则是**忠实还原原站**，所以每次改动都跑一遍几何级比对，而不是靠肉眼。
工具：`tools/verify_fidelity.py`（需要一份原站副本对照，见脚本头部说明）。

当前结果（10 页逐元素比对，视口 1440×900）：

| 校验项 | 结果 |
| --- | --- |
| `style.css` / `script.js` | 字节级未改（md5 一致） |
| 正文标记 | 除图片路径（.png → .jpg）外零改动 |
| 每页元素数量 | 一致 |
| 每个元素 x/y/w/h | 一致（唯一差异是联系区跑马灯的动画相位，Δ 1~6px） |
| 每页总高度 | 一致 |
| 滚动后未加载图片 | 0 |
| 每页总高（10 页逐一核对） | 全部一致 |

### 踩过的两个坑

1. **重编码 JPEG 会丢 EXIF 方向标记**：`assets/apple/21.jpeg`、`22.jpeg` 带 `orientation=6`，
   浏览器会按标记旋转显示。转成 JPEG 时若丢掉 EXIF，两张图在页面里的显示高度从 486px 变成 1222px，
   整页高度 +1153px。现在 `tools/optimize_assets.py` 会跳过带方向标记的文件。
2. **横向轮播里的图不能加 `loading=lazy`**：轮播轨道是 `display:flex` 且 `overflow:hidden`，
   视口外的图 Chrome 直接跳过加载，而轨道又不能横向滚动 —— `assets/apple/23.jpg` 一直加载不出来，
   那一格是白板。现在只有「盒子尺寸确定」且不在 `.slideshow__track` 里的图才加 lazy。
## 备份到 GitHub

每次改动都是**一个提交**，只追加不覆盖，任何一次都能单独回退：

```bash
tools/backup.sh "polish: 说明这次改了什么"
# 等价于 git add -A && git commit -m "..." && git push origin main
```

- 推送是快进（fast-forward），不会覆盖远端已有历史。
- 回退上一次改动：`git revert --no-edit HEAD`（保留历史，推荐），
  或 `git reset --hard HEAD~1` 后再推（本地回退，不留记录）。
- 凭据：环境变量 `GITHUB_TOKEN`，或 `~/.git-credentials`；
  仓库已配置 credential helper 读取 `GITHUB_TOKEN`。
- 推送后 GitHub Pages 自动重新构建。
## 已知差异

1. **字体**：原站用 Diatype Variable（Dinamo，Cargo 独占授权，不可再分发）。这里换成 **MiSans Latin Regular**，woff2 子集 60KB，放在 `assets/fonts/`，可商用。MiSans 比 Diatype 略窄（YIXUAN 128.5px vs 139px），子页文字加了 `letter-spacing:-.01em` 让换行位置与原站一致，未做字形拉伸。
2. **圈号 ①②③**：MiSans Latin 自带；**❷**（U+2777）MiSans 没有，回退到 PingFang SC，是实心黑圈，正好与原站一致。
3. **图标**：笑脸 ☺、铅笔 ✎、箭头 ↳ 用 Unicode 近似，MiSans 无这三个字符，同样走系统字体；原站是 Cargo 自绘 icon 字体。
4. **长页尾巴的间距**：Cargo 的子页是懒加载渲染，个别很长的页面（The Apple / Mapping the World / Beatles Book / It is but it shouldnt be）最底部几组图在原站里没等加载完就抓不到盒子尺寸，这里按图片原始比例补上，图是对的，垂直间距可能与原站有几十到几百 px 的差。
5. 原站标题拼写为 Profilio Yixuan Du，**页面正文一字未改**；只有浏览器标签页和分享卡片里的标题改成了 Portfolio（`tools/polish_meta.py` 里改回即可）。

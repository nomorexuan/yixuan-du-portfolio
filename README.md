# Yixuan Du — cargo 站点复刻

原站：https://yixuandu.cargo.site/ （Cargo 平台，私有站点）
本目录是脱离 Cargo、可独立部署的静态复刻版，含首页 + 9 个子页。

## 运行

```bash
cd cargo-replica
python3 -m http.server 4174
# 打开 http://127.0.0.1:4174/
```

直接双击 `index.html` 也能看，但建议起本地服务（视频 / 字体缓存更稳）。

## 页面

| 文件 | 对应原站 |
| --- | --- |
| `index.html` | 首页 `/` |
| `about.html` | `/about` |
| `the-apple.html` | `/→-1-“the-apple”-` |
| `designing-minnesota.html` | `/→-2-designing-minnesota` |
| `mapping-the-world.html` | `/→-3-mapping-the-world` |
| `it-is-but-it-shouldnt-be.html` | `/→-4-it-is-but-it-shouldn't-be` |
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
- `assets/` — 原站素材：首页 9 个 + 各子页按目录分开（合计约 244MB）
- `preview/` — 复刻版截图，用于比对

## 复刻方法

不是"看着像"重画，而是"测绘—重建"：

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

## 已知差异

1. **字体**：原站用 Diatype Variable（Dinamo，Cargo 独占授权，不可再分发）。这里换成 **MiSans Latin Regular**，woff2 子集 60KB，放在 `assets/fonts/`，可商用。MiSans 比 Diatype 略窄（"YIXUAN" 128.5px vs 139px），子页文字加了 `letter-spacing:-.01em` 让换行位置与原站一致，未做字形拉伸。
2. **圈号 ①②③**：MiSans Latin 自带；**❷**（U+2777）MiSans 没有，回退到 PingFang SC，是实心黑圈，正好与原站一致。
3. **图标**：笑脸 ☺、铅笔 ✎、箭头 ↳ 用 Unicode 近似，MiSans 无这三个字符，同样走系统字体；原站是 Cargo 自绘 icon 字体。
4. **长页尾巴的间距**：Cargo 的子页是懒加载渲染，个别很长的页面（The Apple / Mapping the World / Beatles Book / It is but it shouldn't be）最底部几组图在原站里没等加载完就抓不到盒子尺寸，这里按图片原始比例补上，图是对的，垂直间距可能与原站有几十到几百 px 的差。
5. 原站标题拼写为 "Profilio Yixuan Du"，这里保持原样未改。

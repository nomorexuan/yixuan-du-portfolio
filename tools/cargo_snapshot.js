/* =============================================================================
   Cargo 原站几何快照采集脚本

   用途：把原站（已登录）的 10 个页面的 DOM 几何 + 文字 + 字号 + 图片盒子
        导成一个 JSON，我用它和复刻版做逐元素比对，找出还有哪里差。

   怎么用：
     1) 浏览器打开 https://yixuandu.cargo.site/ （已登录的那个标签页）
     2) F12 → Console（控制台）→ 整段粘贴本文件内容 → 回车
     3) 等它跑完（10 个页面，大概 1~3 分钟），浏览器会自动下载
        cargo-snapshot-<日期>.json
     4) 把这个 json 发给我就行。

   说明：脚本用隐藏 iframe 逐页打开（同源，带你的登录 cookie），
        每页先滚到底触发懒加载，再量几何。
   ========================================================================== */

(async function () {
  const OUT = [];

  function snap(doc, win) {
    const els = [];
    const imgs = [];
    doc.querySelectorAll('body *').forEach(function (el) {
      if (el.closest('script, style')) return;
      const r = el.getBoundingClientRect();
      if (r.width < 0.5 || r.height < 0.5) return;
      const cs = win.getComputedStyle(el);
      const txt = Array.prototype.slice.call(el.childNodes)
        .filter(function (n) { return n.nodeType === 3; })
        .map(function (n) { return n.textContent; })
        .join(' ').replace(/\s+/g, ' ').trim().slice(0, 160);
      els.push({
        tag: el.tagName.toLowerCase(),
        cls: String(el.className || '').slice(0, 70),
        x: +(r.left + win.scrollX).toFixed(1), y: +(r.top + win.scrollY).toFixed(1),
        w: +r.width.toFixed(1), h: +r.height.toFixed(1),
        fs: cs.fontSize, fw: cs.fontWeight, ls: cs.letterSpacing, lh: cs.lineHeight,
        color: cs.color, txt: txt
      });
    });
    doc.querySelectorAll('img, video').forEach(function (el) {
      const r = el.getBoundingClientRect();
      imgs.push({
        tag: el.tagName.toLowerCase(),
        src: (el.currentSrc || el.src || '').slice(-110),
        x: +(r.left + win.scrollX).toFixed(1), y: +(r.top + win.scrollY).toFixed(1),
        w: +r.width.toFixed(1), h: +r.height.toFixed(1),
        nw: el.naturalWidth || el.videoWidth || 0, nh: el.naturalHeight || el.videoHeight || 0
      });
    });
    // 原站的媒体多是 background-image 渲染或带 hash 的 media-item，
    // <img> 抓不到，这里单独量一遍
    const media = [];
    doc.querySelectorAll('*').forEach(function (el) {
      const hh = el.getAttribute ? el.getAttribute('hash') : null;
      const cs2 = win.getComputedStyle(el);
      const bg = cs2.backgroundImage || '';
      const hasBg = bg.indexOf('url(') > -1;
      if (!hh && !hasBg) return;
      const r = el.getBoundingClientRect();
      if (r.width < 0.5 || r.height < 0.5) return;
      media.push({ tag: el.tagName.toLowerCase(), hash: hh || '',
        bg: bg.slice(-100),
        x: +(r.left + win.scrollX).toFixed(1), y: +(r.top + win.scrollY).toFixed(1),
        w: +r.width.toFixed(1), h: +r.height.toFixed(1) });
    });
    const doc0 = doc.documentElement;
    return {
      url: doc.location.href, title: doc.title, vw: win.innerWidth,
      scrollH: Math.max(doc0.scrollHeight, doc.body ? doc.body.scrollHeight : 0),
      els: els, imgs: imgs, media: media
    };
  }

  window.__cargoSnap = snap;

  async function openFrame(url) {
    const f = document.createElement('iframe');
    f.style.cssText = 'position:fixed;left:-10000px;top:0;width:1440px;height:900px;border:0';
    document.body.appendChild(f);
    await new Promise(function (res, rej) {
      const to = setTimeout(() => rej(new Error('timeout ' + url)), 45000);
      f.onload = function () { clearTimeout(to); res(); };
      f.src = url;
    });
    const win = f.contentWindow;
    const doc = f.contentDocument;
    // 等内容渲染 + 字体 + 懒加载图片
    await new Promise(function (r) { setTimeout(r, 2500); });
    try { await win.document.fonts.ready; } catch (e) {}
    const H = doc.documentElement.scrollHeight;
    for (let y = 0; y < H + 1200; y += 700) {
      win.scrollTo(0, y);
      await new Promise(function (r) { setTimeout(r, 260); });
    }
    win.scrollTo(0, 0);
    await new Promise(function (r) { setTimeout(r, 1200); });
    const data = snap(doc, win);
    f.remove();
    return data;
  }

  const base = location.origin;
  const home = await openFrame(base + '/');
  OUT.push(home);
  console.log('[1/10] 首页量完，元素', home.els.length);

  // 从首页左栏索引里取所有子页链接（比写死 purl 稳）
  const links = [];
  home.els.forEach(function () {});
  const hrefs = await (async function () {
    const f = document.createElement('iframe');
    f.style.cssText = 'position:fixed;left:-10000px;top:0;width:1440px;height:900px;border:0';
    document.body.appendChild(f);
    await new Promise(function (res) { f.onload = function () { res(); }; f.src = base + '/'; });
    await new Promise(function (r) { setTimeout(r, 2500); });
    const hs = Array.prototype.slice.call(f.contentDocument.querySelectorAll('a[href]'))
      .map(function (a) { return a.getAttribute('href'); })
      .filter(function (h) { return h && h.indexOf('http') !== 0; });
    f.remove();
    return Array.from(new Set(hs));
  })();
  hrefs.forEach(function (h) { if (links.indexOf(h) === -1) links.push(h); });
  console.log('[索引] 抓到', links.length, '个链接:', links.join(' | '));

  for (let i = 0; i < links.length; i++) {
    const h = links[i];
    if (h === '/' ) continue;
    try {
      const d = await openFrame(base + h);
      OUT.push(d);
      console.log('[' + (OUT.length) + '/' + (links.length + 1) + '] ' + h + ' 元素 ' + d.els.length + ' 高 ' + d.scrollH);
    } catch (e) {
      console.warn('跳过', h, String(e));
    }
  }

  const stamp = new Date().toISOString().slice(0, 10);
  const blob = new Blob([JSON.stringify({ site: 'yixuandu.cargo.site', at: new Date().toISOString(), pages: OUT }, null, 1)],
    { type: 'application/json' });
  const a = document.createElement('a');
  a.href = URL.createObjectURL(blob);
  a.download = 'cargo-snapshot-' + stamp + '.json';
  document.body.appendChild(a); a.click(); a.remove();
  console.log('完成，共', OUT.length, '页，快照已下载：cargo-snapshot-' + stamp + '.json');
})();

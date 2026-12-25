/* 手机端排版（≤899px）——按 mobile-spec.js（原站 390 宽实测）排。
 *
 * 桌面端一律不碰：这里只往元素上写 CSS 自定义属性（--mw/--mh/--mx/--my/--mar/--mml/--mmt/--mg…）
 * 和一个 class（is-mabs），真正的 width / height / margin / aspect-ratio / position
 * 全部由 style.css 里 @media (max-width:899px) 的规则消费。
 * 也就是说：视口回到桌面宽度时，行内样式一个字节都没被改过。
 *
 * 纵向节奏用「锚点」还原：规格里每个块带 a/t（块顶对齐原站某个 y）或 a/b（块底对齐
 * 原站某个块底）。运行时按顺序排：目标位置放得下就精确对齐，放不下（复刻版的文字比
 * 原站高）就顺延到上一块底下 + 最小间距。顺延只影响这一块，后面的块仍然各自对齐原站，
 * 所以偏差不会一路累积。
 */
(function () {
  var MQ = window.matchMedia('(max-width:899px)');
  var SPEC = window.MOBILE_SPEC || {};
  var DESKTOP_COL = 864;   // 桌面右栏宽度：行内 px 间距按它换算成百分比
  var VW = 390;            // 规格的实测视口宽
  var DEFAULT_GAP = 18;    // 原站手机端一个 <br> 的间距

  var page = (location.pathname.split('/').pop() || 'index.html').replace(/\.html?$/, '') || 'index';

  function px(v) { var n = parseFloat(v); return isNaN(n) ? 0 : n; }
  function setVar(el, name, val) { el.style.setProperty(name, val); }
  function mediaOf(blk) { return [].slice.call(blk.querySelectorAll('img, video')); }
  function isGallery(blk) { return blk.classList.contains('blk--gal'); }

  /* 通用规则：行内 width% 原样保留（本来就是按栏宽算的比例），
     px 间距按 390/864 换成百分比，比例沿用桌面端的裁切比例。 */
  function applyFlow(blk) {
    mediaOf(blk).forEach(function (el) {
      var w = el.style.getPropertyValue('width');
      setVar(el, '--mw', (w && w.indexOf('%') > 0) ? w.trim() : '100%');
      setVar(el, '--mml', (px(el.style.getPropertyValue('margin-left')) / DESKTOP_COL * 100).toFixed(4) + '%');
      setVar(el, '--mmt', (px(el.style.getPropertyValue('margin-top')) / DESKTOP_COL * 100).toFixed(4) + '%');
      var ar = el.style.getPropertyValue('aspect-ratio');
      setVar(el, '--mar', ar ? ar.trim() : 'auto');
    });
    [].slice.call(blk.querySelectorAll('.mcol')).forEach(function (m) {
      setVar(m, '--cmmt', (px(m.style.getPropertyValue('margin-top')) / DESKTOP_COL * 100).toFixed(4) + '%');
    });
    [].slice.call(blk.querySelectorAll('.mcol__col')).forEach(function (c) {
      setVar(c, '--cmml', (px(c.style.getPropertyValue('margin-left')) / DESKTOP_COL * 100).toFixed(4) + '%');
    });
  }

  /* 按原站实测盒：块定高，图片在块内绝对定位（行、栏、网格的分组都照原站） */
  function applyAbs(blk, b) {
    blk.classList.add('is-mabs');
    setVar(blk, '--mbar', VW + ' / ' + b.h);
    mediaOf(blk).forEach(function (el, k) {
      var r = b.media[k];
      setVar(el, '--mx', (r.x / VW * 100).toFixed(4) + '%');
      setVar(el, '--my', (r.y / b.h * 100).toFixed(4) + '%');
      setVar(el, '--mw', (r.w / VW * 100).toFixed(4) + '%');
      setVar(el, '--mh', (r.h / b.h * 100).toFixed(4) + '%');
      setVar(el, '--mar', 'auto');
    });
  }

  /* 幻灯片：每张满宽，比例取原站实测；量不到的用同一组里已知的那张 */
  function applySlide(blk, b) {
    var known = (b.media || []).filter(function (d) { return d && d.ar; });
    var fallback = known.length ? known[0].ar : null;
    mediaOf(blk).forEach(function (el, k) {
      var d = b.media && b.media[k];
      var ar = (d && d.ar) || fallback;
      setVar(el, '--mw', '100%');
      setVar(el, '--mar', ar ? String(ar) : 'auto');
    });
  }

  /* 纵向：按锚点顺序排块。offsetTop 不受入场动画的 translate 影响，量出来是稳定值。 */

  /* 插入位移：在页面中间插入新内容后，后面的块整体下移。
     规格里写 {from: 块序号, dy: px}，表示从第 from 块起，
     「对齐原站」用的锚点 y 统一 +dy —— 这样下方内容保持原站的间距节奏，
     而不是退化成「上一块底 + 最小间距」。桌面端同一件事记在
     tools/verify_geometry.py 的 CONTENT_OFFSETS 里。 */
  function shiftFor(s, i) {
    var dy = 0;
    var sh = (s && s.shift) || [];
    for (var k = 0; k < sh.length; k++) {
      if (i >= sh[k].from) dy += sh[k].dy;
    }
    return dy;
  }

  function layoutBlocks(blocks, s) {
    var n = blocks.length;
    if (!n) return;
    var mg = [];
    for (var i = 0; i < n; i++) {
      var b0 = (s && s.blocks && s.blocks[i]) || {};
      mg[i] = (b0.mg != null) ? b0.mg
            : (i === 0 ? 0 : ((isGallery(blocks[i - 1]) && isGallery(blocks[i])) ? 0 : DEFAULT_GAP));
      setVar(blocks[i], '--mg', mg[i] + 'px');
    }
    if (!s || !s.blocks || !s.blocks.length) return;

    for (var pass = 0; pass < 3; pass++) {
      var top0 = blocks[0].offsetTop;
      var prevBottom = top0 + blocks[0].offsetHeight;
      for (var j = 1; j < n; j++) {
        var b = s.blocks[j] || {};
        var want = prevBottom + mg[j];
        var target = null;
        var dy = shiftFor(s, j);
        if (b.a === 'top' && b.t != null) target = top0 + b.t + dy;
        else if (b.a === 'bottom' && b.b != null) target = top0 + b.b + dy - blocks[j].offsetHeight;
        if (target !== null) {
          // 目标位置放得下就精确对齐；放不下（复刻版文字比原站高）就顺延。
          // 文字块后面紧跟图片块时至少留 4px，别让文字贴图；图片连排时按原站保持贴合。
          var floor = (!isGallery(blocks[j - 1]) && isGallery(blocks[j])) ? 4 : 0;
          want = (target >= want) ? target : prevBottom + Math.max(mg[j], floor);
        }
        var cur = blocks[j].offsetTop;
        var delta = want - cur;
        if (Math.abs(delta) > 0.5) {
          var next = mg[j] + delta;
          if (next < 0) next = 0;
          mg[j] = next;
          setVar(blocks[j], '--mg', next.toFixed(2) + 'px');
          cur = blocks[j].offsetTop;
        }
        prevBottom = cur + blocks[j].offsetHeight;
      }
    }
  }

  function apply() {
    if (!MQ.matches) return;                      // 桌面端什么都不做
    var main = document.querySelector('main.feed--page');
    if (!main) return;
    var blocks = [].slice.call(main.children).filter(function (el) {
      return el.classList && el.classList.contains('blk');
    });
    var s = SPEC[page];
    blocks.forEach(function (blk, i) {
      var b = (s && s.blocks && s.blocks[i]) || null;
      var media = mediaOf(blk);
      if (!media.length) return;
      if (b && b.mode === 'abs' && b.media && b.media.length === media.length) {
        applyAbs(blk, b);
      } else if (b && b.mode === 'slide') {
        applySlide(blk, b);
      } else {
        applyFlow(blk);
      }
    });
    layoutBlocks(blocks, s);
  }

  apply();
  window.addEventListener('load', apply);
  window.addEventListener('resize', apply);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(apply);
  if (MQ.addEventListener) MQ.addEventListener('change', apply);
})();

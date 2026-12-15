// digital clock — 24h, zero padded, like <digital-clock pad-hour twentyfour-hour>
(function clock(){
  var el = document.getElementById('clock');
  if (!el) return;
  var pad = function (n) { return String(n).padStart(2, '0'); };
  function tick() {
    var d = new Date();
    el.textContent = pad(d.getHours()) + ':' + pad(d.getMinutes()) + ':' + pad(d.getSeconds());
  }
  tick();
  setInterval(tick, 1000);
})();

// slideshow — click left / right half to move, arrow keys when focused
// data-start = 原站无限轨道里「排在首张之前」的张数，首帧要整体左移这么多格
document.querySelectorAll('[data-slideshow]').forEach(function (box) {
  var track = box.querySelector('.slideshow__track');
  var slides = track ? track.children : [];
  var count = box.querySelector('.slideshow__count');
  var start = parseInt(box.getAttribute('data-start') || '0', 10) || 0;
  var total = slides.length;
  var real = Math.max(1, total - start);
  var i = 0;

  function slideWidth(){
    return slides[0] ? slides[0].getBoundingClientRect().width : 0;
  }

  var stacked = box.getAttribute('data-mode') === 'stacked';

  function show(n) {
    i = ((n % real) + real) % real;
    if (stacked) {
      track.style.transform = '';
      for (var k = 0; k < slides.length; k++) slides[k].style.opacity = (k === i) ? '1' : '0';
    } else {
      track.style.transform = 'translate3d(' + (-(start + i) * slideWidth()) + 'px,0,0)';
    }
    if (count) count.textContent = (i + 1) + ' / ' + real;
  }
  if (!slides.length) return;
  show(0);

  box.querySelector('.slideshow__nav--prev').addEventListener('click', function () { show(i - 1); });
  box.querySelector('.slideshow__nav--next').addEventListener('click', function () { show(i + 1); });
  window.addEventListener('resize', function () { show(i); });
});

// quick view
(function lightbox(){
  var box = document.getElementById('lightbox');
  var big = box ? box.querySelector('img') : null;
  if (!box) return;

  document.querySelectorAll('.work img').forEach(function (img) {
    img.style.cursor = 'zoom-in';
    img.addEventListener('click', function () {
      big.src = img.currentSrc || img.src;
      big.alt = img.alt || '';
      box.classList.add('is-open');
    });
  });

  box.addEventListener('click', function () { box.classList.remove('is-open'); });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') box.classList.remove('is-open');
  });
})();

// 原站 Cargo media-item 的通用「入场显现」：元素顶进入视口底下方 40px 时触发，
// 媒体由下方 40px 滑入并淡入（时间驱动，约 840ms，缓动 cubic-bezier(.4,.1,.4,.9)，
// 对原站实测曲线拟合）。原站所有 media-item 都有，复刻版给全部媒体加了 .mv。
// 原站的图注在 media-item 内部，随媒体一起滑入（但图注本身不淡入 ——
// 原站 opacity 挂 sizing-frame 上），复刻版用 data-cap 把媒体和图注块关联起来。
(function mediaReveal(){
  var els = document.querySelectorAll('.mv');
  if (!els.length) return;

  // 显现时媒体被 translate 下来，getBoundingClientRect 会跟着挪；
  // 判断位置要用「布局位置」，否则会晚 40px 才触发。
  function shiftOf(el){
    var t = getComputedStyle(el).translate;
    if (!t || t === 'none') return 0;
    var v = parseFloat(t.split(' ')[t.split(' ').length - 1]);
    return isNaN(v) ? 0 : v;
  }

  var shown = [];
  function update(){
    var vh = window.innerHeight;
    for (var i = 0; i < els.length; i++) {
      if (shown[i]) continue;
      var el = els[i];
      var r = el.getBoundingClientRect();
      if (r.top - shiftOf(el) <= vh - 40) {
        shown[i] = true;
        el.style.setProperty('--mv', '1');
        var key = el.getAttribute('data-cap');
        if (key) {
          var caps = document.querySelectorAll('.blk[data-cap=\"' + key + '\"]');
          for (var k = 0; k < caps.length; k++) caps[k].style.setProperty('--mv', '1');
        }
      }
    }
  }

  update();
  window.addEventListener('scroll', update, {passive: true});
  window.addEventListener('resize', update);
  window.addEventListener('load', update);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(update);
})();

// eye-roll —— 原站 Cargo 的 eye-roll 效果：指针跟随旋转。
// Cargo 前端源码（build.cargo.site/frontend/22eabf/index.js）在 window 上监听
// pointermove，对每个 eye-roll 元素按自己的中心算角度：
//   angle = atan2(指针Y - 中心Y, 指针X - 中心X) * 180/π + 90
// 写进 --rotate-transform，由整盒绕中心旋转（不是图片自己转）。
// 实测原站逐点吻合：正右方 90°、正下方 180°、正左方 -90°。
(function eyeRoll(){
  var els = document.querySelectorAll('.er');
  if (!els.length) return;

  // 中心用「布局位置」：显现的 translate 会把 rect 挪掉，原站旋转的是不动的那层。
  function shiftOf(el){
    var t = getComputedStyle(el).translate;
    if (!t || t === 'none') return 0;
    var v = parseFloat(t.split(' ')[t.split(' ').length - 1]);
    return isNaN(v) ? 0 : v;
  }

  function roll(e){
    for (var i = 0; i < els.length; i++) {
      var el = els[i];
      var r = el.getBoundingClientRect();
      var cx = r.left + r.width / 2;
      var cy = r.top + r.height / 2 - shiftOf(el);
      var a = Math.atan2(e.clientY - cy, e.clientX - cx) * 180 / Math.PI + 90;
      el.style.setProperty('--er-rot', a.toFixed(2) + 'deg');
    }
  }
  window.addEventListener('pointermove', roll, {passive: true});
})();

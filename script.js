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

// eye-roll —— 原站 Cargo 的「眼睛睁开」效果：滚动到位时图片由上往下逐渐显现。
// 参数来自原站实测：元素顶在视口底下方 69px 时开始显现，再滚 1470px 完全显现。
(function eyeRoll(){
  // 量外壳 .er 的位置：内部 img 带着 transform，用它自己的 rect 会把位移算进进度里
  var els = document.querySelectorAll('.er');
  if (!els.length) return;
  var START = 43;
  var SPAN = 63;
  function update(){
    var vh = window.innerHeight;
    for (var i = 0; i < els.length; i++) {
      var r = els[i].getBoundingClientRect();
      var t = (vh - r.top - START) / SPAN;
      if (t < 0) t = 0; else if (t > 1) t = 1;
      els[i].style.setProperty('--er', t.toFixed(3));
    }
  }
  update();
  window.addEventListener('scroll', update, {passive: true});
  window.addEventListener('resize', update);
  window.addEventListener('load', update);
  if (document.fonts && document.fonts.ready) document.fonts.ready.then(update);
})();

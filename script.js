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

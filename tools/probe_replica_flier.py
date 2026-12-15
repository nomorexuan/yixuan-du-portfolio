#!/usr/bin/env python3
"""用与测原站完全相同的采样方式，测复刻版的 flying-object，逐帧比对速度。"""
import json, pathlib, sys
from playwright.sync_api import sync_playwright

FLIER = r"""
() => {
  function deep(root, out) {
    for (const el of root.querySelectorAll('*')) {
      out.push(el);
      if (el.shadowRoot) deep(el.shadowRoot, out);
    }
    return out;
  }
  const res = [];
  for (const el of deep(document, [])) {
    const cls = String(el.className && el.className.baseVal !== undefined ? el.className.baseVal : el.className || '');
    if (!/^flying__flier/.test(cls)) continue;
    const r = el.getBoundingClientRect();
    const cs = getComputedStyle(el);
    res.push({cls: cls.slice(0,40), x: Math.round(r.x*10)/10, y: Math.round(r.y*10)/10,
              tr: cs.transform, anim: cs.animationName, iter: cs.animationIterationCount,
              delay: cs.animationDelay, dur: cs.animationDuration});
  }
  return res;
}
"""


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else 'http://127.0.0.1:4174/designing-minnesota.html'
    out = sys.argv[2] if len(sys.argv) > 2 else '/workspace/work/snapshots/replica_flier.json'
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--no-sandbox','--disable-dev-shm-usage','--autoplay-policy=no-user-gesture-required'])
        ctx = b.new_context(viewport={'width':1440,'height':900})
        page = ctx.new_page()
        page.goto(url, wait_until='domcontentloaded', timeout=90000)
        page.wait_for_timeout(400)
        series = []
        for i in range(560):
            s = page.evaluate(FLIER)
            if s:
                series.append({'t': round(i*0.05, 3), 'els': s})
            page.wait_for_timeout(50)
        b.close()
    pathlib.Path(out).write_text(json.dumps(series, ensure_ascii=False), encoding='utf-8')
    print('复刻版 flier 采样 %d 帧 -> %s' % (len(series), out))


if __name__ == '__main__':
    main()

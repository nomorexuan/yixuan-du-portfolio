#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把文本块的 min-height 从 px 换成 em（相对正文基准字号）。

原站窄屏时字号会从 36.29px 缩到 32px（clamp），文字块跟着变矮；
复刻版把 min-height 钉成 px，窄屏下块高不变，整页比原站高一截。
换成 em 后：1440 宽数值完全不变，窄屏随字号一起缩，和原站一致。
"""
import re
import sys
import pathlib

FS_1440 = 36.29   # clamp(32px, 2.55vw, 36.29px) 在 1440 宽时的取值


def convert(path):
    html = path.read_text(encoding='utf-8')
    out = []
    changed = 0
    def repl(m):
        nonlocal changed
        px = float(m.group(1))
        em = px / FS_1440
        changed += 1
        return 'min-height:%.3fem' % em
    html2 = re.sub(r'min-height:([\d.]+)px', repl, html)
    path.write_text(html2, encoding='utf-8')
    return changed


if __name__ == '__main__':
    for name in sys.argv[1:]:
        p = pathlib.Path(name)
        print('%-30s 转换 %d 处' % (p.name, convert(p)))

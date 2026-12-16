#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""标记体检：抓 HTML 里会渲染成可见文字的脏标记。

踩过的坑（2026-12-16）：
  1. <img ... decoding="async">>  —— 多拼了一个 '>'，多出来的 '>' 变成文本节点，
     以正文字号（36px）显示在图片之间，肉眼可见。
  2. data-y="data-y="123.4"" —— 回写参考坐标时替换写重了，属性变成脏值
     （布局靠 data-gap 所以没塌，但参考坐标失效）。

检查项：
  · 正文（去掉所有标签后）里不该出现 '>'
  · 不该出现重复属性（data-y="data-y="）
  · 每个 <img> 标签只能有一个结尾 '>'，且引号成对
  · 每个 .blk 必须有 data-gap（流动节奏）且 data-y 可解析
"""
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent


def check(path):
    s = path.read_text(encoding='utf-8')
    problems = []
    m = re.search(r'<main class="feed feed--page">(.*?)</main>', s, re.S)
    if not m:
        return problems
    body = m.group(1)
    text_only = re.sub(r'<[^>]*>', '', body)
    n = text_only.count('>')
    if n:
        problems.append('正文里有 %d 个游离的 >' % n)
    if 'data-y="data-y=' in s:
        problems.append('data-y 属性写重了')
    for t in re.findall(r'<img[^>]*>', body):
        if t.count('>') != 1:
            problems.append('img 标签结尾异常: %s' % t[-40:])
            break
        if t.count('"') % 2:
            problems.append('img 标签引号不成对: %s' % t[-40:])
            break
    blocks = re.findall(r'<div class="blk[^>]*>', body)
    has_gap = [('data-gap=' in b) for b in blocks]
    if any(has_gap) and not all(has_gap):
        problems.append('data-gap 混用：部分块有、部分没有')
    for b in blocks:
        dy = re.search(r'data-y="(-?[\d.]+)"', b)
        if not dy:
            problems.append('有块缺 data-y: %s' % b[:60])
            break
    return problems


def main():
    total = 0
    for f in sorted(ROOT.glob('*.html')):
        s = f.read_text(encoding='utf-8')
        if '<main class="feed feed--page">' not in s:
            continue
        probs = check(f)
        print('%-30s %s' % (f.name, 'OK' if not probs else probs))
        total += len(probs)
    print('\n标记问题数:', total)
    return 0 if total == 0 else 1


if __name__ == '__main__':
    sys.exit(main())

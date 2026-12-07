#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""把讲义中的选择题选项转成 tasks 环境, 方法框手写步骤转成 enumerate.

- 选项: example/exercise 内连续的 `A. ...` / `B. ...` / `C. ...` / `D. ...` 行 -> tasks
- 步骤: method 内 `步骤:` 之后连续的 `(1) ...` 行 -> enumerate

只处理这两种明确的块, 题面中的 ( ) / (1)(2) 分问与叙述中的编号不动.
幂等: 已是 tasks / enumerate 的块不会被重复转换.
"""
import argparse
import re
import sys
from pathlib import Path

OPT = re.compile(r'^([A-D])\.\s*(.*)$')
STEP = re.compile(r'^\((\d+)\)\s*(.*)$')
PROB_BEGIN = re.compile(r'^\\begin\{(example|exercise)\}')
PROB_END = re.compile(r'^\\end\{(example|exercise)\}')
METHOD_BEGIN = re.compile(r'^\\begin\{method\}')
METHOD_END = re.compile(r'^\\end\{method\}')


def convert_options(lines):
    out = []
    i = 0
    n = 0
    while i < len(lines):
        m = PROB_BEGIN.match(lines[i])
        if not m:
            out.append(lines[i]); i += 1; continue
        env = m.group(1)
        # 找到该题环境的结束
        j = i + 1
        depth = 1
        while j < len(lines):
            if PROB_BEGIN.match(lines[j]):
                depth += 1
            elif PROB_END.match(lines[j]):
                depth -= 1
                if depth == 0:
                    break
            j += 1
        if j >= len(lines):
            out.append(lines[i]); i += 1; continue
        block = lines[i:j + 1]
        # 在 block 内找连续 A B C D 行
        k = 1
        newblock = []
        while k < len(block) - 1:
            if OPT.match(block[k]):
                grp = []
                while k < len(block) - 1 and OPT.match(block[k]):
                    grp.append(OPT.match(block[k]).group(2))
                    k += 1
                # 仅当 A..D 至少 2 项且首项为 A 时转换
                if grp and len(grp) >= 2:
                    newblock.append(r'\begin{tasks}(2)')
                    for g in grp:
                        newblock.append(r'\task ' + g)
                    newblock.append(r'\end{tasks}')
                    n += 1
                else:
                    newblock.extend(['%s. %s' % (chr(65 + idx), g) for idx, g in enumerate(grp)])
            else:
                newblock.append(block[k]); k += 1
        # block[0] 是 \begin{...}, block[-1] 是 \end{...}
        out.append(block[0])
        out.extend(newblock)
        out.append(block[-1])
        i = j + 1
    return out, n


def convert_steps(lines):
    out = []
    i = 0
    n = 0
    while i < len(lines):
        if not METHOD_BEGIN.match(lines[i]):
            out.append(lines[i]); i += 1; continue
        j = i + 1
        while j < len(lines) and not METHOD_END.match(lines[j]):
            j += 1
        if j >= len(lines):
            out.append(lines[i]); i += 1; continue
        block = lines[i:j + 1]
        # 找 "步骤:" 行, 之后连续的 (n) 行转 enumerate
        newblock = []
        k = 0
        while k < len(block):
            if block[k].strip() == '步骤:':
                newblock.append(block[k]); k += 1
                grp = []
                while k < len(block) and STEP.match(block[k]):
                    grp.append(STEP.match(block[k]).group(2)); k += 1
                if grp:
                    newblock.append(r'\begin{enumerate}')
                    for g in grp:
                        newblock.append(r'\item ' + g)
                    newblock.append(r'\end{enumerate}')
                    n += 1
                continue
            newblock.append(block[k]); k += 1
        out.extend(newblock)
        i = j + 1
    return out, n


def add_preamble(text):
    if r'\usepackage{tasks}' in text:
        return text
    # 在 tasks 之前所需的 amsmath 之后插入
    anchor = r'\usepackage{booktabs,tabularx,xcolor,fancyhdr,hyperref}' + '\n'
    assert anchor in text, 'preamble anchor not found'
    add = (r'\usepackage{tasks}' + '\n'
           + r'\settasks{label=(\Alph*), label-width=2em, col-spaceX=1.5em}' + '\n')
    return text.replace(anchor, anchor + add, 1)


def main():
    ap = argparse.ArgumentParser(description='选择题选项转 tasks, 方法步骤转 enumerate (幂等)')
    ap.add_argument('tex', help='讲义 .tex 路径')
    args = ap.parse_args()
    path = Path(args.tex)
    text = path.read_text(encoding='utf-8').replace('\r\n', '\n')
    lines = text.splitlines()
    lines, no = convert_options(lines)
    lines, ns = convert_steps(lines)
    text = add_preamble('\n'.join(lines) + '\n')
    path.write_bytes(text.replace('\n', '\r\n').encode('utf-8'))
    print('converted %d option groups, %d step groups' % (no, ns))


if __name__ == '__main__':
    main()

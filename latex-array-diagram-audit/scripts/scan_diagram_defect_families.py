#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tikzcd 方向反向与常见工程缺陷族候选扫描器（清单器，非裁决器）。

支持匹配 \\ar[...] 与 \\arrow[...] 两种写法，并严格追踪 \\begin{tikzcd} /
\\end{tikzcd} 嵌套状态（跳过注释内容，避免首图之后的正文被误扫）。

  F1  \\ar[l] / \\arrow[l] 族    横向左指箭头。挂列反向高危。
  F2  无钩竖边族                u/d（含 uu/dd/uuu/ddd）既无 hook 也无
                                two heads/tail/equal/dashed/dotted/phantom。
  F3  顶点射出族                同一行同时出现 d[lu] 与 d[rl]（或 u[lu] 与 u[rl]）。
  F4  pgfkeys 未加花括号标签    引号标签内含未用 {...} 保护的 , / [ / ] / =。
  F5  未偏移同源同宿平行边      同一单元格内出现 >=2 条同向箭头且均无 shift/bend/out/in/phantom。
  F6  crossing over 绘制序预警  含 crossing over 但未使用 from= 延迟或未放在矩阵末尾。

输出候选清单（默认 markdown 表，--json 可选）。只做盘点，逐条仍须对照原稿裁定。

用法：
  python scan_diagram_defect_families.py chapters/ch16.tex
  python scan_diagram_defect_families.py ch.tex --lines 1872-3167 --json out.json
"""
import argparse
import io
import json
import re
import sys

# 统一匹配 \ar[...] 与 \arrow[...]，捕获选项内容（支持一层花括号嵌套）
CMD_OPT = re.compile(r'\\(?:arrow|ar)\s*\[((?:[^\]"{}]|\{[^{}]*\}|"[^"]*")*)\]')
F1_DIR = re.compile(r'^\s*l{1,3}(?:\s*$|,|\s+)')
F2_DIR = re.compile(r'^\s*((?:u|d){1,3})(?:\s*$|,|\s+)')
DIR_TOKEN = re.compile(r'^\s*([lrud]+)(?:\s*$|,|\s+)')
F3A = re.compile(r'\\(?:arrow|ar)\s*\[d[lu]\b')
F3B = re.compile(r'\\(?:arrow|ar)\s*\[d[rl]\b')
F3C = re.compile(r'\\(?:arrow|ar)\s*\[u[lu]\b')
F3D = re.compile(r'\\(?:arrow|ar)\s*\[u[rl]\b')
KEEP_STYLES = ('hook', 'two heads', 'tail', 'equal', 'dashed', 'dotted', 'phantom')
PARALLEL_EXEMPT = ('shift', 'bend', 'out=', 'in=', 'phantom', 'loop')
QUOTED_LABEL = re.compile(r'"([^"]*)"')
BEGIN_TIKZCD = re.compile(r'\\begin\{tikzcd\}')
END_TIKZCD = re.compile(r'\\end\{tikzcd\}')
ROW_BREAK = re.compile(r'\\\\')


def strip_comment(line):
    """去掉未转义的 % 及其后注释内容。"""
    i = 0
    while i < len(line):
        if line[i] == '%':
            bs = 0
            j = i - 1
            while j >= 0 and line[j] == '\\':
                bs += 1
                j -= 1
            if bs % 2 == 0:
                return line[:i]
        i += 1
    return line


def has_unbraced_pgfkeys_char(label):
    """检查引号标签内是否存在未在 {...} 内保护的 , [ ] =。"""
    depth = 0
    i = 0
    while i < len(label):
        ch = label[i]
        if ch == '\\':
            i += 2
            continue
        if ch == '{':
            depth += 1
        elif ch == '}':
            depth = max(0, depth - 1)
        elif depth == 0 and ch in ',[]=':
            return True
        i += 1
    return False


def _strip_leading_bracket_opt(text):
    """去掉开头成对平衡的可选参数 [...]（支持内部嵌套 [] 或 {}）。"""
    s = text.lstrip()
    if not s.startswith('['):
        return text
    depth = 0
    brace = 0
    i = 0
    while i < len(s):
        ch = s[i]
        if ch == '\\':
            i += 2
            continue
        if ch == '{':
            brace += 1
        elif ch == '}':
            brace = max(0, brace - 1)
        elif brace == 0:
            if ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    return s[i + 1:]
        i += 1
    return ''


def scan_lines(lines, lo=1, hi=10 ** 9):
    """扫描行列表，返回 {'F1': [...], ..., 'F6': [...]}。"""
    hits = {f'F{k}': [] for k in range(1, 7)}
    depth = 0
    env_id = 0
    cur_env_lines = []  # [(line_no, clean_line, raw_stripped)]

    def flush_env():
        if not cur_env_lines:
            return
        # 逐单元格检测 F5；记录所有箭头位置与最后一个非 crossing over 单元格/普通箭头的行号
        cell_arrows = []  # list of list per cell
        cur_cell = []
        crossing_hits = []
        last_base_pos = -1  # (line_idx, start_offset) 级别顺序序号
        order = 0
        for ln, cl, raw in cur_env_lines:
            # 按 & 或 \\ 切分单元格
            parts = re.split(r'(?<!\\)&|(?<!\\)\\\\', cl)
            for p_idx, part in enumerate(parts):
                for m in CMD_OPT.finditer(part):
                    opts = m.group(1)
                    if 'crossing over' in opts:
                        if lo <= ln <= hi:
                            crossing_hits.append((ln, order, m.group(0), opts))
                    else:
                        last_base_pos = order
                    order += 1
                    if lo <= ln <= hi:
                        dm = DIR_TOKEN.match(opts)
                        if dm and not any(k in opts for k in PARALLEL_EXEMPT):
                            cur_cell.append((ln, dm.group(1), m.group(0)))
                if p_idx < len(parts) - 1:
                    if len(cur_cell) >= 2:
                        cell_arrows.append(cur_cell)
                    cur_cell = []
                    # 非空的后续单元格边界视作矩阵基础内容
                    if parts[p_idx + 1].strip() and 'crossing over' not in parts[p_idx + 1]:
                        last_base_pos = order
                        order += 1
            if ROW_BREAK.search(cl):
                if len(cur_cell) >= 2:
                    cell_arrows.append(cur_cell)
                cur_cell = []
        if len(cur_cell) >= 2:
            cell_arrows.append(cur_cell)

        for cell in cell_arrows:
            by_dir = {}
            for ln, d, snip in cell:
                by_dir.setdefault(d, []).append((ln, snip))
            for d, items in by_dir.items():
                if len(items) >= 2:
                    hits['F5'].append((items[0][0], env_id, f'{d} x{len(items)}: ' + ' | '.join(s for _, s in items)))

        for ln, pos, snip, opts in crossing_hits:
            has_from = 'from=' in opts
            is_after_base = (pos > last_base_pos)
            if not has_from or not is_after_base:
                hits['F6'].append((ln, env_id, snip))

    for idx, raw_line in enumerate(lines, 1):
        clean = strip_comment(raw_line)
        begins = len(BEGIN_TIKZCD.findall(clean))
        ends = len(END_TIKZCD.findall(clean))

        if depth == 0 and begins == 0:
            continue

        if depth == 0 and begins > 0:
            env_id += 1
            depth += begins
            cur_env_lines = []
            # 去掉 \begin{tikzcd}[...] 头部，保留同行后续内容
            after = BEGIN_TIKZCD.split(clean, maxsplit=1)[1]
            # 去除成对平衡的可选参数 [...]
            after = _strip_leading_bracket_opt(after)
            if ends > 0:
                body = END_TIKZCD.split(after, maxsplit=1)[0]
                if lo <= idx <= hi:
                    _scan_line_patterns(body, raw_line.strip(), idx, env_id, hits)
                cur_env_lines.append((idx, body, raw_line.strip()))
                depth = max(0, depth - ends)
                if depth == 0:
                    flush_env()
                    cur_env_lines = []
            else:
                if lo <= idx <= hi:
                    _scan_line_patterns(after, raw_line.strip(), idx, env_id, hits)
                cur_env_lines.append((idx, after, raw_line.strip()))
            continue

        # 已在 tikzcd 环境内部
        if ends > 0:
            body = END_TIKZCD.split(clean, maxsplit=1)[0]
            if lo <= idx <= hi:
                _scan_line_patterns(body, raw_line.strip(), idx, env_id, hits)
            cur_env_lines.append((idx, body, raw_line.strip()))
            depth = max(0, depth + begins - ends)
            if depth == 0:
                flush_env()
                cur_env_lines = []
        else:
            depth += begins
            if lo <= idx <= hi:
                _scan_line_patterns(clean, raw_line.strip(), idx, env_id, hits)
            cur_env_lines.append((idx, clean, raw_line.strip()))

    # 若文件结束仍未闭合环境，仍执行一次汇总
    if cur_env_lines:
        flush_env()

    return hits


def _scan_line_patterns(clean, raw_stripped, idx, env_id, hits):
    for m in CMD_OPT.finditer(clean):
        opts = m.group(1)
        if F1_DIR.match(opts):
            hits['F1'].append((idx, env_id, raw_stripped))
        if F2_DIR.match(opts) and not any(s in opts for s in KEEP_STYLES):
            hits['F2'].append((idx, env_id, m.group(0)))
        for lm in QUOTED_LABEL.finditer(opts):
            if has_unbraced_pgfkeys_char(lm.group(1)):
                hits['F4'].append((idx, env_id, m.group(0)))
                break
    if (F3A.search(clean) and F3B.search(clean)) or (F3C.search(clean) and F3D.search(clean)):
        hits['F3'].append((idx, env_id, raw_stripped))


def main():
    ap = argparse.ArgumentParser(description='tikzcd defect-family candidate inventory')
    ap.add_argument('texfile')
    ap.add_argument('--lines', help='restrict to 1-based line range A-B')
    ap.add_argument('--json', dest='json_out', help='also write inventory as JSON')
    a = ap.parse_args()

    sys.stdout.reconfigure(encoding='utf-8')
    lo, hi = 1, 10 ** 9
    if a.lines:
        lo, hi = (int(x) for x in a.lines.split('-'))

    lines = io.open(a.texfile, encoding='utf-8').read().splitlines()
    hits = scan_lines(lines, lo, hi)

    out = {'file': a.texfile, 'lines': a.lines, 'candidates': {}}
    for fam in ('F1', 'F2', 'F3', 'F4', 'F5', 'F6'):
        out['candidates'][fam] = [
            {'line': i, 'env': e, 'snippet': s[:160]} for i, e, s in hits[fam]]
        print(f'\n## {fam}（{len(hits[fam])} 处候选）')
        for i, e, s in hits[fam][:200]:
            print(f'  L{i}  [图{e}]  {s.strip()[:120]}')
        if len(hits[fam]) > 200:
            print(f'  ... 其余 {len(hits[fam]) - 200} 条见 JSON')
    print('\n注：候选清单仅供逐条对照原稿裁定，不代表缺陷判定。')

    if a.json_out:
        io.open(a.json_out, 'w', encoding='utf-8', newline='\n').write(
            json.dumps(out, ensure_ascii=False, indent=2))
        print(f'json -> {a.json_out}')


if __name__ == '__main__':
    main()

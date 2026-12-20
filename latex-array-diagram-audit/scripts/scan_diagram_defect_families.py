#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""tikzcd 方向反向与常见工程缺陷族候选扫描器（清单器，非裁决器）。

支持匹配 \\ar[...] 与 \\arrow[...] 两种写法（含多行选项与多层嵌套花括号/方括号），
并严格追踪 \\begin{tikzcd} / \\end{tikzcd} 嵌套与同行多环境状态（跳过注释内容）。

  F1  \\ar[l] / \\arrow[l] 族    横向左指箭头。挂列反向高危。
  F2  无钩竖边族                u/d（含 uu/dd/uuu/ddd）既无 hook 也无
                                two heads/tail/equal/dashed/dotted/phantom 选项
                                （忽略引号标签文本内的同名单词）。
  F3  顶点射出族                同一行同时出现 dl 与 dr（或 ul 与 ur）。
  F4  pgfkeys 未加花括号标签    引号标签内含未用 {...} 保护的 , / [ / ] / =。
  F5  未偏移/同偏移平行边       同一单元格内同向（或显式同 from/to）出现 >=2 条
                                未区分偏移/弯曲的箭头（含复制粘贴相同 shift）。
  F6  crossing over 绘制序预警  含 crossing over 但未使用 from= 延迟或未放在
                                矩阵基础内容之后（忽略 trailing phantom 角标）。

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

F1_DIR = re.compile(r'^\s*l{1,3}(?:\s*$|,|\s+)')
F2_DIR = re.compile(r'^\s*((?:u|d){1,3})(?:\s*$|,|\s+)')
DIR_TOKEN = re.compile(r'^\s*([lrud]+)(?:\s*$|,|\s+)')
F3_DL = re.compile(r'^\s*dl\b')
F3_DR = re.compile(r'^\s*dr\b')
F3_UL = re.compile(r'^\s*ul\b')
F3_UR = re.compile(r'^\s*ur\b')
KEEP_STYLES = ('hook', 'two heads', 'tail', 'equal', 'dashed', 'dotted', 'phantom')
SHIFT_OPT = re.compile(r'\b(?:shift left|shift right|xshift|yshift|bend left|bend right|out|in|loop)\b(?:\s*=\s*[^,]+)?')
FROM_OPT = re.compile(r'(?:^|,)\s*from\s*=\s*([^,]+)')
TO_OPT = re.compile(r'(?:^|,)\s*to\s*=\s*([^,]+)')
CMD_HEAD = re.compile(r'\\(?:arrow|ar)(?![A-Za-z])\s*\[')
ENV_TOK = re.compile(r'\\(begin|end)\{tikzcd\}')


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


def _is_escaped(text, idx):
    bs = 0
    j = idx - 1
    while j >= 0 and text[j] == '\\':
        bs += 1
        j -= 1
    return bs % 2 == 1


def _strip_leading_bracket_opt(text):
    """去掉开头成对平衡的可选参数 [...]（支持内部嵌套 []、{} 和引号）。"""
    i = 0
    n = len(text)
    while i < n and text[i].isspace():
        i += 1
    if i >= n or text[i] != '[':
        return text, 0
    end = _find_matching_bracket(text, i)
    if end is None:
        return '', n
    return text[end:], end


def _find_matching_bracket(text, open_idx):
    """返回 open_idx 处 '[' 对应的 ']' 之后位置，未闭合返回 None。"""
    depth = 0
    brace = 0
    in_quote = False
    i = open_idx
    n = len(text)
    while i < n:
        ch = text[i]
        if ch == '\\' and not _is_escaped(text, i):
            i += 2
            continue
        if in_quote:
            if ch == '"' and not _is_escaped(text, i):
                in_quote = False
            i += 1
            continue
        if ch == '"':
            in_quote = True
        elif ch == '{':
            brace += 1
        elif ch == '}':
            brace = max(0, brace - 1)
        elif brace == 0:
            if ch == '[':
                depth += 1
            elif ch == ']':
                depth -= 1
                if depth == 0:
                    return i + 1
        i += 1
    return None


def iter_quoted_labels(opts):
    """返回选项中的引号标签内容（正确跳过转义引号 \\\"）。"""
    out = []
    i = 0
    n = len(opts)
    while i < n:
        if opts[i] == '"' and not _is_escaped(opts, i):
            j = i + 1
            while j < n:
                if opts[j] == '"' and not _is_escaped(opts, j):
                    out.append(opts[i + 1:j])
                    i = j
                    break
                j += 1
        i += 1
    return out


def split_top_level_options(opts):
    """按顶层逗号切分 pgfkeys 选项（忽略引号与花括号内的逗号）。"""
    parts = []
    start = 0
    brace = 0
    bracket = 0
    in_quote = False
    i = 0
    n = len(opts)
    while i < n:
        ch = opts[i]
        if ch == '\\' and not _is_escaped(opts, i):
            i += 2
            continue
        if in_quote:
            if ch == '"' and not _is_escaped(opts, i):
                in_quote = False
            i += 1
            continue
        if ch == '"':
            in_quote = True
        elif ch == '{':
            brace += 1
        elif ch == '}':
            brace = max(0, brace - 1)
        elif brace == 0:
            if ch == '[':
                bracket += 1
            elif ch == ']':
                bracket = max(0, bracket - 1)
            elif ch == ',' and bracket == 0:
                parts.append(opts[start:i].strip())
                start = i + 1
        i += 1
    tail = opts[start:].strip()
    if tail:
        parts.append(tail)
    return parts


def _strip_quoted_strings(opts):
    """将引号字符串内容清空，仅保留样式关键词与选项键名。"""
    out = []
    i = 0
    n = len(opts)
    while i < n:
        if opts[i] == '"' and not _is_escaped(opts, i):
            j = i + 1
            while j < n and not (opts[j] == '"' and not _is_escaped(opts, j)):
                j += 1
            out.append('""')
            i = j + 1
            continue
        out.append(opts[i])
        i += 1
    return ''.join(out)


def _has_keep_style(opts):
    """检查顶层选项是否包含 KEEP_STYLES 样式（不误判引号标签文本）。"""
    for tok in split_top_level_options(opts):
        key = _strip_quoted_strings(tok).split('=', 1)[0].strip()
        if key in KEEP_STYLES or any(key.startswith(s) and (len(key) == len(s) or key[len(s)] in "' ") for s in KEEP_STYLES):
            return True
    return False


def _style_signature(opts):
    """返回影响平行边几何分离的样式签名（规范化空白），phantom/loop 返回 None。"""
    clean_opts = split_top_level_options(opts)
    sigs = []
    for tok in clean_opts:
        key_val = _strip_quoted_strings(tok).strip()
        key = key_val.split('=', 1)[0].strip()
        if key in ('phantom', 'loop') or key.startswith('loop '):
            return None
        if key in ('shift left', 'shift right', 'xshift', 'yshift', 'bend left', 'bend right', 'out', 'in'):
            sigs.append(re.sub(r'\s+', ' ', key_val))
    return tuple(sorted(sigs))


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


def iter_arrow_cmds(text):
    """迭代 text 中所有平衡的 \\ar[...] / \\arrow[...]（支持多行与嵌套）。"""
    pos = 0
    while True:
        m = CMD_HEAD.search(text, pos)
        if not m:
            break
        open_idx = m.end() - 1
        end_idx = _find_matching_bracket(text, open_idx)
        if end_idx is None:
            pos = m.end()
            continue
        opts = text[open_idx + 1:end_idx - 1]
        yield m.start(), end_idx, opts, text[m.start():end_idx]
        pos = end_idx


def _split_top_level_cells(body):
    """按顶层 & 和 \\\\ 切分矩阵，返回 [(row_idx, col_idx, start_off, end_off)]。"""
    cells = []
    row = col = 0
    start = 0
    brace = 0
    bracket = 0
    env_depth = 0
    in_quote = False
    i = 0
    n = len(body)
    while i < n:
        ch = body[i]
        if in_quote:
            if ch == '\\' and not _is_escaped(body, i):
                i += 2
                continue
            if ch == '"' and not _is_escaped(body, i):
                in_quote = False
            i += 1
            continue
        if ch == '"':
            in_quote = True
            i += 1
            continue
        if ch == '\\':
            if body.startswith('\\begin{', i):
                env_depth += 1
                i += 7
                continue
            if body.startswith('\\end{', i):
                env_depth = max(0, env_depth - 1)
                i += 5
                continue
            if i + 1 < n and body[i + 1] == '\\' and brace == 0 and bracket == 0 and env_depth == 0:
                cells.append((row, col, start, i))
                row += 1
                col = 0
                i += 2
                # 跳过可选行距参数 [...]
                j = i
                while j < n and body[j].isspace():
                    j += 1
                if j < n and body[j] == '[':
                    end_opt = _find_matching_bracket(body, j)
                    if end_opt is not None:
                        i = end_opt
                start = i
                continue
            i += 2
            continue
        if ch == '{':
            brace += 1
        elif ch == '}':
            brace = max(0, brace - 1)
        elif brace == 0:
            if ch == '[':
                bracket += 1
            elif ch == ']':
                bracket = max(0, bracket - 1)
            elif ch == '&' and bracket == 0 and env_depth == 0:
                cells.append((row, col, start, i))
                col += 1
                start = i + 1
        i += 1
    cells.append((row, col, start, n))
    return cells


def _extract_tikzcd_envs(full_text):
    """基于 token 扫描提取所有顶层 \\begin{tikzcd}...\\end{tikzcd}（支持同行多环境）。"""
    envs = []
    depth = 0
    env_id = 0
    body_start = None
    for m in ENV_TOK.finditer(full_text):
        kind = m.group(1)
        if kind == 'begin':
            if depth == 0:
                env_id += 1
                _, consumed = _strip_leading_bracket_opt(full_text[m.end():])
                body_start = m.end() + consumed
            depth += 1
        else:
            if depth == 0:
                continue
            depth -= 1
            if depth == 0 and body_start is not None:
                envs.append((env_id, body_start, m.start()))
                body_start = None
    if depth > 0 and body_start is not None:
        envs.append((env_id, body_start, len(full_text)))
    return envs


def scan_lines(lines, lo=1, hi=10 ** 9):
    """扫描行列表，返回 {'F1': [...], ..., 'F6': [...]}。"""
    hits = {f'F{k}': [] for k in range(1, 7)}
    clean_lines = [strip_comment(r) for r in lines]
    full_text = '\n'.join(clean_lines)

    def lineno(off):
        return full_text.count('\n', 0, off) + 1

    def line_snippet(ln):
        if 1 <= ln <= len(lines):
            return lines[ln - 1].strip()
        return ''

    for env_id, b_start, b_end in _extract_tikzcd_envs(full_text):
        body = full_text[b_start:b_end]
        cells = _split_top_level_cells(body)
        # 逐单元格与跨单元格统计
        row_f3 = {}
        explicit_parallel = {}
        crossing_hits = []
        last_base_pos = -1
        order = 0

        for row_idx, col_idx, cs, ce in cells:
            cell_text = body[cs:ce]
            arrows = list(iter_arrow_cmds(cell_text))
            cell_parallel = {}
            for a_start, a_end, opts, snip in arrows:
                abs_off = b_start + cs + a_start
                ln = lineno(abs_off)
                clean_snip = re.sub(r'\s+', ' ', snip)
                non_quote = _strip_quoted_strings(opts)
                is_phantom = any(
                    tok.split('=', 1)[0].strip() == 'phantom'
                    for tok in split_top_level_options(non_quote)
                )
                is_crossing = 'crossing over' in non_quote

                if is_crossing:
                    if lo <= ln <= hi:
                        crossing_hits.append((ln, order, clean_snip, non_quote))
                elif not is_phantom:
                    last_base_pos = order
                order += 1

                if lo <= ln <= hi:
                    if F1_DIR.match(opts):
                        hits['F1'].append((ln, env_id, line_snippet(ln)))
                    if F2_DIR.match(opts) and not _has_keep_style(opts):
                        hits['F2'].append((ln, env_id, clean_snip))
                    for lbl in iter_quoted_labels(opts):
                        if has_unbraced_pgfkeys_char(lbl):
                            hits['F4'].append((ln, env_id, clean_snip))
                            break
                    flags = row_f3.setdefault(row_idx, [None, None, None, None])
                    if F3_DL.match(opts) and flags[0] is None:
                        flags[0] = ln
                    if F3_DR.match(opts) and flags[1] is None:
                        flags[1] = ln
                    if F3_UL.match(opts) and flags[2] is None:
                        flags[2] = ln
                    if F3_UR.match(opts) and flags[3] is None:
                        flags[3] = ln

                    sig = _style_signature(opts)
                    if sig is not None:
                        dm = DIR_TOKEN.match(opts)
                        if dm:
                            cell_parallel.setdefault((dm.group(1), sig), []).append((ln, clean_snip))
                        else:
                            fm = FROM_OPT.search(non_quote)
                            tm = TO_OPT.search(non_quote)
                            if fm and tm:
                                key = (fm.group(1).strip(), tm.group(1).strip(), sig)
                                explicit_parallel.setdefault(key, []).append((ln, clean_snip))

            # 非空单元格边界（排除纯 crossing over/phantom 的末尾占位）推进 last_base_pos
            if arrows:
                pass
            elif cell_text.strip():
                last_base_pos = order
                order += 1

            for (d, sig), items in cell_parallel.items():
                if len(items) >= 2:
                    tag = f'{d} x{len(items)}' + (f' [{", ".join(sig)}]' if sig else '')
                    hits['F5'].append((items[0][0], env_id, tag + ': ' + ' | '.join(s for _, s in items)))

        for (src, dst, sig), items in explicit_parallel.items():
            if len(items) >= 2:
                tag = f'{src}->{dst} x{len(items)}' + (f' [{", ".join(sig)}]' if sig else '')
                hits['F5'].append((items[0][0], env_id, tag + ': ' + ' | '.join(s for _, s in items)))

        for _, flags in sorted(row_f3.items()):
            if flags[0] is not None and flags[1] is not None:
                ln = min(flags[0], flags[1])
                hits['F3'].append((ln, env_id, line_snippet(ln)))
            elif flags[2] is not None and flags[3] is not None:
                ln = min(flags[2], flags[3])
                hits['F3'].append((ln, env_id, line_snippet(ln)))

        for ln, pos, snip, non_quote in crossing_hits:
            has_from = bool(FROM_OPT.search(non_quote))
            is_after_base = (pos > last_base_pos)
            if not has_from or not is_after_base:
                hits['F6'].append((ln, env_id, snip))

    return hits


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

    lines = io.open(a.texfile, encoding='utf-8-sig').read().splitlines()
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

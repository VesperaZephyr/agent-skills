#!/usr/bin/env python3
# -*- coding: utf-8 -*-
r"""
check_problem_fidelity.py - 讲义题面保真度机械比对 (voice.md §3.3, 纯 Python 标准库)

功能:
  从讲义 .tex 提取每道 example / exercise 的题干汉字与数字, 在指定的题源文本/OCR/真题文件
  中滑窗定位最相近片段, 计算汉字字符覆盖率与小问数, 标出覆盖率低于阈值 (默认 0.95)
  或疑似改写/合并小问的题目, 供人工逐字回核.

  2026-11-29 起把「题源没提供」与「题面被改写」分开报:
    LOW       —— 出处键在本次题源里查得到, 但汉字覆盖率低于阈值, 需逐字回核 (真正要改的)
    NO-SOURCE —— 出处键在本次题源里根本不存在 (例如只传了作业册索引, 却比对课件 P33),
                 此时覆盖率再低也说明不了问题, 只提示补题源, 不计入待改清单
  这一步是因为旧版对未覆盖的出处一律报 LOW, 一份 76 题的讲义会刷出 40 条假警报,
  Agent 会逐条去改本来正确的题面. 判 LOW 的前提是题源真的在手.

用法:
  python check_problem_fidelity.py 讲义.tex --source 教材OCR.md --source 真题.tex
  python check_problem_fidelity.py 讲义.tex --source 原卷.txt --threshold 0.95 --json fidelity.json
  python check_problem_fidelity.py 讲义.tex --source 作业原文.txt --source 课件台账.md --show-ok
"""

import argparse
import bisect
import json
import re
import sys
from collections import Counter
from pathlib import Path

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
SUBQ_TEX_RE = re.compile(r"\\item\b|\(\s*[1-9]\s*\)|（\s*[1-9]\s*）")
ENV_RE = re.compile(r"\\begin\{(example|exercise)\}(?:\[(.*?)\])?([\s\S]*?)\\end\{\1\}")

# 出处键: 从可选参数 [作业 5-计-7; 课件 P40] 里抽出可在题源语料检索的定位符.
# 只收有区分度的形态, 避免把「第十三章」「(2)」这类泛词当键, 否则任何语料都能"命中".
SRC_KEY_RES = (
    re.compile(r"\d{1,2}\s*-\s*[选填计证判答]\s*-?\s*\d{1,3}"),   # 作业 5-计-7, 13-填-13
    re.compile(r"\d{1,2}\s*-\s*\d{1,2}(?!\d)"),                     # 习题解答 13-12
    re.compile(r"[Pp]\.?\s*\d{2,3}"),                               # 课件 P40 / P114-115
    re.compile(r"(?:填空|选择|计算|判断|简答)\s*\d{1,3}"),            # B2真题 填空3
    re.compile(r"(?<![\d.])\d{4}(?![\d.])"),                        # 题库四位编号 3110
)

# 自标「变式 / 改编 / 仿」的题目与原题的差异是设计要求, 不属于题面失真, 单列 VARIANT
EXAM_TAG_RE = re.compile(r"(?P<year>20\d{2})\s*统考真题\s*第\s*(?P<number>\d+)\s*题")
EXAM_RECORD_RE = re.compile(r"(?m)^\[\[(20\d{2}-\d+)\]\][ \t]*$")
NON_PROSE_RE = re.compile(
    r"\\begin\{(tikzpicture|verbatim\*?|lstlisting|minted)\}[\s\S]*?\\end\{\1\}"
    r"|(?ms:^ *([~]{3,}|\x60{3,})[^\n]*\n.*?^ *\2[ \t]*$)"
    r"|!\[[^\]\n]*\]\([^\n]*\)"
)
VARIANT_RE = re.compile(r"变式|改编|仿")


def extract_keys(source_tag):
    """从出处的可选参数里抽出定位键 (去空白, 统一大小写除外), 保持出现顺序."""
    keys = []
    for rx in SRC_KEY_RES:
        for m in rx.finditer(source_tag or ""):
            k = re.sub(r"\s+", "", m.group(0))
            if k and k not in keys:
                keys.append(k)
    return keys


def strip_latex_noise(s):
    s = NON_PROSE_RE.sub("", s)
    s = re.sub(r"(?m)(?<!\\)%[^\n]*", "", s)
    s = re.sub(r"\\label\{[^}]*\}", "", s)
    s = re.sub(r"\\[a-zA-Z]+\*?", "", s)
    return s


def cjk_chars(s):
    return CJK_RE.findall(s)


def best_coverage(query_chars, corpus_chunks):
    """在分段后的题源语料中寻找覆盖率最高的窗口, 返回 (coverage, best_snippet)."""
    if not query_chars:
        return 1.0, ""
    q_cnt = Counter(query_chars)
    q_len = len(query_chars)
    best_cov = 0.0
    best_snip = ""

    for chunk_text, chunk_chars in corpus_chunks:
        if not chunk_chars:
            continue
        # 若段落本身长度在 2.5 倍以内, 直接算整段覆盖
        if len(chunk_chars) <= max(40, int(q_len * 2.5)):
            c_cnt = Counter(chunk_chars)
            hit = sum(min(v, c_cnt[k]) for k, v in q_cnt.items())
            cov = hit / float(q_len)
            if cov > best_cov:
                best_cov = cov
                best_snip = chunk_text[:120].replace("\n", " ")
            continue
        # 否则按窗口滑动 (步长 = max(8, q_len // 4))
        win = max(q_len + 10, int(q_len * 1.4))
        step = max(8, q_len // 4)
        for start in range(0, len(chunk_chars) - q_len + 1, step):
            sub = chunk_chars[start:start + win]
            c_cnt = Counter(sub)
            hit = sum(min(v, c_cnt[k]) for k, v in q_cnt.items())
            cov = hit / float(q_len)
            if cov > best_cov:
                best_cov = cov
                best_snip = "".join(sub[:80])
                if best_cov >= 0.999:
                    return best_cov, best_snip
    return best_cov, best_snip


def load_corpus_chunks(paths):
    chunks = []
    raw_texts = []
    for p in paths:
        raw = Path(p).read_bytes()
        text = raw.decode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8",
                          errors="replace").replace("\r\n", "\n")
        raw_texts.append(text)
        for para in re.split(r"\n\s*\n+", text):
            para = para.strip()
            if not para:
                continue
            chars = cjk_chars(strip_latex_noise(para))
            if chars:
                chunks.append((para, chars))
    return chunks, "\n".join(raw_texts)


def main():
    ap = argparse.ArgumentParser(description="讲义题面保真度机械比对 (voice.md §3.3)")
    ap.add_argument("tex", help="讲义 .tex 文件")
    ap.add_argument("--source", action="append", required=True,
                    help="题源文本/OCR/真题文件 (可多次指定)")
    ap.add_argument("--indexed-exams", action="store_true",
                    help="按独立行 [[YYYY-N]] 定位统考真题, 图或代码另列人工核对")
    ap.add_argument("--threshold", type=float, default=0.95,
                    help="汉字覆盖率告警阈值 (默认 0.95)")
    ap.add_argument("--show-ok", action="store_true",
                    help="同时列出通过核对的题目, 便于抽样复核")
    ap.add_argument("--json", dest="json_out", help="输出详细 JSON 报告")
    args = ap.parse_args()

    tex_path = Path(args.tex)
    if not tex_path.is_file():
        raise SystemExit("文件不存在: %s" % tex_path)
    for sp in args.source:
        if not Path(sp).is_file():
            raise SystemExit("题源文件不存在: %s" % sp)

    raw = tex_path.read_bytes()
    text = raw.decode("utf-8-sig" if raw.startswith(b"\xef\xbb\xbf") else "utf-8") \
              .replace("\r\n", "\n")
    line_starts = [0] + [m.end() for m in re.finditer("\n", text)]
    chunks, corpus_raw = load_corpus_chunks(args.source)
    corpus_norm = re.sub(r"\s+", "", corpus_raw)
    corpus_flat = corpus_norm.lower()

    indexed = {}
    if args.indexed_exams:
        for source in args.source:
            records = EXAM_RECORD_RE.split(Path(source).read_text(encoding="utf-8-sig"))
            for key, record in zip(records[1::2], records[2::2]):
                if key in indexed:
                    ap.error("重复的题源键 [[%s]]" % key)
                indexed[key] = record.strip()
        if not indexed:
            ap.error("--indexed-exams 要求题源包含独立行 [[YYYY-N]]")

    def key_known(keys):
        return any(k in corpus_norm or k.lower() in corpus_flat for k in keys)

    results = []
    flagged = no_source = ok = variant = 0
    for m in ENV_RE.finditer(text):
        env = m.group(1)
        opt = (m.group(2) or "").strip()
        body = m.group(3)
        line = bisect.bisect_right(line_starts, m.start())
        q_chars = cjk_chars(strip_latex_noise(body))
        subq_count = len(SUBQ_TEX_RE.findall(body))
        cov, snip = best_coverage(q_chars, chunks)
        keys = extract_keys(opt)
        covered = key_known(keys)
        manual_review = False
        exam = EXAM_TAG_RE.search(opt) if args.indexed_exams else None
        if exam:
            key = f"{exam['year']}-{int(exam['number'])}"
            keys = [key]
            covered = key in indexed
            if covered:
                source = indexed[key]
                manual_review = bool(NON_PROSE_RE.search(body) or NON_PROSE_RE.search(source))
                q_chars = cjk_chars(strip_latex_noise(NON_PROSE_RE.sub("", body)))
                clean = NON_PROSE_RE.sub("", source)
                cov, snip = best_coverage(q_chars, [(clean, cjk_chars(clean))])
            else:
                cov, snip = 0.0, ""
        # 未提供对应题源时覆盖率没有意义, 不判改写 (旧版在这里刷出大量假警报)
        if not covered:
            status = "NO-SOURCE"
            no_source += 1
        elif VARIANT_RE.search(opt):
            status = "VARIANT"
            variant += 1
        elif len(q_chars) >= 8 and cov < args.threshold:
            status = "LOW"
            flagged += 1
        else:
            status = "OK"
            ok += 1
        results.append({
            "line": line,
            "env": env,
            "source_tag": opt[:80],
            "source_keys": keys,
            "cjk_count": len(q_chars),
            "subq_markers": subq_count,
            "coverage": round(cov, 4),
            "status": status,
            "flagged": status == "LOW",
            "manual_review": manual_review,
            "matched_preview": snip[:80],
        })

    print("=== 题面保真度机械比对 ===")
    print("讲义: %s | 题源数: %d | 阈值: %.2f" % (tex_path, len(args.source), args.threshold))
    print("检测题目: %d 道 | 覆盖率不足需逐字回核: %d 道 | 通过: %d 道 | 自标变式: %d 道 | 题源未覆盖: %d 道"
          % (len(results), flagged, ok, variant, no_source))
    for r in results:
        if r["status"] == "LOW":
            print("  [LOW %.2f] L%d %s [%s] (汉字 %d, 分问标记 %d)" %
                  (r["coverage"], r["line"], r["env"], r["source_tag"] or "无出处",
                   r["cjk_count"], r["subq_markers"]))
    if args.show_ok:
        for r in results:
            if r["status"] == "OK":
                print("  [OK  %.2f] L%d %s [%s]" %
                      (r["coverage"], r["line"], r["env"], r["source_tag"] or "无出处"))
    if variant:
        print("\n  -- 自标变式 (与原题的差异属设计要求, 不计入待改清单) --")
        for r in results:
            if r["status"] == "VARIANT":
                print("  [VAR] L%d %s [%s] 覆盖率 %.2f" %
                      (r["line"], r["env"], r["source_tag"], r["coverage"]))
    if no_source:
        print("\n  -- 题源未覆盖 (不计入待改清单, 补上对应题源后重跑即可核) --")
        for r in results:
            if r["status"] == "NO-SOURCE":
                why = "无出处标注" if not r["source_keys"] else \
                      "键 %s 不在本次题源中" % "/".join(r["source_keys"])
                print("  [SKIP] L%d %s [%s] %s" %
                      (r["line"], r["env"], r["source_tag"] or "无出处", why))
    for r in results:
        if r["manual_review"]:
            print("  [人工核图/代码] L%d [%s]" % (r["line"], r["source_tag"]))
    if args.json_out:
        Path(args.json_out).write_text(
            json.dumps({"threshold": args.threshold, "total": len(results),
                        "flagged": flagged, "no_source": no_source, "ok": ok,
                        "variant": variant,
                        "items": results},
                       ensure_ascii=False, indent=2),
            encoding="utf-8")
        print("JSON 已写入: %s" % args.json_out)
    return 1 if flagged else 0


if __name__ == "__main__":
    sys.exit(main())

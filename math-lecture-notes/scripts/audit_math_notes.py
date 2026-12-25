#!/usr/bin/env python3
"""Static linter for Chinese mathematical lecture notes (LaTeX / AJbook).

Zero external dependencies (Python 3.8+ standard library only).

Checks performed:
  1. Residual fullwidth Chinese punctuation (。，：；（）) outside comments.
  2. ntheorem incompatibility: use of \\qedhere.
  3. Bare math ($...$) in sectioning titles without \\texorpdfstring.
  4. Unresolved \\ref / \\eqref targets across the scanned files.
  5. Long unstructured prose blocks outside theorem/proof/example environments.
  6. Common AI defensive / filler phrases.
  7. Awkward literal / machine-translated math terms (Analysis, Algebra, Topology).
  8. Untitled core theorem/definition/example environments (missing [...]).
  9. Single-line align* environments without alignment (&) or linebreaks (\\\\).
 10. Multi-item propositions/theorems whose proof lacks explicit item/block markers.
 11. Pervasive missing spaces between CJK characters and inline $...$ math.
 12. Dunhao (、) misused directly between math formulas ($...$、$...$).
 13. Cross-file / intra-file terminology inconsistency (e.g. 共变函子 vs 协变函子).
 14. Telegraphic choppy prose (consecutive stub sentences lacking logical flow).
 15. Blank line immediately before display math (\\[).
 16. Manual QED symbols (\\square, \\blacksquare, \\qed) clashing with ntheorem \\openbox.
 17. Theorem/example/proof environment immediately followed by block env or \\[ (ntheorem header layout break).
 18. Inline proof markers inside example environments.
 19. Non-\\mathsf concrete category macros (\\operatorname{Arr/Comp/Sh/Alg/...}, \\mathbf{Ab}, \\mathcal M_R).
 20. Excessive \\subsection count (>6) inside a single \\section.
 21. Cross-file / intra-file operator notation mixing (e.g. \\ker vs \\Ker, \\coker/\\operatorname{cok} vs \\Coker, \\coim vs \\Coim, \\im vs \\operatorname{Im}) without enforcing a single school.

Usage:
  python audit_math_notes.py path/to/chapter1.tex
  python audit_math_notes.py path/to/notes_dir --strict
  python audit_math_notes.py path/to/notes_dir --json
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Set, Tuple

SKIP_FILENAMES = {
    "coverpage.tex",
    "font-setup-open.tex",
    "font-setup-hep.tex",
    "titles-setup.tex",
}

SKIP_DIR_NAMES = {
    "archive",
    "review",
    "tools",
    "build",
    "figures",
    ".git",
    "__pycache__",
}

STRUCTURED_ENVS = {
    "definition",
    "definition-proposition",
    "definition-theorem",
    "definition-corollary",
    "lemma",
    "proposition",
    "theorem",
    "corollary",
    "hypothesis",
    "conjecture",
    "conclusion",
    "example",
    "remark",
    "caution",
    "convention",
    "exercise",
    "Exercises",
    "proof",
    "solution",
    "wenxintishi",
    "tikzpicture",
    "tikzcd",
    "center",
    "figure",
    "table",
    "align",
    "align*",
    "equation",
    "equation*",
    "itemize",
    "enumerate",
    "compactenum",
}

TITLED_CORE_ENVS = {
    "definition",
    "definition-proposition",
    "definition-theorem",
    "definition-corollary",
    "lemma",
    "proposition",
    "theorem",
    "corollary",
    "example",
}

PROVED_ENVS = {
    "theorem",
    "proposition",
    "corollary",
    "lemma",
    "definition-proposition",
    "definition-theorem",
    "definition-corollary",
}

FULLWIDTH_PUNCT_RE = re.compile(r"[。，：；（）]")
SECTION_TITLE_RE = re.compile(
    r"\\(?:chapter|section|subsection|subsubsection)\*?(?:\[[^\]]*\])?\{(.*)\}"
)
LABEL_RE = re.compile(r"\\label\{([^}]+)\}")
REF_RE = re.compile(r"\\(?:eq)?ref\{([^}]+)\}")
BEGIN_ENV_RE = re.compile(r"\\begin\{([^}]+)\}")
END_ENV_RE = re.compile(r"\\end\{([^}]+)\}")
BEGIN_ENV_WITH_OPT_RE = re.compile(r"\\begin\{([^}]+)\}(\s*\[)?")
CJK_MATH_TOUCH_RE = re.compile(r"[\u4e00-\u9fff]\$[^$\n]+\$|\$[^$\n]+\$[\u4e00-\u9fff]")
MATH_DUNHAO_RE = re.compile(r"\$[^$\n]+\$、\$[^$\n]+\$")
CJK_CHAR_RE = re.compile(r"[\u4e00-\u9fff]")
INLINE_MATH_RE = re.compile(r"\$[^$\n]*\$")
LATEX_CMD_RE = re.compile(r"\\[a-zA-Z]+(?:\[[^\]]*\])?(?:\{[^}]*\})*")

# Flag editorial framing, not arbitrary negations or conditional clauses.
DEFENSIVE_HEDGE_PATTERNS = [
    re.compile(r"(?:严格来说|严格地说|准确地说|准确来说)(?=[,，:\s：])"),
    re.compile(r"(?:这里|此处|在此)(?:暂|就)?不(?:再|作详细)?展开|限于篇幅|(?:请)?读者(?:需|须|可|请)?自行(?:验证|证明|检验)|留给读者(?:自行)?(?:自证|验证|证明|检验)"),
    re.compile(r"(?:这|上述结论)并不意味着(?:我们|就可以|可以简单|可以随意)|不能简单地(?:认为|理解为|下结论|断言)"),
    re.compile(r"仅为直觉|仅作直观说明|(?:严格)?证明(?:略去|从略)(?=[.,，。;；\s]|$)|在没有额外假设的情况下[,， ]*(?:我们)?(?:应谨慎|需谨慎|不宜轻易|不能贸然)"),
    re.compile(r"(?:为了?)?严谨起见|为避免误解|在某种意义下"),
]

AI_FILLER_PATTERNS = [
    "需要注意的是",
    "值得注意的是",
    "总的来说",
    "综上所述",
    "由此可见，",
    "由此可见,",
    "极其重要",
    "奠定了坚实的基础",
    "奠定了基础",
    "具体情况需要结合",
    "需要结合具体情况",
]

AWKWARD_MATH_TERMS = [
    # Analysis / Probability
    ("保存均值", "保持均值"),
    ("保存期望", "保持期望"),
    ("保存测度", "保持测度"),
    ("保存内积", "保持内积"),
    ("保存范数", "保持范数"),
    ("保存定向", "保持定向"),
    ("保存概率", "保持概率"),
    ("有限可加内容", "有限可加集函数/容度"),
    ("闭单位区间", "闭区间 [0, 1] 或 [0, 1]"),
    # Algebra / Topology / Geometry
    ("识别为", "等同于 / 视为 / 给出同构或双射 (避免直译 identify with)"),
    ("的底集", "作为集合 / 底层集合 (避免生硬直译 underlying set)"),
    ("有限群完备化", "射影有限完备化 / 投射有限完备化 (避免 profinite completion 歧义)"),
    ("前复合", "右复合 (或直接写出复合公式)"),
    ("后复合", "左复合 (或直接写出复合公式)"),
    ("共同出发对象", "公共出发对象 / 始对象 (或从可表函子表述)"),
]

AWKWARD_REGEX_TERMS = [
    (
        re.compile(r"(?:把|将)[^。\.\n]{1,28}送到"),
        "直译 'send ... to ...' ('把/将...送到...')；数学讲义请改用 '映到 / 映为 / 对应于'",
    ),
    (
        re.compile(r"我们写\s*(?:\\[\(\[]|\$|[A-Za-z])"),
        "直译 'we write ...'；数学中文请改用 '记 / 令 / 写作 / 写下'",
    ),
    (
        re.compile(r"湮没"),
        "机翻腔 'vanish'；数学中文请依语境改用 '为零 / 恒为零 / 消没 / 在无穷远处消失(消没)'",
    ),
    (
        re.compile(r"尊重(?:该|这个|此|其|乘法|加法|运算|结构|作用|群作用|度量|拓扑|关系|分次|滤过|相容)"),
        "直译 'respect'；数学中文请改用 '保持 / 与……相容'",
    ),
    (
        re.compile(r"表现良好"),
        "直译 'well-behaved'；数学中文请改用 '性质良好 / 良态'",
    ),
    (
        re.compile(r"直到一个(?:同构|常数|符号|同伦|单位|标量)"),
        "直译 'up to'；数学中文请改用 '在……意义下唯一 / 相差……'",
    ),
    (
        re.compile(r"观察到"),
        "直译 'observe'；数学中文通常用 '注意到'",
    ),
    (
        re.compile(r"虐待记号|虐待符号"),
        "直译 'abuse of notation'；请改用 '滥用记号'",
    ),
    (
        re.compile(r"在.{1,15}的条款中"),
        "直译 'in terms of'；请改用 '用……表示 / 依……表出'",
    ),
    (
        re.compile(r"不损失一般性|没有一般性损失"),
        "直译 'without loss of generality'；请改用 '不失一般性 / 不妨设'",
    ),
    (
        re.compile(r"承认(?:一个)?(?:分解|剖分|度量|结构|扩张|提升|表示)"),
        "直译 'admit'；请改用 '允许 / 具有 / 存在'",
    ),
    (
        re.compile(r"享受.{1,12}性质"),
        "直译 'enjoy'；请改用 '具有 / 满足'",
    ),
    (
        re.compile(r"它可以被证明|容易被证明|被定义为是"),
        "直译英文被动语态；请改用 '可证 / 易证 / 定义为'",
    ),
]

EPONYMOUS_TRANSLITERATION_PATTERNS = [
    (
        re.compile(
            r"(?:阿贝尔|希尔伯特|巴拿赫|黎曼|欧几里得|诺特|阿廷|伽罗瓦|布尔|勒贝格|"
            r"傅里叶|拉普拉斯|柯西|欧拉|高斯|庞加莱|嘉当|雅可比|狄利克雷|费马|韦伊|"
            r"塞尔|德拉姆|博雷尔|拉格朗日|哈密顿|埃尔米特|厄米|莫尔斯|舒尔|魏尔斯特拉斯|"
            r"康托尔|豪斯多夫|乌雷松|蒂茨|里斯|弗雷歇|索伯列夫|施瓦茨|格林|斯托克斯|"
            r"闵可夫斯基|克罗内克|戴德金|霍普夫|格罗滕迪克|霍奇|弗罗贝尼乌斯|扎里斯基|"
            r"外尔|卡拉比|阿蒂亚|阿基米德)"
            r"(?:空间|群|环|域|模|层|簇|概形|流形|范畴|代数|定理|引理|命题|推论|猜想|"
            r"公式|方程|不等式|算子|矩阵|映射|变换|积分|测度|拓扑|度量|范数|序列|级数|"
            r"多项式|函数|分解|对偶|上同调|同调|纤维|丛|类|数|特征|结构|核|几何|赋值|"
            r"理想|整环|子群|自同构|同态|扩张|表示|谱|过程|问题|悖论|原理|判别法|条件|"
            r"形式|型|括号|导数|乘子|量|曲率|联络|示性数|指标|零点|基|展开|逼近|插值|"
            r"分布|法则|定律)"
        ),
        "数学专有名词中音译了外文数学家姓氏；请保留拉丁姓氏原形 (如 'Hilbert 空间', 'Banach 空间', 'Riesz 表示定理', 'Grothendieck 群', 'Hodge 猜想', 'Abel 群')",
    ),
    (
        re.compile(r"李(?:群|代数|括号|导数|环|超代数|子代数|双代数|理想)"),
        "数学专有名词中音译了 'Lie'；请改用 'Lie 群 / Lie 代数 / Lie 括号 / Lie 导数'",
    ),
    (
        re.compile(r"\bAbelian\s*(?:群|范畴|簇)"),
        "中文行文请用姓氏原形 'Abel 群 / Abel 范畴 / Abel 簇'",
    ),
    (
        re.compile(r"欧氏(?:空间|拓扑|直线|平面|度量|几何|范数|算法|距离)"),
        "数学专有名词中请保留姓氏原形 'Euclid 空间 / Euclid 拓扑 / Euclid 直线 / Euclid 平面'",
    ),
]

NON_MATHSF_CAT_RE = re.compile(
    r"\\operatorname\{(?:Arr|Comp|Sh|Alg|Set|Mod|Grp|Ab|Ring|Top|Vect|Cat)\}|\\mathbf\{Ab\}|\\mathcal\s*M_R\b"
)
MANUAL_QED_RE = re.compile(r"\\square\b|\\blacksquare\b|\\qed\b")
IMMEDIATE_BLOCK_RE = re.compile(
    r"\\begin\{(?:definition|definition-proposition|definition-theorem|definition-corollary|"
    r"theorem|proposition|lemma|corollary|example|remark|proof)\}"
    r"(?:\[[^\]]*\])?(?:\s*\\label\{[^}]*\})*\s*"
    r"(?:\\begin\{(?:center|enumerate|itemize|tabular|adjustbox|tikzcd|tikzpicture)\}|\\\[)"
)
EXAMPLE_ENV_RE = re.compile(r"\\begin\{example\}(?:\[[^\]]*\])?([\s\S]*?)\\end\{example\}")
INLINE_PROOF_MARKER_RE = re.compile(
    r"(?:\{\\heiti\s*(?:证明|反证)|\\textbf\{(?:证明|反证)|^\s*(?:证明|反证)\s*[:：.])",
    re.MULTILINE,
)

TERM_CONSISTENCY_PAIRS: List[Tuple[str, str]] = [
    ("共变函子", "协变函子"),
    ("反变函子", "逆变函子"),
    ("射影有限", "投射有限"),
    ("原像", "原象"),
]

# Soft consistency check: either style is valid, but mixing both in one project triggers a warning.
OPERATOR_CONSISTENCY_GROUPS: List[Tuple[str, re.Pattern, re.Pattern, str]] = [
    (
        "ker",
        re.compile(r"\\ker(?![a-zA-Z])|\\operatorname\{ker\}"),
        re.compile(r"\\Ker(?![a-zA-Z])|\\operatorname\{Ker\}"),
        "lowercase \\ker / \\operatorname{ker} vs capitalized \\Ker / \\operatorname{Ker}",
    ),
    (
        "coker",
        re.compile(r"\\coker(?![a-zA-Z])|\\operatorname\{(?:coker|cok)\}"),
        re.compile(r"\\Coker(?![a-zA-Z])|\\operatorname\{(?:Coker|Cok)\}"),
        "lowercase \\coker / \\operatorname{cok} vs capitalized \\Coker / \\operatorname{Cok}",
    ),
    (
        "coim",
        re.compile(r"\\coim(?![a-zA-Z])|\\operatorname\{coim\}"),
        re.compile(r"\\Coim(?![a-zA-Z])|\\operatorname\{Coim\}"),
        "lowercase \\coim / \\operatorname{coim} vs capitalized \\Coim / \\operatorname{Coim}",
    ),
    (
        "im",
        re.compile(r"\\im(?![a-zA-Z])|\\operatorname\{im\}"),
        re.compile(r"\\operatorname\{Im\}"),
        "lowercase \\im / \\operatorname{im} vs capitalized \\operatorname{Im}",
    ),
]

PROOF_BLEED_PREFIXES = (
    "这也给出",
    "这同样给出",
    "另一证明",
    "顺便指出",
    "顺带说明",
)

LOGICAL_CONNECTIVES_RE = re.compile(
    r"(从而|于是|因此|因而|故|由于|因为|既然|进而|然而|反之|另一方面|特别地|等价地|结合|由此)"
)


@dataclass
class Issue:
    file: str
    line: int
    severity: str  # "ERROR" or "WARNING"
    code: str
    message: str


def strip_comment(line: str) -> str:
    """Remove unescaped LaTeX % comments from a single line."""
    escaped = False
    for idx, ch in enumerate(line):
        if ch == "\\" and not escaped:
            escaped = True
            continue
        if ch == "%" and not escaped:
            return line[:idx]
        escaped = False
    return line


def should_skip_path(path: Path, root: Path) -> bool:
    rel_parts = path.relative_to(root).parts[:-1]
    for part in rel_parts:
        if part.lower() in SKIP_DIR_NAMES or part.startswith(".") or part.startswith("_"):
            return True
    return path.name.lower() in SKIP_FILENAMES


def collect_tex_files(paths: Iterable[str]) -> List[Path]:
    result: List[Path] = []
    seen: Set[Path] = set()
    for raw in paths:
        p = Path(raw)
        if p.is_file() and p.suffix == ".tex":
            rp = p.resolve()
            if rp not in seen:
                seen.add(rp)
                result.append(p)
        elif p.is_dir():
            for child in sorted(p.rglob("*.tex")):
                if should_skip_path(child, p):
                    continue
                text = child.read_text(encoding="utf-8", errors="ignore")
                if "\\documentclass" in text and "\\section" not in text and "\\chapter" not in text:
                    continue
                rp = child.resolve()
                if rp not in seen:
                    seen.add(rp)
                    result.append(child)
    return result


def check_telegraphic_paragraph(
    file_str: str, start_line: int, para_text: str
) -> List[Issue]:
    """Detect telegraphic choppy prose (clusters of very short sentences lacking connectives)."""
    # Replace inline math with a token so math-heavy sentences are weighted fairly
    cleaned = INLINE_MATH_RE.sub(" <M> ", para_text)
    cleaned = LATEX_CMD_RE.sub(" ", cleaned)
    # Split on sentence-ending period followed by space or end-of-string
    raw_sentences = [s.strip() for s in re.split(r"\.(?:\s+|$)", cleaned) if s.strip()]
    # Drop trailing clause ending in ':' (introduces a display equation/diagram, not a standalone stub)
    if raw_sentences and raw_sentences[-1].endswith(":"):
        raw_sentences.pop()
    # Keep only sentences containing substantial Chinese prose (>= 3 CJK chars)
    sentences = [s for s in raw_sentences if len(CJK_CHAR_RE.findall(s)) >= 3]
    if len(sentences) < 4:
        return []

    eff_lengths = [
        len(CJK_CHAR_RE.findall(s)) + 2 * s.count("<M>") for s in sentences
    ]
    avg_eff = sum(eff_lengths) / len(eff_lengths)
    connective_hits = sum(1 for s in sentences if LOGICAL_CONNECTIVES_RE.search(s))
    connective_ratio = connective_hits / len(sentences)

    # Track longest run of short stub sentences (effective length <= 22)
    max_short_run = 0
    cur_run = 0
    for length in eff_lengths:
        if length <= 22:
            cur_run += 1
            if cur_run > max_short_run:
                max_short_run = cur_run
        else:
            cur_run = 0

    is_choppy_4 = (
        len(sentences) == 4
        and max_short_run >= 4
        and avg_eff <= 18.5
        and connective_ratio <= 0.30
    )
    is_choppy_5plus = (
        len(sentences) >= 5
        and (
            (max_short_run >= 5 and avg_eff <= 22.0 and connective_ratio < 0.55)
            or (max_short_run >= 4 and avg_eff <= 19.5 and connective_ratio < 0.50)
        )
    )

    if is_choppy_4 or is_choppy_5plus:
        return [
            Issue(
                file=file_str,
                line=start_line,
                severity="WARNING",
                code="TELEGRAPHIC_CHOPPY_PROSE",
                message=(
                    f"Paragraph contains {len(sentences)} sentences with a run of "
                    f"{max_short_run} short sentences (avg effective length {avg_eff:.1f}, "
                    f"connective ratio {connective_ratio:.2f}); "
                    f"consider merging into natural mathematical compound sentences."
                ),
            )
        ]
    return []


def audit_files(files: List[Path], max_prose_lines: int = 8) -> List[Issue]:
    issues: List[Issue] = []
    defined_labels: Set[str] = set()
    used_refs: List[tuple[str, int, str]] = []
    # Track term occurrences across all scanned files: term -> (count, first_file, first_line)
    term_hits: Dict[str, List[Tuple[str, int]]] = {
        term: [] for pair in TERM_CONSISTENCY_PAIRS for term in pair
    }
    op_lower_hits: Dict[str, List[Tuple[str, int]]] = {name: [] for name, _, _, _ in OPERATOR_CONSISTENCY_GROUPS}
    op_upper_hits: Dict[str, List[Tuple[str, int]]] = {name: [] for name, _, _, _ in OPERATOR_CONSISTENCY_GROUPS}

    for path in files:
        text = path.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        env_stack: List[str] = []
        prose_run = 0
        prose_start = 0
        in_display_math = False
        cjk_touch_count = 0
        cjk_touch_first_line = 0

        # Track align* blocks and multi-item statement -> proof alignment
        in_align_star = False
        align_start_line = 0
        align_lines: List[str] = []

        last_stmt_items = 0
        in_proved_env = False
        current_stmt_items = 0
        in_proof = False
        proof_start_line = 0
        proof_lines: List[str] = []

        # Track contiguous prose paragraphs for telegraphic choppy-sentence check
        para_lines: List[str] = []
        para_start = 0

        def flush_paragraph() -> None:
            nonlocal para_lines, para_start
            if para_lines:
                issues.extend(
                    check_telegraphic_paragraph(
                        str(path), para_start, " ".join(para_lines)
                    )
                )
                para_lines = []
                para_start = 0

        # Multi-line / file-level structural checks (blank lines before \[, env-immediate blocks, inline proofs in examples, excessive subsections)
        code_lines = [strip_comment(l) for l in lines]
        code_text = "\n".join(code_lines)

        for idx in range(1, len(code_lines)):
            if code_lines[idx].lstrip().startswith(r"\[") and not code_lines[idx - 1].strip():
                issues.append(
                    Issue(
                        file=str(path),
                        line=idx + 1,
                        severity="WARNING",
                        code="BLANK_BEFORE_DISPLAY",
                        message="Blank line immediately before \\[ creates an extra paragraph gap; remove it.",
                    )
                )

        for m in IMMEDIATE_BLOCK_RE.finditer(code_text):
            ln = code_text[: m.start()].count("\n") + 1
            issues.append(
                Issue(
                    file=str(path),
                    line=ln,
                    severity="WARNING",
                    code="ENV_IMMEDIATE_BLOCK",
                    message="Theorem/example/proof env is immediately followed by a block env or \\[; add a short lead-in line to avoid ntheorem header distortion.",
                )
            )

        for m in EXAMPLE_ENV_RE.finditer(code_text):
            if INLINE_PROOF_MARKER_RE.search(m.group(1)):
                ln = code_text[: m.start()].count("\n") + 1
                issues.append(
                    Issue(
                        file=str(path),
                        line=ln,
                        severity="WARNING",
                        code="INLINE_PROOF_IN_EXAMPLE",
                        message="Proof/verification marker found inside example environment; move it to a standalone \\begin{proof}...\\end{proof} after \\end{example}.",
                    )
                )

        sec_sub_count = 0
        sec_start_line = 0
        for idx, cl in enumerate(code_lines, start=1):
            s = cl.strip()
            if re.match(r"^\\section\*?\{", s):
                if sec_sub_count > 6:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=sec_start_line,
                            severity="WARNING",
                            code="EXCESSIVE_SUBSECTIONS",
                            message=f"Section has {sec_sub_count} subsections (>6); prune single-example/definition subsections and rely on environment [Title].",
                        )
                    )
                sec_sub_count = 0
                sec_start_line = idx
            elif re.match(r"^\\subsection\*?\{", s):
                sec_sub_count += 1
        if sec_sub_count > 6:
            issues.append(
                Issue(
                    file=str(path),
                    line=sec_start_line,
                    severity="WARNING",
                    code="EXCESSIVE_SUBSECTIONS",
                    message=f"Section has {sec_sub_count} subsections (>6); prune single-example/definition subsections and rely on environment [Title].",
                )
            )

        for lineno, raw_line in enumerate(lines, start=1):
            code = strip_comment(raw_line)
            stripped = code.strip()

            # Collect labels & refs
            for m in LABEL_RE.finditer(code):
                defined_labels.add(m.group(1).strip())
            for m in REF_RE.finditer(code):
                used_refs.append((str(path), lineno, m.group(1).strip()))

            # Collect cross-file terminology pair hits
            for term in term_hits:
                if term in code:
                    term_hits[term].append((str(path), lineno))
            # Collect operator-casing consistency hits (flexible: either form is fine alone)
            for op_name, low_re, up_re, _ in OPERATOR_CONSISTENCY_GROUPS:
                if low_re.search(code):
                    op_lower_hits[op_name].append((str(path), lineno))
                if up_re.search(code):
                    op_upper_hits[op_name].append((str(path), lineno))

            # 1. Fullwidth Chinese punctuation check
            punct_matches = FULLWIDTH_PUNCT_RE.findall(code)
            if punct_matches:
                unique = "".join(sorted(set(punct_matches)))
                issues.append(
                    Issue(
                        file=str(path),
                        line=lineno,
                        severity="ERROR",
                        code="FULLWIDTH_PUNCT",
                        message=f"Found fullwidth Chinese punctuation: {unique}",
                    )
                )

            # 2. ntheorem \qedhere and manual QED symbols
            if r"\qedhere" in code:
                issues.append(
                    Issue(
                        file=str(path),
                        line=lineno,
                        severity="ERROR",
                        code="NTHEOREM_QEDHERE",
                        message="\\qedhere is undefined under ntheorem (AJbook.cls); remove it.",
                    )
                )
            if MANUAL_QED_RE.search(code):
                issues.append(
                    Issue(
                        file=str(path),
                        line=lineno,
                        severity="WARNING",
                        code="MANUAL_QED_SYMBOL",
                        message="Manual QED symbol (\\square/\\blacksquare/\\qed) found; rely on ntheorem's automatic \\openbox at \\end{proof}.",
                    )
                )
            cat_m = NON_MATHSF_CAT_RE.search(code)
            if cat_m:
                issues.append(
                    Issue(
                        file=str(path),
                        line=lineno,
                        severity="WARNING",
                        code="CATEGORY_NOT_MATHSF",
                        message=f"Concrete category '{cat_m.group(0)}' should use \\mathsf{{...}} (e.g. \\mathsf{{Set}}, \\mathsf{{Mod}}_R, \\mathsf{{Arr}}, \\mathsf{{Comp}}).",
                    )
                )

            # 3. Bare math in sectioning titles without \texorpdfstring
            sec_m = SECTION_TITLE_RE.search(code)
            if sec_m:
                title_body = sec_m.group(1)
                cleaned = re.sub(r"\\texorpdfstring\{[^}]*\}\{[^}]*\}", "", title_body)
                if "$" in cleaned or r"\(" in cleaned:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=lineno,
                            severity="WARNING",
                            code="TITLE_BARE_MATH",
                            message="Section title contains bare math without \\texorpdfstring (breaks PDF bookmarks).",
                        )
                    )

            # 4. AI filler / defensive phrases & awkward machine-translated math terms
            for pattern in DEFENSIVE_HEDGE_PATTERNS:
                if match := pattern.search(code):
                    issues.append(Issue(
                        file=str(path), line=lineno, severity="WARNING",
                        code="DEFENSIVE_HEDGE",
                        message=f"Potential defensive phrasing: '{match.group()}'. Preserve necessary hypotheses and supply omitted reasoning.",
                    ))
            for phrase in AI_FILLER_PATTERNS:
                if phrase in code:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=lineno,
                            severity="WARNING",
                            code="AI_FILLER",
                            message=f"Potential AI filler/defensive phrase detected: '{phrase}'",
                        )
                    )
            for bad, good in AWKWARD_MATH_TERMS:
                if bad in code:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=lineno,
                            severity="WARNING",
                            code="AWKWARD_MATH_TERM",
                            message=f"Awkward/literal translation '{bad}'; prefer '{good}'.",
                        )
                    )
            for regex, msg in AWKWARD_REGEX_TERMS:
                if regex.search(code):
                    issues.append(
                        Issue(
                            file=str(path),
                            line=lineno,
                            severity="WARNING",
                            code="AWKWARD_MATH_TERM",
                            message=msg,
                        )
                    )
            for regex, msg in EPONYMOUS_TRANSLITERATION_PATTERNS:
                m_ep = regex.search(code)
                if m_ep:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=lineno,
                            severity="WARNING",
                            code="EPONYMOUS_TRANSLITERATION",
                            message=f"'{m_ep.group(0)}': {msg}",
                        )
                    )
            if MATH_DUNHAO_RE.search(code):
                issues.append(
                    Issue(
                        file=str(path),
                        line=lineno,
                        severity="WARNING",
                        code="MATH_DUNHAO_MISUSE",
                        message="Dunhao '、' used directly between math formulas; use ', ' or '与' instead.",
                    )
                )

            if in_proof and stripped.startswith(PROOF_BLEED_PREFIXES):
                issues.append(
                    Issue(
                        file=str(path),
                        line=lineno,
                        severity="WARNING",
                        code="PROOF_EXTENSION_BLEED",
                        message="Extension/alternative-proof comment inside proof environment; move to remark or separate paragraph after \\end{proof}.",
                    )
                )

            # 5. CJK touching inline math without space (count per file)
            if not in_display_math and not in_align_star:
                hits = CJK_MATH_TOUCH_RE.findall(code)
                if hits:
                    if cjk_touch_count == 0:
                        cjk_touch_first_line = lineno
                    cjk_touch_count += len(hits)

            # 6. Untitled core environments
            for m in BEGIN_ENV_WITH_OPT_RE.finditer(code):
                env_name = m.group(1)
                has_opt = m.group(2) is not None
                if env_name in TITLED_CORE_ENVS and not has_opt:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=lineno,
                            severity="WARNING",
                            code="UNTITLED_ENV",
                            message=f"\\begin{{{env_name}}} lacks a descriptive [Title].",
                        )
                    )

            # 7. Track single-line align* misuse
            if r"\begin{align*}" in code:
                in_align_star = True
                align_start_line = lineno
                align_lines = [code]
            elif in_align_star:
                align_lines.append(code)
            if in_align_star and r"\end{align*}" in code:
                body = "\n".join(align_lines)
                if r"\\" not in body and "&" not in body:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=align_start_line,
                            severity="WARNING",
                            code="SINGLE_LINE_ALIGN",
                            message="Single-line align* without '&' or '\\\\'; prefer \\[ ... \\].",
                        )
                    )
                in_align_star = False
                align_lines = []

            # 8. Track multi-item theorem/proposition -> proof alignment
            begins = BEGIN_ENV_RE.findall(code)
            ends = END_ENV_RE.findall(code)

            for env in begins:
                if env in PROVED_ENVS:
                    in_proved_env = True
                    current_stmt_items = 0
                elif env == "proof":
                    in_proof = True
                    proof_start_line = lineno
                    proof_lines = []

            if in_proved_env and r"\item" in code:
                current_stmt_items += code.count(r"\item")
            if in_proof:
                proof_lines.append(code)

            # Track display math & unstructured prose
            has_display_open = r"\[" in stripped
            has_display_close = r"\]" in stripped
            if has_display_open:
                in_display_math = True

            for env in begins:
                env_stack.append(env)

            in_structured = any(e in STRUCTURED_ENVS for e in env_stack)
            in_non_prose_env = any(
                e in {"tikzpicture", "tikzcd", "align", "align*", "equation", "equation*", "table", "exercise", "Exercises"}
                for e in env_stack
            )
            in_statement_env = any(e in TITLED_CORE_ENVS and e != "example" for e in env_stack)
            is_heading_or_cmd = stripped.startswith(
                ("\\chapter", "\\section", "\\subsection", "\\subsubsection", "\\input", "\\include", "\\Needspace", "\\source", "\\item")
            )

            # Update paragraph accumulator for telegraphic-prose check (skip statements, exercises & display math delimiters)
            if not stripped or in_display_math or has_display_close or in_non_prose_env or in_statement_env or is_heading_or_cmd or begins or ends:
                flush_paragraph()
            else:
                if not para_lines:
                    para_start = lineno
                para_lines.append(stripped)

            if has_display_close:
                in_display_math = False

            if not stripped or in_structured or in_display_math or is_heading_or_cmd or begins or ends:
                if prose_run > max_prose_lines:
                    issues.append(
                        Issue(
                            file=str(path),
                            line=prose_start,
                            severity="WARNING",
                            code="LONG_UNSTRUCTURED_PROSE",
                            message=(
                                f"{prose_run} consecutive lines of unstructured prose "
                                f"(consider modularizing into definition/proposition/remark)."
                            ),
                        )
                    )
                prose_run = 0
            else:
                if prose_run == 0:
                    prose_start = lineno
                prose_run += 1

            for env in ends:
                if env in PROVED_ENVS:
                    in_proved_env = False
                    last_stmt_items = current_stmt_items
                elif env == "proof":
                    if last_stmt_items >= 3 and len(proof_lines) >= 8:
                        proof_body = "\n".join(proof_lines)
                        has_markers = (
                            ("(1)" in proof_body and "(2)" in proof_body)
                            or (r"\textbf{" in proof_body)
                            or (r"\begin{enumerate}" in proof_body)
                            or (r"\begin{compactenum}" in proof_body)
                        )
                        if not has_markers:
                            issues.append(
                                Issue(
                                    file=str(path),
                                    line=proof_start_line,
                                    severity="WARNING",
                                    code="PROOF_MISSING_ITEM_MARKERS",
                                    message=(
                                        f"Preceding statement has {last_stmt_items} items, "
                                        f"but this proof lacks explicit (1)/(2) or \\textbf{{...}} markers."
                                    ),
                                )
                            )
                    in_proof = False
                    last_stmt_items = 0
                    proof_lines = []

                if env in env_stack:
                    for i in range(len(env_stack) - 1, -1, -1):
                        if env_stack[i] == env:
                            env_stack.pop(i)
                            break

        flush_paragraph()

        if prose_run > max_prose_lines:
            issues.append(
                Issue(
                    file=str(path),
                    line=prose_start,
                    severity="WARNING",
                    code="LONG_UNSTRUCTURED_PROSE",
                    message=(
                        f"{prose_run} consecutive lines of unstructured prose "
                        f"(consider modularizing into definition/proposition/remark)."
                    ),
                )
            )

        if cjk_touch_count >= 15:
            issues.append(
                Issue(
                    file=str(path),
                    line=cjk_touch_first_line,
                    severity="WARNING",
                    code="CJK_MATH_NO_SPACE",
                    message=(
                        f"{cjk_touch_count} occurrences of CJK text touching inline $...$ without spaces "
                        f"(suggest adding consistent spaces around inline math)."
                    ),
                )
            )

    # Cross-file / intra-file terminology consistency check
    for term_a, term_b in TERM_CONSISTENCY_PAIRS:
        hits_a = term_hits[term_a]
        hits_b = term_hits[term_b]
        if hits_a and hits_b:
            first_b_file, first_b_line = hits_b[0]
            issues.append(
                Issue(
                    file=first_b_file,
                    line=first_b_line,
                    severity="WARNING",
                    code="TERM_INCONSISTENCY",
                    message=(
                        f"Mixed terminology across scanned files: '{term_a}' ({len(hits_a)}x) "
                        f"and '{term_b}' ({len(hits_b)}x). Pick one and keep consistent."
                    ),
                )
            )

    # Cross-file / intra-file operator notation consistency check (non-rigid)
    for op_name, _, _, desc in OPERATOR_CONSISTENCY_GROUPS:
        low_hits = op_lower_hits[op_name]
        up_hits = op_upper_hits[op_name]
        if low_hits and up_hits:
            first_file, first_line = up_hits[0]
            issues.append(
                Issue(
                    file=first_file,
                    line=first_line,
                    severity="WARNING",
                    code="OPERATOR_CASE_INCONSISTENCY",
                    message=(
                        f"Mixed '{op_name}' operator styles across scanned files ({desc}; "
                        f"{len(low_hits)}x lower vs {len(up_hits)}x upper). Pick whichever fits the document and keep consistent (incl. coverpage)."
                    ),
                )
            )

    # Unresolved \ref check
    ref_severity = "ERROR" if len(files) > 1 else "WARNING"
    for file_str, lineno, ref_key in used_refs:
        if ref_key not in defined_labels:
            issues.append(
                Issue(
                    file=file_str,
                    line=lineno,
                    severity=ref_severity,
                    code="UNRESOLVED_REF",
                    message=f"Reference '{ref_key}' not defined in scanned .tex files.",
                )
            )

    return issues


def main() -> int:
    parser = argparse.ArgumentParser(description="Audit Chinese math lecture notes (.tex).")
    parser.add_argument("paths", nargs="+", help="One or more .tex files or note directories.")
    parser.add_argument("--max-prose-lines", type=int, default=8, help="Warn on unstructured prose longer than N lines (default: 8).")
    parser.add_argument("--strict", action="store_true", help="Exit with code 1 on warnings as well as errors.")
    parser.add_argument("--json", action="store_true", help="Output JSON report.")
    args = parser.parse_args()

    files = collect_tex_files(args.paths)
    if not files:
        print("No .tex files found to audit.", file=sys.stderr)
        return 2

    issues = audit_files(files, max_prose_lines=args.max_prose_lines)
    errors = [i for i in issues if i.severity == "ERROR"]
    warnings = [i for i in issues if i.severity == "WARNING"]

    if args.json:
        payload = {
            "files_scanned": [str(f) for f in files],
            "error_count": len(errors),
            "warning_count": len(warnings),
            "issues": [asdict(i) for i in issues],
        }
        print(json.dumps(payload, ensure_ascii=False, indent=2))
    else:
        print(f"Audited {len(files)} file(s): {len(errors)} error(s), {len(warnings)} warning(s).")
        for item in issues:
            print(f"[{item.severity}] {Path(item.file).name}:{item.line} ({item.code}) {item.message}")

    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

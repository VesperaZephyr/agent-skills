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
  7. Untitled core theorem/definition/example environments (missing [...]).
  8. Single-line align* environments without alignment (&) or linebreaks (\\\\).
  9. Multi-item propositions/theorems whose proof lacks explicit item/block markers.
 10. Pervasive missing spaces between CJK characters and inline $...$ math.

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
from typing import Iterable, List, Set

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
    ("保存均值", "保持均值"),
    ("保存期望", "保持期望"),
    ("保存测度", "保持测度"),
    ("保存内积", "保持内积"),
    ("保存范数", "保持范数"),
    ("保存定向", "保持定向"),
    ("保存概率", "保持概率"),
    ("有限可加内容", "有限可加集函数/容度"),
    ("闭单位区间", "闭区间 [0, 1] 或 [0, 1]"),
]

PROOF_BLEED_PREFIXES = (
    "这也给出",
    "这同样给出",
    "另一证明",
    "顺便指出",
    "顺带说明",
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


def audit_files(files: List[Path], max_prose_lines: int = 12) -> List[Issue]:
    issues: List[Issue] = []
    defined_labels: Set[str] = set()
    used_refs: List[tuple[str, int, str]] = []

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

        for lineno, raw_line in enumerate(lines, start=1):
            code = strip_comment(raw_line)
            stripped = code.strip()

            # Collect labels & refs
            for m in LABEL_RE.finditer(code):
                defined_labels.add(m.group(1).strip())
            for m in REF_RE.finditer(code):
                used_refs.append((str(path), lineno, m.group(1).strip()))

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

            # 2. ntheorem \qedhere check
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
            if r"\[" in stripped:
                in_display_math = True
            if r"\]" in stripped:
                in_display_math = False

            for env in begins:
                env_stack.append(env)

            in_structured = any(e in STRUCTURED_ENVS for e in env_stack)
            is_heading_or_cmd = stripped.startswith(
                ("\\chapter", "\\section", "\\subsection", "\\subsubsection", "\\input", "\\include", "\\Needspace", "\\source")
            )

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
    parser.add_argument("--max-prose-lines", type=int, default=12, help="Warn on unstructured prose longer than N lines.")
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

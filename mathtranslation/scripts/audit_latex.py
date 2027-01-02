#!/usr/bin/env python3
"""Audit a LaTeX translation project for common structural defects."""

from __future__ import annotations

import argparse
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from analysis_review import analysis_notes
from display_review import scan as scan_displays
from book_project import active, project, audit_options
from audit_bare_references import mask_tex, group_end

EXCLUDED_DIRS = {
    ".git",
    ".svn",
    "_build",
    "build",
    "dist",
    "node_modules",
    "out",
    "mathtranslations-skill",
}

COMMAND_PATTERNS = {
    "label": re.compile(r"\\label\s*\{([^{}]+)\}"),
    "reference": re.compile(
        r"\\(?:ref|eqref|pageref|autoref|cref|Cref|vref)\*?\s*\{([^{}]+)\}"
    ),
    "citation": re.compile(
        r"\\(?:cite|citep|citet|parencite|textcite|autocite|footcite)"
        r"\*?(?:\[[^\]]*\]){0,2}\s*\{([^{}]+)\}"
    ),
    "bibitem": re.compile(r"\\bibitem(?:\[[^\]]*\])?\s*\{([^{}]+)\}"),
    "bibliography": re.compile(r"\\bibliography\s*\{([^{}]+)\}"),
    "addbibresource": re.compile(r"\\addbibresource(?:\[[^\]]*\])?\s*\{([^{}]+)\}"),
    "includegraphics": re.compile(
        r"\\includegraphics(?:\[[^\]]*\])?\s*\{([^{}]+)\}"
    ),
}

BIB_ENTRY_RE = re.compile(r"@\w+\s*\{\s*([^,\s]+)\s*,", re.IGNORECASE)
TODO_RE = re.compile(r"\b(?:TODO|FIXME|XXX)\b|待译|待确认|待校", re.IGNORECASE)
HARDCODED_REFERENCE_RE = re.compile(
    r"(?:定理|引理|命题|推论|定义|例|公式|方程|式|图|表|章节?|附录)"
    r"\s*[~ ]*(?:第\s*)?\(?(?:[A-Z]\.)?\d+(?:\.\d+){0,3}\)?"
)
LOG_PATTERNS = (
    ("warning", re.compile(r"^(?:Underfull \\vbox \(badness 10000\)|Overfull \\vbox|Missing character:)")),
    ("error", re.compile(r"^! (?:LaTeX|Package|Class)? ?Error", re.IGNORECASE)),
    ("error", re.compile(r"Undefined control sequence", re.IGNORECASE)),
    ("error", re.compile(r"Emergency stop", re.IGNORECASE)),
    ("error", re.compile(r"Fatal error", re.IGNORECASE)),
    ("warning", re.compile(r"undefined references?", re.IGNORECASE)),
    ("warning", re.compile(r"Citation .+ undefined", re.IGNORECASE)),
    ("warning", re.compile(r"multiply defined", re.IGNORECASE)),
    ("warning", re.compile(r"Rerun to get cross-references right", re.IGNORECASE)),
    ("warning", re.compile(r"^Overfull \\hbox", re.IGNORECASE)),
    ("warning", re.compile(r"Package hyperref Warning: Token not allowed in a PDF string", re.IGNORECASE)),
    ("warning", re.compile(r"Package amsmath Warning: Bracket group .* at formula start", re.IGNORECASE)),
    ("warning", re.compile(r"Package amsthm Warning: The \\qedhere command may not work correctly", re.IGNORECASE)),
)
NEWTERM_RE = re.compile(
    r"\\newterm\s*\{([^{}]+)\}\s*\{([^{}]+)\}\s*\{([^{}]+)\}"
)
LONGPROOF_LINK_RE = re.compile(r"\\longprooflink\s*\{([^{}]+)\}\s*\{")
LONGPROOF_ENV_RE = re.compile(r"\\begin\s*\{longproof\}\s*\{([^{}]+)\}\s*\{")
COMMAND_DEFINITION_RE = re.compile(
    r"\\(?:newcommand|renewcommand|providecommand)\s*\{\\([A-Za-z@]+)\}"
)
FULLWIDTH_PUNCTUATION_RE = re.compile("[，。．、；：！？（）［］【】「」『』]")
CURLY_QUOTE_RE = re.compile("[“”‘’]")
MANUAL_NUMBERING_LINE_RE = re.compile(r"^\s*\d+[.、)]\s+\S")
PROSE_CALQUE_PATTERNS: tuple[tuple[re.Pattern[str], str], ...] = (
    (
        re.compile(r"(?:将|把).{1,25}识别为|与.{1,25}识别"),
        "possible calque of 'identify with'; prefer '等同于 / 视作'",
    ),
    (
        re.compile(r"(?:我们写|下面写|可以写)\s*\$"),
        "possible calque of 'write'; prefer '记 / 令 / 写作 / 写下'",
    ),
    (
        re.compile(r"湮没"),
        "calque '湮没' for 'vanish'; prefer '为零 / 消失' (数学上 vanish to order d 常译 '以 d 阶为零')",
    ),
    (
        re.compile(r"(?:把|将).{1,20}送到"),
        "possible calque of 'send ... to ...'; prefer '映到 / 映为'",
    ),
    (
        re.compile(r"保存(?:测度|均值|内积|定向|范数|距离|结构|乘法|加法)"),
        "possible calque of 'preserve'; prefer '保持'",
    ),
    (
        re.compile(r"尊重(?:乘法|加法|结构|分次|序|拓扑|作用)"),
        "possible calque of 'respect'; prefer '保持 / 与……相容'",
    ),
    (
        re.compile(r"表现良好"),
        "possible calque of 'well-behaved'; prefer '性质良好 / 良态'",
    ),
    (
        re.compile(r"直到一个(?:同构|常数|符号|同伦|单位|标量)"),
        "possible calque of 'up to'; prefer '在……意义下唯一 / 相差……'",
    ),
    (
        re.compile(r"观察到"),
        "possible calque of 'observe'; mathematical Chinese usually prefers '注意到'",
    ),
    (
        re.compile(r"虐待记号|虐待符号"),
        "calque of 'abuse of notation'; prefer '滥用记号'",
    ),
    (
        re.compile(r"在.{1,15}的条款中"),
        "calque of 'in terms of'; prefer '用……表示 / 依……表出'",
    ),
    (
        re.compile(r"不损失一般性|没有一般性损失"),
        "calque of 'without loss of generality'; prefer '不失一般性 / 不妨设'",
    ),
    (
        re.compile(r"承认(?:一个)?(?:分解|剖分|度量|结构|扩张|提升|表示)"),
        "possible calque of 'admit'; prefer '允许 / 具有 / 存在'",
    ),
    (
        re.compile(r"享受.{1,12}性质"),
        "calque of 'enjoy'; prefer '具有 / 满足'",
    ),
    (
        re.compile(r"前复合|后复合"),
        "possible calque of 'pre/postcomposition'; prefer '右复合 / 左复合' with explicit formula",
    ),
    (
        re.compile(r"它可以被证明|容易被证明|被定义为是"),
        "literal English passive; prefer '可证 / 易证 / 定义为'",
    ),
)
# Transliterated foreign mathematician surnames inside mathematical terms
# (universal eponymous rule: keep original Latin surname untranslated;
# biographical mentions not followed by a math noun are intentionally ignored).
EPONYMOUS_TRANSLITERATION_PATTERNS = (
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
        "transliterated mathematician name in a mathematical term; keep the Latin surname untranslated (e.g., 'Hilbert 空间', 'Banach 空间', 'Riesz 表示定理', 'Grothendieck 群', 'Hodge 猜想', 'Abel 群')",
    ),
    (
        re.compile(r"李(?:群|代数|括号|导数|环|超代数|子代数|双代数|理想)"),
        "transliterated 'Lie' in a mathematical term; prefer 'Lie 群 / Lie 代数 / Lie 括号 / Lie 导数'",
    ),
    (
        re.compile(r"\bAbelian\s*(?:群|范畴|簇)"),
        "use base surname form 'Abel 群 / Abel 范畴 / Abel 簇' in Chinese prose (keep 'abelian' in English arguments only)",
    ),
)
METADATA_DEFAULTS = {
    "BookTitleCN": "代数学",
    "BookTitleEN": "Algebra",
    "OriginalAuthor": "Serge Lang",
    "OriginalEdition": "3rd edition",
    "OriginalPublisher": "Springer",
    "OriginalYear": "2002",
    "Translator": "数译",
    "ModelUsed": "GPT-5.6 Sol",
    "TranslationDate": "17 Aug 2026",
}
TEMPLATE_MARKERS = {
    "term introduction command": r"\newcommand{\newterm}",
    "terminology index command": r"\newcommand{\printterminology}",
    "long-proof source link": r"\newcommand{\longprooflink}",
    "long-proof environment": r"\newenvironment{longproof}",
    "exercise environment": r"\newenvironment{exercises}",
    "answer environment": r"\newenvironment{answers}",
    "Song CJK font": "FandolSong",
    "Kai terminology font": "FandolKai",
    "Fang theorem font": "FandolFang",
    "CMU Serif font": "cmunrm.otf",
    "tikz-cd package": "tikz-cd",
    "internal-link color": "linkcolor=MidnightBlue",
    "citation color": "citecolor=BrickRed",
    "URL color": "urlcolor=MidnightBlue",
    "clickable TOC entries": "linktoc=all",
    "cover translator credit": r"\Translator\ 翻译及重排",
}

# Markers expected in a project built on the current `mathtranslation.cls`
# (ctexbook-based) template. The class file supplies most of them, so the audit
# scans the whole project (including the .cls) for their presence.
CLS_MARKERS = {
    "terminology command": r"\newcommand{\newterm}",
    "terminology index command": r"\newcommand{\printterminology}",
    "long-proof source link": r"\newcommand{\longprooflink}",
    "long-proof environment": r"\newenvironment{longproof}",
    "exercise environment": r"\newenvironment{exercises}",
    "answer environment": r"\newenvironment{answers}",
    "Song CJK font": "FandolSong",
    "Kai terminology font": "FandolKai",
    "Fang theorem font": "FandolFang",
    "tikz-cd package": "tikz-cd",
    "cover translator credit": r"\Translator\ 翻译及重排",
    "public makecover": r"\newcommand{\makecover}",
    "public makecontents": r"\newcommand{\makecontents}",
    "public makebibliography": r"\newcommand{\makebibliography}",
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Audit TeX sources, bibliography keys, assets, and LaTeX logs."
    )
    parser.add_argument("path", type=Path, help="A .tex file or project directory")
    parser.add_argument(
        "--strict",
        action="store_true",
        help="Return a nonzero exit status when warnings are found",
    )
    parser.add_argument(
        "--profile",
        choices=("mathtranslations",),
        help="Apply checks for a named translation template profile",
    )
    parser.add_argument("--source-lang", choices=["ja"], help="Review Japanese terminology candidates")
    parser.add_argument("--analysis-layout", action="store_true", help="Review display paragraphs and alignment chains")
    parser.add_argument("--entry", help="entry relative to project root")
    parser.add_argument("--fls", help="explicit recorder path for --entry")
    return parser.parse_args()


def is_excluded(path: Path) -> bool:
    parts = tuple(part.lower() for part in path.parts)
    return any(part in EXCLUDED_DIRS for part in parts) or any(
        pair == (".review", "frozen") for pair in zip(parts, parts[1:])
    )


def collect_files(root: Path, suffix: str) -> list[Path]:
    if root.is_file():
        return [root] if root.suffix.lower() == suffix else []
    return sorted(
        path
        for path in root.rglob(f"*{suffix}")
        if path.is_file() and not is_excluded(path.relative_to(root))
    )


def read_text(path: Path) -> str:
    try:
        return path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        return path.read_text(encoding="utf-8-sig", errors="replace")


def strip_comments(text: str) -> str:
    return re.sub(r"(?<!\\)%.*$", "", text, flags=re.MULTILINE)


def line_number(text: str, offset: int) -> int:
    return text.count("\n", 0, offset) + 1


def split_keys(value: str) -> list[str]:
    return [key.strip() for key in value.split(",") if key.strip()]


def resolve_asset(project_root: Path, tex_file: Path, target: str) -> bool:
    asset = Path(target)
    bases = (tex_file.parent, project_root)
    extensions = ("", ".pdf", ".png", ".jpg", ".jpeg", ".eps", ".svg")
    for base in bases:
        for extension in extensions:
            candidate = base / Path(f"{asset}{extension}")
            if candidate.is_file():
                return True
    return False


def resolve_bib(project_root: Path, tex_file: Path, target: str) -> list[Path]:
    result: list[Path] = []
    for key in split_keys(target):
        candidate = Path(key)
        if candidate.suffix.lower() != ".bib":
            candidate = candidate.with_suffix(".bib")
        for base in (tex_file.parent, project_root):
            resolved = base / candidate
            if resolved.is_file() and resolved not in result:
                result.append(resolved)
    return result


def command_calls(text: str, command: str) -> list[re.Match[str]]:
    definition_occurrences = {
        match.start(1) - 1
        for match in COMMAND_DEFINITION_RE.finditer(text)
        if match.group(1) == command
    }
    return [
        match
        for match in re.finditer(rf"\\{re.escape(command)}\b", text)
        if match.start() not in definition_occurrences
    ]


def audit_mathtranslations_profile(
    project_root: Path, source_files: list[Path]
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    raw_parts: list[str] = []
    active_parts: list[str] = []

    for source_file in source_files:
        text = read_text(source_file)
        raw_parts.append(text)
        active = strip_comments(text)
        active_parts.append(active)
        display = source_file.relative_to(project_root)
        manual_numbering_run = 0
        for number, line in enumerate(active.splitlines(), start=1):
            punctuation = sorted(set(FULLWIDTH_PUNCTUATION_RE.findall(line)))
            if punctuation:
                warnings.append(
                    f"{display}:{number}: use English half-width punctuation in prose; "
                    f"review {''.join(punctuation)!r}"
                )
            quote_match = CURLY_QUOTE_RE.search(line)
            if quote_match:
                warnings.append(
                    f"{display}:{number}: MathTranslations quotes use TeX "
                    f"`` and '' markers; found {quote_match.group(0)!r}"
                )
            if MANUAL_NUMBERING_LINE_RE.match(line):
                manual_numbering_run += 1
                if manual_numbering_run == 2:
                    warnings.append(
                        f"{display}:{number}: manually numbered list found; "
                        "use the enumerate environment instead"
                    )
            else:
                manual_numbering_run = 0

    raw_text = "\n".join(raw_parts)
    active_text = "\n".join(active_parts)
    # The user's own \printterminology call lives in a .tex file; counting it
    # across .cls/.sty would also catch class definitions and backup samples.
    tex_active = "\n".join(
        strip_comments(read_text(sf))
        for sf in source_files
        if sf.suffix.lower() == ".tex"
    )

    if not re.search(
        r"(?im)^%\s*!\s*TeX\s+program\s*=\s*xelatex\s*$", raw_text
    ):
        warnings.append("MathTranslations profile: missing XeLaTeX editor directive")

    uses_cls = bool(
        re.search(
            r"\\documentclass\s*(?:\[[^\]]*\]\s*)?\{mathtranslation\}", active_text
        )
    ) or any(
        sf.suffix.lower() == ".cls" and sf.name.lower() == "mathtranslation.cls"
        for sf in source_files
    )
    uses_ctexart = bool(
        re.search(r"\\documentclass\s*(?:\[[^\]]*\]\s*)?\{ctexart\}", active_text)
    )
    if not (uses_cls or uses_ctexart):
        warnings.append(
            "MathTranslations profile: expected a 'mathtranslation' (ctexbook) "
            "document class or the legacy 'ctexart' template"
        )

    if uses_ctexart and not uses_cls:
        document_class = re.search(
            r"\\documentclass\s*\[([^\]]*)\]\s*\{ctexart\}", active_text
        )
        if document_class:
            options = {item.strip() for item in document_class.group(1).split(",")}
            for option in ("UTF8", "12pt", "fontset=none"):
                if option not in options:
                    warnings.append(
                        f"MathTranslations profile: ctexart option {option!r} is missing"
                    )
        else:
            warnings.append(
                "MathTranslations profile: ctexart used without options; "
                "expected [UTF8,12pt,fontset=none]"
            )

    markers = CLS_MARKERS if uses_cls else TEMPLATE_MARKERS
    for description, marker in markers.items():
        if marker not in active_text:
            warnings.append(
                f"MathTranslations profile: missing {description} marker {marker!r}"
            )

    if uses_cls:
        for cmd in ("makecover", "makecontents", "makebibliography"):
            if not command_calls(active_text, cmd):
                warnings.append(
                    f"MathTranslations profile: mathtranslation.cls project should "
                    f"call \\{cmd}"
                )
        if re.search(
            r"\\usepackage\s*(?:\[[^\]]*\]\s*)?\{biblatex\}", active_text
        ):
            warnings.append(
                "MathTranslations profile: biblatex is loaded by mathtranslation.cls; "
                "remove the manual \\usepackage{biblatex} from main.tex"
            )
        if not re.search(r"\\addbibresource", active_text):
            warnings.append(
                "MathTranslations profile: add your bibliography with "
                "\\addbibresource{...}"
            )
        if not re.search(
            r"\\documentclass\s*(?:\[[^\]]*\]\s*)?\{mathtranslation\}", active_text
        ) and not re.search(
            r"\\(?:renewcommand|newcommand)\s*\{\\BookTitleCN\}", active_text
        ):
            warnings.append(
                "MathTranslations profile: set cover metadata via the documentclass "
                "options or \\renewcommand{\\BookTitleCN}{...} etc."
            )
        if not (project_root / "tools" / "build.sh").is_file() and not (
            project_root / "build.sh"
        ).is_file():
            warnings.append(
                "MathTranslations profile: no build.sh found; run the full build "
                "(xelatex x2 -> biber -> xelatex x2) to resolve ToC, references, "
                "and the terminology index"
            )
    else:
        for command, sample_value in METADATA_DEFAULTS.items():
            match = re.search(
                rf"\\(?:newcommand|renewcommand)\s*\{{\\{command}\}}\s*"
                r"\{([^{}]*)\}",
                active_text,
            )
            if not match:
                warnings.append(
                    f"MathTranslations profile: missing cover metadata \\{command}"
                )
            elif not match.group(1).strip():
                warnings.append(
                    f"MathTranslations profile: empty cover metadata \\{command}"
                )
            elif match.group(1).strip() == sample_value:
                warnings.append(
                    f"MathTranslations profile: sample metadata \\{command} still "
                    f"contains {sample_value!r}"
                )

    term_locations: dict[str, list[str]] = {}
    for source_file in source_files:
        text = strip_comments(read_text(source_file))
        display = source_file.relative_to(project_root)
        for match in NEWTERM_RE.finditer(text):
            key = match.group(1).strip()
            location = f"{display}:{line_number(text, match.start())}"
            term_locations.setdefault(key, []).append(location)
            if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9:._-]*", key):
                warnings.append(
                    f"{location}: terminology key {key!r} should be stable and "
                    "label-safe"
                )

    for key, locations in sorted(term_locations.items()):
        if len(locations) > 1:
            errors.append(
                f"duplicate MathTranslations terminology key {key!r}: "
                f"{', '.join(locations)}"
            )

    link_keys = Counter(LONGPROOF_LINK_RE.findall(active_text))
    proof_keys = Counter(LONGPROOF_ENV_RE.findall(active_text))
    for key in sorted(set(link_keys) | set(proof_keys)):
        if link_keys[key] != 1 or proof_keys[key] != 1:
            errors.append(
                f"MathTranslations long-proof key {key!r} has "
                f"{link_keys[key]} link(s) and {proof_keys[key]} proof environment(s)"
            )

    terminology_calls = command_calls(tex_active, "printterminology")
    if len(terminology_calls) != 1:
        warnings.append(
            "MathTranslations profile: expected exactly one final "
            f"\\printterminology call, found {len(terminology_calls)}"
        )
    else:
        trailing = tex_active[terminology_calls[0].end() :]
        end_doc = trailing.find(r"\end{document}")
        if end_doc != -1:
            trailing = trailing[:end_doc]
        trailing = trailing.strip()
        if trailing:
            warnings.append(
                "MathTranslations profile: \\printterminology is not the final "
                "document content"
            )

    return errors, warnings


def audit(
    root: Path, profile: str | None = None, entry=None, fls=None, analysis_layout=False, source_lang=None
) -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []

    if not root.exists():
        return [f"Path does not exist: {root}"], warnings

    project_root = root if root.is_dir() else root.parent
    links = audit_options(project_root).get("links", {}) if entry else {}
    if fls and not entry:
        return ["--fls requires --entry"], []
    if entry:
        try:
            inputs, _, issues, _ = project(project_root / entry, fls)
        except (OSError, ValueError) as exc:
            return [str(exc)], []
        errors.extend(issues)
        tex_files = [p for p in inputs if p.suffix in {".tex", ".ltx"}]
        project_root = inputs[0].parent
    else:
        tex_files = collect_files(root, ".tex")
    if not tex_files:
        return [f"No TeX files found under: {root}"], warnings

    label_locations: dict[str, list[str]] = {}
    reference_locations: dict[str, list[str]] = {}
    citation_locations: dict[str, list[str]] = {}
    bibliography_keys: set[str] = set()
    bibliography_files: set[Path] = ({p for p in inputs if p.suffix == ".bib"} if entry else set(collect_files(project_root, ".bib")))

    # Collect \label prefixes that contain a macro (e.g. \label{sec:\chapcode.#1})
    # so we can verify those generated labels against the compiled .aux file
    # when static prefix matching cannot expand TeX macros like \chapcode.
    macro_label_prefixes: list[str] = []
    aux_known_labels: set[str] = set()
    macro_label_re = re.compile(r"\\label\s*\{([A-Za-z0-9:_.-]*\\[A-Za-z@]+[A-Za-z0-9:_./\\-]*)[#\}]")
    for path in (inputs if entry else sorted(set(tex_files + collect_files(project_root, ".cls") + collect_files(project_root, ".sty")))):
        if path.suffix not in {".tex", ".ltx", ".cls", ".sty"}:
            continue
        code_m = active(read_text(path))
        for mm in macro_label_re.finditer(code_m):
            static_head = mm.group(1).split("\\", 1)[0]
            if static_head and static_head not in macro_label_prefixes:
                macro_label_prefixes.append(static_head)
    if macro_label_prefixes:
        aux_candidates = [inputs[0].with_suffix(".aux")] if entry else collect_files(project_root, ".aux")
        for af in aux_candidates:
            if af.is_file():
                for nm in re.finditer(r"\\newlabel\{([^}]+)\}", read_text(af)):
                    aux_known_labels.add(nm.group(1).strip())
    # default arguments (e.g. \newcommand{\mtfigure}[4][0.8]{...\label{#4}...})
    # and multiple \label{prefix#k} targets in one body (e.g. \mtfigurepair).
    declarations: list[tuple[str, bool, int, list[tuple[str, int]]]] = []
    macro_decl_re = re.compile(
        r"\\(?:newcommand|providecommand|DeclareRobustCommand|newenvironment)\*?"
        r"\s*(?:\{(\\?[A-Za-z@]+)\}|(\\[A-Za-z@]+))\s*\[([1-9])\]\s*(\[[^\]]*\])?\s*\{"
    )
    newterm_def_re = re.compile(
        r"\\(?:newcommand|renewcommand|providecommand)\*?\s*\{\\newterm\}\s*\[([2-9])\]\s*(?:\[[^\]]*\])?\s*\{"
    )
    for path in (inputs if entry else sorted(set(tex_files + collect_files(project_root, ".cls") + collect_files(project_root, ".sty")))):
        if path.suffix not in {".tex", ".ltx", ".cls", ".sty"}:
            continue
        code = active(read_text(path))
        display_def = path.relative_to(project_root) if path.is_relative_to(project_root) else path
        for nt in newterm_def_re.finditer(code):
            try:
                nt_body = code[nt.end():group_end(code, nt.end() - 1) - 1]
            except ValueError:
                continue
            if not re.search(r"(?<!#)#2\b", nt_body):
                errors.append(
                    f"{display_def}:{line_number(code, nt.start())}: "
                    r"\newterm definition does not emit #2 (visible Chinese term may be silently swallowed)"
                )
        for decl in macro_decl_re.finditer(code):
            try:
                body = code[decl.end():group_end(code, decl.end() - 1) - 1]
            except ValueError:
                continue
            dname = decl[1] or decl[2]
            darity = int(decl[3])
            dopt = bool(decl[4])
            matches = [(p, int(k)) for p, k in re.findall(r"\\label\s*\{([A-Za-z0-9:_-]*)#([1-9])\}", body) if int(k) <= darity]
            if matches:
                declarations.append((dname, dopt, darity, matches))
    generated: list[tuple[re.Pattern[str], bool, int, list[tuple[str, int]]]] = []
    for name, has_opt, arity, matches in declarations:
        token = name if name.startswith("\\") else r"\begin{" + name + "}"
        generated.append((re.compile(re.escape(token) + r"(?![A-Za-z@])"), has_opt, arity, matches))

    for tex_file in tex_files:
        text = read_text(tex_file)
        active_text = active(text) if entry else strip_comments(text)
        display = tex_file.relative_to(project_root)
        if analysis_layout or source_lang:
            for number, note in analysis_notes(active(text), source_lang=="ja"):
                if analysis_layout or note.startswith("check Japanese"):
                    warnings.append(f"{display}:{number}: {note}")
        for first, last, flags, _ in scan_displays(text):
            if flags:
                warnings.append(f"{display}:{first}-{last}: {', '.join(flags)}. "
                                "Review source and PDF before regrouping. Preserve tags and labels.")

        for pattern, has_opt, arity, targets in generated:
            for hit in pattern.finditer(active_text):
                pos = hit.end()
                args: list[str] = []
                ok = True
                for ai in range(1, arity + 1):
                    while pos < len(active_text) and active_text[pos].isspace():
                        pos += 1
                    if ai == 1 and has_opt:
                        if pos < len(active_text) and active_text[pos] == "[":
                            end = active_text.find("]", pos + 1)
                            if end == -1:
                                ok = False
                                break
                            args.append(active_text[pos + 1:end])
                            pos = end + 1
                        else:
                            args.append("")
                        continue
                    if pos >= len(active_text) or active_text[pos] != "{":
                        ok = False
                        break
                    try:
                        end = group_end(active_text, pos)
                    except ValueError:
                        ok = False
                        break
                    args.append(active_text[pos + 1:end - 1])
                    pos = end
                if not ok:
                    continue
                location = f"{display}:{line_number(active_text, hit.start())}"
                for prefix, idx in targets:
                    val = args[idx - 1].strip()
                    if val and "#" not in val:
                        label_locations.setdefault(prefix + val, []).append(location)
        for macro, arity in {"sourceref": 2, **links}.items():
            for hit in re.finditer(r"\\" + re.escape(macro) + r"\s*\{([^{}]+)\}", active_text):
                key = hit[1].strip()
                if "#" in key:
                    continue
                location = f"{display}:{line_number(active_text, hit.start())}"
                reference_locations.setdefault(key, []).append(location)
                if macro != "sourceref" or arity != 2:
                    continue
                shown = re.match(r"\s*\{",active_text[hit.end():])
                if not shown:
                    continue
                a = hit.end()+shown.end()-1
                visible = re.sub(r"[\s~]", "", active_text[a+1:group_end(active_text,a)-1])
                role = key.partition(":")[0]
                tag = re.fullmatch(r"(公式|式|例|定理|命题|引理|推论|定义|图|表)?[（(]?([A-Z\d]+(?:\.\d+)+)[）)]?",visible)
                if tag and role in ("stmt","eq","fig","tab"):
                    expected = {"公式":"eq","式":"eq","图":"fig","表":"tab"}.get(tag[1],"stmt")
                    if tag[1] and role != expected:
                        errors.append(f"{location}: object type mismatch: {visible} -> {key}")
                    if re.fullmatch(r"[A-Z\d]+(?:\.\d+)+",key.partition(":")[2]) and key.partition(":")[2]!=tag[2]:
                        warnings.append(f"{location}: check printed number: {visible} -> {key}")
                if role=="srcp" and re.search(r"答案见\s*$",active_text[max(0,hit.start()-12):hit.start()]):
                    warnings.append(f"{location}: check answer paragraph, not just page start: {key}")

        for name, pattern in COMMAND_PATTERNS.items():
            for match in pattern.finditer(active_text):
                value = match.group(1).strip()
                if "#" in value:
                    continue
                location = f"{display}:{line_number(active_text, match.start())}"
                if name == "label":
                    label_locations.setdefault(value, []).append(location)
                elif name == "reference":
                    for key in split_keys(value):
                        reference_locations.setdefault(key, []).append(location)
                elif name == "citation":
                    for key in split_keys(value):
                        citation_locations.setdefault(key, []).append(location)
                elif name == "bibitem":
                    bibliography_keys.add(value)
                elif name in {"bibliography", "addbibresource"}:
                    bibliography_files.update(
                        resolve_bib(project_root, tex_file, value)
                    )
                elif name == "includegraphics":
                    if not resolve_asset(project_root, tex_file, value):
                        errors.append(f"{location}: missing graphic asset {value!r}")

        for match in TODO_RE.finditer(text):
            warnings.append(
                f"{display}:{line_number(text, match.start())}: unresolved marker "
                f"{match.group(0)!r}"
            )

        for match in HARDCODED_REFERENCE_RE.finditer(mask_tex(active_text, links)):
            # Masked \ref{...}(3) leaves a parenthesized part, not a bare theorem number.
            if re.search(r"\\(?:ref|autoref|cref|Cref)\*?\s*\{[^{}]+\}\s*\(\d+\)$",
                         active_text[match.start():match.end()]):
                continue
            if (re.fullmatch(r"定义\s*\d+",match[0])
                    and re.match(r"\s*[-‐‑–]\s*形式",match.string[match.end():])):
                continue
            warnings.append(
                f"{display}:{line_number(active_text, match.start())}: possible "
                f"hard-coded reference {match.group(0)!r}"
            )

        for pattern, advice in PROSE_CALQUE_PATTERNS:
            for match in pattern.finditer(active_text):
                warnings.append(
                    f"{display}:{line_number(active_text, match.start())}: prose calque "
                    f"{match.group(0)!r} ({advice})"
                )

        for pattern, advice in EPONYMOUS_TRANSLITERATION_PATTERNS:
            for match in pattern.finditer(active_text):
                warnings.append(
                    f"{display}:{line_number(active_text, match.start())}: eponymous name "
                    f"{match.group(0)!r} ({advice})"
                )

    for bib_file in bibliography_files:
        for match in BIB_ENTRY_RE.finditer(read_text(bib_file)):
            bibliography_keys.add(match.group(1).strip())

    for label, locations in sorted(label_locations.items()):
        if len(locations) > 1:
            errors.append(f"duplicate label {label!r}: {', '.join(locations)}")

    for label, locations in sorted(reference_locations.items()):
        if label not in label_locations:
            if aux_known_labels and label in aux_known_labels and any(label.startswith(p) for p in macro_label_prefixes):
                continue
            errors.append(f"undefined reference {label!r}: {', '.join(locations)}")

    for key, locations in sorted(citation_locations.items()):
        if key not in bibliography_keys:
            errors.append(f"undefined citation {key!r}: {', '.join(locations)}")

    logs = [inputs[0].with_suffix(".log")] if entry else collect_files(project_root, ".log")
    for log_file in logs:
        if not log_file.exists():
            continue
        text = read_text(log_file)
        display = log_file.relative_to(project_root)
        seen: Counter[tuple[str, str]] = Counter()
        for number, line in enumerate(text.splitlines(), start=1):
            for severity, pattern in LOG_PATTERNS:
                if pattern.search(line):
                    normalized = line.strip()
                    key = (severity, normalized)
                    seen[key] += 1
                    if seen[key] == 1:
                        message = f"{display}:{number}: {normalized}"
                        (errors if severity == "error" else warnings).append(message)

    # Always check duplicate \newterm keys across all templates (not only --profile mathtranslations).
    global_term_locations: dict[str, list[str]] = {}
    for tex_file in tex_files:
        text_nt = strip_comments(read_text(tex_file))
        disp_nt = tex_file.relative_to(project_root)
        for match in NEWTERM_RE.finditer(text_nt):
            key = match.group(1).strip()
            if "#" not in key:
                global_term_locations.setdefault(key, []).append(
                    f"{disp_nt}:{line_number(text_nt, match.start())}"
                )
    if profile != "mathtranslations":
        for key, locs in sorted(global_term_locations.items()):
            if len(locs) > 1:
                errors.append(f"duplicate \\newterm key {key!r}: {', '.join(locs)}")

    if profile == "mathtranslations":
        profile_files = [p for p in inputs if p.suffix in {".cls", ".sty", ".tex", ".ltx"}] if entry else sorted(
            set(
                tex_files
                + collect_files(project_root, ".sty")
                + collect_files(project_root, ".cls")
            )
        )
        profile_errors, profile_warnings = audit_mathtranslations_profile(
            project_root, profile_files
        )
        errors.extend(profile_errors)
        warnings.extend(profile_warnings)

    return errors, warnings


def main() -> int:
    args = parse_args()
    errors, warnings = audit(args.path.resolve(), profile=args.profile, entry=args.entry, fls=args.fls, analysis_layout=args.analysis_layout, source_lang=args.source_lang)

    for message in errors:
        print(f"ERROR: {message}")
    for message in warnings:
        print(f"WARNING: {message}")

    print(
        f"Audit complete: {len(errors)} error(s), {len(warnings)} warning(s)."
    )
    if errors or (args.strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

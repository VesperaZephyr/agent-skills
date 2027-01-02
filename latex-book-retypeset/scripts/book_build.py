"""Shared XeLaTeX runner and final gate."""
import argparse
from collections import Counter
import os
from pathlib import Path
import re
import subprocess
from book_project import digest
from box_report import box_report

LOG_CHECKS = (
    ("Severe underfull vbox", r"(?m)^Underfull \\vbox \(badness 10000\).*$"),
    ("Errors (^!)", r"(?m)^! .*$"),
    ("Errors (file:line)", r"(?m)^[^\r\n]+\.tex:\d+:.*$"),
    ("Missing characters", r"(?m)^Missing character:.*$"),
    ("Multiply defined labels", r"(?im)^.*multiply[- ]defined.*$"),
    ("Undefined references", r"(?im)^.*(?:reference.*undefined|undefined references).*$"),
    ("Undefined citations", r"(?im)^.*(?:citation.*undefined|undefined citations).*$"),
    (
        "Hyperref dead destinations",
        r"(?im)^.*name\{[^}]+\}.*has been referenced but does not exist.*$",
    ),
    (
        "Rerun warnings",
        r"(?im)^(?:LaTeX|Package\s+\S+)\s+Warning:.*(?:Rerun to get|Please rerun|Label\(s\) may have changed).*$",
    ),
    ("Overfull vbox", r"(?m)^Overfull \\vbox.*$"),
    ("Overfull hbox", r"(?m)^Overfull \\hbox.*$"),
)

# Advisory log warnings reported without altering legacy pass/fail contract.
ADVISORY_LOG_CHECKS = (
    ("PDF bookmark string warnings", r"(?im)^Package hyperref Warning: Token not allowed in a PDF string.*$"),
    ("amsmath bracket-group warnings", r"(?im)^Package amsmath Warning: Bracket group .* at formula start.*$"),
    ("amsthm \\qedhere warnings", r"(?im)^Package amsthm Warning: The \\qedhere command may not work correctly.*$"),
)


def audit_log_text(data: str, allow_overfull: bool = False, baseline=''):
    """Audit XeLaTeX log content; return (results_dict, failed_bool)."""
    results = {}
    failed = False
    for title, pattern in LOG_CHECKS:
        matches = re.findall(pattern, data)
        if baseline and title.startswith("Overfull"):
            matches = list((Counter(matches) - Counter(re.findall(pattern, baseline))).elements())
        results[title] = matches
        if matches and not (title in {"Overfull hbox", "Overfull vbox"} and allow_overfull):
            failed = True
    return results, failed


def read_log(path):
    raw = path.read_bytes()
    encoding = "utf-16" if raw.startswith((b"\xff\xfe", b"\xfe\xff")) else "utf-8-sig"
    return raw.decode(encoding, errors="replace").replace("\r\n", "\n").replace("\r", "\n")


def bibliography(tex, requested, old_bcf):
    if requested != "auto":
        return requested
    bcf = stamp(tex.with_suffix(".bcf"))
    if bcf and bcf != old_bcf:
        return "biber"
    aux = tex.with_suffix(".aux")
    if aux.is_file() and re.search(r"(?m)^[ \t]*\\bibdata\s*\{", read_log(aux)):
        return "bibtex"
    return "none"


def stamp(path):
    if path.is_file():
        st = path.stat()
        return st.st_mtime_ns, st.st_size, st.st_ino


def verify_pdf(path, expected, issues, lines):
    try:
        import pymupdf as fitz
    except ImportError:
        issues.append("--verify-pdf needs PyMuPDF")
        return
    try:
        with fitz.open(path) as doc:
            if doc.page_count != expected or doc.is_repaired:
                issues.append("PDF page count mismatch or damaged PDF")
            names = doc.resolve_names()
            checked = 0
            for page in doc:
                for link in page.get_links():
                    kind = link.get("kind")
                    if kind not in (fitz.LINK_GOTO, fitz.LINK_NAMED):
                        continue
                    name = link.get("nameddest")
                    if kind == fitz.LINK_NAMED and not name:
                        issues.append(f"p{page.number+1}: unclassified named action")
                        continue
                    target = names.get(name, {}).get("page") if name else link.get("page")
                    if not isinstance(target, int) or not 0 <= target < doc.page_count:
                        issues.append(f"p{page.number+1}: unresolved destination {name or target}")
                    checked += 1
            lines.append(f"PDF parsed: {doc.page_count} pages, {checked} internal links inspected")
    except Exception as exc:
        issues.append(f"PDF validation failed: {exc}")


def run(argv, translation):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("target", nargs="?", default="." if translation else "main.tex")
    if translation:
        ap.add_argument("--entry", default="main.tex")
    mode = ap.add_mutually_exclusive_group()
    mode.add_argument("--audit-only", action="store_true")
    mode.add_argument("--verify-pdf", action="store_true")
    bib = ap.add_mutually_exclusive_group()
    bib.add_argument("--bib", "--bib-backend", choices=["auto", "biber", "bibtex", "none"],
                     default="auto", help="Bibliography processor after first pass (default: auto)")
    bib.add_argument("--no-biber", dest="bib", action="store_const", const="none",
                     help="Legacy alias for --bib none")
    ap.add_argument("--index", choices=["none", "texindy", "makeindex"],
                    default="texindy" if translation else "none")
    group = ap.add_mutually_exclusive_group()
    group.add_argument("--allow-overfull", action="store_true")
    group.add_argument("--baseline-log", type=Path)
    args = ap.parse_args(argv)
    tex = (Path(args.target) / args.entry if translation else Path(args.target)).resolve()
    root, job = tex.parent, tex.stem
    log, pdf = tex.with_suffix(".log"), tex.with_suffix(".pdf")
    if not root.is_dir() or (not args.audit_only and (tex.suffix != ".tex" or not tex.is_file())):
        ap.error(f"missing TeX entry: {tex}")
    if args.baseline_log and (not args.baseline_log.is_file() or args.baseline_log.resolve() == log):
        ap.error("use a separate baseline log")
    baseline = read_log(args.baseline_log) if args.baseline_log else ""
    issues, lines, codes = [], [f"BUILD VERDICT  {tex}"], []

    def step(tool, *arguments):
        env = os.environ.copy()
        if tool == "texindy":
            env.update(LC_ALL="C", LANG="C", LC_CTYPE="C")
        exe = tool
        if env.get("TEXLIVE_BIN"):
            exe = str(Path(env["TEXLIVE_BIN"]) / (tool + (".exe" if os.name == "nt" else "")))
        try:
            result = subprocess.run([exe, *arguments], cwd=root, env=env, capture_output=True)
            codes.append(result.returncode)
            lines.append(f"{tool}: {result.returncode}")
            if result.returncode:
                lines.append((result.stdout + result.stderr).decode("utf8", "replace")[-1800:])
            return result.returncode == 0
        except OSError as exc:
            issues.append(str(exc))
            codes.append(1)
            return False

    def latex():
        return step("xelatex", "-interaction=nonstopmode", "-file-line-error",
                    "-halt-on-error", "-recorder", tex.name)

    if not args.audit_only:
        old_bcf = stamp(tex.with_suffix(".bcf"))
        ok = latex()
        if ok:
            backend = bibliography(tex, args.bib, old_bcf)
            lines.append(f"Bibliography: {backend}")
            if backend != "none":
                ok = step(backend, job)
        if ok:
            ok = latex()
        idx = tex.with_suffix(".idx")
        if ok and idx.is_file():
            if args.index == "texindy":
                ok = step("texindy", "-M", "texindy", "-I", "xelatex", "-C", "utf8", idx.name)
            elif args.index == "makeindex":
                ok = step("makeindex", idx.name)
            else:
                issues.append("index present but no index backend selected")
        before = stamp(log), stamp(pdf)
        if not ok or not latex():
            issues.append("one or more build steps failed")
        if not stamp(log) or stamp(log) == before[0]:
            issues.append("missing or stale final log")
        if not stamp(pdf) or stamp(pdf) == before[1]:
            issues.append("missing or stale final PDF")
    else:
        lines.append("LOG ONLY: build, freshness and PDF unchecked")
    data = read_log(log) if log.is_file() else ""
    if not data.strip():
        issues.append("missing or empty log")
    results, failed = audit_log_text(data, args.allow_overfull, baseline)
    if baseline:
        for title, matches in audit_log_text(data)[0].items():
            if title.startswith("Overfull"):
                lines.append(f"{title} total: {len(matches)}, new: {len(results[title])}")
        lines.append(f"Overfull differences against {args.baseline_log} ({digest(args.baseline_log)})")
    if args.allow_overfull:
        lines.append("Overfull waiver active")
    lines.extend(box_report(data))
    lines.append("Underfull vbox total: %d" % data.count(r"Underfull \vbox"))
    for title, matches in results.items():
        lines.append(f"{title}: {len(matches)}")
        lines.extend(matches[:20])
    for title, pattern in ADVISORY_LOG_CHECKS:
        adv = re.findall(pattern, data)
        if adv:
            lines.append(f"ADVISORY - {title}: {len(adv)}")
            lines.extend(adv[:10])
    for match in re.finditer(r"(?im)^.*(?:Undefined control sequence|Font shape .* undefined|destination with the same identifier|duplicate destination|Please (?:\(re\))?run (?:Biber|BibTeX)|^.+\.(?:sty|cls|aux|bbl):\d+:).*$", data):
        issues.append(match[0])
    if not args.audit_only:
        pages = re.search(r"Output written on .*?\.pdf\s+\(([1-9]\d*) pages?\b", data)
        if not pages or "No pages of output" in data:
            issues.append("no positive page count in final log")
        if pdf.is_file():
            with pdf.open("rb") as stream:
                header = stream.read(5)
                stream.seek(max(0, pdf.stat().st_size - 1024))
                if header != b"%PDF-" or b"%%EOF" not in stream.read():
                    issues.append("invalid PDF header or trailer")
            lines.append(f"PDF {pdf} sha256={digest(pdf)}")
            if pages:
                lines.append("pages: " + pages[1])
                if args.verify_pdf:
                    verify_pdf(pdf, int(pages[1]), issues, lines)
    lines.extend("ERROR: " + item for item in issues)
    lines.append(f"return codes: {codes}")
    failed = failed or bool(issues)
    lines.append("VERDICT: " + ("PROBLEMS" if failed else "LOG PASS" if args.audit_only else "CLEAN"))
    report = "\n".join(lines)
    print(report)
    if not args.audit_only:
        (root / "_build_report.txt").write_text(report + "\n", encoding="utf8")
    return int(failed)

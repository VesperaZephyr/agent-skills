#!/usr/bin/env python3
"""Compile a XeLaTeX + Biber math lecture notes project and verify its log.

Zero external dependencies (Python 3.8+ standard library only).

Usage:
  python build_and_verify.py path/to/Riemann_Surfaces_Notes.tex
  python build_and_verify.py path/to/main.tex --no-biber
  python build_and_verify.py path/to/main.tex --json
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Dict, List


def run_step(cmd: List[str], cwd: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        cmd,
        cwd=str(cwd),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )


def parse_log(log_path: Path, overfull_threshold_pt: float) -> Dict[str, object]:
    text = log_path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()

    latex_errors: List[str] = []
    undefined_refs: List[str] = []
    undefined_cites: List[str] = []
    bookmark_warnings: List[str] = []
    severe_overfulls: List[str] = []
    pages = None

    for idx, line in enumerate(lines):
        if line.startswith("! "):
            context = lines[idx + 1] if idx + 1 < len(lines) else ""
            latex_errors.append(f"{line} {context}".strip())
        elif "Reference `" in line and "undefined" in line:
            undefined_refs.append(line.strip())
        elif "Citation `" in line and "undefined" in line:
            undefined_cites.append(line.strip())
        elif "Token not allowed in a PDF string" in line:
            bookmark_warnings.append(line.strip())
        elif "Overfull \\hbox" in line:
            m = re.search(r"\(([0-9.]+)pt too wide\)", line)
            if m and float(m.group(1)) >= overfull_threshold_pt:
                severe_overfulls.append(line.strip())
        elif "Output written on" in line:
            m = re.search(r"\((\d+)\s+pages?", line)
            if m:
                pages = int(m.group(1))

    return {
        "pages": pages,
        "latex_errors": latex_errors,
        "undefined_refs": undefined_refs,
        "undefined_cites": undefined_cites,
        "bookmark_warnings": bookmark_warnings,
        "severe_overfulls": severe_overfulls,
    }


def main() -> int:
    parser = argparse.ArgumentParser(description="Build XeLaTeX + Biber project and verify log.")
    parser.add_argument("main_tex", help="Path to main .tex file.")
    parser.add_argument("--no-biber", action="store_true", help="Skip running biber.")
    parser.add_argument(
        "--overfull-pt",
        type=float,
        default=15.0,
        help="Report Overfull \\hbox warnings wider than this many pt (default: 15.0).",
    )
    parser.add_argument("--json", action="store_true", help="Output JSON report.")
    args = parser.parse_args()

    main_tex = Path(args.main_tex).resolve()
    if not main_tex.is_file():
        print(f"Main .tex file not found: {main_tex}", file=sys.stderr)
        return 2

    workdir = main_tex.parent
    stem = main_tex.stem
    tex_source = main_tex.read_text(encoding="utf-8", errors="ignore")
    use_biber = (not args.no_biber) and ("\\addbibresource" in tex_source or "\\printbibliography" in tex_source)

    steps = [["xelatex", "-interaction=nonstopmode", main_tex.name]]
    if use_biber:
        steps.append(["biber", stem])
    steps.append(["xelatex", "-interaction=nonstopmode", main_tex.name])
    steps.append(["xelatex", "-interaction=nonstopmode", main_tex.name])

    step_results = []
    for cmd in steps:
        proc = run_step(cmd, workdir)
        step_results.append({"cmd": " ".join(cmd), "returncode": proc.returncode})
        if proc.returncode != 0 and cmd[0] == "biber":
            break

    log_path = workdir / f"{stem}.log"
    pdf_path = workdir / f"{stem}.pdf"
    report = parse_log(log_path, args.overfull_pt) if log_path.is_file() else {}
    report["pdf_exists"] = pdf_path.is_file()
    report["pdf_path"] = str(pdf_path)
    report["steps"] = step_results

    passed = (
        bool(report.get("pdf_exists"))
        and all(s["returncode"] == 0 for s in step_results)
        and not report.get("latex_errors")
        and not report.get("undefined_refs")
        and not report.get("undefined_cites")
        and not report.get("bookmark_warnings")
    )
    report["status"] = "PASS" if passed else "FAIL"

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        print(f"Build status: {report['status']} | PDF: {pdf_path.name} ({report.get('pages')} pages)")
        for s in step_results:
            print(f"  - {s['cmd']} -> exit {s['returncode']}")
        for key, label in [
            ("latex_errors", "LaTeX errors"),
            ("undefined_refs", "Undefined references"),
            ("undefined_cites", "Undefined citations"),
            ("bookmark_warnings", "Bookmark warnings"),
            ("severe_overfulls", f"Overfull hboxes (>= {args.overfull_pt}pt)"),
        ]:
            items = report.get(key, [])
            if items:
                print(f"  {label} ({len(items)}):")
                for line in items[:10]:
                    print(f"    * {line}")

    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())

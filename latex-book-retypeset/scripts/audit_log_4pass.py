#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Run multi-pass XeLaTeX (+ optional Biber / index) and audit the final log.

Run in the project directory. Automatically runs `biber` only when `<stem>.bcf`
exists after pass 1 (unless `--no-biber` is set), optionally builds an index
(`--index makeindex` or `--index texindy`), and audits the final log for both
`^! ` and `-file-line-error` errors, missing glyphs, duplicate labels,
undefined references/citations, hyperref dead destinations, rerun warnings, and
overfull hboxes.
"""
import argparse
import os
import re
import subprocess
import sys
from pathlib import Path

LOG_CHECKS = (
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
    ("Overfull hbox", r"(?m)^Overfull \\hbox.*$"),
)


def audit_log_text(data: str, allow_overfull: bool = False):
    """Audit XeLaTeX log content; return (results_dict, failed_bool)."""
    results = {}
    failed = False
    for title, pattern in LOG_CHECKS:
        matches = re.findall(pattern, data)
        results[title] = matches
        if matches and not (title == "Overfull hbox" and allow_overfull):
            failed = True
    return results, failed


def run_step(cmd, env=None):
    print("Running:", " ".join(cmd), flush=True)
    try:
        result = subprocess.run(cmd, check=False, env=env)
    except OSError as exc:
        print(f"Cannot run {cmd[0]}: {exc}", file=sys.stderr)
        return 1
    if result.returncode:
        print(f"Failed: {cmd[0]} returned {result.returncode}", file=sys.stderr)
        return result.returncode
    return 0


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "tex",
        nargs="?",
        default="main.tex",
        help="TeX file in the current directory (default: main.tex)",
    )
    parser.add_argument(
        "--allow-overfull",
        action="store_true",
        help="report overfull boxes without failing",
    )
    parser.add_argument(
        "--no-biber",
        action="store_true",
        help="skip biber even if a .bcf file is generated",
    )
    parser.add_argument(
        "--index",
        choices=("none", "makeindex", "texindy"),
        default="none",
        help="optional index builder to run before the final XeLaTeX pass",
    )
    parser.add_argument(
        "--audit-only",
        action="store_true",
        help="skip compilation and audit the existing .log file only",
    )
    args = parser.parse_args(argv)

    tex = Path(args.tex)
    if not args.audit_only and (not tex.is_file() or tex.parent != Path(".")):
        parser.error("specify an existing TeX file in the current directory")
    log = Path(tex.stem + ".log")

    if not args.audit_only:
        xelatex_cmd = [
            "xelatex",
            "-interaction=nonstopmode",
            "-file-line-error",
            "-halt-on-error",
            tex.name,
        ]
        # Pass 1
        if run_step(xelatex_cmd):
            return 1
        # Optional biber when .bcf exists
        bcf = Path(tex.stem + ".bcf")
        if not args.no_biber and bcf.is_file():
            if run_step(["biber", tex.stem]):
                return 1
        # Pass 2
        if run_step(xelatex_cmd):
            return 1
        # Optional index
        idx = Path(tex.stem + ".idx")
        if args.index == "makeindex" and idx.is_file():
            if run_step(["makeindex", tex.stem]):
                return 1
        elif args.index == "texindy" and idx.is_file():
            c_env = dict(os.environ)
            c_env["LC_ALL"] = "C"
            c_env["LANG"] = "C"
            if run_step(["texindy", idx.name], env=c_env):
                return 1
        elif args.index == "none" and idx.is_file():
            print(
                f"NOTE: {idx.name} detected but --index was not specified; "
                "pass --index makeindex or --index texindy if the project builds an index.",
                file=sys.stderr,
            )
        # Pass 3 (final)
        if run_step(xelatex_cmd):
            return 1

    if not log.is_file():
        print(f"Missing log: {log}", file=sys.stderr)
        return 1

    data = log.read_text(encoding="utf-8", errors="replace")
    results, failed = audit_log_text(data, allow_overfull=args.allow_overfull)
    for title, matches in results.items():
        print(f"{title}: {len(matches)}")
        for match in matches[:20]:
            print("  ", match)
        if len(matches) > 20:
            print(f"   ... ({len(matches) - 20} more)")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())

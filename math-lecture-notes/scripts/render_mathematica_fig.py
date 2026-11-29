#!/usr/bin/env python3
"""Run a local Wolfram Language (.wl) script via wolframscript to render figures.

Zero external dependencies (Python 3.8+ standard library only).

Usage:
  python render_mathematica_fig.py path/to/generate_figs.wl
  python render_mathematica_fig.py path/to/generate_figs.wl --wolframscript "C:/Program Files/Wolfram Research/WolframScript/wolframscript.exe"
"""

from __future__ import annotations

import argparse
import glob
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Optional


def find_wolframscript(explicit: Optional[str] = None) -> Optional[str]:
    if explicit:
        p = Path(explicit)
        return str(p) if p.is_file() else None

    found = shutil.which("wolframscript")
    if found:
        return found

    candidates = [
        r"C:\Program Files\Wolfram Research\WolframScript\wolframscript.exe",
        r"C:\Program Files\Wolfram Research\Mathematica\*\wolframscript.exe",
        r"C:\Program Files\Wolfram Research\Wolfram\*\wolframscript.exe",
        "/Applications/Mathematica.app/Contents/MacOS/wolframscript",
        "/Applications/Wolfram.app/Contents/MacOS/wolframscript",
        "/usr/local/bin/wolframscript",
    ]
    for pattern in candidates:
        matches = sorted(glob.glob(pattern), reverse=True)
        if matches:
            return matches[0]
    return None


def main() -> int:
    parser = argparse.ArgumentParser(description="Render mathematical figures via local Mathematica (wolframscript).")
    parser.add_argument("script", help="Path to the .wl Wolfram Language script.")
    parser.add_argument("--wolframscript", default=None, help="Explicit path to wolframscript executable.")
    args = parser.parse_args()

    wl_path = Path(args.script).resolve()
    if not wl_path.is_file():
        print(f"Wolfram script not found: {wl_path}", file=sys.stderr)
        return 2

    exe = find_wolframscript(args.wolframscript)
    if not exe:
        print("wolframscript executable not found. Install Mathematica/WolframScript or pass --wolframscript.", file=sys.stderr)
        return 2

    print(f"Running: {exe} -file {wl_path}")
    proc = subprocess.run(
        [exe, "-file", str(wl_path)],
        cwd=str(wl_path.parent),
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    if proc.stdout:
        print(proc.stdout.rstrip())
    return proc.returncode


if __name__ == "__main__":
    raise SystemExit(main())

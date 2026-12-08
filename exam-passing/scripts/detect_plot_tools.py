#!/usr/bin/env python3
"""Detect available vector-plotting backends for exam-passing lecture notes.

Inspects the local environment for scientific/mathematical plotting tools
capable of exporting publication-grade vector PDF figures (for 3D surfaces,
contour/implicit plots, vector fields, phase portraits, signal spectra,
thermodynamic curves, etc.) alongside native LaTeX TikZ/PGFPlots.

Priority for script-generated vector PDFs:
  1. Mathematica / Wolfram Engine (wolframscript)
  2. MATLAB (matlab)
  3. Asymptote (asy)
  4. Python (matplotlib + numpy/scipy)  [universal fallback]
  5. gnuplot (gnuplot)

Usage:
  python scripts/detect_plot_tools.py
  python scripts/detect_plot_tools.py --json
  python scripts/detect_plot_tools.py --prefer python
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import platform
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Any


BACKEND_PRIORITY = ("mathematica", "matlab", "asymptote", "python", "gnuplot")


def _run_version(cmd: list[str], timeout: float = 3.0) -> str | None:
    """Run a quick version command and return its first non-empty line."""
    try:
        res = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=timeout,
            check=False,
        )
    except (OSError, subprocess.SubprocessError):
        return None
    out = (res.stdout or "") + "\n" + (res.stderr or "")
    for line in out.splitlines():
        line = line.strip()
        if line:
            return line[:120]
    return None


def _find_windows_glob(roots: list[str], patterns: list[str]) -> str | None:
    """Search common Windows installation directories when a binary is not on PATH."""
    if platform.system() != "Windows":
        return None
    matches: list[Path] = []
    for root_str in roots:
        root = Path(root_str)
        if not root.exists():
            continue
        for pat in patterns:
            matches.extend(p for p in root.glob(pat) if p.is_file())
    if not matches:
        return None
    # Prefer the newest version folder lexicographically (e.g., 14.2 > 13.3, R2025a > R2024b)
    matches.sort(key=lambda p: str(p), reverse=True)
    return str(matches[0])


def detect_mathematica() -> dict[str, Any]:
    path = shutil.which("wolframscript")
    if not path:
        path = _find_windows_glob(
            [
                os.environ.get("ProgramFiles", r"C:\Program Files"),
                os.environ.get("ProgramFiles(x86)", r"C:\Program Files (x86)"),
            ],
            [
                r"Wolfram Research\Wolfram\*\wolframscript.exe",
                r"Wolfram Research\Mathematica\*\wolframscript.exe",
                r"Wolfram Research\WolframScript\wolframscript.exe",
                r"Wolfram Research\Wolfram Engine\*\wolframscript.exe",
            ],
        )
    available = bool(path)
    version = _run_version([path, "-version"]) if path else None
    return {
        "name": "mathematica",
        "label": "Mathematica / WolframScript",
        "available": available,
        "path": path,
        "version": version,
        "export_format": "PDF (vector)",
        "best_for": "3D surfaces/regions, implicit & contour plots, vector fields, exact symbolic curves",
    }


def detect_matlab() -> dict[str, Any]:
    path = shutil.which("matlab")
    if not path:
        path = _find_windows_glob(
            [
                os.environ.get("ProgramFiles", r"C:\Program Files"),
                r"D:\Program Files",
                r"E:\Program Files",
            ],
            [r"MATLAB\R*\bin\matlab.exe"],
        )
    available = bool(path)
    version = None
    if path:
        # Infer release tag (e.g., R2024b) from path to avoid slow MATLAB startup
        m = re.search(r"(R20\d{2}[ab])", path, re.IGNORECASE)
        if m:
            version = f"MATLAB {m.group(1)}"
    return {
        "name": "matlab",
        "label": "MATLAB",
        "available": available,
        "path": path,
        "version": version,
        "export_format": "PDF (exportgraphics(..., ContentType='vector'))",
        "best_for": "Signals & systems, control (Bode/root-locus/Nyquist), 3D mesh/surf, numerical fields",
    }


def detect_asymptote() -> dict[str, Any]:
    path = shutil.which("asy")
    available = bool(path)
    version = _run_version([path, "-version"]) if path else None
    return {
        "name": "asymptote",
        "label": "Asymptote",
        "available": available,
        "path": path,
        "version": version,
        "export_format": "PDF (asy -f pdf)",
        "best_for": "Exact 2D/3D mathematical geometry with native LaTeX labels",
    }


def detect_gnuplot() -> dict[str, Any]:
    path = shutil.which("gnuplot")
    available = bool(path)
    version = _run_version([path, "--version"]) if path else None
    return {
        "name": "gnuplot",
        "label": "gnuplot",
        "available": available,
        "path": path,
        "version": version,
        "export_format": "PDF (pdfcairo)",
        "best_for": "Lightweight 2D/3D function and data plots",
    }


def detect_python_plotting() -> dict[str, Any]:
    pkgs = {}
    for mod_name in ("matplotlib", "numpy", "scipy", "sympy"):
        spec = importlib.util.find_spec(mod_name)
        pkgs[mod_name] = spec is not None
    mpl_ver = None
    if pkgs["matplotlib"]:
        try:
            import matplotlib  # type: ignore

            mpl_ver = getattr(matplotlib, "__version__", None)
        except Exception:
            pkgs["matplotlib"] = False
    available = bool(pkgs["matplotlib"])
    py_ver = f"Python {platform.python_version()}"
    ver_str = f"{py_ver}, matplotlib {mpl_ver}" if mpl_ver else f"{py_ver} (matplotlib not installed)"
    return {
        "name": "python",
        "label": "Python (matplotlib)",
        "available": available,
        "path": sys.executable,
        "version": ver_str,
        "packages": pkgs,
        "export_format": "PDF (savefig(..., format='pdf', bbox_inches='tight'))",
        "best_for": "Universal fallback for 2D/3D plots, contours, quiver/streamplot, Bode/spectra, thermo curves",
    }


def detect_latex_native() -> dict[str, Any]:
    xelatex = shutil.which("xelatex")
    pdflatex = shutil.which("pdflatex")
    path = xelatex or pdflatex
    return {
        "name": "tikz",
        "label": "LaTeX TikZ / PGFPlots (native)",
        "available": bool(path),
        "path": path,
        "version": "xelatex" if xelatex else ("pdflatex" if pdflatex else None),
        "export_format": "Inline TeX vector",
        "best_for": "2D schematics, free-body/circuit/optics diagrams, state machines, trees, sequence diagrams",
    }


def recommend_backend(
    tools: dict[str, dict[str, Any]],
    prefer: str | None = None,
) -> dict[str, Any]:
    """Choose the recommended script-based vector plotting backend."""
    if prefer:
        prefer = prefer.lower()
        if prefer in tools and tools[prefer]["available"]:
            chosen = prefer
            reason = f"User preferred '{prefer}' and it is available."
            return {
                "2d_schematic": "tikz",
                "3d_and_scientific": chosen,
                "fallback": "python" if tools.get("python", {}).get("available") else "tikz",
                "reason": reason,
            }

    for name in BACKEND_PRIORITY:
        if tools.get(name, {}).get("available"):
            reason = (
                f"Selected '{name}' (highest priority available backend for 3D/contour/scientific vector PDFs)."
            )
            return {
                "2d_schematic": "tikz",
                "3d_and_scientific": name,
                "fallback": "python" if tools.get("python", {}).get("available") else "tikz",
                "reason": reason,
            }

    return {
        "2d_schematic": "tikz",
        "3d_and_scientific": "tikz",
        "fallback": "tikz",
        "reason": "No external plotting backend found; use native TikZ/PGFPlots or install matplotlib.",
    }


def detect_all(prefer: str | None = None) -> dict[str, Any]:
    tools = {
        "tikz": detect_latex_native(),
        "mathematica": detect_mathematica(),
        "matlab": detect_matlab(),
        "asymptote": detect_asymptote(),
        "python": detect_python_plotting(),
        "gnuplot": detect_gnuplot(),
    }
    rec = recommend_backend(tools, prefer=prefer)
    return {
        "platform": platform.system(),
        "tools": tools,
        "recommendation": rec,
    }


def format_report(data: dict[str, Any]) -> str:
    lines = ["=== 绘图工具环境检测 (exam-passing) ==="]
    order = ("tikz", *BACKEND_PRIORITY)
    for key in order:
        info = data["tools"][key]
        status = "OK" if info["available"] else "MISSING"
        ver = f" | {info['version']}" if info.get("version") else ""
        path = f" | {info['path']}" if info.get("path") else ""
        lines.append(f"  [{status:<7}] {info['label']:<30}{ver}{path}")
        if key == "python" and info.get("packages"):
            pkg_str = ", ".join(
                f"{k}={'yes' if v else 'no'}" for k, v in info["packages"].items()
            )
            lines.append(f"            packages: {pkg_str}")
    rec = data["recommendation"]
    lines.append("")
    lines.append("推荐双轨矢量绘图方案:")
    lines.append(f"  - 二维示意图 (受力/电路/光路/框图/状态机/树): {rec['2d_schematic']} (原生内嵌)")
    lines.append(f"  - 三维曲面/等值线/向量场/复杂科学曲线: {rec['3d_and_scientific']} (导出矢量 PDF 至 figs/)")
    lines.append(f"  - 通用兜底后端: {rec['fallback']}")
    lines.append(f"  - 说明: {rec['reason']}")
    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Detect available vector-plotting tools (Mathematica, MATLAB, Asymptote, Python/matplotlib, gnuplot, TikZ)."
    )
    parser.add_argument(
        "--json",
        action="store_true",
        help="Output machine-readable JSON.",
    )
    parser.add_argument(
        "--prefer",
        choices=BACKEND_PRIORITY,
        default=None,
        help="Prefer a specific external backend if installed.",
    )
    args = parser.parse_args(argv)
    data = detect_all(prefer=args.prefer)
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
    else:
        print(format_report(data))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

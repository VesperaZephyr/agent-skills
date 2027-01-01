"""Dual-engine OCR router (Windows OCR vs RapidOCR) with deterministic selection rules.

Subcommands:
  recommend : Report detected engines and choose the best engine for (task, lang, options).
  run       : Render pages and run either Windows OCR (-Words) or RapidOCR (word boxes),
              emitting a unified `#dpi=...;scale=...;lang=...` TSV dump compatible with
              toc_links.py --words, xref_en_words.py, word_layer.py, and ocr_rows.py.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import pymupdf

from _pdf_common import atomic_write_bytes, document_scan_dpi, parse_page_spec

SKILL_ROOT = Path(__file__).resolve().parents[1]
WINOCR_PS1 = SKILL_ROOT / "references" / "winocr.ps1"


def detect_ocr_engines() -> dict[str, bool]:
    """Check local availability of Windows WinRT OCR and RapidOCR (ONNX Runtime)."""
    win_ok = sys.platform == "win32" and WINOCR_PS1.is_file()
    rapid_ok = (
        importlib.util.find_spec("rapidocr") is not None
        and importlib.util.find_spec("onnxruntime") is not None
    )
    return {"winocr": win_ok, "rapidocr": rapid_ok}


def select_ocr_engine(
    *,
    task: str,
    lang: str = "en",
    page_count: int = 20,
    has_dot_leaders: bool = False,
    need_char_boxes: bool = False,
    skewed: bool = False,
    prefer: str = "auto",
    available: dict[str, bool] | None = None,
) -> dict:
    """Choose between 'winocr' and 'rapidocr' using explicit, deterministic rules."""
    avail = available if available is not None else detect_ocr_engines()
    if prefer in ("winocr", "rapidocr"):
        if not avail.get(prefer, False):
            hint = (
                "Install with: pip install rapidocr onnxruntime"
                if prefer == "rapidocr"
                else "Requires Windows with references/winocr.ps1"
            )
            raise RuntimeError(f"Requested OCR engine {prefer!r} is unavailable. {hint}")
        return {
            "engine": prefer,
            "rule": "explicit-override",
            "reason": f"User explicitly requested {prefer}.",
            "fallback_used": False,
            "available": avail,
        }

    # Determine ideal engine before checking availability fallback
    if need_char_boxes or (task == "xref" and lang == "zh"):
        ideal = "rapidocr"
        rule = "zh-xref-or-char-boxes"
        reason = (
            "Chinese cross-references / character-level boxes need RapidOCR word/char boxes "
            "(Windows OCR merges unspaced Chinese tokens such as '定理1.2')."
        )
    elif skewed or (task in ("toc", "bibliography") and has_dot_leaders):
        ideal = "rapidocr"
        rule = "dot-leader-toc-bib-or-skewed"
        reason = (
            "Dot-leader TOCs, dense numbered bibliographies, and skewed scans achieve higher "
            "page-number and bracket recall with RapidOCR (avoids WinOCR '1.1.1 -> I.I.I' and dropped leaders)."
        )
    elif task == "bulk-ocr":
        ideal = "rapidocr"
        rule = "bulk-multiprocess-ocr"
        reason = "Bulk offline OCR scales across CPU workers via RapidOCR (ocr_cache.py)."
    elif task in ("xref", "word-layer") and lang == "en":
        ideal = "winocr"
        rule = "en-fast-word-boxes"
        reason = (
            "English word-box extraction is ~7-10x faster single-threaded with Windows OCR "
            "en-US -Words and naturally splits English words on spaces."
        )
    elif task == "bookmark" and page_count <= 40:
        ideal = "winocr"
        rule = "small-bookmark-triage"
        reason = "Short bookmark/heading OCR runs fastest with Windows OCR (minimal startup overhead)."
    else:
        ideal = "rapidocr" if lang == "zh" else "winocr"
        rule = "default-by-language"
        reason = (
            "Chinese scans default to RapidOCR for CJK accuracy; English scans default to Windows OCR for speed."
        )

    other = "winocr" if ideal == "rapidocr" else "rapidocr"
    if avail.get(ideal, False):
        return {
            "engine": ideal,
            "rule": rule,
            "reason": reason,
            "fallback_used": False,
            "available": avail,
        }
    if avail.get(other, False):
        return {
            "engine": other,
            "rule": f"{rule} (fallback)",
            "reason": f"Preferred {ideal} unavailable ({reason}); falling back to {other}.",
            "fallback_used": True,
            "available": avail,
        }
    raise RuntimeError(
        "Neither Windows OCR nor RapidOCR is available. "
        "Install RapidOCR with: pip install rapidocr onnxruntime"
    )


def _run_rapidocr_words(png_files: list[tuple[int, Path]], out_file: Path, dpi: int, lang: str, threads: int = 2) -> dict:
    """Run RapidOCR with return_word_box=True and write unified WinOCR-compatible TSV."""
    from rapidocr import RapidOCR

    engine = RapidOCR(params={
        "EngineConfig.onnxruntime.intra_op_num_threads": threads,
        "EngineConfig.onnxruntime.inter_op_num_threads": 1,
        "Global.log_level": "error",
    })
    lang_tag = "zh-Hans-CN" if lang == "zh" else "en-US"
    lines = [f"#dpi={dpi};scale=1;lang={lang_tag};engine=rapidocr"]
    word_count = 0
    for p1, png in png_files:
        with pymupdf.open(png) as im_doc:
            w_px = int(im_doc[0].rect.width)
            h_px = int(im_doc[0].rect.height)
        lines.append(f"##### page_{p1:04d}.png size={w_px}x{h_px}")
        res = engine(str(png), return_word_box=True)
        if not res or not res.txts:
            continue
        word_results = getattr(res, "word_results", None)
        if word_results and len(word_results) == len(res.txts):
            for wr in word_results:
                if not wr:
                    continue
                for item in wr:
                    # rapidocr 3.x word_results item: (word_text, score, [[x,y],...])
                    if not isinstance(item, (list, tuple)) or len(item) < 3:
                        continue
                    w_txt, _, poly = item[0], item[1], item[2]
                    w_txt = str(w_txt or "").replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()
                    if not w_txt or not poly:
                        continue
                    xs = [float(pt[0]) for pt in poly]
                    ys = [float(pt[1]) for pt in poly]
                    x0, y0, x1, y1 = int(round(min(xs))), int(round(min(ys))), int(round(max(xs))), int(round(max(ys)))
                    h = max(1, y1 - y0)
                    if x1 > x0:
                        lines.append(f"{y0}\t{x0}\t{x1}\t{h}\t{w_txt}")
                        word_count += 1
        else:
            for box, txt in zip(res.boxes, res.txts):
                txt = str(txt or "").replace("\t", " ").replace("\r", " ").replace("\n", " ").strip()
                if not txt:
                    continue
                xs = [float(pt[0]) for pt in box]
                ys = [float(pt[1]) for pt in box]
                x0, y0, x1, y1 = int(round(min(xs))), int(round(min(ys))), int(round(max(xs))), int(round(max(ys)))
                h = max(1, y1 - y0)
                if x1 > x0:
                    lines.append(f"{y0}\t{x0}\t{x1}\t{h}\t{txt}")
                    word_count += 1
    atomic_write_bytes(out_file, ("\n".join(lines) + "\n").encode("utf-8"), exclusive=False)
    return {"engine": "rapidocr", "pages": len(png_files), "words": word_count, "dpi": dpi, "out": str(out_file)}


def _run_winocr_words(png_dir: Path, out_file: Path, dpi: int, lang: str) -> dict:
    """Invoke references/winocr.ps1 -Words on pre-rendered PNGs."""
    lang_tag = "zh-Hans-CN" if lang == "zh" else "en-US"
    if out_file.exists():
        out_file.unlink()
    r = subprocess.run(
        [
            "powershell", "-NoProfile", "-ExecutionPolicy", "Bypass",
            "-File", str(WINOCR_PS1),
            "-PngDir", str(png_dir),
            "-OutFile", str(out_file),
            "-Dpi", str(dpi),
            "-LangCode", lang_tag,
            "-Words",
        ],
        capture_output=True, text=True, check=True,
    )
    return {"engine": "winocr", "dpi": dpi, "lang": lang_tag, "stdout": r.stdout.strip(), "out": str(out_file)}


def run_ocr(
    pdf_path: Path,
    pages_spec: str,
    out_file: Path,
    *,
    task: str,
    lang: str = "en",
    dpi: int = 0,
    prefer: str = "auto",
    has_dot_leaders: bool = False,
    need_char_boxes: bool = False,
    skewed: bool = False,
    threads: int = 2,
) -> dict:
    """Render selected pages, route to WinOCR or RapidOCR, and emit unified -Words TSV."""
    with pymupdf.open(pdf_path) as doc:
        p0s = parse_page_spec(pages_spec, len(doc), page_base=1)
        use_dpi = dpi if dpi > 0 else document_scan_dpi(doc, p0s)
        decision = select_ocr_engine(
            task=task,
            lang=lang,
            page_count=len(p0s),
            has_dot_leaders=has_dot_leaders,
            need_char_boxes=need_char_boxes,
            skewed=skewed,
            prefer=prefer,
        )
        with tempfile.TemporaryDirectory() as tmp:
            png_dir = Path(tmp)
            png_files: list[tuple[int, Path]] = []
            for p0 in p0s:
                p1 = p0 + 1
                png = png_dir / f"page_{p1:04d}.png"
                doc[p0].get_pixmap(dpi=use_dpi, alpha=False).save(str(png))
                png_files.append((p1, png))
            if decision["engine"] == "rapidocr":
                res = _run_rapidocr_words(png_files, out_file, use_dpi, lang, threads=threads)
            else:
                res = _run_winocr_words(png_dir, out_file, use_dpi, lang)
    return {"decision": decision, "result": res}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)

    def add_common(p):
        p.add_argument("--task", choices=("bookmark", "toc", "xref", "bibliography", "word-layer", "bulk-ocr"), required=True)
        p.add_argument("--lang", choices=("en", "zh"), default="en")
        p.add_argument("--dot-leaders", action="store_true", help="TOC/bibliography contains dot leaders")
        p.add_argument("--char-boxes", action="store_true", help="Require character-level boxes")
        p.add_argument("--skewed", action="store_true", help="Pages are visibly skewed/rotated")
        p.add_argument("--engine", choices=("auto", "winocr", "rapidocr"), default="auto")

    pr = sub.add_parser("recommend", help="Show detected engines and recommended engine for a task")
    add_common(pr)
    pr.add_argument("--pages", type=int, default=20, help="Approximate number of pages to OCR")

    px = sub.add_parser("run", help="Render pages and run the routed OCR engine to emit unified -Words TSV")
    add_common(px)
    px.add_argument("--pdf", type=Path, required=True)
    px.add_argument("--pages", required=True, help="1-based page spec, e.g. 6-9 or 6,10,80")
    px.add_argument("--out", type=Path, required=True)
    px.add_argument("--dpi", type=int, default=0, help="Render DPI (0 = auto match native scan DPI)")
    px.add_argument("--threads", type=int, default=2, help="ONNX Runtime intra-op threads for RapidOCR")

    args = ap.parse_args()
    if args.cmd == "recommend":
        dec = select_ocr_engine(
            task=args.task,
            lang=args.lang,
            page_count=args.pages,
            has_dot_leaders=args.dot_leaders,
            need_char_boxes=args.char_boxes,
            skewed=args.skewed,
            prefer=args.engine,
        )
        print(json.dumps(dec, ensure_ascii=False, indent=2))
    else:
        out = run_ocr(
            args.pdf,
            args.pages,
            args.out,
            task=args.task,
            lang=args.lang,
            dpi=args.dpi,
            prefer=args.engine,
            has_dot_leaders=args.dot_leaders,
            need_char_boxes=args.char_boxes,
            skewed=args.skewed,
            threads=args.threads,
        )
        print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()

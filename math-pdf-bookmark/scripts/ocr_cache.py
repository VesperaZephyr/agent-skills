# -*- coding: utf-8 -*-
"""零文字层扫描件：整书行级 OCR 缓存（并行 + 原子落盘 + 可续跑），供 xref_ocr.py 使用。

只产出 {page0: [(x0,y0,x1,y1,text), ...]}（pt 坐标），**不写文本层**。
支持 `.json`（推荐，安全可人工抽查）与传统 `.pkl`，均通过临时文件 + os.replace
原子落盘，中途中断不会写坏缓存。`--dpi 0` 自动匹配扫描原生分辨率（钳位 150–300）。

用法：
  python ocr_cache.py --pdf book.pdf --cache ocr.json --workers 6 --threads 2 --dpi 0
"""
import argparse
import json
import os
import pickle
import time
import traceback
from pathlib import Path

import numpy as np
import pymupdf as fitz

from _pdf_common import atomic_write_bytes, atomic_write_json, document_scan_dpi, parse_page_spec

_DOC = None
_ENG = None
_DPI = 300


def _init(pdf, dpi, threads):
    global _DOC, _ENG, _DPI
    _DPI = dpi
    _DOC = fitz.open(pdf)
    from rapidocr import RapidOCR
    _ENG = RapidOCR(params={
        'EngineConfig.onnxruntime.intra_op_num_threads': threads,
        'EngineConfig.onnxruntime.inter_op_num_threads': 1,
        'Global.log_level': 'error',
    })


def _work(pno):
    try:
        pg = _DOC[pno]
        pix = pg.get_pixmap(dpi=_DPI)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, pix.n)[:, :, :3]
        r = _ENG(img)
        if not r.txts:
            return pno, []
        s = 72.0 / _DPI
        out = []
        for b, t in zip(r.boxes, r.txts):
            b = np.asarray(b, dtype=float)
            out.append((float(b[:, 0].min()) * s, float(b[:, 1].min()) * s,
                        float(b[:, 0].max()) * s, float(b[:, 1].max()) * s, t))
        return pno, out
    except Exception:
        return pno, [(0.0, 0.0, 0.0, 0.0,
                      '__OCR_ERROR__' + traceback.format_exc().replace('\n', ' ')[:200])]


def _load_cache(path):
    p = Path(path)
    if not p.exists():
        return {}
    if p.suffix.lower() == '.json':
        raw = json.loads(p.read_text(encoding='utf-8'))
        pages = raw.get('pages', raw) if isinstance(raw, dict) else {}
        return {int(k): [tuple(row) for row in v] for k, v in pages.items()}
    with p.open('rb') as f:
        return pickle.load(f)


def _save_cache(path, cache, dpi):
    p = Path(path)
    if p.suffix.lower() == '.json':
        payload = {'page_base': 0, 'dpi': dpi, 'pages': {str(k): v for k, v in sorted(cache.items())}}
        atomic_write_json(p, payload, indent=None)
    else:
        atomic_write_bytes(p, pickle.dumps(cache))


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pdf', required=True)
    ap.add_argument('--cache', default='ocr.json', help='输出路径：.json（推荐）或 .pkl')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--dpi', type=int, default=0, help='渲染 DPI；0 表示按扫描原生分辨率自适应 (150-300)')
    ap.add_argument('--pages', default='', help='页码范围，如 1-50,120')
    ap.add_argument('--page-base', type=int, choices=(0, 1), default=0, help='--pages 口径（默认 0 兼容旧流程，推荐 1）')
    a = ap.parse_args()
    os.environ.setdefault('OMP_NUM_THREADS', '1')

    with fitz.open(a.pdf) as d0:
        total = d0.page_count
        use_dpi = a.dpi if a.dpi > 0 else document_scan_dpi(d0)

    cache = _load_cache(a.cache)
    if cache:
        print('resume: %d cached' % len(cache), flush=True)

    want = parse_page_spec(a.pages, total, page_base=a.page_base) if a.pages else list(range(total))
    todo = [p for p in want if p not in cache
            or (cache[p] and cache[p][0][4].startswith('__OCR_ERROR__'))]
    print('pages %d, todo %d, dpi %d, %dx%d' % (total, len(todo), use_dpi, a.workers, a.threads),
          flush=True)

    t0 = time.time()
    if todo:
        from multiprocessing import Pool
        with Pool(a.workers, initializer=_init,
                  initargs=(a.pdf, use_dpi, a.threads)) as pool:
            for i, (pno, rows) in enumerate(pool.imap_unordered(
                    _work, todo, chunksize=2), 1):
                cache[pno] = rows
                if i % 25 == 0:
                    _save_cache(a.cache, cache, use_dpi)
                    el = time.time() - t0
                    print('  %d/%d %.0fs eta %.0fs' %
                          (i, len(todo), el, el / i * (len(todo) - i)), flush=True)
    _save_cache(a.cache, cache, use_dpi)
    errs = [k + 1 for k, v in cache.items()
            if v and v[0][4].startswith('__OCR_ERROR__')]
    print('done %.0fs, pages %d, errors %d %s' %
          (time.time() - t0, len(cache), len(errs), errs[:10]))


if __name__ == '__main__':
    main()

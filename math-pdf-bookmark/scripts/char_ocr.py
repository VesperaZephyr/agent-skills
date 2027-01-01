# -*- coding: utf-8 -*-
"""对指定页做「字符级 bbox」OCR，供交叉引用精确落框（支持原子落盘与错页自动重试）。

RapidOCR 的 return_word_box + return_single_char_box 给出每个字符的四点框，
换算成 pt 后即可精确到字。支持 `.json`（推荐）与 `.pkl`，`--dpi 0` 自动匹配原生 DPI。
"""
import argparse
import json
import os
import pickle
import traceback
from multiprocessing import Pool
from pathlib import Path

import numpy as np
import pymupdf as fitz

from _pdf_common import atomic_write_bytes, atomic_write_json, document_scan_dpi, parse_page_spec

_DOC = None
_ENG = None


def _init(pdf, threads):
    global _DOC, _ENG
    _DOC = fitz.open(pdf)
    from rapidocr import RapidOCR
    _ENG = RapidOCR(params={
        'EngineConfig.onnxruntime.intra_op_num_threads': threads,
        'EngineConfig.onnxruntime.inter_op_num_threads': 1,
        'Global.log_level': 'error',
    })


def _work(args):
    pno, dpi = args
    try:
        pg = _DOC[pno]
        pix = pg.get_pixmap(dpi=dpi)
        img = np.frombuffer(pix.samples, dtype=np.uint8).reshape(
            pix.height, pix.width, pix.n)[:, :, :3]
        r = _ENG(img, return_word_box=True, return_single_char_box=True)
        if not r.txts:
            return pno, []
        s = 72.0 / dpi
        out = []
        for i, txt in enumerate(r.txts):
            wr = r.word_results[i] if i < len(r.word_results) else ()
            chars = []
            for ch, _score, quad in wr:
                xs = [p[0] * s for p in quad]
                ys = [p[1] * s for p in quad]
                chars.append((ch, min(xs), min(ys), max(xs), max(ys)))
            if not chars:
                b = np.asarray(r.boxes[i], dtype=float)
                box = (float(b[:, 0].min()) * s, float(b[:, 1].min()) * s,
                       float(b[:, 0].max()) * s, float(b[:, 1].max()) * s)
            else:
                box = (min(c[1] for c in chars), min(c[2] for c in chars),
                       max(c[3] for c in chars), max(c[4] for c in chars))
            out.append({'text': txt, 'box': box, 'chars': chars})
        return pno, out
    except Exception:
        return pno, [{'text': '__OCR_ERROR__' + traceback.format_exc()[:200],
                      'box': (0, 0, 0, 0), 'chars': []}]


def _load_res(path):
    p = Path(path)
    if not p.exists():
        return {}
    if p.suffix.lower() == '.json':
        raw = json.loads(p.read_text(encoding='utf-8'))
        pages = raw.get('pages', raw) if isinstance(raw, dict) else {}
        return {int(k): v for k, v in pages.items()}
    with p.open('rb') as f:
        return pickle.load(f)


def _save_res(path, res, dpi):
    p = Path(path)
    if p.suffix.lower() == '.json':
        payload = {'page_base': 0, 'dpi': dpi, 'pages': {str(k): v for k, v in sorted(res.items())}}
        atomic_write_json(p, payload, indent=None)
    else:
        atomic_write_bytes(p, pickle.dumps(res))


def _is_err(rows):
    return bool(rows) and str(rows[0].get('text', '')).startswith('__OCR_ERROR__')


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--pdf', required=True)
    ap.add_argument('--pages', required=True, help='逗号/区间分隔的页码（口径由 --page-base 指定）')
    ap.add_argument('--page-base', type=int, choices=(0, 1), default=0, help='--pages 口径（默认 0 兼容旧流程，推荐 1）')
    ap.add_argument('--out', default='char.json', help='输出路径：.json（推荐）或 .pkl')
    ap.add_argument('--workers', type=int, default=6)
    ap.add_argument('--threads', type=int, default=2)
    ap.add_argument('--dpi', type=int, default=0, help='渲染 DPI；0 表示按扫描原生分辨率自适应 (150-300)')
    a = ap.parse_args()
    os.environ.setdefault('OMP_NUM_THREADS', '1')

    with fitz.open(a.pdf) as d0:
        total = d0.page_count
        use_dpi = a.dpi if a.dpi > 0 else document_scan_dpi(d0)
    want = parse_page_spec(a.pages, total, page_base=a.page_base)

    res = _load_res(a.out)
    todo = [p for p in want if p not in res or _is_err(res[p])]
    print('pages %d, todo %d, dpi %d' % (len(want), len(todo), use_dpi), flush=True)
    if todo:
        with Pool(a.workers, initializer=_init,
                  initargs=(a.pdf, a.threads)) as pool:
            for i, (pno, out) in enumerate(pool.imap_unordered(
                    _work, [(p, use_dpi) for p in todo], chunksize=2), 1):
                res[pno] = out
                if i % 20 == 0:
                    print('  %d/%d' % (i, len(todo)), flush=True)
                    _save_res(a.out, res, use_dpi)
    _save_res(a.out, res, use_dpi)
    errs = [k + 1 for k, v in res.items() if _is_err(v)]
    print('done %d pages, errors %d %s' % (len(res), len(errs), errs[:5]))


if __name__ == '__main__':
    main()

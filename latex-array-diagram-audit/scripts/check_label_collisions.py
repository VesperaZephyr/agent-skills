#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""字形—矢量段碰撞、字—字重叠与绘制顺序（z-order）遮挡检测。

对 PDF 矢量层与文本绘制顺序（PyMuPDF `seqno`）做几何检查：
- 支持两种包围盒模式（`--bbox-mode`）：
  - `glyph`（默认）：基于 `get_texttrace()` 的字形/span 级紧致包围盒，并自动过滤
    极薄水平下划线/分数线样字形，显著降低 `\\underline` / `\\operatorname` 误报；
    若 `get_texttrace()` 无可用数据则自动回退到 `word`。
  - `word`：沿用原 `get_text('words')` 整词包围盒，供与历史基线对比。
- 每个文本框与绘图段（线段、矩形边、曲线自适应折线）求交（Liang-Barsky）。
- 若相交的线/边是纯白填充盒的无描边轮廓，不计为碰撞。
- 若存在不透明白色/近白填充矩形完全罩住该交段（内缩 margin 后），且其绘制顺序
  严格满足 `stroke_seq < white_seq <= word_seq`（如 tikzcd `description` 或 TikZ
  `fill=white` 节点），记 `MASKED`。
- 否则记 `REAL`，并标出具体原因：
  - `stroke`：无有效白底光晕，线段穿过字框；
  - `drawn_over_halo`：虽有白底光晕，但线段绘制在光晕之后；
  - `occluded_by_fill`：不透明白色/近白填充覆盖在已绘制文字之后；
  - `text_overlap`：两个独立文本簇 bbox 发生实质重叠（可通过 `--no-text-overlap` 关闭）。
退出码 REAL>0 -> 1，需裁图放大目验候选。

用法：
  python check_label_collisions.py main.pdf --pages 469,471,505
  python check_label_collisions.py main.pdf --pages 500-520 --bbox-mode glyph --json out.json
  python check_label_collisions.py main.pdf --pages 471 --margin 1.0 --bbox-mode word

依赖 PyMuPDF（import pymupdf，兼容旧名 fitz）。页码 1 起，物理页。
"""
import argparse
import io
import json
import sys

WHITE = 0.97  # RGB/灰度通道均 >= 此值视为白色/近白
OPAQUE = 0.90  # fill_opacity >= 此值视为不透明填充


def seg_rect_clip(p1, p2, r, margin=0.0):
    """Liang-Barsky：返回线段与（内缩 margin 后的）矩形的交段两端点，无交返回 None。"""
    x0, y0, x1, y1 = r[0] + margin, r[1] + margin, r[2] - margin, r[3] - margin
    if x0 >= x1 or y0 >= y1:
        x0, y0, x1, y1 = r[0], r[1], r[2], r[3]
    dx, dy = p2[0] - p1[0], p2[1] - p1[1]
    t0, t1 = 0.0, 1.0
    for p, q in ((-dx, p1[0] - x0), (dx, x1 - p1[0]),
                 (-dy, p1[1] - y0), (dy, y1 - p1[1])):
        if p == 0:
            if q < 0:
                return None
        else:
            t = q / p
            if p < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return None
    return (
        (p1[0] + t0 * dx, p1[1] + t0 * dy),
        (p1[0] + t1 * dx, p1[1] + t1 * dy),
    )


def seg_rect_hit(p1, p2, r, margin=0.0):
    """Liang-Barsky：线段与（内缩 margin 后的）矩形是否相交。"""
    return seg_rect_clip(p1, p2, r, margin) is not None


def point_in_rect(pt, box, eps=0.05):
    return (box[0] - eps <= pt[0] <= box[2] + eps
            and box[1] - eps <= pt[1] <= box[3] + eps)


def rect_contains(outer, inner, margin=0.0):
    """outer (x0,y0,x1,y1) 是否完全包含（内缩 margin 后的）inner。"""
    x0, y0, x1, y1 = inner[0] + margin, inner[1] + margin, inner[2] - margin, inner[3] - margin
    if x0 >= x1 or y0 >= y1:
        x0, y0, x1, y1 = inner[0], inner[1], inner[2], inner[3]
    return (outer[0] <= x0 and outer[1] <= y0
            and outer[2] >= x1 and outer[3] >= y1)


def rect_overlap(a, b, margin=0.0):
    """两个矩形在（对 b 内缩 margin 后）是否正面积相交。"""
    x0, y0, x1, y1 = b[0] + margin, b[1] + margin, b[2] - margin, b[3] - margin
    if x0 >= x1 or y0 >= y1:
        x0, y0, x1, y1 = b[0], b[1], b[2], b[3]
    return a[0] < x1 and a[2] > x0 and a[1] < y1 and a[3] > y0


def rect_intersection_size(a, b):
    """返回两个矩形交集的 (宽, 高)，不相交返回 (0, 0)。"""
    iw = min(a[2], b[2]) - max(a[0], b[0])
    ih = min(a[3], b[3]) - max(a[1], b[1])
    if iw <= 0 or ih <= 0:
        return 0.0, 0.0
    return iw, ih


def flatten(a, b, c, d, depth=0):
    """Split cubic until both controls lie within 0.08 pt of the chord segment."""
    dx, dy = d[0] - a[0], d[1] - a[1]

    def close(p):
        x, y = p[0] - a[0], p[1] - a[1]
        u = max(0, min(1, (x * dx + y * dy) / (dx * dx + dy * dy or 1)))
        return (x - u * dx) ** 2 + (y - u * dy) ** 2 <= .08 ** 2

    if depth >= 16 or (close(b) and close(c)):
        yield a, d
        return

    def mid(x, y):
        return ((x[0] + y[0]) / 2, (x[1] + y[1]) / 2)

    ab, bc, cd = mid(a, b), mid(b, c), mid(c, d)
    left, right = mid(ab, bc), mid(bc, cd)
    pivot = mid(left, right)
    yield from flatten(a, ab, left, pivot, depth + 1)
    yield from flatten(pivot, right, cd, d, depth + 1)


def _is_white_fill(d):
    fill = d.get('fill')
    if not fill:
        return False
    op = d.get('fill_opacity')
    if op is not None and op < OPAQUE:
        return False
    return all(c >= WHITE for c in fill)


def _is_thin_rule_bbox(bb):
    """过滤极薄水平下划线/分数线样字形，保留正常负号与短横杠。"""
    w = bb[2] - bb[0]
    h = bb[3] - bb[1]
    if w <= 0 or h <= 0:
        return True
    return (h < 1.0 and w > 8.0) or (h < 0.45 and w > 4.0 * h)


def _is_closed_items(items, tol=0.5):
    """判断路径端点是否几何闭合（捕获 closePath=False 的圆/多边形白底光晕）。"""
    start = None
    end = None
    for it in items:
        kind = it[0]
        if kind in ('l', 'c'):
            p0 = it[1]
            p1 = it[-1]
            if start is None:
                start = (float(p0[0]), float(p0[1]))
            end = (float(p1[0]), float(p1[1]))
        elif kind == 're':
            return True
        elif kind == 'qu':
            return True
    if start is None or end is None:
        return False
    return ((start[0] - end[0]) ** 2 + (start[1] - end[1]) ** 2) <= tol * tol


def _is_full_page_rect(box, page_rect, ratio=0.90):
    """跳过整页白色背景矩形，避免将其误判为白底光晕。"""
    if page_rect is None:
        return False
    pa = max((page_rect.x1 - page_rect.x0) * (page_rect.y1 - page_rect.y0), 1e-6)
    ba = max(box[2] - box[0], 0.0) * max(box[3] - box[1], 0.0)
    return ba / pa >= ratio


def page_draw_layers(page):
    """返回 (stroke_segs, white_boxes)。

    stroke_segs: [(p1, p2, seqno)] —— 可见描边线段（跳过无描边的纯白填充盒）。
    white_boxes: [(bbox, seqno)] —— 不透明白色/近白矩形/闭合光晕及其绘制顺序。
    """
    stroke_segs = []
    white_boxes = []
    page_rect = getattr(page, 'rect', None)
    try:
        drawings = page.get_drawings()
    except Exception:
        return stroke_segs, white_boxes
    for idx, d in enumerate(drawings):
        seq = d.get('seqno', idx)
        is_white = _is_white_fill(d)
        has_stroke = d.get('color') is not None
        items = d.get('items', [])
        if is_white and len(items) == 1 and items[0][0] == 're':
            rr = items[0][1]
            box = (rr.x0, rr.y0, rr.x1, rr.y1)
            if not _is_full_page_rect(box, page_rect):
                white_boxes.append((box, seq))
        elif is_white and d.get('rect') is not None and (d.get('closePath') or _is_closed_items(items)):
            # 闭合白色多边形/圆光晕（兼容 xdvipdfmx/PyMuPDF 的 closePath=False 圆路径）
            rr = d['rect']
            box = (rr.x0, rr.y0, rr.x1, rr.y1)
            if not _is_full_page_rect(box, page_rect):
                white_boxes.append((box, seq))
        if not has_stroke:
            # 无描边纯白填充盒不计为碰撞线段
            if is_white:
                continue
        for it in items:
            if it[0] == 'l':
                stroke_segs.append((it[1], it[2], seq))
            elif it[0] == 're':
                r = it[1]
                corners = [(r.x0, r.y0), (r.x1, r.y0),
                           (r.x1, r.y1), (r.x0, r.y1)]
                for k in range(4):
                    stroke_segs.append((corners[k], corners[(k + 1) % 4], seq))
            elif it[0] == 'qu':
                q = it[1]
                corners = [(q.ul.x, q.ul.y), (q.ur.x, q.ur.y),
                           (q.lr.x, q.lr.y), (q.ll.x, q.ll.y)]
                for k in range(4):
                    stroke_segs.append((corners[k], corners[(k + 1) % 4], seq))
            elif it[0] == 'c':
                stroke_segs.extend((a, b, seq) for a, b in flatten(*it[1:5]))
    return stroke_segs, white_boxes


def word_seqnos(page):
    """返回 [(bbox, seqno)]，来自 get_texttrace() 的字形绘制顺序。"""
    items = []
    try:
        trace = page.get_texttrace()
    except Exception:
        return items
    for t in trace:
        bb = t.get('bbox')
        seq = t.get('seqno')
        if bb is not None and seq is not None:
            items.append(((bb[0], bb[1], bb[2], bb[3]), seq))
    return items


def _split_span_clusters(chars, seq):
    """将单个 texttrace span 的字形切分为同行、水平连续的紧致字簇。

    XeLaTeX 会把跨行正文或间距很大的片段放进同一个 texttrace span；
    若直接对整 span 取 min/max，会把多行压成一个巨大矩形，制造海量误报。
    """
    clusters = []
    cur_boxes = []
    cur_chars = []
    prev_box = None

    def flush():
        if not cur_boxes:
            return
        text = ''.join(cur_chars).strip()
        if text:
            r = (
                min(b[0] for b in cur_boxes),
                min(b[1] for b in cur_boxes),
                max(b[2] for b in cur_boxes),
                max(b[3] for b in cur_boxes),
            )
            s_tuple = (seq, seq) if seq is not None else None
            clusters.append({'bbox': r, 'text': text[:40], 'seq': s_tuple})
        cur_boxes.clear()
        cur_chars.clear()

    for ch in chars:
        if len(ch) < 4:
            continue
        u, _, _, cbb = ch[0], ch[1], ch[2], ch[3]
        s = chr(u) if isinstance(u, int) else str(u)
        if s.isspace():
            continue
        if cbb is None or _is_thin_rule_bbox(cbb):
            continue
        b = (float(cbb[0]), float(cbb[1]), float(cbb[2]), float(cbb[3]))
        if prev_box is not None:
            ph = max(prev_box[3] - prev_box[1], 1e-6)
            h = max(b[3] - b[1], 1e-6)
            pyc = (prev_box[1] + prev_box[3]) * 0.5
            yc = (b[1] + b[3]) * 0.5
            pw = max(prev_box[2] - prev_box[0], 1e-6)
            w = max(b[2] - b[0], 1e-6)
            line_jump = abs(yc - pyc) > 0.55 * max(ph, h)
            back_jump = b[0] < prev_box[2] - 0.5 * min(pw, w)
            wide_gap = (b[0] - prev_box[2]) > max(4.0, 1.2 * max(ph, h))
            if line_jump or back_jump or wide_gap:
                flush()
        cur_boxes.append(b)
        cur_chars.append(s)
        prev_box = b
    flush()
    return clusters


def extract_text_items(page, bbox_mode='glyph'):
    """返回 (items, effective_source)。

    每项为 {'bbox': (x0,y0,x1,y1), 'text': str, 'seq': (min_s, max_s) or None}。
    """
    trace_items = word_seqnos(page)
    if bbox_mode == 'glyph':
        try:
            trace = page.get_texttrace()
        except Exception:
            trace = []
        items = []
        for t in trace:
            bb = t.get('bbox')
            seq = t.get('seqno')
            if bb is None:
                continue
            chars = t.get('chars') or []
            clusters = _split_span_clusters(chars, seq)
            if clusters:
                items.extend(clusters)
        if items:
            return items, 'glyph'

    # word 模式或 glyph 回退
    items = []
    for w in page.get_text('words'):
        r = (w[0], w[1], w[2], w[3])
        text = w[4].strip()
        if not text:
            continue
        wseq = estimate_word_seq(r, trace_items)
        items.append({'bbox': r, 'text': text[:40], 'seq': wseq})
    return items, 'word'


def estimate_word_seq(r, trace_items):
    """取落在 word bbox 内的 texttrace seqno（最小值用于检测被后画填充盖住）。"""
    hits = [seq for bb, seq in trace_items if rect_overlap(bb, r, margin=0.0)]
    return (min(hits), max(hits)) if hits else None


def find_text_overlaps(items, pno, min_w=1.0, min_h_ratio=0.35):
    """检测同一页内两个独立文本簇 bbox 是否实质重叠。"""
    hits = []
    n = len(items)
    for i in range(n):
        a = items[i]
        ra = a['bbox']
        ha = max(ra[3] - ra[1], 1e-6)
        for j in range(i + 1, n):
            b = items[j]
            # 同一 seqno 绘制批次内的子字符不视为互撞
            if a['seq'] is not None and b['seq'] is not None and a['seq'] == b['seq']:
                continue
            rb = b['bbox']
            iw, ih = rect_intersection_size(ra, rb)
            if iw <= min_w or ih <= 0:
                continue
            hb = max(rb[3] - rb[1], 1e-6)
            if ih / min(ha, hb) < min_h_ratio:
                continue
            hits.append({
                'page': pno,
                'word': f"{a['text']} <-> {b['text']}"[:40],
                'bbox': [round(v, 1) for v in (
                    max(ra[0], rb[0]), max(ra[1], rb[1]),
                    min(ra[2], rb[2]), min(ra[3], rb[3]),
                )],
                'reason': 'text_overlap',
            })
    return hits


def check_pages(pdf_path, pages, margin=0.5, bbox_mode='glyph', check_text_overlap=True):
    """检查指定物理页（1 起），返回 (real, masked)。"""
    try:
        import pymupdf as fitz
    except ImportError:
        import fitz

    real, masked = [], []
    with fitz.open(pdf_path) as doc:
        for pno in pages:
            page = doc[pno - 1]
            stroke_segs, white_boxes = page_draw_layers(page)
            text_items, eff_source = extract_text_items(page, bbox_mode=bbox_mode)
            for item in text_items:
                r = item['bbox']
                text = item['text']
                wseq = item['seq']
                # 1) 检查是否有不透明白色/近白填充严格画在文字之后（可能盖字）
                occluded_fill = False
                if wseq is not None:
                    w_min = wseq[0]
                    for box, bseq in white_boxes:
                        if bseq > w_min and rect_overlap(box, r, margin):
                            occluded_fill = True
                            break
                # 2) 检查线段与文本框相交及与白底光晕的绘制顺序
                hit_masked = False
                reason = None
                for p1, p2, sseq in stroke_segs:
                    clipped = seg_rect_clip(p1, p2, r, margin)
                    if clipped is None:
                        continue
                    c1, c2 = clipped
                    valid_halo = False
                    early_halo = False
                    for box, bseq in white_boxes:
                        if not (point_in_rect(c1, box) and point_in_rect(c2, box)):
                            continue
                        if bseq > sseq and (wseq is None or bseq <= wseq[1]):
                            valid_halo = True
                            break
                        if bseq < sseq:
                            early_halo = True
                    if valid_halo:
                        hit_masked = True
                    else:
                        reason = 'drawn_over_halo' if early_halo else 'stroke'
                        break
                if reason is None and occluded_fill:
                    reason = 'occluded_by_fill'
                rec = {'page': pno, 'word': text[:40],
                       'bbox': [round(v, 1) for v in r],
                       'bbox_source': eff_source}
                if reason is not None:
                    rec['reason'] = reason
                    real.append(rec)
                elif hit_masked:
                    masked.append(rec)
            # 3) 字—字实质重叠检测
            if check_text_overlap:
                for ov in find_text_overlaps(text_items, pno):
                    ov['bbox_source'] = eff_source
                    real.append(ov)
    return real, masked


def main():
    ap = argparse.ArgumentParser(description='glyph-vs-vector collision, text overlap, and z-order check')
    ap.add_argument('pdf')
    ap.add_argument('--pages', required=True, help='1-based, e.g. 469,471,500-520')
    ap.add_argument('--margin', type=float, default=0.5,
                    help='shrink text bbox by this many pt on each side')
    ap.add_argument('--bbox-mode', choices=('glyph', 'word'), default='glyph',
                    help='use tight glyph bboxes (default) or legacy word bboxes')
    ap.add_argument('--no-text-overlap', action='store_true',
                    help='disable text-to-text overlap detection')
    ap.add_argument('--json', dest='json_out', help='write full report as JSON')
    a = ap.parse_args()

    sys.stdout.reconfigure(encoding='utf-8')

    pages = []
    for part in a.pages.split(','):
        if '-' in part:
            lo, hi = (int(x) for x in part.split('-'))
            pages.extend(range(lo, hi + 1))
        else:
            pages.append(int(part))

    real, masked = check_pages(
        a.pdf, pages, a.margin,
        bbox_mode=a.bbox_mode,
        check_text_overlap=(not a.no_text_overlap),
    )
    for pno in pages:
        pr = sum(1 for x in real if x['page'] == pno)
        pm = sum(1 for x in masked if x['page'] == pno)
        print(f'p{pno}: real={pr} masked={pm}')

    for x in real:
        print(f"REAL  p{x['page']}  [{x['reason']}]  {x['word']!r}  bbox={x['bbox']}")
    halo_over = sum(1 for x in real if x['reason'] == 'drawn_over_halo')
    fill_over = sum(1 for x in real if x['reason'] == 'occluded_by_fill')
    text_ov = sum(1 for x in real if x['reason'] == 'text_overlap')
    print(f'\nREAL={len(real)} (drawn_over_halo={halo_over}, occluded_by_fill={fill_over}, text_overlap={text_ov})'
          f'  MASKED={len(masked)}  -> {"FAIL" if real else "PASS"}')

    if a.json_out:
        io.open(a.json_out, 'w', encoding='utf-8', newline='\n').write(
            json.dumps({'pdf': a.pdf, 'pages': pages, 'margin': a.margin,
                        'bbox_mode': a.bbox_mode,
                        'check_text_overlap': not a.no_text_overlap,
                        'real': real, 'masked': masked},
                       ensure_ascii=False, indent=2))
    sys.exit(1 if real else 0)


if __name__ == '__main__':
    main()

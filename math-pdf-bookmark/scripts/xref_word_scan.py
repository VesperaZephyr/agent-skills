"""First-pass Chinese references from WinOCR word boxes and reviewed target maps."""
import bisect
import collections
import json
import re
import unicodedata
from pathlib import Path

from ocr_rows import parse_header

ID = r'\d{1,3}(?:\.\d{1,3}){1,2}'
KIND = r'定理|引理|推论|命题|定义|例题|例'
RESULT = re.compile(
    rf'(?:(?P<scope>{ID})(?:中的?|的)?)?(?P<kind>{KIND})'
    rf'(?P<num>\d{{1,3}}(?:\.\d{{1,3}}){{0,2}})(?!\d|\.\d)'
)
EQUATION = re.compile(rf'\((?P<num>{ID}|\d{{1,3}})\)')
SECTION = re.compile(rf'(?:§|参见|见|按照|利用|回顾)(?P<num>{ID})(?!\d|\.\d|(?:中的?|的)?(?:{KIND}))')
BIB = re.compile(r'\[(?P<num>\d{1,3})\]')
CUE = re.compile(r'(?:由|按|对|式|方程|根据|利用|见|从|用|即|条件|满足|结合|上面|下列|代入|不等式|比较)(?:上述|上式|等式|公式|下式)?(?:\(\d{1,3}\)[、,和及与])*$')
PROSE = re.compile(r'中的?|的|可知|可得|给出|和|及|指出|说明|告诉|表明')


def read_words(path):
    pages = collections.defaultdict(list)
    with Path(path).open(encoding='utf-8-sig') as source:
        header = parse_header(next(source).strip())
        if not header or header['dpi'] * header['scale'] <= 0:
            raise ValueError('Render with winocr.ps1 -Words -Dpi and keep the DPI header')
        scale = 72 / (header['dpi'] * header['scale'])
        page = None
        for line in source:
            if line.startswith('#####'):
                page = int(re.search(r'page_(\d+)\.png', line)[1])
                continue
            y, x0, x1, height, raw = line.rstrip('\r\n').split('\t', 4)
            y, x0, x1, height = [int(value) * scale for value in (y, x0, x1, height)]
            text = ''.join(unicodedata.normalize('NFKC', raw).split()).translate(str.maketrans('∙·', '..'))
            if page is not None and text and x1 > x0 and height > 0:
                pages[page].append((text, (x0, y, x1, y + height)))
    return pages


def bounds(boxes):
    return (min(b[0] for b in boxes), min(b[1] for b in boxes),
            max(b[2] for b in boxes), max(b[3] for b in boxes))


def visual_rows(words, tolerance):
    """Bucket by bottom edge. Fixed bucket anchors prevent transitive merges."""
    bins = []
    for text, box in sorted(words, key=lambda item: (item[1][3], item[1][0])):
        if bins and box[3] - bins[-1][0] <= tolerance:
            bins[-1][1].append((text, box))
        else:
            bins.append((box[3], [(text, box)]))
    rows = []
    for _, words in bins:
        words.sort(key=lambda item: item[1][0])
        text = ''.join(word for word, _ in words)
        boxes = [box for word, box in words for _ in word]
        edges = {0, len(text)}
        offset = 0
        for word, _ in words:
            offset += len(word)
            edges.add(offset)
        rows.append((text, boxes, edges, bounds(boxes)))
    return sorted(rows, key=lambda row: (row[3][1], row[3][0]))


def read_map(path):
    if not path:
        return {}
    data = json.loads(Path(path).read_text(encoding='utf-8-sig'))
    for key, value in data.items():
        page, y = value
        if not isinstance(page, int) or page < 0 or not isinstance(y, (int, float)) or y < 0:
            raise ValueError(f'Invalid target {key}: expected [0-based page, y in points]')
    return data


def cmd_scan_words(args):
    import pymupdf as fitz

    sections = read_map(args.sections)
    bibliography = read_map(args.bibliography_map)
    scopes = sorted((page, y, key) for key, (page, y) in sections.items()
                    if key.count('.') == args.scope_depth - 1)
    if args.local_numbering and not scopes:
        raise ValueError('Local numbering requires a reviewed section map at --scope-depth')
    positions = [(p, y) for p, y, _ in scopes]

    def scope(page, y):
        index = bisect.bisect_right(positions, (page, y)) - 1
        return scopes[index][2] if index >= 0 else ''

    with fitz.open(args.pdf) as pdf:
        geometry = [page.rect for page in pdf]
    start, stop = args.body
    if not 0 <= start <= stop < len(geometry):
        raise ValueError('--body must be an inclusive 0-based page range within the PDF')
    for page, y in [*sections.values(), *bibliography.values()]:
        if page >= len(geometry) or y >= geometry[page].height:
            raise ValueError(f'Target outside page {page}: y={y}')
    rows = {p: visual_rows(words, args.baseline_pt)
            for p, words in read_words(args.words).items() if start <= p <= stop}
    targets = collections.defaultdict(list)
    for kind, mapping in [('Section', sections), ('bibliography', bibliography)]:
        for number, (page, y) in mapping.items():
            targets[kind, '', number].append((page, y, number))

    def key(kind, number, page, y, explicit=None):
        local = args.local_numbering and '.' not in number and kind not in ('Section', 'bibliography')
        return ('例' if kind == '例题' else kind, (explicit or scope(page, y)) if local else '', number)

    definitions = set()
    for page, scan_rows in rows.items():
        for row_id, (text, boxes, edges, box) in enumerate(scan_rows):
            x, y, _, _ = box
            if y < args.ymin:
                continue
            if match := RESULT.match(text):
                if (not match['scope'] and x <= args.heading_xmax
                        and not PROSE.match(text[match.end():])):
                    k = key(match['kind'], match['num'], page, y)
                    targets[k].append((page, y, text))
                    definitions.add((page, row_id, 0))
            for match in EQUATION.finditer(text):
                a, b = match.span()
                if (match['num'] != '0' and b == len(text) and boxes[a][0] >= geometry[page].width * args.equation_right
                        and (a == 0 or boxes[a][0] - boxes[a - 1][2] >= args.equation_gap)):
                    k = key('Equation', match['num'], page, y)
                    targets[k].append((page, y, text))
                    definitions.add((page, row_id, a))

    skipped, links = [], []
    seen = set()

    def record(page, k, source, fragments):
        candidates = targets.get(k, [])
        rects = [bounds(boxes[a:b]) for boxes, _, a, b in fragments]
        if any(any(right[0] - left[2] > args.reference_gap
                   for left, right in zip(boxes[a:b], boxes[a+1:b]))
               for boxes, _, a, b in fragments):
            skipped.append(dict(page=page + 1, kind=k[0], scope=k[1], num=k[2],
                                text=source, rects=rects, why='wide-token-gap'))
            return
        if len(candidates) != 1:
            why = 'ambiguous-target' if candidates else 'no-target'
        elif any(a not in edges or b not in edges for _, edges, a, b in fragments):
            why = 'needs-character-boxes'
        else:
            target_page, target_y, target_text = candidates[0]
            if any(not fitz.Rect(rect) in geometry[page] or rect[3] - rect[1] > 28 for rect in rects):
                why = 'bad-geometry'
            else:
                for rect in rects:
                    if page == target_page and abs(rect[1] - target_y) < 10:
                        continue
                    token = (page, rect, target_page, target_y)
                    if token not in seen:
                        seen.add(token)
                        links.append(dict(page=page + 1, page0=page, rect=rect, text=source,
                                          kind=k[0], num=k[2], target_page=target_page + 1,
                                          target_y=target_y, target_text=target_text[:80],
                                          exact=True, how='ocr-word-boundaries'))
                return
        skipped.append(dict(page=page + 1, kind=k[0], scope=k[1], num=k[2], text=source, rects=rects, targets=candidates, why=why))

    for page, scan_rows in rows.items():
        for row_id, (text, boxes, edges, box) in enumerate(scan_rows):
            if box[1] < args.ymin:
                continue
            occupied = []
            for pattern, kind in [(RESULT, None), (EQUATION, 'Equation'),
                                  (SECTION, 'Section'), (BIB, 'bibliography')]:
                for match in pattern.finditer(text):
                    a, b = match.span()
                    if ((page, row_id, a) in definitions
                            or any(a < end and b > begin for begin, end in occupied)):
                        continue
                    if kind == 'Section' and not text[a:b].startswith('§'):
                        a, b = match.span('num')
                    if kind == 'Equation' and '.' not in match['num']:
                        if (match['num'] == '0'
                                or not (CUE.search(text[:a]) or text[b:].startswith(('式', '两式')))):
                            continue
                    if kind is None:
                        occupied.append((a, b))
                    k = key(kind or match['kind'], match['num'], page, box[1],
                            match['scope'] if kind is None else None)
                    record(page, k, text[a:b], [(boxes, edges, a, b)])
                    if kind is None and '.' not in match['num']:
                        offset = b
                        while more := re.match(r'[、,和及与](\d{1,3})(?![.\d])', text[offset:]):
                            end = offset + more.end()
                            begin = offset + more.start(1)
                            record(page, (k[0], k[1], more[1]), text[begin:end],
                                   [(boxes, edges, begin, end)])
                            offset = end
            if row_id + 1 == len(scan_rows):
                continue
            next_text, next_boxes, next_edges, next_box = scan_rows[row_id + 1]
            if (not 9 < next_box[1] - box[1] < args.line_gap
                    or box[2] < geometry[page].width * .72 or next_box[0] > args.heading_xmax):
                continue
            tail = re.search(rf'({ID}[定引命推]?)$', text)
            if tail:
                size = len(tail[0])
                match = RESULT.match(tail[0] + next_text)
                if match and match['scope'] and match.end() > size:
                    end = match.end() - size
                    k = key(match['kind'], match['num'], page, box[1], match['scope'])
                    record(page, k, match[0], [(boxes, edges, tail.start(), len(text)),
                                              (next_boxes, next_edges, 0, end)])

    for path, data in [(args.report, links), (args.skipped, skipped)]:
        Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf-8')
    print('links', dict(collections.Counter(link['kind'] for link in links)))
    print('skipped', dict(collections.Counter(item['why'] for item in skipped)))

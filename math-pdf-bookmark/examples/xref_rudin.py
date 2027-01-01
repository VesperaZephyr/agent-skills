"""Reproduce the reviewed cross-reference supplement for the calibrated Rudin scan.

Use the English Windows OCR word caches generated from this scan. The companion
guide specifies the rendering geometry, review workflow, and adaptation points.
This profile is edition- and scan-specific.
"""

import argparse
import bisect
import collections
import hashlib
import json
import re
import shutil
import unicodedata
from pathlib import Path

import pymupdf as f


def digest(path):
    with path.open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest()


def validate_rudin(doc):
    headings = {title: page for _, title, page in doc.get_toc()}
    if (
        len(doc) != 433
        or headings.get("Chapter 1  Topological Vector Spaces") != 13
        or headings.get("Chapter 13  Unbounded Operators") != 357
        or headings.get("Appendix B  Notes and Comments") != 406
        or headings.get("Bibliography") != 421
    ):
        raise ValueError("This scan does not match the Rudin profile. See the guide.")
    if any(page.rotation for page in doc):
        raise ValueError("The Rudin profile requires unrotated pages.")


def validate_ocr_header(path, dpi):
    with path.open(encoding="utf-8-sig") as handle:
        header = handle.readline().strip()
    if header != f"#dpi={dpi};scale=1;lang=en-US":
        raise ValueError(f"{path} requires English word OCR at {dpi} DPI and unit scale.")


def render(doc, work):
    for subdir, start, stop, dpi, clip in (
        ("pages", 7, 420, 240, None),
        ("left-margin", 12, 406, 360, f.Rect(10, 28, 92, 572)),
    ):
        directory = work / subdir
        directory.mkdir(exist_ok=True)
        for i in range(start, stop):
            doc[i].get_pixmap(
                dpi=dpi, clip=clip, colorspace=f.csGRAY, annots=False
            ).save(directory / f"page_{i:03}.png")


def analyze(d, work):
    toc = d.get_toc(simple=False)
    validate_rudin(d)
    validate_ocr_header(work / 'words.txt', 240)
    validate_ocr_header(work / 'margin-words.txt', 360)
    chaps = {int(t.split()[1]): p - 1 for _, t, p, _ in toc if t.startswith('Chapter')}
    # Low-level page indices are zero-based; the book has two folio-offset changes.
    chap_pages = list(chaps.values()) + [399]
    ex_pages = [(p - 1, round(a['to'].y)) for _, t, p, a in toc if t == 'Exercises']
    win = collections.defaultdict(list)
    i = -1
    for line in (work / 'words.txt').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('#####'):
            i = int(re.search('page_(\\d+)', line)[1])
        elif i >= 0 and '\t' in line:
            y, x, r, h, t = line.split('\t', 4)
            y, x, r, h = [int(z) * 0.3 for z in (y, x, r, h)]
            win[i].append((x, y, r, y + h, t))

    def rect(parts):
        return (min((b[0] for b in parts)), min((b[1] for b in parts)), max((b[2] for b in parts)), max((b[3] for b in parts)))

    def norm(s):
        return ''.join((unicodedata.normalize('NFKC', c) if len(unicodedata.normalize('NFKC', c)) == 1 else c for c in s)).replace('\xa0', ' ')

    # Reconstruct baselines and keep OCR word rectangles as the source geometry.
    def rows_win(words):
        bands = []
        for x, y, r, b, t in sorted(words, key=lambda w: (w[1] + w[3]) / 2):
            center = (y + b) / 2
            if bands and abs(bands[-1][0] - center) < 3.4:
                bands[-1][1].append((x, y, r, b, t))
            else:
                bands.append((center, [(x, y, r, b, t)]))
        for _, band in bands:
            cs = []
            for x, y, r, b, t in sorted(band):
                split = re.fullmatch('(\\d+\\.\\d+)([-–])(\\d+\\.\\d+)([.,;)]?)', t)
                if split:
                    unit = (r - x) / len(t)
                    pos = 0
                    for sub in split.groups():
                        cs.extend([(c, (x + pos * unit, y, x + (pos + len(sub)) * unit, b)) for c in sub])
                        pos += len(sub)
                    cs.append((' ', None))
                else:
                    cs.extend([(c, (x, y, r, b)) for c in t] + [(' ', None)])
            yield (rect([b for _, b in cs if b]), norm(''.join((c for c, _ in cs))), [b for _, b in cs])

    # The embedded OCR can help identify headings, but distorts inline x positions.
    def native_rows(i):
        rows = []
        for block in d[i].get_text('rawdict', flags=f.TEXTFLAGS_RAWDICT & ~f.TEXT_PRESERVE_IMAGES)['blocks']:
            for line in block['lines']:
                chars = [ch for span in line['spans'] for ch in span['chars']]
                rows.append((line['bbox'], norm(''.join((ch['c'] for ch in chars))), [ch['bbox'] for ch in chars]))
        return sorted(rows, key=lambda row: (row[0], row[1]))

    def boxes(cs, a, b):
        return rect([z for z in cs[a:b] if z is not None])
    winrows = {i: list(rows_win(ws)) for i, ws in win.items()}
    if any((i not in win for i in [*chaps.values(), 399, 405, 419])):
        raise ValueError('The English word OCR cache is missing required content pages')
    N = '[0-9IlO]'
    dot = '[.∙•·⋅,]'
    NUM = f'(?:(?P<c>{N}(?: *[0-3])?) *{dot} *(?P<n>{N}(?: *{N})?)|(?P<one>[LlI])(?P<tail>\\d{{1,2}}))'

    def digits(s):
        return int(s.replace(' ', '').translate(str.maketrans('IlLO', '1110')))

    def number(m):
        return (1, int(m['tail'])) if m['tail'] else (digits(m['c']), digits(m['n']))
    HDR = re.compile(f'^ *{NUM}(?= +[^\\W\\d_])', 0)
    E = re.compile('\\( *([0-9IlO](?: *[0-9IlO])?) *\\)')
    RANGE = range(7, 420)
    margins = {}
    for i in RANGE:
        wr = winrows.get(i, [])
        xs = [b[0] for b, s, cs in wr if b[1] > 28 and b[2] - b[0] > 190]
        margins[i] = min(xs) if xs else 20

    def getchapter(i):
        return bisect.bisect_right(chap_pages, i)

    def exercise(i, y, c):
        return c in chaps and (i, y) >= ex_pages[c - 1]
    # Sections, statements and examples share the chapter.section number stream.
    head = collections.defaultdict(list)
    eqraw = collections.defaultdict(list)
    ex = collections.defaultdict(list)
    for i in RANGE:
        c = getchapter(i)
        left = margins[i]
        for src, rows in [('win', winrows.get(i, [])), ('old', native_rows(i))]:
            for b, s, cs in rows:
                x, y, r, _ = b
                if y < 30 or y > 570:
                    continue
                m = HDR.match(s)
                if 1 <= c <= 13 and (not exercise(i, y, c)) and m and (-9 < x - left < 33):
                    key = number(m)
                    if key[0] == c and 0 < key[1] < 69:
                        head[key].append((i, y, src, s, b))
                if i >= 399 and i < 406 and (abs(x - left) < 14):
                    m = re.match('^([AB])\\.? *([1-9]\\d?) +[A-Z]', s)
                    if m:
                        head[m[1], int(m[2])].append((i, y, src, s, b))
                if exercise(i, y, c) and abs(x - left) < 12:
                    m = re.match('^([1-9]\\d?) *[.∙·•] +[^\\W\\d_]', s)
                    if m:
                        ex[c, int(m[1])].append((i, y, src, s, b))
                m = E.match(s)
                if m and -9 < x - left < 33:
                    bnum = boxes(cs, *m.span())
                    after = [q[0] for q in cs[m.end():] if q]
                    if src == 'win':
                        after = [z for z in after if z >= bnum[2] - 0.1]
                    if not after or min(after) > bnum[2] + 7:
                        eqraw[i].append((digits(m[1]), y, src, s, bnum))
    # Isolate the left margin to recover display labels missed in the full-page OCR.
    for line in (work / 'margin-words.txt').read_text(encoding='utf-8-sig').splitlines():
        if line.startswith('#####'):
            left_page = int(re.search('page_(\\d+)', line)[1])
            continue
        if '\t' not in line:
            continue
        yy, xx, rr, hh, t = line.split('\t', 4)
        y, x, right, h = (float(yy) * 0.2 + 28, float(xx) * 0.2 + 10, float(rr) * 0.2 + 10, float(hh) * 0.2)
        m = E.fullmatch(norm(t))
        if not m or right - x > 19 or (not 30 < y < 565) or (not -6 < x - margins[left_page] < 33):
            continue
        n = digits(m[1])
        if n == 0 or any((abs(r[1] - y) < 5 and r[0] == n for r in eqraw[left_page])):
            continue
        above = [(b, s) for b, s, _ in winrows[left_page] if abs(b[1] - y) < 4]
        if any((re.match('^\\s*\\( *[a-zA-Z] *\\) +[A-Z][a-z]+', s) and abs(b[0] - x) < 6 for b, s in above)):
            continue
        if any(('(' in s and (not E.match(s)) and (b[0] < x - 2) and (b[2] > x + 8) for b, s in above)):
            continue
        eqraw[left_page].append((n, y, 'strip', t, (x, y, right, y + h)))

    def clusters(v, tol=5):
        out = []
        for item in sorted(v):
            if out and item[0] == out[-1][0][0] and (item[1] - out[-1][0][1] < tol):
                out[-1].append(item)
            else:
                out.append([item])
        return out

    def strength(group, left):
        s = ' '.join((x[3] for x in group))
        return 4 * bool(re.search('theore\\s*m|lemma|definit|example|corollary|remark|proposition', s, re.I)) + 2 * len({x[2] for x in group}) + 2 * (group[0][2] == 'win') + (abs(group[0][4][0] - left) < 6) - 4 * bool(re.match('^\\S+\\s*(?:and|or|above|below)\\b', s, re.I))

    def choose(group):
        return min(group, key=lambda x: (x[2] != 'win', x[1]))
    heads = {}
    for c in (*chaps, 'A', 'B'):
        keys = sorted((k for k in head if k[0] == c))
        # Pick a monotone heading sequence, then expose it for review against the scan.
        paths = [(0, [])]
        for k in keys:
            more = []
            for g in clusters(head[k]):
                item = choose(g)
                start = max((p for p in paths if not p[1] or item[:2] > p[1][-1][1][:2]), key=lambda p: p[0])
                more.append((start[0] + 20 + strength(g, margins[item[0]]), start[1] + [(k, item)]))
            paths.extend(more)
        heads.update(max(paths, key=lambda p: p[0])[1])
    ex = {k: choose(max(clusters(v), key=lambda g: (len(g), -g[0][0], -g[0][1]))) for k, v in ex.items()}
    eq = {}
    for i, ls in eqraw.items():
        for n in {l[0] for l in ls}:
            for g in clusters([(i, y, src, s, b) for num, y, src, s, b in ls if num == n]):
                t = choose(g)
                eq[i, round(t[1]), n] = t

    def save(name, lines):
        (work / name).write_text('\n'.join(lines), encoding='utf-8')
    save('heads.txt', [f'{k} {i} {y:.1f} {src} {s[:125]}' for k, (i, y, src, s, b) in heads.items()])
    save('eq.txt', [f'{i} {y:.1f} {n} {src} {s[:110]}' for (p, _, n), (i, y, src, s, b) in sorted(eq.items())])
    # Print-verified heading 2.9 is absent from both OCR heading streams.
    manual_heads = {(2, 9): (57, 539, 'visual', '2.9 Theorem Suppose X and Y are topological vector spaces', (19, 539, 49, 549))}
    if (work / 'manual_heads.json').exists():
        for c, n, i, x, y, label in json.loads((work / 'manual_heads.json').read_text()):
            manual_heads[c, n] = (i, y, 'visual', label, (x, y, x + 30, y + 10))
    heads.update(manual_heads)
    seclocs = sorted(((a[0], a[1], k) for k, a in heads.items()))
    scope_starts = [(i, y) for i, y, _ in seclocs]

    def scope(i, y):
        idx = bisect.bisect_right(scope_starts, (i, y + 2))
        return seclocs[idx - 1][2] if idx else None
    # Formula counters reset at numbered text items, not at page boundaries.
    equations = collections.defaultdict(list)
    for (_, _, n), t in eq.items():
        i, y, *_ = t
        c = getchapter(i)
        if c and (not exercise(i, y, c)):
            equations[scope(i, y), n].append(t)
    for key, values in equations.items():
        primary = [t for t in values if t[2] != 'strip']
        if primary:
            equations[key] = primary
    # Print-verified labels that were missing, duplicated or misread in both caches.
    for c, section, n, i, x, y in [(7, 22, 2, 208, 37, 135), (9, 12, 9, 244, 44, 550), (10, 25, 1, 270, 19, 105), (10, 25, 2, 270, 19, 170), (10, 29, 2, 273, 42, 208), (11, 4, 5, 286, 19, 115), (11, 13, 7, 294, 18, 169), (11, 20, 1, 300, 42, 314), (11, 33, 5, 309, 42, 367), (12, 21, 15, 329, 42, 486.3), (13, 19, 6, 367, 42, 517)]:
        equations[(c, section), n] = [(i, y, 'visual', f'({n})', (x, y, x + 15, y + 12))]

    def typ(t):
        s = t[3].lower()
        if re.search('lemma', s[:55]):
            return 'lemma'
        if re.search('proposition', s[:45]):
            return 'proposition'
        if re.search('corollar', s[:45]):
            return 'corollary'
        if re.search('theore *m', s[:50]):
            return 'theorem'
        return 'section'
    # Join adjacent lines to capture split citations and coordinated references.
    typed = re.compile('\\b(Sec(?:-\\s*|)tions?|Theorems?|Lemmas?|Propositions?|Corollar(?:y|ies)|Definitions?|Examples?|Remarks?)\\s+', re.I)
    numeric = re.compile(NUM + '(?!\\w)')
    conj = re.compile('\\s*(?:,\\s*(?:and\\s+)?|(?:and|or|through|to)\\s+|[-–]\\s*)', re.I)
    exercise_ref = re.compile('\\bExercises?\\s+([1-9]\\d?)(?!\\d)', re.I)
    chapter_ref = re.compile('\\bChapters?\\s+([1-9]\\d?)(?!\\d)', re.I)
    appendix_ref = re.compile('\\bAppendix\\s+([AB])\\b')
    app_num = re.compile('\\b([AB])\\.?([1-7])\\b')
    eq_cue = re.compile('\\b(?:by|from|of|in|via|use|using|see|apply|applying|have|obtain|gives?|using|under|compare|inequality|formula|equation|identity|relation|inequalities|equations|formulas|with|to|that|then|and|or|since|because|as|similarly|satisfies?|satisfying|establish(?:es|ed)?|proves?|proved|contradicts?|contradicting|form|sides?)\\s*(?:\\[\\s*)?$', re.I)
    eq_after = re.compile('^\\s*[,;]?\\s*(?:and|or|gives?|shows?|follows?|holds?|implies|asserts?|yields?|applied|is|was|establishes|we|with|one|for|which|above|below|can|remains|becomes|means|reduces|to)\\b', re.I)
    all_links = {i: d[i].get_links() for i in RANGE}

    def overlaps(a, b):
        a, b = (f.Rect(a), f.Rect(b))
        q = a & b
        return q.width > 0 and q.height > 0 and (q.width >= 0.4 * min(a.width, b.width)) and (q.height >= 0.44 * min(a.height, b.height))

    def chap_target(c):
        return next(((p - 1, float(a['to'].y), 'toc', t, (0, 0, 0, 0)) for _, t, p, a in toc if t.startswith(f'Chapter {c} ')))
    app_targets = {k: next(((p - 1, float(a['to'].y), 'toc', t, (0, 0, 0, 0)) for _, t, p, a in toc if t.startswith('Appendix ' + k))) for k in 'AB'}
    results = collections.defaultdict(list)
    missing = []

    def add(i, bb, t, kind, key, s, src):
        p, y, _, title, tbox = t
        if i == p and abs(bb[1] - y) < 7 and (abs(bb[0] - tbox[0]) < 12):
            return
        for l in results[i]:
            if overlaps(bb, l[1]):
                return
        results[i].append((i, bb, p, y, kind, str(key), s, title, src, tbox))

    def stream(rows):
        ss = []
        cc = []
        loc = []
        for b, s, cs in sorted(rows, key=lambda row: (row[0][1], row[0][0])):
            if not 30 < b[1] < 574:
                continue
            ss.append(s)
            cc.extend(cs)
            cc.append(None)
            loc.append(b)
        return ('\n'.join(ss) + '\n', cc)
    for i in RANGE:
        for src, rows in [('win', winrows.get(i, []))]:
            s, cs = stream(rows)

            def context(a, b):
                return s[max(0, a - 56):b + 60].replace('\n', ' / ').strip()

            def match_add(m, t, kind, key):
                bb = boxes(cs, *m.span())
                if bb[3] - bb[1] < 16 and 3 < bb[2] - bb[0] < 49:
                    add(i, bb, t, kind, key, context(*m.span()), src)
            for cue in typed.finditer(s):
                pos = cue.end()
                m = numeric.match(s, pos)
                while m:
                    k = number(m)
                    t = heads.get(k)
                    if t:
                        kind = cue[1].lower()
                        expected = next((g for g in ('theorem', 'lemma', 'proposition', 'corollar') if kind.startswith(g)), None)
                        if src == 'win' or expected is None or typ(t).startswith(expected):
                            match_add(m, t, 'section' if not expected else typ(t), k)
                    else:
                        missing.append((i, k, context(*m.span())))
                    sep = conj.match(s, m.end())
                    m = numeric.match(s, sep.end()) if sep else None
            if src == 'win':
                for m in numeric.finditer(s):
                    if m.start() and (s[m.start() - 1].isalnum() or s[m.start() - 1] in '.'):
                        continue
                    k = number(m)
                    t = heads.get(k)
                    if t and re.search('\\b(?:see|cf\\.|compare|by|according to|as in|of|from|in|use|using|in the proof of)\\s*$', s[max(0, m.start() - 36):m.start()], re.I):
                        match_add(m, t, typ(t), k)
            for group, pattern, klass in [(chaps, chapter_ref, 'chapter'), (app_targets, appendix_ref, 'appendix')]:
                for m in pattern.finditer(s):
                    key = int(m[1]) if klass == 'chapter' else m[1]
                    if key in group:
                        bb = boxes(cs, *m.span(1))
                        t = chap_target(key) if klass == 'chapter' else group[key]
                        if i != t[0]:
                            add(i, bb, t, klass, key, context(*m.span()), src)
            for cue in re.finditer('\\bChapters\\s+', s, re.I):
                start = re.match('([1-9]\\d?)\\b', s[cue.end():])
                if not start:
                    continue
                pos = cue.end() + start.end()
                while (sep := conj.match(s, pos)):
                    more = re.match('([1-9]\\d?)\\b', s[sep.end():])
                    if not more or int(more[1]) not in chaps:
                        break
                    pos = sep.end() + more.end()
                    key = int(more[1])
                    bb = boxes(cs, sep.end(), pos)
                    if bb[3] - bb[1] < 15:
                        add(i, bb, chap_target(key), 'chapter', key, context(sep.end(), pos), src)
            for m in app_num.finditer(s):
                k = (m[1], int(m[2]))
                if k in heads and re.search('\\b(?:theorem|section|appendix)\\s*$', s[max(0, m.start() - 35):m.start()], re.I):
                    match_add(m, heads[k], 'appendix section', k)
            for m in exercise_ref.finditer(s):
                c = getchapter(i)
                other = re.match('\\s+(?:of|in)\\s+Chapter\\s+(\\d{1,2})\\b', s[m.end():], re.I)
                prior = re.search('\\bChapter\\s+(\\d{1,2})\\s*[,;:]?\\s*$', s[max(0, m.start() - 28):m.start()], re.I)
                if other:
                    c = int(other[1])
                elif prior:
                    c = int(prior[1])
                k = (c, int(m[1]))
                t = ex.get(k)
                if t:
                    bb = boxes(cs, *m.span(1))
                    add(i, bb, t, 'exercise', k, context(*m.span()), src)
            named = {"Baire['’]s theorem": (2, 2), 'Banach\\s*[-–]\\s*Steinhaus theorem': (2, 5), 'open mapping theorem': (2, 11), 'closed graph theorem': (2, 15), "Milman['’]s theorem": (3, 25), "Bishop['’]s theorem": (5, 7), "Wiener['’]s theorem": (9, 4), 'Gelfand\\s*[-–]\\s*Mazur theorem': (10, 14), 'Hille\\s*[-–]\\s*Yosida theorem': (13, 37), "Tychonoff['’]s theorem": ('A', 3), "Ascoli['’]s theorem": ('A', 5)}
            for pat, key in named.items():
                for m in re.finditer('\\b' + pat + '\\b', s, re.I):
                    bb = boxes(cs, *m.span())
                    t = heads[key]
                    if bb[3] - bb[1] < 16 and scope(i, bb[1]) != key and (not re.match('\\s+(?:for|of)\\s+(?:an? |the )', s[m.end():], re.I)):
                        if not (i == t[0] and abs(bb[1] - t[1]) < 35):
                            add(i, bb, t, 'named theorem', key, context(*m.span()), src)
            for m in E.finditer(s):
                n = digits(m[1])
                a, b = m.span()
                bb = boxes(cs, a, b)
                if bb[2] - bb[0] > 23 or bb[3] - bb[1] > 16:
                    continue
                k = scope(i, bb[1])
                left = s[max(0, a - 110):a]
                right = s[b:b + 85]
                if n == 0 or i == 73 or getchapter(i) < 1 or (not k):
                    continue
                if re.match('\\s*\\w?\\s*[=<>≤≥+−→]', right) or re.search('\\b(?:exp|log|sin|cos|tan|lim|det|arg)\\s*$', left):
                    continue
                if re.match('\\s*\\w+\\s+[e∈]\\s+', right):
                    continue
                if re.match('[\\w\\])]', s[a - 1:a]) or re.match('[\\w(]', right):
                    continue
                ambiguous_label = i == 301 and n == 1 and (abs(bb[1] - 302) < 5)
                if not ambiguous_label and any((abs(y - bb[1]) < 6 and abs(t[4][0] - bb[0]) < 11 for (p, y, num), t in eq.items() if p == i and num == n)):
                    continue
                cue = eq_cue.search(left) or eq_after.match(right)
                if not cue and (not ambiguous_label):
                    continue
                line_start = s.rfind('\n', 0, a) + 1
                if a == line_start and (not eq_after.match(right)) and (not re.search('(?:follows? from|by|from|see|use|gives?)\\s*\\n$', left, re.I)) and (not (i == 301 and n == 1 and (abs(bb[1] - 302) < 5))):
                    continue
                local = s[line_start:s.find('\n', b)]
                if len(re.findall('[A-Za-z]{3,}', local)) < 2 and (not re.search('\\b(?:from|see|by)\\s*$', left, re.I)):
                    continue
                explicit = re.match('^\\s*(?:in|of|from)\\s+(?:the (?:proof|statement) of\\s+)?(?:(?:Section|Theorem|Lemma|Definition|Proposition|Example)\\s+)?' + NUM, right, 0)
                if not explicit:
                    explicit = re.match('^\\s*(?:to|and|or|through|,)\\s*\\( *\\d+ *\\)\\s+(?:of|in|from)\\s+(?:Section|Theorem|Lemma|Definition|Proposition|Example)\\s+' + NUM, right)
                if explicit:
                    k = number(explicit)
                targets = equations.get((k, n), [])
                if len(targets) > 1:
                    before = [t for t in targets if t[:2] < (i, bb[1])]
                    targets = before if len(before) == 1 and i * 600 + bb[1] - (before[0][0] * 600 + before[0][1]) < 180 else []
                if len(targets) != 1:
                    missing.append((i, ('eq', str(k), n), context(a, b)))
                    continue
                t = targets[0]
                if not explicit and (abs(t[0] - i) > 5 or exercise(i, bb[1], getchapter(i))):
                    continue
                match_add(m, t, 'equation', (k, n))
    flat = [l for i in sorted(results) for l in sorted(results[i], key=lambda l: (l[1][1], l[1][0]))]
    # Include legacy annotations with no candidate match in the review queue.
    from link_review import records
    (work / 'legacy.json').write_text(json.dumps(list(records(d)), indent=2), encoding='utf-8')
    # Match old annotations by row and destination before considering x overlap.
    moves = {}
    blocked = []
    filtered = []
    for i, rs in results.items():
        used = set()
        for l in all_links[i]:
            hits = [r for r in rs if r[2] == l['page'] and abs(r[3] - l['to'].y) < 16 and (abs(r[1][1] - l['from'].y0) < 5.5)]
            if len(hits) == 1 and sum((1 for x in all_links[i] if x['page'] == l['page'] and abs(x['to'].y - hits[0][3]) < 16 and (abs(x['from'].y0 - hits[0][1][1]) < 5.5))) == 1:
                hit = hits[0]
                used.add(hit)
                if not overlaps(hit[1], l['from']) or abs(hit[1][0] - l['from'].x0) > 5.5:
                    moves[l['xref']] = hit
        for r in rs:
            if r in used:
                continue
            conflicts = [l for l in all_links[i] if l['xref'] not in moves and overlaps(r[1], l['from'])]
            # Printed p. 28 cites 1.34; the original annotation went to a different page.
            if conflicts and i == 39 and (r[5] == '(1, 34)') and (len(conflicts) == 1) and (conflicts[0]['page'] == 37):
                moves[conflicts[0]['xref']] = r
            elif conflicts:
                blocked.append((r, [(l['xref'], l['page'], tuple(l['from'])) for l in conflicts]))
            else:
                filtered.append(r)
    flat = sorted(filtered, key=lambda l: (l[0], l[1][1], l[1][0]))
    save('blocked.txt', [str(x) for x in blocked])
    (work / 'moves.json').write_text(json.dumps(moves, ensure_ascii=False), encoding='utf-8')
    print('moves', len(moves), 'blocked', len(blocked), 'already', sum((len(r) for r in results.values())) - len(flat) - len(blocked) - len(moves))
    save('candidates.txt', [f'{j} {i} {bb[0]:.1f} {bb[1]:.1f} -> {p}/{y:.1f} {kind} {key} {src} | {s} | {title[:65]}' for j, (i, bb, p, y, kind, key, s, title, src, tbox) in enumerate(flat)])
    save('unresolved.txt', [str(x) for x in dict.fromkeys(missing)])
    (work / 'plan.json').write_text(json.dumps(flat, ensure_ascii=False), encoding='utf-8')
    print(collections.Counter((l[4] for l in flat)), len(flat))
    (work / 'source-sha256.txt').write_text(digest(Path(d.name)), encoding='ascii')


def link_rect(rect):
    x0, y0, x1, y1 = rect
    return f.Rect(x0 - 0.3, y0 - 0.9, x1 + 0.3, y1 + 1.25)


def landing(record):
    return max(0, record[3] - (9 if record[4] == "equation" else 4))


def links_by_xref(doc):
    return {link["xref"]: (page.number, link) for page in doc for link in page.get_links()}


def check_position(doc, link, record, *, check_destination):
    if max(abs(a - b) for a, b in zip(link["from"], link_rect(record[1]))) > 0.025:
        raise ValueError(f"Incorrect clickable rectangle for {record[5]}")
    if check_destination:
        page = doc[record[2]]
        action = doc.xref_get_key(link["xref"], "A/D")[1]
        match = re.fullmatch(
            r"\[\s*(\d+) 0 R\s*/XYZ\s*[-+.\d]+\s+([-+.\d]+)\s+[-+.\d]+\s*\]", action
        )
        if (
            not match
            or int(match[1]) != page.xref
            or abs(page.cropbox.y1 - float(match[2]) - landing(record)) > 0.025
        ):
            raise ValueError(f"Incorrect PDF /XYZ destination for {record[5]}")


def audit(source, candidate, additions, changes):
    before = links_by_xref(source)
    after = links_by_xref(candidate)
    if not before.keys() <= after.keys() or len(after) - len(before) != len(additions):
        raise ValueError("Unexpected annotation count or missing existing link")
    if (
        len(source) != len(candidate)
        or source.get_toc(False) != candidate.get_toc(False)
        or source.get_page_labels() != candidate.get_page_labels()
        or source.metadata != candidate.metadata
    ):
        raise ValueError("Unexpected page, bookmark, page label or metadata change")
    for a, b in zip(source, candidate):
        if a.rect != b.rect or a.get_contents() != b.get_contents():
            raise ValueError(f"Unexpected page change on PDF page {a.number + 1}")

    new_on_page = collections.defaultdict(list)
    for xref in after.keys() - before.keys():
        page, link = after[xref]
        new_on_page[page].append(link)
    for record in additions:
        matches = [
            link for link in new_on_page[record[0]]
            if max(abs(a - b) for a, b in zip(link["from"], link_rect(record[1]))) < 0.025
        ]
        if len(matches) != 1:
            raise ValueError(f"Cannot uniquely find the newly added link for {record[5]}")
        check_position(candidate, matches[0], record, check_destination=True)
    for xref, previous in before.items():
        if xref not in changes:
            if after[xref] != previous:
                raise ValueError(f"Existing link {xref} changed unexpectedly")
            continue
        page, link = after[xref]
        record = changes[xref]
        if page != record[0] or page != previous[0]:
            raise ValueError(f"Existing link {xref} moved to another page")
        retargeted = previous[1]["page"] != record[2]
        check_position(candidate, link, record, check_destination=retargeted)
        if not retargeted and (link["page"], link["to"]) != (previous[1]["page"], previous[1]["to"]):
            raise ValueError(f"Existing link {xref} unexpectedly changed destination")


def apply(source_path, work, out, border):
    if digest(source_path) != (work / "source-sha256.txt").read_text(encoding="ascii").strip():
        raise ValueError("The source no longer matches the reviewed plan.")
    additions = json.loads((work / "plan.json").read_text(encoding="utf-8"))
    changes = {int(k): v for k, v in json.loads((work / "moves.json").read_text(encoding="utf-8")).items()}
    with f.open(source_path) as source:
        validate_rudin(source)
        with out.open("xb") as stream, source_path.open("rb") as original:
            shutil.copyfileobj(original, stream)
        try:
            with f.open(out) as candidate:
                original_links = links_by_xref(source)
                for xref, record in changes.items():
                    page_number, previous = original_links[xref]
                    if page_number != record[0]:
                        raise ValueError(f"Wrong source page for annotation {xref}")
                    page = candidate[page_number]
                    coords = link_rect(record[1]) * ~page.transformation_matrix
                    if link_rect(record[1]) not in page.rect:
                        raise ValueError(f"Click rectangle outside PDF page {page_number + 1}")
                    candidate.xref_set_key(xref, "Rect", "[" + " ".join(f"{p:.5f}" for p in coords) + "]")
                    if previous["page"] != record[2]:
                        target = candidate[record[2]]
                        point = f.Point(0, landing(record)) * ~target.transformation_matrix
                        candidate.xref_set_key(xref, "A/D", f"[{target.xref} 0 R /XYZ {point.x:.5f} {point.y:.5f} 0]")
                for record in additions:
                    page = candidate[record[0]]
                    rectangle = link_rect(record[1])
                    if rectangle not in page.rect:
                        raise ValueError(f"Click rectangle outside PDF page {record[0] + 1}")
                    page.insert_link({
                        "kind": f.LINK_GOTO,
                        "from": rectangle,
                        "page": record[2],
                        "to": f.Point(0, landing(record)),
                        "zoom": 0,
                    })
                candidate.saveIncr()
            if border == "red":
                from xref_link_border import style_links

                with f.open(out) as styled:
                    style_links(styled, "red")
                    styled.saveIncr()
            with f.open(out) as candidate:
                audit(source, candidate, additions, changes)
        except Exception:
            out.unlink(missing_ok=True)
            raise
    print(f"Verified {len(additions)} new and {len(changes)} revised links in {out}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("render", "plan", "apply"):
        command = commands.add_parser(name)
        command.add_argument("--pdf", type=Path, required=True)
        command.add_argument("--work", type=Path, required=True)
        if name == "apply":
            command.add_argument("--out", type=Path, required=True)
            command.add_argument("--link-border", choices=("hidden", "red"), default="hidden")
    args = parser.parse_args()
    if args.command == "apply":
        apply(args.pdf, args.work, args.out, args.link_border)
    else:
        args.work.mkdir(parents=True, exist_ok=True)
        with f.open(args.pdf) as doc:
            validate_rudin(doc)
            if args.command == "render":
                render(doc, args.work)
            else:
                analyze(doc, args.work)


if __name__ == "__main__":
    main()

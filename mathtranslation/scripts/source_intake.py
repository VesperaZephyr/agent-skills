"""Offline book inventory. Candidates only. All CLI pages are physical, one-based."""
import argparse
import csv
import difflib
import hashlib
import json
import re
from collections import Counter
from pathlib import Path

RULES = {
    'diagram-cue': r'following (?:commutative )?(?:diagram|square|sequence)|diagram commutes|cartesian square|diagramme|Diagramm\b|交换图|下图',
    'array': r'\\begin\s*\{array\}',
    'arrow': r'arrow|\\(?:to|mapsto)\b|[←→↪⇒⇔↗↘↓↑]',
    'tag': r'\\tag\s*\{',
    'index-heading': r'^\s*#*\s*(?:(?:subject|author|name|general) )?(?:index(?: of .{1,45})?|索引|术语索引|register)\s*$',
    'references-heading': r'^\s*#*\s*(?:bibliography|references|参考文献|literatur)\s*$',
    'heading': r'^\s*#*\s*(?:chapter\b|part\b|§|第.{1,8}章|chapitre\b|contents\b)',
    'statement': r'^\s*(?:theorem|lemma|proposition|definition|corollary|定理|引理|命题|定义)\s*[\dIVX]+',
}
TYPES = dict(display_formula='equation', image='figure', chart='figure',
             page_footnote='footnote', vision_footnote='footnote', number='page_number',
             doc_title='heading', paragraph_title='heading', algorithm='code')


def digest(path):
    with path.open('rb') as f:
        h = hashlib.sha256()
        for part in iter(lambda: f.read(1048576), b''):
            h.update(part)
        return h.hexdigest()


def dump(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding='utf8')


def read(path):
    return json.loads(path.read_text(encoding='utf-8-sig'))


def unpack(v):
    if isinstance(v, list):
        return ''.join(map(unpack, v))
    if isinstance(v, dict):
        return unpack(v.get('content', ''))
    return str(v or '')


def load_ocr(path, n, doc=None, verified=None):
    raw = read(path)
    if isinstance(raw, dict) and isinstance(raw.get('pages'), list):
        pages = sorted(raw['pages'], key=lambda p: p['page_idx'])
        if [p['page_idx'] for p in pages] != list(range(n)):
            raise ValueError(f'{path}: missing, duplicate or shifted page_idx')
        for i, record in enumerate(pages):
            where = f'{path}: physical page {i+1} (page_idx={i})'
            if 'blocks' not in record:
                if doc is None:
                    raise ValueError(f'{where}: missing blocks; original PDF required')
                page = doc[i]
                if (page.get_text().strip() or page.get_image_info() or page.get_drawings()
                        or page.first_annot or page.first_widget or page.get_links()
                        or page.cropbox != page.mediabox):
                    raise ValueError(f'{where}: missing blocks; cannot certify blank PDF page')
                pix = page.get_pixmap(dpi=144, alpha=False)
                if pix.samples.count(255) != pix.stride * pix.height:
                    raise ValueError(f'{where}: missing blocks; nonwhite PDF page')
                record['blocks'] = []
                if verified is not None:
                    verified.append(i+1)
            if not isinstance(record['blocks'], list):
                raise ValueError(f'{where}: blocks must be a list')
        return 'mineru', [p['blocks'] for p in pages]
    if isinstance(raw, list) and raw and all(isinstance(p, dict) and 'prunedResult' in p for p in raw):
        if len(raw) != n:
            raise ValueError(f'{path}: expected {n} pages, got {len(raw)}')
        pages = [p['prunedResult'] for p in raw]
        if any(p.get('page_index', i) != i for i, p in enumerate(pages)):
            raise ValueError(f'{path}: check page_index')
        return 'paddle', pages
    raise ValueError(f'{path}: unsupported JSON, use PDF alone or convert with verified page mapping')


def rows(engine, page, data):
    def add(key, kind, text, box=None, asset='', unit=''):
        flags = [k for k, pat in RULES.items() if re.search(pat, text, re.I | re.M)]
        cat = TYPES.get(kind, kind)
        if cat in ('figure', 'code') or 'diagram-cue' in flags or (
                'arrow' in flags and ('array' in flags or text.count('arrow') >= 2)):
            flags.append('diagram-check')
        return dict(id=f'{page}:{engine}:{key}', kind=kind, category=cat, text=text,
                    box=box, unit=unit, asset=asset, flags=flags)
    if engine == 'pdf':
        for i, b in enumerate(data.get_text('blocks')):
            if b[6] == 0:
                yield add(i, 'text', b[4], b[:4], unit='unrotated-pt')
        for i, b in enumerate(data.get_image_info()):
            yield add(f'i{i}', 'pdf-raster', '', b['bbox'], unit='unrotated-pt')
    elif engine == 'mineru':
        for i, b in enumerate(data):
            content = b.get('content', '')
            asset = b.get('image_source')
            if not asset and isinstance(content, list):
                asset = next((s['image_path'] for s in content
                              if isinstance(s, dict) and s.get('image_path')), '')
            yield add(i, b['type'], unpack(content), b.get('bbox'), asset or '', 'relative-01')
    else:
        for i, b in enumerate(data['parsing_res_list']):
            yield add(i, b['block_label'], unpack(b.get('block_content')), b.get('block_bbox'), unit='ocr-px')
        for i, b in enumerate(data.get('layout_det_res', {}).get('boxes', [])):
            if b['label'] in ('footnote', 'formula_number', 'number', 'image', 'chart', 'display_formula'):
                yield add(f'd{i}', 'detect-'+b['label'], '', b.get('coordinate'), unit='ocr-px')


def differences(items):
    """Text disagreements, not corrections. Preserve symbols and original block IDs."""
    def tokens(engine):
        return [(word, x['id']) for x in items if x['id'].split(':')[1] == engine
                and x['category'] != 'page_number'
                for word in re.findall(r'\\[a-zA-Z]+|[a-zA-Z]+|\d+|[^\s$]', x['text'])]
    a, b = tokens('mineru'), tokens('paddle')
    matcher = difflib.SequenceMatcher(None, [x[0] for x in a], [x[0] for x in b], autojunk=False)
    def span(part):
        return dict(ids=list(dict.fromkeys(x[1] for x in part)), text=' '.join(x[0] for x in part))
    for op,i,j,k,l in matcher.get_opcodes():
        if op != 'equal':
            yield dict(size=max(j-i,l-k), mineru=span(a[i:j]), paddle=span(b[k:l]))


def build(pdf, ocr, out):
    import pymupdf
    with pymupdf.open(pdf) as doc:
        n = len(doc)
        sources = {}
        files = {'pdf': pdf}
        verified = []
        for path in ocr:
            name, pages = load_ocr(path, n, doc, verified)
            if name in sources:
                raise ValueError('Use one export per engine, not two views of the same OCR')
            sources[name] = pages
            files[name] = path
        manifest = dict(verified_blank_pages=verified, pages=n, toc=doc.get_toc(), script=digest(Path(__file__)),
                        inputs={k:dict(path=str(v.resolve()), sha256=digest(v)) for k,v in files.items()})
        # Flag visually identical pages (blank-logo placeholders or mis-scanned duplicates).
        page_hashes = {}
        for i, page in enumerate(doc):
            pix = page.get_pixmap(dpi=36, colorspace=pymupdf.csGRAY, alpha=False)
            h = hashlib.sha256(pix.samples).hexdigest()
            page_hashes.setdefault(h, []).append(i + 1)
        dup_groups = [ps for ps in page_hashes.values() if len(ps) > 1]
        dup_pages = {p for ps in dup_groups for p in ps}
        if dup_groups:
            manifest['duplicate_page_groups'] = sorted(dup_groups)
        out.mkdir(parents=True, exist_ok=False)
        with (out/'inventory.csv').open('w', encoding='utf-8-sig', newline='') as f, \
             (out/'pages.csv').open('w', encoding='utf-8-sig', newline='') as g:
            w, summary = csv.writer(f), csv.writer(g)
            w.writerow(['physical','id','kind','flags','unit','box','asset','preview'])
            summary.writerow(['physical','pdf_label','rotation','width','height','triage','counts'])
            for i, page in enumerate(doc):
                items = list(rows('pdf', i+1, page))
                counts = {}
                flags = set()
                if (i + 1) in dup_pages:
                    flags.add('duplicate-page')
                for name, pages in sources.items():
                    blocks = list(rows(name, i+1, pages[i]))
                    counts[name] = Counter(x['category'] for x in blocks)
                    items.extend(blocks)
                if len(counts) == 2:
                    changes = sorted(differences(items), key=lambda x: -x['size'])
                    dump(out/f'{i+1}.diff.json', changes)
                    if changes and changes[0]['size'] >= 12:
                        flags.add('long-difference')
                    for cat in ('figure', 'equation'):
                        if counts['mineru'][cat] != counts['paddle'][cat]:
                            flags.add('count-'+cat)
                    if counts['mineru']['footnote'] != counts['paddle']['detect-footnote']:
                        flags.add('check-footnotes')
                for x in items:
                    flags.update(x['flags'])
                    if x['flags'] or x['category'] not in ('text','inline_formula'):
                        w.writerow([i+1,x['id'],x['kind'],' '.join(x['flags']),x['unit'],x['box'],
                                    safe(x['asset']),safe(' '.join(x['text'].split())[:100])])
                summary.writerow([i+1,safe(page.get_label()),page.rotation,*page.rect[2:],
                                  ' '.join(sorted(flags)),json.dumps(counts)])
                dump(out/f'{i+1}.json',items)
        dump(out/'manifest.json',manifest)
        print(n, 'physical pages;', ', '.join(files), '->', out)


def safe(s):
    return "'"+s if s.lstrip().startswith(('=', '+', '-', '@')) else s


def context(out, page, neighbors, render, full, diff):
    meta = read(out/'manifest.json')
    if not 1 <= page <= meta['pages'] or neighbors < 0 or diff < 0:
        raise ValueError('Invalid physical page or neighbor count')
    if diff:
        path = out/f'{page}.diff.json'
        if not path.exists():
            raise ValueError('Text differences require both OCR engines')
        print(json.dumps(read(path)[:diff],ensure_ascii=False))
        return
    if render:
        import pymupdf
        src = meta['inputs']['pdf']
        if digest(Path(src['path'])) != src['sha256']:
            raise ValueError('Source PDF changed')
        with pymupdf.open(src['path']) as doc:
            doc[page-1].get_pixmap(dpi=150).save(out/f'physical-{page}.png')
    for p in range(max(1,page-neighbors), min(meta['pages'],page+neighbors)+1):
        data = read(out/f'{p}.json')
        for name in meta['inputs']:
            if name=='pdf' and len(meta['inputs'])>1 and not full:
                continue
            blocks = [x for x in data if x['id'].split(':')[1]==name]
            if full:
                print(json.dumps(blocks,ensure_ascii=False))
                continue
            lines = [x['id']+' '+x['kind']+' '+' '.join(x['flags'])+' '+x['asset']+' '+x['text'].strip()
                     for x in blocks if x['text'].strip() or x['category'] in ('figure','equation','detect-formula_number','detect-footnote')]
            if p!=page:
                lines = [s for s in lines if s.split()[1] not in
                         ('page_number','number','footer','header','detect-footnote','detect-formula_number')]
                lines = lines[-2:] if p<page else lines[:2]
            print(f'--- physical {p} {name} ---')
            print('\n'.join(lines) or '[inspect PDF]')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    cmds = parser.add_subparsers(dest='command',required=True)
    init = cmds.add_parser('init')
    init.add_argument('pdf',type=Path)
    init.add_argument('out',type=Path)
    init.add_argument('--ocr',type=Path,nargs='+',default=[])
    show = cmds.add_parser('page')
    show.add_argument('out',type=Path)
    show.add_argument('page',type=int)
    show.add_argument('--neighbors',type=int,default=1)
    mode = show.add_mutually_exclusive_group()
    mode.add_argument('--render',action='store_true')
    mode.add_argument('--diff',type=int,default=0)
    show.add_argument('--full',action='store_true')
    args = vars(parser.parse_args())
    (build if args.pop('command')=='init' else context)(**args)

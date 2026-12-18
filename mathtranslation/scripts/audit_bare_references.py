"""Inventory possible unlinked references; never rewrite from regex alone."""
from pathlib import Path
import argparse, json, re

def group_end(text, start):
    depth = 0
    for i in range(start, len(text)):
        if text[i] in '{}':
            n = 0; j = i - 1
            while j >= 0 and text[j] == '\\': n += 1; j -= 1
            if n % 2: continue
            depth += 1 if text[i] == '{' else -1
            if depth == 0: return i + 1
    raise ValueError('Unbalanced argument at ' + str(start))

def mask_tex(text, links=None):
    # Keep offsets/newlines. Math is deliberately retained: references occur in math.
    chars = list(text)
    def hide(a, b):
        for i in range(a, b):
            if chars[i] not in '\r\n': chars[i] = ' '
    for m in re.finditer(r'%[^\r\n]*', text):
        n = 0; j = m.start()-1
        while j >= 0 and text[j] == '\\': n += 1; j -= 1
        if n % 2 == 0: hide(*m.span())
    for m in re.finditer(r'\\begin\{(verbatim\*?|lstlisting|minted)\}.*?\\end\{\1\}', text, re.S): hide(*m.span())
    for m in re.finditer(r'\\verb\*?([^\w\s]).*?\1', text):
        hide(*m.span())
    # Mask existing links and metadata/citation arguments, not footnote/erratum prose.
    cmd = re.compile(r'\\(?:[A-Za-z]*cite[A-Za-z]*\*?|label|tag\*?|(?:eq|page|auto|name|[A-Za-z]*cref|thm|prop|lem|cor|def|rem|ex|prob)?ref\*?|hyperref|hyperlink|href|hypertarget|index|include|input)(?![A-Za-z])')
    links = {"sourceref": 2, **(links or {})}
    cmd = re.compile(r"\\(?:" + "|".join(map(re.escape, links)) + r")(?![A-Za-z@])|" + cmd.pattern)
    for m in cmd.finditer(text):
        if chars[m.start()] == ' ': continue
        p = m.end(); name = m.group()[1:].rstrip('*')
        while p < len(text) and text[p].isspace(): p += 1
        while p < len(text) and text[p] == '[':
            close = text.find(']', p)
            if close < 0: break
            p = close + 1
            while p < len(text) and text[p].isspace(): p += 1
        count = links.get(name, 2 if name in {'hyperlink','href'} else 1)
        start_args = p
        for _ in range(count):
            if p < len(text) and text[p] == '{':
                p = group_end(text, p)
                while p < len(text) and text[p].isspace(): p += 1
            elif name in links:
                p = start_args  # Do not hide malformed or unexpanded arguments.
                break
        hide(m.start(), p)
    return ''.join(chars)

PATTERNS = {
    'appendix': r'(?<![A-Za-z0-9.])(?:(?:引理|定理|命题|例|公式|推论|定义|图|表|附录)[~ \t]*)?[A-Z]\.\d+(?:\.\d+)*(?![A-Za-z0-9])',
    'qualified': r'(?<![A-Za-z0-9.])(?:[IVXLCDM]+(?:[.,，][~\s]*|[~\s]+)\d+(?:\.\d+)+(?:\.[ivxlcdm]+)?|\d+(?:\.\d+)+\.[ivxlcdm]+)(?![A-Za-z0-9])',
    'relative': r'(?:上述|下述|前一|后一|上一|下一|前面[的]?|下面[的]?|刚才的|本|上|下)[~\s]*(?:个|条|则)?[~\s]*(?:定理|命题|引理|推论|定义|例子?|注记|公式|方程|习题|交换图|图|节|章|式)',
    'zh_item': r'第\s*[（(][一二三四五六七八九十\d]+[)）]\s*(?:项|步|部分)',
    'subitem': r'[（(][~\s]*(?:[ivxlcdmIVXLCDM]+|[a-zA-Z])[~\s]*[）)]|第[~\s]*(?:[ivxlcdmIVXLCDM]+|\d+|[一二三四五六七八九十]+)[~\s]*(?:项|步|部分)',
    'continued': r'(?:以及|和|与|及|至|到|、|，|–|—|--)[~\s]*\d+(?![A-Za-z0-9.])',
    'series': r'(?:以及|和|与|及|至|到|、|，|,|–|—|--)[~\s]*(?:[IVXLCDM]+\.)?\d+(?:\.\d+)+(?:\.[ivxlcdm]+)?',
    'mixed': r'(?i:\b(?:theorem|lemma|proposition|corollary|example|step|th\.|prop\.|lem\.|théorème|lemme))[~\s]+(?:[A-Z]|\d+(?:\.\d+)*|[IVXLCDM]+)(?![a-zA-Z0-9])',
    'diagram': r'(?:交换图|图|表|步骤|附录)[~\s]*(?:[A-Z]?\d+(?:\.\d+)*|[IVXLCDM]+|[A-Z])',
    'parenthesized': r'[（(]\s*(?:[IVX]+[,，.\s]*)?(?:\d+(?:\.\d+)*[a-z]?(?:\([a-z]\))?)(?:\s*[,，、;；–—-]\s*\d+(?:\.\d+)*[a-z]?)*\s*[)）]',
    'decimal': r'(?<![\w.])\d+\.\d+(?:\.\d+)*[a-z]?(?![\w.])',
    'section': r'(?:\\S(?![A-Za-z])|§)\s*~?\s*(?:[IVX]+[.,，\s]*)?\d+(?:\.\d+)*',
    'named': r'(?:定理|命题|引理|推论|定义|习题|问题|例|注记|公式|方程|见|参见|参看|第)\s*~?\s*(?:[IVX]+[.,，\s]*)?\d+(?:\.\d+)*',
    'chapter': r'第\s*(?:[IVX]+|\d+|[一二三四五六七八九十]+)\s*章',
    'page': r'(?:第\s*\d+\s*页|\bp(?:age)?\.\s*~?\s*\d+)',
    'chinese_section': r'第\s*(?:\d+|[一二三四五六七八九十]+)\s*节',
    'roman': r'(?<![A-Za-z])(?:VIII|VII|VI|IV|III|II|IX|V|I)[,，.]\s*(?:\\S\s*)?\d+(?:\.\d+)*',
}

def scan(path, raw=None, links=None):
    if raw is None:
        raw = path.read_bytes().decode('utf-8-sig')
    masked = mask_tex(raw, links)
    hits = {}
    declarations = {m.start(1) for m in re.finditer(
        r'\\item\s*\[\s*([（(][A-Za-z]+[)）])\s*\]', masked)}
    for kind, pattern in PATTERNS.items():
        for m in re.finditer(pattern, masked):
            key = m.span()
            if kind == 'subitem' and (m.start() in declarations or
                    (m.group().startswith('(') and re.search(r'[A-Za-z0-9_]$', masked[max(0,m.start()-1):m.start()]))):
                continue
            if raw[m.start():m.end()] != m.group():
                continue
            hits.setdefault(key, []).append(kind)
    result = []
    for (a,b), kinds in sorted(hits.items()):
        result.append({'file':str(path), 'line':raw.count('\n',0,a)+1, 'start':a, 'end':b,
                       'text':raw[a:b], 'kinds':kinds,
                       'context':raw[max(0,a-65):min(len(raw),b+85)].replace('\r','').replace('\n',' ')})
    return result

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('files', nargs='*', type=Path, help='Actual compiled TeX files, including front/back matter')
    ap.add_argument('--output', required=True, type=Path)
    ap.add_argument("--entry")
    ap.add_argument("--fls")
    args = ap.parse_args()
    links = {}
    if args.entry:
        from book_project import audit_options
        links = audit_options(Path(args.entry).resolve().parent).get("links", {})
        from book_project import project
        paths, _, issues, _ = project(args.entry, args.fls)
        if issues:
            ap.error("; ".join(issues))
        args.files = [p for p in paths if p.suffix in {".tex", ".ltx"}]
    if not args.files:
        ap.error("provide files or --entry")
    rows = [r for p in args.files for r in scan(p, links=links)]
    args.output.parent.mkdir(parents=True,exist_ok=True)
    args.output.write_text(json.dumps(rows,ensure_ascii=False,indent=2),encoding='utf-8')
    print(f'{len(rows)} candidates; classification required: {args.output}')

if __name__=='__main__': main()

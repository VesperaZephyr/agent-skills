import re
from box_report import box_report

def analysis_notes(text, japanese=False):
    from display_review import BLOCK, MASK
    code = MASK.sub(lambda m: m[0] if m[0] in (r'\%', r'\\') else re.sub(r'[^\r\n]', ' ', m[0]), text)
    for block in BLOCK.finditer(code):
        env = block[3] or ''
        body = block[4] if block[4] is not None else (block[1] if block[1] is not None else block[2])
        first = code.count('\n',0,block.start())+1
        if re.search(r'\n[ \t]*\n\s*\Z',code[:block.start()]) and re.search(r'[\u3400-\u9fff,:，：]$',code[:block.start()].rstrip()):
            yield first,'blank paragraph before display'
        if re.match(r'\s*\n[ \t]*\n\s*(?:其中|这里|从而|故|即|于是|且|则|而|因而|所以|[,，])',code[block.end():]):
            yield first,'blank paragraph before continuation'
        if env in ('align','align*','gather','gather*','alignat','alignat*','flalign','flalign*'):
            rows = re.split(r'\\\\(?:\[[^\]]*\])?', body)
            if any(re.fullmatch(r'\s*&?\s*(?:\\(?:quad|qquad|hspace\*?)(?:\{[^{}]*\})?\s*)*', row)
                   for row in rows):
                yield first,'empty alignment row adds vertical gap'
            for left, right in zip(rows, rows[1:]):
                if re.search(r'\(\s*(?:\\[A-Za-z]+|[A-Za-z0-9_|]+)\s*$',left) and re.match(
                        r'\s*&\s*(?:\\(?:quad|qquad)\s*)?(?:[><=]|\\(?:leq?|geq?|neq?)\b)',right):
                    yield first,'condition split across display rows'
        if len(re.findall(r'\\(?:short)?intertext\b',block[0]))>=2:
            yield first,'intertext chain: inspect column width'
        if env in ('align','align*') and re.search(r'\\begin\{(?:aligned|gathered|split)\}',block[0]):
            yield first,'nested aligned: inspect alignment and breaks'
    if japanese:
        for match in re.finditer(r'作用素|[圆円]板|最大函数|超函数|(?<![\u3400-\u9fff])系[~\s]*(?=\\(?:eq)?ref|\d)|[（(][イロハニ][）)]',code):
            yield code.count('\n',0,match.start())+1,'check Japanese terminology in context: '+match[0]

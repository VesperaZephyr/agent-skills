import re
from box_report import box_report

def analysis_notes(text, japanese=False):
    from display_review import BLOCK
    for block in BLOCK.finditer(text):
        first = text.count('\n',0,block.start())+1
        if re.search(r'\n[ \t]*\n\s*\Z',text[:block.start()]) and re.search(r'[\u3400-\u9fff,:，：]$',text[:block.start()].rstrip()):
            yield first,'blank paragraph before display'
        if re.match(r'\s*\n[ \t]*\n\s*(?:其中|这里|从而|故|即|于是|且|则|而|因而|所以|[,，])',text[block.end():]):
            yield first,'blank paragraph before continuation'
        if block[2] in ('align','align*','gather','gather*'):
            rows = re.split(r'\\\\(?:\[[^\]]*\])?', block[3])
            if any(re.fullmatch(r'\s*&?\s*(?:\\(?:quad|qquad|hspace\*?)(?:\{[^{}]*\})?\s*)*', row)
                   for row in rows):
                yield first,'empty alignment row adds vertical gap'
            for left, right in zip(rows, rows[1:]):
                if re.search(r'\(\s*\\eta\s*$',left) and re.match(
                        r'\s*&\s*(?:\\(?:quad|qquad)\s*)?>',right):
                    yield first,'condition split across display rows'
        if len(re.findall(r'\\(?:short)?intertext\b',block[0]))>=2:
            yield first,'intertext chain: inspect column width'
        if block[2] in ('align','align*') and re.search(r'\\begin\{aligned\}',block[0]):
            yield first,'nested aligned: inspect alignment and breaks'
    if japanese:
        for match in re.finditer(r'作用素|[圆円]板|最大函数|超函数|(?<![\u3400-\u9fff])系[~\s]*(?=\\(?:eq)?ref|\d)|[（(][イロハニ][）)]',text):
            yield text.count('\n',0,match.start())+1,'check Japanese terminology in context: '+match[0]

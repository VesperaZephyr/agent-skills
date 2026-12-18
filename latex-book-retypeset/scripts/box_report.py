import re

def box_report(data):
    """File context is a hint. Log messages and arbitrary parentheses can interrupt TeX nesting."""
    stack = []
    for i, line in enumerate(data.splitlines(), 1):
        box = re.match(r'Overfull \\[hv]box \(([\d.]+)pt', line)
        if box:
            pt = float(box[1])
            grade = '>20pt' if pt>20 else '>1..20pt' if pt>1 else '<=1pt'
            src = next((s for s in reversed(stack) if s), '?')
            loc = re.search(r'lines? (\d+(?:--\d+)?)', line)
            yield f'{grade} {pt:g}pt log:{i} estimated {src}:{loc[1] if loc else "?"}'
        if line.startswith(('Overfull ', 'Underfull ')):
            continue
        for token in re.finditer(r'\((?:"?([^()"]+?\.(?:tex|ltx|toc|ind|bbl))(?=[\s")]|$))?|\)', line):
            if token[0]==')':
                if stack:
                    stack.pop()
            else:
                stack.append(token[1])



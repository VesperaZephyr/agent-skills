"""Read balanced LaTeX aux fields, including nested braces in tagged equations."""
import re
from pathlib import Path

def group(text,start):
    assert text[start]=='{'
    depth=1;i=start+1
    while depth and i<len(text):
        if text[i]=='\\':i+=2;continue
        depth+=(text[i]=='{')-(text[i]=='}');i+=1
    if depth:raise ValueError('Unclosed aux group')
    return text[start+1:i-1],i

def labels(path):
    text=Path(path).read_text(encoding='utf-8',errors='replace'); result={}
    for m in re.finditer(r'\\newlabel\{([^}]*)\}\{',text):
        body,_=group(text,m.end()-1);fields=[];i=0
        while i<len(body) and body[i]=='{':
            value,i=group(body,i);fields.append(value)
        result[m[1]]=fields
    return result

def plain_number(value):
    while value.startswith('{') and value.endswith('}'):
        inner,end=group(value,0)
        if end!=len(value):break
        value=inner
    return value

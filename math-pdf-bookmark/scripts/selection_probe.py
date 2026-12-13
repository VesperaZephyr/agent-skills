"""Render a fresh one-based batch or probe text selection inside OCR word boxes."""
import argparse, json, hashlib
from pathlib import Path
import pymupdf as pdf
from word_layer import read_words

def render(source,folder,numbers):
    folder.mkdir(exist_ok=False)
    with pdf.open(source) as doc:
        for n in numbers:
            if not 1<=n<=len(doc) or doc[n-1].rotation:
                raise ValueError(n)
            doc[n-1].get_pixmap(dpi=288,colorspace=pdf.csGRAY,annots=False).save(folder/f"page_{n:04}.png")
    with open(source,"rb") as fp:
        (folder/"source.sha256").write_text(hashlib.file_digest(fp,"sha256").hexdigest())

def audit(source,dump,out):
    _,pages=read_words(dump)
    with pdf.open(source) as doc, open(out,"x",encoding="utf8") as fp:
        for n,(_,_,words) in pages.items():
            p=doc[n-1]
            tp=p.get_textpage()
            failures=[]
            total=0
            for box,t in words:
                if len(t)<5 or not t.isascii() or not t.isalpha():
                    continue
                total+=1
                got=tp.extractTextbox(box+(-.2,-.2,.2,.2)).strip()
                if got!=t:
                    failures.append([list(box),t,got])
            print(json.dumps(dict(page=n,n=total,exact=total-len(failures),misses=failures)),file=fp,flush=True)

if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source")
    cli.add_argument("out",type=Path)
    group=cli.add_mutually_exclusive_group(required=True)
    group.add_argument("--render",nargs="+",type=int)
    group.add_argument("--audit")
    args=cli.parse_args()
    if args.audit:
        audit(args.source,args.audit,args.out)
    else:
        render(args.source,args.out,args.render)

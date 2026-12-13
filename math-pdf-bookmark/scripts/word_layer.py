"""Rebuild isolated synthetic OCR streams from full-page WinOCR -Words dumps."""
import argparse, re, math
from pathlib import Path
import pymupdf as pdf

def read_words(path):
    rows = Path(path).read_text(encoding="utf-8-sig").splitlines()
    header = re.fullmatch(r"#dpi=([\d.]+);scale=1;lang=(.+)", rows.pop(0))
    if not header or float(header[1]) <= 0:
        raise ValueError("Require positive DPI and scale=1")
    scale = float(header[1])/72
    pages = {}
    for row in rows:
        m = re.fullmatch(r"##### page_(\d+)\.png size=(\d+)x(\d+)", row)
        if m:
            n,w,h = map(int,m.groups())
            if n in pages or n < 1:
                raise ValueError(row)
            words = []
            pages[n] = (w,h,words)
        else:
            y,x,r,h,t = row.split("\t",4)
            y,x,r,h = map(int,(y,x,r,h))
            if not t.strip() or h<=0 or r<=x or min(x,y)<0:
                raise ValueError(row)
            words.append((pdf.Rect(x,y,r,y+h)/scale,t))
    if not pages:
        raise ValueError("Empty OCR")
    return scale,pages

def image_only(doc,page):
    ids = page.get_contents()
    if page.rotation or not ids or not re.fullmatch(
        rb"\s*q\s+(?:[-.0-9]+\s+){6}cm\s+/\w+\s+Do\s+Q\s*",doc.xref_stream(ids[0])):
        raise ValueError("Expected unrotated isolated image")
    if len(page.get_images())!=1 or page.get_xobjects():
        raise ValueError("Unsupported image layout")
    for key in ids[1:]:
        if not re.fullmatch(rb"\s*q\s+BT\s+[-.0-9 ]+Tm\s+/\w+\s+[.0-9]+ Tf 3 Tr [0-9. ]+w [0-9. ]+M\s+\[<[a-fA-F0-9]+>\]TJ\s+ET\s+Q\s*",doc.xref_stream(key)):
            raise ValueError(f"Unknown content stream {key}")
    return ids[0]

def spaced(words):
    """Place a selectable space only between close neighbours on one line."""
    prev = None
    for box, token in words:
        if prev is not None:
            gap = box.x0 - prev.x1
            overlap = min(prev.y1,box.y1) - max(prev.y0,box.y0)
            if .12 < gap < min(13,1.5*min(prev.height,box.height)) and overlap > .5*min(prev.height,box.height):
                yield pdf.Rect(prev.x1, min(prev.y0,box.y0), box.x0, max(prev.y1,box.y1)), " "
        yield box, token
        prev = box

def rebuild(source,dump,out,blank=(),spaces=False):

    scale,pages = read_words(dump)
    blank = set(blank)
    if blank != {n for n,(_,_,words) in pages.items() if not words}:
        raise ValueError("Empty OCR or invalid blank list. Inspect each scan before --blank.")
    font = pdf.Font("helv")
    with pdf.open(source) as src, pdf.open(source) as doc:
        for n,(w,h,words) in pages.items():
            p = doc[n-1]
            if p.rotation or (w,h)!=(math.ceil(p.rect.width*scale-0.001),math.ceil(p.rect.height*scale-0.001)):
                raise ValueError(f"Check full page, DPI and page numbering at {n}")
            if n in blank:
                continue  # Explicitly reviewed empty rows retain all original content.
            if spaces:
                words = list(spaced(words))
                pages[n] = (w,h,words)
            p.set_contents(image_only(doc,p))
            shape = p.new_shape()
            for box,t in words:
                if box not in p.rect or any(not font.has_glyph(ord(c)) for c in t):
                    raise ValueError((n,box,t))
                size = box.height/(font.ascender-font.descender)
                base = pdf.Point(box.x0,box.y0+size*font.ascender)
                stretch = box.width/font.text_length(t,fontsize=size)
                if shape.insert_text(base,t.encode("cp1252").decode("latin1"),fontname="helv",
                        fontsize=size,render_mode=3,morph=(base,pdf.Matrix(stretch,1)))!=1:
                    raise ValueError((n,t))
            shape.commit()
        data = doc.tobytes(deflate=True)
        with pdf.open(stream=data,filetype="pdf") as check:
            if src.get_toc(False)!=check.get_toc(False) or src.get_page_labels()!=check.get_page_labels():
                raise ValueError("Navigation changed")
            for n,(_,_,words) in pages.items():
                a,b = src[n-1],check[n-1]
                if a.get_links()!=b.get_links() or a.get_pixmap(matrix=pdf.Matrix(2,2)).digest!=b.get_pixmap(matrix=pdf.Matrix(2,2)).digest:
                    raise ValueError(f"Link or render change at {n}")
                if n in blank:
                    if a.read_contents()!=b.read_contents():
                        raise ValueError(f"Blank leaf changed at {n}")
                    continue
                spans = b.get_texttrace()
                if any(s["type"]!=3 for s in spans):
                    raise ValueError("Visible text")
                chars = [c for s in spans for c in s["chars"]]
                pos = 0
                for box,t in words:
                    part = chars[pos:pos+len(t)]
                    if ''.join(chr(c[0]) for c in part).replace(chr(173),'-')!=t or abs(part[0][2][0]-box.x0)>.15 or abs(part[-1][3][2]-box.x1)>.25:
                        raise ValueError((n,t,box,part))
                    pos += len(t)
                if pos!=len(chars):
                    raise ValueError("Extra text")
        with open(out,"xb") as stream:
            stream.write(data)

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("source","dump","out"):
        parser.add_argument(name)
    parser.add_argument("--blank",nargs="+",type=int,default=[],help="Reviewed physical pages with empty OCR. Preserve unchanged.")
    parser.add_argument("--spaces",action="store_true",help="Insert spaces between nearby words in reading order (single-column Latin text).")
    rebuild(**vars(parser.parse_args()))

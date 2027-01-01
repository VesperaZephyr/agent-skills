"""Inventory existing internal actions, render paired evidence, apply reviewed edits."""
import argparse, collections, hashlib, json, re
from pathlib import Path
import pymupdf as f
from PIL import Image, ImageDraw

from _pdf_common import resolve_raw_dest

LINK_KIND_NAMES = {
    f.LINK_NONE: "NONE",
    f.LINK_GOTO: "GOTO",
    f.LINK_URI: "URI",
    f.LINK_LAUNCH: "LAUNCH",
    f.LINK_NAMED: "NAMED",
    f.LINK_GOTOR: "GOTOR",
}


def non_goto_summary(doc):
    """Account separately for URI, Named, Launch, GoToR, and unknown actions."""
    counts = collections.Counter()
    samples = collections.defaultdict(list)
    for page in doc:
        for l in page.get_links():
            kind = l.get("kind", f.LINK_NONE)
            if kind == f.LINK_GOTO:
                continue
            name = LINK_KIND_NAMES.get(kind, f"KIND_{kind}")
            counts[name] += 1
            if len(samples[name]) < 5:
                samples[name].append({
                    "page": page.number + 1,
                    "xref": l.get("xref"),
                    "box": list(l["from"]),
                    "uri": l.get("uri"),
                    "nameddest": l.get("nameddest"),
                    "file": l.get("file"),
                })
    return {"total": sum(counts.values()), "by_kind": dict(counts), "samples": dict(samples)}

def digest(path):
    with open(path,"rb") as fp:
        return hashlib.file_digest(fp,"sha256").hexdigest()

def records(doc):
    for page in doc:
        links = [l for l in page.get_links() if l["kind"]==f.LINK_GOTO]
        for l in links:
            r = l["from"]
            flags = []
            for other in links:
                s = other["from"]
                if l is other or min(r.y1,s.y1)-max(r.y0,s.y0)<.5*min(r.height,s.height):
                    continue
                gap = max(s.x0-r.x1,r.x0-s.x1)
                if gap<0 or gap<50 and other["page"]!=l["page"]:
                    flags.append(["overlap" if gap<0 else "near",other["xref"]])
            yield dict(page=page.number+1,xref=l["xref"],box=list(r),
                       target=l["page"]+1,to=list(l["to"]),flags=flags)

def destination(doc,item):
    target = doc[item["target"]-1]
    raw = doc.xref_get_key(item["xref"],"A/D")[1]
    m = re.fullmatch(r"\[\s*(\d+) 0 R\s*/XYZ\s+([-+.\d]+)\s+([-+.\d]+)\s+[-+.\d]+\s*\]",raw)
    if m and int(m[1])==target.xref and not target.rotation:
        return f.Point(float(m[2]),float(m[3]))*target.transformation_matrix
    res = resolve_raw_dest(doc, item["xref"])
    if res["kind"] in ("xyz", "named_xyz") and res["top"] is not None and not target.rotation:
        return f.Point(res["left"] or 0.0, res["top"]) * target.transformation_matrix
    raise ValueError(f"Unsupported destination: {raw}")

def tile(doc,item,path):
    a,b = doc[item["page"]-1],doc[item["target"]-1]
    if a.rotation:
        raise ValueError("Rotated source")
    r = f.Rect(item["box"])
    to = destination(doc,item)
    sheet_w = 1100
    sheet = Image.new("RGB",(sheet_w,185),"white")
    pen = ImageDraw.Draw(sheet)
    pen.text((4,2),f'PDF {a.number+1}   link {item["xref"]}   ->   PDF {b.number+1}   y={to.y:.2f}',fill="black")
    for offset,p,y in [(20,a,r.y0),(98,b,to.y)]:
        w = max(p.rect.width, 1.0)
        sc = min(2.8, sheet_w / w)
        clip = f.Rect(0, max(0.0, y - 6), w, min(p.rect.height, y + 24))
        pix = p.get_pixmap(matrix=f.Matrix(sc, sc), clip=clip, annots=False)
        sheet.paste(Image.frombytes("RGB",(pix.width,pix.height),pix.samples),(0,offset))
        if p is a and offset==20:
            pen.rectangle((r.x0*sc,offset+r.y0*sc-pix.y,r.x1*sc,offset+r.y1*sc-pix.y),outline="red",width=2)
        else:
            pen.line((0,offset+to.y*sc-pix.y,sheet_w-1,offset+to.y*sc-pix.y),fill="green",width=2)
    sheet.save(path)

def check_item(doc,row):
    r = f.Rect(row["box"])
    if not (1<=row["page"]<=len(doc) and 1<=row["target"]<=len(doc)):
        raise ValueError("Physical pages start at one")
    a,b = doc[row["page"]-1],doc[row["target"]-1]
    if a.rotation or b.rotation or r.is_empty or r not in a.rect or f.Point(row["to"]) not in b.rect:
        raise ValueError(row)

def edit(source,plan,out):
    if digest(source)!=plan["sha256"]:
        raise ValueError("Stale review")
    with f.open(source) as doc:
        before = {r["xref"]:r for r in records(doc)}
        deleted = set()
        touched = set()
        for row in plan["edits"]:
            if not row["reason"].strip():
                raise ValueError("Missing visual review reason")
            check_item(doc,row)
            p = doc[row["page"]-1]
            touched.add(p.number)
            if row["action"]=="drop":
                key = row["xref"]
                if any(before[key][k]!=row[k] for k in ("page","box","target","to")) or key in deleted:
                    raise ValueError("Stale link")
                p.delete_link(next(l for l in p.get_links() if l["xref"]==key))
                deleted.add(key)
            elif row["action"]=="add":
                if any(f.Rect(row["box"]).intersects(l["from"]) for l in p.get_links()):
                    raise ValueError("Resolve existing overlap first")
                p.insert_link(dict(kind=f.LINK_GOTO,page=row["target"]-1,
                                   to=f.Point(row["to"]),**{"from":f.Rect(row["box"])}))
            else:
                raise ValueError(row)
            doc.reload_page(p)
        data = doc.tobytes()
    with f.open(source) as orig, f.open(stream=data,filetype="pdf") as new:
        after = {r["xref"]:r for r in records(new)}
        for n in touched:
            if orig[n].read_contents()!=new[n].read_contents():
                raise ValueError("Content changed")
        for k in before.keys()-deleted:
            if any(before[k][field]!=after[k][field] for field in ("page","box","target","to")):
                raise ValueError("Unexpected change")
        if deleted & after.keys():
            raise ValueError("Deletion failed")
        extra = set(after)-set(before)
        for row in plan["edits"]:
            if row["action"]=="add":
                hits = [k for k in extra if all(after[k][v]==row[v] for v in ("page","target"))
                        and max(abs(x-y) for x,y in zip(after[k]["box"],row["box"]))<.03
                        and abs(destination(new,after[k])-f.Point(row["to"]))<.03]
                if len(hits)!=1:
                    raise ValueError("Unverified addition")
                extra.remove(hits[0])
        if extra:
            raise ValueError("Unexpected links")
    with open(out,"xb") as fp:
        fp.write(data)

if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source")
    cli.add_argument("out")
    cli.add_argument("--tiles",nargs="+",type=int)
    cli.add_argument("--apply")
    args = cli.parse_args()
    if args.apply:
        edit(args.source,json.loads(Path(args.apply).read_text(encoding="utf8")),args.out)
    else:
        with f.open(args.source) as doc:
            rows = list(records(doc))
            other = non_goto_summary(doc)
            out = Path(args.out)
            out.mkdir(exist_ok=False)
            (out/"inventory.json").write_text(
                json.dumps(dict(sha256=digest(args.source), page_base=1, non_goto=other, edits=rows),
                           ensure_ascii=False, indent=2),
                encoding="utf-8",
            )
            for row in rows:
                if args.tiles and row["xref"] in args.tiles:
                    tile(doc,row,out/f'{row["xref"]}.png')
